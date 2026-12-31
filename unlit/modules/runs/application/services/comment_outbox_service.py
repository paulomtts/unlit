from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

from unlit.kernel.time import Clock
from unlit.modules.runs.application.logic.outbox_warning import outbox_warning
from unlit.modules.runs.application.ports.outbox_records import OutboxRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.domain.comment import Comment
from unlit.modules.runs.domain.errors import BoardError, BoardLockError
from unlit.modules.runs.domain.outbox import PendingComment

AUTHOR = "unlit"


class CommentOutboxService:
    """Queues composed comments in the run store's outbox and posts the queued ones on their cards, each exactly once."""

    def __init__(self, records: OutboxRecords, board: RunsBoard, clock: Clock) -> None:
        self._records = records
        self._board = board
        self._clock = clock

    def enqueue(self, comment: Comment, *, run_id: str, now: datetime) -> None:
        """Queues `comment` under its key for `run_id`, once; nothing is posted and nothing is caught."""
        self._records.enqueue_comment(
            run_id=run_id, card_id=comment.card_id, key=comment.key, body=comment.body, now=now
        )

    def flush(self, repo_dir: Path, *, run_id: str | None = None, card_ids: Sequence[str] | None = None) -> list[str]:
        """Posts every pending comment, oldest first, each under the board's write lock, and answers one warning per
        comment whose post failed on the board, in order.

        A comment already on its card, its last line `unlit-key: <key>`, is marked with that comment's id, never posted
        again. A `BoardError` or `BoardLockError` is counted after the lock is left and never raised; every other
        exception propagates at once, counting nothing.
        """
        warnings: list[str] = []
        for row in self._records.pending_comments(run_id, card_ids):
            try:
                with self._board.write_lock(repo_dir):
                    self._post(row, repo_dir)
            except (BoardError, BoardLockError) as error:
                count = self._records.record_comment_failure(row.key)
                warnings.append(outbox_warning(row.key, row.card_id, count, error))
        return warnings

    def flush_when_writable(self, repo_dir: Path, *, run_id: str, card_ids: Sequence[str]) -> list[str]:
        """Takes the board's write lock once and gives it back at once, then answers
        `flush(repo_dir, run_id=run_id, card_ids=card_ids)`, whose first take of the lock comes after this one is given back. When
        taking it raises `BoardLockError`, answers `[]` with no comment read, posted or counted; any other exception of
        taking it propagates."""
        try:
            with self._board.write_lock(repo_dir):
                pass
        except BoardLockError:
            return []
        return self.flush(repo_dir, run_id=run_id, card_ids=card_ids)

    def _post(self, row: PendingComment, repo_dir: Path) -> None:
        marker = f"unlit-key: {row.key}"
        listed = self._board.comment_list(row.card_id, repo_dir=repo_dir)
        match = next((each for each in listed if each.body.rstrip().endswith(marker)), None)
        if match is None:
            comment_id = self._board.comment_add(row.card_id, row.body, author=AUTHOR, repo_dir=repo_dir)
        else:
            comment_id = match.id
        self._records.mark_comment_posted(row.key, comment_id, self._clock.now())
