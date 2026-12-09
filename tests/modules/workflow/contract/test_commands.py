"""Contract: what a caller sends to walk one subtask."""

import dataclasses
import typing
from dataclasses import dataclass
from pathlib import Path

import pytest

from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.contract import (
    AgentSettings,
    CheckRef,
    CheckWorktree,
    EnsureWorktree,
    MeasureMerge,
    MergeTip,
    RefreshRepository,
    RunGit,
    RunPlace,
    SetCardStatus,
    WalkSubtask,
)

FIELDS = ["workflow", "story_id", "subtask", "repo_dir", "run", "agents", "commands", "card", "parent_story",
          "extra_context", "stop", "resume_from",
          "check_commands", "max_fixes", "protected", "task_edits"]


@dataclass(frozen=True)
class Subtask:
    card_id: str = "card-1"
    branch: str = "m1/task-9"
    base_branch: str = "main"
    worktree_path: Path | None = None


def a_command(**changes) -> WalkSubtask:
    return WalkSubtask("task", "b4c2c86a", Subtask(), Path("/abs/repo"), RunPlace("run-1", Path("/d/runs/run-1")),
                       AgentSettings("direct"), **changes)


def test_walk_subtask_defaults():
    first, second = a_command(), a_command()
    agents, other_agents = AgentSettings("direct"), AgentSettings("direct")

    assert (first.commands, first.card, first.parent_story, first.extra_context, first.stop, first.resume_from) == (
        (), None, None, {}, None, None)
    assert first.extra_context is not second.extra_context
    assert (agents.launcher_mode, agents.harness_map, agents.harness_timeout, agents.harness_timeouts,
            agents.max_limit_wait_hours) == ("direct", {}, None, {}, 0.0)
    assert (agents.harness_map is not other_agents.harness_map,
            agents.harness_timeouts is not other_agents.harness_timeouts) == (True, True)


def test_walk_subtask_takes_a_stop_signal_and_no_other_stop():
    stop = StopSignal()

    names = [each.name for each in dataclasses.fields(WalkSubtask)]

    assert names == FIELDS
    assert [name for name in names if "stop" in name] == ["stop"]
    assert typing.get_type_hints(WalkSubtask)["stop"] == StopSignal | None
    assert a_command(stop=stop).stop is stop


STEP_COMMANDS = [
    pytest.param(lambda: RunGit(Path("/abs/repo"), ("remote",)), id="run git"),
    pytest.param(lambda: CheckRef(Path("/abs/repo"), "refs/heads/main"), id="check a ref"),
    pytest.param(lambda: RefreshRepository(Path("/abs/repo")), id="refresh a repository"),
    pytest.param(lambda: EnsureWorktree("m1/task-9", "main", Path("/abs/wt"), Path("/abs/repo")), id="ensure a worktree"),
    pytest.param(lambda: MergeTip(Path("/abs/repo"), Path("/abs/wt"), "m5-integrate", "main", "m5/story-a"), id="merge a tip"),
    pytest.param(lambda: MeasureMerge(Path("/abs/wt")), id="measure a merge"),
    pytest.param(lambda: SetCardStatus(Path("/abs/repo"), "c1", "done"), id="set a card status"),
]


@pytest.mark.parametrize("make", STEP_COMMANDS)
def test_a_step_command_compares_by_value(make):
    assert make() == make()


@pytest.mark.parametrize("make", STEP_COMMANDS)
def test_a_step_command_is_frozen(make):
    command = make()
    first = dataclasses.fields(command)[0].name

    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(command, first, None)


def test_ensure_worktree_does_not_fast_forward_unless_asked():
    assert EnsureWorktree("m1/task-9", "main", Path("/abs/wt"), Path("/abs/repo")).fast_forward is False


def test_step_commands_differ_by_any_field():
    assert (RunGit(Path("/abs/repo"), ("remote",)) != RunGit(Path("/abs/repo"), ("worktree", "prune")),
            CheckRef(Path("/abs/repo"), "a") != CheckRef(Path("/abs/other"), "a"),
            EnsureWorktree("b", "main", Path("/w"), Path("/r")) != EnsureWorktree("b", "main", Path("/w"), Path("/r"), True),
            MergeTip(Path("/r"), Path("/w"), "i", "main", "t") != MergeTip(Path("/r"), Path("/w"), "i", "main", "u"),
            MeasureMerge(Path("/w")) != MeasureMerge(Path("/v"))) == (True, True, True, True, True)


def test_a_walk_has_no_checker_by_default():
    assert a_command().check_commands == ()


def test_a_walk_names_three_workflows():
    assert typing.get_args(typing.get_type_hints(WalkSubtask)["workflow"]) == ("task", "integrate", "repair")


def test_a_walk_caps_fixes_at_two_and_protects_no_path_by_default():
    command = a_command(check_commands=("chk",))
    hints = typing.get_type_hints(WalkSubtask)

    assert (command.check_commands, command.max_fixes, command.protected) == (("chk",), 2, ())
    assert (hints["check_commands"], hints["max_fixes"], hints["protected"]) == (tuple[str, ...], int, tuple[str, ...])


def test_a_walk_validates_no_checker_value_and_compares_them_by_value():
    command = a_command(check_commands=("chk",), max_fixes=0, protected=("../out",))

    assert command == a_command(check_commands=("chk",), max_fixes=0, protected=("../out",))
    assert command != a_command(check_commands=("chk",), max_fixes=1, protected=("../out",))
    with pytest.raises(dataclasses.FrozenInstanceError):
        command.max_fixes = 3  # type: ignore[misc]


def test_a_check_protects_no_path_by_default():
    assert CheckWorktree(Path("/abs/wt"), ("chk",)).protected == ()


def test_a_walk_carries_no_flow_by_default():
    assert a_command().task_edits is None
    assert a_command(task_edits={"verify": False}) != a_command()
