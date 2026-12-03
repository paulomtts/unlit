"""Contract: what a caller sends to walk one subtask."""

import dataclasses
import typing
from dataclasses import dataclass
from pathlib import Path

from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.contract import AgentSettings, RunPlace, WalkSubtask

FIELDS = ["workflow", "story_id", "subtask", "repo_dir", "run", "agents", "commands", "card", "parent_story",
          "extra_context", "stop", "resume_from"]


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
