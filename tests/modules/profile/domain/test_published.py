import pytest

from unlit.modules.profile.domain.errors import ProfileInvalid
from unlit.modules.profile.domain.published import KEYS, PHASES, Key, Profile

FULL = {
    "version": 1,
    "run": {"base_branch": "main", "max_concurrent": 2, "isolation": "bwrap"},
    "verify": {"commands": ["uv run pytest", "uv run ruff check"]},
    "harness": {"timeout": 1800, "timeouts": {"review": 600, "implement": 5400}},
    "docs": {"specs": "specs", "plans": "plans"},
}


def test_an_empty_document_is_the_defaults():
    assert Profile.from_document({}) == Profile(
        version=1, base_branch=None, max_concurrent=4, isolation="auto", verify_commands=(), harness_timeout=None,
        harness_timeouts=(), specs_dir="docs/superpowers/specs", plans_dir="docs/superpowers/plans",
    )


def test_every_key_is_read():
    assert Profile.from_document(FULL) == Profile(
        version=1, base_branch="main", max_concurrent=2, isolation="bwrap",
        verify_commands=("uv run pytest", "uv run ruff check"), harness_timeout=1800,
        harness_timeouts=(("implement", 5400), ("review", 600)), specs_dir="specs", plans_dir="plans",
    )


@pytest.mark.parametrize("document, refused", [
    pytest.param({"version": 2}, ["version"], id="another version is refused"),
    pytest.param({"colour": "red"}, ["colour"], id="an unknown top-level key is refused"),
    pytest.param({"run": {"colour": "red"}}, ["run.colour"], id="an unknown key of a table is refused"),
    pytest.param({"run": 3}, ["run"], id="a number where a table belongs is refused"),
    pytest.param({"run": {"base_branch": ""}}, ["run.base_branch"], id="an empty branch name is refused"),
    pytest.param({"run": {"max_concurrent": 0}}, ["run.max_concurrent"], id="zero stories at once is refused"),
    pytest.param({"run": {"max_concurrent": True}}, ["run.max_concurrent"], id="a boolean is not a number"),
    pytest.param({"run": {"max_concurrent": "4"}}, ["run.max_concurrent"], id="a number written as text is refused"),
    pytest.param({"run": {"isolation": "docker"}}, ["run.isolation"], id="an isolation the engine lacks is refused"),
    pytest.param({"verify": {"commands": "uv run pytest"}}, ["verify.commands"], id="one command not in a list is refused"),
    pytest.param({"verify": {"commands": ["ok", ""]}}, ["verify.commands"], id="an empty command is refused"),
    pytest.param({"harness": {"timeout": 59}}, ["harness.timeout"], id="a timeout under a minute is refused"),
    pytest.param({"harness": {"timeout": 86401}}, ["harness.timeout"], id="a timeout over a day is refused"),
    pytest.param({"harness": {"timeout": 1800.5}}, ["harness.timeout"], id="a fraction of a second is refused"),
    pytest.param({"harness": {"timeouts": 60}}, ["harness.timeouts"], id="one number for every phase is refused"),
    pytest.param({"harness": {"timeouts": {"implement": 5}}}, ["harness.timeouts.implement"],
                 id="a phase's timeout is held to the same range"),
    pytest.param({"harness": {"timeouts": {"implment": 5400}}}, ["harness.timeouts.implment"],
                 id="a misspelled phase is refused"),
    pytest.param({"docs": {"specs": "/abs"}}, ["docs.specs"], id="an absolute docs folder is refused"),
    pytest.param({"docs": {"plans": ""}}, ["docs.plans"], id="an empty docs folder is refused"),
    pytest.param({"version": 2, "run": {"isolation": "x"}, "colour": 1}, ["version", "run.isolation", "colour"],
                 id="every problem is reported at once"),
    pytest.param({"harness": {"timeouts": {"implment": 5400}}, "run": {"max_concurrent": 0}},
                 ["harness.timeouts.implment", "run.max_concurrent"],
                 id="a misspelled phase and another mistake are both reported"),
])
def test_from_document_refuses(document, refused):
    with pytest.raises(ProfileInvalid) as caught:
        Profile.from_document(document)
    assert sorted(p.key for p in caught.value.problems) == sorted(refused)


def test_a_refusal_says_what_is_accepted():
    with pytest.raises(ProfileInvalid) as caught:
        Profile.from_document({"harness": {"timeout": 5}})
    assert "60" in caught.value.problems[0].message and "86400" in caught.value.problems[0].message


def test_a_table_is_what_a_single_timeouts_number_lacks():
    with pytest.raises(ProfileInvalid) as caught:
        Profile.from_document({"harness": {"timeouts": 60}})
    assert "table" in caught.value.problems[0].message


@pytest.mark.parametrize("phase", PHASES)
def test_every_phase_is_accepted(phase):
    assert Profile.from_document({"harness": {"timeouts": {phase: 600}}}).harness_timeouts == ((phase, 600),)


def test_a_misspelled_phase_lists_the_phases():
    with pytest.raises(ProfileInvalid) as caught:
        Profile.from_document({"harness": {"timeouts": {"implment": 5400}}})
    assert "not a phase" in caught.value.problems[0].message and "implement" in caught.value.problems[0].message


def test_a_bare_fragment_reads_as_a_sentence_fragment():
    with pytest.raises(ProfileInvalid) as caught:
        Profile.from_document({"run": {"max_concurrent": 0}})
    assert caught.value.problems[0].message == "must be 1 or more"


def test_the_phases_are_these_eight_in_order():
    assert PHASES == ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review", "resolve")


def test_the_boundaries_of_a_timeout_are_accepted():
    assert Profile.from_document({"harness": {"timeout": 60, "timeouts": {"review": 86400}}}).harness_timeouts == (("review", 86400),)


def test_as_document_has_every_key():
    assert Profile.from_document({}).as_document() == {
        "version": 1,
        "run": {"base_branch": None, "max_concurrent": 4, "isolation": "auto"},
        "verify": {"commands": []},
        "harness": {"timeout": None, "timeouts": {}},
        "docs": {"specs": "docs/superpowers/specs", "plans": "docs/superpowers/plans"},
    }


def test_every_key_is_listed_once():
    assert [k.name for k in KEYS] == [
        "version", "run.base_branch", "run.max_concurrent", "run.isolation", "verify.commands", "harness.timeout",
        "harness.timeouts.<phase>", "docs.specs", "docs.plans",
    ]


def test_the_key_catalogue_is_this_table():
    assert KEYS == (
        Key("version", "integer", "1", "exactly 1", "the version of the profile format"),
        Key("run.base_branch", "string", "the repository's default branch", "a non-empty string",
            "the branch stories are based on and merged into"),
        Key("run.max_concurrent", "integer", "4", "1 or more", "how many stories run at once"),
        Key("run.isolation", "string", "auto", "one of auto, bwrap, unshare, none", "how a story's commands are isolated"),
        Key("verify.commands", "list of strings", "[]", "a list of non-empty strings", "the commands that gate a story"),
        Key("harness.timeout", "integer", "the engine's default", "an integer from 60 to 86400",
            "seconds a harness phase may run"),
        Key("harness.timeouts.<phase>", "integer per phase name", "unset",
            "an integer from 60 to 86400, under one of the phases "
            "explore, spec, validate_spec, plan, validate_plan, implement, review, resolve",
            "seconds one named phase may run, overriding harness.timeout"),
        Key("docs.specs", "string", "docs/superpowers/specs", "a non-empty relative path", "the folder holding specs"),
        Key("docs.plans", "string", "docs/superpowers/plans", "a non-empty relative path", "the folder holding plans"),
    )
