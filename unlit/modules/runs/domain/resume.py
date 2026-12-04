from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal

MILESTONE_WORKFLOW = "milestone"
"""The `workflow` of a milestone run's `Run` row."""

CARD_WORKFLOW = "task"
"""The `workflow` of a card run's `Run` row."""

REOPENED_STATUSES = ("stopped", "escalated", "started")
"""The subtask statuses a resume records `started` again."""


@dataclass(frozen=True)
class OpenCard:
    """One card a resume may continue: `card_id`, and `workflow`, the workflow whose digest the card's checkpoint must
    match."""

    card_id: str
    workflow: Literal["task", "integrate"]


@dataclass(frozen=True)
class RunCheckpoint:
    """What a resume reads of one saved checkpoint of the card `card_id` in the run `run_id`.

    `seq` orders the card's checkpoints in the run; `workflow` and `digest` name the workflow and its digest it was saved
    under; `reason` is why it was saved (`turn`, `parked`, `done` or `escalated`); `agent` is the agent's state as saved.
    Equal by value.
    """

    run_id: str
    card_id: str
    seq: int
    workflow: str
    digest: str
    reason: str
    agent: Mapping[str, Any]
