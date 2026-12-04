from collections.abc import Sequence
from datetime import datetime
from typing import Protocol

from unlit.modules.runs.domain.outbox import FailureCount, PendingComment


class OutboxRecords(Protocol):
    """The run store's outbox of board comments, as `runs` queues, reads and settles them.

    A store refusal raises `RecordsRefusedError`; anything else, a lost lease included, propagates unchanged.
    """

    def enqueue_comment(self, *, run_id: str, card_id: str, key: str, body: str, now: datetime) -> None:
        """Queues `body` for `card_id` as `pending` under `key`, once: a key already queued, in any state, is left
        exactly as it was."""
        ...

    def pending_comments(self, run_id: str | None, card_ids: Sequence[str] | None) -> list[PendingComment]:
        """Every `pending` comment, oldest first (enqueue time, then insertion order). A given `run_id` keeps that run's,
        given `card_ids` keep those cards' across runs; both filters AND, and an empty `card_ids` matches nothing."""
        ...

    def mark_comment_posted(self, key: str, comment_id: str, now: datetime) -> None:
        """Records that `key`'s comment is on the board as `comment_id`, posted at `now`: its state becomes `posted`,
        whatever it was. An unknown key changes nothing."""
        ...

    def record_comment_failure(self, key: str) -> FailureCount:
        """Counts one failed post of `key` and answers the new count with the limit. A `pending` comment reaching the
        limit becomes `abandoned` and is never `pending` again; a `posted` or `abandoned` one keeps its state and still
        counts. An unknown key changes nothing and answers `FailureCount(0, limit)`."""
        ...
