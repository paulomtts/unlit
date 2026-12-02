import json
import sqlite3
from collections.abc import Mapping
from contextlib import AbstractContextManager, nullcontext
from typing import Any

from unlit.infra.sql.client import SqliteClient
from unlit.modules.runstore.domain.errors import JournalError
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.journal import NODE_KINDS, JournalLine


class DbEvents:
    """The append-only `events` rows of the run database, numbered by `seq`, and the journal lines they are.

    Every method works on the calling thread's connection, so inside a caller's `connect()` block it joins that
    transaction; none commits, rolls back or begins one. Called outside a caller's block, a write is rolled back when the
    block the call opens ends. The table's DDL and the triggers that refuse an update or a delete make it append-only.
    `read`, `read_last`, `read_escalations`, `head` and `run_lines` given `connection` run their query on that connection
    instead: the client's connection is not opened, and the given one is neither committed, rolled back nor closed.
    """

    def __init__(self, store: SqliteClient) -> None:
        self._store = store

    def insert(
        self,
        *,
        project_id: int,
        run_id: str,
        ts: str,
        kind: str,
        payload: Mapping[str, Any],
        source: str,
        story_id: str | None = None,
        card_id: str | None = None,
        phase: str | None = None,
        attempt: int | None = None,
        schema: int = 1,
        run_seq: int | None = None,
    ) -> EventRow:
        """Insert one event and return the row as stored, with its `seq` and `run_seq`.

        `ts` is stored verbatim. `payload` is stored as `json.dumps` with `sort_keys`; it is serialised before any SQL
        runs, so an unserialisable payload raises `TypeError` and inserts nothing. `run_seq=None` assigns one more than
        the run's largest `run_seq` (1 for its first event), read on the same connection before the insert; the caller's
        write transaction makes that read and the insert atomic. An explicit `run_seq` is stored as given. SQLite's
        `IntegrityError` (CHECK, UNIQUE, NOT NULL, FOREIGN KEY) propagates unchanged. Does not commit: the caller's
        transaction covers the insert.
        """
        text = json.dumps(dict(payload), sort_keys=True)
        with self._store.connect() as connection:
            if run_seq is None:
                run_seq = connection.execute(
                    "SELECT COALESCE(MAX(run_seq), 0) + 1 FROM events WHERE run_id = ?", (run_id,)
                ).fetchone()[0]
            cursor = connection.execute(
                "INSERT INTO events (project_id, run_id, run_seq, ts, kind, story_id, card_id, phase, attempt, schema,"
                " payload, source) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (project_id, run_id, run_seq, ts, kind, story_id, card_id, phase, attempt, schema, text, source),
            )
            row = connection.execute("SELECT * FROM events WHERE seq = ?", (cursor.lastrowid,)).fetchone()
        return _event_from_row(row)

    def read(
        self,
        *,
        after_seq: int = 0,
        limit: int | None = None,
        run_id: str | None = None,
        project_id: int | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> list[EventRow]:
        """The rows with `seq > after_seq`, ascending by `seq`, at most `limit` of them.

        `run_id` and `project_id`, when given, narrow the result and are ANDed; with neither, every project's rows.
        `limit=None` means no limit; a `limit` below 1 raises `ValueError`. Read-only; on `connection` when given.
        """
        _check_limit(limit)
        clauses, params = _narrowed(["seq > ?"], [after_seq], run_id, project_id)
        sql = "SELECT * FROM events WHERE " + " AND ".join(clauses) + " ORDER BY seq"
        if limit is not None:
            sql += " LIMIT ?"
            params.append(limit)
        with self._reading(connection) as reading:
            return [_event_from_row(row) for row in reading.execute(sql, params).fetchall()]

    def read_last(
        self,
        *,
        limit: int | None = None,
        before_seq: int | None = None,
        run_id: str | None = None,
        project_id: int | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> list[EventRow]:
        """The `limit` rows with the largest `seq` below `before_seq`, returned ascending by `seq`.

        `before_seq=None` means no bound; a `before_seq` of 1 or less yields `[]`. `run_id` and `project_id`, when
        given, narrow the rows before the limit counts them and are ANDed. `limit=None` means every row; a `limit` below
        1 raises `ValueError`. A caller pages backwards by passing the first `seq` of a page as the next `before_seq`.
        Read-only; on `connection` when given.
        """
        _check_limit(limit)
        bound = ([], []) if before_seq is None else (["seq < ?"], [before_seq])
        clauses, params = _narrowed(*bound, run_id, project_id)
        sql = "SELECT * FROM events"
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY seq DESC"
        if limit is not None:
            sql += " LIMIT ?"
            params.append(limit)
        with self._reading(connection) as reading:
            rows = reading.execute(sql, params).fetchall()
        return [_event_from_row(row) for row in reversed(rows)]

    def read_escalations(
        self,
        *,
        after_seq: int = 0,
        limit: int | None = None,
        project_id: int | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> list[EventRow]:
        """The escalation events with `seq > after_seq`, ascending by `seq`, at most `limit` of them.

        An escalation event is a `run_upsert` row whose payload's top-level `status` is exactly the string
        `"escalated"`. This is the one definition of it. A node of any other kind saying `"escalated"` is not one,
        matching is case-sensitive, and a payload that is not JSON is never a match (it is skipped, not an error). Every
        matching row is returned, so a run recorded twice while escalated yields two rows. `project_id`, when given,
        narrows the rows before the limit counts them; with none, every project's. `limit=None` means no limit; a
        `limit` below 1 raises `ValueError`. Read-only; on `connection` when given.
        """
        _check_limit(limit)
        clauses, params = _narrowed(
            [
                "seq > ?",
                "kind = 'run_upsert'",
                "CASE WHEN json_valid(payload) THEN json_extract(payload, '$.status') END = 'escalated'",
            ],
            [after_seq],
            None,
            project_id,
        )
        sql = "SELECT * FROM events WHERE " + " AND ".join(clauses) + " ORDER BY seq"
        if limit is not None:
            sql += " LIMIT ?"
            params.append(limit)
        with self._reading(connection) as reading:
            return [_event_from_row(row) for row in reading.execute(sql, params).fetchall()]

    def head(self, *, connection: sqlite3.Connection | None = None) -> int:
        """The largest `seq` in `events`, or 0 when it has no rows. Read-only; on `connection` when given."""
        with self._reading(connection) as reading:
            return reading.execute("SELECT COALESCE(MAX(seq), 0) FROM events").fetchone()[0]

    def run_ids(self) -> list[str]:
        """Every distinct `run_id` in `events`, ascending, over every kind and every project; `[]` when the table has no
        rows. Read-only."""
        with self._store.connect() as connection:
            rows = connection.execute("SELECT DISTINCT run_id FROM events ORDER BY run_id").fetchall()
        return [row[0] for row in rows]

    def has_run(self, run_id: str) -> bool:
        """Whether `events` holds at least one row of `run_id`, of any kind and any project. Read-only."""
        with self._store.connect() as connection:
            row = connection.execute("SELECT 1 FROM events WHERE run_id = ? LIMIT 1", (run_id,)).fetchone()
        return row is not None

    def read_run(self, run_id: str) -> list[EventRow]:
        """Every row of `run_id`, of every kind and every project, ascending by `run_seq` (the journal's own order,
        which can differ from `seq` order); `[]` when the run has none. No other run's row is read. Read-only."""
        with self._store.connect() as connection:
            rows = connection.execute("SELECT * FROM events WHERE run_id = ? ORDER BY run_seq", (run_id,)).fetchall()
        return [_event_from_row(row) for row in rows]

    def run_lines(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> list[JournalLine]:
        """`run_id`'s events whose kind is in `NODE_KINDS`, as journal lines (`EventRow.journal_line`), ascending by
        `run_seq`.

        A row of any other kind is skipped; another run's rows are never read. `[]` when the run has no such row. A row
        whose payload is not JSON raises `JournalError` naming the run and the row's `run_seq`; a row
        `EventRow.journal_line` refuses raises pydantic's `ValidationError`. Read-only; on `connection` when given.
        """
        kinds = sorted(NODE_KINDS)
        with self._reading(connection) as reading:
            rows = reading.execute(
                f"SELECT * FROM events WHERE run_id = ? AND kind IN ({', '.join('?' for _ in kinds)}) ORDER BY run_seq",
                (run_id, *kinds),
            ).fetchall()
        lines: list[JournalLine] = []
        for row in rows:
            try:
                event = _event_from_row(row)
            except json.JSONDecodeError as error:
                raise JournalError(
                    f"event run_seq {row['run_seq']} of run {run_id!r} has a payload that is not JSON: {error}"
                ) from error
            lines.append(event.journal_line())
        return lines

    def _reading(self, connection: sqlite3.Connection | None) -> AbstractContextManager[sqlite3.Connection]:
        return self._store.connect() if connection is None else nullcontext(connection)


def _check_limit(limit: int | None) -> None:
    if limit is not None and limit < 1:
        raise ValueError(f"limit must be at least 1, got {limit}")


def _narrowed(
    clauses: list[str], params: list[object], run_id: str | None, project_id: int | None
) -> tuple[list[str], list[object]]:
    if run_id is not None:
        clauses = [*clauses, "run_id = ?"]
        params = [*params, run_id]
    if project_id is not None:
        clauses = [*clauses, "project_id = ?"]
        params = [*params, project_id]
    return clauses, params


def _event_from_row(row: sqlite3.Row) -> EventRow:
    return EventRow(
        seq=row["seq"],
        project_id=row["project_id"],
        run_id=row["run_id"],
        run_seq=row["run_seq"],
        ts=row["ts"],
        kind=row["kind"],
        story_id=row["story_id"],
        card_id=row["card_id"],
        phase=row["phase"],
        attempt=row["attempt"],
        schema=row["schema"],
        payload=json.loads(row["payload"]),
        source=row["source"],
    )
