from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from unlit.infra.sql.client import SqliteClient
from unlit.infra.sql.transactions import immediate
from unlit.kernel.logic.iso import iso
from unlit.kernel.stop import Command
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
from unlit.modules.runstore.domain.control_request import ControlLife, ControlTarget
from unlit.modules.runstore.domain.errors import RefusedValueError
from unlit.modules.runstore.domain.journal import JournalLine
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.published import ControlRecord


class DbControlRequests:
    """Records a pause or cancel request in the run database for the process that holds the run's lease.

    `client` and `database` name the same file; `projects`, `queries`, `leases` and `events` work over `client`. Touches
    no file but the database.
    """

    def __init__(
        self,
        *,
        client: SqliteClient,
        database: RunsDatabase,
        projects: DbProjects,
        queries: RunQueries,
        leases: DbLeases,
        events: DbEvents,
    ) -> None:
        self._client = client
        self._database = database
        self._projects = projects
        self._queries = queries
        self._leases = leases
        self._events = events

    def request(
        self, run_id: str, command: Command, root: Path, now: datetime, is_live: Callable[[LeaseRow], bool]
    ) -> ControlRecord:
        """Record `command` for the run `run_id` as the repository `root` (resolved) asks, at `now`.

        The database file is created with its schema when missing; a newer file raises `StoreSchemaError`, a table
        lacking columns `StoreColumnsError`. Everything else is one `BEGIN IMMEDIATE` transaction. In it, the
        repository's project is looked up, never created. `is_live` is asked at most once, about the run's lease, and
        never when there is none. `ControlTarget.lease_for`'s refusal is raised, and nothing is written. Next the
        requests addressed to the lease's token are read. When one covers `command`, nothing is written and the answer
        is that row with `already`. Otherwise one `run_controls` row and its `control_requested` event (source `live`,
        stamped `now`) are written together, and the answer is the new row. `effective` is worked out over every row
        addressed to the token. Any error inside the transaction rolls it back and propagates unchanged, a `ValueError`
        as `RefusedValueError`; a busy database's `sqlite3.OperationalError` propagates.
        """
        self._database.open_db().close()
        try:
            with RefusedValueError.raising(), self._client.connect() as connection, immediate(connection):
                lease = self._leases.read_lease(run_id, connection=connection)
                target = ControlTarget(
                    run_id=run_id,
                    project_id=self._projects.lookup(root, connection=connection),
                    run_project_id=self._queries.run_project_id(run_id, connection=connection),
                    status=self._queries.run_status(run_id),
                    lease=lease,
                    live=lease is not None and is_live(lease),
                )
                held = target.lease_for(command, now=now)
                life = ControlLife(tuple(self._leases.control_requests(run_id, lease=held.token, connection=connection)))
                covering = life.covering(command)
                if covering is not None:
                    return ControlRecord(row=covering, already=True, effective=life.effective())
                row = self._leases.add_control(
                    run_id, project_id=target.run_project_id, lease=held.token, command=command, requested_at=now
                )
                self._events.insert(
                    project_id=target.run_project_id,
                    run_id=run_id,
                    ts=JournalLine.ts_text(now),
                    kind="control_requested",
                    payload={
                        "command": row.command,
                        "lease": row.lease,
                        "requested_at": iso(row.requested_at),
                        "control_seq": row.seq,
                    },
                    source="live",
                )
                after = ControlLife(tuple(self._leases.control_requests(run_id, lease=held.token, connection=connection)))
                return ControlRecord(row=row, already=False, effective=after.effective())
        finally:
            self._client.close()
