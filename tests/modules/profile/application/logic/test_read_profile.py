import datetime
from dataclasses import replace

import pytest

from unlit.modules.profile.application.logic.read_profile import read_profile
from unlit.modules.profile.domain.errors import ProfileInvalid
from unlit.modules.profile.domain.published import PHASES, Profile
from unlit.modules.profile.domain.settings import (
    SETTINGS,
    Flag,
    OneOf,
    RelativePath,
    RelativePathList,
    Setting,
    TableOfTables,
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


def test_two_flows_are_read_as_given():
    remove = ["spec", "validate_spec", "plan", "validate_plan"]
    step = {"changelog": {"after": "review", "prompt": ".unlit/prompts/changelog.md", "blocks": False}}
    profile = read_profile({"workflow": {"quick": {"remove": remove}, "task": {"verify": False, "step": step}}})
    assert profile.flows == (
        ("quick", {"name": "quick", "remove": remove}),
        ("task", {"name": "task", "verify": False, "step": step}),
    )
    assert profile.flows[1][1]["step"] is step


@pytest.mark.parametrize("document, flows", [
    pytest.param({}, (), id="no workflow table"),
    pytest.param({"workflow": {}}, (), id="an empty workflow table"),
    pytest.param({"workflow": {"task": {}}}, (("task", {"name": "task"}),), id="a task flow with no key"),
])
def test_a_profile_with_no_written_flow_reads_its_flow_tables(document, flows):
    assert read_profile(document).flows == flows


def test_a_flow_that_wrote_no_key_is_held():
    profile = read_profile({"workflow": {"quick": {}, "task": {"verify": True}}})
    assert profile.flows == (("quick", {"name": "quick"}), ("task", {"name": "task", "verify": True}))


@pytest.mark.parametrize("flow", [
    pytest.param({"remove": []}, id="an empty remove"),
    pytest.param({"verify": True}, id="verify true"),
    pytest.param({"step": {}}, id="an empty step table"),
    pytest.param({"steps": ["explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review"]},
                 id="the default steps"),
])
def test_a_written_default_is_handed_on_as_written(flow):
    profile = read_profile({"workflow": {"task": flow}})
    assert (profile.flows, profile.as_document()["workflow"]) == ((("task", {"name": "task", **flow}),), {"task": flow})


def test_a_step_table_is_not_judged_but_its_prompt_is():
    odd = {"colour": 1, "when": datetime.date(2026, 1, 1), "after": ["x"], "prompt": "./prompts/odd.md"}
    bare = {}
    profile = read_profile({"workflow": {"task": {"step": {"Odd-Name": odd, "bare": bare}}}})
    step = profile.flows[0][1]["step"]
    assert (list(step), step["Odd-Name"] is odd, step["bare"] is bare) == (["Odd-Name", "bare"], True, True)


@pytest.mark.parametrize("flow", [
    pytest.param({"remove": ["validate_plan", "validate_plan", "nope"]}, id="remove names a step twice and a non-step"),
    pytest.param({"steps": []}, id="an empty steps"),
    pytest.param({"steps": ["worktree", "mark_done", "mine", "mine"]}, id="bookkeeping, own and repeated names in steps"),
])
def test_the_names_of_a_flow_are_not_judged(flow):
    assert read_profile({"workflow": {"task": flow}}).task_edits == {"name": "task", **flow}


@pytest.mark.parametrize("name", [
    pytest.param("a", id="one letter"),
    pytest.param("a" * 40, id="forty characters"),
    pytest.param("quick_2", id="letters, digits and an underscore"),
])
def test_these_flow_names_are_read(name):
    assert read_profile({"workflow": {name: {"verify": False}}}).flows == ((name, {"name": name, "verify": False}),)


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
    pytest.param({"check": {"commands": ["c"], "max_fixes": 0, "zzz": 1}}, ["check.zzz", "check.max_fixes"],
                 id="every problem of the check table is reported at once"),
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
    "resources": {"zz": 1, "gate_nice": 20},
    "workflow": {
        "Bad": {"colour": 1},
        "zz": 1,
        "task": {"yy": 1, "step": [], "verify": 1, "remove": [""], "steps": "x"},
        "quick": {"step": {"a": {"prompt": "/x"}}},
    },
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
_NOT_A_FLOW_NAME = "is not a flow name: 1 to 40 characters of a-z, 0-9 and _, starting with a letter"
_ENGINE_FLOW = "is the engine's own workflow"
_NOT_A_FLAG = "must be a boolean"
_NOT_TABLES = "must be a table of tables"
_COMBINED = "cannot be combined with remove"
_NOT_A_PATH = "must be a path"
_OUT_OF_REPOSITORY = "must be a relative path with no '..' part"
_PROMPT_KEY = "workflow.task.step.changelog.prompt"


def _task(**flow: object) -> dict[str, object]:
    return {"workflow": {"task": flow}}


def _with_prompt(value: object) -> dict[str, object]:
    return _task(step={"changelog": {"after": "review", "prompt": value}})


@pytest.mark.parametrize("document, problems", [
    pytest.param({"workflow": 3}, [("workflow", "must be a table")], id="a number is not the workflow table"),
    pytest.param({"workflow": []}, [("workflow", "must be a table")], id="a list is not the workflow table"),
    pytest.param({"workflow": [{"task": {"remove": "x"}}]}, [("workflow", "must be a table")],
                 id="nothing under a workflow that is not a table is reported"),
    pytest.param({"workflow": {"Task": {}}}, [("workflow.Task", _NOT_A_FLOW_NAME)], id="a capital letter"),
    pytest.param({"workflow": {"1x": {}}}, [("workflow.1x", _NOT_A_FLOW_NAME)], id="a leading digit"),
    pytest.param({"workflow": {"_x": {}}}, [("workflow._x", _NOT_A_FLOW_NAME)], id="a leading underscore"),
    pytest.param({"workflow": {"a-b": {}}}, [("workflow.a-b", _NOT_A_FLOW_NAME)], id="a hyphen"),
    pytest.param({"workflow": {"quick-fix": {"verify": False}}}, [("workflow.quick-fix", _NOT_A_FLOW_NAME)],
                 id="a hyphenated name"),
    pytest.param({"workflow": {"": {}}}, [("workflow.", _NOT_A_FLOW_NAME)], id="an empty name"),
    pytest.param({"workflow": {"a" * 41: {}}}, [("workflow." + "a" * 41, _NOT_A_FLOW_NAME)], id="forty-one characters"),
    pytest.param({"workflow": {"tâsk": {}}}, [("workflow.tâsk", _NOT_A_FLOW_NAME)], id="a letter outside a-z"),
    pytest.param({"workflow": {"integrate": {}}}, [("workflow.integrate", _ENGINE_FLOW)], id="integrate"),
    pytest.param({"workflow": {"repair": {"verify": False}}}, [("workflow.repair", _ENGINE_FLOW)], id="repair"),
    pytest.param({"workflow": {"task": 1}}, [("workflow.task", "must be a table")], id="a number is not a flow"),
    pytest.param({"workflow": {"quick": [{"steps": "x"}]}}, [("workflow.quick", "must be a table")],
                 id="a list is not a flow and nothing under it is reported"),
    pytest.param({"workflow": {"Task": {"colour": 1, "verify": 1}}}, [("workflow.Task", _NOT_A_FLOW_NAME)],
                 id="nothing under a refused name is reported"),
    pytest.param({"workflow": {"integrate": {"steps": "x"}}}, [("workflow.integrate", _ENGINE_FLOW)],
                 id="nothing under the engine's own workflow is reported"),
    pytest.param(_task(add=[]), [("workflow.task.add", _NOT_A_KEY)], id="add is not a key of a flow"),
    pytest.param(_task(add=[{"name": "x"}]), [("workflow.task.add", _NOT_A_KEY)], id="add with a step is not a key"),
    pytest.param(_task(name="task"), [("workflow.task.name", _NOT_A_KEY)], id="name is not a key of a flow"),
    pytest.param(_task(zz=1, remove=[], yy=2), [("workflow.task.zz", _NOT_A_KEY), ("workflow.task.yy", _NOT_A_KEY)],
                 id="unknown flow keys in the document's order"),
    pytest.param(_task(steps="x"), [("workflow.task.steps", _NOT_A_TEXT_LIST)], id="one step not in a list"),
    pytest.param(_task(steps=[1]), [("workflow.task.steps", _NOT_A_TEXT_LIST)], id="a number among the steps"),
    pytest.param(_task(remove="x"), [("workflow.task.remove", _NOT_A_TEXT_LIST)], id="one removal not in a list"),
    pytest.param(_task(remove=[""]), [("workflow.task.remove", _NOT_A_TEXT_LIST)], id="an empty removal"),
    pytest.param(_task(remove=["a", ""]), [("workflow.task.remove", _NOT_A_TEXT_LIST)],
                 id="an empty removal after a name"),
    pytest.param(_task(remove=[1]), [("workflow.task.remove", _NOT_A_TEXT_LIST)], id="a number among the removals"),
    pytest.param(_task(remove=["", 1, ["a"]]), [("workflow.task.remove", _NOT_A_TEXT_LIST)],
                 id="many bad removals give one problem"),
    pytest.param(_task(colour=1), [("workflow.task.colour", _NOT_A_KEY)], id="an unknown key of task"),
    pytest.param(_task(verify=1), [("workflow.task.verify", _NOT_A_FLAG)], id="one is not a boolean"),
    pytest.param(_task(verify=0), [("workflow.task.verify", _NOT_A_FLAG)], id="zero is not a boolean"),
    pytest.param(_task(verify="true"), [("workflow.task.verify", _NOT_A_FLAG)], id="text is not a boolean"),
    pytest.param(_task(step=[]), [("workflow.task.step", _NOT_TABLES)], id="a list is not a table of tables"),
    pytest.param(_task(step={"a": 1}), [("workflow.task.step", _NOT_TABLES)], id="a step that is a number"),
    pytest.param(_task(step={"a": {}, "b": "x"}), [("workflow.task.step", _NOT_TABLES)], id="a step that is a string"),
    pytest.param(_task(steps=["plan"], remove=["spec"]), [("workflow.task.steps", _COMBINED)], id="steps with remove"),
    pytest.param(_task(steps=[], remove=[]), [("workflow.task.steps", _COMBINED)],
                 id="steps with remove is refused though both are empty"),
    pytest.param(_task(steps="x", remove="x"),
                 [("workflow.task.steps", _NOT_A_TEXT_LIST), ("workflow.task.remove", _NOT_A_TEXT_LIST),
                  ("workflow.task.steps", _COMBINED)],
                 id="bad steps and remove are each reported and then their combination"),
    pytest.param(_task(step=[], verify=1, remove=2),
                 [("workflow.task.remove", _NOT_A_TEXT_LIST), ("workflow.task.verify", _NOT_A_FLAG),
                  ("workflow.task.step", _NOT_TABLES)],
                 id="a flow's values in the order steps, remove, verify, step"),
    pytest.param(_task(colour=1, verify=1), [("workflow.task.colour", _NOT_A_KEY), ("workflow.task.verify", _NOT_A_FLAG)],
                 id="an unknown key comes before a bad value"),
    pytest.param(_with_prompt(5), [(_PROMPT_KEY, _NOT_A_PATH)], id="a number is not a prompt path"),
    pytest.param(_with_prompt(""), [(_PROMPT_KEY, _NOT_A_PATH)], id="an empty prompt path"),
    pytest.param(_with_prompt("  "), [(_PROMPT_KEY, _NOT_A_PATH)], id="a blank prompt path"),
    pytest.param(_with_prompt("/abs.md"), [(_PROMPT_KEY, _OUT_OF_REPOSITORY)], id="an absolute prompt path"),
    pytest.param(_with_prompt("/etc/passwd"), [(_PROMPT_KEY, _OUT_OF_REPOSITORY)], id="a system file as a prompt"),
    pytest.param(_with_prompt("../x.md"), [(_PROMPT_KEY, _OUT_OF_REPOSITORY)], id="a prompt above the repository"),
    pytest.param(_with_prompt("../shared/p.md"), [(_PROMPT_KEY, _OUT_OF_REPOSITORY)], id="a prompt in a sibling folder"),
    pytest.param(_with_prompt("a/../b.md"), [(_PROMPT_KEY, _OUT_OF_REPOSITORY)], id="a parent part inside a prompt path"),
    pytest.param(_task(step={"Odd-Name": {"prompt": "/x.md"}}),
                 [("workflow.task.step.Odd-Name.prompt", _OUT_OF_REPOSITORY)],
                 id="a step's name is not judged but names its prompt"),
    pytest.param(_task(step={"b": {"prompt": ""}, "a": {"prompt": "../a.md"}}),
                 [("workflow.task.step.b.prompt", _NOT_A_PATH), ("workflow.task.step.a.prompt", _OUT_OF_REPOSITORY)],
                 id="two prompts in the document's order"),
    pytest.param(_task(step={"a": {"prompt": "/x"}, "b": 1}), [("workflow.task.step", _NOT_TABLES)],
                 id="no prompt is judged under a step that is not a table of tables"),
    pytest.param({"workflow": {"quick": {"verify": 1}}}, [("workflow.quick.verify", _NOT_A_FLAG)],
                 id="a flow other than task is judged"),
    pytest.param({"workflow": {"quick": {"verify": 1}, "task": {"steps": "x"}}},
                 [("workflow.quick.verify", _NOT_A_FLAG), ("workflow.task.steps", _NOT_A_TEXT_LIST)],
                 id="two flows' problems in the document's order"),
    pytest.param({"workflow": {"quick": {"verify": 1}, "Bad": {}}},
                 [("workflow.Bad", _NOT_A_FLOW_NAME), ("workflow.quick.verify", _NOT_A_FLAG)],
                 id="a refused name comes before any flow's values"),
    pytest.param({"workflow": {"quick": {"step": {"a": {"prompt": "/q"}}}, "task": {"remove": 1}}},
                 [("workflow.quick.step.a.prompt", _OUT_OF_REPOSITORY), ("workflow.task.remove", _NOT_A_TEXT_LIST)],
                 id="a flow's prompts come before the next flow's values"),
])
def test_a_workflow_refusal_says_what_is_accepted(document, problems):
    with pytest.raises(ProfileInvalid) as caught:
        read_profile(document)
    assert [(p.key, p.message) for p in caught.value.problems] == problems


def test_workflow_not_a_table_comes_after_check():
    with pytest.raises(ProfileInvalid) as caught:
        read_profile({"workflow": 1, "check": 2})
    assert [(p.key, p.message) for p in caught.value.problems] == [("check", "must be a table"), ("workflow", "must be a table")]


@pytest.mark.parametrize("document, read", [
    pytest.param({}, (None, None, None), id="no resources table leaves the three unset"),
    pytest.param({"resources": {}}, (None, None, None), id="an empty resources table leaves the three unset"),
    pytest.param({"resources": {"gates_max": 2}}, (None, 2, None), id="gates_max = 2 is read"),
    pytest.param({"resources": {"agents_max": 4}}, (4, None, None), id="agents_max alone is read"),
    pytest.param({"resources": {"gate_nice": 15}}, (None, None, 15), id="gate_nice alone is read"),
    pytest.param({"resources": {"agents_max": 4, "gates_max": 2, "gate_nice": 15}}, (4, 2, 15), id="all three are read"),
    pytest.param({"resources": {"gate_nice": 0}}, (None, None, 0), id="gate_nice = 0 is accepted"),
    pytest.param({"resources": {"gate_nice": 19}}, (None, None, 19), id="gate_nice = 19 is accepted"),
    pytest.param({"resources": {"agents_max": 64}}, (64, None, None), id="agents_max = 64 is accepted"),
    pytest.param({"resources": {"gates_max": 1}}, (None, 1, None), id="gates_max = 1 is accepted"),
])
def test_the_resources_table_is_read(document, read):
    profile = read_profile(document)
    assert (profile.agents_max, profile.gates_max, profile.gate_nice) == read


def test_gates_max_alone_changes_nothing_else():
    assert read_profile({"resources": {"gates_max": 2}}) == replace(read_profile({}), gates_max=2)


_ONE_TO_64 = "must be an integer from 1 to 64"
_NICENESS = "must be an integer from 0 to 19"


@pytest.mark.parametrize("document, problems", [
    pytest.param({"resources": {"gates_max": 0}}, [("resources.gates_max", _ONE_TO_64)], id="gates_max = 0 is refused"),
    pytest.param({"resources": {"gates_max": 65}}, [("resources.gates_max", _ONE_TO_64)], id="gates_max = 65 is refused"),
    pytest.param({"resources": {"agents_max": 0}}, [("resources.agents_max", _ONE_TO_64)], id="agents_max = 0 is refused"),
    pytest.param({"resources": {"agents_max": 65}}, [("resources.agents_max", _ONE_TO_64)],
                 id="agents_max = 65 is refused"),
    pytest.param({"resources": {"gate_nice": 20}}, [("resources.gate_nice", _NICENESS)], id="gate_nice = 20 is refused"),
    pytest.param({"resources": {"gate_nice": -1}}, [("resources.gate_nice", _NICENESS)], id="gate_nice = -1 is refused"),
    pytest.param({"resources": {"gates_max": "two"}}, [("resources.gates_max", _ONE_TO_64)],
                 id="a word for gates_max is refused"),
    pytest.param({"resources": {"gates_max": True}}, [("resources.gates_max", _ONE_TO_64)],
                 id="a boolean gates_max is refused"),
    pytest.param({"resources": {"agents_max": 2.0}}, [("resources.agents_max", _ONE_TO_64)],
                 id="a float agents_max is refused"),
    pytest.param({"resources": {"gate_nice": False}}, [("resources.gate_nice", _NICENESS)],
                 id="a boolean gate_nice is refused"),
    pytest.param({"resources": {"mode": "fixed"}}, [("resources.mode", _NOT_A_KEY)],
                 id="an unknown key of resources is refused"),
    pytest.param({"resources": {"gates_max": 0, "mode": "auto"}},
                 [("resources.mode", _NOT_A_KEY), ("resources.gates_max", _ONE_TO_64)],
                 id="an unknown key of resources comes before its bad values"),
    pytest.param({"resources": {"gate_nice": 20, "gates_max": 0, "agents_max": 0}},
                 [("resources.agents_max", _ONE_TO_64), ("resources.gates_max", _ONE_TO_64),
                  ("resources.gate_nice", _NICENESS)],
                 id="the resources values come in the catalogue's order"),
    pytest.param({"resources": 3}, [("resources", "must be a table")], id="resources that is not a table is refused"),
    pytest.param({"resources": [{"gates_max": 0}]}, [("resources", "must be a table")],
                 id="a list is not the resources table"),
])
def test_a_resources_refusal_says_what_is_accepted(document, problems):
    with pytest.raises(ProfileInvalid) as caught:
        read_profile(document)
    assert [(p.key, p.message) for p in caught.value.problems] == problems


def test_resources_not_a_table_comes_between_check_and_workflow():
    with pytest.raises(ProfileInvalid) as caught:
        read_profile({"workflow": 1, "resources": 2, "check": 3})
    assert [(p.key, p.message) for p in caught.value.problems] == [
        ("check", "must be a table"), ("resources", "must be a table"), ("workflow", "must be a table"),
    ]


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
        ("resources.zz", "is not a key of the profile"),
        ("workflow.Bad", _NOT_A_FLOW_NAME),
        ("workflow.zz", "must be a table"),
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
        ("resources.gate_nice", "must be an integer from 0 to 19"),
        ("workflow.task.steps", "must be a list of non-empty strings"),
        ("workflow.task.remove", "must be a list of non-empty strings"),
        ("workflow.task.verify", "must be a boolean"),
        ("workflow.task.step", "must be a table of tables"),
        ("workflow.task.steps", "cannot be combined with remove"),
        ("workflow.quick.step.a.prompt", "must be a relative path with no '..' part"),
    ]


def _refused(setting: Setting) -> object:
    return {
        Whole: "x", Text: 5, OneOf: 5, TextList: "x", RelativePath: "/abs", RelativePathList: ["/abs"], Flag: 1,
        TableOfTables: [],
    }[type(setting.rule)]


def _document(setting: Setting, value: object) -> dict[str, object]:
    parts = ["task" if part == "<flow>" else part for part in setting.name.split(".")]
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
