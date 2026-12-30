import sqlite3
from collections.abc import Callable, Iterable
from contextlib import AbstractContextManager, nullcontext
from dataclasses import replace
from datetime import datetime

from unlit.infra.sql.client import SqliteClient
from unlit.kernel.logic.iso import iso
from unlit.modules.runstore.domain.errors import ClaimHeldError, LeaseHeldError
from unlit.modules.runstore.domain.lease_row import ClaimRow, ControlRow, LeaseRow, LeaseTake


class DbLeases:
    """The `run_leases`, `run_claims` and `run_controls` rows of the run database: who holds a run, the keys its lease
    owns, and the control requests addressed to it.

    Every method works on the calling thread's connection, so inside a caller's `connect()` block it joins that
    transaction; none commits, rolls back or begins one. Called outside a caller's block, a write is rolled back when the
    block the call opens ends. A second process (`unlit pause`, `unlit status`) reads these rows through its own
    `DbLeases`. `read_lease`, `held_claims`, `control_requests` and `pending_controls` given `connection` run their query on that
    connection instead: the client's connection is not opened, and the given one is neither committed, rolled back nor
    closed.
    """

    def __init__(self, store: SqliteClient) -> None:
        self._store = store

    def read_lease(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> LeaseRow | None:
        """The lease row of `run_id`, or `None` if no process holds one. Read-only; on `connection` when given."""
        with self._reading(connection) as reading:
            row = reading.execute("SELECT * FROM run_leases WHERE run_id = ?", (run_id,)).fetchone()
        return None if row is None else _lease_from_row(row)

    def read_leases(self) -> list[LeaseRow]:
        """Every `run_leases` row, in `run_id` order. Read-only."""
        with self._store.connect() as connection:
            rows = connection.execute("SELECT * FROM run_leases ORDER BY run_id").fetchall()
        return [_lease_from_row(row) for row in rows]

    def claim_conflicts(
        self,
        keys: Iterable[str],
        *,
        project_id: int,
        is_live: Callable[[LeaseRow], bool],
        run_id: str | None = None,
    ) -> list[tuple[str, LeaseRow]]:
        """The keys of `keys`, in order, that another run's live lease holds in `project_id`, each with that lease.

        Read-only. A key conflicts when its `run_claims` row in `project_id` names a run other than `run_id`, that run's
        `run_leases` row still carries the claim's token, and `is_live` says that lease row is live. A claim on the same
        key in another project is never a conflict. `is_live` is asked only about a claim whose token still matches its
        run's lease.
        """
        conflicts: list[tuple[str, LeaseRow]] = []
        with self._store.connect() as connection:
            for key in keys:
                claim = connection.execute(
                    "SELECT run_id, token FROM run_claims WHERE project_id = ? AND key = ?", (project_id, key)
                ).fetchone()
                if claim is None or claim["run_id"] == run_id:
                    continue
                lease = self.read_lease(claim["run_id"])
                if lease is None or lease.token != claim["token"] or not is_live(lease):
                    continue
                conflicts.append((key, lease))
        return conflicts

    def held_claims(self, run_id: str, token: str, *, connection: sqlite3.Connection | None = None) -> list[ClaimRow]:
        """Every claim `run_id` holds under `token`, in key order. Read-only; on `connection` when given."""
        with self._reading(connection) as reading:
            rows = reading.execute(
                "SELECT * FROM run_claims WHERE run_id = ? AND token = ? ORDER BY key", (run_id, token)
            ).fetchall()
        return [_claim_from_row(row) for row in rows]

    def control_requests(
        self, run_id: str, *, lease: str | None = None, connection: sqlite3.Connection | None = None
    ) -> list[ControlRow]:
        """Every control request of `run_id` in `seq` order, handled or not.

        With `lease=None` every lease's rows are returned; otherwise only the rows addressed to that token. Read-only; on
        `connection` when given.
        """
        with self._reading(connection) as reading:
            if lease is None:
                rows = reading.execute("SELECT * FROM run_controls WHERE run_id = ? ORDER BY seq", (run_id,)).fetchall()
            else:
                rows = reading.execute(
                    "SELECT * FROM run_controls WHERE run_id = ? AND lease = ? ORDER BY seq", (run_id, lease)
                ).fetchall()
        return [_control_from_row(row) for row in rows]

    def add_control(
        self, run_id: str, *, project_id: int, lease: str, command: str, requested_at: datetime
    ) -> ControlRow:
        """Insert the next control request of `run_id`, addressed to `lease`, and return it.

        `seq` is 0 for the run's first request and one past the run's highest after that, read on the same connection;
        the row carries `project_id` and no `handled_at`. Does not commit: run it inside the caller's write transaction
        (`immediate`) so the read and the insert are one locked write. An unknown `command` is refused by the table's
        `CHECK` as `sqlite3.IntegrityError`; that is the only guard.
        """
        with self._store.connect() as connection:
            highest = connection.execute("SELECT MAX(seq) FROM run_controls WHERE run_id = ?", (run_id,)).fetchone()[0]
            seq = 0 if highest is None else highest + 1
            connection.execute(
                "INSERT INTO run_controls (project_id, run_id, seq, lease, command, requested_at, handled_at)"
                " VALUES (?, ?, ?, ?, ?, ?, NULL)",
                (project_id, run_id, seq, lease, command, iso(requested_at)),
            )
        return ControlRow(run_id=run_id, seq=seq, lease=lease, command=command, requested_at=requested_at, handled_at=None)

    def take_lease(
        self,
        run_id: str,
        *,
        project_id: int,
        token: str,
        pid: int,
        host: str,
        now: datetime,
        is_live: Callable[[LeaseRow], bool],
        claims: Iterable[str] = (),
    ) -> LeaseTake:
        """Take `run_id`'s lease under `token`, with every key of `claims` in `project_id`.

        Does not commit: run it inside the caller's write transaction (`immediate`) so the checks and the upserts are one
        locked write. `claims` is read once. A live lease under another token raises `LeaseHeldError`; otherwise the
        lease row read first, whatever its token, or `None`, is the `displaced` one. Then the first key another run of
        `project_id` holds under a live lease raises `ClaimHeldError`. Only then are the lease (window open, acquired
        and beating at `now`) and every claim upserted, each row carrying `project_id`; a claim is keyed
        `(project_id, key)`, so the same key in another project is untouched. A refusal writes nothing.
        """
        keys = list(claims)
        with self._store.connect() as connection:
            current = self.read_lease(run_id)
            if current is not None and current.token != token and is_live(current):
                raise LeaseHeldError(current)
            conflicts = self.claim_conflicts(keys, project_id=project_id, is_live=is_live, run_id=run_id)
            if conflicts:
                key, holder = conflicts[0]
                raise ClaimHeldError(key, holder)
            connection.execute(
                "INSERT INTO run_leases (project_id, run_id, token, pid, host, acquired_at, heartbeat_at, accepting)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, 1) ON CONFLICT(run_id) DO UPDATE SET token=excluded.token,"
                " pid=excluded.pid, host=excluded.host, acquired_at=excluded.acquired_at,"
                " heartbeat_at=excluded.heartbeat_at, accepting=1",
                (project_id, run_id, token, pid, host, iso(now), iso(now)),
            )
            for key in keys:
                self._upsert_claim(connection, project_id=project_id, key=key, run_id=run_id, token=token, now=now)
        lease = LeaseRow(
            run_id=run_id, token=token, pid=pid, host=host, acquired_at=now, heartbeat_at=now, accepting=True
        )
        return LeaseTake(lease=lease, displaced=current)

    def release_claims(self, run_id: str, token: str) -> None:
        """Delete `run_id`'s claims held under `token`, in every project; any other row is untouched."""
        with self._store.connect() as connection:
            connection.execute("DELETE FROM run_claims WHERE run_id = ? AND token = ?", (run_id, token))

    def replace_claims(
        self,
        run_id: str,
        *,
        project_id: int,
        token: str,
        now: datetime,
        is_live: Callable[[LeaseRow], bool],
        claims: Iterable[str],
    ) -> None:
        """Make `run_id`'s claims under `token` in `project_id` exactly the keys of `claims`, or change nothing.

        Does not commit: run it inside the caller's write transaction so the check and the writes are one locked write.
        `claims` is read once; a key given twice counts once. First every key, in the order given, is checked as
        `claim_conflicts` checks it: the first one another run of `project_id` holds under a live lease (by `is_live`)
        raises `ClaimHeldError` naming that lease, and no row is written. Otherwise the token's claims in `project_id`
        whose key is not in `claims` are deleted, a key the token already holds keeps its row and its `claimed_at`, and
        every other key is upserted as `(project_id, key, run_id, token, now)`, taking over a row of a run whose lease
        is not live, or of an older token of `run_id`. Rows of other projects, other runs' live claims and claims of
        other tokens not in `claims` are untouched. `run_leases` and `run_controls` are not touched, and whether `token`
        holds `run_id`'s lease is not checked. A `project_id` with no `projects` row raises `sqlite3.IntegrityError`
        when a key is written.
        """
        keys = list(dict.fromkeys(claims))
        with self._store.connect() as connection:
            conflicts = self.claim_conflicts(keys, project_id=project_id, is_live=is_live, run_id=run_id)
            if conflicts:
                key, holder = conflicts[0]
                raise ClaimHeldError(key, holder)
            held = {
                row["key"]
                for row in connection.execute(
                    "SELECT key FROM run_claims WHERE project_id = ? AND run_id = ? AND token = ?",
                    (project_id, run_id, token),
                )
            }
            for key in held.difference(keys):
                connection.execute("DELETE FROM run_claims WHERE project_id = ? AND key = ?", (project_id, key))
            for key in keys:
                if key not in held:
                    self._upsert_claim(connection, project_id=project_id, key=key, run_id=run_id, token=token, now=now)

    def beat(self, run_id: str, token: str, now: datetime) -> None:
        """Move the heartbeat of `run_id`'s lease to `now`, if `token` still holds it; otherwise nothing changes."""
        with self._store.connect() as connection:
            connection.execute(
                "UPDATE run_leases SET heartbeat_at = ? WHERE run_id = ? AND token = ?", (iso(now), run_id, token)
            )

    def close_window(self, run_id: str, token: str) -> None:
        """Stop `run_id`'s lease under `token` accepting control requests (`accepting = 0`); otherwise nothing changes."""
        with self._store.connect() as connection:
            connection.execute("UPDATE run_leases SET accepting = 0 WHERE run_id = ? AND token = ?", (run_id, token))

    def release_lease(self, run_id: str, token: str) -> None:
        """Delete `run_id`'s lease, if `token` still holds it; otherwise nothing changes."""
        with self._store.connect() as connection:
            connection.execute("DELETE FROM run_leases WHERE run_id = ? AND token = ?", (run_id, token))

    def set_lease_holder(self, run_id: str, token: str, *, pid: int, host: str) -> None:
        """Name `pid` on `host` as `run_id`'s lease holder, if `token` still holds it; otherwise nothing changes."""
        with self._store.connect() as connection:
            connection.execute(
                "UPDATE run_leases SET pid = ?, host = ? WHERE run_id = ? AND token = ?", (pid, host, run_id, token)
            )

    def pending_controls(
        self, run_id: str, token: str, *, connection: sqlite3.Connection | None = None
    ) -> list[ControlRow]:
        """`run_id`'s unhandled requests addressed to `token`, in `seq` order. Read-only; on `connection` when given."""
        with self._reading(connection) as reading:
            rows = reading.execute(
                "SELECT * FROM run_controls WHERE run_id = ? AND lease = ? AND handled_at IS NULL ORDER BY seq",
                (run_id, token),
            ).fetchall()
        return [_control_from_row(row) for row in rows]

    def mark_control_handled(self, run_id: str, seq: int, now: datetime) -> ControlRow | None:
        """Record that `run_id`'s pending request `seq` was applied at `now`, and return the row as it now stands.

        An unknown `seq`, or one already handled, is left exactly as it is and gives `None`: the first handling's
        `handled_at` stands.
        """
        with self._store.connect() as connection:
            row = connection.execute("SELECT * FROM run_controls WHERE run_id = ? AND seq = ?", (run_id, seq)).fetchone()
            if row is None or row["handled_at"] is not None:
                return None
            connection.execute(
                "UPDATE run_controls SET handled_at = ? WHERE run_id = ? AND seq = ?", (iso(now), run_id, seq)
            )
        return replace(_control_from_row(row), handled_at=now)

    def _reading(self, connection: sqlite3.Connection | None) -> AbstractContextManager[sqlite3.Connection]:
        return self._store.connect() if connection is None else nullcontext(connection)

    def _upsert_claim(
        self, connection: sqlite3.Connection, *, project_id: int, key: str, run_id: str, token: str, now: datetime
    ) -> None:
        connection.execute(
            "INSERT INTO run_claims (project_id, key, run_id, token, claimed_at) VALUES (?, ?, ?, ?, ?)"
            " ON CONFLICT(project_id, key) DO UPDATE SET run_id=excluded.run_id, token=excluded.token,"
            " claimed_at=excluded.claimed_at",
            (project_id, key, run_id, token, iso(now)),
        )


def _lease_from_row(row: sqlite3.Row) -> LeaseRow:
    return LeaseRow(
        run_id=row["run_id"],
        token=row["token"],
        pid=row["pid"],
        host=row["host"],
        acquired_at=datetime.fromisoformat(row["acquired_at"]),
        heartbeat_at=datetime.fromisoformat(row["heartbeat_at"]),
        accepting=bool(row["accepting"]),
    )


def _claim_from_row(row: sqlite3.Row) -> ClaimRow:
    return ClaimRow(
        key=row["key"], run_id=row["run_id"], token=row["token"], claimed_at=datetime.fromisoformat(row["claimed_at"])
    )


def _control_from_row(row: sqlite3.Row) -> ControlRow:
    handled = row["handled_at"]
    return ControlRow(
        run_id=row["run_id"],
        seq=row["seq"],
        lease=row["lease"],
        command=row["command"],
        requested_at=datetime.fromisoformat(row["requested_at"]),
        handled_at=None if handled is None else datetime.fromisoformat(handled),
    )
