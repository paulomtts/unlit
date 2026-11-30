import pytest

from unlit.modules.profile.application.logic.read_profile import read_profile
from unlit.modules.profile.domain.errors import ProfileInvalid
from unlit.modules.profile.domain.published import PHASES, Profile
from unlit.modules.profile.domain.settings import SETTINGS, OneOf, RelativePath, Setting, Text, TextList, Whole

FULL = {
    "version": 1,
    "run": {"base_branch": "main", "max_concurrent": 2, "isolation": "bwrap"},
    "verify": {"commands": ["uv run pytest", "uv run ruff check"]},
    "harness": {"timeout": 1800, "timeouts": {"review": 600, "implement": 5400}},
    "docs": {"specs": "specs", "plans": "plans"},
}


def test_an_empty_document_is_the_defaults():
    assert read_profile({}) == Profile(
        version=1, base_branch=None, max_concurrent=4, isolation="auto", verify_commands=(), harness_timeout=None,
        harness_timeouts=(), specs_dir="docs/superpowers/specs", plans_dir="docs/superpowers/plans",
    )


def test_every_key_is_read():
    assert read_profile(FULL) == Profile(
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
def test_read_profile_refuses(document, refused):
    with pytest.raises(ProfileInvalid) as caught:
        read_profile(document)
    assert sorted(p.key for p in caught.value.problems) == sorted(refused)


def test_a_refusal_says_what_is_accepted():
    with pytest.raises(ProfileInvalid) as caught:
        read_profile({"harness": {"timeout": 5}})
    assert "60" in caught.value.problems[0].message and "86400" in caught.value.problems[0].message


def test_a_table_is_what_a_single_timeouts_number_lacks():
    with pytest.raises(ProfileInvalid) as caught:
        read_profile({"harness": {"timeouts": 60}})
    assert "table" in caught.value.problems[0].message


@pytest.mark.parametrize("phase", PHASES)
def test_every_phase_is_accepted(phase):
    assert read_profile({"harness": {"timeouts": {phase: 600}}}).harness_timeouts == ((phase, 600),)


def test_a_misspelled_phase_lists_the_phases():
    with pytest.raises(ProfileInvalid) as caught:
        read_profile({"harness": {"timeouts": {"implment": 5400}}})
    assert "not a phase" in caught.value.problems[0].message and "implement" in caught.value.problems[0].message


def test_a_bare_fragment_reads_as_a_sentence_fragment():
    with pytest.raises(ProfileInvalid) as caught:
        read_profile({"run": {"max_concurrent": 0}})
    assert caught.value.problems[0].message == "must be 1 or more"


def test_the_boundaries_of_a_timeout_are_accepted():
    assert read_profile({"harness": {"timeout": 60, "timeouts": {"review": 86400}}}).harness_timeouts == (("review", 86400),)

_PHASES_SAID = "explore, spec, validate_spec, plan, validate_plan, implement, review, resolve"
_NOT_A_PHASE = f"is not a phase; the phases are {_PHASES_SAID}"
_BAD_PHASE_TIMEOUT = f"must be an integer from 60 to 86400, under one of the phases {_PHASES_SAID}"

_MANY_MISTAKES = {
    "docs": {"plans": "", "specs": "/x", "zzz": 1},
    "harness": {"timeouts": {"bad": 1, "review": 5, "also": 2, "plan": 0, "implement": 60}, "timeout": 3, "q": 1},
    "verify": {"commands": [1], "x": 2},
    "run": {"isolation": "q", "max_concurrent": -1, "base_branch": 5, "w": 1},
    "version": "1",
    "top": 1,
    "alpha": 2,
}


def test_the_problems_come_in_the_order_of_the_document_walk():
    with pytest.raises(ProfileInvalid) as caught:
        read_profile(_MANY_MISTAKES)
    assert [(p.key, p.message) for p in caught.value.problems] == [
        ("top", "is not a key of the profile"),
        ("alpha", "is not a key of the profile"),
        ("run.w", "is not a key of the profile"),
        ("verify.x", "is not a key of the profile"),
        ("harness.q", "is not a key of the profile"),
        ("docs.zzz", "is not a key of the profile"),
        ("version", "must be exactly 1"),
        ("run.base_branch", "must be a non-empty string"),
        ("run.max_concurrent", "must be 1 or more"),
        ("run.isolation", "must be one of auto, bwrap, unshare, none"),
        ("verify.commands", "must be a list of non-empty strings"),
        ("harness.timeout", "must be an integer from 60 to 86400"),
        ("harness.timeouts.bad", _NOT_A_PHASE),
        ("harness.timeouts.also", _NOT_A_PHASE),
        ("harness.timeouts.review", _BAD_PHASE_TIMEOUT),
        ("harness.timeouts.plan", _BAD_PHASE_TIMEOUT),
        ("docs.specs", "must be a non-empty relative path"),
        ("docs.plans", "must be a non-empty relative path"),
    ]


def _refused(setting: Setting) -> object:
    return {Whole: "x", Text: 5, OneOf: 5, TextList: "x", RelativePath: "/abs"}[type(setting.rule)]


def _document(setting: Setting, value: object) -> dict[str, object]:
    parts = setting.name.split(".")
    if setting.per:
        parts = [*parts[:-1], setting.per[0]]
    document: dict[str, object] = {}
    inner = document
    for part in parts[:-1]:
        inner = inner.setdefault(part, {})
    inner[parts[-1]] = value
    return document


@pytest.mark.parametrize("setting", SETTINGS, ids=lambda s: s.name)
def test_a_refusal_says_exactly_what_the_catalogue_accepts(setting: Setting):
    with pytest.raises(ProfileInvalid) as caught:
        read_profile(_document(setting, _refused(setting)))
    assert [p.message for p in caught.value.problems] == ["must be " + setting.accepts]
