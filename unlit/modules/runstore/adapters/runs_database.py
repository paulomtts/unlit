import sqlite3
import time
from collections.abc import Callable
from pathlib import Path

from unlit.infra.ids import RandomIds
from unlit.infra.sql.opening import enable_wal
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
from unlit.modules.runstore.domain.errors import StoreSchemaError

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
        connection and raises `StoreSchemaError` before anything is written, so the file's bytes are unchanged. The WAL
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

    @staticmethod
    def store_id(connection: sqlite3.Connection) -> str | None:
        """The database's `STORE_ID_KEY` value from `meta`, or `None` when there is no such row.

        Never writes, commits or mints; any row factory works.
        """
        row = connection.execute("SELECT value FROM meta WHERE key = ?", (STORE_ID_KEY,)).fetchone()
        return None if row is None else row[0]
