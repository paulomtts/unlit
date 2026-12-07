import functools
import sqlite3
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

from unlit.infra.ids import RandomIds
from unlit.infra.sql.opening import enable_wal, live_reader_uri, open_read_only
from unlit.infra.sql.tables.attempts import ATTEMPTS
from unlit.infra.sql.tables.board_comments import BOARD_COMMENTS
from unlit.infra.sql.tables.checkpoint_floors import CHECKPOINT_FLOORS
from unlit.infra.sql.tables.checkpoints import CHECKPOINTS
from unlit.infra.sql.tables.events import EVENTS
from unlit.infra.sql.tables.meta import META
from unlit.infra.sql.tables.phases import PHASES
from unlit.infra.sql.tables.run_claims import RUN_CLAIMS
from unlit.infra.sql.tables.run_controls import RUN_CONTROLS
from unlit.infra.sql.tables.run_leases import RUN_LEASES
from unlit.infra.sql.tables.run_projects import RUN_PROJECTS
from unlit.infra.sql.tables.runs import RUNS
from unlit.infra.sql.tables.stories import STORIES
from unlit.infra.sql.tables.subtasks import SUBTASKS
from unlit.infra.sql.transactions import is_busy, read_snapshot
from unlit.modules.runstore.domain.errors import RefusedValueError, StoreBusyError, StoreColumnsError, StoreReadError, StoreSchemaError

BUSY_TIMEOUT_SECONDS = 30.0
"""How long a statement on `runs.db` waits for another connection's lock before `database is locked`."""

SCHEMA_VERSION = 1
"""The `PRAGMA user_version` this build stamps `runs.db` with and can open."""

STORE_ID_KEY = "store_id"
"""The `meta` key of the database's identity: 32 lowercase hex characters, minted once and never changed."""

SCHEMA: tuple[str, ...] = (
    *RUN_PROJECTS,
    *RUNS,
    *STORIES,
    *SUBTASKS,
    *PHASES,
    *ATTEMPTS,
    *CHECKPOINTS,
    *CHECKPOINT_FLOORS,
    *RUN_CONTROLS,
    *RUN_LEASES,
    *RUN_CLAIMS,
    *BOARD_COMMENTS,
    *META,
    *EVENTS,
)
"""Every statement of the run database, in order; each is `IF NOT EXISTS`, so applying it again changes nothing."""


class RunsDatabase:
    """Opens the run database file `path`. Every connection it returns reads rows as `sqlite3.Row` and may be used
    from any thread; `monotonic` and `sleep` drive only the wait for the WAL switch."""

    def __init__(
        self,
        path: Path,
        ids: RandomIds,
        monotonic: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._path = path
        self._ids = ids
        self._monotonic = monotonic
        self._sleep = sleep

    def open_db(self) -> sqlite3.Connection:
        """A writing connection on `path` in WAL mode, with every statement of `SCHEMA` applied, the file stamped
        `SCHEMA_VERSION` and a store id present, all committed; no transaction is open on return.

        The folder of `path` and its parents are created. A `user_version` above `SCHEMA_VERSION` closes the
        connection and raises `StoreSchemaError` before anything is written, so the file's bytes are unchanged; so does
        a table already in the file that lacks a column of `SCHEMA`, with `StoreColumnsError`. The WAL
        switch is retried while another connection holds a lock, until `BUSY_TIMEOUT_SECONDS` have passed. A missing
        `STORE_ID_KEY` row is inserted with a fresh 32-character lowercase hex id; an existing one is never changed.
        Rows already in the file are kept. On any error after connecting, the connection is closed and the error raised
        unchanged.
        """
        self._path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self._path, timeout=BUSY_TIMEOUT_SECONDS, check_same_thread=False)
        try:
            connection.row_factory = sqlite3.Row
            found = connection.execute("PRAGMA user_version").fetchone()[0]
            if found > SCHEMA_VERSION:
                raise StoreSchemaError(self._path, found, SCHEMA_VERSION)
            missing = _missing_columns(connection)
            if missing:
                raise StoreColumnsError(self._path, missing)
            enable_wal(connection, BUSY_TIMEOUT_SECONDS, self._monotonic, self._sleep)
            for statement in SCHEMA:
                connection.execute(statement)
            connection.execute(
                "INSERT INTO meta (key, value) VALUES (?, ?) ON CONFLICT(key) DO NOTHING",
                (STORE_ID_KEY, self._ids.new().hex),
            )
            if found < SCHEMA_VERSION:
                connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
            connection.commit()
        except BaseException:
            connection.close()
            raise
        return connection

    def open_db_for_reading(self) -> sqlite3.Connection:
        """A connection that reads the run database and, for a current file, never writes it.

        No file at `path`: an in-memory database with every statement of `SCHEMA` applied, and nothing created on disk.
        A `user_version` above `SCHEMA_VERSION`: `StoreSchemaError`, nothing created or changed. `SCHEMA_VERSION` with
        every table and column of `SCHEMA` present (extra ones allowed): a read-only connection that refuses any write.
        Anything older (unstamped, or a table or column missing): `open_db()`, which stamps the file and mints a store
        id, or raises `StoreColumnsError` when a table lacks a column.
        """
        if not self._path.exists():
            memory = sqlite3.connect(":memory:", check_same_thread=False)
            memory.row_factory = sqlite3.Row
            for statement in SCHEMA:
                memory.execute(statement)
            return memory
        connection = open_read_only(self._path, BUSY_TIMEOUT_SECONDS)
        connection.row_factory = sqlite3.Row
        try:
            found = connection.execute("PRAGMA user_version").fetchone()[0]
            if found > SCHEMA_VERSION:
                raise StoreSchemaError(self._path, found, SCHEMA_VERSION)
            current = found == SCHEMA_VERSION and _has_current_schema(connection)
        except BaseException:
            connection.close()
            raise
        if current:
            return connection
        connection.close()
        return self.open_db()

    @contextmanager
    def reading(self) -> Iterator[sqlite3.Connection]:
        """One `open_db_for_reading()` connection inside one `read_snapshot`, closed on every exit; yields it.

        A `sqlite3.OperationalError` raised while opening or reading becomes `StoreBusyError` when `is_busy`, naming
        the `BUSY_TIMEOUT_SECONDS` wait it followed, and `StoreReadError` otherwise, with the database's text and
        the error as `__cause__`. A `ValueError` raised while reading leaves as `RefusedValueError`. Every other error
        propagates unchanged.
        """
        try:
            connection = self.open_db_for_reading()
            try:
                with RefusedValueError.raising(), read_snapshot(connection):
                    yield connection
            finally:
                connection.close()
        except sqlite3.OperationalError as error:
            if is_busy(error):
                raise StoreBusyError(
                    "read", 1, BUSY_TIMEOUT_SECONDS, budget_attempts=1, budget_seconds=BUSY_TIMEOUT_SECONDS
                ) from error
            raise StoreReadError(str(error)) from error

    def open_reader(self) -> sqlite3.Connection:
        """A read-only connection on the existing file `path`, which another connection may be writing.

        Each statement sees what was committed when it began, never another connection's open transaction. Any write
        raises `sqlite3.OperationalError`. A missing file raises `sqlite3.OperationalError` and nothing is created. The
        schema version is not checked.
        """
        connection = sqlite3.connect(
            live_reader_uri(self._path), uri=True, timeout=BUSY_TIMEOUT_SECONDS, check_same_thread=False
        )
        connection.row_factory = sqlite3.Row
        return connection

    @staticmethod
    def store_id(connection: sqlite3.Connection) -> str | None:
        """The database's `STORE_ID_KEY` value from `meta`, or `None` when there is no such row.

        Never writes, commits or mints; any row factory works.
        """
        row = connection.execute("SELECT value FROM meta WHERE key = ?", (STORE_ID_KEY,)).fetchone()
        return None if row is None else row[0]


def _table_columns(connection: sqlite3.Connection) -> dict[str, set[str]]:
    tables = [row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
    return {table: {row[1] for row in connection.execute(f"PRAGMA table_info({table})")} for table in tables}


@functools.cache
def _current_columns() -> dict[str, set[str]]:
    memory = sqlite3.connect(":memory:")
    try:
        for statement in SCHEMA:
            memory.execute(statement)
        return _table_columns(memory)
    finally:
        memory.close()


def _has_current_schema(connection: sqlite3.Connection) -> bool:
    found = _table_columns(connection)
    return all(columns <= found.get(table, set()) for table, columns in _current_columns().items())


def _missing_columns(connection: sqlite3.Connection) -> list[str]:
    found = _table_columns(connection)
    return sorted(
        f"{table}.{column}"
        for table, columns in _current_columns().items()
        if table in found
        for column in columns - found[table]
    )
