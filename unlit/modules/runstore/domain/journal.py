from datetime import datetime
from typing import Any, Literal, get_args

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

JOURNAL_NAME = "journal.jsonl"
"""The file name of a run's journal in the run's folder."""

NodeKind = Literal["run_upsert", "story_upsert", "subtask_upsert", "phase_upsert", "attempt_upsert"]
"""The event kinds that each record one node of the run tree."""

NoticeKind = Literal["warning", "governor_limit", "step_cost"]
"""The event kinds a run records as notices: a warning, a governor limit, a step cost."""

EventKind = Literal[
    NodeKind,
    "control_requested",
    "control_handled",
    "lease_acquired",
    "lease_taken_over",
    "claim_conflict",
    NoticeKind,
]
"""Every kind of event a run records. The five `*_upsert`s (`NODE_KINDS`) each record one node of the run tree: a status
transition is the same node recorded again with a new status. Five more record lease and control facts, and the three
notices (`NOTICE_KINDS`) record a warning, a governor limit or a step cost. These eight are recorded in the `events`
table only: no tree reader folds them, and none is ever written to a journal file."""

NODE_KINDS: frozenset[str] = frozenset(get_args(NodeKind))
"""The event kinds that upsert one node of the run tree: the only events `replay` folds. Other kinds may be recorded for
a run; no tree reader reads them."""

NOTICE_KINDS: frozenset[str] = frozenset(get_args(NoticeKind))
"""The event kinds a run records as notices: a warning, a governor limit, a step cost. None is a node kind; their
payloads are their callers' to shape."""

_TS: TypeAdapter[datetime] = TypeAdapter(datetime)

_EVENT_KINDS: frozenset[str] = frozenset(get_args(EventKind))


class _UnknownEventLine(BaseModel):
    """What a line with an unrecognised `event` must still carry: its `seq`.

    A newer `unlit` may have journalled an event kind this version's `EventKind` does not list. Such a line is skipped,
    but only one that still carries a positive `seq`: a line with no usable `seq` is an error whatever its event. Every
    other field belongs to a schema this version does not know and is ignored.
    """

    model_config = ConfigDict(extra="ignore")

    seq: int = Field(gt=0)


class JournalLine(BaseModel):
    """The envelope around one journalled event.

    `extra="forbid"` for the same reason the run records use it: an envelope from an older schema must fail loudly
    rather than lose a coordinate.
    """

    model_config = ConfigDict(extra="forbid")

    seq: int = Field(gt=0)
    ts: datetime
    run_id: str = Field(min_length=1)
    event: EventKind
    story: str | None = None
    card: str | None = None
    phase: str | None = None
    attempt: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def from_record(cls, record: object) -> "JournalLine | None":
        """One decoded JSON value read as a journal line: `None` for a line whose `event` is a string outside
        `EventKind`, which must still carry a positive `seq` and whose every other field is ignored; any other value
        validated as a `JournalLine`, so a missing or non-string `event`, a non-object value, or an unknown envelope
        key on a known event raises `pydantic.ValidationError`."""
        if isinstance(record, dict) and isinstance(record.get("event"), str) and record["event"] not in _EVENT_KINDS:
            _UnknownEventLine.model_validate(record)
            return None
        return cls.model_validate(record)

    @staticmethod
    def ts_text(ts: datetime) -> str:
        """`ts` as a `JournalLine` writes it in JSON mode, e.g. `2026-10-07T05:48:08.123456Z`, and a whole second with no
        fraction, `2026-10-07T05:48:08Z`; a `JournalLine` reads it back to `ts`."""
        return _TS.dump_python(ts, mode="json")
