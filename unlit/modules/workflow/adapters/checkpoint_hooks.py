"""The checkpoint hooks of a running subtask's agent.

`before_turn` and `on_pause` are registered on import and fire for every agent tagged `subtask`. They find their run
through `current_run` and do nothing when none is set. `pygents`' hook registry is process-wide and keyed on the
function's name, so they are registered there as `before_turn` and `on_pause`.
"""

from typing import Any

from pygents import AgentHook, hook

from unlit.modules.workflow.adapters.current_run import current_run
from unlit.modules.workflow.domain.checkpoint import CheckpointReason, NextTurn
from unlit.modules.workflow.domain.errors import EngineError, Parked


class CheckpointHooks:
    """The checkpoint writer's entry, `save`, and the two `pygents` hooks that call it."""

    @staticmethod
    def save(agent: Any, reason: CheckpointReason) -> None:
        """Save `agent`'s state (`agent.to_dict()`) for `reason` through the running subtask's checkpoint writer. With
        no run set, or a run with no writer, nothing is saved and `agent` is not read. The writer's errors propagate."""
        deps = current_run.get(None)
        if deps is None or deps.checkpoints is None:
            return
        deps.checkpoints.save(deps, agent.to_dict(), reason)

    @staticmethod
    @hook(AgentHook.BEFORE_TURN, tags={"subtask"})
    async def before_turn(agent: Any) -> None:
        """Save the agent as a `turn` checkpoint before each turn runs: its saved next turn is the turn about to run."""
        CheckpointHooks.save(agent, "turn")

    @staticmethod
    @hook(AgentHook.ON_PAUSE, tags={"subtask"})
    async def on_pause(agent: Any) -> None:
        """With a run set: save the agent as a `parked` checkpoint, then raise `Parked` naming the phase of its next
        turn, which did not run; the raise ends `agent.run()`. With no turn to run, `EngineError("paused with no turn
        to run")` after the save. With no run set: nothing is read, saved or raised."""
        if current_run.get(None) is None:
            return
        head = NextTurn.of(agent.to_dict())
        CheckpointHooks.save(agent, "parked")
        if head is None:
            raise EngineError("paused with no turn to run")
        raise Parked(head.phase)
