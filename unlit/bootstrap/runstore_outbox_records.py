from collections.abc import Sequence
from datetime import datetime
from typing import Protocol

from unlit.modules.runs.domain.errors import RecordsRefusedError
from unlit.modules.runs.domain.outbox import FailureCount, PendingComment
from unlit.modules.runstore.contract import (
    CommentsPending,
    EnqueueComment,
    FailureCounted,
    MarkCommentPosted,
    PendingComments,
    PendingCommentsResult,
    ReadRefused,
    RecordCommentFailure,
    RecordCommentFailureResult,
    RecordRefused,
    RecordRowResult,
)


class _Runstore(Protocol):
    def enqueue_comment(self, cmd: EnqueueComment) -> RecordRowResult: ...

    def mark_comment_posted(self, cmd: MarkCommentPosted) -> RecordRowResult: ...

    def record_comment_failure(self, cmd: RecordCommentFailure) -> RecordCommentFailureResult: ...

    def pending_comments(self, cmd: PendingComments) -> PendingCommentsResult: ...


class RunstoreOutboxRecords:
    """`OutboxRecords` over the `runstore` module's controller: the writes go into the run this process holds; a
    refusal raises `RecordsRefusedError` with the store's kind and message."""

    def __init__(self, runstore: _Runstore) -> None:
        self._runstore = runstore

    def enqueue_comment(self, *, run_id: str, card_id: str, key: str, body: str, now: datetime) -> None:
        _written(self._runstore.enqueue_comment(EnqueueComment(run_id=run_id, key=key, card_id=card_id, now=now, body=body)))

    def pending_comments(self, run_id: str | None, card_ids: Sequence[str] | None) -> list[PendingComment]:
        match self._runstore.pending_comments(PendingComments(run_id, None if card_ids is None else tuple(card_ids))):
            case CommentsPending(comments):
                return [
                    PendingComment(run_id=each.run_id, card_id=each.card_id, key=each.key, body=each.body,
                                   failed_attempts=each.failed_attempts)
                    for each in comments
                ]
            case ReadRefused(kind, message):
                raise RecordsRefusedError(kind, message)

    def mark_comment_posted(self, key: str, comment_id: str, now: datetime) -> None:
        _written(self._runstore.mark_comment_posted(MarkCommentPosted(key, comment_id, now)))

    def record_comment_failure(self, key: str) -> FailureCount:
        match self._runstore.record_comment_failure(RecordCommentFailure(key)):
            case FailureCounted(attempts, limit):
                return FailureCount(attempts=attempts, limit=limit)
            case RecordRefused(kind, message):
                raise RecordsRefusedError(kind, message)


def _written(result: RecordRowResult) -> None:
    if isinstance(result, RecordRefused):
        raise RecordsRefusedError(result.kind, result.message)
