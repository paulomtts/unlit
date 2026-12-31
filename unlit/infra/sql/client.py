import logging
import os
import sqlite3
import threading
import time
import weakref
from collections.abc import Collection, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

_BUSY_TIMEOUT = 10.0
_WAL_RETRY = 0.01
_SIDE_FILES = ("-wal", "-shm")

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Migration:
    """One step of the schema: its statements, run in order, bring the store to `version`."""

    version: int
    statements: tuple[str, ...]


class SqliteClient:
    """One connection per thread to one SQLite file, brought up to the newest migration when the thread first asks.

    A thread's connection is reused by every later `connect()` on that thread until `close()` or the end of the process.
    A process forked from one that used the client never uses or closes the connections it inherited: its first
    `connect()` on each thread opens a fresh one. A process that is about to fork calls `close_for_fork()` first:
    SQLite takes no lock for a connection a forked child opens beside an inherited one, so the child's connections
    would hold no lock another process could see, and the last other process to close the database would delete the
    `-wal` and `-shm` files under them.

    When the `-wal` or `-shm` file a thread's connection opened with is gone or replaced by another file, the
    thread's next outermost `connect()` logs a warning, closes the connections of every thread of the client without
    the checkpoint and the file removal SQLite makes when the last connection closes (they would overwrite or delete
    the files the other connections now use), and opens a fresh one, so a write never goes to a file that no other
    connection can see.

    Its methods may be called from several threads at once. The one lock is held only to read and change which
    connection belongs to which thread: never while a connection opens, closes or runs a statement, and never across
    a call into another object that takes a lock of its own but `threading.enumerate`. A forked child gets a new one.
    """

    def __init__(self, path: Path, migrations: Sequence[Migration]) -> None:
        self._path = path
        self._migrations = tuple(migrations)
        self._local = threading.local()
        self._inherited: list[sqlite3.Connection] = []
        self._opened: dict[int, sqlite3.Connection] = {}
        self._lock = threading.Lock()
        _CLIENTS.add(self)

    def leave_inherited_connections(self) -> None:
        """In a forked child, set aside every connection inherited, of the forking thread and of the threads the child
        does not have, unused and never closed, so the next `connect()` on any thread opens a fresh one. Waits for
        nothing: a lock another thread held at the fork is replaced."""
        self._lock = threading.Lock()
        connection = getattr(self._local, "connection", None)
        if connection is not None:
            self._inherited.append(connection)
        self._inherited.extend(self._opened.values())
        self._opened = {}
        self._local = threading.local()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        """The calling thread's connection: WAL, foreign keys on, rows read by column name, the pending migrations applied.

        The folder of the file and the file itself are created when missing. The connection stays open on exit, and a
        transaction still open when the outermost block exits is rolled back, whatever happened. Blocks nested on one
        thread share the connection, and only the outermost one ends its transaction. A connection must not leave the
        thread that obtained it.
        """
        local = self._local
        connection = getattr(local, "connection", None)
        depth = getattr(local, "depth", 0)
        if connection is not None and depth == 0 and self._side_files_replaced():
            logger.warning("%s: its -wal or -shm file was removed or replaced; reopening the connection", self._path)
            self.close_all(checkpoint=False)
            connection = None
        if connection is None:
            connection, local = self._open()
        local.depth = depth + 1
        try:
            yield connection
        finally:
            local.depth = depth
            if depth == 0 and connection.in_transaction:
                connection.rollback()

    def close(self) -> None:
        """Close the calling thread's connection, if it has one. The next `connect()` on the thread opens a fresh one."""
        with self._lock:
            connection = getattr(self._local, "connection", None)
            self._local.connection = None
            kept = self._opened.pop(threading.get_ident(), None)
        if connection is not None:
            connection.close()
        elif kept is not None:
            self._close_each([kept])

    def close_all(self, *, checkpoint: bool = True) -> None:
        """Close the connection of every thread, so each thread's next `connect()` opens a fresh one.

        With `checkpoint=False` a connection closes without writing its WAL into the database and without removing
        the `-wal` and `-shm` files. A thread that is running a statement on its connection at that moment fails with
        `sqlite3.ProgrammingError`; its next `connect()` opens a fresh one too.
        """
        with self._lock:
            opened = list(self._opened.values())
            self._opened.clear()
            self._local = threading.local()
        self._close_each(opened, checkpoint=checkpoint)

    def _close_each(self, connections: Sequence[sqlite3.Connection], *, checkpoint: bool = True) -> None:
        for connection in connections:
            try:
                if not checkpoint:
                    connection.setconfig(sqlite3.SQLITE_DBCONFIG_NO_CKPT_ON_CLOSE, True)
                connection.close()
            except sqlite3.Error:
                logger.exception("%s: closing a connection failed", self._path)

    def _side_file_ids(self) -> tuple[tuple[int, int] | None, ...]:
        found: list[tuple[int, int] | None] = []
        for suffix in _SIDE_FILES:
            try:
                stat = os.stat(f"{self._path}{suffix}")
            except OSError:
                found.append(None)
            else:
                found.append((stat.st_dev, stat.st_ino))
        return tuple(found)

    def _side_files_replaced(self) -> bool:
        stamped = getattr(self._local, "side_files", None)
        if stamped is None:
            return False
        now = self._side_file_ids()
        if all(before is None for before in stamped):
            self._local.side_files = now
            return False
        return any(before is not None and before != after for before, after in zip(stamped, now, strict=True))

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

    def _open(self) -> tuple[sqlite3.Connection, threading.local]:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self._path, timeout=_BUSY_TIMEOUT, check_same_thread=False)
        try:
            connection.row_factory = sqlite3.Row
            _use_wal(connection)
            connection.execute("PRAGMA foreign_keys=ON")
            self._migrate(connection)
        except BaseException:
            connection.close()
            raise
        ended, local = self._register(connection)
        local.side_files = self._side_file_ids()
        self._close_each(ended)
        return connection, local

    def _held_by(self, live: Mapping[int, str]) -> str | None:
        """The name of a thread of `live` (ident to name) that holds a connection of this client, or `None`."""
        with self._lock:
            held = [ident for ident in self._opened if ident in live]
        return live[held[0]] if held else None

    def _close_unless_held(self, live: Collection[int]) -> None:
        """Close the calling thread's connection and those of every thread whose ident is not in `live`, so the
        calling thread's next `connect()` opens a fresh one."""
        with self._lock:
            connection = getattr(self._local, "connection", None)
            self._local.connection = None
            gone = [self._opened.pop(ident) for ident in list(self._opened) if ident not in live]
        if connection is not None and connection not in gone:
            gone.append(connection)
        self._close_each(gone)

    def _register(self, connection: sqlite3.Connection) -> tuple[list[sqlite3.Connection], threading.local]:
        """Make `connection` the calling thread's, and answer the connections of ended threads, no longer kept, for the
        caller to close (those whose ident no thread has now, and one an ended thread left under this thread's ident),
        and the thread values `connection` was put in, which a `close_all` may replace at any moment after."""
        mine = threading.get_ident()
        with self._lock:
            alive = {thread.ident for thread in threading.enumerate()} - {mine}
            ended = [self._opened.pop(ident) for ident in list(self._opened) if ident not in alive]
            self._opened[mine] = connection
            local = self._local
            local.connection = connection
        return ended, local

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


def close_every_connection() -> None:
    """Close the connections every `SqliteClient` of this process holds, on every thread."""
    for client in list(_CLIENTS):
        client.close_all()


class ForkWithLiveConnectionsError(RuntimeError):
    """Raised before a fork when a live thread other than the caller holds a connection of a `SqliteClient`."""

    def __init__(self, thread: str, path: Path) -> None:
        super().__init__(
            f"cannot fork: thread {thread} holds an open connection to {path}; "
            "a child forked now could lose a committed write or hang inside SQLite"
        )


def close_for_fork() -> None:
    """Make this process ready to fork: refuse when another live thread holds a connection of any `SqliteClient`,
    else close the connections of the calling thread and of ended threads.

    When a thread other than the caller is alive and holds a connection of any client, it raises
    `ForkWithLiveConnectionsError` naming that thread and that client's path, and has closed nothing in any client:
    every connection of every thread, the caller's included, still answers, and each thread's next `connect()` reuses
    its own. Which holder is named when there are several is not part of the contract. A live thread that has no
    connection of a client, because it never connected or called `close()`, does not refuse. Otherwise the calling
    thread's connection and those ended threads left are closed in every client; a close that fails is logged and the
    others still close. The calling thread's next `connect()` of each client then opens a fresh one.

    A thread is known by its ident, which the system gives again once a thread has ended. So a connection an ended thread
    left counts as held by a live thread that has its ident now, and the fork is refused though no live thread uses it,
    until that thread connects itself or ends.
    """
    mine = threading.get_ident()
    live = {thread.ident: thread.name for thread in threading.enumerate() if thread.ident is not None and thread.ident != mine}
    clients = list(_CLIENTS)
    for client in clients:
        holder = client._held_by(live)
        if holder is not None:
            raise ForkWithLiveConnectionsError(holder, client._path)
    for client in clients:
        client._close_unless_held(live)


def _after_fork_in_child() -> None:
    for client in list(_CLIENTS):
        client.leave_inherited_connections()


os.register_at_fork(after_in_child=_after_fork_in_child)
