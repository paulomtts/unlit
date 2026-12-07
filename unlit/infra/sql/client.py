import os
import sqlite3
import threading
import time
import weakref
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

_BUSY_TIMEOUT = 10.0
_WAL_RETRY = 0.01


@dataclass(frozen=True)
class Migration:
    """One step of the schema: its statements, run in order, bring the store to `version`."""

    version: int
    statements: tuple[str, ...]


class SqliteClient:
    """One connection per thread to one SQLite file, brought up to the newest migration when the thread first asks.

    A thread's connection is reused by every later `connect()` on that thread until `close()` or the end of the process.
    A process forked from one that used the client never uses or closes the connections it inherited: its first
    `connect()` on each thread opens a fresh one.
    """

    def __init__(self, path: Path, migrations: Sequence[Migration]) -> None:
        self._path = path
        self._migrations = tuple(migrations)
        self._local = threading.local()
        self._inherited: list[sqlite3.Connection] = []
        _CLIENTS.add(self)

    def leave_inherited_connections(self) -> None:
        """In a forked child, set aside the connection the forking thread inherited, unused and never closed, so the
        next `connect()` on any thread opens a fresh one."""
        connection = getattr(self._local, "connection", None)
        if connection is not None:
            self._inherited.append(connection)
        self._local = threading.local()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        """The calling thread's connection: WAL, foreign keys on, rows read by column name, the pending migrations applied.

        The folder of the file and the file itself are created when missing. The connection stays open on exit, and a
        transaction still open when the outermost block exits is rolled back, whatever happened. Blocks nested on one
        thread share the connection, and only the outermost one ends its transaction. A connection must not leave the
        thread that obtained it.
        """
        connection = getattr(self._local, "connection", None)
        if connection is None:
            connection = self._local.connection = self._open()
        depth = getattr(self._local, "depth", 0)
        self._local.depth = depth + 1
        try:
            yield connection
        finally:
            self._local.depth = depth
            if depth == 0 and connection.in_transaction:
                connection.rollback()

    def close(self) -> None:
        """Close the calling thread's connection, if it has one. The next `connect()` on the thread opens a fresh one."""
        connection = getattr(self._local, "connection", None)
        self._local.connection = None
        if connection is not None:
            connection.close()

    @contextmanager
    def peek(self) -> Iterator[sqlite3.Connection | None]:
        """A connection to the file as it is, or `None` when the file is missing or behind the newest migration.

        Nothing is created, migrated or switched to WAL. The connection has foreign keys on and reads rows by column
        name, and is closed on exit, whatever happened. A file that is not SQLite raises `sqlite3.DatabaseError`.
        """
        if not self._path.is_file():
            yield None
            return
        connection = sqlite3.connect(self._path, timeout=_BUSY_TIMEOUT)
        try:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys=ON")
            yield connection if _version(connection) >= self._newest() else None
        finally:
            connection.close()

    def _newest(self) -> int:
        return max((migration.version for migration in self._migrations), default=0)

    def _open(self) -> sqlite3.Connection:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self._path, timeout=_BUSY_TIMEOUT)
        try:
            connection.row_factory = sqlite3.Row
            _use_wal(connection)
            connection.execute("PRAGMA foreign_keys=ON")
            self._migrate(connection)
        except BaseException:
            connection.close()
            raise
        return connection

    def _migrate(self, connection: sqlite3.Connection) -> None:
        newest = self._newest()
        if _version(connection) >= newest:
            return
        connection.commit()
        connection.execute("PRAGMA foreign_keys=OFF")
        try:
            connection.execute("BEGIN IMMEDIATE")
            try:
                self._apply(connection, newest)
            except BaseException:
                connection.rollback()
                raise
        finally:
            connection.execute("PRAGMA foreign_keys=ON")

    def _apply(self, connection: sqlite3.Connection, newest: int) -> None:
        current = _version(connection)
        if current >= newest:
            connection.rollback()
            return
        for migration in self._migrations:
            if migration.version > current:
                for statement in migration.statements:
                    connection.execute(statement)
        connection.execute(f"PRAGMA user_version = {newest}")
        connection.commit()


def _version(connection: sqlite3.Connection) -> int:
    return connection.execute("PRAGMA user_version").fetchone()[0]


def _use_wal(connection: sqlite3.Connection) -> None:
    deadline = time.monotonic() + _BUSY_TIMEOUT
    while True:
        try:
            connection.execute("PRAGMA journal_mode=WAL")
            return
        except sqlite3.OperationalError as error:
            if "locked" not in str(error) or time.monotonic() >= deadline:
                raise
            time.sleep(_WAL_RETRY)


_CLIENTS: "weakref.WeakSet[SqliteClient]" = weakref.WeakSet()


def _after_fork_in_child() -> None:
    for client in list(_CLIENTS):
        client.leave_inherited_connections()


os.register_at_fork(after_in_child=_after_fork_in_child)
