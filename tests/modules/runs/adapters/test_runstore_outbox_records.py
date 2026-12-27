"""Unit: `RunstoreOutboxRecords` sends one `runstore` command per call, turns each answer into the port's own, and
raises a store refusal as `RecordsRefusedError` with the store's kind and message."""
from datetime import UTC, datetime
from typing import Any

import pytest

from unlit.modules.runs.adapters.runstore_outbox_records import RunstoreOutboxRecords
from unlit.modules.runs.domain.errors import RecordsRefusedError
from unlit.modules.runs.domain.outbox import FailureCount, PendingComment
from unlit.modules.runstore.contract import (
    CommentsPending,
    EnqueueComment,
    FailureCounted,
    MarkCommentPosted,
    PendingComments,
    QueuedEntry,
    ReadRefused,
    RecordCommentFailure,
    Recorded,
    RecordRefused,
)

NOW = datetime(2026, 12, 27, 14, 0, tzinfo=UTC)


class _Answering:
    def __init__(self, result: Any) -> None:
        self.result = result
        self.asked: list[object] = []

    def enqueue_comment(self, cmd: EnqueueComment) -> Any:
        self.asked.append(cmd)
        return self.result

    def mark_comment_posted(self, cmd: MarkCommentPosted) -> Any:
        self.asked.append(cmd)
        return self.result

    def record_comment_failure(self, cmd: RecordCommentFailure) -> Any:
        self.asked.append(cmd)
        return self.result

    def pending_comments(self, cmd: PendingComments) -> Any:
        self.asked.append(cmd)
        return self.result


def test_an_enqueued_comment_is_written():
    runstore = _Answering(Recorded())

    answer = RunstoreOutboxRecords(runstore).enqueue_comment(
        run_id="run-1", card_id="card-7", key="key-3", body="hello", now=NOW)

    assert (answer, runstore.asked) == (
        None, [EnqueueComment(run_id="run-1", key="key-3", card_id="card-7", now=NOW, body="hello")])


def test_a_refused_enqueue_raises_the_store_refusal():
    runstore = _Answering(RecordRefused("StoreBusyError", "busy"))

    with pytest.raises(RecordsRefusedError) as raised:
        RunstoreOutboxRecords(runstore).enqueue_comment(
            run_id="run-1", card_id="card-7", key="key-3", body="hello", now=NOW)

    assert (raised.value.kind, raised.value.message, runstore.asked) == (
        "StoreBusyError", "busy",
        [EnqueueComment(run_id="run-1", key="key-3", card_id="card-7", now=NOW, body="hello")])


def test_a_posted_comment_is_written():
    runstore = _Answering(Recorded())

    answer = RunstoreOutboxRecords(runstore).mark_comment_posted("key-3", "comment-9", NOW)

    assert (answer, runstore.asked) == (None, [MarkCommentPosted("key-3", "comment-9", NOW)])


def test_a_refused_post_mark_raises_the_store_refusal():
    runstore = _Answering(RecordRefused("NoRunOpenError", "no run is open"))

    with pytest.raises(RecordsRefusedError) as raised:
        RunstoreOutboxRecords(runstore).mark_comment_posted("key-3", "comment-9", NOW)

    assert (raised.value.kind, raised.value.message, runstore.asked) == (
        "NoRunOpenError", "no run is open", [MarkCommentPosted("key-3", "comment-9", NOW)])


def test_pending_comments_are_each_queued_entry_in_order():
    runstore = _Answering(CommentsPending((
        QueuedEntry(run_id="run-1", card_id="card-7", key="key-3", body="first", failed_attempts=0),
        QueuedEntry(run_id="run-2", card_id="card-8", key="key-4", body="second", failed_attempts=2),
    )))

    answer = RunstoreOutboxRecords(runstore).pending_comments("run-1", ["card-7", "card-8"])

    assert (answer, runstore.asked) == (
        [
            PendingComment(run_id="run-1", card_id="card-7", key="key-3", body="first", failed_attempts=0),
            PendingComment(run_id="run-2", card_id="card-8", key="key-4", body="second", failed_attempts=2),
        ],
        [PendingComments("run-1", ("card-7", "card-8"))],
    )


def test_no_card_ids_are_sent_as_none():
    runstore = _Answering(CommentsPending(()))

    answer = RunstoreOutboxRecords(runstore).pending_comments(None, None)

    assert (answer, runstore.asked) == ([], [PendingComments(None, None)])


def test_an_empty_card_id_list_is_sent_as_an_empty_tuple():
    runstore = _Answering(CommentsPending(()))

    answer = RunstoreOutboxRecords(runstore).pending_comments("run-1", [])

    assert (answer, runstore.asked) == ([], [PendingComments("run-1", ())])


def test_a_refused_pending_read_raises_the_store_refusal():
    runstore = _Answering(ReadRefused("RepoDirError", "no repository"))

    with pytest.raises(RecordsRefusedError) as raised:
        RunstoreOutboxRecords(runstore).pending_comments("run-1", None)

    assert (raised.value.kind, raised.value.message, runstore.asked) == (
        "RepoDirError", "no repository", [PendingComments("run-1", None)])


def test_a_counted_failure_is_the_attempts_and_the_limit():
    runstore = _Answering(FailureCounted(2, 5))

    answer = RunstoreOutboxRecords(runstore).record_comment_failure("key-3")

    assert (answer, runstore.asked) == (FailureCount(attempts=2, limit=5), [RecordCommentFailure("key-3")])


def test_a_refused_failure_count_raises_the_store_refusal():
    runstore = _Answering(RecordRefused("StoreBusyError", "locked"))

    with pytest.raises(RecordsRefusedError) as raised:
        RunstoreOutboxRecords(runstore).record_comment_failure("key-3")

    assert (raised.value.kind, raised.value.message, runstore.asked) == (
        "StoreBusyError", "locked", [RecordCommentFailure("key-3")])
