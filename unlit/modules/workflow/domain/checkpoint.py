"""Which turn an agent's saved state runs next, one checkpoint of a subtask's agent as written, and one as the run's
store holds it."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Literal, Self

from unlit.modules.workflow.domain.adoption import Adoption
from unlit.modules.workflow.domain.context_codec import SUBTASK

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


@dataclass(frozen=True)
class SavedCheckpoint:
    """One checkpoint as the run's store holds it: the run and the card it belongs to, its sequence number, and the
    checkpoint itself."""

    run_id: str
    card_id: str
    seq: int
    checkpoint: CheckpointRecord

    def kept_commands(self) -> list[str] | None:
        """The verification commands the saved walk keeps: the `commands` of the first pool item whose id is `SUBTASK`,
        as a new list. `None` when the saved state holds no pool, no list of items, no such item, a content that is not
        a mapping, no `commands`, or `commands` that are not a list. Never raises on a malformed state; reads nothing
        else."""
        pool = self.checkpoint.agent.get("context_pool")
        items = pool.get("items") if isinstance(pool, Mapping) else None
        if not isinstance(items, list):
            return None
        for item in items:
            if not isinstance(item, Mapping) or item.get("id") != SUBTASK:
                continue
            content = item.get("content")
            commands = content.get("commands") if isinstance(content, Mapping) else None
            return list(commands) if isinstance(commands, list) else None
        return None
