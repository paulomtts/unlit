import sqlite3
from pathlib import Path

from unlit.infra.sql.transactions import read_snapshot
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
from unlit.modules.runstore.domain.errors import UnknownRunError
from unlit.modules.runstore.domain.events_read import EventsRead


class DbEventsReader:
    """`events`' reads of the run database: one connection from `database.open_db_for_reading()`, every read inside one
    `read_snapshot` on it whose first statement is the events' head, and the connection closed on every path, a raise
    included. Nothing is written; with no database file the in-memory one answers and nothing is created on disk.

    `queries`, `events` and `projects` are only ever given that connection, so their client is never opened. Any error
    of theirs propagates unchanged.
    """

    def __init__(self, database: RunsDatabase, queries: RunQueries, events: DbEvents, projects: DbProjects) -> None:
        self._database = database
        self._queries = queries
        self._events = events
        self._projects = projects

    def read_run(
        self, run_id: str, after_seq: int | None, limit: int | None, tail: int | None, before_seq: int | None
    ) -> EventsRead:
        """`run_id`'s events in one window, ascending by `seq`, with the machine-wide head read first.

        A run with no `events` row and no `runs` row raises `UnknownRunError(run_id, None)`. The window, from flags
        already checked: `tail` given, the run's last `tail` rows; else `before_seq` given, the nearest `limit` rows
        below it (all with no `limit`); else the first `limit` rows above `after_seq` (0 when `None`). No row is above
        the head, and no other run's row is read.
        """
        connection = self._database.open_db_for_reading()
        try:
            with read_snapshot(connection):
                return self._run(connection, run_id, after_seq, limit, tail, before_seq)
        finally:
            connection.close()

    def read_escalations(self, project: Path | None, after_seq: int | None, limit: int | None) -> EventsRead:
        """Every run's escalation events (`DbEvents.read_escalations`), or `project`'s only, the first `limit` above
        `after_seq` (0 when `None`), with the machine-wide head read first.

        `project` is looked up by `DbProjects.lookup`, so every spelling of one folder matches; one with no `projects`
        row reads as no row, with the head still read.
        """
        connection = self._database.open_db_for_reading()
        try:
            with read_snapshot(connection):
                return self._escalations(connection, project, after_seq, limit)
        finally:
            connection.close()

    def _run(
        self,
        connection: sqlite3.Connection,
        run_id: str,
        after_seq: int | None,
        limit: int | None,
        tail: int | None,
        before_seq: int | None,
    ) -> EventsRead:
        head = self._events.head(connection=connection)
        if not self._queries.run_known(run_id, connection=connection):
            raise UnknownRunError(run_id, None)
        if tail is not None:
            rows = self._events.read_last(limit=tail, run_id=run_id, connection=connection)
        elif before_seq is not None:
            rows = self._events.read_last(before_seq=before_seq, limit=limit, run_id=run_id, connection=connection)
        else:
            rows = self._events.read(after_seq=after_seq or 0, limit=limit, run_id=run_id, connection=connection)
        return EventsRead(head, tuple(rows))

    def _escalations(
        self, connection: sqlite3.Connection, project: Path | None, after_seq: int | None, limit: int | None
    ) -> EventsRead:
        head = self._events.head(connection=connection)
        project_id = None
        if project is not None:
            project_id = self._projects.lookup(project, connection=connection)
            if project_id is None:
                return EventsRead(head, ())
        rows = self._events.read_escalations(after_seq=after_seq or 0, limit=limit, project_id=project_id, connection=connection)
        return EventsRead(head, tuple(rows))
