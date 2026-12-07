"""Unit: `DbControlRequests` records a pause or a cancel on a real run database, or refuses it and writes nothing."""

import contextlib
import json
import sqlite3
from collections.abc import Sequence
from contextlib import closing
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from unlit.infra.files import LocalFiles
from unlit.infra.ids import RandomIds
from unlit.infra.sql.client import SqliteClient
from unlit.modules.runstore.adapters.db_control_requests import DbControlRequests
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
from unlit.modules.runstore.domain.errors import (
    DeadRunError,
    NotAcceptingError,
    NotRunningError,
    RefusedValueError,
    UnknownRunError,
)
from unlit.modules.runstore.domain.journal import JournalLine
from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow
from unlit.modules.runstore.domain.published import ControlRecord

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

TS = "2026-10-07T11:00:00+00:00"

RUN = "run-c"

LIFE = "life-2"

LEASE = LeaseRow(
    run_id=RUN, token=LIFE, pid=41, host="h", acquired_at=NOW - timedelta(minutes=5),
    heartbeat_at=NOW - timedelta(seconds=5), accepting=True,
)

STALE = replace(LEASE, heartbeat_at=NOW - timedelta(seconds=31))

UNKNOWN = "run 'run-c' is not in the projection (`unlit runs` lists the ones that are)"

NO_LEASE = (
    "run run-c is recorded started but no process holds its lease; it is not running, so `unlit resume run-c` picks it"
    " up, or `unlit reset run-c` closes it"
)

DEAD = (
    "run run-c is not running: its lease is held by pid 41 on h, last heartbeat 31s ago; `unlit resume run-c` picks it"
    " up, or `unlit reset run-c` closes it"
)

CLOSING = "run run-c is finishing and no longer accepts pause or cancel; `unlit status run-c` shows how it ends"


def _not_running(status: str) -> str:
    return (
        f"run run-c is {status}, not started, so there is nothing to pause; `unlit status run-c` shows it, and"
        " `unlit resume run-c` continues a stopped or escalated run"
    )


def _at(seconds: float) -> datetime:
    return NOW + timedelta(seconds=seconds)


def _live(lease: LeaseRow) -> bool:
    return True


def _dead(lease: LeaseRow) -> bool:
    return False


class _Asked:
    """An `is_live` that answers `True` and keeps every lease it was asked about."""

    def __init__(self) -> None:
        self.rows: list[LeaseRow] = []

    def __call__(self, lease: LeaseRow) -> bool:
        self.rows.append(lease)
        return True


class _FailingEvents(DbEvents):
    """A `DbEvents` whose every insert fails as a full disk does."""

    def insert(self, **fields: object) -> object:
        raise sqlite3.OperationalError("disk I/O error")


def _root(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir(exist_ok=True)
    return LocalFiles().real_path(repo)


def _db(tmp_path: Path) -> Path:
    return tmp_path / "data" / "runs.db"


def _adapter(tmp_path: Path, events: type[DbEvents] = DbEvents) -> DbControlRequests:
    client = SqliteClient(_db(tmp_path), ())
    return DbControlRequests(
        client=client, database=RunsDatabase(_db(tmp_path), RandomIds()), projects=DbProjects(client, LocalFiles()),
        queries=RunQueries(client), leases=DbLeases(client), events=events(client),
    )


def _seed(
    tmp_path: Path, *, owner: str = "repo", status: str | None = "started", lease: LeaseRow | None = LEASE,
    controls: Sequence[ControlRow] = (),
) -> None:
    """Seed the run `RUN` with `status` (`None`: no `runs` row), `lease` (`None`: no lease row) and `controls`.

    `owner` `repo`: the run belongs to the requesting repository's project (id 1); `other`: to the project of
    `/elsewhere`, the requesting repository having a row too; `unseen`: to `/elsewhere`'s project, the requesting
    repository having no row."""
    root = _root(tmp_path)
    with closing(RunsDatabase(_db(tmp_path), RandomIds()).open_db()) as connection:
        own = None
        if owner != "unseen":
            own = connection.execute("INSERT INTO projects (repo_dir, created_at) VALUES (?, ?)", (str(root), TS)).lastrowid
        other = connection.execute("INSERT INTO projects (repo_dir, created_at) VALUES ('/elsewhere', ?)", (TS,)).lastrowid
        project = own if owner == "repo" else other
        if status is not None:
            connection.execute(
                "INSERT INTO runs (project_id, id, workflow, repo_dir, base_branch, branch_prefix, status, started_at,"
                " config, milestone_id) VALUES (?, ?, 'task', '/repo', 'main', 'unlit/', ?, NULL, '{}', NULL)",
                (project, RUN, status),
            )
        if lease is not None:
            connection.execute(
                "INSERT INTO run_leases (project_id, run_id, token, pid, host, acquired_at, heartbeat_at, accepting)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (project, RUN, lease.token, lease.pid, lease.host, lease.acquired_at.isoformat(),
                 lease.heartbeat_at.isoformat(), int(lease.accepting)),
            )
        for row in controls:
            connection.execute(
                "INSERT INTO run_controls (project_id, run_id, seq, lease, command, requested_at, handled_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (project, RUN, row.seq, row.lease, row.command, row.requested_at.isoformat(),
                 None if row.handled_at is None else row.handled_at.isoformat()),
            )
        connection.commit()


def _control(seq: int, lease: str, command: str, requested_at: datetime, handled_at: datetime | None = None) -> ControlRow:
    return ControlRow(run_id=RUN, seq=seq, lease=lease, command=command, requested_at=requested_at, handled_at=handled_at)


def _tables(tmp_path: Path) -> dict[str, list[tuple]]:
    with closing(sqlite3.connect(_db(tmp_path))) as connection:
        return {
            table: connection.execute(f"SELECT * FROM {table} ORDER BY rowid").fetchall()
            for table in ("projects", "run_controls", "events")
        }


def _controls(tmp_path: Path) -> list[tuple[str, str]]:
    with closing(sqlite3.connect(_db(tmp_path))) as connection:
        return connection.execute("SELECT lease, command FROM run_controls WHERE run_id = ? ORDER BY seq", (RUN,)).fetchall()


def _events(tmp_path: Path) -> list[tuple]:
    with closing(sqlite3.connect(_db(tmp_path))) as connection:
        return connection.execute(
            "SELECT project_id, source, schema, story_id, card_id, phase, attempt, ts, kind, payload, run_seq FROM events"
            " WHERE run_id = ? ORDER BY seq",
            (RUN,),
        ).fetchall()


@pytest.mark.parametrize("seed, is_live, error, message", [
    pytest.param({"status": None, "lease": None}, _live, UnknownRunError, UNKNOWN, id="unknown-run"),
    pytest.param({"owner": "other"}, _live, UnknownRunError, UNKNOWN, id="another-projects-run"),
    pytest.param({"owner": "unseen"}, _live, UnknownRunError, UNKNOWN, id="unseen-repository"),
    pytest.param({"status": "stopped"}, _live, NotRunningError, _not_running("stopped"), id="not-started-stopped"),
    pytest.param({"status": "escalated"}, _live, NotRunningError, _not_running("escalated"), id="not-started-escalated"),
    pytest.param({"status": "done"}, _live, NotRunningError, _not_running("done"), id="not-started-done"),
    pytest.param({"status": "cancelled"}, _live, NotRunningError, _not_running("canceled"), id="not-started-cancelled"),
    pytest.param({"lease": None}, _live, DeadRunError, NO_LEASE, id="no-lease"),
    pytest.param({"lease": STALE}, _dead, DeadRunError, DEAD, id="dead-lease"),
    pytest.param({"lease": replace(STALE, accepting=False)}, _dead, DeadRunError, DEAD, id="dead-lease-closed-window"),
    pytest.param({"lease": replace(LEASE, accepting=False)}, _live, NotAcceptingError, CLOSING, id="closed-window"),
])
def test_a_refused_request_writes_nothing(tmp_path, seed, is_live, error, message):
    _seed(tmp_path, **seed)
    before = _tables(tmp_path)
    with pytest.raises(error) as caught:
        _adapter(tmp_path).request(RUN, "pause", _root(tmp_path), NOW, is_live)
    assert (str(caught.value), _tables(tmp_path)) == (message, before)


@pytest.mark.parametrize("command", [pytest.param("pause", id="pause"), pytest.param("cancel", id="cancel")])
def test_an_accepted_request_is_recorded_under_its_lease(tmp_path, command):
    _seed(tmp_path)

    record = _adapter(tmp_path).request(RUN, command, _root(tmp_path), NOW, _live)

    tables = _tables(tmp_path)
    assert (record, [row[:5] + row[6:] for row in tables["run_controls"]], len(tables["projects"])) == (
        ControlRecord(row=_control(0, LIFE, command, NOW), already=False, effective=command),
        [(1, RUN, 0, LIFE, command, None)],
        2,
    )
    assert [row[5] for row in tables["run_controls"]] == [NOW.isoformat()]


def test_a_repeated_pause_is_a_no_op_that_reports_the_first_request(tmp_path):
    _seed(tmp_path)
    adapter = _adapter(tmp_path)
    adapter.request(RUN, "pause", _root(tmp_path), NOW, _live)

    repeat = adapter.request(RUN, "pause", _root(tmp_path), _at(5), _live)

    assert (repeat, _controls(tmp_path)) == (
        ControlRecord(row=_control(0, LIFE, "pause", NOW), already=True, effective="pause"), [(LIFE, "pause")]
    )


def test_a_pause_after_a_cancel_is_a_no_op_and_the_cancel_stays_effective(tmp_path):
    _seed(tmp_path, controls=[_control(0, LIFE, "cancel", _at(-3))])

    record = _adapter(tmp_path).request(RUN, "pause", _root(tmp_path), NOW, _live)

    assert (record, _controls(tmp_path)) == (
        ControlRecord(row=_control(0, LIFE, "cancel", _at(-3)), already=True, effective="cancel"), [(LIFE, "cancel")]
    )


def test_a_cancel_after_a_pause_upgrades_it_and_a_repeated_cancel_is_a_no_op(tmp_path):
    _seed(tmp_path)
    adapter = _adapter(tmp_path)
    adapter.request(RUN, "pause", _root(tmp_path), NOW, _live)

    upgrade = adapter.request(RUN, "cancel", _root(tmp_path), _at(1), _live)
    after_upgrade = _controls(tmp_path)
    repeat = adapter.request(RUN, "cancel", _root(tmp_path), _at(2), _live)

    assert (upgrade, after_upgrade, repeat, _controls(tmp_path)) == (
        ControlRecord(row=_control(1, LIFE, "cancel", _at(1)), already=False, effective="cancel"),
        [(LIFE, "pause"), (LIFE, "cancel")],
        ControlRecord(row=_control(1, LIFE, "cancel", _at(1)), already=True, effective="cancel"),
        [(LIFE, "pause"), (LIFE, "cancel")],
    )


def test_requests_sent_to_an_earlier_life_do_not_make_a_new_pause_a_no_op(tmp_path):
    _seed(tmp_path, controls=[
        _control(0, "life-1", "pause", _at(-300), handled_at=_at(-299)),
        _control(1, "life-1", "cancel", _at(-200)),
    ])

    record = _adapter(tmp_path).request(RUN, "pause", _root(tmp_path), NOW, _live)

    assert (record, _controls(tmp_path)) == (
        ControlRecord(row=_control(2, LIFE, "pause", NOW), already=False, effective="pause"),
        [("life-1", "pause"), ("life-1", "cancel"), (LIFE, "pause")],
    )


def test_each_recorded_request_inserts_one_control_requested_event(tmp_path):
    _seed(tmp_path)
    adapter = _adapter(tmp_path)

    adapter.request(RUN, "pause", _root(tmp_path), NOW, _live)
    adapter.request(RUN, "cancel", _root(tmp_path), _at(1), _live)

    events = _events(tmp_path)
    assert ([row[:9] for row in events], [json.loads(row[9]) for row in events], events[0][10] < events[1][10]) == (
        [
            (1, "live", 1, None, None, None, None, JournalLine.ts_text(NOW), "control_requested"),
            (1, "live", 1, None, None, None, None, JournalLine.ts_text(_at(1)), "control_requested"),
        ],
        [
            {"command": "pause", "lease": LIFE, "requested_at": NOW.isoformat(), "control_seq": 0},
            {"command": "cancel", "lease": LIFE, "requested_at": _at(1).isoformat(), "control_seq": 1},
        ],
        True,
    )


def test_a_no_op_request_inserts_no_event(tmp_path):
    _seed(tmp_path)
    adapter = _adapter(tmp_path)

    adapter.request(RUN, "pause", _root(tmp_path), NOW, _live)
    adapter.request(RUN, "pause", _root(tmp_path), _at(5), _live)

    assert [json.loads(row[9])["control_seq"] for row in _events(tmp_path)] == [0]


def test_a_failed_event_insert_rolls_the_request_back(tmp_path):
    _seed(tmp_path)

    with pytest.raises(sqlite3.OperationalError, match="disk I/O error"):
        _adapter(tmp_path, _FailingEvents).request(RUN, "pause", _root(tmp_path), NOW, _live)

    assert (_controls(tmp_path), _events(tmp_path)) == ([], [])


def test_a_missing_database_is_created_and_the_request_refused_as_unknown(tmp_path):
    root = _root(tmp_path)

    with pytest.raises(UnknownRunError):
        _adapter(tmp_path).request(RUN, "pause", root, NOW, _live)

    with closing(sqlite3.connect(_db(tmp_path))) as connection:
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        projects = connection.execute("SELECT COUNT(*) FROM projects").fetchone()[0]
    assert (
        {"projects", "runs", "run_leases", "run_controls", "events"} <= tables,
        projects,
        {path.name for path in tmp_path.iterdir()},
        {path.name for path in _db(tmp_path).parent.iterdir()} <= {"runs.db", "runs.db-wal", "runs.db-shm"},
    ) == (True, 0, {"repo", "data"}, True)


@pytest.mark.parametrize("lease, asked", [
    pytest.param(LEASE, [LEASE], id="lease"),
    pytest.param(None, [], id="no-lease"),
])
def test_is_live_is_asked_once_about_the_lease_and_never_without_one(tmp_path, lease, asked):
    _seed(tmp_path, lease=lease)
    is_live = _Asked()

    with contextlib.suppress(DeadRunError):
        _adapter(tmp_path).request(RUN, "pause", _root(tmp_path), NOW, is_live)

    assert is_live.rows == asked


def test_a_lease_that_does_not_read_back_is_refused_under_its_own_name_with_nothing_written(tmp_path):
    _seed(tmp_path)
    with closing(sqlite3.connect(_db(tmp_path))) as connection, connection:
        connection.execute("UPDATE run_leases SET heartbeat_at = 'junk'")
    with pytest.raises(RefusedValueError) as refused:
        _adapter(tmp_path).request(RUN, "pause", _root(tmp_path), _at(0), _live)
    assert (refused.value.kind, str(refused.value), _controls(tmp_path)) == (
        "ValueError", "Invalid isoformat string: 'junk'", []
    )
