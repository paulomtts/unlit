import datetime

import pytest

from unlit.modules.profile.application.logic.read_profile import read_profile
from unlit.modules.profile.domain.errors import ProfileInvalid
from unlit.modules.profile.domain.published import PHASES, Profile
from unlit.modules.profile.domain.settings import (
    SETTINGS,
    OneOf,
    RelativePath,
    RelativePathList,
    Setting,
    TableList,
    Text,
    TextList,
    Whole,
)

FULL = {
    "version": 1,
    "run": {"base_branch": "main", "max_concurrent": 2, "isolation": "bwrap"},
    "verify": {"commands": ["uv run pytest", "uv run ruff check"]},
    "harness": {"timeout": 1800, "timeouts": {"review": 600, "implement": 5400}},
    "docs": {"specs": "specs", "plans": "plans"},
    "check": {"commands": ["c --findings"], "max_fixes": 5, "protected": ["architecture/", "unlit.toml"]},
}


def test_an_empty_document_is_the_defaults():
    assert read_profile({}) == Profile(
        version=1, base_branch=None, max_concurrent=4, isolation="auto", verify_commands=(), harness_timeout=None,
        harness_timeouts=(), specs_dir="docs/superpowers/specs", plans_dir="docs/superpowers/plans",
        check_commands=(), check_max_fixes=2, check_protected=(),
    )


def test_every_key_is_read():
    assert read_profile(FULL) == Profile(
        version=1, base_branch="main", max_concurrent=2, isolation="bwrap",
        verify_commands=("uv run pytest", "uv run ruff check"), harness_timeout=1800,
        harness_timeouts=(("implement", 5400), ("review", 600)), specs_dir="specs", plans_dir="plans",
        check_commands=("c --findings",), check_max_fixes=5, check_protected=("architecture/", "unlit.toml"),
    )


@pytest.mark.parametrize("document, commands, max_fixes, protected", [
    pytest.param({"check": {"max_fixes": 1}}, (), 1, (), id="one fix is the low end"),
    pytest.param({"check": {"max_fixes": 5}}, (), 5, (), id="five fixes is the high end"),
    pytest.param({"check": {"commands": [], "protected": ["architecture/"]}}, (), 2, ("architecture/",),
                 id="protected is read with no checker named"),
    pytest.param({"check": {}}, (), 2, (), id="an empty check table is the defaults"),
    pytest.param({"check": {"commands": ["a", "b c"]}}, ("a", "b c"), 2, (), id="the commands keep their order"),
])
def test_the_check_table_is_read(document, commands, max_fixes, protected):
    profile = read_profile(document)
    assert (profile.check_commands, profile.check_max_fixes, profile.check_protected) == (commands, max_fixes, protected)


def test_the_workflow_table_is_read_as_given():
    add = {"name": "x", "after": "verify", "step": "run_suite"}
    profile = read_profile({"workflow": {"task": {"remove": ["validate_plan"], "add": [add]}}})
    assert (profile.task_remove, profile.task_add) == (("validate_plan",), (add,))
    assert profile.task_edits == {"remove": ["validate_plan"], "add": [add]}
    assert profile.as_document()["workflow"] == {"task": profile.task_edits}


@pytest.mark.parametrize("document", [
    pytest.param({}, id="no workflow table"),
    pytest.param({"workflow": {}}, id="an empty workflow table"),
    pytest.param({"workflow": {"task": {}}}, id="an empty task table"),
    pytest.param({"workflow": {"task": {"remove": [], "add": []}}}, id="two empty lists"),
])
def test_a_profile_with_no_edits_has_no_workflow_in_its_document(document):
    profile = read_profile(document)
    assert (profile.task_edits, "workflow" in profile.as_document()) == (None, False)


def test_only_a_removal_has_an_empty_add():
    assert read_profile({"workflow": {"task": {"remove": ["a"]}}}).task_edits == {"remove": ["a"], "add": []}


def test_only_an_addition_has_an_empty_remove():
    assert read_profile({"workflow": {"task": {"add": [{"name": "x"}]}}}).task_edits == {"remove": [], "add": [{"name": "x"}]}


def test_an_add_table_is_not_judged():
    empty, odd = {}, {"colour": 1, "when": datetime.date(2026, 1, 1)}
    profile = read_profile({"workflow": {"task": {"add": [empty, odd]}}})
    assert (len(profile.task_add), profile.task_add[0] is empty, profile.task_add[1] is odd) == (2, True, True)


def test_remove_is_not_judged_against_the_phases():
    profile = read_profile({"workflow": {"task": {"remove": ["validate_plan", "validate_plan", "nope"]}}})
    assert profile.task_remove == ("validate_plan", "validate_plan", "nope")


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
    pytest.param({"check": 3}, ["check"], id="a number where the check table belongs is refused"),
    pytest.param({"check": {"colour": 1}}, ["check.colour"], id="an unknown key of the check table is refused"),
    pytest.param({"check": {"commands": "c"}}, ["check.commands"], id="one checker not in a list is refused"),
    pytest.param({"check": {"commands": ["c", ""]}}, ["check.commands"], id="an empty checker is refused"),
    pytest.param({"check": {"max_fixes": 0}}, ["check.max_fixes"], id="zero fixes is refused"),
    pytest.param({"check": {"max_fixes": 6}}, ["check.max_fixes"], id="six fixes is refused"),
    pytest.param({"check": {"max_fixes": True}}, ["check.max_fixes"], id="a boolean is not a fix count"),
    pytest.param({"check": {"protected": "architecture/"}}, ["check.protected"], id="one protected path not in a list is refused"),
    pytest.param({"check": {"protected": ["a", ""]}}, ["check.protected"], id="an empty protected path is refused"),
    pytest.param({"check": {"protected": ["/etc"]}}, ["check.protected"], id="an absolute protected path is refused"),
    pytest.param({"check": {"protected": ["../x"]}}, ["check.protected"], id="a protected path out of the repository is refused"),
    pytest.param({"check": {"commands": ["c"], "max_fixes": 0, "zzz": 1}}, ["check.zzz", "check.max_fixes"],
                 id="every problem of the check table is reported at once"),
    pytest.param({"version": 2, "run": {"isolation": "x"}, "colour": 1}, ["version", "run.isolation", "colour"],
                 id="every problem is reported at once"),
    pytest.param({"harness": {"timeouts": {"implment": 5400}}, "run": {"max_concurrent": 0}},
                 ["harness.timeouts.implment", "run.max_concurrent"],
                 id="a misspelled phase and another mistake are both reported"),
    pytest.param({"workflow": 3}, ["workflow"], id="a number where the workflow table belongs is refused"),
    pytest.param({"workflow": {"integrate": {}}}, ["workflow.integrate"], id="a workflow other than task is refused"),
    pytest.param({"workflow": {"task": 1}}, ["workflow.task"], id="a number where the task table belongs is refused"),
    pytest.param({"workflow": {"task": {"colour": 1}}}, ["workflow.task.colour"], id="an unknown key of task is refused"),
    pytest.param({"workflow": {"task": {"remove": "x"}}}, ["workflow.task.remove"], id="one removal not in a list is refused"),
    pytest.param({"workflow": {"task": {"add": {"name": "x"}}}}, ["workflow.task.add"], id="one addition not in a list is refused"),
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
    "workflow": {"zz": 1, "task": {"yy": 1, "remove": "x", "add": "x"}},
    "check": {"protected": ["../x"], "max_fixes": 0, "commands": [""], "yy": 1},
    "docs": {"plans": "", "specs": "/x", "zzz": 1},
    "harness": {"timeouts": {"bad": 1, "review": 5, "also": 2, "plan": 0, "implement": 60}, "timeout": 3, "q": 1},
    "verify": {"commands": [1], "x": 2},
    "run": {"isolation": "q", "max_concurrent": -1, "base_branch": 5, "w": 1},
    "version": "1",
    "top": 1,
    "alpha": 2,
}


_NOT_A_PATH_LIST = "must be a list of non-empty relative paths with no `..` part"


@pytest.mark.parametrize("document, problems", [
    pytest.param({"check": 3}, [("check", "must be a table")], id="a number is not the check table"),
    pytest.param({"check": []}, [("check", "must be a table")], id="a list is not the check table"),
    pytest.param({"check": {"colour": 1}}, [("check.colour", "is not a key of the profile")], id="an unknown key"),
    pytest.param({"check": {"commands": "c"}}, [("check.commands", "must be a list of non-empty strings")],
                 id="one checker not in a list"),
    pytest.param({"check": {"commands": ["c", ""]}}, [("check.commands", "must be a list of non-empty strings")],
                 id="an empty checker"),
    pytest.param({"check": {"max_fixes": 0}}, [("check.max_fixes", "must be an integer from 1 to 5")], id="zero fixes"),
    pytest.param({"check": {"max_fixes": 6}}, [("check.max_fixes", "must be an integer from 1 to 5")], id="six fixes"),
    pytest.param({"check": {"max_fixes": True}}, [("check.max_fixes", "must be an integer from 1 to 5")],
                 id="a boolean fix count"),
    pytest.param({"check": {"max_fixes": 2.0}}, [("check.max_fixes", "must be an integer from 1 to 5")],
                 id="a float fix count"),
    pytest.param({"check": {"protected": "architecture/"}}, [("check.protected", _NOT_A_PATH_LIST)],
                 id="one protected path not in a list"),
    pytest.param({"check": {"protected": ["a", ""]}}, [("check.protected", _NOT_A_PATH_LIST)], id="an empty protected path"),
    pytest.param({"check": {"protected": ["/etc"]}}, [("check.protected", _NOT_A_PATH_LIST)], id="an absolute protected path"),
    pytest.param({"check": {"protected": ["../x"]}}, [("check.protected", _NOT_A_PATH_LIST)],
                 id="a protected path out of the repository"),
    pytest.param({"check": {"protected": ["a/../b", "c/.."]}}, [("check.protected", _NOT_A_PATH_LIST)],
                 id="many bad protected paths give one problem"),
])
def test_a_check_refusal_says_what_is_accepted(document, problems):
    with pytest.raises(ProfileInvalid) as caught:
        read_profile(document)
    assert [(p.key, p.message) for p in caught.value.problems] == problems


def test_check_not_a_table_comes_after_docs():
    with pytest.raises(ProfileInvalid) as caught:
        read_profile({"check": 1, "docs": 2})
    assert [(p.key, p.message) for p in caught.value.problems] == [("docs", "must be a table"), ("check", "must be a table")]


_NOT_A_KEY = "is not a key of the profile"
_NOT_A_TEXT_LIST = "must be a list of non-empty strings"
_NOT_A_TABLE_LIST = "must be a list of tables"


@pytest.mark.parametrize("document, problems", [
    pytest.param({"workflow": 3}, [("workflow", "must be a table")], id="a number is not the workflow table"),
    pytest.param({"workflow": []}, [("workflow", "must be a table")], id="a list is not the workflow table"),
    pytest.param({"workflow": [{"task": {"remove": "x"}}]}, [("workflow", "must be a table")],
                 id="nothing under a workflow that is not a table is reported"),
    pytest.param({"workflow": {"integrate": {}}}, [("workflow.integrate", _NOT_A_KEY)], id="a workflow other than task"),
    pytest.param({"workflow": {"b": 1, "task": {}, "a": 2}}, [("workflow.b", _NOT_A_KEY), ("workflow.a", _NOT_A_KEY)],
                 id="unknown workflow keys in the document's order"),
    pytest.param({"workflow": {"task": 1}}, [("workflow.task", "must be a table")], id="a number is not the task table"),
    pytest.param({"workflow": {"task": [{"remove": "x", "add": "x"}]}}, [("workflow.task", "must be a table")],
                 id="neither value under a task that is not a table is reported"),
    pytest.param({"workflow": {"task": {"colour": 1}}}, [("workflow.task.colour", _NOT_A_KEY)], id="an unknown key of task"),
    pytest.param({"workflow": {"task": {"zz": 1, "remove": [], "yy": 2}}},
                 [("workflow.task.zz", _NOT_A_KEY), ("workflow.task.yy", _NOT_A_KEY)],
                 id="unknown task keys in the document's order"),
    pytest.param({"workflow": {"task": {"remove": "x"}}}, [("workflow.task.remove", _NOT_A_TEXT_LIST)],
                 id="one removal not in a list"),
    pytest.param({"workflow": {"task": {"remove": ["a", ""]}}}, [("workflow.task.remove", _NOT_A_TEXT_LIST)],
                 id="an empty removal"),
    pytest.param({"workflow": {"task": {"remove": [1]}}}, [("workflow.task.remove", _NOT_A_TEXT_LIST)],
                 id="a number among the removals"),
    pytest.param({"workflow": {"task": {"remove": ["", 1, ["a"]]}}}, [("workflow.task.remove", _NOT_A_TEXT_LIST)],
                 id="many bad removals give one problem"),
    pytest.param({"workflow": {"task": {"add": {"name": "x"}}}}, [("workflow.task.add", _NOT_A_TABLE_LIST)],
                 id="one addition written as a single table"),
    pytest.param({"workflow": {"task": {"add": ["x"]}}}, [("workflow.task.add", _NOT_A_TABLE_LIST)],
                 id="a string among the additions"),
    pytest.param({"workflow": {"task": {"add": [{}, 1]}}}, [("workflow.task.add", _NOT_A_TABLE_LIST)],
                 id="a number among the additions"),
    pytest.param({"workflow": {"task": {"add": "x"}}}, [("workflow.task.add", _NOT_A_TABLE_LIST)],
                 id="one addition written as a string"),
    pytest.param({"workflow": {"task": {"add": {}, "remove": [""]}}},
                 [("workflow.task.remove", _NOT_A_TEXT_LIST), ("workflow.task.add", _NOT_A_TABLE_LIST)],
                 id="both bad values are reported, remove first"),
])
def test_a_workflow_refusal_says_what_is_accepted(document, problems):
    with pytest.raises(ProfileInvalid) as caught:
        read_profile(document)
    assert [(p.key, p.message) for p in caught.value.problems] == problems


def test_workflow_not_a_table_comes_after_check():
    with pytest.raises(ProfileInvalid) as caught:
        read_profile({"workflow": 1, "check": 2})
    assert [(p.key, p.message) for p in caught.value.problems] == [("check", "must be a table"), ("workflow", "must be a table")]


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
        ("check.yy", "is not a key of the profile"),
        ("workflow.zz", "is not a key of the profile"),
        ("workflow.task.yy", "is not a key of the profile"),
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
        ("check.commands", "must be a list of non-empty strings"),
        ("check.max_fixes", "must be an integer from 1 to 5"),
        ("check.protected", "must be a list of non-empty relative paths with no `..` part"),
        ("workflow.task.remove", "must be a list of non-empty strings"),
        ("workflow.task.add", "must be a list of tables"),
    ]


def _refused(setting: Setting) -> object:
    return {
        Whole: "x", Text: 5, OneOf: 5, TextList: "x", RelativePath: "/abs", RelativePathList: ["/abs"], TableList: "x",
    }[type(setting.rule)]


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
