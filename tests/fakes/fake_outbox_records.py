from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime

from tests.fakes.fake_run_records import NO_RUN, FakeRunRecords
from unlit.modules.runs.domain.errors import RecordsRefusedError
from unlit.modules.runs.domain.outbox import FailureCount, PendingComment


@dataclass
class OutboxRow:
    """One queued comment as `FakeOutboxRecords` stores it."""

    run_id: str
    card_id: str
    key: str
    body: str
    queued_at: datetime
    state: str = "pending"
    failed_attempts: int = 0
    comment_id: str | None = None
    posted_at: datetime | None = None


class FakeOutboxRecords:
    """`OutboxRecords` in memory: `rows` keyed by key, in insertion order, each with its state (`pending`, `posted`,
    `abandoned`), its failures, the id and time it was posted at, and the time it was queued at.

    It refuses what the records over the real store refuse: `enqueue_comment`, `mark_comment_posted` and
    `record_comment_failure` raise `RecordsRefusedError("NoRunOpenError", NO_RUN)`, changing and listing nothing, unless
    `records` (the run records of the same process) have a `hold` or `adopt` block open; `caller_holds` stands for a hold
    the caller of the code under test took. `pending_comments` is a read and needs neither. `seed` queues a comment an
    earlier run left behind, with no hold and no listed call.

    `calls` lists every call as `(name, key or None, witnessed)`, `witnessed` being `witness()` at the call, `None`
    without a witness. `errors` scripts failures by method name: a call whose list is not empty pops its first error and
    raises it before anything changes.
    """

    def __init__(
        self,
        limit: int = 3,
        witness: Callable[[], object] | None = None,
        *,
        records: FakeRunRecords | None = None,
        caller_holds: bool = False,
    ) -> None:
        self.limit = limit
        self.witness = witness
        self.rows: dict[str, OutboxRow] = {}
        self.calls: list[tuple[str, str | None, object]] = []
        self.errors: dict[str, list[BaseException]] = {}
        self.records = records
        self.caller_holds = caller_holds

    def needs_a_run(self) -> None:
        if not self.caller_holds and (self.records is None or not self.records.writable):
            raise RecordsRefusedError("NoRunOpenError", NO_RUN)

    def seed(self, *, run_id: str, card_id: str, key: str, body: str, now: datetime) -> None:
        self.rows.setdefault(key, OutboxRow(run_id=run_id, card_id=card_id, key=key, body=body, queued_at=now))

    def enqueue_comment(self, *, run_id: str, card_id: str, key: str, body: str, now: datetime) -> None:
        self.needs_a_run()
        self.called("enqueue_comment", key)
        self.rows.setdefault(key, OutboxRow(run_id=run_id, card_id=card_id, key=key, body=body, queued_at=now))

    def pending_comments(self, run_id: str | None, card_ids: Sequence[str] | None) -> list[PendingComment]:
        self.called("pending_comments", None)
        cards = None if card_ids is None else set(card_ids)
        kept = [
            row for row in self.rows.values()
            if row.state == "pending"
            and (run_id is None or row.run_id == run_id)
            and (cards is None or row.card_id in cards)
        ]
        ordered = sorted(kept, key=lambda row: row.queued_at)
        return [
            PendingComment(run_id=row.run_id, card_id=row.card_id, key=row.key, body=row.body,
                           failed_attempts=row.failed_attempts)
            for row in ordered
        ]

    def mark_comment_posted(self, key: str, comment_id: str, now: datetime) -> None:
        self.needs_a_run()
        self.called("mark_comment_posted", key)
        row = self.rows.get(key)
        if row is not None:
            row.state, row.comment_id, row.posted_at = "posted", comment_id, now

    def record_comment_failure(self, key: str) -> FailureCount:
        self.needs_a_run()
        self.called("record_comment_failure", key)
        row = self.rows.get(key)
        if row is None:
            return FailureCount(attempts=0, limit=self.limit)
        row.failed_attempts += 1
        if row.state == "pending" and row.failed_attempts >= self.limit:
            row.state = "abandoned"
        return FailureCount(attempts=row.failed_attempts, limit=self.limit)

    def called(self, name: str, key: str | None) -> None:
        self.calls.append((name, key, None if self.witness is None else self.witness()))
        pending = self.errors.get(name)
        if pending:
            raise pending.pop(0)
