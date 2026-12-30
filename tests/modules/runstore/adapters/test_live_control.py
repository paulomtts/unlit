import asyncio
import logging
import os
import re
import socket
import sqlite3
import subprocess
import sys
import threading
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from itertools import count
from pathlib import Path
from typing import Any, NoReturn

import pytest

from unlit.infra.files import LocalFiles
from unlit.infra.ids import RandomIds
from unlit.infra.processes import LocalProcesses
from unlit.infra.sql.client import Migration, SqliteClient
from unlit.kernel.stop import StopSignal
from unlit.modules.runstore.adapters.busy_retry import BusyRetry
from unlit.modules.runstore.adapters.db_checkpoints import DbCheckpoints
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_outbox import DbOutbox
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.db_run_rows import DbRunRows
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.adapters.live_control import CONTROL_POLL_SECONDS, HEARTBEAT_SECONDS, Lease, LiveControl
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import SCHEMA, SCHEMA_VERSION, RunsDatabase
from unlit.modules.runstore.domain.errors import (
    RETRY_ATTEMPTS,
    ClaimHeldError,
    LeaseHeldError,
    LeaseLostError,
    StoreBusyError,
)
from unlit.modules.runstore.domain.lease_row import LEASE_STALE_SECONDS, ControlRow, LeaseRow, LeaseTake
from unlit.modules.runstore.domain.run_replay import RunReplay

RUN_A = "run-2026-10-07-01"

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

TIMEOUT = 5.0
"""Bounds a wait on another thread or the event loop; it only expires on failure."""

HEARTBEAT_THREAD = "unlit-lease-heartbeat"

LOGGER = "unlit.modules.runstore.adapters.live_control"

ALWAYS = 10**6
"""A `_BusyLeases` count no test exhausts: the method stays busy."""


def _at(seconds: float) -> datetime:
    return NOW + timedelta(seconds=seconds)


class _Clock:
    """A clock reading `NOW` plus `start` seconds, and `step` seconds more on each later read."""

    def __init__(self, start: float, step: float) -> None:
        self._start = start
        self._step = step
        self._reads = count()

    def now(self) -> datetime:
        return _at(self._start + self._step * next(self._reads))


def _clock(start: float = 0.0, *, step: float = 0.0) -> _Clock:
    return _Clock(start, step)


class _Host:
    """This test's machine: `build-box`, this process pid 4242, and the pids it says are alive."""

    def __init__(self, alive: frozenset[int] = frozenset()) -> None:
        self._alive = alive

    def host(self) -> str:
        return "build-box"

    def pid(self) -> int:
        return 4242

    def alive(self, pid: int) -> bool:
        return pid in self._alive


class FakeAgent:
    def __init__(self) -> None:
        self.paused = 0

    def pause(self) -> None:
        self.paused += 1


def _busy() -> sqlite3.OperationalError:
    error = sqlite3.OperationalError("database is locked")
    error.sqlite_errorcode = sqlite3.SQLITE_BUSY
    return error


class _BusyLeases(DbLeases):
    """`DbLeases` whose methods named in `busy` raise SQLite busy for their first `busy[name]` calls; every attempt of
    such a method appends its name to `calls`."""

    def __init__(self, store: SqliteClient, busy: dict[str, int], calls: list[str]) -> None:
        super().__init__(store)
        self._left = dict(busy)
        self._calls = calls

    def _attempt(self, name: str) -> None:
        if name in self._left:
            self._calls.append(name)
            if self._left[name] > 0:
                self._left[name] -= 1
                raise _busy()

    def beat(self, run_id: str, token: str, now: datetime) -> None:
        self._attempt("beat")
        super().beat(run_id, token, now)

    def close_window(self, run_id: str, token: str) -> None:
        self._attempt("close_window")
        super().close_window(run_id, token)

    def release_claims(self, run_id: str, token: str) -> None:
        self._attempt("release_claims")
        super().release_claims(run_id, token)

    def release_lease(self, run_id: str, token: str) -> None:
        self._attempt("release_lease")
        super().release_lease(run_id, token)

    def mark_control_handled(self, run_id: str, seq: int, now: datetime) -> ControlRow | None:
        self._attempt("mark_control_handled")
        return super().mark_control_handled(run_id, seq, now)


def _busy_leases(calls: list[str], **busy: int) -> Callable[[SqliteClient], DbLeases]:
    return lambda client: _BusyLeases(client, busy, calls)


def _parts(tmp_path: Path) -> tuple[SqliteClient, RunsDatabase]:
    path = tmp_path / "data" / "runs.db"
    return SqliteClient(path, (Migration(SCHEMA_VERSION, SCHEMA),)), RunsDatabase(path, RandomIds())


def _store(
    tmp_path: Path,
    run_id: str = RUN_A,
    *,
    leases: Callable[[SqliteClient], DbLeases] = DbLeases,
    cls: type[DbRunStore] = DbRunStore,
) -> DbRunStore:
    repo = tmp_path / "repo"
    repo.mkdir(parents=True, exist_ok=True)
    client, database = _parts(tmp_path)
    retry = BusyRetry(monotonic=lambda: 0.0, sleep=lambda seconds: None, rng=lambda: 0.0)
    return cls.open(
        client,
        database,
        DbProjects(client, LocalFiles()),
        leases(client),
        DbEvents(client),
        DbRunRows(client),
        DbCheckpoints(client),
        DbOutbox(client),
        RunQueries(client),
        RunReplay(),
        _clock(),
        retry,
        repo,
        run_id,
        NOW,
    )


def _lease(store: DbRunStore, **overrides: Any) -> Lease:
    options: dict[str, Any] = {"clock": _clock(), "ids": RandomIds(), "processes": _Host()}
    options.update(overrides)
    return Lease(store, **options)


def _observe[T](tmp_path: Path, query: Callable[[sqlite3.Connection], T]) -> T:
    observer = _parts(tmp_path)[0]
    try:
        with observer.connect() as connection:
            return query(connection)
    finally:
        observer.close()


def _with_leases[T](tmp_path: Path, read: Callable[[DbLeases], T]) -> T:
    observer = _parts(tmp_path)[0]
    try:
        return read(DbLeases(observer))
    finally:
        observer.close()


def _plant(
    tmp_path: Path,
    *,
    run_id: str = RUN_A,
    token: str,
    host: str,
    heartbeat_at: datetime,
    pid: int = 4242,
    claims: tuple[str, ...] = (),
) -> None:
    def plant(connection: sqlite3.Connection) -> None:
        project_id = connection.execute("SELECT MIN(id) FROM projects").fetchone()[0]
        connection.execute(
            "INSERT INTO run_leases (project_id, run_id, token, pid, host, acquired_at, heartbeat_at, accepting)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, 1)",
            (project_id, run_id, token, pid, host, NOW.isoformat(), heartbeat_at.isoformat()),
        )
        for key in claims:
            connection.execute(
                "INSERT INTO run_claims (project_id, key, run_id, token, claimed_at) VALUES (?, ?, ?, ?, ?)",
                (project_id, key, run_id, token, NOW.isoformat()),
            )
        connection.commit()

    _observe(tmp_path, plant)


def _send(tmp_path: Path, token: str, command: str) -> ControlRow:
    observer = _parts(tmp_path)[0]
    try:
        with observer.connect() as connection:
            project_id = connection.execute("SELECT MIN(id) FROM projects").fetchone()[0]
            row = DbLeases(observer).add_control(RUN_A, project_id=project_id, lease=token, command=command, requested_at=NOW)
            connection.commit()
        return row
    finally:
        observer.close()


def _steal(tmp_path: Path, token: str = "thief") -> None:
    def steal(connection: sqlite3.Connection) -> None:
        connection.execute("UPDATE run_leases SET token = ? WHERE run_id = ?", (token, RUN_A))
        connection.commit()

    _observe(tmp_path, steal)


def _read_lease(tmp_path: Path) -> LeaseRow | None:
    return _with_leases(tmp_path, lambda leases: leases.read_lease(RUN_A))


def _requests(tmp_path: Path) -> list[ControlRow]:
    return _with_leases(tmp_path, lambda leases: leases.control_requests(RUN_A))


def _held(tmp_path: Path, token: str) -> list[str]:
    return [claim.key for claim in _with_leases(tmp_path, lambda leases: leases.held_claims(RUN_A, token))]


def _all_claims(tmp_path: Path) -> list[tuple[str, str, str]]:
    return _observe(
        tmp_path,
        lambda connection: [tuple(row) for row in connection.execute("SELECT key, run_id, token FROM run_claims ORDER BY key")],
    )


def _handled(tmp_path: Path) -> list[dict[str, Any]]:
    observer = _parts(tmp_path)[0]
    try:
        events = DbEvents(observer).read(run_id=RUN_A)
    finally:
        observer.close()
    return [event.payload for event in events if event.kind == "control_handled"]


def _heartbeat_threads() -> list[threading.Thread]:
    return [thread for thread in threading.enumerate() if thread.name == HEARTBEAT_THREAD]


def _warnings(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    return [record for record in caplog.records if record.name == LOGGER and record.levelno == logging.WARNING]


def _fenced_write_lands(store: DbRunStore) -> bool:
    try:
        store.submit(lambda connection: None, operation="probe", fenced=True)
    except LeaseLostError:
        return False
    return True


def _unbound(tmp_path: Path, store: DbRunStore) -> bool:
    """Whether `store` is bound to no token: after a steal, only an unbound store's fenced write lands."""
    _steal(tmp_path)
    return _fenced_write_lands(store)


def _raise_inside(seen: list[LeaseRow | None], tmp_path: Path) -> NoReturn:
    seen.append(_read_lease(tmp_path))
    raise RuntimeError("inside the run")


def _reaped_pid() -> int:
    child = subprocess.Popen([sys.executable, "-c", "pass"])
    child.wait(TIMEOUT)
    return child.pid


def test_the_control_constants():
    assert (HEARTBEAT_SECONDS, CONTROL_POLL_SECONDS) == (5.0, 1.0)


def test_a_lease_holds_the_run_while_entered_and_releases_it_on_exit(tmp_path):
    store = _store(tmp_path)
    try:
        with _lease(store) as lease:
            held = _read_lease(tmp_path)
        after, threads = _read_lease(tmp_path), _heartbeat_threads()
        with _lease(store, pid=7, host="elsewhere") as named:
            named_row = _read_lease(tmp_path)
    finally:
        store.close()

    assert re.fullmatch("[0-9a-f]{32}", lease.token)
    assert held == LeaseRow(
        run_id=RUN_A, token=lease.token, pid=4242, host="build-box", acquired_at=NOW, heartbeat_at=NOW, accepting=True
    )
    assert (after, threads) == (None, [])
    assert named.token != lease.token
    assert named_row is not None and (named_row.pid, named_row.host) == (7, "elsewhere")


def test_a_lease_releases_on_an_exception_and_re_raises_it(tmp_path):
    seen: list[LeaseRow | None] = []
    store = _store(tmp_path)
    try:
        with pytest.raises(RuntimeError, match="inside the run"), _lease(store):
            _raise_inside(seen, tmp_path)
    finally:
        store.close()

    assert seen[0] is not None
    assert (_read_lease(tmp_path), _heartbeat_threads()) == (None, [])


def test_lease_close_window_stops_accepting(tmp_path):
    store = _store(tmp_path)
    try:
        with _lease(store) as lease:
            lease.close_window()
            row = _read_lease(tmp_path)
    finally:
        store.close()

    assert row is not None and row.accepting is False


def test_the_heartbeat_thread_beats_and_stops_on_exit(tmp_path):
    beaten = threading.Event()
    beats: list[datetime] = []

    class Counting(DbRunStore):
        def beat(self, token: str, now: datetime) -> None:
            super().beat(token, now)
            beats.append(now)
            if len(beats) >= 2:
                beaten.set()

    store = _store(tmp_path, cls=Counting)
    try:
        with _lease(store, heartbeat=0.001, clock=_clock(step=1)):
            assert beaten.wait(TIMEOUT)
            threads = _heartbeat_threads()
            row = _read_lease(tmp_path)
        alive_after = threads[0].is_alive()
    finally:
        store.close()

    assert len(threads) == 1 and threads[0].daemon
    assert row is not None and row.heartbeat_at > row.acquired_at == NOW
    assert alive_after is False
    assert _read_lease(tmp_path) is None


def test_a_missed_heartbeat_is_logged_and_the_next_beat_moves_it(tmp_path, caplog):
    caplog.set_level(logging.WARNING, logger=LOGGER)
    moved = threading.Event()

    class Watching(DbRunStore):
        def beat(self, token: str, now: datetime) -> None:
            super().beat(token, now)
            moved.set()

    store = _store(tmp_path, leases=_busy_leases([], beat=2 * RETRY_ATTEMPTS), cls=Watching)
    try:
        with _lease(store, heartbeat=0.001, clock=_clock(step=1)) as lease:
            assert moved.wait(TIMEOUT)
            alive = _heartbeat_threads()[0].is_alive()
            row = _read_lease(tmp_path)
    finally:
        store.close()

    warnings = _warnings(caplog)
    assert alive is True
    assert row is not None and row.heartbeat_at > row.acquired_at
    assert len(warnings) == 2
    assert all(lease.token in record.getMessage() for record in warnings)
    assert all("beat: the database stayed busy" in record.getMessage() for record in warnings)


def test_a_raw_error_is_logged_and_the_next_beat_moves_the_heartbeat(tmp_path, caplog):
    caplog.set_level(logging.WARNING, logger=LOGGER)
    broken = sqlite3.OperationalError("disk I/O error")
    moved = threading.Event()
    failures: list[int] = []

    class Flaky(DbRunStore):
        def beat(self, token: str, now: datetime) -> None:
            if not failures:
                failures.append(1)
                raise broken
            super().beat(token, now)
            moved.set()

    store = _store(tmp_path, cls=Flaky)
    try:
        with _lease(store, heartbeat=0.001, clock=_clock(step=1)) as lease:
            assert moved.wait(TIMEOUT)
            alive = _heartbeat_threads()[0].is_alive()
            row = _read_lease(tmp_path)
    finally:
        store.close()

    [record] = [record for record in caplog.records if record.name == LOGGER and record.levelno >= logging.WARNING]
    assert alive is True
    assert row is not None and row.heartbeat_at > row.acquired_at
    assert lease.token in record.getMessage() and "disk I/O error" in record.getMessage()


def test_a_lease_fences_its_store_only_while_it_is_held(tmp_path):
    store = _store(tmp_path)
    try:
        with _lease(store):
            landed = _fenced_write_lands(store)
            _steal(tmp_path)
            with pytest.raises(LeaseLostError) as caught:
                store.submit(lambda connection: None, operation="probe", fenced=True)
        after = _fenced_write_lands(store)
    finally:
        store.close()

    assert (landed, caught.value.holder.token, after) == (True, "thief", True)


def test_a_lease_takes_its_claims_and_displaces_nothing_on_a_fresh_run(tmp_path):
    store = _store(tmp_path)
    try:
        with _lease(store, claims=["card:a", "branch:m10/b"]) as lease:
            displaced, held = lease.displaced, _held(tmp_path, lease.token)
    finally:
        store.close()

    assert (displaced, held, _all_claims(tmp_path)) == (None, ["branch:m10/b", "card:a"], [])


def test_a_lease_takes_over_a_holder_that_is_stale_at_its_own_clock(tmp_path):
    store = _store(tmp_path)
    try:
        _plant(tmp_path, token="dead", host="other-box", heartbeat_at=NOW)
        with _lease(store, clock=_clock(LEASE_STALE_SECONDS + 1)) as lease:
            displaced, row = lease.displaced, _read_lease(tmp_path)
    finally:
        store.close()

    assert displaced is not None and (displaced.token, displaced.host) == ("dead", "other-box")
    assert row is not None and row.token == lease.token
    assert _read_lease(tmp_path) is None


def test_a_lease_refuses_a_live_holder_and_leaves_no_trace(tmp_path):
    store = _store(tmp_path)
    try:
        _plant(tmp_path, token="alive", host="other-box", heartbeat_at=NOW)
        with pytest.raises(LeaseHeldError) as caught, _lease(store, claims=["card:a"], clock=_clock(LEASE_STALE_SECONDS)):
            pytest.fail("entered a lease another live process holds")
        unbound = _fenced_write_lands(store)
    finally:
        store.close()

    row = _read_lease(tmp_path)
    assert caught.value.holder.token == "alive"
    assert row is not None and row.token == "alive"
    assert (_all_claims(tmp_path), _heartbeat_threads(), unbound) == ([], [], True)


@pytest.mark.parametrize("alive, outcome", [
    pytest.param(frozenset({7}), "refused", id="pid-alive"),
    pytest.param(frozenset(), "taken", id="pid-dead"),
])
def test_a_lease_refuses_a_same_host_holder_only_while_its_pid_lives(tmp_path, alive, outcome):
    store = _store(tmp_path)
    try:
        _plant(tmp_path, token="holder", host="build-box", pid=7, heartbeat_at=NOW)
        try:
            with _lease(store, processes=_Host(alive)) as lease:
                result = ("taken", lease.displaced.token)
        except LeaseHeldError as refusal:
            result = ("refused", refusal.holder.token)
    finally:
        store.close()

    assert result == (outcome, "holder")


def test_a_lease_refuses_a_key_another_live_run_claims(tmp_path):
    store = _store(tmp_path)
    try:
        _plant(tmp_path, run_id="run-other", token="theirs", host="other-box", heartbeat_at=NOW, claims=("card:a",))
        with pytest.raises(ClaimHeldError) as caught, _lease(store, claims=["card:a"], clock=_clock(1)):
            pytest.fail("entered a lease whose claim another live run holds")
    finally:
        store.close()

    assert (caught.value.key, caught.value.holder.run_id) == ("card:a", "run-other")
    assert _read_lease(tmp_path) is None
    assert (_all_claims(tmp_path), _heartbeat_threads()) == ([("card:a", "run-other", "theirs")], [])


def test_lease_exit_releases_claims_while_the_lease_still_stands_then_the_lease(tmp_path):
    standing: list[LeaseRow | None] = []

    class Looking(DbLeases):
        def release_claims(self, run_id: str, token: str) -> None:
            standing.append(self.read_lease(run_id))
            super().release_claims(run_id, token)

    store = _store(tmp_path, leases=Looking)
    try:
        _plant(tmp_path, run_id="run-other", token="theirs", host="other-box", heartbeat_at=NOW, claims=("card:z",))
        with _lease(store, claims=["card:a"], clock=_clock(1)) as lease:
            held = _held(tmp_path, lease.token)
    finally:
        store.close()

    assert held == ["card:a"]
    assert [None if row is None else row.token for row in standing] == [lease.token]
    assert _read_lease(tmp_path) is None
    assert (_all_claims(tmp_path), _heartbeat_threads()) == ([("card:z", "run-other", "theirs")], [])


def test_lease_exit_leaves_a_new_holders_lease_and_claims_alone(tmp_path):
    store = _store(tmp_path)
    try:
        with _lease(store, claims=["card:a"]):
            thief = _store(tmp_path)
            try:
                thief.take_lease(
                    token="thief", pid=1, host="elsewhere", now=_at(1), is_live=lambda row: False, claims=["card:a"]
                )
            finally:
                thief.close()
    finally:
        store.close()

    row = _read_lease(tmp_path)
    assert row is not None and row.token == "thief"
    assert _all_claims(tmp_path) == [("card:a", RUN_A, "thief")]


def test_busy_releases_on_a_failing_exit_are_logged_and_the_error_kept(tmp_path, caplog):
    caplog.set_level(logging.WARNING, logger=LOGGER)
    store = _store(tmp_path, leases=_busy_leases([], release_claims=ALWAYS, release_lease=ALWAYS))
    lease = _lease(store, claims=["card:a"], clock=_clock(1))
    try:
        with pytest.raises(RuntimeError, match="inside the run") as caught, lease:
            raise RuntimeError("inside the run")
        row = _read_lease(tmp_path)
        unbound = _unbound(tmp_path, store)
    finally:
        store.close()

    warnings = _warnings(caplog)
    assert type(caught.value) is RuntimeError
    assert row is not None and row.token == lease.token
    assert unbound is True
    assert len(warnings) == 2
    assert all(lease.token in record.getMessage() for record in warnings)
    assert "release_claims: the database stayed busy" in warnings[0].getMessage()
    assert "release_lease: the database stayed busy" in warnings[1].getMessage()


def test_a_busy_release_on_a_clean_exit_still_raises(tmp_path, caplog):
    caplog.set_level(logging.WARNING, logger=LOGGER)
    calls: list[str] = []
    store = _store(tmp_path, leases=_busy_leases(calls, release_claims=ALWAYS, release_lease=ALWAYS))
    try:
        with pytest.raises(StoreBusyError) as caught, _lease(store, clock=_clock(1)):
            pass
        unbound = _unbound(tmp_path, store)
    finally:
        store.close()

    assert caught.value.operation == "release_lease"
    assert calls == ["release_claims"] * RETRY_ATTEMPTS + ["release_lease"] * RETRY_ATTEMPTS
    assert unbound is True
    assert _warnings(caplog) == []


def test_a_non_busy_release_error_on_a_failing_exit_propagates(tmp_path):
    class Broken(DbLeases):
        def release_claims(self, run_id: str, token: str) -> None:
            raise sqlite3.IntegrityError("claims broke")

    store = _store(tmp_path, leases=Broken)
    try:
        with pytest.raises(sqlite3.IntegrityError, match="claims broke"), _lease(store, clock=_clock(1)):
            raise RuntimeError("inside the run")
        row = _read_lease(tmp_path)
        unbound = _fenced_write_lands(store)
    finally:
        store.close()

    assert (row, unbound) == (None, True)


def test_a_handed_off_lease_stops_beating_unbinds_and_releases_nothing(tmp_path):
    store = _store(tmp_path)
    try:
        with _lease(store, claims=["card:a"]) as lease:
            token = lease.hand_off()
            threads = _heartbeat_threads()
        row, held = _read_lease(tmp_path), _held(tmp_path, token)
        unbound = _unbound(tmp_path, store)
    finally:
        store.close()

    assert (token, threads) == (lease.token, [])
    assert row is not None and row.token == token
    assert (held, unbound) == (["card:a"], True)


def test_an_adopting_lease_keeps_the_token_and_claims_and_releases_both_on_exit(tmp_path):
    class NoTake(DbRunStore):
        def take_lease(self, **fields: Any) -> LeaseTake:
            pytest.fail("an adopting lease took a new lease")

    store = _store(tmp_path)
    try:
        with _lease(store, claims=["card:a"]) as first:
            token = first.hand_off()
    finally:
        store.close()
    child = _store(tmp_path, cls=NoTake)
    try:
        with _lease(child, adopt=token, clock=_clock(100)) as adopted:
            seen = (adopted.token, adopted.displaced, len(_heartbeat_threads()))
            row, held = _read_lease(tmp_path), _held(tmp_path, token)
        after = (_read_lease(tmp_path), _all_claims(tmp_path), _heartbeat_threads())
    finally:
        child.close()

    assert seen == (token, None, 1)
    assert row is not None and (row.token, row.pid, row.host, row.heartbeat_at) == (token, 4242, "build-box", _at(100))
    assert held == ["card:a"]
    assert after == (None, [], [])


def test_an_adopting_lease_refuses_a_token_that_no_longer_holds_the_run(tmp_path):
    store = _store(tmp_path)
    try:
        _plant(tmp_path, token="someone-else", host="build-box", heartbeat_at=NOW, claims=("card:a",))
        with pytest.raises(LeaseLostError) as caught, _lease(store, adopt="handed-off"):
            pytest.fail("adopted a lease another process holds")
    finally:
        store.close()

    row = _read_lease(tmp_path)
    assert caught.value.holder is not None and caught.value.holder.token == "someone-else"
    assert row is not None and row.token == "someone-else"
    assert (_all_claims(tmp_path), _heartbeat_threads()) == ([("card:a", RUN_A, "someone-else")], [])


def test_reclaim_swaps_the_claims_under_the_same_token(tmp_path):
    store = _store(tmp_path)
    try:
        with _lease(store, claims=["card:a", "card:b"], clock=_clock(step=1), heartbeat=ALWAYS) as lease:
            before = _read_lease(tmp_path)
            lease.reclaim(["card:b", "card:c"])
            after = _read_lease(tmp_path)
            rows = _with_leases(tmp_path, lambda leases: leases.held_claims(RUN_A, lease.token))
            threads, displaced = len(_heartbeat_threads()), lease.displaced
        released = (_all_claims(tmp_path), _read_lease(tmp_path), _heartbeat_threads())
    finally:
        store.close()

    assert before is not None and after is not None
    assert (after.token, after.acquired_at, after.pid, after.host) == (before.token, before.acquired_at, before.pid, before.host)
    assert (after.token, after.acquired_at, after.pid, after.host) == (lease.token, _at(0), 4242, "build-box")
    assert [(row.key, row.token, row.claimed_at) for row in rows] == [
        ("card:b", lease.token, _at(0)),
        ("card:c", lease.token, _at(1)),
    ]
    assert (threads, displaced) == (1, None)
    assert released == ([], None, [])


def test_an_adopted_lease_reclaims_under_the_token_it_adopted(tmp_path):
    store = _store(tmp_path)
    try:
        with _lease(store, claims=["card:a"]) as first:
            token = first.hand_off()
    finally:
        store.close()
    child = _store(tmp_path)
    try:
        with _lease(child, adopt=token, clock=_clock(100)) as adopted:
            adopted.reclaim(["card:b"])
            seen = (adopted.token, len(_heartbeat_threads()))
            row, held = _read_lease(tmp_path), _held(tmp_path, token)
        after = (_read_lease(tmp_path), _all_claims(tmp_path), _heartbeat_threads())
    finally:
        child.close()

    assert seen == (token, 1)
    assert row is not None and row.token == token
    assert held == ["card:b"]
    assert after == (None, [], [])


def test_an_adopting_lease_whose_first_beat_is_busy_unbinds_the_store_and_keeps_the_handed_off_lease(tmp_path):
    store = _store(tmp_path)
    try:
        with _lease(store, claims=["card:a"]) as first:
            token = first.hand_off()
    finally:
        store.close()
    child = _store(tmp_path, leases=_busy_leases([], beat=ALWAYS))
    try:
        with pytest.raises(StoreBusyError), _lease(child, adopt=token):
            pytest.fail("entered a lease whose first beat was busy")
        row, held, threads = _read_lease(tmp_path), _held(tmp_path, token), _heartbeat_threads()
        unbound = _unbound(tmp_path, child)
    finally:
        child.close()

    assert row is not None and row.token == token
    assert (held, threads, unbound) == (["card:a"], [], True)


def test_a_lease_whose_heartbeat_thread_cannot_start_releases_what_it_took_and_unbinds_the_store(tmp_path, monkeypatch):
    real = threading.Thread

    class Refusing(real):
        def start(self) -> None:
            if self.name == HEARTBEAT_THREAD:
                raise RuntimeError("can't start new thread")
            super().start()

    monkeypatch.setattr(threading, "Thread", Refusing)
    store = _store(tmp_path)
    try:
        with pytest.raises(RuntimeError, match="can't start new thread"), _lease(store, claims=["card:a"]):
            pytest.fail("entered a lease whose heartbeat could not start")
        row, claims, threads = _read_lease(tmp_path), _all_claims(tmp_path), _heartbeat_threads()
        unbound = _unbound(tmp_path, store)
    finally:
        store.close()

    assert (row, claims, threads, unbound) == (None, [], [], True)


def test_a_lease_on_the_local_processes_records_this_host_and_pid(tmp_path):
    store = _store(tmp_path)
    try:
        with _lease(store, processes=LocalProcesses()):
            row = _read_lease(tmp_path)
    finally:
        store.close()

    assert row is not None and (row.pid, row.host) == (os.getpid(), socket.gethostname())


@pytest.mark.parametrize("holder_pid, outcome", [
    pytest.param(os.getpid, "refused", id="this-process"),
    pytest.param(lambda: 1, "refused", id="init"),
    pytest.param(_reaped_pid, "taken", id="a-reaped-child"),
    pytest.param(lambda: 0, "taken", id="pid-zero"),
    pytest.param(lambda: -1, "taken", id="a-negative-pid"),
])
def test_a_lease_on_the_local_processes_judges_a_same_host_holder_by_its_pid(tmp_path, holder_pid, outcome):
    store = _store(tmp_path)
    try:
        _plant(tmp_path, token="holder", host=socket.gethostname(), pid=holder_pid(), heartbeat_at=NOW)
        try:
            with _lease(store, processes=LocalProcesses()):
                result = "taken"
        except LeaseHeldError:
            result = "refused"
    finally:
        store.close()

    assert result == outcome


async def _within[T](awaitable: Awaitable[T]) -> T:
    return await asyncio.wait_for(awaitable, TIMEOUT)


async def _until(predicate: Callable[[], bool]) -> None:
    async with asyncio.timeout(TIMEOUT):
        while not predicate():
            await asyncio.sleep(0)


async def _blocked_forever(started: asyncio.Event, cancelled: list[bool]) -> str:
    started.set()
    try:
        await asyncio.Event().wait()
    except asyncio.CancelledError:
        cancelled.append(True)
        raise
    return "unreachable"


async def _failing() -> str:
    raise ValueError("work failed")


def test_apply_pending_requests_each_row_in_order_and_marks_it_handled(tmp_path):
    stop, agent = StopSignal(), FakeAgent()
    stop.register(agent)
    store = _store(tmp_path)
    try:
        with _lease(store) as lease:
            for command in ("pause", "pause", "cancel"):
                _send(tmp_path, lease.token, command)
            control = LiveControl(store, stop, clock=_clock(7))
            applied = control.apply_pending(lease.token)
            again = control.apply_pending(lease.token)
    finally:
        store.close()

    assert [(row.seq, row.command) for row in applied] == [(0, "pause"), (1, "pause"), (2, "cancel")]
    assert (stop.requested, stop.primary, agent.paused, again) == ("cancel", None, 3, [])
    assert [row.handled_at for row in _requests(tmp_path)] == [_at(7)] * 3
    assert _handled(tmp_path) == [
        {"command": "pause", "control_seq": 0, "handled_at": _at(7).isoformat()},
        {"command": "pause", "control_seq": 1, "handled_at": _at(7).isoformat()},
        {"command": "cancel", "control_seq": 2, "handled_at": _at(7).isoformat()},
    ]


def test_a_request_under_an_old_lease_token_is_never_applied(tmp_path):
    stop = StopSignal()
    store = _store(tmp_path)
    try:
        with _lease(store) as old:
            pass
        _send(tmp_path, old.token, "cancel")
        with _lease(store) as lease:
            applied = LiveControl(store, stop, clock=_clock()).apply_pending(lease.token)
    finally:
        store.close()

    assert (applied, stop.requested, stop.triggered) == ([], None, False)
    assert [(row.lease, row.handled_at) for row in _requests(tmp_path)] == [(old.token, None)]


def test_watch_swallows_store_busy_and_keeps_polling(tmp_path):
    calls: list[int] = []

    class Busy(DbRunStore):
        def pending_controls(self, token: str) -> list[ControlRow]:
            calls.append(1)
            if len(calls) <= 2:
                raise StoreBusyError("pending_controls", 5, 10.0)
            return super().pending_controls(token)

    async def scenario(store: DbRunStore) -> tuple[str | None, bool]:
        stop = StopSignal()
        task = asyncio.create_task(LiveControl(store, stop, clock=_clock(), interval=0).watch("t1"))
        try:
            await _until(lambda: stop.requested == "pause")
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        return stop.requested, task.cancelled()

    store = _store(tmp_path, cls=Busy)
    try:
        _send(tmp_path, "t1", "pause")
        outcome = asyncio.run(scenario(store))
    finally:
        store.close()

    assert outcome == ("pause", True)
    assert len(calls) >= 3


@pytest.mark.parametrize("error", [
    pytest.param(RuntimeError("not a lock"), id="runtime-error"),
    pytest.param(sqlite3.OperationalError("database is locked"), id="raw-operational-error"),
])
def test_watch_ends_on_any_other_error(tmp_path, error):
    class Broken(DbRunStore):
        def pending_controls(self, token: str) -> list[ControlRow]:
            raise error

    store = _store(tmp_path, cls=Broken)
    try:
        with pytest.raises(type(error)) as caught:
            asyncio.run(_within(LiveControl(store, StopSignal(), clock=_clock(), interval=0).watch("t1")))
    finally:
        store.close()

    assert caught.value is error


def test_controlled_returns_the_works_result_and_applies_a_request_sent_mid_run(tmp_path):
    stop, agent = StopSignal(), FakeAgent()
    stop.register(agent)
    store = _store(tmp_path)

    async def work(token: str) -> str:
        _send(tmp_path, token, "pause")
        await _until(lambda: stop.requested == "pause")
        return "done"

    try:
        with _lease(store) as lease:
            control = LiveControl(store, stop, clock=_clock(), interval=0)
            result = asyncio.run(_within(control.controlled(work(lease.token), lease=lease)))
    finally:
        store.close()

    assert (result, stop.primary) == ("done", None)
    assert agent.paused >= 1
    assert [row.handled_at is not None for row in _requests(tmp_path)] == [True]


def test_controlled_cancels_the_work_and_re_raises_when_the_watcher_crashes(tmp_path):
    cancelled: list[bool] = []
    started: list[asyncio.Event] = []
    exploded: list[bool] = []

    class Exploding(DbRunStore):
        def pending_controls(self, token: str) -> list[ControlRow]:
            if started and started[0].is_set() and not exploded:
                exploded.append(True)
                raise RuntimeError("boom")
            return super().pending_controls(token)

    async def scenario(store: DbRunStore, lease: Lease) -> str:
        started.append(asyncio.Event())
        control = LiveControl(store, StopSignal(), clock=_clock(), interval=0)
        return await _within(control.controlled(_blocked_forever(started[0], cancelled), lease=lease))

    store = _store(tmp_path, cls=Exploding)
    try:
        with _lease(store) as lease, pytest.raises(RuntimeError, match="boom"):
            asyncio.run(scenario(store, lease))
    finally:
        store.close()

    assert (cancelled, exploded) == ([True], [True])


def test_controlled_closes_the_window_then_sweeps_once_on_exit(tmp_path):
    accepting: list[bool] = []

    class Recording(DbRunStore):
        def pending_controls(self, token: str) -> list[ControlRow]:
            row = _read_lease(tmp_path)
            accepting.append(row is not None and row.accepting)
            return super().pending_controls(token)

    stop = StopSignal()
    store = _store(tmp_path, cls=Recording)

    async def work(token: str) -> str:
        await _until(lambda: len(accepting) >= 1)
        _send(tmp_path, token, "pause")
        return "done"

    try:
        with _lease(store) as lease:
            control = LiveControl(store, stop, clock=_clock(), interval=3600)
            result = asyncio.run(_within(control.controlled(work(lease.token), lease=lease)))
            row = _read_lease(tmp_path)
    finally:
        store.close()

    assert (result, accepting, stop.requested) == ("done", [True, False], "pause")
    assert row is not None and row.accepting is False
    assert [request.handled_at is not None for request in _requests(tmp_path)] == [True]


def test_controlled_cancels_the_work_on_an_exception_and_always_stops_the_watcher(tmp_path):
    stop = StopSignal()
    cancelled: list[bool] = []
    store = _store(tmp_path)

    async def scenario(lease: Lease) -> tuple[bool, bool, bool, bool]:
        before = asyncio.all_tasks()
        started = asyncio.Event()
        control = LiveControl(store, stop, clock=_clock(), interval=0)
        outer = asyncio.create_task(control.controlled(_blocked_forever(started, cancelled), lease=lease))
        await _within(started.wait())
        _send(tmp_path, lease.token, "cancel")
        outer.cancel()
        try:
            await outer
        except asyncio.CancelledError:
            outer_cancelled = True
        else:
            outer_cancelled = False
        none_left_after_cancel = asyncio.all_tasks() == before
        try:
            await _within(control.controlled(_failing(), lease=lease))
        except ValueError as error:
            failed = str(error) == "work failed"
        else:
            failed = False
        return outer_cancelled, none_left_after_cancel, failed, asyncio.all_tasks() == before

    try:
        with _lease(store) as lease:
            outcome = asyncio.run(scenario(lease))
            row = _read_lease(tmp_path)
    finally:
        store.close()

    assert outcome == (True, True, True, True)
    assert (cancelled, stop.requested) == ([True], "cancel")
    assert row is not None and row.accepting is False


def test_controls_touch_the_database_off_the_event_loop_thread(tmp_path):
    threads: dict[str, set[int]] = {"pending_controls": set(), "mark_control_handled": set(), "close_window": set()}

    class Recording(DbRunStore):
        def pending_controls(self, token: str) -> list[ControlRow]:
            threads["pending_controls"].add(threading.get_ident())
            return super().pending_controls(token)

        def mark_control_handled(self, seq: int, now: datetime) -> None:
            threads["mark_control_handled"].add(threading.get_ident())
            super().mark_control_handled(seq, now)

        def close_window(self, token: str) -> None:
            threads["close_window"].add(threading.get_ident())
            super().close_window(token)

    stop = StopSignal()
    store = _store(tmp_path, cls=Recording)

    async def work(token: str) -> tuple[str, int]:
        await _until(lambda: stop.requested == "pause")
        return "done", threading.get_ident()

    try:
        with _lease(store) as lease:
            _send(tmp_path, lease.token, "pause")
            control = LiveControl(store, stop, clock=_clock(), interval=0)
            result, loop_thread = asyncio.run(_within(control.controlled(work(lease.token), lease=lease)))
    finally:
        store.close()

    assert result == "done"
    assert all(threads.values())
    assert all(loop_thread not in idents for idents in threads.values())


def test_busy_cleanup_after_a_failed_work_is_logged_not_raised(tmp_path, caplog):
    caplog.set_level(logging.WARNING, logger=LOGGER)
    calls: list[str] = []
    store = _store(tmp_path, leases=_busy_leases(calls, close_window=ALWAYS, mark_control_handled=ALWAYS))
    try:
        with _lease(store) as lease:
            _send(tmp_path, lease.token, "pause")
            control = LiveControl(store, StopSignal(), clock=_clock(), interval=3600)
            with pytest.raises(ValueError, match="work failed"):
                asyncio.run(_within(control.controlled(_failing(), lease=lease)))
    finally:
        store.close()

    warnings = _warnings(caplog)
    assert len(warnings) == 2
    assert all(lease.token in record.getMessage() for record in warnings)
    assert "close_window: the database stayed busy" in warnings[0].getMessage()
    assert "mark_control_handled: the database stayed busy" in warnings[1].getMessage()
    assert calls[-1] == "mark_control_handled"
    assert calls.index("close_window") < len(calls) - RETRY_ATTEMPTS


def test_busy_cleanup_never_replaces_a_cancellation(tmp_path, caplog):
    caplog.set_level(logging.WARNING, logger=LOGGER)
    calls: list[str] = []
    cancelled: list[bool] = []
    store = _store(tmp_path, leases=_busy_leases(calls, close_window=ALWAYS, mark_control_handled=ALWAYS))

    async def scenario(lease: Lease) -> bool:
        started = asyncio.Event()
        control = LiveControl(store, StopSignal(), clock=_clock(), interval=3600)
        outer = asyncio.create_task(control.controlled(_blocked_forever(started, cancelled), lease=lease))
        await _within(started.wait())
        outer.cancel()
        try:
            await outer
        except asyncio.CancelledError:
            return True
        return False

    try:
        with _lease(store) as lease:
            _send(tmp_path, lease.token, "cancel")
            outer_cancelled = asyncio.run(scenario(lease))
    finally:
        store.close()

    assert (outer_cancelled, cancelled, len(_warnings(caplog))) == (True, [True], 2)
    assert "close_window" in calls and calls[-1] == "mark_control_handled"


def test_a_busy_final_sweep_after_the_work_returned_still_raises(tmp_path, caplog):
    caplog.set_level(logging.WARNING, logger=LOGGER)
    polled: list[int] = []

    class Polled(DbRunStore):
        def pending_controls(self, token: str) -> list[ControlRow]:
            polled.append(1)
            return super().pending_controls(token)

    store = _store(tmp_path, leases=_busy_leases([], mark_control_handled=ALWAYS), cls=Polled)

    async def work(token: str) -> str:
        await _until(lambda: len(polled) >= 1)
        _send(tmp_path, token, "pause")
        return "done"

    try:
        with _lease(store) as lease:
            control = LiveControl(store, StopSignal(), clock=_clock(), interval=3600)
            with pytest.raises(StoreBusyError) as caught:
                asyncio.run(_within(control.controlled(work(lease.token), lease=lease)))
    finally:
        store.close()

    assert caught.value.operation == "mark_control_handled"
    assert _warnings(caplog) == []
