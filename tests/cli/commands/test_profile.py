import json
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.profile.contract import (
    Checked,
    Exists,
    Explained,
    Invalid,
    Key,
    Problem,
    Profile,
    Refused,
    Unknown,
    Unreadable,
    Written,
)
from unlit.modules.workflow.contract import (
    DeclarationProblem,
    DescribeWorkflows,
    TaskEditsRefused,
    WorkflowsDescribed,
)

A_KEY = Key("run.isolation", "string", "auto", "auto, bwrap, unshare, none", "how a harness is fenced in")

_DEFAULTS = Profile(
    version=1, base_branch=None, max_concurrent=4, isolation="auto", verify_commands=(), harness_timeout=None,
    harness_timeouts=(), specs_dir="docs/superpowers/specs", plans_dir="docs/superpowers/plans",
)

_EDITED = replace(_DEFAULTS, flows=(("task", {"name": "task", "remove": ["validate_plan"]}),))


@pytest.mark.parametrize("result, shown", [
    pytest.param(Checked(_DEFAULTS, False), '"found": false', id="defaults say no file was found"),
    pytest.param(Checked(_DEFAULTS, True), '"max_concurrent": 4', id="a checked profile shows its values"),
    pytest.param(Invalid((Problem("run.colour", "is not a key of the profile"),)), '"key": "run.colour"',
                 id="an invalid profile shows each bad key"),
    pytest.param(Invalid((Problem("a", "x"), Problem("b", "y"))), '"type": "ProfileInvalid"',
                 id="an invalid profile is an error"),
    pytest.param(Unreadable("line 3: expected a value"), "line 3: expected a value", id="an unreadable file shows the reason"),
])
def test_check(client, result, shown):
    assert shown in client(Mock(check=lambda cmd: result))(["profile", "check"]).output


@pytest.mark.parametrize("result, shown", [
    pytest.param(Explained((A_KEY,)), '"accepts": "auto, bwrap, unshare, none"', id="a key shows what it accepts"),
    pytest.param(Unknown("colour", ("version", "run.isolation")), "run.isolation", id="an unknown key shows the known ones"),
])
def test_explain(client, result, shown):
    assert shown in client(Mock(explain=lambda cmd: result))(["profile", "explain"]).output


@pytest.mark.parametrize("result, shown", [
    pytest.param(Written(Path("unlit.toml")), '"path": "unlit.toml"', id="a written file shows its path"),
    pytest.param(Exists(Path("unlit.toml")), '"type": "ProfileExists"', id="an existing file is reported as kept"),
    pytest.param(Refused("no such folder"), "no such folder", id="a refused write shows the reason"),
])
def test_new(client, result, shown):
    assert shown in client(Mock(new=lambda cmd: result))(["profile", "new"]).output


def test_output_is_one_line_unless_pretty(client):
    run = client(Mock(check=lambda cmd: Checked(_DEFAULTS, False)))
    assert run(["profile", "check"]).output.count("\n") == 1 and run(["profile", "check", "--pretty"]).output.count("\n") > 1


def test_a_folder_is_read_as_its_profile_file(client, tmp_path: Path):
    asked = []
    client(Mock(check=lambda cmd: asked.append(cmd.path) or Unreadable("x")))(["profile", "check", str(tmp_path)])
    assert asked == [tmp_path / "unlit.toml"]


def test_a_file_without_read_permission_reaches_the_controller(client, tmp_path: Path):
    path = tmp_path / "unlit.toml"
    path.write_text("version = 1\n", encoding="utf-8")
    path.chmod(0o000)
    try:
        output = client(Mock(check=lambda cmd: Unreadable("Permission denied")))(["profile", "check", str(path)]).output
    finally:
        path.chmod(0o600)
    assert '"type": "ProfileUnreadable"' in output


@pytest.mark.parametrize("arguments, asked_for", [
    pytest.param(["profile", "new", "{tmp}"], "{tmp}/unlit.toml", id="a folder is asked for its unlit.toml"),
    pytest.param(["profile", "new"], "unlit.toml", id="no folder means the current one"),
    pytest.param(["profile", "new", "nothere"], "nothere/unlit.toml", id="a name that is not a folder is still a folder"),
])
def test_new_asks_for_a_file_in_the_folder(client, tmp_path: Path, arguments, asked_for):
    asked = []
    client(Mock(new=lambda cmd: asked.append(cmd.path) or Refused("x")))([a.replace("{tmp}", str(tmp_path)) for a in arguments])
    assert asked == [Path(asked_for.replace("{tmp}", str(tmp_path)))]


def _checked(profile: Profile) -> Mock:
    return Mock(check=lambda cmd: Checked(profile, True))


def _printed(profile: Profile) -> dict[str, object]:
    return {"ok": True, "data": {"path": "unlit.toml", "found": True, "profile": profile.as_document()}}


def test_check_prints_a_refused_declaration_as_an_invalid_profile(client):
    refused = TaskEditsRefused((DeclarationProblem("remove[0]", "names no step"), DeclarationProblem("", "bad")))
    result = client(_checked(_EDITED), workflow=Mock(describe_workflows=lambda cmd: refused))(["profile", "check"])

    assert (json.loads(result.output), result.exit_code) == ({"ok": False, "error": {
        "type": "ProfileInvalid",
        "message": "2 problems in unlit.toml",
        "problems": [
            {"key": "workflow.task.remove[0]", "message": "names no step"},
            {"key": "workflow.task", "message": "bad"},
        ],
    }}, 1)


def test_check_prints_one_refused_problem_in_the_singular(client):
    refused = TaskEditsRefused((DeclarationProblem("remove[0]", "names no step"),))
    result = client(_checked(_EDITED), workflow=Mock(describe_workflows=lambda cmd: refused))(["profile", "check"])

    assert (json.loads(result.output)["error"]["message"], result.exit_code) == ("1 problem in unlit.toml", 1)


def test_check_of_a_profile_with_no_edits_does_not_ask_the_workflow(client):
    workflow = Mock()
    asked = client(_checked(_DEFAULTS), workflow=workflow)(["profile", "check"])
    unbuilt = client(_checked(_DEFAULTS))(["profile", "check"])

    workflow.describe_workflows.assert_not_called()
    assert [(json.loads(each.output), each.exit_code) for each in (asked, unbuilt)] == [(_printed(_DEFAULTS), 0)] * 2


def test_check_prints_an_accepted_declaration_with_the_profile(client):
    workflow = Mock(describe_workflows=Mock(return_value=WorkflowsDescribed(())))
    result = client(_checked(_EDITED), workflow=workflow)(["profile", "check"])

    assert (json.loads(result.output), result.exit_code) == (_printed(_EDITED), 0)
    assert workflow.describe_workflows.call_count == 1


@pytest.mark.parametrize("commands, cap", [
    pytest.param(("chk",), 3, id="a profile that names a checker is judged with its fix cap"),
    pytest.param((), None, id="a profile with no checker is judged with no cap"),
])
def test_check_asks_with_the_profiles_fix_cap_when_it_names_a_checker(client, commands, cap):
    profile = replace(_EDITED, check_commands=commands, check_max_fixes=3)
    workflow = Mock(describe_workflows=Mock(return_value=WorkflowsDescribed(())))
    client(_checked(profile), workflow=workflow)(["profile", "check"])

    workflow.describe_workflows.assert_called_once_with(DescribeWorkflows(max_fixes=cap, task_edits=profile.task_edits))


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
    shown = client(Mock(check=lambda cmd: result), workflow=workflow)(["profile", "check"])

    workflow.describe_workflows.assert_not_called()
    assert (json.loads(shown.output), shown.exit_code) == (printed, 1)


_FLOWED = replace(_DEFAULTS, flows=(
    ("task", {"name": "task", "remove": ["validate_plan"]}),
    ("quick", {"name": "quick"}),
    ("fast", {"name": "fast", "remove": ["spec"]}),
))
_TASK_REFUSED = TaskEditsRefused((DeclarationProblem("remove[0]", "names no step"),))
_FAST_REFUSED = TaskEditsRefused((DeclarationProblem("", "bad"), DeclarationProblem("remove[0]", "names no step")))
_ACCEPTED = WorkflowsDescribed(())


@pytest.mark.parametrize("answers, printed, code", [
    pytest.param({"task": _TASK_REFUSED, "fast": _FAST_REFUSED}, {"ok": False, "error": {
        "type": "ProfileInvalid",
        "message": "3 problems in unlit.toml",
        "problems": [
            {"key": "workflow.task.remove[0]", "message": "names no step"},
            {"key": "workflow.fast", "message": "bad"},
            {"key": "workflow.fast.remove[0]", "message": "names no step"},
        ],
    }}, 1, id="both refused, task's problems first"),
    pytest.param({"task": _ACCEPTED, "fast": _FAST_REFUSED}, {"ok": False, "error": {
        "type": "ProfileInvalid",
        "message": "2 problems in unlit.toml",
        "problems": [
            {"key": "workflow.fast", "message": "bad"},
            {"key": "workflow.fast.remove[0]", "message": "names no step"},
        ],
    }}, 1, id="task accepted, fast refused"),
    pytest.param({"task": _ACCEPTED, "fast": _ACCEPTED}, _printed(_FLOWED), 0, id="both accepted"),
])
def test_check_judges_every_flow(client, answers, printed, code):
    workflow = Mock(describe_workflows=Mock(side_effect=lambda cmd: answers[cmd.task_edits["name"]]))

    result = client(_checked(_FLOWED), workflow=workflow)(["profile", "check"])

    assert [each.args for each in workflow.describe_workflows.call_args_list] == [
        (DescribeWorkflows(task_edits={"name": "task", "remove": ["validate_plan"]}),),
        (DescribeWorkflows(task_edits={"name": "fast", "remove": ["spec"]}),),
    ]
    assert (json.loads(result.output), result.exit_code) == (printed, code)
