import sqlite3
from pathlib import Path

from unlit.modules.runstore.adapters.db_snapshot_reader import DbSnapshotReader
from unlit.modules.runstore.domain.errors import UnknownRunError
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.watch_read import WatchPoll, WatchStart


class DbWatchReader(DbSnapshotReader):
    """`watch`'s reads of the run database: each call opens its own connection from `database.open_db_for_reading()`,
    makes every read inside one `read_snapshot` on it, and closes it on every path, a raise included. Nothing is written;
    with no database file the in-memory one answers and nothing is created on disk.

    `queries`, `events` and `projects` are only ever given that connection, so their client is never opened. Any error
    of theirs (`StoreSchemaError`, `StoreBusyError`, a row's decoding `ValueError`) propagates unchanged.
    """

    def start(self) -> WatchStart:
        """The events' machine-wide head and the database's store id, both read in one snapshot."""
        return self._snapshot(self._start)

    def check_run(self, run_id: str) -> None:
        """`UnknownRunError(run_id, None)` unless an `events` row or a `runs` row knows `run_id`."""
        self._snapshot(lambda connection: self._check(connection, run_id))

    def read(self, run_id: str | None, project: Path | None, after_seq: int) -> tuple[EventRow, ...]:
        """The rows above `after_seq`, ascending by `seq`: `run_id`'s only when given (checked first, as `check_run`),
        `project`'s only when given (looked up by `DbProjects.lookup`; none when it has no `projects` row)."""
        return self._snapshot(lambda connection: self._rows(connection, run_id, project, after_seq))

    def poll(self, after_seq: int, run_id: str | None, project: Path | None, project_id: int | None) -> WatchPoll:
        """One poll above `after_seq`: `project` is looked up only while `project_id` is `None`, and while it has no
        `projects` row no row is read."""
        return self._snapshot(lambda connection: self._poll(connection, after_seq, run_id, project, project_id))

    def _start(self, connection: sqlite3.Connection) -> WatchStart:
        return WatchStart(self._events.head(connection=connection), self._database.store_id(connection))

    def _check(self, connection: sqlite3.Connection, run_id: str) -> None:
        if not self._queries.run_known(run_id, connection=connection):
            raise UnknownRunError(run_id, None)

    def _rows(
        self, connection: sqlite3.Connection, run_id: str | None, project: Path | None, after_seq: int
    ) -> tuple[EventRow, ...]:
        if run_id is not None:
            self._check(connection, run_id)
        project_id = None
        if project is not None:
            project_id = self._projects.lookup(project, connection=connection)
            if project_id is None:
                return ()
        return tuple(self._events.read(after_seq=after_seq, run_id=run_id, project_id=project_id, connection=connection))

    def _poll(
        self, connection: sqlite3.Connection, after_seq: int, run_id: str | None, project: Path | None, project_id: int | None
    ) -> WatchPoll:
        if project is not None and project_id is None:
            project_id = self._projects.lookup(project, connection=connection)
            if project_id is None:
                return WatchPoll(None, ())
        rows = self._events.read(after_seq=after_seq, run_id=run_id, project_id=project_id, connection=connection)
        return WatchPoll(project_id, tuple(rows))
