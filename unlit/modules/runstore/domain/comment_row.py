from dataclasses import dataclass

COMMENT_ATTEMPTS = 3
"""Failed posts after which a `board_comments` row is `abandoned`."""


@dataclass(frozen=True)
class CommentRow:
    """One queued outcome comment: a row of `board_comments`, row-only, outside the journal.

    `key` is the idempotency key a replay or resume enqueues again; `comment_id` is the board's id once posted, else
    `None`.
    """

    run_id: str
    card_id: str
    key: str
    body: str
    state: str
    comment_id: str | None
    failed_attempts: int
