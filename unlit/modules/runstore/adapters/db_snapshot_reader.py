import sqlite3
from collections.abc import Callable

from unlit.infra.sql.transactions import read_snapshot
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import RunsDatabase


class DbSnapshotReader:
    """The base of a reader of the run database that holds `database`, `queries`, `events` and `projects`, and gives
    them only the connection of the call they serve, so their client is never opened."""

    def __init__(self, database: RunsDatabase, queries: RunQueries, events: DbEvents, projects: DbProjects) -> None:
        self._database = database
        self._queries = queries
        self._events = events
        self._projects = projects

    def _snapshot[T](self, read: Callable[[sqlite3.Connection], T]) -> T:
        connection = self._database.open_db_for_reading()
        try:
            with read_snapshot(connection):
                return read(connection)
        finally:
            connection.close()
