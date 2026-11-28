import sqlite3
import time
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
    """Connections to one SQLite file, each brought up to the newest migration before it is handed out."""

    def __init__(self, path: Path, migrations: Sequence[Migration]) -> None:
        self._path = path
        self._migrations = tuple(migrations)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        """A fresh connection: WAL, foreign keys on, rows read by column name, the pending migrations applied.

        The folder of the file and the file itself are created when missing. The connection is closed on exit,
        whatever happened.
        """
        connection = self._open()
        try:
            yield connection
        finally:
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
