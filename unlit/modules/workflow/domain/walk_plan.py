"""What the engine needs to walk one subtask."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from unlit.modules.workflow.domain.run_state import RunDeps


@dataclass(frozen=True)
class WalkPlan:
    """What the engine needs to walk one subtask.

    `deps` are the run's dependencies; `deps.compiled` is `None` until the engine compiles the workflow. `binding` is
    the seed binding table. `agent_name` names a fresh walk's agent. `saved_agent` is the saved agent state
    (`Agent.to_dict()`) to continue from, or `None` for a fresh walk. `stale_name` is a name to free before the agent
    is built, or `None`. `launcher_timeout` gives the run's launcher seconds for an agent phase, by name; `None` keeps
    the declared timeouts.
    """

    deps: RunDeps
    binding: Mapping[str, Any]
    agent_name: str
    saved_agent: Mapping[str, Any] | None
    stale_name: str | None
    launcher_timeout: Callable[[str], float] | None
