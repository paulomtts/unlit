import dataclasses
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.journal import JournalLine

_ROW = EventRow(
    seq=9,
    project_id=1,
    run_id="run-a",
    run_seq=2,
    ts=JournalLine.ts_text(datetime(2026, 10, 7, 12, 0, 0, 123456, tzinfo=UTC)),
    kind="attempt_upsert",
    story_id="s",
    card_id="c",
    phase="implement",
    attempt=1,
    schema=1,
    payload={"n": 1},
    source="live",
)


def test_journal_line_is_the_event_as_a_journal_line():
    line = _ROW.journal_line()
    expected = JournalLine(
        seq=2, ts=_ROW.ts, run_id="run-a", event="attempt_upsert", story="s", card="c", phase="implement", attempt=1,
        payload={"n": 1},
    )
    assert (line, JournalLine.ts_text(line.ts)) == (expected, _ROW.ts)


@pytest.mark.parametrize("changes", [
    pytest.param({"kind": "phase_started"}, id="a-kind-outside-event-kind"),
    pytest.param({"run_seq": 0}, id="run-seq-zero"),
    pytest.param({"run_id": ""}, id="an-empty-run-id"),
    pytest.param({"ts": "not a time"}, id="a-ts-that-is-no-time"),
])
def test_journal_line_refuses_what_a_journal_line_refuses(changes: dict[str, object]):
    row = dataclasses.replace(_ROW, **changes)
    with pytest.raises(ValidationError):
        row.journal_line()


def test_an_event_row_is_frozen():
    with pytest.raises(dataclasses.FrozenInstanceError):
        _ROW.seq = 10
