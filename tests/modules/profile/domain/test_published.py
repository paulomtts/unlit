import json

import pytest

from unlit.modules.profile.domain.published import KEYS, PHASES, Key, Profile


def test_the_phases_are_these_eight_in_order():
    assert PHASES == ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review", "resolve")


def test_as_document_has_every_key():
    assert Profile(
        version=1, base_branch=None, max_concurrent=4, isolation="auto", verify_commands=(), harness_timeout=None,
        harness_timeouts=(), specs_dir="docs/superpowers/specs", plans_dir="docs/superpowers/plans",
    ).as_document() == {
        "version": 1,
        "run": {"base_branch": None, "max_concurrent": 4, "isolation": "auto"},
        "verify": {"commands": []},
        "harness": {"timeout": None, "timeouts": {}},
        "docs": {"specs": "docs/superpowers/specs", "plans": "docs/superpowers/plans"},
        "check": {"commands": [], "max_fixes": 2, "protected": []},
    }


def test_as_document_shows_the_check_table():
    document = Profile(
        version=1, base_branch=None, max_concurrent=4, isolation="auto", verify_commands=(), harness_timeout=None,
        harness_timeouts=(), specs_dir="docs/superpowers/specs", plans_dir="docs/superpowers/plans",
        check_commands=("a", "b"), check_max_fixes=3, check_protected=("x/",),
    ).as_document()
    assert document["check"] == {"commands": ["a", "b"], "max_fixes": 3, "protected": ["x/"]}
    assert list(document) == ["version", "run", "verify", "harness", "docs", "check"]


def _profile(**edits) -> Profile:
    return Profile(
        version=1, base_branch=None, max_concurrent=4, isolation="auto", verify_commands=(), harness_timeout=None,
        harness_timeouts=(), specs_dir="docs/superpowers/specs", plans_dir="docs/superpowers/plans", **edits,
    )


@pytest.mark.parametrize("commands, cap", [
    pytest.param(("chk",), 3, id="a profile that names a checker gives its fix cap"),
    pytest.param((), None, id="a profile with no checker gives none"),
])
def test_fix_cap(commands, cap):
    assert _profile(check_commands=commands, check_max_fixes=3).fix_cap == cap


def test_as_document_shows_the_flows_that_wrote_a_key():
    step = {"changelog": {"after": "review"}}
    document = _profile(flows=(
        ("quick", {"name": "quick", "remove": ["spec"]}),
        ("idle", {"name": "idle"}),
        ("task", {"name": "task", "verify": False, "step": step}),
    )).as_document()
    assert document["workflow"] == {"quick": {"remove": ["spec"]}, "task": {"verify": False, "step": step}}
    assert list(document) == ["version", "run", "verify", "harness", "docs", "check", "workflow"]


@pytest.mark.parametrize("flows", [
    pytest.param((), id="no flow"),
    pytest.param((("task", {"name": "task"}), ("quick", {"name": "quick"})), id="flows that wrote no key"),
])
def test_a_profile_without_a_written_flow_has_no_task_edits_and_no_workflow(flows):
    profile = _profile(flows=flows)
    assert profile.task_edits is None
    assert list(profile.as_document()) == ["version", "run", "verify", "harness", "docs", "check"]


_TABLES = ["version", "run", "verify", "harness", "docs", "check"]


@pytest.mark.parametrize("edits, resources", [
    pytest.param({}, None, id="a profile with no resources table has none in its document"),
    pytest.param({"gates_max": 2}, {"agents_max": None, "gates_max": 2, "gate_nice": None},
                 id="a profile with gates_max set shows a resources table"),
    pytest.param({"gate_nice": 15, "gates_max": 2, "agents_max": 4}, {"agents_max": 4, "gates_max": 2, "gate_nice": 15},
                 id="all three are shown in the catalogue's order"),
    pytest.param({"gate_nice": 0}, {"agents_max": None, "gates_max": None, "gate_nice": 0},
                 id="a niceness of zero is set and shows the table"),
])
def test_the_resources_table_is_shown_only_when_a_key_is_set(edits, resources):
    document = _profile(**edits).as_document()
    shown = document.get("resources")
    assert (shown, list(shown or {})) == (resources, list(resources or {}))
    assert list(document) == _TABLES + (["resources"] if resources is not None else [])


def test_the_resources_table_comes_before_the_workflow_table():
    document = _profile(gates_max=2, flows=(("quick", {"name": "quick", "remove": ["spec"]}),)).as_document()
    assert list(document) == [*_TABLES, "resources", "workflow"]




def test_task_edits_and_as_document_are_fresh():
    step = {"a": {"prompt": "p.md"}}
    quick = {"name": "quick", "remove": ["spec"]}
    task = {"name": "task", "steps": ["plan"], "step": step}
    profile = _profile(flows=(("quick", quick), ("task", task)))
    edits = profile.task_edits
    edits["steps"].append("x")
    edits["verify"] = False
    shown = profile.as_document()["workflow"]
    shown["quick"]["remove"].append("y")
    shown["task"]["steps"].append("z")
    shown["task"]["colour"] = 1
    assert (quick, task) == ({"name": "quick", "remove": ["spec"]}, {"name": "task", "steps": ["plan"], "step": step})
    assert profile.task_edits == {"name": "task", "steps": ["plan"], "step": step}
    assert profile.as_document()["workflow"] == {"quick": {"remove": ["spec"]}, "task": {"steps": ["plan"], "step": step}}
    assert (profile.task_edits["step"] is step, profile.as_document()["workflow"]["task"]["step"] is step) == (True, True)


def test_every_key_is_listed_once():
    assert [k.name for k in KEYS] == [
        "version", "run.base_branch", "run.max_concurrent", "run.isolation", "verify.commands", "harness.timeout",
        "harness.timeouts.<phase>", "docs.specs", "docs.plans", "check.commands", "check.max_fixes", "check.protected",
        "resources.agents_max", "resources.gates_max", "resources.gate_nice",
        "workflow.<flow>.steps", "workflow.<flow>.remove", "workflow.<flow>.verify", "workflow.<flow>.step",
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
        Key("check.commands", "list of strings", "[]", "a list of non-empty strings",
            "the checker commands; none means no checker"),
        Key("check.max_fixes", "integer", "2", "an integer from 1 to 5",
            "how many times the fixer may run for one subtask"),
        Key("check.protected", "list of strings", "[]", "a list of non-empty relative paths with no `..` part",
            "what the fixer may not change"),
        Key("resources.agents_max", "integer", "the machine's limit", "an integer from 1 to 64",
            "the most agent steps one run of this repository runs at once"),
        Key("resources.gates_max", "integer", "the machine's limit", "an integer from 1 to 64",
            "the most verification suites one run of this repository runs at once"),
        Key("resources.gate_nice", "integer", "the machine's value", "an integer from 0 to 19",
            "the niceness the commands of suite steps run at"),
        Key("workflow.<flow>.steps", "list of strings",
            "[explore, spec, validate_spec, plan, validate_plan, implement, review]", "a list of non-empty strings",
            "the steps that do the work of a flow, in order"),
        Key("workflow.<flow>.remove", "list of strings", "[]", "a list of non-empty strings",
            "the built-in steps a flow does not run"),
        Key("workflow.<flow>.verify", "boolean", "true", "a boolean",
            "whether the verification suite runs on a flow's subtasks"),
        Key("workflow.<flow>.step", "table of tables", "{}", "a table of tables",
            "what a flow's own steps are, and what changes of its built-in ones"),
    )


def test_a_loaded_prompt_is_shown_by_its_hash_and_size():
    loaded = {"after": "review", "prompt": {"path": "p.md", "text": "Be brief.\n"}, "blocks": False}
    plain = {"after": "plan"}
    wide = {"prompt": {"path": "e.md", "text": "é\n"}}
    step = {"a": loaded, "b": plain, "c": wide}
    profile = _profile(flows=(("task", {"name": "task", "step": step}),))
    document = profile.as_document()
    shown = document["workflow"]["task"]["step"]
    assert shown == {
        "a": {"after": "review", "prompt": {
            "path": "p.md", "sha256": "96fb1c7f068c5ce63e2b45fc4aea602d48d5302be6ca033f3e1f0c7148558a49", "bytes": 10,
        }, "blocks": False},
        "b": {"after": "plan"},
        "c": {"prompt": {
            "path": "e.md", "sha256": "edd3a863872a04239eb29ad4bc12fc892b3d4ae57cc7e786a3697816f8e141c2", "bytes": 3,
        }},
    }
    assert (list(shown["a"]), shown["b"] is plain) == (["after", "prompt", "blocks"], True)
    assert '"text"' not in json.dumps(document)
    assert loaded["prompt"] == {"path": "p.md", "text": "Be brief.\n"}
    assert profile.task_edits["step"] is step
    assert profile.task_edits["step"]["a"]["prompt"]["text"] == "Be brief.\n"


TASK_FLOW = {"name": "task", "steps": ["plan"]}
FAST_FLOW = {"name": "fast", "remove": ["spec"], "verify": False}


@pytest.mark.parametrize("flows, documents", [
    pytest.param((), {}, id="no flow"),
    pytest.param((("task", {"name": "task"}),), {}, id="task wrote no key"),
    pytest.param((("task", TASK_FLOW), ("quick", {"name": "quick"}), ("fast", FAST_FLOW)),
                 {"task": TASK_FLOW, "fast": FAST_FLOW}, id="task and fast wrote keys, quick did not"),
])
def test_flow_documents_are_the_flows_that_wrote_a_key(flows, documents):
    shown = _profile(flows=flows).flow_documents

    assert (shown, list(shown)) == (documents, list(documents))


def test_flow_documents_are_fresh_and_task_edits_is_the_flow_task():
    steps = ["plan"]
    remove = ["spec"]
    profile = _profile(flows=(("task", {"name": "task", "steps": steps}), ("fast", {"name": "fast", "remove": remove})))
    first = profile.flow_documents
    first["task"]["steps"].append("x")
    first["fast"]["remove"].append("y")
    first["fast"]["verify"] = False
    first.pop("task")

    assert (profile.flow_documents, steps, remove) == (
        {"task": {"name": "task", "steps": ["plan"]}, "fast": {"name": "fast", "remove": ["spec"]}}, ["plan"], ["spec"],
    )
    assert profile.flow_documents is not profile.flow_documents


@pytest.mark.parametrize("flows, edits", [
    pytest.param((), None, id="no flow"),
    pytest.param((("quick", {"name": "quick", "verify": False}),), None, id="no flow named task"),
    pytest.param((("fast", FAST_FLOW),), None, id="only fast"),
    pytest.param((("task", {"name": "task"}),), None, id="task wrote no key"),
    pytest.param((("task", {"name": "task", "remove": []}),), {"name": "task", "remove": []},
                 id="task with an empty remove"),
    pytest.param((("quick", {"name": "quick", "verify": False}), ("task", {"name": "task", "steps": ["plan"]})),
                 {"name": "task", "steps": ["plan"]}, id="task beside another flow"),
    pytest.param((("task", TASK_FLOW), ("quick", {"name": "quick"}), ("fast", FAST_FLOW)), TASK_FLOW,
                 id="task and fast"),
])
def test_task_edits_is_the_document_of_the_flow_task(flows, edits):
    profile = _profile(flows=flows)

    assert (profile.task_edits, profile.flow_documents.get("task")) == (edits, edits)
