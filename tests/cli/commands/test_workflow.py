import json
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.profile.contract import Checked, CheckProfile, Invalid, Problem, Profile, Unreadable
from unlit.modules.workflow.contract import (
    DeclarationProblem,
    ExplainTask,
    FlowLine,
    LeftOut,
    TaskEditsRefused,
    TaskExplained,
)

_DEFAULTS = Profile(
    version=1, base_branch=None, max_concurrent=4, isolation="auto", verify_commands=(), harness_timeout=None,
    harness_timeouts=(), specs_dir="docs/superpowers/specs", plans_dir="docs/superpowers/plans",
)
_BARE_TASK = replace(_DEFAULTS, flows=(("task", {"name": "task"}),))
_BARE_QUICK = replace(_DEFAULTS, flows=(("quick", {"name": "quick"}),))
_QUICK_DOCUMENT = {"name": "quick", "remove": ["plan"]}
_TASK_DOCUMENT = {"name": "task", "remove": ["validate_plan"]}
_TWO = replace(_DEFAULTS, flows=(("task", dict(_TASK_DOCUMENT)), ("quick", dict(_QUICK_DOCUMENT))))

_ENGINE = FlowLine("worktree", "engine", "ensure_worktree", None, None, None, (), True, None, (), None)
_AGENT = FlowLine("spec", "agent", "spec_author", "built-in", "opus", 12.5, ("card", "repo_docs"), True, None,
                  ("no_plan",), "Write the spec.\n")
_COMMAND = FlowLine("lint", "command", "ruff check && xarch check", None, None, None, (), False, "implement", (), None)

_ENGINE_SHOWN = {"name": "worktree", "kind": "engine", "does": "ensure_worktree", "prompt": None, "model": None,
                 "minutes": None, "inputs": [], "blocks": True, "on_fail": None, "notes": []}
_AGENT_SHOWN = {"name": "spec", "kind": "agent", "does": "spec_author", "prompt": "built-in", "model": "opus",
                "minutes": 12.5, "inputs": ["card", "repo_docs"], "blocks": True, "on_fail": None, "notes": ["no_plan"]}
_COMMAND_SHOWN = {"name": "lint", "kind": "command", "does": "ruff check && xarch check", "prompt": None, "model": None,
                  "minutes": None, "inputs": [], "blocks": False, "on_fail": "implement", "notes": []}
_KEYS = ["name", "kind", "does", "prompt", "model", "minutes", "inputs", "blocks", "on_fail", "notes"]

_BUILT_IN = TaskExplained((_ENGINE, _AGENT, _COMMAND), (), (), "d" * 64)
_QUICK = TaskExplained((_ENGINE, _AGENT), (LeftOut("validate_plan", "plan"),), ("a warning",), "q" * 64)


def _profile(profile: Profile) -> Mock:
    return Mock(check=Mock(return_value=Checked(profile, True)))


def _workflow(answer: object) -> Mock:
    return Mock(explain_task=Mock(return_value=answer))


@pytest.mark.parametrize("checked", [
    pytest.param(Checked(_DEFAULTS, False), id="no file"),
    pytest.param(Checked(_DEFAULTS, True), id="a file with no workflow table"),
    pytest.param(Checked(_BARE_TASK, True), id="a task table that wrote no key"),
])
def test_show_prints_the_built_in_flow_of_a_repository_with_no_table(client, checked):
    workflow = _workflow(_BUILT_IN)

    printed = json.loads(client(Mock(check=Mock(return_value=checked)), workflow=workflow)(["workflow", "show"]).output)

    workflow.explain_task.assert_called_once_with(ExplainTask(max_fixes=None, task_edits=None))
    assert printed == {"ok": True, "data": {
        "workflow": "task", "digest": "d" * 64, "flow": [_ENGINE_SHOWN, _AGENT_SHOWN, _COMMAND_SHOWN],
        "left_out": [], "warnings": [],
    }}
    assert (list(printed["data"]), [list(line) for line in printed["data"]["flow"]]) == (
        ["workflow", "digest", "flow", "left_out", "warnings"], [_KEYS] * 3,
    )


@pytest.mark.parametrize("profile, asked", [
    pytest.param(replace(_TWO, check_commands=("chk",), check_max_fixes=3),
                 ExplainTask(max_fixes=3, task_edits=_QUICK_DOCUMENT), id="a profile with a checker asks with its fix cap"),
    pytest.param(_TWO, ExplainTask(max_fixes=None, task_edits=_QUICK_DOCUMENT), id="a profile with no checker asks with none"),
])
def test_show_prints_a_named_flow(client, profile, asked):
    workflow = _workflow(_QUICK)

    printed = json.loads(client(_profile(profile), workflow=workflow)(["workflow", "show", "quick"]).output)

    workflow.explain_task.assert_called_once_with(asked)
    assert printed == {"ok": True, "data": {
        "workflow": "quick", "digest": "q" * 64, "flow": [_ENGINE_SHOWN, _AGENT_SHOWN],
        "left_out": [{"step": "validate_plan", "needs": "plan"}], "warnings": ["a warning"],
    }}


@pytest.mark.parametrize("arguments, asked_for", [
    pytest.param(["workflow", "show"], "unlit.toml", id="no path means unlit.toml here"),
    pytest.param(["workflow", "show", "--path", "{tmp}"], "{tmp}/unlit.toml", id="a folder is read as its unlit.toml"),
    pytest.param(["workflow", "show", "--path", "{tmp}/absent.toml"], "{tmp}/absent.toml",
                 id="a missing file is asked for as it is"),
])
def test_show_asks_the_profile_for_the_file_it_is_given(client, tmp_path: Path, arguments, asked_for):
    profile = Mock(check=Mock(return_value=Unreadable("x")))

    client(profile)([each.replace("{tmp}", str(tmp_path)) for each in arguments])

    profile.check.assert_called_once_with(CheckProfile(Path(asked_for.replace("{tmp}", str(tmp_path)))))


def test_show_with_pretty_prints_the_same_envelope_indented(client):
    run = client(_profile(_DEFAULTS), workflow=_workflow(_BUILT_IN))

    plain = run(["workflow", "show"]).output
    pretty = run(["workflow", "show", "--pretty"]).output

    assert (plain.count("\n"), pretty.count("\n") > 1, json.loads(pretty)) == (1, True, json.loads(plain))
    assert pretty.splitlines()[1].startswith('  "ok"')


@pytest.mark.parametrize("line, shown", [
    pytest.param(_AGENT, {**_AGENT_SHOWN, "text": "Write the spec.\n"}, id="an agent phase prints its text"),
    pytest.param(_ENGINE, {**_ENGINE_SHOWN, "text": None}, id="an engine phase prints a null text"),
])
def test_show_step_prints_the_text_the_step_runs_with(client, line, shown):
    printed = json.loads(client(_profile(_DEFAULTS), workflow=_workflow(_BUILT_IN))(
        ["workflow", "show", "--step", line.name]).output)

    assert (printed, list(printed["data"])) == ({"ok": True, "data": shown}, [*_KEYS, "text"])


@pytest.mark.parametrize("profile, arguments, error", [
    pytest.param(_TWO, ["workflow", "show", "nope"],
                 {"type": "UnknownWorkflow", "message": "'nope' names no workflow of unlit.toml; it has: quick, task"},
                 id="an unknown flow lists the file's flows, sorted"),
    pytest.param(_DEFAULTS, ["workflow", "show", "nope"],
                 {"type": "UnknownWorkflow", "message": "'nope' names no workflow of unlit.toml; it has: none"},
                 id="an unknown flow of a file with none says none"),
    pytest.param(_BARE_QUICK, ["workflow", "show", "quick"],
                 {"type": "UnknownWorkflow", "message": "'quick' names no workflow of unlit.toml; it has: none"},
                 id="a flow table with no key is no flow"),
])
def test_show_refuses_an_unknown_flow(client, profile, arguments, error):
    workflow = Mock()

    printed = json.loads(client(_profile(profile), workflow=workflow)(arguments).output)

    workflow.explain_task.assert_not_called()
    assert printed == {"ok": False, "error": error}


def test_show_refuses_an_unknown_step(client):
    printed = json.loads(client(_profile(_DEFAULTS), workflow=_workflow(_BUILT_IN))(
        ["workflow", "show", "--step", "nope"]).output)

    assert printed == {"ok": False, "error": {
        "type": "UnknownStep", "message": "'nope' names no step of the workflow task; it has: worktree, spec, lint",
    }}


_TWO_REFUSED = TaskEditsRefused((DeclarationProblem("", "bad"), DeclarationProblem("remove[0]", "names no step")))
_ONE_REFUSED = TaskEditsRefused((DeclarationProblem("remove[0]", "names no step"),))


@pytest.mark.parametrize("arguments, answer, error", [
    pytest.param(["workflow", "show", "quick"], _TWO_REFUSED, {
        "type": "ProfileInvalid", "message": "2 problems in unlit.toml", "problems": [
            {"key": "workflow.quick", "message": "bad"},
            {"key": "workflow.quick.remove[0]", "message": "names no step"},
        ]}, id="a refused flow keys each problem under its name"),
    pytest.param(["workflow", "show", "quick"], _ONE_REFUSED, {
        "type": "ProfileInvalid", "message": "1 problem in unlit.toml", "problems": [
            {"key": "workflow.quick.remove[0]", "message": "names no step"},
        ]}, id="one problem is singular"),
    pytest.param(["workflow", "show"], _ONE_REFUSED, {
        "type": "ProfileInvalid", "message": "1 problem in unlit.toml", "problems": [
            {"key": "workflow.task.remove[0]", "message": "names no step"},
        ]}, id="the default task refused"),
    pytest.param(["workflow", "show", "quick", "--step", "spec"], _ONE_REFUSED, {
        "type": "ProfileInvalid", "message": "1 problem in unlit.toml", "problems": [
            {"key": "workflow.quick.remove[0]", "message": "names no step"},
        ]}, id="a refused flow wins over the step"),
])
def test_show_prints_a_refused_flow_as_problems(client, arguments, answer, error):
    printed = json.loads(client(_profile(_TWO), workflow=_workflow(answer))(arguments).output)

    assert printed == {"ok": False, "error": error}


@pytest.mark.parametrize("result, printed", [
    pytest.param(
        Invalid((Problem("run.colour", "is not a key of the profile"),)),
        {"ok": False, "error": {"type": "ProfileInvalid", "message": "1 problem in unlit.toml",
                                "problems": [{"key": "run.colour", "message": "is not a key of the profile"}]}},
        id="an invalid profile",
    ),
    pytest.param(
        Unreadable("line 3: expected a value"),
        {"ok": False, "error": {"type": "ProfileUnreadable", "message": "line 3: expected a value"}},
        id="an unreadable profile",
    ),
])
def test_an_invalid_or_unreadable_profile_does_not_ask_the_workflow(client, result, printed):
    workflow = Mock()

    shown = client(Mock(check=lambda cmd: result), workflow=workflow)(["workflow", "show", "quick", "--step", "spec"])

    workflow.explain_task.assert_not_called()
    assert json.loads(shown.output) == printed
