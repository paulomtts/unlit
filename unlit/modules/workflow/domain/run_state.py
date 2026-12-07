"""The dependencies of a running subtask, reachable by the compiled tools through `current_run`."""

from collections.abc import Callable, Mapping
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any

from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.domain.adoption import Adoption
from unlit.modules.workflow.domain.prompt import RenderedPrompt


@dataclass
class RunDeps:
    """What the compiled tools of a running subtask read: its workflow, store, story, subtask, agent runner, step runner,
    prompt renderer, turn allowance, clock, checkpoint writer and cut ref.

    `warnings` and `skipped` start as new empty lists of this instance's own.
    """

    workflow: Any
    store: Any
    story_id: str
    subtask: Any
    agent_runner: Any
    """The run's agent runner: an object with `run(phase, context, rendered)`, and optionally `adopt(phase, context, *,
    source_run, floor)` (the run's `AgentRunnerService`); `None` when the run has none."""
    clock: Callable[[], Any]
    stop: StopSignal | None = None
    """The run's only stop, or `None` when the run has none."""
    warnings: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    running: str | None = None
    """The phase whose tool was entered last, or `None` before any was."""
    adopt: Adoption | None = None
    """The floor carried from the resume checkpoint, until `take_adoption` consumes it."""
    compiled: Any = None
    """The run's own compilation, whose turns the tools build; `None` means the workflow's shared one."""
    checkpoints: Any = None
    """The run's checkpoint writer: an object with `save(deps, state, reason)`, the run's `CheckpointService`; `None`
    writes no checkpoint."""
    steps: Any = None
    """The run's step runner: an object with `run(phase, table)` returning a `StepOutcome` (the run's
    `StepRunnerService`); `None` when the run has none."""
    render: Callable[[Any, Mapping[str, Any]], RenderedPrompt] | None = None
    """The run's prompt renderer (`render_prompt`): the prompt of a phase from its binding table; `None` when the run
    has none."""
    turn_allowance: float = 0.0
    """The seconds every agent turn's timeout grows by, so the agent runner's usage-limit waits fit inside the turn."""
    cut_ref: Callable[..., str] | None = None
    """`cut_ref(base=<base branch>)` is the ref the subtask's branch is cut from, which a prompt that takes `base_branch`
    names; `None` names the base branch itself."""

    def take_adoption(self, phase: str, loop: int) -> Adoption | None:
        """The carried adoption when it is for `(phase, loop)`, else `None`; `adopt` is `None` afterwards in every case."""
        carried, self.adopt = self.adopt, None
        if carried is not None and (carried.phase, carried.loop) == (phase, loop):
            return carried
        return None


current_run: ContextVar[RunDeps] = ContextVar("current_run")
"""The running subtask's `RunDeps`: unset until a caller sets it, and seen by every task started after the set."""
