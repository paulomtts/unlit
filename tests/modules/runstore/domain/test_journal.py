from datetime import UTC, datetime, timedelta, timezone
from typing import get_args

import pytest
from pydantic import ValidationError

from unlit.modules.runstore.domain.journal import JOURNAL_NAME, NODE_KINDS, NOTICE_KINDS, EventKind, JournalLine

RUN_ID = "run-2026-09-23-01"
TS = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)
LEASE_AND_CONTROL_KINDS = ["control_requested", "control_handled", "lease_acquired", "lease_taken_over", "claim_conflict"]


def _record(seq: int = 1, event: str = "run_upsert", **changes: object) -> dict:
    record: dict = {"seq": seq, "ts": "2026-09-23T10:00:00+00:00", "run_id": RUN_ID, "event": event,
                    "story": None, "card": None, "phase": None, "attempt": None, "payload": {}}
    record.update(changes)
    return record


def _without(record: dict, key: str) -> dict:
    return {name: value for name, value in record.items() if name != key}


def test_the_event_kinds_are_the_thirteen_frozen_kinds():
    assert (set(get_args(EventKind)), JOURNAL_NAME) == (
        {"run_upsert", "story_upsert", "subtask_upsert", "phase_upsert", "attempt_upsert",
         "control_requested", "control_handled", "lease_acquired", "lease_taken_over", "claim_conflict",
         "warning", "governor_limit", "step_cost"},
        "journal.jsonl",
    )


def test_the_event_kinds_flatten_in_order_nodes_then_lease_and_control_then_notices():
    assert get_args(EventKind) == (
        "run_upsert", "story_upsert", "subtask_upsert", "phase_upsert", "attempt_upsert",
        "control_requested", "control_handled", "lease_acquired", "lease_taken_over", "claim_conflict",
        "warning", "governor_limit", "step_cost",
    )


def test_node_kinds_are_the_five_tree_upserts():
    assert NODE_KINDS == frozenset({"run_upsert", "story_upsert", "subtask_upsert", "phase_upsert", "attempt_upsert"})
    assert NODE_KINDS <= set(get_args(EventKind))


def test_notice_kinds_are_the_three_notices():
    assert NOTICE_KINDS == frozenset({"warning", "governor_limit", "step_cost"})
    assert NOTICE_KINDS <= set(get_args(EventKind))
    assert NOTICE_KINDS.isdisjoint(NODE_KINDS)


@pytest.mark.parametrize("kind", [pytest.param(kind, id=kind) for kind in LEASE_AND_CONTROL_KINDS])
def test_a_journal_line_of_a_lease_or_control_kind_validates_and_is_no_node_kind(kind):
    line = JournalLine(seq=1, ts=TS, run_id=RUN_ID, event=kind, payload={"token": "t1"})
    assert (line.event, kind in NODE_KINDS) == (kind, False)


@pytest.mark.parametrize("kind", [pytest.param(kind, id=kind) for kind in sorted(NOTICE_KINDS)])
def test_a_journal_line_of_a_notice_kind_validates_and_is_no_node_kind(kind):
    line = JournalLine(seq=1, ts=TS, run_id=RUN_ID, event=kind, payload={"code": "x", "text": "t"})
    assert (line.event, kind in NODE_KINDS) == (kind, False)


@pytest.mark.parametrize("ts, text", [
    pytest.param(datetime(2026, 10, 7, 5, 48, 8, 123456, tzinfo=UTC), "2026-10-07T05:48:08.123456Z", id="with-a-fraction"),
    pytest.param(datetime(2026, 10, 7, 5, 48, 8, tzinfo=UTC), "2026-10-07T05:48:08Z", id="a-whole-second"),
    pytest.param(datetime(2026, 10, 7, 7, 48, 8, tzinfo=timezone(timedelta(hours=2))), "2026-10-07T07:48:08+02:00",
                 id="another-offset-is-kept-not-turned-to-utc"),
])
def test_ts_text_is_how_a_journal_line_writes_its_ts(ts, text):
    line = JournalLine(seq=1, ts=ts, run_id=RUN_ID, event="run_upsert")
    assert JournalLine.ts_text(ts) == text == line.model_dump(mode="json")["ts"]
    assert JournalLine(seq=1, ts=text, run_id=RUN_ID, event="run_upsert") == line


@pytest.mark.parametrize("record, needle", [
    pytest.param(_record(operator="someone"), "operator", id="unknown-key"),
    pytest.param(_record(seq=0), "seq", id="seq-zero"),
    pytest.param(_record(seq=-1), "seq", id="seq-negative"),
    pytest.param(_record(run_id=""), "run_id", id="empty-run-id"),
    pytest.param(_record(event="future_upsert"), "event", id="unknown-kind"),
    pytest.param(_without(_record(), "ts"), "ts", id="no-ts"),
])
def test_a_journal_line_refuses_a_bad_envelope(record, needle):
    with pytest.raises(ValidationError, match=needle):
        JournalLine.model_validate(record)


@pytest.mark.parametrize("record, expected", [
    pytest.param(_record(payload={"i": 0}), JournalLine.model_validate(_record(payload={"i": 0})), id="known"),
    pytest.param(_record(seq=2, event="future_upsert"), None, id="unknown-kind"),
    pytest.param(_record(seq=2, event="future_upsert", ts="not a timestamp", story=123, attempt="first", operator="someone"),
                 None, id="unknown-kind-with-anything-else"),
])
def test_from_record_keeps_a_known_line_and_skips_an_unknown_kind(record, expected):
    assert JournalLine.from_record(record) == expected


@pytest.mark.parametrize("record, needle", [
    pytest.param(_without(_record(event="future_upsert"), "seq"), "seq", id="unknown-kind-without-seq"),
    pytest.param(_record(seq=0, event="future_upsert"), "seq", id="unknown-kind-seq-zero"),
    pytest.param(_record(operator="someone"), "operator", id="unknown-envelope-key-on-a-known-kind"),
    pytest.param(_without(_record(), "event"), "event", id="no-event"),
    pytest.param(_record(event=None), "event", id="null-event"),
    pytest.param(_record(event=5), "event", id="int-event"),
    pytest.param(["future_upsert"], "JournalLine", id="array"),
    pytest.param(None, "JournalLine", id="json-null"),
    pytest.param("run_upsert", "JournalLine", id="a-string"),
])
def test_from_record_refuses_what_it_cannot_skip(record, needle):
    with pytest.raises(ValidationError, match=needle):
        JournalLine.from_record(record)
