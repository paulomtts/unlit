import sqlite3
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from unlit.infra.sql.transactions import read_snapshot
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
from unlit.modules.runstore.domain.errors import UnknownRunError
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.run_cursor import ALL_PROJECTS, AllProjects, RunCursor
from unlit.modules.runstore.domain.runs_read import RunsEntry, RunsRead


class DbRunsReader:
    """`runs`' reads of the run database: one connection from `database.open_db_for_reading()`, every read inside one
    `read_snapshot` on it, and the connection closed on every path, a raise included. Nothing is written; with no
    database file the in-memory one answers and nothing is created on disk.

    `queries`, `events`, `leases` and `projects` are only ever given that connection, so their client is never opened.
    """

    def __init__(
        self,
        database: RunsDatabase,
        queries: RunQueries,
        events: DbEvents,
        leases: DbLeases,
        projects: DbProjects,
    ) -> None:
        self._database = database
        self._queries = queries
        self._events = events
        self._leases = leases
        self._projects = projects

    def read(
        self, project: Path | None, limit: int | None, before: str | None, is_live: Callable[[LeaseRow], bool]
    ) -> RunsRead:
        """`project`'s runs (every project's when `None`), newest first, each with its lease, read in one snapshot whose
        first read is the events' head (`as_of_seq`, machine-wide), then the database's `store_id`.

        `project` is a resolved folder; one with no `projects` row lists no run. `limit` keeps at most that many runs.
        `before` starts the page after a run: a run id of the scope first (any run when `project` is `None`); a run of
        another project, or any run when `project` has no `projects` row, raises the scoped `UnknownRunError`. A value
        that is no run id is read by `datetime.fromisoformat` (a date alone is midnight, a naive value UTC) and keeps
        the runs started strictly before it; one that is neither raises the cursor `UnknownRunError`. `is_live` is asked
        once per lease row, and never for a run without one. Any other error propagates unchanged.
        """
        connection = self._database.open_db_for_reading()
        try:
            with read_snapshot(connection):
                return self._read(connection, project, limit, before, is_live)
        finally:
            connection.close()

    def _read(
        self,
        connection: sqlite3.Connection,
        project: Path | None,
        limit: int | None,
        before: str | None,
        is_live: Callable[[LeaseRow], bool],
    ) -> RunsRead:
        as_of_seq = self._events.head(connection=connection)
        store_id = self._database.store_id(connection)
        scope = ALL_PROJECTS if project is None else self._projects.lookup(project, connection=connection)
        start = None if before is None else self._start(connection, before, scope, project)
        entries = []
        for summary in self._queries.list_runs(project_id=scope, limit=limit, before=start, connection=connection):
            lease = self._leases.read_lease(summary.id, connection=connection)
            entries.append(RunsEntry(summary, lease, lease is not None and is_live(lease)))
        return RunsRead(as_of_seq=as_of_seq, store_id=store_id, entries=tuple(entries))

    def _start(
        self, connection: sqlite3.Connection, before: str, scope: int | None | AllProjects, project: Path | None
    ) -> RunCursor | datetime:
        found = self._queries.run_cursor(before, connection=connection)
        if found is not None:
            cursor, project_id = found
            if isinstance(scope, AllProjects) or (scope is not None and project_id == scope):
                return cursor
            raise UnknownRunError(before, project)
        try:
            return datetime.fromisoformat(before)
        except ValueError:
            raise UnknownRunError(before, None, cursor=True) from None
