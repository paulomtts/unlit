from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class TurnFloor:
    """The turn identity saved beside an agent-phase checkpoint: one row of `checkpoint_floors`, keyed like its
    `checkpoints` row.

    Row-only, outside the journal. Computing it is the runtime's job, not the store's.
    """

    phase: str
    loop: int
    source_run: str
    floor: int


@dataclass(frozen=True)
class Checkpoint:
    """One saved turn of a subtask's agent: a row of `checkpoints`, row-only, outside the journal.

    `agent` is the decoded JSON of the stored text, never the dict the caller handed in.
    """

    run_id: str
    card_id: str
    seq: int
    workflow: str
    digest: str
    reason: str
    agent: dict
    saved_at: datetime
    floor: TurnFloor | None = None
