from datetime import UTC, datetime, timedelta

import pytest

from tests.fakes.fake_outbox_records import FakeOutboxRecords
from tests.fakes.fake_run_records import FakeRunRecords
from unlit.modules.runs.application.ports.outbox_records import OutboxRecords
from unlit.modules.runs.domain.errors import RecordsRefusedError
from unlit.modules.runs.domain.outbox import FailureCount, PendingComment

START = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)


def at(minutes: int) -> datetime:
    return START + timedelta(minutes=minutes)


def queue(records: OutboxRecords, key: str, *, card_id: str = "card-a", run_id: str = "r1", minutes: int = 0) -> None:
    records.enqueue_comment(run_id=run_id, card_id=card_id, key=key, body=f"body of {key}", now=at(minutes))


def keys(records: OutboxRecords, run_id: str | None = None, card_ids: list[str] | None = None) -> list[str]:
    return [each.key for each in records.pending_comments(run_id, card_ids)]


def test_a_queued_comment_is_pending_with_its_fields():
    records: OutboxRecords = FakeOutboxRecords(caller_holds=True)
    queue(records, "k1")
    assert records.pending_comments(None, None) == [
        PendingComment(run_id="r1", card_id="card-a", key="k1", body="body of k1", failed_attempts=0)]


@pytest.mark.parametrize("settle", [
    pytest.param(lambda records: None, id="pending"),
    pytest.param(lambda records: records.mark_comment_posted("k1", "c1", at(5)), id="posted"),
    pytest.param(lambda records: [records.record_comment_failure("k1") for _ in range(3)], id="abandoned"),
])
def test_a_key_already_queued_in_any_state_is_left_as_it_was(settle):
    fake = FakeOutboxRecords(caller_holds=True)
    records: OutboxRecords = fake
    records.enqueue_comment(run_id="r1", card_id="card-a", key="k1", body="first", now=at(0))
    settle(records)
    before = [(row.body, row.state, row.failed_attempts, row.queued_at) for row in fake.rows.values()]
    records.enqueue_comment(run_id="r2", card_id="card-b", key="k1", body="second", now=at(9))
    assert [(row.body, row.state, row.failed_attempts, row.queued_at) for row in fake.rows.values()] == before


def test_pending_comments_are_oldest_first_then_in_insertion_order():
    records: OutboxRecords = FakeOutboxRecords(caller_holds=True)
    queue(records, "late", minutes=5)
    queue(records, "tie-1", minutes=1)
    queue(records, "early", minutes=0)
    queue(records, "tie-2", minutes=1)
    assert keys(records) == ["early", "tie-1", "tie-2", "late"]


@pytest.mark.parametrize("run_id, card_ids, kept", [
    pytest.param(None, None, ["a1", "b1", "a2"], id="no filter keeps every pending comment"),
    pytest.param("r1", None, ["a1", "b1"], id="a run keeps that run's"),
    pytest.param(None, ["card-a"], ["a1", "a2"], id="cards keep those cards' across runs"),
    pytest.param("r1", ["card-a"], ["a1"], id="both filters AND"),
    pytest.param(None, [], [], id="an empty card filter matches nothing"),
])
def test_the_filters(run_id, card_ids, kept):
    records: OutboxRecords = FakeOutboxRecords(caller_holds=True)
    queue(records, "a1", card_id="card-a", run_id="r1", minutes=0)
    queue(records, "b1", card_id="card-b", run_id="r1", minutes=1)
    queue(records, "a2", card_id="card-a", run_id="r2", minutes=2)
    assert keys(records, run_id, card_ids) == kept


@pytest.mark.parametrize("settle", [
    pytest.param(lambda records: None, id="pending"),
    pytest.param(lambda records: [records.record_comment_failure("k1") for _ in range(3)], id="abandoned"),
])
def test_a_marked_comment_is_posted_whatever_its_state(settle):
    fake = FakeOutboxRecords(caller_holds=True)
    records: OutboxRecords = fake
    queue(records, "k1")
    settle(records)
    records.mark_comment_posted("k1", "c1", at(5))
    row = fake.rows["k1"]
    assert ((row.state, row.comment_id, row.posted_at), keys(records)) == (("posted", "c1", at(5)), [])


def test_marking_an_unknown_key_changes_nothing():
    fake = FakeOutboxRecords(caller_holds=True)
    records: OutboxRecords = fake
    queue(records, "k1")
    records.mark_comment_posted("ghost", "c1", at(5))
    assert (list(fake.rows), keys(records)) == (["k1"], ["k1"])


def test_failures_count_up_to_the_limit_and_abandon():
    records: OutboxRecords = FakeOutboxRecords(caller_holds=True)
    queue(records, "k1")
    counts = [records.record_comment_failure("k1") for _ in range(4)]
    assert (counts, keys(records)) == (
        [FailureCount(1, 3), FailureCount(2, 3), FailureCount(3, 3), FailureCount(4, 3)], [])


def test_a_pending_comment_below_the_limit_keeps_its_failures():
    records: OutboxRecords = FakeOutboxRecords(caller_holds=True, limit=5)
    queue(records, "k1")
    records.record_comment_failure("k1")
    assert [each.failed_attempts for each in records.pending_comments(None, None)] == [1]


def test_a_posted_comment_counts_a_failure_and_stays_posted():
    fake = FakeOutboxRecords(caller_holds=True)
    records: OutboxRecords = fake
    queue(records, "k1")
    records.mark_comment_posted("k1", "c1", at(5))
    counts = [records.record_comment_failure("k1") for _ in range(3)]
    assert (counts[-1], fake.rows["k1"].state) == (FailureCount(3, 3), "posted")


def test_an_unknown_key_counts_nothing():
    fake = FakeOutboxRecords(caller_holds=True)
    records: OutboxRecords = fake
    assert (records.record_comment_failure("ghost"), fake.rows) == (FailureCount(0, 3), {})


@pytest.mark.parametrize("name, when", [
    pytest.param("enqueue_comment", lambda records: queue(records, "k2"), id="enqueue"),
    pytest.param("pending_comments", lambda records: records.pending_comments(None, None), id="pending"),
    pytest.param("mark_comment_posted", lambda records: records.mark_comment_posted("k1", "c1", at(5)), id="mark"),
    pytest.param("record_comment_failure", lambda records: records.record_comment_failure("k1"), id="failure"),
])
def test_a_scripted_error_is_raised_before_anything_changes(name, when):
    fake = FakeOutboxRecords(caller_holds=True)
    records: OutboxRecords = fake
    queue(records, "k1")
    error = RuntimeError("scripted")
    fake.errors[name] = [error]
    with pytest.raises(RuntimeError) as raised:
        when(records)
    row = fake.rows["k1"]
    assert (raised.value, list(fake.rows), row.state, row.failed_attempts, fake.errors[name]) == (
        error, ["k1"], "pending", 0, [])


def test_calls_are_listed_with_their_key_and_what_the_witness_saw():
    seen = iter(["first", "second"])
    fake = FakeOutboxRecords(caller_holds=True, witness=lambda: next(seen))
    records: OutboxRecords = fake
    queue(records, "k1")
    records.pending_comments(None, None)
    assert fake.calls == [("enqueue_comment", "k1", "first"), ("pending_comments", None, "second")]


@pytest.mark.parametrize("write", [
    pytest.param(lambda records: queue(records, "k2"), id="enqueue"),
    pytest.param(lambda records: records.mark_comment_posted("k1", "c1", at(5)), id="mark-posted"),
    pytest.param(lambda records: records.record_comment_failure("k1"), id="count-failure"),
])
def test_a_write_outside_every_hold_is_refused_with_nothing_written(write):
    held = FakeRunRecords(settled=True)
    fake = FakeOutboxRecords(records=held)
    records: OutboxRecords = fake
    with held.hold("r1", ()):
        queue(records, "k1")

    with pytest.raises(RecordsRefusedError) as caught:
        write(records)

    assert (caught.value.kind, list(fake.rows), fake.rows["k1"].state, fake.rows["k1"].failed_attempts) == (
        "NoRunOpenError", ["k1"], "pending", 0,
    )
    assert keys(records) == ["k1"]
    with held.hold("r1", ()):
        write(records)
