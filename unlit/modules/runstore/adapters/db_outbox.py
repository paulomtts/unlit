import sqlite3
from collections.abc import Iterable
from contextlib import AbstractContextManager, nullcontext
from datetime import datetime

from unlit.infra.sql.client import SqliteClient
from unlit.kernel.logic.iso import iso
from unlit.modules.runstore.domain.comment_row import COMMENT_ATTEMPTS, CommentRow


class DbOutbox:
    """The `board_comments` rows of the run database: the outcome comments queued for the board, keyed by
    `(project_id, key)`.

    Every method works on the calling thread's connection, so inside a caller's `connect()` block it joins that
    transaction; none commits, rolls back or begins one. Called outside a caller's block, a write is rolled back when the
    block the call opens ends. `pending_comments` given `connection` runs its query on that connection instead: the
    client's connection is not opened, and the given one is neither committed, rolled back nor closed.
    """

    def __init__(self, store: SqliteClient) -> None:
        self._store = store

    def enqueue_comment(self, *, project_id: int, run_id: str, card_id: str, key: str, body: str, now: datetime) -> bool:
        """Queue `body` for `card_id` under `(project_id, key)`, once.

        `True` when a `pending` row was inserted; `False` when that pair already had a row, which is left exactly as it
        was. The same `key` in another project is a separate row. Only the key collision is ignored: a NULL body or any
        other refused value raises `sqlite3.IntegrityError` for the caller to roll back.
        """
        with self._store.connect() as connection:
            cursor = connection.execute(
                "INSERT INTO board_comments (project_id, run_id, card_id, key, body, state, comment_id, failed_attempts,"
                " created_at, posted_at) VALUES (?, ?, ?, ?, ?, 'pending', NULL, 0, ?, NULL)"
                " ON CONFLICT(project_id, key) DO NOTHING",
                (project_id, run_id, card_id, key, body, iso(now)),
            )
        return cursor.rowcount == 1

    def pending_comments(
        self,
        run_id: str | None = None,
        card_ids: Iterable[str] | None = None,
        *,
        connection: sqlite3.Connection | None = None,
    ) -> list[CommentRow]:
        """Every `pending` row, oldest `created_at` first, then insertion order. Read-only; on `connection` when given.

        Each given filter narrows the result and they are ANDed; with neither, every pending row of every run and project
        is returned. `card_ids` is read once; an empty `card_ids` matches nothing and runs no query, on any connection.
        """
        clauses = ["state = 'pending'"]
        params: list[str] = []
        if run_id is not None:
            clauses.append("run_id = ?")
            params.append(run_id)
        if card_ids is not None:
            cards = list(card_ids)
            if not cards:
                return []
            clauses.append(f"card_id IN ({', '.join('?' for _ in cards)})")
            params.extend(cards)
        with self._reading(connection) as reading:
            rows = reading.execute(
                "SELECT * FROM board_comments WHERE " + " AND ".join(clauses) + " ORDER BY created_at, rowid", params
            ).fetchall()
        return [_comment_from_row(row) for row in rows]

    def mark_comment_posted(self, key: str, comment_id: str, now: datetime, *, project_id: int) -> None:
        """Record that `(project_id, key)`'s body is on the board as `comment_id`, posted at `now`, whatever the row's
        state; an unknown pair changes nothing, and the same key in another project is untouched."""
        with self._store.connect() as connection:
            connection.execute(
                "UPDATE board_comments SET state = 'posted', comment_id = ?, posted_at = ? WHERE project_id = ? AND key = ?",
                (comment_id, iso(now), project_id, key),
            )

    def record_comment_failure(self, key: str, *, project_id: int) -> int:
        """Count one failed post of `(project_id, key)` and return the new `failed_attempts`.

        A `pending` row reaching `COMMENT_ATTEMPTS` becomes `abandoned`; a row already `posted` or `abandoned` keeps its
        state and still counts. An unknown pair changes nothing and gives 0; the same key in another project is
        untouched.
        """
        with self._store.connect() as connection:
            connection.execute(
                "UPDATE board_comments SET failed_attempts = failed_attempts + 1,"
                " state = CASE WHEN state = 'pending' AND failed_attempts + 1 >= ? THEN 'abandoned' ELSE state END"
                " WHERE project_id = ? AND key = ?",
                (COMMENT_ATTEMPTS, project_id, key),
            )
            row = connection.execute(
                "SELECT failed_attempts FROM board_comments WHERE project_id = ? AND key = ?", (project_id, key)
            ).fetchone()
        return 0 if row is None else row["failed_attempts"]

    def _reading(self, connection: sqlite3.Connection | None) -> AbstractContextManager[sqlite3.Connection]:
        return self._store.connect() if connection is None else nullcontext(connection)


def _comment_from_row(row: sqlite3.Row) -> CommentRow:
    return CommentRow(
        run_id=row["run_id"],
        card_id=row["card_id"],
        key=row["key"],
        body=row["body"],
        state=row["state"],
        comment_id=row["comment_id"],
        failed_attempts=row["failed_attempts"],
    )
