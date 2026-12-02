import sqlite3
from collections.abc import Callable
from pathlib import Path

from unlit.infra.sql.transactions import read_snapshot
from unlit.modules.runs.contract import Run
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.run_replay import RunReplay
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
from unlit.modules.runstore.domain.errors import JournalError
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.status_read import EventCheck, StatusRead


class DbStatusReader:
    """`status`'s reads of the run database: one connection from `database.open_db_for_reading()`, every read inside
    one `read_snapshot` on it, and the connection closed on every path, a raise included. Nothing is written; with no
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
        replay: RunReplay,
    ) -> None:
        self._database = database
        self._queries = queries
        self._events = events
        self._leases = leases
        self._projects = projects
        self._replay = replay

    def read(self, run_id: str | None, project: Path | None, is_live: Callable[[LeaseRow], bool]) -> StatusRead:
        """One run as `status` shows it, read in one snapshot whose first read is the events' head (`as_of_seq`).

        `run_id` `None` is `project`'s most recent run (`RunQueries.latest_run_id`); none gives a read with no `run_id`.
        With `project` given, a run of another project, or any run when `project` has no `projects` row, reads as
        absent: `run_id` set, no `tree`. `project` `None` finds the run whichever project recorded it. For a run found:
        `tree` is the loaded run's `model_dump()`; `is_live` is asked once, about the lease row, and never without one;
        a live lease's claims (key order) are read and its events are not; every control request is read in `seq`
        order; otherwise the events are compared with the tree, and a `JournalError` or `ValueError` while reading or
        replaying them is an `unreadable` check. Any other error propagates unchanged, a record's `ValueError` from
        loading the run among them.
        """
        connection = self._database.open_db_for_reading()
        try:
            with read_snapshot(connection):
                return self._read(connection, run_id, project, is_live)
        finally:
            connection.close()

    def _read(
        self, connection: sqlite3.Connection, run_id: str | None, project: Path | None, is_live: Callable[[LeaseRow], bool]
    ) -> StatusRead:
        as_of_seq = self._events.head(connection=connection)
        store_id = self._database.store_id(connection)
        wanted = run_id
        if wanted is None:
            project_id = None if project is None else self._projects.lookup(project, connection=connection)
            wanted = self._queries.latest_run_id(project_id=project_id, connection=connection)
            if wanted is None:
                return StatusRead(as_of_seq=as_of_seq, store_id=store_id, run_id=None, tree=None)
        run = self._queries.load_run(wanted, connection=connection)
        if run is not None and project is not None:
            owner = self._queries.run_project_id(wanted, connection=connection)
            if owner != self._projects.lookup(project, connection=connection):
                run = None
        if run is None:
            return StatusRead(as_of_seq=as_of_seq, store_id=store_id, run_id=wanted, tree=None)
        lease = self._leases.read_lease(wanted, connection=connection)
        live = lease is not None and is_live(lease)
        claims = ()
        if lease is not None and live:
            claims = tuple(claim.key for claim in self._leases.held_claims(wanted, lease.token, connection=connection))
        return StatusRead(
            as_of_seq=as_of_seq,
            store_id=store_id,
            run_id=wanted,
            tree=run.model_dump(),
            lease=lease,
            live=live,
            claims=claims,
            requests=tuple(self._leases.control_requests(wanted, connection=connection)),
            events=EventCheck("live") if live else self._check(connection, wanted, run),
        )

    def _check(self, connection: sqlite3.Connection, run_id: str, run: Run) -> EventCheck:
        try:
            lines = self._events.run_lines(run_id, connection=connection)
            if not lines:
                return EventCheck("no_events")
            return EventCheck("compared", mismatches=tuple(self._replay.diverging(lines, run)))
        except (JournalError, ValueError) as error:
            return EventCheck("unreadable", error=str(error))
