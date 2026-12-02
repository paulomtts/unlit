from pathlib import Path

import pytest

from unlit.modules.runstore.application.logic.events import check_events_request, event_line, events_payload
from unlit.modules.runstore.domain.errors import CliError
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.events_read import EventsRead

HERE = Path(".")


def _request(**given: object) -> dict[str, object]:
    """`check_events_request`'s arguments: run `run-a`'s bare form, with `given` replacing any of them."""
    return {
        "run_id": "run-a", "escalations": False, "project": None, "after_seq": None, "limit": None, "tail": None,
        "before_seq": None, **given,
    }


def _no_run(**given: object) -> dict[str, object]:
    return _request(run_id=None, **given)


def _escalations(**given: object) -> dict[str, object]:
    return _request(run_id=None, escalations=True, **given)


LIMIT_ZERO = "--limit must be at least 1, got 0"
TAIL_AFTER = "--tail cannot be combined with --after-seq"
BEFORE_AFTER = "--before-seq cannot be combined with --after-seq"
NEEDS_RUN = "RUN is required unless --escalations is given"
PROJECT_ALONE = "--project requires --escalations"
WITH_RUN = "--escalations cannot be combined with RUN"
ESC_TAIL = "--escalations cannot be combined with --tail"


@pytest.mark.parametrize("request_, message", [
    pytest.param(_request(limit=0), LIMIT_ZERO, id="limit-zero"),
    pytest.param(_request(limit=-1), "--limit must be at least 1, got -1", id="limit-negative"),
    pytest.param(_request(after_seq=-1), "--after-seq must be 0 or more, got -1", id="after-seq-negative"),
    pytest.param(_request(tail=0), "--tail must be at least 1, got 0", id="tail-zero"),
    pytest.param(_request(tail=-1), "--tail must be at least 1, got -1", id="tail-negative"),
    pytest.param(_request(before_seq=0), "--before-seq must be at least 1, got 0", id="before-seq-zero"),
    pytest.param(_request(before_seq=-5), "--before-seq must be at least 1, got -5", id="before-seq-negative"),
    pytest.param(_request(tail=5, after_seq=3), TAIL_AFTER, id="tail-after-seq"),
    pytest.param(_request(tail=5, after_seq=0), TAIL_AFTER, id="tail-after-seq-zero"),
    pytest.param(_request(tail=5, before_seq=9), "--tail cannot be combined with --before-seq", id="tail-before-seq"),
    pytest.param(_request(tail=5, limit=2), "--tail cannot be combined with --limit", id="tail-limit"),
    pytest.param(_request(before_seq=9, after_seq=3), BEFORE_AFTER, id="before-after"),
    pytest.param(_request(before_seq=9, after_seq=0), BEFORE_AFTER, id="before-after-zero"),
    pytest.param(_request(tail=5, before_seq=9, after_seq=3, limit=2), TAIL_AFTER, id="all-four"),
    pytest.param(_request(tail=0, limit=2), "--tail must be at least 1, got 0", id="order-tail-zero-with-limit"),
    pytest.param(_request(before_seq=0, after_seq=3), "--before-seq must be at least 1, got 0", id="order-before-zero-with-after"),
    pytest.param(_request(tail=5, limit=0), LIMIT_ZERO, id="order-limit-zero-with-tail"),
    pytest.param(_request(tail=0, after_seq=-1), "--after-seq must be 0 or more, got -1", id="order-after-negative-with-tail-zero"),
    pytest.param(_request(escalations=True), WITH_RUN, id="form-run-escalations"),
    pytest.param(_no_run(), NEEDS_RUN, id="form-nothing"),
    pytest.param(_no_run(after_seq=3), NEEDS_RUN, id="form-after-seq-alone"),
    pytest.param(_no_run(project=HERE), PROJECT_ALONE, id="form-project"),
    pytest.param(_request(project=HERE), PROJECT_ALONE, id="form-run-project"),
    pytest.param(_escalations(tail=1), ESC_TAIL, id="form-escalations-tail"),
    pytest.param(_escalations(before_seq=5), "--escalations cannot be combined with --before-seq", id="form-escalations-before-seq"),
    pytest.param(_escalations(tail=1, before_seq=5), ESC_TAIL, id="form-escalations-tail-before-seq"),
    pytest.param(_escalations(limit=0), LIMIT_ZERO, id="form-escalations-limit-zero"),
    pytest.param(_escalations(after_seq=-1), "--after-seq must be 0 or more, got -1", id="form-escalations-after-seq-negative"),
    pytest.param(_escalations(limit=0, tail=1), LIMIT_ZERO, id="form-escalations-limit-zero-tail"),
    pytest.param(_request(escalations=True, tail=0), "--tail must be at least 1, got 0", id="form-run-escalations-tail-zero"),
    pytest.param(_request(escalations=True, tail=5, after_seq=3), WITH_RUN, id="form-run-escalations-tail-after-seq"),
    pytest.param(_request(project=HERE, tail=5, limit=2), PROJECT_ALONE, id="form-run-project-tail-limit"),
    pytest.param(_escalations(limit=0), LIMIT_ZERO, id="esc-limit-zero"),
    pytest.param(_escalations(limit=-1), "--limit must be at least 1, got -1", id="esc-limit-negative"),
    pytest.param(_escalations(after_seq=-1), "--after-seq must be 0 or more, got -1", id="esc-after-seq-negative"),
    pytest.param(_escalations(limit=0, after_seq=-1), LIMIT_ZERO, id="esc-limit-zero-after-seq-negative"),
])
def test_check_events_request_refuses_in_am_s_order(request_, message):
    with pytest.raises(CliError) as caught:
        check_events_request(**request_)
    assert str(caught.value) == message


@pytest.mark.parametrize("request_", [
    pytest.param(_request(), id="run-alone"),
    pytest.param(_request(before_seq=9, limit=2), id="before-seq-with-limit"),
    pytest.param(_request(after_seq=0), id="after-seq-zero-alone"),
    pytest.param(_request(after_seq=3, limit=2), id="after-seq-with-limit"),
    pytest.param(_request(tail=5), id="tail-alone"),
    pytest.param(_escalations(), id="escalations-alone"),
    pytest.param(_escalations(project=HERE, after_seq=3, limit=2), id="escalations-project-after-limit"),
    pytest.param(_request(run_id=""), id="empty-run-id"),
])
def test_check_events_request_accepts(request_):
    assert check_events_request(**request_) is None


ROW = EventRow(
    seq=7, project_id=1, run_id="run-a", run_seq=3, ts="2026-10-07T12:00:00Z", kind="phase_upsert", story_id="s-1",
    card_id="c-1", phase="spec", attempt=2, schema=1, payload={"status": "started", "n": [1, 2]}, source="live",
)
LINE = {
    "seq": 3, "ts": "2026-10-07T12:00:00Z", "run_id": "run-a", "event": "phase_upsert", "story": "s-1", "card": "c-1",
    "phase": "spec", "attempt": 2, "payload": {"status": "started", "n": [1, 2]}, "gseq": 7,
}
BARE = EventRow(
    seq=9, project_id=2, run_id="run-b", run_seq=1, ts="2026-10-07T12:00:00.123456Z", kind="lease_acquired",
    story_id=None, card_id=None, phase=None, attempt=None, schema=1, payload={}, source="live",
)
BARE_LINE = {
    "seq": 1, "ts": "2026-10-07T12:00:00.123456Z", "run_id": "run-b", "event": "lease_acquired", "story": None,
    "card": None, "phase": None, "attempt": None, "payload": {}, "gseq": 9,
}


@pytest.mark.parametrize("row, line", [
    pytest.param(ROW, LINE, id="node-with-coordinates"),
    pytest.param(BARE, BARE_LINE, id="lease-without-coordinates"),
])
def test_an_event_line_is_the_journal_line_plus_gseq(row, line):
    assert event_line(row) == line


def test_an_event_line_of_a_row_the_journal_line_refuses_raises():
    unknown = EventRow(
        seq=1, project_id=1, run_id="run-a", run_seq=1, ts="2026-10-07T12:00:00Z", kind="no_such_kind", story_id=None,
        card_id=None, phase=None, attempt=None, schema=1, payload={}, source="live",
    )
    with pytest.raises(ValueError, match="validation error"):
        event_line(unknown)


@pytest.mark.parametrize("read, payload", [
    pytest.param(EventsRead(head=12, rows=(BARE, ROW)), {"events": [BARE_LINE, LINE], "head": 12}, id="lines-in-the-reads-order"),
    pytest.param(EventsRead(head=4, rows=()), {"events": [], "head": 4}, id="empty"),
])
def test_the_payload_is_the_lines_in_order_and_head(read, payload):
    assert events_payload(read) == payload
