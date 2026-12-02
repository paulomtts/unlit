from dataclasses import dataclass
from typing import Any

from unlit.modules.runstore.domain.journal import JournalLine


@dataclass(frozen=True)
class EventRow:
    """One row of `events`. `ts` is the text it was stored with; `payload` is the decoded JSON object."""

    seq: int
    project_id: int
    run_id: str
    run_seq: int
    ts: str
    kind: str
    story_id: str | None
    card_id: str | None
    phase: str | None
    attempt: int | None
    schema: int
    payload: dict[str, Any]
    source: str

    def journal_line(self) -> JournalLine:
        """The journal line this event is: its `run_seq` is the line's `seq` and its `kind` the line's `event`; `ts`,
        coordinates and payload are the event's own, unchanged. A field `JournalLine` refuses raises pydantic's
        `ValidationError`."""
        return JournalLine(
            seq=self.run_seq,
            ts=self.ts,
            run_id=self.run_id,
            event=self.kind,
            story=self.story_id,
            card=self.card_id,
            phase=self.phase,
            attempt=self.attempt,
            payload=self.payload,
        )
