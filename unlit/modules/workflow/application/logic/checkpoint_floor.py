"""Which agent-phase turn a checkpoint carries a floor for."""

from collections.abc import Mapping
from typing import Any

from unlit.modules.workflow.domain.checkpoint import CheckpointReason, NextTurn
from unlit.modules.workflow.domain.phases import AgentPhase, Workflow

_FLOORED: frozenset[str] = frozenset({"turn", "parked"})


def floor_turn(state: Mapping[str, Any], reason: CheckpointReason, workflow: Workflow) -> NextTurn | None:
    """The agent-phase turn a checkpoint of `reason` names still to run, or `None`.

    Only `turn` and `parked` rows name one; for any other reason `state` is not read. The turn is `NextTurn.of(state)`
    (the turn in flight wins over the queue head); it is `None` when there is no next turn, or when `workflow` has no
    agent phase of that turn's name (the phase is a step, or there is no phase of that name).
    """
    if reason not in _FLOORED:
        return None
    turn = NextTurn.of(state)
    if turn is None:
        return None
    if not any(isinstance(phase, AgentPhase) and phase.name == turn.phase for phase in workflow.phases):
        return None
    return turn
