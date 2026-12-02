import sqlite3
from pathlib import Path

from unlit.infra.sql.transactions import read_snapshot
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import RunsDatabase


class DbLogsReader:
    """`logs`' read of the run database: one connection from `database.open_db_for_reading()`, every read inside one
    `read_snapshot` on it, and the connection closed on every path, a raise included. Nothing is written; with no
    database file the in-memory one answers and nothing is created on disk.

    `queries` and `projects` are only ever given that connection, so their client is never opened. Any error of theirs
    (`StoreSchemaError`, `StoreBusyError`, a record's `ValueError`) propagates unchanged.
    """

    def __init__(self, database: RunsDatabase, queries: RunQueries, projects: DbProjects) -> None:
        self._database = database
        self._queries = queries
        self._projects = projects

    def run_tree(self, run_id: str, root: Path) -> dict[str, object] | None:
        """`run_id`'s `model_dump()` when `root`'s project recorded it; `None` for an unknown run, another project's
        run, or a `root` with no `projects` row."""
        connection = self._database.open_db_for_reading()
        try:
            with read_snapshot(connection):
                return self._tree(connection, run_id, root)
        finally:
            connection.close()

    def _tree(self, connection: sqlite3.Connection, run_id: str, root: Path) -> dict[str, object] | None:
        run = self._queries.load_run(run_id, connection=connection)
        if run is None:
            return None
        if self._queries.run_project_id(run_id, connection=connection) != self._projects.lookup(root, connection=connection):
            return None
        return run.model_dump()
