"""Which turn an agent's saved state runs next, and one checkpoint of a subtask's agent as written."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Literal, Self

from unlit.modules.workflow.domain.adoption import Adoption

CheckpointReason = Literal["turn", "parked", "done", "escalated"]
"""Why a checkpoint was written: before a turn, at a stop, or after the run, done or escalated."""


@dataclass(frozen=True)
class NextTurn:
    """The turn an agent's saved state runs next: its phase and its loop."""

    phase: str
    loop: int

    @classmethod
    def of(cls, state: Mapping[str, Any]) -> Self | None:
        """The next turn of `state`, an agent's state as `Agent.to_dict()` gives it: the turn in flight
        (`current_turn`) when set, else the head of `queue`, else `None`; a missing key counts as empty. A turn without
        `kwargs.phase` or `kwargs.loop` raises `KeyError`."""
        turn = state.get("current_turn") or next(iter(state.get("queue") or ()), None)
        if turn is None:
            return None
        return cls(turn["kwargs"]["phase"], turn["kwargs"]["loop"])


@dataclass(frozen=True)
class CheckpointRecord:
    """One checkpoint of a subtask's agent as written: the workflow's name and digest, why it was written, the agent's
    state, when it was saved, and `floor`, the agent-phase turn still to run with its attempt floor. `floor` is `None`
    on `done` and `escalated` rows, and on any row that names no agent-phase turn."""

    workflow: str
    digest: str
    reason: CheckpointReason
    agent: dict[str, Any]
    saved_at: datetime
    floor: Adoption | None
