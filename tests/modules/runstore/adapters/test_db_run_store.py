import gc
import json
import logging
import os
import re
import signal
import sqlite3
import threading
import warnings
import weakref
from collections.abc import Callable, Iterable
from contextlib import closing
from dataclasses import FrozenInstanceError, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, cast

import pytest

from tests.modules.runstore.wait import wait_until
from unlit.infra.files import LocalFiles
from unlit.infra.ids import RandomIds
from unlit.infra.sql.client import Migration, SqliteClient
from unlit.modules.runstore.adapters.busy_retry import BusyRetry
from unlit.modules.runstore.adapters.db_checkpoints import DbCheckpoints
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_outbox import DbOutbox
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.db_run_rows import DbRunRows
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import SCHEMA, SCHEMA_VERSION, RunsDatabase
from unlit.modules.runstore.domain.checkpoint_row import Checkpoint, TurnFloor
from unlit.modules.runstore.domain.comment_row import COMMENT_ATTEMPTS, CommentRow
from unlit.modules.runstore.domain.errors import (
    RETRY_ATTEMPTS,
    ClaimHeldError,
    JournalError,
    LeaseHeldError,
    LeaseLostError,
    ProjectionDivergedError,
    StoreBusyError,
    StoreSchemaError,
)
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.journal import JournalLine
from unlit.modules.runstore.domain.lease_row import ClaimRow, ControlRow, LeaseRow, LeaseTake
from unlit.modules.runstore.domain.mismatch import Mismatch
from unlit.modules.runstore.domain.run_config import HarnessAssignment, RunConfig
from unlit.modules.runstore.domain.run_replay import RunReplay
from unlit.modules.runstore.domain.run_tree import Attempt, Dispatch, PhaseRun, Run, StoryRun, SubtaskRun
from unlit.modules.runstore.domain.store_layout import StoreLayout

RUN_A, RUN_B = "run-2026-10-07-01", "run-2026-10-07-02"

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

TIMEOUT = 5.0
"""Bounds a wait on another thread; it only expires on failure."""


def _parts(tmp_path: Path) -> tuple[SqliteClient, RunsDatabase]:
    path = tmp_path / "data" / "runs.db"
    return SqliteClient(path, (Migration(SCHEMA_VERSION, SCHEMA),)), RunsDatabase(path, RandomIds())


class _Ticks:
    """A clock whose every reading is `NOW` plus one more second than the last; it keeps each reading and the name of the
    thread that read it."""

    def __init__(self) -> None:
        self.readings: list[datetime] = []
        self.threads: list[str] = []

    def now(self) -> datetime:
        reading = NOW + timedelta(seconds=len(self.readings) + 1)
        self.readings.append(reading)
        self.threads.append(threading.current_thread().name)
        return reading


class _BusyAfterInsert(DbEvents):
    """`DbEvents` whose first insert lands and then raises SQLite busy; every insert appends to `calls`."""

    def __init__(self, store: SqliteClient, calls: list[int]) -> None:
        super().__init__(store)
        self.calls = calls

    def insert(self, **fields: Any) -> EventRow:
        row = super().insert(**fields)
        self.calls.append(1)
        if len(self.calls) == 1:
            raise _busy()
        return row


def _open(
    tmp_path: Path,
    repo: Path,
    run_id: str,
    retry: BusyRetry | None = None,
    *,
    clock: _Ticks | None = None,
    events: Callable[[SqliteClient], DbEvents] = DbEvents,
    checkpoints: Callable[[SqliteClient], DbCheckpoints] = DbCheckpoints,
    leases: Callable[[SqliteClient], DbLeases] = DbLeases,
    rows: Callable[[SqliteClient], DbRunRows] = DbRunRows,
    queries: Callable[[SqliteClient], RunQueries] = RunQueries,
) -> DbRunStore:
    client, database = _parts(tmp_path)
    retry = BusyRetry() if retry is None else retry
    clock = _Ticks() if clock is None else clock
    return DbRunStore.open(
        client,
        database,
        DbProjects(client, LocalFiles()),
        leases(client),
        events(client),
        rows(client),
        checkpoints(client),
        DbOutbox(client),
        queries(client),
        RunReplay(),
        clock,
        retry,
        repo,
        run_id,
        NOW,
    )


def _store(
    tmp_path: Path,
    run_id: str = RUN_A,
    retry: BusyRetry | None = None,
    *,
    clock: _Ticks | None = None,
    events: Callable[[SqliteClient], DbEvents] = DbEvents,
    checkpoints: Callable[[SqliteClient], DbCheckpoints] = DbCheckpoints,
    leases: Callable[[SqliteClient], DbLeases] = DbLeases,
    rows: Callable[[SqliteClient], DbRunRows] = DbRunRows,
    queries: Callable[[SqliteClient], RunQueries] = RunQueries,
) -> DbRunStore:
    repo = tmp_path / "repo"
    repo.mkdir(parents=True, exist_ok=True)
    return _open(
        tmp_path, repo, run_id, retry, clock=clock, events=events, checkpoints=checkpoints, leases=leases, rows=rows, queries=queries
    )


def _observe[T](tmp_path: Path, query: Callable[[sqlite3.Connection], T]) -> T:
    observer = _parts(tmp_path)[0]
    try:
        with observer.connect() as connection:
            return query(connection)
    finally:
        observer.close()


def _retry(pauses: list[float]) -> BusyRetry:
    return BusyRetry(monotonic=lambda: 0.0, sleep=pauses.append, rng=lambda: 0.0)


def _busy() -> sqlite3.OperationalError:
    error = sqlite3.OperationalError("database is locked")
    error.sqlite_errorcode = sqlite3.SQLITE_BUSY
    return error


def _insert_meta(connection: sqlite3.Connection, key: str) -> None:
    connection.execute("INSERT INTO meta (key, value) VALUES (?, 'v')", (key,))


def _meta_keys(connection: sqlite3.Connection, prefix: str) -> list[str]:
    return [row[0] for row in connection.execute("SELECT key FROM meta WHERE key LIKE ? ORDER BY rowid", (prefix + "%",))]


def _inserting(key: str) -> Callable[[sqlite3.Connection], str]:
    def body(connection: sqlite3.Connection) -> str:
        _insert_meta(connection, key)
        return key

    return body


def _deleting_lease(connection: sqlite3.Connection) -> None:
    connection.execute("DELETE FROM run_leases WHERE run_id = ?", (RUN_A,))


def _seed_lease(tmp_path: Path, token: str, project_id: int) -> None:
    def seed(connection: sqlite3.Connection) -> None:
        connection.execute(
            "INSERT INTO run_leases (project_id, run_id, token, pid, host, acquired_at, heartbeat_at, accepting)"
            " VALUES (?, ?, ?, 1, 'h', ?, ?, 1)",
            (project_id, RUN_A, token, NOW.isoformat(), NOW.isoformat()),
        )
        connection.commit()

    _observe(tmp_path, seed)


def _steal(tmp_path: Path, token: str | None = None) -> None:
    def steal(connection: sqlite3.Connection) -> None:
        if token is None:
            _deleting_lease(connection)
        else:
            connection.execute("UPDATE run_leases SET token = ? WHERE run_id = ?", (token, RUN_A))
        connection.commit()

    _observe(tmp_path, steal)


def _writer_threads(run_id: str) -> list[threading.Thread]:
    return [thread for thread in threading.enumerate() if thread.name == f"unlit-store-writer-{run_id}"]


def _main_file(connection: sqlite3.Connection) -> str:
    return next(row[2] for row in connection.execute("PRAGMA database_list") if row[1] == "main")


class _Caller:
    """Calls `fn(*args, **kwargs)` on a thread of its own and keeps the outcome."""

    def __init__(self, fn: Callable[..., object], *args: object, **kwargs: object) -> None:
        self.value: object = None
        self.error: BaseException | None = None
        self.thread = threading.Thread(target=self._run, args=(fn, args, kwargs), daemon=True)
        self.thread.start()

    def _run(self, fn: Callable[..., object], args: tuple[object, ...], kwargs: dict[str, object]) -> None:
        try:
            self.value = fn(*args, **kwargs)
        except BaseException as error:
            self.error = error

    def wait(self) -> "_Caller":
        self.thread.join(TIMEOUT)
        assert not self.thread.is_alive(), "the call did not return within the timeout"
        return self


class _Gate:
    """A job that holds the writer thread, inside its open transaction, until released."""

    def __init__(self, store: DbRunStore) -> None:
        self.entered = threading.Event()
        self.released = threading.Event()
        self._caller = _Caller(store.submit, self._body, operation="gate")
        assert self.entered.wait(TIMEOUT), "the gate job never started"

    def _body(self, connection: sqlite3.Connection) -> None:
        self.entered.set()
        assert self.released.wait(TIMEOUT), "the gate was never released"

    def release(self) -> None:
        self.released.set()
        self._caller.wait()

    def __enter__(self) -> "_Gate":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.release()


def _wait_enqueued(store: DbRunStore, count: int) -> None:
    wait_until(lambda: store.waiting >= count, TIMEOUT, f"{count} job(s) were never enqueued")


def _wait_all(callers: list[_Caller]) -> None:
    for caller in callers:
        caller.wait()


def test_open_registers_the_project_once_per_repo(tmp_path):
    first, second = _store(tmp_path, RUN_A), _store(tmp_path, RUN_B)
    try:
        ids = (first.project_id, second.project_id)
    finally:
        first.close()
        second.close()

    rows = _observe(tmp_path, lambda connection: [tuple(row) for row in connection.execute("SELECT id, repo_dir FROM projects")])
    store_id = _observe(tmp_path, RunsDatabase.store_id)
    version = _observe(tmp_path, lambda connection: connection.execute("PRAGMA user_version").fetchone()[0])

    assert ids[0] == ids[1]
    assert rows == [(ids[0], str(LocalFiles().real_path(tmp_path / "repo")))]
    assert re.fullmatch("[0-9a-f]{32}", store_id)
    assert version == SCHEMA_VERSION


def test_open_through_a_symlink_is_the_same_project(tmp_path):
    direct = _store(tmp_path)
    link = tmp_path / "repo-link"
    link.symlink_to(tmp_path / "repo", target_is_directory=True)
    linked = _open(tmp_path, link, RUN_B)
    try:
        ids = (direct.project_id, linked.project_id)
    finally:
        direct.close()
        linked.close()

    count = _observe(tmp_path, lambda connection: connection.execute("SELECT COUNT(*) FROM projects").fetchone()[0])

    assert ids[0] == ids[1]
    assert count == 1


def test_project_id_and_run_id_are_set_by_the_constructor_and_read_only(tmp_path):
    client, database = _parts(tmp_path)
    store = DbRunStore(
        client,
        database,
        DbLeases(client),
        DbEvents(client),
        DbRunRows(client),
        DbCheckpoints(client),
        DbOutbox(client),
        RunQueries(client),
        RunReplay(),
        _Ticks(),
        BusyRetry(),
        RUN_A,
        7,
    )
    try:
        identity = (store.project_id, store.run_id)
        with pytest.raises(AttributeError):
            store.project_id = 8
        with pytest.raises(AttributeError):
            store.run_id = RUN_B
    finally:
        store.close()

    assert identity == (7, RUN_A)


def test_open_creates_nothing_but_the_database(tmp_path):
    store = _store(tmp_path)
    try:
        names = sorted(path.name for path in (tmp_path / "data").iterdir())
    finally:
        store.close()

    assert "runs.db" in names
    assert [name for name in names if not name.startswith("runs.db")] == []
    assert not (tmp_path / "data" / "runs").exists()


def test_open_refuses_a_newer_database_and_registers_nothing(tmp_path):
    path = tmp_path / "data" / "runs.db"
    path.parent.mkdir()
    with closing(sqlite3.connect(path)) as connection:
        connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION + 1}")
    before = path.read_bytes()

    with pytest.raises(StoreSchemaError):
        _open(tmp_path, tmp_path / "repo", RUN_A)

    assert path.read_bytes() == before


def test_an_open_that_fails_to_register_leaves_no_connection_open(tmp_path):
    client, database = _parts(tmp_path)
    database.open_db().close()
    path = tmp_path / "data" / "runs.db"
    with closing(sqlite3.connect(path)) as connection:
        connection.execute("CREATE TRIGGER refuse BEFORE INSERT ON projects BEGIN SELECT RAISE(ABORT, 'refused'); END")

    with pytest.raises(sqlite3.IntegrityError, match="refused"):
        _open(tmp_path, tmp_path / "repo", RUN_A)

    assert sorted(child.name for child in path.parent.iterdir()) == ["runs.db"]


def test_every_job_runs_on_the_one_writer_thread(tmp_path):
    store = _store(tmp_path)
    try:
        callers = [_Caller(store.submit, lambda connection: threading.current_thread(), operation="probe") for _ in range(2)]
        ran_on = [caller.wait().value for caller in callers]
    finally:
        store.close()

    assert [caller.error for caller in callers] == [None, None]
    assert ran_on[0] is ran_on[1]
    assert ran_on[0] not in [caller.thread for caller in callers]
    assert ran_on[0] is not threading.current_thread()
    assert ran_on[0].name == "unlit-store-writer-run-2026-10-07-01"


def test_no_writer_thread_exists_until_the_first_write(tmp_path):
    store = _store(tmp_path)
    try:
        store.read(lambda connection: connection.execute("SELECT 1").fetchone())
        before = _writer_threads(RUN_A)
        store.submit(lambda connection: None, operation="first")
        alive = [thread.is_alive() for thread in _writer_threads(RUN_A)]
    finally:
        store.close()

    assert before == []
    assert alive == [True]


def test_one_read_sees_one_committed_state_whatever_the_writer_commits_meanwhile(tmp_path):
    store = _store(tmp_path)

    def read_around_a_commit(connection: sqlite3.Connection) -> tuple[list[str], list[str]]:
        before = _meta_keys(connection, "snap-")
        store.submit(_inserting("snap-1"), operation="snap")
        return before, _meta_keys(connection, "snap-")

    try:
        within = store.read(read_around_a_commit)
        after = store.read(lambda connection: _meta_keys(connection, "snap-"))
    finally:
        store.close()

    assert (within, after) == (([], []), ["snap-1"])


def test_jobs_run_in_the_order_they_were_submitted(tmp_path):
    store = _store(tmp_path)
    try:
        callers: list[_Caller] = []
        with _Gate(store):
            for n in range(5):
                callers.append(_Caller(store.submit, _inserting(f"fifo-{n}"), operation="fifo"))
                _wait_enqueued(store, n + 1)
        _wait_all(callers)
        keys = store.read(lambda connection: _meta_keys(connection, "fifo-"))
    finally:
        store.close()

    assert [(caller.value, caller.error) for caller in callers] == [(f"fifo-{n}", None) for n in range(5)]
    assert keys == [f"fifo-{n}" for n in range(5)]


def test_waiting_counts_the_jobs_queued_behind_the_running_one(tmp_path):
    store = _store(tmp_path)
    try:
        with _Gate(store):
            callers = [_Caller(store.submit, _inserting(f"wait-{n}"), operation="wait") for n in range(2)]
            _wait_enqueued(store, 2)
            queued = store.waiting
        _wait_all(callers)
        after = store.waiting
    finally:
        store.close()

    assert queued == 2
    assert after == 0


def test_a_failing_job_fails_only_its_own_caller(tmp_path):
    failure = ValueError("job A refuses")
    ran_on: list[threading.Thread] = []

    def job_a(connection: sqlite3.Connection) -> None:
        ran_on.append(threading.current_thread())
        _insert_meta(connection, "job-a")
        raise failure

    store = _store(tmp_path)
    try:
        with pytest.raises(ValueError, match="job A refuses") as caught:
            store.submit(job_a, operation="job_a")
        b = store.submit(_inserting("job-b"), operation="job_b")
        third_ran_on = store.submit(lambda connection: threading.current_thread(), operation="job_c")
        keys = store.read(lambda connection: _meta_keys(connection, "job-"))
    finally:
        store.close()

    assert caught.value is failure
    assert b == "job-b"
    assert keys == ["job-b"]
    assert third_ran_on is ran_on[0]


@pytest.mark.parametrize("error", [
    pytest.param(LeaseLostError(RUN_A, None), id="lease-lost"),
    pytest.param(KeyboardInterrupt(), id="keyboard-interrupt"),
])
def test_a_base_exception_from_a_job_reaches_its_caller_unchanged(tmp_path, error):
    def job(connection: sqlite3.Connection) -> None:
        raise error

    store = _store(tmp_path)
    try:
        with pytest.raises(type(error)) as caught:
            store.submit(job, operation="raises")
        after = store.submit(lambda connection: "still serving", operation="after")
    finally:
        store.close()

    assert caught.value is error
    assert after == "still serving"


def test_a_busy_job_is_rolled_back_and_re_run_from_its_start(tmp_path):
    attempts: list[int] = []
    pauses: list[float] = []

    def job(connection: sqlite3.Connection) -> str:
        attempts.append(len(attempts) + 1)
        _insert_meta(connection, f"busy-{len(attempts)}")
        if len(attempts) == 1:
            raise _busy()
        return f"attempt {len(attempts)}"

    store = _store(tmp_path, retry=_retry(pauses))
    try:
        result = store.submit(job, operation="busy_once")
        keys = store.read(lambda connection: _meta_keys(connection, "busy-"))
    finally:
        store.close()

    assert attempts == [1, 2]
    assert result == "attempt 2"
    assert keys == ["busy-2"]
    assert len(pauses) == 1


def test_a_job_busy_past_the_budget_raises_store_busy_error(tmp_path):
    calls: list[int] = []

    def job(connection: sqlite3.Connection) -> None:
        calls.append(1)
        _insert_meta(connection, f"never-{len(calls)}")
        raise _busy()

    store = _store(tmp_path, retry=_retry([]))
    try:
        with pytest.raises(StoreBusyError) as caught:
            store.submit(job, operation="always_busy")
        after = store.submit(_inserting("next"), operation="next")
        never = store.read(lambda connection: _meta_keys(connection, "never-"))
    finally:
        store.close()

    assert caught.value.operation == "always_busy"
    assert caught.value.attempts == RETRY_ATTEMPTS
    assert isinstance(caught.value.__cause__, sqlite3.OperationalError)
    assert len(calls) == RETRY_ATTEMPTS
    assert never == []
    assert after == "next"


def test_an_integrity_error_is_not_retried(tmp_path):
    calls: list[int] = []

    def job(connection: sqlite3.Connection) -> None:
        calls.append(1)
        connection.execute("INSERT INTO meta (key, value) VALUES ('refused', NULL)")

    store = _store(tmp_path, retry=_retry([]))
    try:
        with pytest.raises(sqlite3.IntegrityError):
            store.submit(job, operation="refused")
    finally:
        store.close()

    assert calls == [1]


def test_a_submit_from_inside_a_job_raises_instead_of_deadlocking(tmp_path):
    store = _store(tmp_path)
    try:
        call = _Caller(
            store.submit, lambda connection: store.submit(lambda inner: None, operation="inner"), operation="outer"
        ).wait()
    finally:
        store.close()

    assert isinstance(call.error, RuntimeError)
    assert str(call.error).startswith("inner: ")
    assert "writer thread" in str(call.error)


def test_concurrent_submits_all_land(tmp_path):
    store = _store(tmp_path)
    start = threading.Barrier(4)

    def submit_ten(worker: int) -> None:
        start.wait(TIMEOUT)
        for i in range(10):
            store.submit(_inserting(f"many-{worker}-{i}"), operation="many")

    try:
        callers = [_Caller(submit_ten, worker) for worker in range(4)]
        _wait_all(callers)
        keys = store.read(lambda connection: _meta_keys(connection, "many-"))
    finally:
        store.close()

    assert [caller.error for caller in callers] == [None] * 4
    assert sorted(keys) == sorted(f"many-{worker}-{i}" for worker in range(4) for i in range(10))


def test_the_writer_waits_for_a_lock_a_quarter_second_so_the_retries_do_the_waiting(tmp_path):
    store = _store(tmp_path)
    try:
        timeout = store.submit(lambda connection: connection.execute("PRAGMA busy_timeout").fetchone()[0], operation="timeout")
    finally:
        store.close()

    assert timeout == 250


def _holding_the_write_lock(tmp_path: Path) -> sqlite3.Connection:
    holder = sqlite3.connect(tmp_path / "data" / "runs.db", isolation_level=None, timeout=0, check_same_thread=False)
    holder.execute("BEGIN IMMEDIATE")
    return holder


def test_a_write_against_a_held_lock_is_tried_every_attempt_of_the_budget(tmp_path):
    pauses: list[float] = []
    store = _store(tmp_path, retry=BusyRetry(sleep=pauses.append))
    holder = _holding_the_write_lock(tmp_path)
    try:
        with pytest.raises(StoreBusyError) as raised:
            store.submit(_inserting("held"), operation="held")
    finally:
        holder.close()
        store.close()

    assert (len(pauses), f"{RETRY_ATTEMPTS} attempt(s)" in str(raised.value)) == (RETRY_ATTEMPTS - 1, True)


def test_a_write_succeeds_when_the_lock_is_released_within_the_budget(tmp_path):
    holder = None
    pauses: list[float] = []

    def sleep(seconds: float) -> None:
        pauses.append(seconds)
        if len(pauses) == 2 and holder is not None:
            holder.execute("ROLLBACK")

    store = _store(tmp_path, retry=BusyRetry(sleep=sleep))
    holder = _holding_the_write_lock(tmp_path)
    try:
        store.submit(_inserting("held"), operation="held")
        stored = store.read(lambda connection: _meta_keys(connection, "held"))
    finally:
        holder.close()
        store.close()

    assert (len(pauses), stored) == (2, ["held"])


def test_a_db_adapter_called_in_a_job_joins_its_transaction(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    client, database = _parts(tmp_path)
    leases = DbLeases(client)
    store = DbRunStore.open(
        client,
        database,
        DbProjects(client, LocalFiles()),
        leases,
        DbEvents(client),
        DbRunRows(client),
        DbCheckpoints(client),
        DbOutbox(client),
        RunQueries(client),
        RunReplay(),
        _Ticks(),
        BusyRetry(),
        repo,
        RUN_A,
        NOW,
    )

    def release_then_fail(connection: sqlite3.Connection) -> None:
        leases.release_lease(RUN_A, "t1")
        raise ValueError("after the release")

    def count(connection: sqlite3.Connection) -> int:
        return connection.execute("SELECT COUNT(*) FROM run_leases").fetchone()[0]

    try:
        _seed_lease(tmp_path, "t1", store.project_id)
        with pytest.raises(ValueError, match="after the release"):
            store.submit(release_then_fail, operation="release_then_fail")
        kept = store.read(count)
        store.submit(lambda connection: leases.release_lease(RUN_A, "t1"), operation="release")
        released = store.read(count)
    finally:
        store.close()

    assert (kept, released) == (1, 0)


def test_after_commit_runs_on_the_writer_thread_before_the_next_job(tmp_path):
    ran_on: list[str] = []
    store = _store(tmp_path)

    def bind() -> None:
        ran_on.append(threading.current_thread().name)
        store.bind_lease("t1")

    try:
        _seed_lease(tmp_path, "t1", store.project_id)
        with _Gate(store):
            binding = _Caller(store.submit, lambda connection: None, operation="bind", after_commit=bind)
            _wait_enqueued(store, 1)
            stealing = _Caller(store.submit, _deleting_lease, operation="steal")
            _wait_enqueued(store, 2)
            fenced = _Caller(store.submit, _inserting("fenced"), operation="fenced", fenced=True)
            _wait_enqueued(store, 3)
        _wait_all([binding, stealing, fenced])
        keys = store.read(lambda connection: _meta_keys(connection, "fenced"))
    finally:
        store.close()

    assert (binding.error, stealing.error) == (None, None)
    assert isinstance(fenced.error, LeaseLostError)
    assert fenced.error.holder is None
    assert ran_on == ["unlit-store-writer-run-2026-10-07-01"]
    assert keys == []


def test_an_after_commit_failure_reaches_the_caller_and_keeps_the_commit(tmp_path):
    failure = OSError("after failed")

    def fail() -> None:
        raise failure

    store = _store(tmp_path)
    try:
        with pytest.raises(OSError, match="after failed") as caught:
            store.submit(_inserting("kept"), operation="kept", after_commit=fail)
        after = store.submit(lambda connection: "next", operation="next")
    finally:
        store.close()

    assert caught.value is failure
    assert _observe(tmp_path, lambda connection: _meta_keys(connection, "kept")) == ["kept"]
    assert after == "next"


def test_a_base_exception_from_after_commit_reaches_its_caller_and_keeps_the_commit(tmp_path):
    interrupt = KeyboardInterrupt()

    def interrupt_after() -> None:
        raise interrupt

    store = _store(tmp_path)
    try:
        with pytest.raises(KeyboardInterrupt) as caught:
            store.submit(_inserting("kept"), operation="kept", after_commit=interrupt_after)
        after = store.submit(lambda connection: "still serving", operation="after")
        keys = store.read(lambda connection: _meta_keys(connection, "kept"))
    finally:
        store.close()

    assert caught.value is interrupt
    assert after == "still serving"
    assert keys == ["kept"]


def test_after_commit_does_not_run_when_the_body_fails(tmp_path):
    ran: list[str] = []

    def job(connection: sqlite3.Connection) -> None:
        raise ValueError("the body fails")

    store = _store(tmp_path)
    try:
        with pytest.raises(ValueError, match="the body fails"):
            store.submit(job, operation="fails", after_commit=lambda: ran.append("after_commit"))
    finally:
        store.close()

    assert ran == []


def test_close_without_a_write_and_twice_is_safe(tmp_path):
    store = _store(tmp_path)
    store.close()
    store.close()

    assert _writer_threads(RUN_A) == []
    with pytest.raises(sqlite3.ProgrammingError, match="closed database"):
        store.submit(lambda connection: None, operation="after")


def test_close_lets_already_submitted_jobs_finish(tmp_path):
    store = _store(tmp_path)
    gate = _Gate(store)
    try:
        queued = _Caller(store.submit, _inserting("queued"), operation="queued")
        _wait_enqueued(store, 1)
        closer = _Caller(store.close)
        _wait_enqueued(store, 2)
        gate.release()
        _wait_all([closer, queued])
    finally:
        gate.release()
        store.close()

    assert (queued.value, queued.error) == ("queued", None)
    assert closer.error is None
    assert _observe(tmp_path, lambda connection: _meta_keys(connection, "queued")) == ["queued"]
    assert _writer_threads(RUN_A) == []


def test_close_from_inside_a_job_raises(tmp_path):
    store = _store(tmp_path)
    try:
        with pytest.raises(RuntimeError, match="writer thread"):
            store.submit(lambda connection: store.close(), operation="closes")
        after = store.submit(lambda connection: "open", operation="after")
    finally:
        store.close()

    assert after == "open"


def test_a_write_racing_close_either_lands_or_raises_programming_error(tmp_path):
    store = _store(tmp_path)
    start = threading.Barrier(9)

    def write(n: int) -> int:
        start.wait(TIMEOUT)
        store.submit(_inserting(f"race-{n}"), operation="race")
        return n

    def close() -> None:
        start.wait(TIMEOUT)
        store.close()

    try:
        writers = [_Caller(write, n) for n in range(8)]
        closer = _Caller(close)
        _wait_all([*writers, closer])
    finally:
        store.close()

    keys = set(_observe(tmp_path, lambda connection: _meta_keys(connection, "race-")))
    refused = [caller.error for caller in writers if caller.error is not None]

    assert closer.error is None
    assert all(isinstance(error, sqlite3.ProgrammingError) for error in refused)
    assert keys == {f"race-{caller.value}" for caller in writers if caller.error is None}
    assert _writer_threads(RUN_A) == []


def test_close_stops_the_writer_and_closes_both_connections(tmp_path):
    store = _store(tmp_path)
    writing = store.submit(lambda connection: connection, operation="grab")
    reader = store.read_connection
    (writer,) = _writer_threads(RUN_A)

    store.close()

    assert writer.is_alive() is False
    with pytest.raises(sqlite3.ProgrammingError, match="closed database"):
        writing.total_changes
    with pytest.raises(sqlite3.ProgrammingError, match="closed database"):
        reader.execute("SELECT 1")


@pytest.mark.parametrize("call", [
    pytest.param(lambda store: store.submit(lambda connection: None, operation="after"), id="submit"),
    pytest.param(lambda store: store.read(lambda connection: None), id="read"),
    pytest.param(lambda store: store.read_connection, id="read-connection"),
])
def test_a_write_or_a_read_after_close_raises_programming_error(tmp_path, call):
    store = _store(tmp_path)
    store.close()

    with pytest.raises(sqlite3.ProgrammingError) as caught:
        call(store)

    assert str(caught.value) == "Cannot operate on a closed database."
    assert _writer_threads(RUN_A) == []


def test_a_write_from_another_thread_after_close_starts_no_writer(tmp_path):
    store = _store(tmp_path)
    store.close()

    call = _Caller(store.submit, _inserting("late"), operation="late").wait()

    assert isinstance(call.error, sqlite3.ProgrammingError)
    assert _writer_threads(RUN_A) == []
    assert _observe(tmp_path, lambda connection: _meta_keys(connection, "late")) == []


def test_a_read_does_not_wait_for_a_running_write(tmp_path):
    inserted, release = threading.Event(), threading.Event()

    def held_open(connection: sqlite3.Connection) -> None:
        _insert_meta(connection, "held")
        inserted.set()
        assert release.wait(TIMEOUT)

    store = _store(tmp_path)
    try:
        writing = _Caller(store.submit, held_open, operation="held_open")
        assert inserted.wait(TIMEOUT)
        during = _Caller(store.read, lambda connection: _meta_keys(connection, "held")).wait()
        release.set()
        writing.wait()
        after = store.read(lambda connection: _meta_keys(connection, "held"))
    finally:
        release.set()
        store.close()

    assert (during.value, during.error) == ([], None)
    assert writing.error is None
    assert after == ["held"]


def test_a_read_sees_the_callers_own_completed_write(tmp_path):
    store = _store(tmp_path)
    try:
        store.submit(_inserting("mine"), operation="mine")
        keys = store.read(lambda connection: _meta_keys(connection, "mine"))
    finally:
        store.close()

    assert keys == ["mine"]


def test_a_read_that_raises_leaves_the_store_readable(tmp_path):
    store = _store(tmp_path)
    try:
        with pytest.raises(sqlite3.OperationalError, match="no such table"):
            store.read(lambda connection: connection.execute("SELECT * FROM no_such_table").fetchall())
        call = _Caller(store.read, lambda connection: connection.execute("SELECT 1").fetchone()[0]).wait()
    finally:
        store.close()

    assert (call.value, call.error) == (1, None)


def test_the_read_connection_is_a_kept_read_only_connection_on_the_same_file(tmp_path):
    store = _store(tmp_path)
    try:
        reader = store.read_connection
        again = store.read_connection
        writing = store.submit(lambda connection: connection, operation="grab")
        writer_file = store.submit(_main_file, operation="main_file")
        reader_file = _main_file(reader)
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            reader.execute("INSERT INTO meta (key, value) VALUES ('refused', 'v')")
    finally:
        store.close()

    assert again is reader
    assert reader is not writing
    assert reader_file == writer_file != ""
    assert reader.row_factory is sqlite3.Row


@pytest.mark.parametrize("read", [
    pytest.param(lambda store: store.read(lambda connection: connection.execute("SELECT 1").fetchone()[0]), id="read"),
    pytest.param(lambda store: store.read_connection.execute("SELECT 1").fetchone()[0], id="read-connection"),
])
def test_a_read_does_not_use_the_writer(tmp_path, read):
    store = _store(tmp_path)
    try:
        with _Gate(store):
            call = _Caller(read, store).wait()
    finally:
        store.close()

    assert (call.value, call.error) == (1, None)


def test_a_fenced_job_lands_while_its_token_holds_the_lease(tmp_path):
    store = _store(tmp_path)
    try:
        _seed_lease(tmp_path, "t1", store.project_id)
        store.bind_lease("t1")
        value = store.submit(_inserting("fenced"), operation="fenced", fenced=True)
    finally:
        store.close()

    assert value == "fenced"
    assert _observe(tmp_path, lambda connection: _meta_keys(connection, "fenced")) == ["fenced"]


@pytest.mark.parametrize("token, holder", [
    pytest.param(None, None, id="deleted"),
    pytest.param(
        "t2",
        LeaseRow(run_id=RUN_A, token="t2", pid=1, host="h", acquired_at=NOW, heartbeat_at=NOW, accepting=True),
        id="taken-over",
    ),
])
def test_a_fenced_job_of_a_store_that_lost_its_lease_raises_and_writes_nothing(tmp_path, token, holder):
    store = _store(tmp_path)
    try:
        _seed_lease(tmp_path, "t1", store.project_id)
        store.bind_lease("t1")
        _steal(tmp_path, token)
        with pytest.raises(LeaseLostError) as caught:
            store.submit(_inserting("lost"), operation="lost", fenced=True)
        after = store.submit(_inserting("unfenced"), operation="unfenced")
        keys = store.read(lambda connection: _meta_keys(connection, "lost"))
    finally:
        store.close()

    assert (caught.value.run_id, caught.value.holder) == (RUN_A, holder)
    assert keys == []
    assert after == "unfenced"


@pytest.mark.parametrize("bind, fenced", [
    pytest.param(lambda store: store.bind_lease("t1"), False, id="unfenced-job"),
    pytest.param(lambda store: None, True, id="never-bound"),
    pytest.param(lambda store: (store.bind_lease("t1"), store.bind_lease(None)), True, id="unbound-again"),
])
def test_an_unfenced_job_or_an_unbound_store_writes_whatever_the_lease(tmp_path, bind, fenced):
    store = _store(tmp_path)
    try:
        _seed_lease(tmp_path, "t1", store.project_id)
        bind(store)
        _steal(tmp_path)
        value = store.submit(_inserting("free"), operation="free", fenced=fenced)
    finally:
        store.close()

    assert value == "free"
    assert _observe(tmp_path, lambda connection: _meta_keys(connection, "free")) == ["free"]


def _traced(store: DbRunStore) -> list[str]:
    statements: list[str] = []
    store.submit(lambda connection: connection.set_trace_callback(statements.append), operation="trace")
    return statements


def _begins(statements: list[str]) -> int:
    return sum(1 for statement in statements if statement == "BEGIN IMMEDIATE")


def _savepoints(statements: list[str]) -> int:
    return sum(1 for statement in statements if statement.startswith("SAVEPOINT"))


def _coalesced(store: DbRunStore, body: Callable[[sqlite3.Connection], object], operation: str = "batch") -> Callable[[], object]:
    return lambda: store.submit(body, operation=operation, coalesce=True)


def _enqueue_in_order(store: DbRunStore, calls: list[Callable[[], object]]) -> list[_Caller]:
    callers: list[_Caller] = []
    for call in calls:
        callers.append(_Caller(call))
        _wait_enqueued(store, len(callers))
    return callers


def test_coalesced_jobs_queued_together_commit_in_one_transaction(tmp_path):
    store = _store(tmp_path)
    statements = _traced(store)
    try:
        with _Gate(store):
            callers = _enqueue_in_order(store, [_coalesced(store, _inserting(f"batch-{n}")) for n in range(3)])
        _wait_all(callers)
        keys = store.read(lambda connection: _meta_keys(connection, "batch-"))
    finally:
        store.close()

    assert [(caller.value, caller.error) for caller in callers] == [(f"batch-{n}", None) for n in range(3)]
    assert keys == ["batch-0", "batch-1", "batch-2"]
    assert _begins(statements) == 2
    assert _savepoints(statements) == 3


def test_no_caller_in_a_batch_returns_before_the_commit(tmp_path):
    b_entered, b_released = threading.Event(), threading.Event()

    def job_b(connection: sqlite3.Connection) -> str:
        _insert_meta(connection, "batch-b")
        b_entered.set()
        assert b_released.wait(TIMEOUT), "job B was never released"
        return "batch-b"

    store = _store(tmp_path)
    try:
        with _Gate(store):
            a, b = _enqueue_in_order(store, [_coalesced(store, _inserting("batch-a")), _coalesced(store, job_b)])
        assert b_entered.wait(TIMEOUT), "job B never started"
        a.thread.join(0.05)
        a_still_waiting = a.thread.is_alive()
        seen_before_commit = store.read(lambda connection: _meta_keys(connection, "batch-"))
        b_released.set()
        _wait_all([a, b])
        keys = store.read(lambda connection: _meta_keys(connection, "batch-"))
    finally:
        b_released.set()
        store.close()

    assert a_still_waiting
    assert seen_before_commit == []
    assert (a.value, a.error) == ("batch-a", None)
    assert (b.value, b.error) == ("batch-b", None)
    assert keys == ["batch-a", "batch-b"]


def test_a_job_that_cannot_batch_runs_alone_in_queue_order(tmp_path):
    store = _store(tmp_path)
    statements = _traced(store)
    try:
        with _Gate(store):
            callers = _enqueue_in_order(store, [
                _coalesced(store, _inserting("order-c1")),
                _coalesced(store, _inserting("order-c2")),
                lambda: store.submit(_inserting("order-p"), operation="plain"),
                _coalesced(store, _inserting("order-c3")),
            ])
        _wait_all(callers)
        keys = store.read(lambda connection: _meta_keys(connection, "order-"))
    finally:
        store.close()

    assert [caller.error for caller in callers] == [None] * 4
    assert keys == ["order-c1", "order-c2", "order-p", "order-c3"]
    assert _begins(statements) == 4


def test_a_coalesced_job_with_after_commit_runs_alone(tmp_path):
    order: list[str] = []

    def first(connection: sqlite3.Connection) -> str:
        order.append("body 1")
        return "one"

    def second(connection: sqlite3.Connection) -> str:
        order.append("body 2")
        return "two"

    store = _store(tmp_path)
    statements = _traced(store)
    try:
        with _Gate(store):
            callers = _enqueue_in_order(store, [
                lambda: store.submit(first, operation="first", coalesce=True, after_commit=lambda: order.append("after_commit 1")),
                _coalesced(store, second),
            ])
        _wait_all(callers)
    finally:
        store.close()

    assert [(caller.value, caller.error) for caller in callers] == [("one", None), ("two", None)]
    assert order == ["body 1", "after_commit 1", "body 2"]
    assert _begins(statements) == 3


def test_close_finishes_a_queued_batch_then_stops(tmp_path):
    store = _store(tmp_path)
    gate = _Gate(store)
    try:
        callers = _enqueue_in_order(store, [_coalesced(store, _inserting(f"closing-{n}")) for n in range(3)])
        closer = _Caller(store.close)
        _wait_enqueued(store, 4)
        gate.release()
        _wait_all([closer, *callers])
    finally:
        gate.release()
        store.close()

    assert [(caller.value, caller.error) for caller in callers] == [(f"closing-{n}", None) for n in range(3)]
    assert closer.error is None
    assert _observe(tmp_path, lambda connection: _meta_keys(connection, "closing-")) == ["closing-0", "closing-1", "closing-2"]
    assert _writer_threads(RUN_A) == []


def test_close_behind_a_lone_coalesced_job_runs_it_then_stops(tmp_path):
    store = _store(tmp_path)
    gate = _Gate(store)
    try:
        (lone,) = _enqueue_in_order(store, [_coalesced(store, _inserting("lone"))])
        closer = _Caller(store.close)
        _wait_enqueued(store, 2)
        gate.release()
        _wait_all([closer, lone])
    finally:
        gate.release()
        store.close()

    assert (lone.value, lone.error) == ("lone", None)
    assert closer.error is None
    assert _observe(tmp_path, lambda connection: _meta_keys(connection, "lone")) == ["lone"]
    assert _writer_threads(RUN_A) == []


def test_a_batch_busy_past_the_budget_fails_every_caller(tmp_path):
    calls: list[int] = []

    def always_busy(connection: sqlite3.Connection) -> None:
        calls.append(1)
        _insert_meta(connection, "budget-b")
        raise _busy()

    store = _store(tmp_path, retry=_retry([]))
    try:
        with _Gate(store):
            a, b = _enqueue_in_order(store, [
                _coalesced(store, _inserting("budget-a"), operation="op_a"),
                _coalesced(store, always_busy, operation="op_b"),
            ])
        _wait_all([a, b])
        after = store.submit(_inserting("budget-after"), operation="after")
        keys = store.read(lambda connection: _meta_keys(connection, "budget-"))
    finally:
        store.close()

    assert isinstance(a.error, StoreBusyError)
    assert b.error is a.error
    assert a.error.operation == "op_a+op_b"
    assert a.error.attempts == RETRY_ATTEMPTS
    assert len(calls) == RETRY_ATTEMPTS
    assert keys == ["budget-after"]
    assert after == "budget-after"


def test_a_failure_outside_every_savepoint_fails_the_whole_batch(tmp_path):
    def job_b(connection: sqlite3.Connection) -> str:
        _insert_meta(connection, "whole-b")
        connection.execute("ROLLBACK")
        return "whole-b"

    store = _store(tmp_path)
    try:
        with _Gate(store):
            a, b = _enqueue_in_order(store, [_coalesced(store, _inserting("whole-a")), _coalesced(store, job_b)])
        _wait_all([a, b])
        after = store.submit(_inserting("whole-after"), operation="after")
        keys = store.read(lambda connection: _meta_keys(connection, "whole-"))
    finally:
        store.close()

    assert isinstance(a.error, sqlite3.OperationalError)
    assert "no such savepoint" in str(a.error)
    assert b.error is a.error
    assert keys == ["whole-after"]
    assert after == "whole-after"


def _raise_value_error(connection: sqlite3.Connection, raised: list[BaseException]) -> None:
    error = ValueError("job B refuses")
    raised.append(error)
    raise error


def _raise_integrity_error(connection: sqlite3.Connection, raised: list[BaseException]) -> None:
    try:
        _insert_meta(connection, "batch-b")
    except sqlite3.IntegrityError as error:
        raised.append(error)
        raise


def _raise_operational_error(connection: sqlite3.Connection, raised: list[BaseException]) -> None:
    try:
        connection.execute("SELECT * FROM no_such_table")
    except sqlite3.OperationalError as error:
        raised.append(error)
        raise


@pytest.mark.parametrize("fail", [
    pytest.param(_raise_value_error, id="value-error"),
    pytest.param(_raise_integrity_error, id="integrity-error"),
    pytest.param(_raise_operational_error, id="operational-error"),
])
def test_a_job_raising_in_a_batch_fails_only_its_own_caller(tmp_path, fail):
    raised: list[BaseException] = []

    def job_b(connection: sqlite3.Connection) -> None:
        _insert_meta(connection, "batch-b")
        fail(connection, raised)

    store = _store(tmp_path)
    statements = _traced(store)
    try:
        with _Gate(store):
            a, b, c = _enqueue_in_order(store, [
                _coalesced(store, _inserting("batch-a")),
                _coalesced(store, job_b),
                _coalesced(store, _inserting("batch-c")),
            ])
        _wait_all([a, b, c])
        keys = store.read(lambda connection: _meta_keys(connection, "batch-"))
    finally:
        store.close()

    assert len(raised) == 1
    assert b.error is raised[0]
    assert (a.value, a.error) == ("batch-a", None)
    assert (c.value, c.error) == ("batch-c", None)
    assert keys == ["batch-a", "batch-c"]
    assert _begins(statements) == 2


@pytest.mark.parametrize("error", [
    pytest.param(LeaseLostError(RUN_A, None), id="lease-lost"),
    pytest.param(KeyboardInterrupt(), id="keyboard-interrupt"),
])
def test_a_base_exception_in_a_batch_reaches_only_its_caller(tmp_path, error):
    def job_b(connection: sqlite3.Connection) -> None:
        _insert_meta(connection, "batch-b")
        raise error

    store = _store(tmp_path)
    try:
        with _Gate(store):
            a, b, c = _enqueue_in_order(store, [
                _coalesced(store, _inserting("batch-a")),
                _coalesced(store, job_b),
                _coalesced(store, _inserting("batch-c")),
            ])
        _wait_all([a, b, c])
        after = store.submit(lambda connection: "still serving", operation="after")
        keys = store.read(lambda connection: _meta_keys(connection, "batch-"))
    finally:
        store.close()

    assert b.error is error
    assert (a.value, a.error) == ("batch-a", None)
    assert (c.value, c.error) == ("batch-c", None)
    assert keys == ["batch-a", "batch-c"]
    assert after == "still serving"


def test_a_busy_job_re_runs_the_whole_batch(tmp_path):
    a_calls: list[int] = []
    b_calls: list[int] = []

    def job_a(connection: sqlite3.Connection) -> str:
        a_calls.append(len(a_calls) + 1)
        _insert_meta(connection, "rerun-a")
        return f"a{len(a_calls)}"

    def job_b(connection: sqlite3.Connection) -> str:
        b_calls.append(len(b_calls) + 1)
        _insert_meta(connection, "rerun-b")
        if len(b_calls) == 1:
            raise _busy()
        return f"b{len(b_calls)}"

    store = _store(tmp_path, retry=_retry([]))
    statements = _traced(store)
    try:
        with _Gate(store):
            a, b = _enqueue_in_order(store, [_coalesced(store, job_a), _coalesced(store, job_b)])
        _wait_all([a, b])
        keys = store.read(lambda connection: _meta_keys(connection, "rerun-"))
    finally:
        store.close()

    assert a_calls == [1, 2]
    assert b_calls == [1, 2]
    assert (a.value, a.error) == ("a2", None)
    assert (b.value, b.error) == ("b2", None)
    assert keys == ["rerun-a", "rerun-b"]
    assert _begins(statements) == 3


def test_outcomes_come_from_the_batchs_final_attempt(tmp_path):
    a_calls: list[int] = []
    b_calls: list[int] = []

    def job_a(connection: sqlite3.Connection) -> str:
        a_calls.append(1)
        _insert_meta(connection, "final-a")
        if len(a_calls) == 1:
            raise ValueError("attempt 1 only")
        return "a2"

    def job_b(connection: sqlite3.Connection) -> str:
        b_calls.append(1)
        _insert_meta(connection, "final-b")
        if len(b_calls) == 1:
            raise _busy()
        return "b2"

    store = _store(tmp_path, retry=_retry([]))
    try:
        with _Gate(store):
            a, b = _enqueue_in_order(store, [_coalesced(store, job_a), _coalesced(store, job_b)])
        _wait_all([a, b])
        keys = store.read(lambda connection: _meta_keys(connection, "final-"))
    finally:
        store.close()

    assert (a.value, a.error) == ("a2", None)
    assert (b.value, b.error) == ("b2", None)
    assert keys == ["final-a", "final-b"]


def test_a_fenced_job_in_a_batch_is_fenced_in_its_own_savepoint(tmp_path):
    store = _store(tmp_path)
    try:
        _seed_lease(tmp_path, "t1", store.project_id)
        store.bind_lease("t1")
        _steal(tmp_path)
        with _Gate(store):
            a, b, c = _enqueue_in_order(store, [
                _coalesced(store, _inserting("fence-a")),
                lambda: store.submit(_inserting("fence-b"), operation="fenced", fenced=True, coalesce=True),
                _coalesced(store, _inserting("fence-c")),
            ])
        _wait_all([a, b, c])
        keys = store.read(lambda connection: _meta_keys(connection, "fence-"))
    finally:
        store.close()

    assert isinstance(b.error, LeaseLostError)
    assert (a.value, a.error) == ("fence-a", None)
    assert (c.value, c.error) == ("fence-c", None)
    assert keys == ["fence-a", "fence-c"]


def test_the_fence_sees_an_earlier_batch_jobs_uncommitted_write(tmp_path):
    store = _store(tmp_path)
    try:
        _seed_lease(tmp_path, "t1", store.project_id)
        store.bind_lease("t1")
        with _Gate(store):
            deleting, fenced = _enqueue_in_order(store, [
                _coalesced(store, _deleting_lease, operation="steal"),
                lambda: store.submit(_inserting("after-steal"), operation="fenced", fenced=True, coalesce=True),
            ])
        _wait_all([deleting, fenced])
        keys = store.read(lambda connection: _meta_keys(connection, "after-steal"))
        leases = store.read(lambda connection: connection.execute("SELECT COUNT(*) FROM run_leases").fetchone()[0])
    finally:
        store.close()

    assert deleting.error is None
    assert isinstance(fenced.error, LeaseLostError)
    assert fenced.error.holder is None
    assert keys == []
    assert leases == 0


def _answers(connection: sqlite3.Connection) -> bool:
    try:
        return connection.execute("SELECT 1").fetchone()[0] == 1
    except sqlite3.ProgrammingError:
        return False


def test_a_store_is_held_weakly(tmp_path):
    store = _store(tmp_path)
    store.close()
    gone = weakref.ref(store)
    del store
    gc.collect()

    assert gone() is None


@pytest.mark.parametrize("prepare, message, reader_answers", [
    pytest.param(lambda store: None, "inherited across a fork", True, id="never-written"),
    pytest.param(lambda store: store.close(), "closed database", False, id="already-closed"),
])
def test_a_store_inherited_across_a_fork_is_inert(tmp_path, prepare, message, reader_answers):
    store = _store(tmp_path)
    reader = store.read_connection
    try:
        prepare(store)
        store.inherit_across_fork()
        with pytest.raises(sqlite3.ProgrammingError, match=message):
            store.submit(_inserting("inherited"), operation="inherited")
        with pytest.raises(sqlite3.ProgrammingError, match=message):
            store.read(lambda connection: None)
        with pytest.raises(sqlite3.ProgrammingError, match=message):
            store.read_connection
        store.close()
        answers = _answers(reader)
    finally:
        reader.close()

    assert answers is reader_answers
    assert _writer_threads(RUN_A) == []


def _in_forked_child(inherited: DbRunStore, own_path: Path) -> int:
    """What the child does with the parent's store, then with one of its own; 0 when all held."""
    try:
        inherited.submit(_inserting("inherited"), operation="inherited")
    except sqlite3.ProgrammingError as error:
        if "inherited across a fork" not in str(error):
            return 3
    else:
        return 2
    try:
        inherited.read(lambda connection: _meta_keys(connection, "parent"))
    except sqlite3.ProgrammingError:
        pass
    else:
        return 4
    inherited.close()
    own = _store(own_path, RUN_B)
    try:
        own.submit(_inserting("child"), operation="child")
    finally:
        own.close()
    return 0


def _fork(child: Callable[[], int]) -> int:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        pid = os.fork()
    if pid == 0:
        code = 1
        try:
            code = child()
        finally:
            os._exit(code)
    return pid


def _exit_code(pid: int) -> int:
    statuses: list[int] = []
    waiter = threading.Thread(target=lambda: statuses.append(os.waitpid(pid, 0)[1]), daemon=True)
    waiter.start()
    waiter.join(TIMEOUT)
    if waiter.is_alive():
        os.kill(pid, signal.SIGKILL)
        waiter.join(TIMEOUT)
        pytest.fail(f"the forked child {pid} did not exit within {TIMEOUT} s")
    return os.waitstatus_to_exitcode(statuses[0])


def test_a_forked_child_never_waits_on_the_parents_writer(tmp_path):
    parent = _store(tmp_path)
    gate = _Gate(parent)
    try:
        waiting = _Caller(parent.submit, _inserting("parent"), operation="parent")
        _wait_enqueued(parent, 1)
        pid = _fork(lambda: _in_forked_child(parent, tmp_path / "child"))
        gate.release()
        code = _exit_code(pid)
        waiting.wait()
        seen = parent.read(lambda connection: _meta_keys(connection, "parent"))
    finally:
        gate.release()
        parent.close()

    assert code == 0
    assert (waiting.value, waiting.error) == ("parent", None)
    assert seen == ["parent"]
    assert _observe(tmp_path / "child", lambda connection: _meta_keys(connection, "child")) == ["child"]


def _run(repo: Path, run_id: str = RUN_A, status: str = "started") -> Run:
    return Run(
        id=run_id,
        workflow="milestone",
        repo_dir=repo,
        base_branch="main",
        branch_prefix="m1/",
        status=status,
        started_at=NOW,
        config=RunConfig(max_concurrent_stories=2, harness_map={"coder": HarnessAssignment(harness="claude", model="sonnet")}),
    )


def _attempt(repo: Path, n: int, **fields: Any) -> Attempt:
    return Attempt(
        n=n,
        dispatch=Dispatch(
            harness="claude",
            model="sonnet",
            role="coder",
            cwd=repo,
            prompt_path=repo / "prompt.txt",
            result_path=repo / "result.json",
        ),
        **fields,
    )


def _subtask(card_id: str, status: str = "started") -> SubtaskRun:
    return SubtaskRun(card_id=card_id, branch=f"m1/task-{card_id}", base_branch="main", status=status)


_STORY = StoryRun(card_id="story-a", title="Fundações — ü", level=0, status="started")

_SUBTASK = SubtaskRun(
    card_id="card-a",
    branch="m1/task-card-a",
    base_branch="main",
    status="started",
    worktree_path=Path("/repo/.claude/worktrees/m1/task-card-a"),
)

_PHASE = PhaseRun(name="implement", kind="agent", status="started", started_at=NOW)


def _events(tmp_path: Path, run_id: str = RUN_A) -> list[EventRow]:
    observer = _parts(tmp_path)[0]
    try:
        return DbEvents(observer).read(run_id=run_id)
    finally:
        observer.close()


def _lines(tmp_path: Path, run_id: str = RUN_A) -> list[JournalLine]:
    observer = _parts(tmp_path)[0]
    try:
        return DbEvents(observer).run_lines(run_id)
    finally:
        observer.close()


def _count(tmp_path: Path, table: str) -> int:
    return _observe(tmp_path, lambda connection: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])


def _row(tmp_path: Path, table: str) -> dict[str, Any]:
    return _observe(tmp_path, lambda connection: dict(connection.execute(f"SELECT * FROM {table}").fetchone()))


def _refuse(tmp_path: Path, table: str) -> None:
    def create(connection: sqlite3.Connection) -> None:
        connection.execute(
            f"CREATE TRIGGER refuse_{table} BEFORE INSERT ON {table} BEGIN SELECT RAISE(ABORT, '{table} refused'); END"
        )
        connection.commit()

    _observe(tmp_path, create)


def _allow(tmp_path: Path, table: str) -> None:
    def drop(connection: sqlite3.Connection) -> None:
        connection.execute(f"DROP TRIGGER refuse_{table}")
        connection.commit()

    _observe(tmp_path, drop)


def _record_all(store: DbRunStore, repo: Path) -> list[JournalLine]:
    return [
        store.record_run(_run(repo)),
        store.record_story(_STORY),
        store.record_subtask("story-a", _SUBTASK),
        store.record_phase("story-a", "card-a", _PHASE),
        store.record_attempt("story-a", "card-a", "implement", _attempt(repo, 1, status="ok", exit_code=0, duration=4.5)),
    ]


def _journal_texts(torn: bool) -> list[str]:
    texts = [
        JournalLine(seq=seq, ts=NOW, run_id=RUN_A, event="run_upsert", payload={"n": seq}).model_dump_json()
        for seq in range(1, 6)
    ]
    return [*texts[:2], "{torn", *texts[2:]] if torn else texts


def test_every_record_returns_the_committed_line_and_writes_nothing_outside_the_database(tmp_path):
    repo = tmp_path / "repo"
    store = _store(tmp_path)
    try:
        returned = _record_all(store, repo)
    finally:
        store.close()

    names = sorted(path.name for path in (tmp_path / "data").iterdir())
    assert [line.seq for line in returned] == [1, 2, 3, 4, 5]
    assert returned == _lines(tmp_path)
    assert returned == [event.journal_line() for event in _events(tmp_path)]
    assert [name for name in names if not name.startswith("runs.db")] == []
    assert list(repo.iterdir()) == []
    assert not StoreLayout(tmp_path / "data").journal_path(RUN_A).exists()


@pytest.mark.parametrize("texts", [
    pytest.param(None, id="no-file"),
    pytest.param(_journal_texts(torn=False), id="valid-file"),
    pytest.param(_journal_texts(torn=True), id="torn-middle-line"),
])
def test_a_reopened_store_numbers_from_the_events_table_and_leaves_a_journal_file_alone(tmp_path, texts):
    store = _store(tmp_path)
    try:
        store.record_run(_run(tmp_path / "repo"))
    finally:
        store.close()
    path = StoreLayout(tmp_path / "data").journal_path(RUN_A)
    written = None if texts is None else "".join(text + "\n" for text in texts).encode("utf-8")
    if written is not None:
        path.parent.mkdir(parents=True)
        path.write_bytes(written)

    reopened = _store(tmp_path)
    try:
        line = reopened.record_story(_STORY)
    finally:
        reopened.close()

    assert line.seq == 2
    assert [event.run_seq for event in _events(tmp_path)] == [1, 2]
    assert (path.read_bytes() if path.exists() else None) == written


def test_a_journal_path_that_is_a_directory_does_not_stop_a_record(tmp_path):
    path = StoreLayout(tmp_path / "data").journal_path(RUN_A)
    path.mkdir(parents=True)
    store = _store(tmp_path)
    try:
        line = store.record_run(_run(tmp_path / "repo"))
    finally:
        store.close()

    assert line.seq == 1
    assert path.is_dir()


_RECORDS = [
    pytest.param(
        lambda store, repo: store.record_run(_run(repo)),
        "run_upsert",
        (None, None, None, None),
        lambda repo: _run(repo).model_dump(mode="json", exclude={"stories"}),
        "runs",
        id="run",
    ),
    pytest.param(
        lambda store, repo: store.record_story(_STORY),
        "story_upsert",
        ("story-a", None, None, None),
        lambda repo: _STORY.model_dump(mode="json", exclude={"subtasks"}),
        "stories",
        id="story",
    ),
    pytest.param(
        lambda store, repo: store.record_subtask("story-a", _SUBTASK),
        "subtask_upsert",
        ("story-a", "card-a", None, None),
        lambda repo: _SUBTASK.model_dump(mode="json", exclude={"phases"}),
        "subtasks",
        id="subtask",
    ),
    pytest.param(
        lambda store, repo: store.record_phase("story-a", "card-a", _PHASE),
        "phase_upsert",
        ("story-a", "card-a", "implement", None),
        lambda repo: _PHASE.model_dump(mode="json", exclude={"attempts"}),
        "phases",
        id="phase",
    ),
    pytest.param(
        lambda store, repo: store.record_attempt("story-a", "card-a", "implement", _attempt(repo, 1)),
        "attempt_upsert",
        ("story-a", "card-a", "implement", 1),
        lambda repo: _attempt(repo, 1).model_dump(mode="json"),
        "attempts",
        id="attempt",
    ),
]


@pytest.mark.parametrize("record, kind, coordinates, payload, table", _RECORDS)
def test_a_record_commits_its_event_and_its_row_together(tmp_path, record, kind, coordinates, payload, table):
    repo = tmp_path / "repo"
    store = _store(tmp_path)
    try:
        line = record(store, repo)
        project_id = store.project_id
    finally:
        store.close()

    (event,) = _events(tmp_path)
    assert (event.kind, event.source, event.project_id, event.schema) == (kind, "live", project_id, 1)
    assert (event.story_id, event.card_id, event.phase, event.attempt) == coordinates
    assert event.payload == payload(repo)
    assert event.run_seq == line.seq == 1
    assert _count(tmp_path, table) == 1


def test_record_run_and_the_other_records_write_their_rows(tmp_path):
    repo = tmp_path / "repo"
    store = _store(tmp_path)
    try:
        returned = _record_all(store, repo)
    finally:
        store.close()

    run_row, phase_row, attempt_row = _row(tmp_path, "runs"), _row(tmp_path, "phases"), _row(tmp_path, "attempts")
    run_line, attempt_line = returned[0], returned[4]
    assert (run_row["workflow"], run_row["status"], run_row["repo_dir"]) == ("milestone", "started", str(repo))
    assert json.loads(run_row["config"])["max_concurrent_stories"] == 2
    assert (_count(tmp_path, "stories"), _count(tmp_path, "subtasks")) == (1, 1)
    assert (phase_row["kind"], phase_row["ended_at"]) == ("agent", None)
    assert (attempt_row["status"], attempt_row["exit_code"], attempt_row["duration"]) == ("ok", 0, 4.5)
    assert json.loads(attempt_row["dispatch"])["role"] == "coder"
    assert (attempt_line.story, attempt_line.card, attempt_line.phase, attempt_line.attempt) == ("story-a", "card-a", "implement", 1)
    assert [line.event for line in _lines(tmp_path)] == [
        "run_upsert",
        "story_upsert",
        "subtask_upsert",
        "phase_upsert",
        "attempt_upsert",
    ]
    assert (run_line.event, run_line.card, run_line.payload["workflow"]) == ("run_upsert", None, "milestone")
    assert "stories" not in run_line.payload


def test_a_failed_row_write_leaves_no_event_and_spends_no_run_seq(tmp_path):
    store = _store(tmp_path)
    try:
        store.record_run(_run(tmp_path / "repo"))
        _refuse(tmp_path, "stories")
        with pytest.raises(sqlite3.IntegrityError, match="stories refused"):
            store.record_story(_STORY)
        kinds = [event.kind for event in _events(tmp_path)]
        stories = _count(tmp_path, "stories")
        served = store.record_subtask("story-a", _SUBTASK)
        _allow(tmp_path, "stories")
        line = store.record_story(_STORY)
    finally:
        store.close()

    assert kinds == ["run_upsert"]
    assert stories == 0
    assert (served.seq, line.seq) == (2, 3)


def test_record_run_refuses_a_run_of_another_id_and_the_writer_serves_on(tmp_path):
    expected = (
        f"store is bound to run {RUN_A!r} but was handed run {RUN_B!r}: the row is keyed by the store's id while the"
        " journal payload keeps the model's, so the two stores would disagree about which run this is"
    )
    store = _store(tmp_path)
    try:
        with pytest.raises(ValueError, match=re.escape(expected)) as caught:
            store.record_run(_run(tmp_path / "repo", run_id=RUN_B))
        events = _events(tmp_path)
        runs = _count(tmp_path, "runs")
        line = store.record_story(_STORY)
    finally:
        store.close()

    assert str(caught.value) == expected
    assert (events, runs) == ([], 0)
    assert line.seq == 1


def test_a_record_stamps_its_event_with_the_clock_read_on_the_writer_thread(tmp_path):
    ticks = _Ticks()
    store = _store(tmp_path, clock=ticks)
    try:
        lines = [
            store.record_run(_run(tmp_path / "repo")),
            store.record_story(_STORY),
            store.record_subtask("story-a", _SUBTASK),
        ]
    finally:
        store.close()

    events = _events(tmp_path)
    assert [line.seq for line in lines] == [event.run_seq for event in events] == [1, 2, 3]
    assert [event.ts for event in events] == [JournalLine.ts_text(reading) for reading in ticks.readings]
    assert events[0].ts == "2026-10-07T12:00:01Z"
    assert [line.ts for line in lines] == ticks.readings
    assert [line.ts.utcoffset() for line in lines] == [timedelta(0)] * 3
    assert ticks.threads == ["unlit-store-writer-run-2026-10-07-01"] * 3


def test_each_run_numbers_its_own_events_from_one(tmp_path):
    first, second = _store(tmp_path, RUN_A), _store(tmp_path, RUN_B)
    try:
        first.record_run(_run(tmp_path / "repo"))
        first.record_story(_STORY)
        line = second.record_run(_run(tmp_path / "repo", run_id=RUN_B))
    finally:
        first.close()
        second.close()

    assert line.seq == 1
    assert [(event.run_id, event.run_seq) for event in _events(tmp_path, RUN_B)] == [(RUN_B, 1)]


def test_a_busy_re_run_of_a_record_writes_one_event_and_one_row(tmp_path):
    pauses: list[float] = []
    calls: list[int] = []
    ticks = _Ticks()
    store = _store(
        tmp_path, retry=_retry(pauses), clock=ticks, events=lambda client: _BusyAfterInsert(client, calls)
    )
    try:
        line = store.record_run(_run(tmp_path / "repo"))
    finally:
        store.close()

    assert (len(calls), len(pauses), len(ticks.readings)) == (2, 1, 2)
    assert line.seq == 1
    assert line.ts == ticks.readings[1]
    assert [event.run_seq for event in _events(tmp_path)] == [1]
    assert _lines(tmp_path) == [line]
    assert _count(tmp_path, "runs") == 1


@pytest.mark.parametrize("status", [
    pytest.param("canceled", id="canceled"),
    pytest.param("cancelled", id="legacy-spelling"),
])
def test_a_canceled_status_is_stored_as_the_model_holds_it(tmp_path, status):
    store = _store(tmp_path)
    try:
        store.record_run(_run(tmp_path / "repo", status=status))
    finally:
        store.close()

    (event,) = _events(tmp_path)
    (line,) = _lines(tmp_path)
    assert (event.payload["status"], line.payload["status"], _row(tmp_path, "runs")["status"]) == ("canceled",) * 3


def test_a_legacy_cancelled_event_is_stored_verbatim(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    client, database = _parts(tmp_path)
    events = DbEvents(client)
    store = DbRunStore.open(
        client,
        database,
        DbProjects(client, LocalFiles()),
        DbLeases(client),
        events,
        DbRunRows(client),
        DbCheckpoints(client),
        DbOutbox(client),
        RunQueries(client),
        RunReplay(),
        _Ticks(),
        BusyRetry(),
        repo,
        RUN_A,
        NOW,
    )
    try:
        event = store.submit(
            lambda connection: events.insert(
                project_id=store.project_id,
                run_id=RUN_A,
                ts=JournalLine.ts_text(NOW),
                kind="run_upsert",
                payload={"status": "cancelled"},
                source="live",
            ),
            operation="seed",
        )
    finally:
        store.close()

    (stored,) = _events(tmp_path)
    (line,) = _lines(tmp_path)
    assert event.journal_line().payload == stored.payload == line.payload == {"status": "cancelled"}


def test_a_node_recorded_again_is_updated_in_place_in_its_first_position(tmp_path):
    store = _store(tmp_path)
    try:
        store.record_run(_run(tmp_path / "repo"))
        store.record_story(_STORY)
        store.record_subtask("story-a", _subtask("fdebc746"))
        store.record_subtask("story-a", _subtask("1535b285"))
        store.record_subtask("story-a", _subtask("fdebc746", "done"))
        store.record_subtask("story-a", _subtask("1535b285", "failed"))
    finally:
        store.close()

    rows = _observe(tmp_path, lambda connection: [tuple(row) for row in connection.execute(
        "SELECT card_id, status FROM subtasks WHERE run_id = ? AND story_id = ? ORDER BY position", (RUN_A, "story-a")
    )])
    assert rows == [("fdebc746", "done"), ("1535b285", "failed")]


def test_run_status_transitions_replace_the_single_run_row(tmp_path):
    store = _store(tmp_path)
    try:
        store.record_run(_run(tmp_path / "repo"))
        store.record_run(_run(tmp_path / "repo", status="done"))
    finally:
        store.close()

    rows = _observe(tmp_path, lambda connection: [tuple(row) for row in connection.execute("SELECT id, status FROM runs")])
    assert rows == [(RUN_A, "done")]
    assert len(_lines(tmp_path)) == 2


def test_a_record_on_a_closed_store_raises_and_appends_nothing(tmp_path):
    store = _store(tmp_path)
    store.record_run(_run(tmp_path / "repo"))
    store.close()

    with pytest.raises(sqlite3.ProgrammingError, match="Cannot operate on a closed database"):
        store.record_story(_STORY)

    assert [event.kind for event in _events(tmp_path)] == ["run_upsert"]


def test_a_record_of_a_store_that_lost_its_lease_writes_no_event_and_no_row(tmp_path):
    store = _store(tmp_path)
    try:
        _seed_lease(tmp_path, "t1", store.project_id)
        store.bind_lease("t1")
        _steal(tmp_path)
        with pytest.raises(LeaseLostError) as caught:
            store.record_story(_STORY)
    finally:
        store.close()

    assert (caught.value.run_id, caught.value.holder) == (RUN_A, None)
    assert _events(tmp_path) == []
    assert _count(tmp_path, "stories") == 0


def test_record_jobs_never_batch(tmp_path):
    store = _store(tmp_path)
    statements = _traced(store)
    try:
        with _Gate(store):
            statements.clear()
            callers = _enqueue_in_order(store, [
                _coalesced(store, _inserting("never-1")),
                lambda: store.record_story(_STORY),
                _coalesced(store, _inserting("never-2")),
            ])
        _wait_all(callers)
    finally:
        store.close()

    assert [caller.error for caller in callers] == [None] * 3
    assert _begins(statements) == 3
    assert _savepoints(statements) == 0
    assert [line.event for line in _lines(tmp_path)] == ["story_upsert"]


def test_concurrent_record_calls_all_land(tmp_path):
    repo = tmp_path / "repo"
    store = _store(tmp_path)
    start = threading.Barrier(4)

    def record_ten(worker: int) -> None:
        start.wait(TIMEOUT)
        for i in range(10):
            store.record_attempt("story-a", "card-a", "implement", _attempt(repo, worker * 10 + i + 1))

    try:
        callers = [_Caller(record_ten, worker) for worker in range(4)]
        _wait_all(callers)
    finally:
        store.close()

    lines = _lines(tmp_path)
    assert [caller.error for caller in callers] == [None] * 4
    assert [line.event for line in lines] == ["attempt_upsert"] * 40
    assert sorted(line.seq for line in lines) == list(range(1, 41))
    assert sorted(line.attempt for line in lines) == list(range(1, 41))
    assert _count(tmp_path, "attempts") == 40


def test_a_record_from_inside_a_job_raises_instead_of_deadlocking(tmp_path):
    store = _store(tmp_path)
    try:
        call = _Caller(store.submit, lambda connection: store.record_story(_STORY), operation="outer").wait()
    finally:
        store.close()

    assert isinstance(call.error, RuntimeError)
    assert str(call.error).startswith("record_story: ")


FLOOR = TurnFloor(phase="implement", loop=2, source_run=RUN_B, floor=3)

_MODEL_STATUSES = frozenset({"pending", "started", "done", "failed", "escalated", "stopped", "canceled"})
"""The run statuses `Run` stores as given; any other is set by an observer `UPDATE`."""


def _at(i: int) -> datetime:
    return NOW + timedelta(minutes=i)


def _save(
    store: DbRunStore,
    card_id: str = "card-a",
    *,
    reason: str = "turn",
    workflow: str = "task",
    digest: str = "sha256:aaa",
    agent: dict | None = None,
    saved_at: datetime | None = None,
    floor: TurnFloor | None = None,
) -> Checkpoint:
    return store.save_checkpoint(
        card_id,
        workflow=workflow,
        digest=digest,
        reason=reason,
        agent={"turn": 0} if agent is None else agent,
        saved_at=_at(0) if saved_at is None else saved_at,
        floor=floor,
    )


def _set_status(tmp_path: Path, run_id: str, status: str) -> None:
    def update(connection: sqlite3.Connection) -> None:
        connection.execute("UPDATE runs SET status = ? WHERE id = ?", (status, run_id))
        connection.commit()

    _observe(tmp_path, update)


def _save_in(
    tmp_path: Path,
    run_id: str,
    card_id: str,
    *,
    reason: str,
    saved_at: datetime,
    workflow: str = "task",
    status: str | None = None,
    floor: TurnFloor | None = None,
) -> Checkpoint:
    store = _store(tmp_path, run_id)
    try:
        if status in _MODEL_STATUSES:
            store.record_run(_run(tmp_path / "repo", run_id, status))
        elif status is not None:
            store.record_run(_run(tmp_path / "repo", run_id))
            _set_status(tmp_path, run_id, status)
        return _save(store, card_id, reason=reason, workflow=workflow, saved_at=saved_at, floor=floor)
    finally:
        store.close()


def _floors(tmp_path: Path) -> list[tuple]:
    return _observe(tmp_path, lambda connection: [tuple(row) for row in connection.execute(
        "SELECT run_id, card_id, seq, phase, loop, source_run, floor FROM checkpoint_floors ORDER BY run_id, card_id, seq"
    )])


class _BusyAfterInsertCheckpoint(DbCheckpoints):
    """`DbCheckpoints` whose first insert lands and then raises SQLite busy; every insert appends to `calls`."""

    def __init__(self, store: SqliteClient, calls: list[int]) -> None:
        super().__init__(store)
        self.calls = calls

    def insert_checkpoint(self, run_id: str, card_id: str, **fields: Any) -> Checkpoint:
        saved = super().insert_checkpoint(run_id, card_id, **fields)
        self.calls.append(1)
        if len(self.calls) == 1:
            raise _busy()
        return saved


def test_save_checkpoint_numbers_each_cards_rows_from_zero(tmp_path):
    store = _store(tmp_path)
    try:
        seqs = [_save(store, "card-a", saved_at=_at(i)).seq for i in range(3)]
        other = _save(store, "card-b", saved_at=_at(3))
    finally:
        store.close()

    rows = _observe(tmp_path, lambda connection: [tuple(row) for row in connection.execute(
        "SELECT run_id, card_id, seq FROM checkpoints ORDER BY card_id, seq"
    )])
    assert seqs == [0, 1, 2]
    assert (other.seq, other.run_id) == (0, RUN_A)
    assert rows == [(RUN_A, "card-a", 0), (RUN_A, "card-a", 1), (RUN_A, "card-a", 2), (RUN_A, "card-b", 0)]


def test_latest_checkpoint_is_the_highest_seq_of_this_stores_run(tmp_path):
    other = _store(tmp_path, RUN_B)
    try:
        for i in range(5):
            _save(other, "card-a", digest="sha256:other", saved_at=_at(i))
    finally:
        other.close()

    store = _store(tmp_path)
    try:
        _save(store, "card-a", reason="turn", saved_at=_at(10))
        newest = _save(store, "card-a", reason="parked", saved_at=_at(11))
        latest = store.latest_checkpoint("card-a")
        unknown = store.latest_checkpoint("card-never-saved")
    finally:
        store.close()

    assert latest == newest
    assert (latest.run_id, latest.seq, latest.reason, latest.digest, latest.saved_at) == (
        RUN_A,
        1,
        "parked",
        "sha256:aaa",
        _at(11),
    )
    assert unknown is None


def test_latest_turn_checkpoint_is_the_newest_turn_row_of_this_stores_run(tmp_path):
    other = _store(tmp_path, RUN_B)
    try:
        _save(other, "card-a", reason="turn", saved_at=_at(20))
    finally:
        other.close()

    store = _store(tmp_path)
    try:
        _save(store, "card-a", reason="turn", saved_at=_at(0))
        wanted = _save(store, "card-a", reason="turn", agent={"turn": 1}, saved_at=_at(1))
        _save(store, "card-a", reason="escalated", saved_at=_at(2))
        _save(store, "card-b", reason="parked", saved_at=_at(3))
        found = (
            store.latest_turn_checkpoint("card-a"),
            store.latest_turn_checkpoint("card-b"),
            store.latest_turn_checkpoint("card-never-saved"),
        )
    finally:
        store.close()

    assert found == (wanted, None, None)
    assert (wanted.run_id, wanted.seq) == (RUN_A, 1)


@pytest.mark.parametrize("kept, refused, error", [
    pytest.param(0, {"reason": "bogus"}, sqlite3.IntegrityError, id="unknown-reason"),
    pytest.param(0, {"agent": {"when": NOW}}, TypeError, id="agent-not-json"),
    pytest.param(
        1, {"floor": replace(FLOOR, floor=-1), "saved_at": NOW + timedelta(minutes=1)}, sqlite3.IntegrityError, id="negative-floor"
    ),
    pytest.param(0, {"reason": "bogus", "floor": FLOOR}, sqlite3.IntegrityError, id="unknown-reason-with-floor"),
])
def test_a_refused_checkpoint_writes_nothing_and_spends_no_seq(tmp_path, kept, refused, error):
    store = _store(tmp_path)
    try:
        saved = [_save(store) for _ in range(kept)]
        with pytest.raises(error):
            _save(store, **refused)
        counts = (_count(tmp_path, "checkpoints"), _count(tmp_path, "checkpoint_floors"))
        latest = store.latest_checkpoint("card-a")
        served = store.submit(lambda connection: "served", operation="probe")
        following = _save(store, saved_at=_at(2)).seq
    finally:
        store.close()

    assert counts == (kept, 0)
    assert latest == (saved or [None])[-1]
    assert (served, following) == ("served", kept)


def test_a_checkpoints_agent_round_trips_byte_equal(tmp_path):
    agent = {"zeta": [3, {"b": 2, "a": 1}], "alpha": {"nested": {"y": None, "x": "é"}}, "count": 7}
    expected = json.dumps(agent, sort_keys=True)
    store = _store(tmp_path)
    try:
        saved = _save(store, agent=agent)
        read = store.latest_checkpoint("card-a")
    finally:
        store.close()

    stored = _observe(tmp_path, lambda connection: connection.execute("SELECT agent FROM checkpoints").fetchone()[0])
    assert stored == expected
    assert (read, read.agent) == (saved, json.loads(expected))
    agent["count"] = 8
    assert saved.agent["count"] == 7
    with pytest.raises(FrozenInstanceError):
        saved.seq = 9


@pytest.mark.parametrize("floor", [
    pytest.param(FLOOR, id="floor"),
    pytest.param(replace(FLOOR, floor=0), id="zero-floor"),
])
def test_a_floor_is_saved_with_its_checkpoint_and_nothing_else_is_written(tmp_path, floor):
    store = _store(tmp_path)
    try:
        saved = _save(store, floor=floor)
        plain = _save(store, saved_at=_at(1))
    finally:
        store.close()

    names = sorted(path.name for path in (tmp_path / "data").iterdir())
    assert (saved.seq, saved.floor, plain.seq, plain.floor) == (0, floor, 1, None)
    assert _floors(tmp_path) == [(RUN_A, "card-a", 0, "implement", 2, RUN_B, floor.floor)]
    assert _count(tmp_path, "events") == 0
    assert not StoreLayout(tmp_path / "data").journal_path(RUN_A).exists()
    assert all(name.startswith("runs.db") for name in names)


def _parked_then_integrate(tmp_path: Path) -> dict[str, Checkpoint]:
    return {
        "turn": _save_in(tmp_path, RUN_B, "card-a", reason="turn", saved_at=_at(0)),
        "parked": _save_in(tmp_path, RUN_B, "card-a", reason="parked", saved_at=_at(1)),
        "integrate": _save_in(tmp_path, RUN_B, "card-a", reason="turn", workflow="integrate", saved_at=_at(2)),
    }


def _done_newest(tmp_path: Path) -> dict[str, Checkpoint]:
    return {
        "turn": _save_in(tmp_path, RUN_B, "card-a", reason="turn", saved_at=_at(0)),
        "parked": _save_in(tmp_path, RUN_B, "card-a", reason="parked", saved_at=_at(1)),
        "done": _save_in(tmp_path, RUN_A, "card-a", reason="done", saved_at=_at(2)),
    }


def _done_of_another_workflow_newest(tmp_path: Path) -> dict[str, Checkpoint]:
    return {
        "parked": _save_in(tmp_path, RUN_B, "card-a", reason="parked", saved_at=_at(0)),
        "done": _save_in(tmp_path, RUN_A, "card-a", reason="done", workflow="integrate", saved_at=_at(1)),
    }


def _reopened_after_done(tmp_path: Path) -> dict[str, Checkpoint]:
    return {
        "done": _save_in(tmp_path, RUN_B, "card-a", reason="done", saved_at=_at(0)),
        "reopened": _save_in(tmp_path, RUN_A, "card-a", reason="turn", saved_at=_at(1)),
    }


def _escalated(tmp_path: Path) -> dict[str, Checkpoint]:
    return {
        "turn": _save_in(tmp_path, RUN_A, "card-a", reason="turn", saved_at=_at(0)),
        "escalated": _save_in(tmp_path, RUN_A, "card-a", reason="escalated", saved_at=_at(1)),
    }


def _tie_then_parked(tmp_path: Path) -> dict[str, Checkpoint]:
    return {
        "turn": _save_in(tmp_path, RUN_A, "card-a", reason="turn", saved_at=_at(5)),
        "parked": _save_in(tmp_path, RUN_A, "card-a", reason="parked", saved_at=_at(5)),
    }


def _tie_then_done(tmp_path: Path) -> dict[str, Checkpoint]:
    return {
        "parked": _save_in(tmp_path, RUN_A, "card-a", reason="parked", saved_at=_at(5)),
        "done": _save_in(tmp_path, RUN_A, "card-a", reason="done", saved_at=_at(5)),
    }


def _done_under_an_open_newest(tmp_path: Path) -> dict[str, Checkpoint]:
    return {
        "opened": _save_in(tmp_path, RUN_A, "card-a", reason="turn", saved_at=_at(0)),
        "done": _save_in(tmp_path, RUN_A, "card-a", reason="done", saved_at=_at(1)),
        "integrate": _save_in(tmp_path, RUN_A, "card-a", reason="turn", workflow="integrate", saved_at=_at(2)),
    }


def _floored_parked(tmp_path: Path) -> dict[str, Checkpoint]:
    return {"parked": _save_in(tmp_path, RUN_B, "card-a", reason="parked", saved_at=_at(0), floor=FLOOR)}


@pytest.mark.parametrize("seed, card_id, workflow, found", [
    pytest.param(_parked_then_integrate, "card-a", "task", "parked", id="an-older-runs-parked-row"),
    pytest.param(_parked_then_integrate, "card-a", "never-ran", None, id="a-workflow-that-never-ran"),
    pytest.param(_parked_then_integrate, "card-never-saved", "task", None, id="an-unsaved-card"),
    pytest.param(_done_newest, "card-a", "task", None, id="the-newest-row-is-done"),
    pytest.param(_done_of_another_workflow_newest, "card-a", "task", None, id="a-done-row-of-another-workflow-is-newest"),
    pytest.param(_reopened_after_done, "card-a", "task", "reopened", id="a-later-run-after-an-earlier-done"),
    pytest.param(_escalated, "card-a", "task", "escalated", id="an-escalated-row"),
    pytest.param(_tie_then_parked, "card-a", "task", "parked", id="a-saved-at-tie-broken-by-seq"),
    pytest.param(_tie_then_done, "card-a", "task", None, id="a-saved-at-tie-ending-done"),
    pytest.param(
        _done_under_an_open_newest, "card-a", "task", "opened", id="skips-a-done-row-of-its-workflow-when-another-is-newest"
    ),
    pytest.param(_floored_parked, "card-a", "task", "parked", id="an-older-runs-floor"),
])
def test_latest_open_checkpoint_across_runs(tmp_path, seed, card_id, workflow, found):
    seeded = seed(tmp_path)
    store = _store(tmp_path, "run-r9")
    try:
        answer = (store.latest_open_checkpoint(card_id, workflow), store.latest_checkpoint(card_id))
    finally:
        store.close()

    assert answer == (seeded.get(found), None)


def _cancelled_and_unrelated(tmp_path: Path) -> dict[str, Checkpoint]:
    return {
        "live": _save_in(tmp_path, "run-r1", "c1", reason="parked", saved_at=_at(0), status="stopped"),
        "canceled": _save_in(tmp_path, "run-r2", "c1", reason="parked", saved_at=_at(1), status="cancelled"),
        "unrelated": _save_in(tmp_path, "run-r3", "c2", reason="parked", saved_at=_at(0), status="stopped"),
    }


def _closed_by(status: str) -> Callable[[Path], dict[str, Checkpoint]]:
    def seed(tmp_path: Path) -> dict[str, Checkpoint]:
        return {
            "live": _save_in(tmp_path, "run-r1", "c1", reason="parked", saved_at=_at(0), status="stopped"),
            "canceled": _save_in(tmp_path, "run-r2", "c1", reason="parked", saved_at=_at(1), status=status),
        }

    return seed


def _filtered_by(status: str) -> Callable[[Path], dict[str, Checkpoint]]:
    def seed(tmp_path: Path) -> dict[str, Checkpoint]:
        return {
            "older": _save_in(tmp_path, "run-r3", "c3", reason="turn", saved_at=_at(0), status="stopped"),
            "canceled": _save_in(tmp_path, "run-r4", "c3", reason="parked", saved_at=_at(1), status=status),
            "integrate": _save_in(
                tmp_path, "run-r5", "c3", reason="turn", workflow="integrate", saved_at=_at(2), status="stopped"
            ),
        }

    return seed


def _unrecorded(tmp_path: Path) -> dict[str, Checkpoint]:
    return {"unrecorded": _save_in(tmp_path, "run-r7", "c4", reason="parked", saved_at=_at(0))}


def _both_spellings_closing(tmp_path: Path) -> dict[str, Checkpoint]:
    return {
        "live": _save_in(tmp_path, "run-r1", "c1", reason="parked", saved_at=_at(0), status="stopped"),
        "legacy": _save_in(tmp_path, "run-r2", "c1", reason="parked", saved_at=_at(1), status="cancelled"),
        "canceled": _save_in(tmp_path, "run-r3", "c1", reason="parked", saved_at=_at(2), status="canceled"),
    }


def _both_spellings_filtering(tmp_path: Path) -> dict[str, Checkpoint]:
    return {
        "older": _save_in(tmp_path, "run-r4", "c3", reason="turn", saved_at=_at(0), status="stopped"),
        "legacy": _save_in(tmp_path, "run-r5", "c3", reason="parked", saved_at=_at(1), status="cancelled"),
        "canceled": _save_in(tmp_path, "run-r6", "c3", reason="parked", saved_at=_at(2), status="canceled"),
        "integrate": _save_in(tmp_path, "run-r7", "c3", reason="turn", workflow="integrate", saved_at=_at(3), status="stopped"),
    }


def _only_in_a_run_of(status: str) -> Callable[[Path], dict[str, Checkpoint]]:
    def seed(tmp_path: Path) -> dict[str, Checkpoint]:
        return {"parked": _save_in(tmp_path, "run-r1", "c1", reason="parked", saved_at=_at(0), status=status)}

    return seed


def _newest_in_a_run_of(status: str) -> Callable[[Path], dict[str, Checkpoint]]:
    def seed(tmp_path: Path) -> dict[str, Checkpoint]:
        return {
            "turn": _save_in(tmp_path, "run-r1", "c1", reason="turn", saved_at=_at(0), status="stopped"),
            "parked": _save_in(tmp_path, "run-r2", "c1", reason="parked", saved_at=_at(1), status=status),
        }

    return seed


@pytest.mark.parametrize("seed, card_id, found", [
    pytest.param(_cancelled_and_unrelated, "c1", None, id="a-canceled-runs-row-closes-the-card"),
    pytest.param(_cancelled_and_unrelated, "c2", "unrelated", id="an-unrelated-card-is-found"),
    pytest.param(_filtered_by("cancelled"), "c3", "older", id="a-canceled-runs-row-is-skipped-when-not-newest"),
    pytest.param(_closed_by("canceled"), "c1", None, id="closes-in-either-spelling-canceled"),
    pytest.param(_closed_by("cancelled"), "c1", None, id="closes-in-either-spelling-cancelled"),
    pytest.param(_filtered_by("canceled"), "c3", "older", id="filters-in-either-spelling-canceled"),
    pytest.param(_filtered_by("cancelled"), "c3", "older", id="filters-in-either-spelling-cancelled"),
    pytest.param(_unrecorded, "c4", "unrecorded", id="a-run-with-no-runs-row-is-not-canceled"),
    pytest.param(_both_spellings_closing, "c1", None, id="both-spellings-present-closes"),
    pytest.param(_both_spellings_filtering, "c3", "older", id="both-spellings-present-filters"),
    pytest.param(_only_in_a_run_of("Canceled"), "c1", "parked", id="a-near-miss-status-is-not-canceled-capitalised"),
    pytest.param(_only_in_a_run_of("CANCELLED"), "c1", "parked", id="a-near-miss-status-is-not-canceled-upper-case"),
    pytest.param(_only_in_a_run_of(" canceled"), "c1", "parked", id="a-near-miss-status-is-not-canceled-leading-space"),
    pytest.param(_only_in_a_run_of("canceled "), "c1", "parked", id="a-near-miss-status-is-not-canceled-trailing-space"),
    pytest.param(_newest_in_a_run_of("stopped"), "c1", "parked", id="any-other-status-is-open-stopped"),
    pytest.param(_newest_in_a_run_of("started"), "c1", "parked", id="any-other-status-is-open-started"),
    pytest.param(_newest_in_a_run_of("failed"), "c1", "parked", id="any-other-status-is-open-failed"),
    pytest.param(_newest_in_a_run_of("escalated"), "c1", "parked", id="any-other-status-is-open-escalated"),
    pytest.param(_newest_in_a_run_of("done"), "c1", "parked", id="any-other-status-is-open-done"),
    pytest.param(_newest_in_a_run_of("pending"), "c1", "parked", id="any-other-status-is-open-pending"),
])
def test_latest_open_checkpoint_and_canceled_runs(tmp_path, seed, card_id, found):
    seeded = seed(tmp_path)
    store = _store(tmp_path, "run-r9")
    try:
        answer = store.latest_open_checkpoint(card_id, "task")
    finally:
        store.close()

    assert answer == seeded.get(found)


def test_checkpoint_cards_lists_the_named_runs_distinct_pairs_in_order(tmp_path):
    store = _store(tmp_path)
    try:
        _save(store, "card-b", saved_at=_at(0))
        _save(store, "card-a", saved_at=_at(1))
        _save(store, "card-a", reason="parked", saved_at=_at(2))
        _save(store, "card-a", reason="done", saved_at=_at(3))
        _save(store, "card-a", workflow="integrate", saved_at=_at(4))
    finally:
        store.close()

    other = _store(tmp_path, RUN_B)
    try:
        _save(other, "card-c", saved_at=_at(5))
        _save(other, "card-a", reason="parked", workflow="bases", saved_at=_at(6))
        before = _count(tmp_path, "checkpoints")
        found = (other.checkpoint_cards(RUN_A), other.checkpoint_cards(RUN_B), other.checkpoint_cards("run-never-saved"))
        after = _count(tmp_path, "checkpoints")
    finally:
        other.close()

    assert found == (
        [("card-a", "integrate"), ("card-a", "task"), ("card-b", "task")],
        [("card-a", "bases"), ("card-c", "task")],
        [],
    )
    assert before == after == 7


@pytest.mark.parametrize("floor", [
    pytest.param(FLOOR, id="floored"),
    pytest.param(None, id="floorless"),
])
def test_every_reader_returns_the_saved_floor_or_none(tmp_path, floor):
    store = _store(tmp_path)
    try:
        saved = _save(store, floor=floor)
        reads = [
            store.latest_checkpoint("card-a"),
            store.latest_turn_checkpoint("card-a"),
            store.latest_open_checkpoint("card-a", "task"),
        ]
    finally:
        store.close()

    assert reads == [saved] * 3
    assert [read.floor for read in reads] == [floor] * 3


def test_floored_and_floorless_rows_of_one_card_read_back_per_seq(tmp_path):
    other_floor = TurnFloor(phase="review", loop=0, source_run=RUN_A, floor=0)
    store = _store(tmp_path)
    try:
        _save(store, floor=FLOOR, saved_at=_at(0))
        first = store.latest_checkpoint("card-a").floor
        plain = _save(store, saved_at=_at(1))
        second = store.latest_checkpoint("card-a").floor
        parked = _save(store, reason="parked", floor=other_floor, saved_at=_at(2))
        reads = (
            store.latest_checkpoint("card-a"),
            store.latest_turn_checkpoint("card-a"),
            store.latest_open_checkpoint("card-a", "task"),
        )
    finally:
        store.close()

    assert (first, second) == (FLOOR, None)
    assert reads == (parked, plain, parked)
    assert tuple(read.floor for read in reads) == (other_floor, None, other_floor)


def test_a_floor_never_attaches_to_another_runs_or_cards_row(tmp_path):
    old = _store(tmp_path, RUN_B)
    try:
        old_saved = _save(old, "card-a", floor=FLOOR, saved_at=_at(0))
    finally:
        old.close()

    store = _store(tmp_path)
    try:
        floored_b = _save(store, "card-b", floor=FLOOR, saved_at=_at(0))
        own = _save(store, "card-a", saved_at=_at(1))
        reads = (
            store.latest_checkpoint("card-a"),
            store.latest_turn_checkpoint("card-a"),
            store.latest_open_checkpoint("card-a", "task"),
        )
        b = store.latest_checkpoint("card-b")
    finally:
        store.close()

    assert (own.seq, old_saved.seq, floored_b.seq) == (0, 0, 0)
    assert reads == (own, own, own)
    assert [read.floor for read in reads] == [None] * 3
    assert (b, b.floor) == (floored_b, FLOOR)


def test_a_busy_re_run_of_save_checkpoint_writes_one_row(tmp_path):
    pauses: list[float] = []
    calls: list[int] = []
    store = _store(tmp_path, retry=_retry(pauses), checkpoints=lambda client: _BusyAfterInsertCheckpoint(client, calls))
    try:
        saved = _save(store, floor=FLOOR)
    finally:
        store.close()

    assert (saved.seq, saved.floor) == (0, FLOOR)
    assert (len(calls), len(pauses)) == (2, 1)
    assert (_count(tmp_path, "checkpoints"), _count(tmp_path, "checkpoint_floors")) == (1, 1)


def test_concurrent_saves_of_one_card_number_without_gaps(tmp_path):
    store = _store(tmp_path)
    start = threading.Barrier(4)
    seqs: list[int] = []

    def save_five(worker: int) -> None:
        start.wait(TIMEOUT)
        for i in range(5):
            seqs.append(_save(store, saved_at=_at(worker * 5 + i)).seq)

    try:
        callers = [_Caller(save_five, worker) for worker in range(4)]
        _wait_all(callers)
    finally:
        store.close()

    assert [caller.error for caller in callers] == [None] * 4
    assert sorted(seqs) == list(range(20))
    assert _count(tmp_path, "checkpoints") == 20


def _enqueue(
    store: DbRunStore,
    key: str,
    *,
    card_id: str = "card-a",
    run_id: str = RUN_A,
    body: str = "body",
    now: datetime | None = None,
) -> bool:
    return store.enqueue_comment(run_id=run_id, card_id=card_id, key=key, body=body, now=_at(0) if now is None else now)


def _comment(tmp_path: Path, key: str, project_id: int | None = None) -> dict[str, Any] | None:
    def query(connection: sqlite3.Connection) -> dict[str, Any] | None:
        row = connection.execute(
            "SELECT * FROM board_comments WHERE key = ? AND (? IS NULL OR project_id = ?)", (key, project_id, project_id)
        ).fetchone()
        return None if row is None else dict(row)

    return _observe(tmp_path, query)


def _keys(comments: list[CommentRow]) -> list[str]:
    return [comment.key for comment in comments]


def test_enqueue_comment_inserts_once_and_never_overwrites(tmp_path):
    body = "## Done\n\nmerged `m12/x` — é\n"
    store = _store(tmp_path)
    try:
        first = _enqueue(store, "k1", body=body, now=_at(1))
        again = _enqueue(store, "k1", run_id=RUN_B, card_id="card-b", body="other", now=_at(2))
        project_id = store.project_id
    finally:
        store.close()

    assert (first, again) == (True, False)
    assert _count(tmp_path, "board_comments") == 1
    assert _comment(tmp_path, "k1") == {
        "project_id": project_id,
        "run_id": RUN_A,
        "card_id": "card-a",
        "key": "k1",
        "body": body,
        "state": "pending",
        "comment_id": None,
        "failed_attempts": 0,
        "created_at": _at(1).isoformat(),
        "posted_at": None,
    }
    assert _count(tmp_path, "events") == 0
    assert not StoreLayout(tmp_path / "data").journal_path(RUN_A).exists()


@pytest.mark.parametrize("body, refuse, allow", [
    pytest.param(cast(str, None), lambda tmp_path: None, lambda tmp_path: None, id="no-body"),
    pytest.param(
        "body",
        lambda tmp_path: _refuse(tmp_path, "board_comments"),
        lambda tmp_path: _allow(tmp_path, "board_comments"),
        id="refused-by-trigger",
    ),
])
def test_a_refused_enqueue_writes_nothing_and_the_key_enqueues_later(tmp_path, body, refuse, allow):
    store = _store(tmp_path)
    try:
        refuse(tmp_path)
        with pytest.raises(sqlite3.IntegrityError):
            _enqueue(store, "k1", body=body)
        row = _comment(tmp_path, "k1")
        served = store.submit(lambda connection: "served", operation="probe")
        allow(tmp_path)
        again = _enqueue(store, "k1")
    finally:
        store.close()

    assert (row, served, again) == (None, "served", True)


def test_pending_comments_filters_by_run_and_cards_oldest_first(tmp_path):
    store = _store(tmp_path)
    try:
        _enqueue(store, "k1", card_id="card-a", run_id=RUN_A, body="one", now=_at(2))
        _enqueue(store, "k2", card_id="card-b", run_id=RUN_A, body="two", now=_at(1))
        _enqueue(store, "k3", card_id="card-a", run_id=RUN_B, body="three", now=_at(0))
        every = store.pending_comments()
        found = [
            _keys(store.pending_comments(run_id=RUN_A)),
            _keys(store.pending_comments(card_ids=["card-a"])),
            _keys(store.pending_comments(run_id=RUN_A, card_ids=["card-a"])),
            _keys(store.pending_comments(card_ids=[])),
            _keys(store.pending_comments(card_ids=iter(["card-b"]))),
            _keys(store.pending_comments(run_id=RUN_B, card_ids=("card-never",))),
        ]
    finally:
        store.close()

    assert _keys(every) == ["k3", "k2", "k1"]
    assert every[0] == CommentRow(
        run_id=RUN_B, card_id="card-a", key="k3", body="three", state="pending", comment_id=None, failed_attempts=0
    )
    assert found == [["k2", "k1"], ["k3", "k1"], ["k1"], [], ["k2"], []]
    with pytest.raises(FrozenInstanceError):
        every[0].state = "posted"


def test_pending_comments_breaks_a_created_at_tie_by_insertion_order(tmp_path):
    store = _store(tmp_path)
    try:
        _enqueue(store, "k-b", now=_at(5))
        _enqueue(store, "k-a", now=_at(5))
        _enqueue(store, "k-c", now=_at(5))
        found = _keys(store.pending_comments(run_id=RUN_A))
    finally:
        store.close()

    assert found == ["k-b", "k-a", "k-c"]


def test_mark_comment_posted_moves_the_row_out_of_pending(tmp_path):
    store = _store(tmp_path)
    try:
        _enqueue(store, "k1", now=_at(0))
        _enqueue(store, "k2", now=_at(1))
        marked = store.mark_comment_posted("k1", "c-101", _at(3))
        pending = _keys(store.pending_comments())
    finally:
        store.close()

    row = _comment(tmp_path, "k1")
    assert marked is None
    assert (row["state"], row["comment_id"], row["posted_at"]) == ("posted", "c-101", _at(3).isoformat())
    assert pending == ["k2"]


def test_record_comment_failure_abandons_the_row_on_the_third_failure(tmp_path):
    counts: list[int] = []
    states: list[str] = []
    store = _store(tmp_path)
    try:
        _enqueue(store, "k1")
        for _ in range(COMMENT_ATTEMPTS):
            counts.append(store.record_comment_failure("k1"))
            states.append(_comment(tmp_path, "k1")["state"])
        pending = store.pending_comments()
    finally:
        store.close()

    assert COMMENT_ATTEMPTS == 3
    assert counts == [1, 2, 3]
    assert states == ["pending", "pending", "abandoned"]
    assert pending == []


def test_an_unknown_comment_key_is_left_alone(tmp_path):
    store = _store(tmp_path)
    try:
        marked = store.mark_comment_posted("k-never", "c-1", _at(0))
        failures = store.record_comment_failure("k-never")
    finally:
        store.close()

    assert (marked, failures, _count(tmp_path, "board_comments")) == (None, 0, 0)


def test_a_replayed_enqueue_never_revives_a_posted_or_abandoned_comment(tmp_path):
    store = _store(tmp_path)
    try:
        _enqueue(store, "k-posted", body="first")
        store.mark_comment_posted("k-posted", "c-101", _at(1))
        _enqueue(store, "k-gone", body="first")
        for _ in range(COMMENT_ATTEMPTS):
            store.record_comment_failure("k-gone")
        replays = [
            _enqueue(store, "k-posted", body="again", now=_at(5)),
            _enqueue(store, "k-gone", body="again", now=_at(5)),
        ]
        pending = store.pending_comments()
    finally:
        store.close()

    posted, gone = _comment(tmp_path, "k-posted"), _comment(tmp_path, "k-gone")
    assert replays == [False, False]
    assert (posted["state"], posted["body"], posted["comment_id"]) == ("posted", "first", "c-101")
    assert (gone["state"], gone["body"], gone["failed_attempts"]) == ("abandoned", "first", COMMENT_ATTEMPTS)
    assert pending == []


def test_a_failure_on_a_posted_comment_never_abandons_it(tmp_path):
    store = _store(tmp_path)
    try:
        _enqueue(store, "k1")
        store.mark_comment_posted("k1", "c-101", _at(1))
        counts = [store.record_comment_failure("k1") for _ in range(COMMENT_ATTEMPTS)]
    finally:
        store.close()

    row = _comment(tmp_path, "k1")
    assert counts == [1, 2, 3]
    assert (row["state"], row["comment_id"]) == ("posted", "c-101")


def test_comment_writes_touch_only_this_stores_project(tmp_path):
    other_repo = tmp_path / "other-repo"
    other_repo.mkdir()
    first = _store(tmp_path)
    second = _open(tmp_path, other_repo, RUN_B)
    try:
        enqueued = [_enqueue(first, "k1"), _enqueue(second, "k1", run_id=RUN_B)]
        first.mark_comment_posted("k1", "c-101", _at(1))
        failures = first.record_comment_failure("k1")
        pending = first.pending_comments()
        ids = (first.project_id, second.project_id)
    finally:
        first.close()
        second.close()

    mine, theirs = _comment(tmp_path, "k1", ids[0]), _comment(tmp_path, "k1", ids[1])
    assert ids[0] != ids[1]
    assert (enqueued, failures) == ([True, True], 1)
    assert (mine["state"], mine["comment_id"], mine["failed_attempts"]) == ("posted", "c-101", 1)
    assert (theirs["state"], theirs["comment_id"], theirs["failed_attempts"]) == ("pending", None, 0)
    assert pending == [CommentRow(RUN_B, "card-a", "k1", "body", "pending", None, 0)]


def _state(tmp_path: Path, key: str) -> tuple | None:
    row = _comment(tmp_path, key)
    return None if row is None else (row["state"], row["comment_id"], row["failed_attempts"], row["posted_at"])


def _insert_checkpoint_and_comment(connection: sqlite3.Connection, project_id: int) -> None:
    connection.execute(
        "INSERT INTO checkpoints (project_id, run_id, card_id, seq, workflow, digest, reason, agent, saved_at)"
        " VALUES (?, ?, 'card-a', 0, 'task', 'sha256:aaa', 'turn', '{}', ?)",
        (project_id, RUN_A, NOW.isoformat()),
    )
    connection.execute(
        "INSERT INTO board_comments (project_id, run_id, card_id, key, body, state, failed_attempts, created_at)"
        " VALUES (?, ?, 'card-a', 'k1', 'body', 'pending', 0, ?)",
        (project_id, RUN_A, NOW.isoformat()),
    )


def _reads(store: DbRunStore) -> tuple[Checkpoint | None, list[str]]:
    return store.latest_checkpoint("card-a"), _keys(store.pending_comments())


@pytest.mark.parametrize("prepare, write, comment", [
    pytest.param(lambda store: None, lambda store: _save(store), None, id="save_checkpoint"),
    pytest.param(lambda store: None, lambda store: _save(store, floor=FLOOR), None, id="save_checkpoint-with-floor"),
    pytest.param(lambda store: None, lambda store: _enqueue(store, "k1"), None, id="enqueue_comment"),
    pytest.param(
        lambda store: _enqueue(store, "k1"),
        lambda store: store.mark_comment_posted("k1", "c-101", _at(2)),
        ("pending", None, 0, None),
        id="mark_comment_posted",
    ),
    pytest.param(
        lambda store: _enqueue(store, "k1"),
        lambda store: store.record_comment_failure("k1"),
        ("pending", None, 0, None),
        id="record_comment_failure",
    ),
])
def test_every_checkpoint_and_comment_write_of_a_store_that_lost_its_lease_raises_and_writes_nothing(
    tmp_path, prepare, write, comment
):
    store = _store(tmp_path)
    try:
        _seed_lease(tmp_path, "t1", store.project_id)
        store.bind_lease("t1")
        prepare(store)
        _steal(tmp_path, "t2")
        with pytest.raises(LeaseLostError) as caught:
            write(store)
    finally:
        store.close()

    assert (caught.value.run_id, caught.value.holder.token) == (RUN_A, "t2")
    assert (_count(tmp_path, "checkpoints"), _count(tmp_path, "checkpoint_floors"), _state(tmp_path, "k1")) == (0, 0, comment)


def test_a_refused_floor_under_a_held_lease_keeps_the_lease(tmp_path):
    store = _store(tmp_path)
    try:
        _seed_lease(tmp_path, "t1", store.project_id)
        store.bind_lease("t1")
        with pytest.raises(sqlite3.IntegrityError):
            _save(store, floor=replace(FLOOR, floor=-1))
        counts = (_count(tmp_path, "checkpoints"), _count(tmp_path, "checkpoint_floors"))
        token = _observe(
            tmp_path, lambda connection: connection.execute("SELECT token FROM run_leases WHERE run_id = ?", (RUN_A,)).fetchone()[0]
        )
        saved = _save(store, floor=FLOOR)
    finally:
        store.close()

    assert (counts, token) == ((0, 0), "t1")
    assert (saved.seq, saved.floor) == (0, FLOOR)
    assert _count(tmp_path, "checkpoint_floors") == 1


def test_a_read_method_does_not_wait_for_a_running_write(tmp_path):
    inserted, release = threading.Event(), threading.Event()
    store = _store(tmp_path)

    def held_open(connection: sqlite3.Connection) -> None:
        _insert_checkpoint_and_comment(connection, store.project_id)
        inserted.set()
        assert release.wait(TIMEOUT)

    try:
        writing = _Caller(store.submit, held_open, operation="held_open")
        assert inserted.wait(TIMEOUT)
        during = _Caller(_reads, store).wait()
        release.set()
        writing.wait()
        latest, after = _reads(store)
    finally:
        release.set()
        store.close()

    assert (during.value, during.error) == ((None, []), None)
    assert writing.error is None
    assert (latest.seq, after) == (0, ["k1"])


def test_a_read_method_inside_a_job_sees_only_committed_rows(tmp_path):
    store = _store(tmp_path)

    def insert_then_read(connection: sqlite3.Connection) -> tuple[Checkpoint | None, list[str]]:
        _insert_checkpoint_and_comment(connection, store.project_id)
        return _reads(store)

    try:
        inside = _Caller(store.submit, insert_then_read, operation="insert_then_read").wait()
        latest, after = _reads(store)
    finally:
        store.close()

    assert (inside.value, inside.error) == ((None, []), None)
    assert (latest.seq, after) == (0, ["k1"])


@pytest.mark.parametrize("read, answer", [
    pytest.param(lambda store: store.latest_checkpoint("card-a"), None, id="latest_checkpoint"),
    pytest.param(lambda store: store.latest_turn_checkpoint("card-a"), None, id="latest_turn_checkpoint"),
    pytest.param(lambda store: store.latest_open_checkpoint("card-a", "task"), None, id="latest_open_checkpoint"),
    pytest.param(lambda store: store.checkpoint_cards(RUN_A), [], id="checkpoint_cards"),
    pytest.param(lambda store: store.pending_comments(), [], id="pending_comments"),
    pytest.param(lambda store: store.pending_controls("t1"), [], id="pending_controls"),
    pytest.param(lambda store: store.load_run(RUN_A), None, id="load_run"),
])
def test_the_read_methods_do_not_use_the_writer(tmp_path, read, answer):
    store = _store(tmp_path)
    try:
        with _Gate(store):
            call = _Caller(read, store).wait()
    finally:
        store.close()

    assert (call.value, call.error) == (answer, None)


def test_a_store_that_only_read_starts_no_writer(tmp_path):
    store = _store(tmp_path)
    try:
        answers = (
            store.latest_checkpoint("card-a"),
            store.latest_turn_checkpoint("card-a"),
            store.latest_open_checkpoint("card-a", "task"),
            store.checkpoint_cards(RUN_A),
            store.pending_comments(),
            store.load_run(RUN_A),
        )
        writers = _writer_threads(RUN_A)
    finally:
        store.close()

    assert answers == (None, None, None, [], [], None)
    assert writers == []


@pytest.mark.parametrize("call", [
    pytest.param(lambda store: _save(store), id="save_checkpoint"),
    pytest.param(lambda store: _enqueue(store, "k1"), id="enqueue_comment"),
    pytest.param(lambda store: store.mark_comment_posted("k1", "c-101", _at(1)), id="mark_comment_posted"),
    pytest.param(lambda store: store.record_comment_failure("k1"), id="record_comment_failure"),
    pytest.param(lambda store: store.latest_checkpoint("card-a"), id="latest_checkpoint"),
    pytest.param(lambda store: store.latest_turn_checkpoint("card-a"), id="latest_turn_checkpoint"),
    pytest.param(lambda store: store.latest_open_checkpoint("card-a", "task"), id="latest_open_checkpoint"),
    pytest.param(lambda store: store.checkpoint_cards(RUN_A), id="checkpoint_cards"),
    pytest.param(lambda store: store.pending_comments(), id="pending_comments"),
    pytest.param(lambda store: store.pending_comments(card_ids=[]), id="pending_comments-no-cards"),
    pytest.param(lambda store: _take(store), id="take_lease"),
    pytest.param(lambda store: store.release_claims("t1"), id="release_claims"),
    pytest.param(
        lambda store: store.replace_claims("t1", now=NOW, is_live=lambda row: True, claims=[]), id="replace_claims"
    ),
    pytest.param(lambda store: store.beat("t1", NOW), id="beat"),
    pytest.param(lambda store: store.close_window("t1"), id="close_window"),
    pytest.param(lambda store: store.release_lease("t1"), id="release_lease"),
    pytest.param(lambda store: store.adopt_lease("t1"), id="adopt_lease"),
    pytest.param(lambda store: store.set_lease_holder("t1", pid=2, host="h2"), id="set_lease_holder"),
    pytest.param(lambda store: store.pending_controls("t1"), id="pending_controls"),
    pytest.param(lambda store: store.mark_control_handled(0, NOW), id="mark_control_handled"),
    pytest.param(lambda store: store.load_run(RUN_A), id="load_run"),
    pytest.param(lambda store: store.replay_events(RUN_A), id="replay_events"),
    pytest.param(lambda store: store.rebuild_from_events(RUN_A), id="rebuild_from_events"),
])
def test_a_checkpoint_or_comment_call_after_close_raises_programming_error(tmp_path, call):
    store = _store(tmp_path)
    store.close()

    with pytest.raises(sqlite3.ProgrammingError) as caught:
        call(store)

    assert str(caught.value) == "Cannot operate on a closed database."
    assert _writer_threads(RUN_A) == []
    assert (_count(tmp_path, "checkpoints"), _count(tmp_path, "board_comments")) == (0, 0)


@pytest.mark.parametrize("name, write", [
    pytest.param("save_checkpoint", lambda store: _save(store), id="save_checkpoint"),
    pytest.param("enqueue_comment", lambda store: _enqueue(store, "k1"), id="enqueue_comment"),
    pytest.param("mark_comment_posted", lambda store: store.mark_comment_posted("k1", "c-101", _at(1)), id="mark_comment_posted"),
    pytest.param("record_comment_failure", lambda store: store.record_comment_failure("k1"), id="record_comment_failure"),
    pytest.param("take_lease", lambda store: _take(store), id="take_lease"),
    pytest.param("release_claims", lambda store: store.release_claims("t1"), id="release_claims"),
    pytest.param(
        "replace_claims",
        lambda store: store.replace_claims("t1", now=NOW, is_live=lambda row: True, claims=[]),
        id="replace_claims",
    ),
    pytest.param("beat", lambda store: store.beat("t1", NOW), id="beat"),
    pytest.param("close_window", lambda store: store.close_window("t1"), id="close_window"),
    pytest.param("release_lease", lambda store: store.release_lease("t1"), id="release_lease"),
    pytest.param("adopt_lease", lambda store: store.adopt_lease("t1"), id="adopt_lease"),
    pytest.param("set_lease_holder", lambda store: store.set_lease_holder("t1", pid=2, host="h2"), id="set_lease_holder"),
    pytest.param("mark_control_handled", lambda store: store.mark_control_handled(0, NOW), id="mark_control_handled"),
    pytest.param("rebuild_from_events", lambda store: store.rebuild_from_events(RUN_A), id="rebuild_from_events"),
])
def test_a_checkpoint_or_comment_write_from_inside_a_job_raises_instead_of_deadlocking(tmp_path, name, write):
    store = _store(tmp_path)
    try:
        call = _Caller(store.submit, lambda connection: write(store), operation="outer").wait()
    finally:
        store.close()

    assert isinstance(call.error, RuntimeError)
    assert str(call.error).startswith(f"{name}: ")


def test_the_store_readers_answer_as_the_adapters(tmp_path):
    other = _store(tmp_path, RUN_B)
    try:
        _save(other, "card-b", reason="done", saved_at=_at(1))
    finally:
        other.close()

    store = _store(tmp_path)
    try:
        _save(store, "card-a", reason="turn", saved_at=_at(0))
        _save(store, "card-a", reason="escalated", saved_at=_at(1))
        _enqueue(store, "k1", now=_at(0))
        _enqueue(store, "k2", run_id=RUN_B, card_id="card-b", now=_at(0))
        _enqueue(store, "k3", now=_at(-1))
        _enqueue(store, "k4", now=_at(-2))
        store.mark_comment_posted("k4", "c-4", _at(0))
        ours = (
            store.latest_checkpoint("card-a"),
            store.latest_turn_checkpoint("card-a"),
            store.latest_open_checkpoint("card-a", "task"),
            store.latest_open_checkpoint("card-a", "other"),
            store.latest_open_checkpoint("card-b", "task"),
            store.checkpoint_cards(RUN_B),
            store.pending_comments(),
            store.pending_comments(run_id=RUN_A),
            store.pending_comments(card_ids=["card-b"]),
            store.pending_comments(run_id=RUN_A, card_ids=["card-b"]),
            store.pending_comments(card_ids=[]),
        )
    finally:
        store.close()

    observer = _parts(tmp_path)[0]
    try:
        checkpoints, outbox = DbCheckpoints(observer), DbOutbox(observer)
        theirs = (
            checkpoints.latest_checkpoint(RUN_A, "card-a"),
            checkpoints.latest_turn_checkpoint(RUN_A, "card-a"),
            checkpoints.latest_open_checkpoint("card-a", "task"),
            checkpoints.latest_open_checkpoint("card-a", "other"),
            checkpoints.latest_open_checkpoint("card-b", "task"),
            checkpoints.checkpoint_cards(RUN_B),
            outbox.pending_comments(),
            outbox.pending_comments(run_id=RUN_A),
            outbox.pending_comments(card_ids=["card-b"]),
            outbox.pending_comments(run_id=RUN_A, card_ids=["card-b"]),
            outbox.pending_comments(card_ids=[]),
        )
    finally:
        observer.close()

    assert ours == theirs
    assert (ours[0].reason, ours[1].reason, ours[3], ours[4]) == ("escalated", "turn", None, None)
    assert (ours[5], _keys(ours[6]), _keys(ours[8])) == ([("card-b", "task")], ["k3", "k1", "k2"], ["k2"])


_NO_COORDINATES = (None, None, None, None)


def _take(
    store: DbRunStore,
    token: str = "t1",
    *,
    pid: int = 1,
    host: str = "h",
    now: datetime = NOW,
    live: bool = True,
    claims: Iterable[str] = (),
) -> LeaseTake:
    return store.take_lease(token=token, pid=pid, host=host, now=now, is_live=lambda row: live, claims=claims)


def _leases[T](tmp_path: Path, read: Callable[[DbLeases], T]) -> T:
    observer = _parts(tmp_path)[0]
    try:
        return read(DbLeases(observer))
    finally:
        observer.close()


def _lease(tmp_path: Path, run_id: str = RUN_A) -> LeaseRow | None:
    return _leases(tmp_path, lambda leases: leases.read_lease(run_id))


def _claims(tmp_path: Path) -> list[tuple[str, str]]:
    return _observe(
        tmp_path, lambda connection: [tuple(row) for row in connection.execute("SELECT key, run_id FROM run_claims ORDER BY key")]
    )


def _plant_holder(tmp_path: Path, *, token: str = "t0", pid: int = 7, host: str = "other-box") -> None:
    def plant(connection: sqlite3.Connection) -> None:
        project_id = connection.execute("SELECT MIN(id) FROM projects").fetchone()[0]
        connection.execute(
            "INSERT INTO run_leases (project_id, run_id, token, pid, host, acquired_at, heartbeat_at, accepting)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, 1)",
            (project_id, RUN_A, token, pid, host, NOW.isoformat(), NOW.isoformat()),
        )
        connection.commit()

    _observe(tmp_path, plant)


class _FailingEvents(DbEvents):
    """`DbEvents` whose insert of an event of `kind` raises `error`; every other kind is inserted."""

    def __init__(self, store: SqliteClient, kind: str, error: BaseException) -> None:
        super().__init__(store)
        self._kind = kind
        self._error = error

    def insert(self, **fields: Any) -> EventRow:
        if fields["kind"] == self._kind:
            raise self._error
        return super().insert(**fields)


class _RecordingLeases(DbLeases):
    """`DbLeases` that keeps every exception its `take_lease` raised, then raises it."""

    def __init__(self, store: SqliteClient) -> None:
        super().__init__(store)
        self.raised: list[BaseException] = []

    def take_lease(self, run_id: str, **fields: Any) -> LeaseTake:
        try:
            return super().take_lease(run_id, **fields)
        except BaseException as error:
            self.raised.append(error)
            raise


def _recording(made: list[_RecordingLeases]) -> Callable[[SqliteClient], DbLeases]:
    def build(client: SqliteClient) -> DbLeases:
        leases = _RecordingLeases(client)
        made.append(leases)
        return leases

    return build


def test_a_first_take_lease_writes_one_lease_acquired_event(tmp_path):
    ticks = _Ticks()
    store = _store(tmp_path, clock=ticks)
    try:
        taken = _take(store, claims=["card:b", "card:a"])
        project_id = store.project_id
    finally:
        store.close()

    (event,) = _events(tmp_path)
    assert taken.displaced is None
    assert (event.kind, event.source, event.project_id, event.schema, event.run_seq) == ("lease_acquired", "live", project_id, 1, 1)
    assert (event.story_id, event.card_id, event.phase, event.attempt) == _NO_COORDINATES
    assert event.payload == {"token": "t1", "pid": 1, "host": "h", "claims": ["card:b", "card:a"]}
    assert event.ts == JournalLine.ts_text(ticks.readings[0])
    assert ticks.threads == [f"unlit-store-writer-{RUN_A}"]


def test_a_take_lease_with_no_claims_records_an_empty_claims_list(tmp_path):
    store = _store(tmp_path)
    try:
        _take(store)
    finally:
        store.close()

    (event,) = _events(tmp_path)
    assert event.payload["claims"] == []


def test_a_take_over_a_dead_holder_writes_lease_taken_over_naming_it(tmp_path):
    store = _store(tmp_path)
    try:
        _plant_holder(tmp_path)
        taken = _take(store, now=_at(1), live=False, claims=["card:a"])
    finally:
        store.close()

    (event,) = _events(tmp_path)
    assert taken.displaced is not None and taken.displaced.token == "t0"
    assert (event.kind, event.run_seq) == ("lease_taken_over", 1)
    assert (event.story_id, event.card_id, event.phase, event.attempt) == _NO_COORDINATES
    assert event.payload == {
        "token": "t1",
        "pid": 1,
        "host": "h",
        "displaced": {"pid": 7, "host": "other-box", "heartbeat_at": NOW.isoformat()},
    }


def test_a_re_take_under_the_same_token_writes_lease_taken_over(tmp_path):
    store = _store(tmp_path)
    try:
        _take(store)
        taken = _take(store, pid=2, host="h2", now=_at(1))
    finally:
        store.close()

    events = _events(tmp_path)
    assert taken.displaced is not None and taken.displaced.token == "t1"
    assert [(event.kind, event.run_seq) for event in events] == [("lease_acquired", 1), ("lease_taken_over", 2)]
    assert events[1].payload == {
        "token": "t1",
        "pid": 2,
        "host": "h2",
        "displaced": {"pid": 1, "host": "h", "heartbeat_at": NOW.isoformat()},
    }


def test_a_failed_lease_event_rolls_the_take_back_and_leaves_the_store_unbound(tmp_path):
    store = _store(
        tmp_path,
        events=lambda client: _FailingEvents(client, "lease_acquired", sqlite3.OperationalError("disk I/O error")),
    )
    try:
        with pytest.raises(sqlite3.OperationalError, match="disk I/O error"):
            _take(store, claims=["card:a"])
        state = (_lease(tmp_path), _claims(tmp_path), _events(tmp_path))
        line = store.record_run(_run(tmp_path / "repo"))
    finally:
        store.close()

    assert state == (None, [], [])
    assert line.seq == 1


def test_a_busy_re_run_of_take_lease_commits_one_event_and_every_claim(tmp_path):
    pauses: list[float] = []
    calls: list[int] = []
    store = _store(tmp_path, retry=_retry(pauses), events=lambda client: _BusyAfterInsert(client, calls))
    try:
        _take(store, claims=(key for key in ["card:a", "card:b"]))
    finally:
        store.close()

    events = _events(tmp_path)
    assert (len(calls), len(pauses)) == (2, 1)
    assert [(event.kind, event.run_seq) for event in events] == [("lease_acquired", 1)]
    assert events[0].payload["claims"] == ["card:a", "card:b"]
    assert _claims(tmp_path) == [("card:a", RUN_A), ("card:b", RUN_A)]


def test_a_lease_event_takes_a_run_seq_but_is_no_node_line(tmp_path):
    store = _store(tmp_path)
    try:
        _take(store)
        line = store.record_run(_run(tmp_path / "repo"))
    finally:
        store.close()

    assert [(event.kind, event.run_seq) for event in _events(tmp_path)] == [("lease_acquired", 1), ("run_upsert", 2)]
    assert line.seq == 2
    assert _lines(tmp_path) == [line]


WARNING = {"code": "x", "text": "t"}


def _without_events(tmp_path: Path) -> dict[str, list[tuple]]:
    return {name: rows for name, rows in _tables(tmp_path).items() if name not in ("events", "sqlite_sequence")}


def test_a_notice_is_one_event_row_with_its_coordinates_and_no_node_row(tmp_path):
    ticks = _Ticks()
    store = _store(tmp_path, clock=ticks)
    try:
        store.record_run(_run(tmp_path / "repo"))
        before = (store.load_run(RUN_A), store.replay_events(RUN_A), _lines(tmp_path), _without_events(tmp_path))
        store.record_notice("warning", WARNING, story_id="s", card_id="c", phase="implement", attempt=2)
        after = (store.load_run(RUN_A), store.replay_events(RUN_A), _lines(tmp_path), _without_events(tmp_path))
    finally:
        store.close()

    events = _events(tmp_path)
    newest = events[-1]
    assert (newest.kind, newest.payload, newest.story_id, newest.card_id, newest.phase, newest.attempt) == (
        "warning", WARNING, "s", "c", "implement", 2,
    )
    assert (newest.source, newest.run_seq, len(events)) == ("live", 2, 2)
    assert [event.ts for event in events] == [JournalLine.ts_text(reading) for reading in ticks.readings]
    assert ticks.threads[-1] == f"unlit-store-writer-{RUN_A}"
    assert after == before
    assert not StoreLayout(tmp_path / "data").journal_path(RUN_A).exists()


def test_a_notice_in_a_held_run_with_no_node_is_numbered_after_the_lease_event(tmp_path):
    store = _store(tmp_path)
    try:
        _take(store)
        store.record_notice("step_cost", {})
    finally:
        store.close()

    events = _events(tmp_path)
    assert [(event.kind, event.run_seq) for event in events] == [("lease_acquired", 1), ("step_cost", 2)]
    assert (events[-1].payload, _lines(tmp_path)) == ({}, [])


@pytest.mark.parametrize("kind", [
    pytest.param("run_upsert", id="a-node-kind"),
    pytest.param("lease_acquired", id="a-lease-kind"),
    pytest.param("no_such_kind", id="an-unknown-kind"),
])
def test_a_kind_that_is_not_a_notice_is_refused(tmp_path, kind):
    store = _store(tmp_path)
    try:
        with pytest.raises(ValueError, match=f"^'{kind}' is not a notice kind"):
            store.record_notice(kind, {})
        writers = _writer_threads(RUN_A)
        line = store.record_run(_run(tmp_path / "repo"))
    finally:
        store.close()

    assert writers == []
    assert (line.seq, [event.kind for event in _events(tmp_path)]) == (1, ["run_upsert"])


def test_a_take_refused_by_a_live_lease_records_one_claim_conflict(tmp_path):
    made: list[_RecordingLeases] = []
    store = _store(tmp_path, leases=_recording(made))
    try:
        _plant_holder(tmp_path)
        with pytest.raises(LeaseHeldError) as caught:
            _take(store, claims=["card:a"])
        project_id = store.project_id
    finally:
        store.close()

    (event,) = _events(tmp_path)
    lease = _lease(tmp_path)
    assert len(made[0].raised) == 1 and caught.value is made[0].raised[0]
    assert lease is not None and (lease.token, lease.pid, lease.host) == ("t0", 7, "other-box")
    assert _claims(tmp_path) == []
    assert (event.kind, event.source, event.project_id, event.schema, event.run_seq) == ("claim_conflict", "live", project_id, 1, 1)
    assert (event.story_id, event.card_id, event.phase, event.attempt) == _NO_COORDINATES
    assert event.payload == {"key": None, "holder_run": RUN_A, "holder_pid": 7, "holder_host": "other-box"}


def test_a_take_refused_by_a_held_claim_records_its_key_and_holder(tmp_path):
    other, store = _store(tmp_path, RUN_B), _store(tmp_path)
    try:
        _take(other, "tb", pid=2, host="h2", claims=["card:a"])
        with pytest.raises(ClaimHeldError) as caught:
            _take(store, claims=["card:z", "card:a"])
    finally:
        store.close()
        other.close()

    (event,) = _events(tmp_path)
    assert caught.value.key == "card:a"
    assert _lease(tmp_path) is None
    assert _claims(tmp_path) == [("card:a", RUN_B)]
    assert event.kind == "claim_conflict"
    assert event.payload == {"key": "card:a", "holder_run": RUN_B, "holder_pid": 2, "holder_host": "h2"}


def test_a_failed_claim_conflict_write_is_logged_and_the_refusal_still_raised(tmp_path, caplog):
    caplog.set_level(logging.WARNING, logger="unlit.modules.runstore.adapters.db_run_store")
    made: list[_RecordingLeases] = []
    store = _store(
        tmp_path,
        leases=_recording(made),
        events=lambda client: _FailingEvents(client, "claim_conflict", sqlite3.OperationalError("disk I/O error")),
    )
    try:
        _plant_holder(tmp_path)
        with pytest.raises(LeaseHeldError) as caught:
            _take(store)
    finally:
        store.close()

    warnings = [record for record in caplog.records if record.name == "unlit.modules.runstore.adapters.db_run_store"]
    assert caught.value is made[0].raised[0]
    assert _events(tmp_path) == []
    (warning,) = warnings
    assert warning.levelno == logging.WARNING
    assert RUN_A in warning.getMessage() and "disk I/O error" in warning.getMessage()
    assert warning.exc_info is not None and isinstance(warning.exc_info[1], sqlite3.OperationalError)


def test_a_base_exception_from_the_claim_conflict_job_propagates(tmp_path):
    store = _store(tmp_path, events=lambda client: _FailingEvents(client, "claim_conflict", KeyboardInterrupt()))
    try:
        _plant_holder(tmp_path)
        with pytest.raises(KeyboardInterrupt):
            _take(store)
    finally:
        store.close()

    assert _events(tmp_path) == []


def test_take_lease_binds_the_store_after_the_commit_and_a_refusal_keeps_the_binding(tmp_path):
    store = _store(tmp_path)
    try:
        _take(store)
        with pytest.raises(LeaseHeldError):
            _take(store, "t2")
        landed = store.submit(_inserting("landed"), operation="landed", fenced=True)
        _steal(tmp_path, "t3")
        with pytest.raises(LeaseLostError) as caught:
            store.submit(_inserting("fenced"), operation="fenced", fenced=True)
    finally:
        store.close()

    assert landed == "landed"
    assert caught.value.holder is not None and caught.value.holder.token == "t3"
    assert _observe(tmp_path, lambda connection: _meta_keys(connection, "fenced")) == []


def _plant_control(tmp_path: Path, command: str = "pause", *, token: str = "t1", run_id: str = RUN_A) -> ControlRow:
    observer = _parts(tmp_path)[0]
    try:
        with observer.connect() as connection:
            project_id = connection.execute("SELECT MIN(id) FROM projects").fetchone()[0]
            row = DbLeases(observer).add_control(run_id, project_id=project_id, lease=token, command=command, requested_at=NOW)
            connection.commit()
        return row
    finally:
        observer.close()


def _plant_claim(tmp_path: Path, key: str, *, run_id: str, token: str) -> None:
    def plant(connection: sqlite3.Connection) -> None:
        project_id = connection.execute("SELECT MIN(id) FROM projects").fetchone()[0]
        connection.execute(
            "INSERT INTO run_claims (project_id, key, run_id, token, claimed_at) VALUES (?, ?, ?, ?, ?)",
            (project_id, key, run_id, token, NOW.isoformat()),
        )
        connection.commit()

    _observe(tmp_path, plant)


def _handled_at(tmp_path: Path, run_id: str = RUN_A) -> list[datetime | None]:
    return [row.handled_at for row in _leases(tmp_path, lambda leases: leases.control_requests(run_id))]


def _insert_request(connection: sqlite3.Connection, project_id: int, seq: int, token: str) -> None:
    connection.execute(
        "INSERT INTO run_controls (project_id, run_id, seq, lease, command, requested_at, handled_at)"
        " VALUES (?, ?, ?, ?, 'pause', ?, NULL)",
        (project_id, RUN_A, seq, token, NOW.isoformat()),
    )


def test_the_other_lease_writes_record_no_event(tmp_path):
    store = _store(tmp_path)
    try:
        _take(store, claims=["card:a"])
        store.beat("t1", _at(1))
        store.close_window("t1")
        store.set_lease_holder("t1", pid=2, host="h2")
        store.bind_lease(None)
        store.adopt_lease("t1")
        store.release_claims("t1")
        store.release_lease("t1")
    finally:
        store.close()

    assert [event.kind for event in _events(tmp_path)] == ["lease_acquired"]


def test_mark_control_handled_writes_one_control_handled_event_with_the_row(tmp_path):
    ticks = _Ticks()
    store = _store(tmp_path, clock=ticks)
    try:
        _plant_control(tmp_path, "cancel")
        store.mark_control_handled(0, _at(1))
        project_id = store.project_id
    finally:
        store.close()

    (event,) = _events(tmp_path)
    assert (event.kind, event.source, event.project_id, event.schema, event.run_seq) == ("control_handled", "live", project_id, 1, 1)
    assert (event.story_id, event.card_id, event.phase, event.attempt) == _NO_COORDINATES
    assert event.payload == {"command": "cancel", "control_seq": 0, "handled_at": _at(1).isoformat()}
    assert event.ts == JournalLine.ts_text(ticks.readings[0])
    assert _handled_at(tmp_path) == [_at(1)]


@pytest.mark.parametrize("marks, handled, stamps", [
    pytest.param([(5, 1)], [None], [], id="unknown-seq"),
    pytest.param([(0, 1), (0, 2)], [_at(1)], [_at(1).isoformat()], id="handled-twice"),
])
def test_mark_control_handled_changes_nothing_for_an_unknown_or_handled_seq(tmp_path, marks, handled, stamps):
    store = _store(tmp_path)
    try:
        _plant_control(tmp_path)
        for seq, minute in marks:
            store.mark_control_handled(seq, _at(minute))
    finally:
        store.close()

    assert _handled_at(tmp_path) == handled
    assert [event.payload["handled_at"] for event in _events(tmp_path)] == stamps


def test_a_failed_control_handled_insert_leaves_the_request_pending(tmp_path):
    store = _store(
        tmp_path,
        events=lambda client: _FailingEvents(client, "control_handled", sqlite3.OperationalError("disk I/O error")),
    )
    try:
        _plant_control(tmp_path)
        with pytest.raises(sqlite3.OperationalError, match="disk I/O error"):
            store.mark_control_handled(0, _at(1))
    finally:
        store.close()

    assert _handled_at(tmp_path) == [None]
    assert _events(tmp_path) == []


def test_heartbeat_writes_waiting_together_share_one_transaction(tmp_path):
    store = _store(tmp_path)
    try:
        _take(store)
        statements = _traced(store)
        with _Gate(store):
            statements.clear()
            callers = _enqueue_in_order(store, [
                lambda: store.beat("t1", _at(1)),
                lambda: store.close_window("t1"),
                lambda: store.set_lease_holder("t1", pid=2, host="h2"),
            ])
        _wait_all(callers)
    finally:
        store.close()

    lease = _lease(tmp_path)
    assert [(caller.value, caller.error) for caller in callers] == [(None, None)] * 3
    assert lease is not None and (lease.heartbeat_at, lease.accepting, lease.pid, lease.host) == (_at(1), False, 2, "h2")
    assert (_begins(statements), _savepoints(statements)) == (1, 3)


def test_two_beats_in_one_batch_leave_the_later_heartbeat(tmp_path):
    store = _store(tmp_path)
    try:
        _take(store)
        statements = _traced(store)
        with _Gate(store):
            statements.clear()
            callers = _enqueue_in_order(store, [lambda: store.beat("t1", _at(1)), lambda: store.beat("t1", _at(2))])
        _wait_all(callers)
    finally:
        store.close()

    lease = _lease(tmp_path)
    assert [caller.error for caller in callers] == [None, None]
    assert lease is not None and lease.heartbeat_at == _at(2)
    assert _begins(statements) == 1


def test_a_stale_token_heartbeat_in_a_batch_changes_nothing_and_fails_no_one(tmp_path):
    store = _store(tmp_path)
    try:
        _take(store)
        statements = _traced(store)
        with _Gate(store):
            statements.clear()
            callers = _enqueue_in_order(store, [
                lambda: store.close_window("stale"),
                lambda: store.beat("t1", _at(1)),
                lambda: store.set_lease_holder("stale", pid=9, host="other"),
            ])
        _wait_all(callers)
    finally:
        store.close()

    lease = _lease(tmp_path)
    assert [(caller.value, caller.error) for caller in callers] == [(None, None)] * 3
    assert lease is not None
    assert (lease.token, lease.heartbeat_at, lease.accepting, lease.pid, lease.host) == ("t1", _at(1), True, 1, "h")
    assert _begins(statements) == 1


def test_heartbeats_racing_records_all_land(tmp_path):
    repo = tmp_path / "repo"
    store = _store(tmp_path)
    start = threading.Barrier(4)

    def work(worker: int) -> None:
        start.wait(TIMEOUT)
        for i in range(10):
            store.beat("t1", NOW)
            store.record_attempt("story-a", "card-a", "implement", _attempt(repo, worker * 10 + i + 1))

    try:
        _take(store)
        callers = [_Caller(work, worker) for worker in range(4)]
        _wait_all(callers)
    finally:
        store.close()

    events = _events(tmp_path)
    assert [caller.error for caller in callers] == [None] * 4
    assert (events[0].kind, events[0].run_seq) == ("lease_acquired", 1)
    assert [event.run_seq for event in events[1:]] == list(range(2, 42))
    assert sorted(line.seq for line in _lines(tmp_path)) == list(range(2, 42))
    assert _count(tmp_path, "attempts") == 40


def test_record_jobs_never_batch_with_beats(tmp_path):
    store = _store(tmp_path)
    try:
        _take(store)
        statements = _traced(store)
        with _Gate(store):
            statements.clear()
            callers = _enqueue_in_order(store, [
                lambda: store.beat("t1", _at(1)),
                lambda: store.record_story(_STORY),
                lambda: store.beat("t1", _at(2)),
            ])
        _wait_all(callers)
    finally:
        store.close()

    assert [caller.error for caller in callers] == [None] * 3
    assert (_begins(statements), _savepoints(statements)) == (3, 0)
    assert [line.event for line in _lines(tmp_path)] == ["story_upsert"]


def test_a_lost_lease_writes_no_event_and_no_row(tmp_path):
    store = _store(tmp_path)
    try:
        store.record_run(_run(tmp_path / "repo"))
        _take(store)
        _steal(tmp_path)
        with pytest.raises(LeaseLostError):
            store.record_story(_STORY)
    finally:
        store.close()

    assert [event.kind for event in _events(tmp_path)] == ["run_upsert", "lease_acquired"]
    assert _count(tmp_path, "stories") == 0


def test_a_lease_is_touched_only_through_its_own_token(tmp_path):
    store = _store(tmp_path)
    try:
        lease = _take(store, pid=42, live=False).lease
        held = _lease(tmp_path)
        store.beat("other", _at(1))
        store.close_window("other")
        store.release_lease("other")
        untouched = _lease(tmp_path)
        store.beat("t1", _at(1))
        store.close_window("t1")
        moved = _lease(tmp_path)
        store.release_lease("t1")
        released = (_lease(tmp_path), _lease(tmp_path, "run-never-leased"))
    finally:
        store.close()

    assert lease == LeaseRow(run_id=RUN_A, token="t1", pid=42, host="h", acquired_at=NOW, heartbeat_at=NOW, accepting=True)
    assert held == untouched == lease
    assert moved is not None and (moved.heartbeat_at, moved.acquired_at, moved.accepting) == (_at(1), NOW, False)
    assert released == (None, None)


def test_set_lease_holder_moves_pid_and_host_only_for_its_own_token(tmp_path):
    store = _store(tmp_path)
    try:
        lease = _take(store, pid=42, live=False).lease
        store.set_lease_holder("other", pid=7, host="elsewhere")
        untouched = _lease(tmp_path)
        store.set_lease_holder("t1", pid=7, host="elsewhere")
        moved = _lease(tmp_path)
    finally:
        store.close()

    assert untouched == lease
    assert moved == replace(lease, pid=7, host="elsewhere")


def test_adopt_lease_binds_the_held_token_and_numbers_after_the_last_line(tmp_path):
    repo = tmp_path / "repo"
    first, second = _store(tmp_path), _store(tmp_path)
    try:
        _take(first, live=False)
        first_line = first.record_run(_run(repo))
        first.bind_lease(None)
        held = second.adopt_lease("t1")
        second_line = second.record_run(_run(repo))
        thief = _store(tmp_path)
        try:
            _take(thief, "thief", pid=9, now=_at(1), live=False)
        finally:
            thief.close()
        with pytest.raises(LeaseLostError) as caught:
            second.record_run(_run(repo))
    finally:
        first.close()
        second.close()

    assert (first_line.seq, held.token, second_line.seq) == (2, "t1", 3)
    assert caught.value.holder is not None and caught.value.holder.token == "thief"


def test_adopt_lease_refuses_a_token_that_does_not_hold_the_run(tmp_path):
    store = _store(tmp_path)
    try:
        with pytest.raises(LeaseLostError) as missing:
            store.adopt_lease("t1")
        _take(store, "t2", live=False)
        store.bind_lease(None)
        with pytest.raises(LeaseLostError) as other:
            store.adopt_lease("t1")
        line = store.record_run(_run(tmp_path / "repo"))
    finally:
        store.close()

    assert missing.value.holder is None
    assert other.value.holder is not None and other.value.holder.token == "t2"
    assert line.event == "run_upsert"


def test_reacquiring_a_lease_replaces_the_old_token_and_other_runs_are_untouched(tmp_path):
    other, store = _store(tmp_path, RUN_B), _store(tmp_path)
    try:
        theirs = _take(other, "new", pid=7, live=False).lease
        _take(store, "old", live=False)
        store.close_window("old")
        fresh = _take(store, "new", pid=2, now=_at(5), live=False).lease
        store.beat("old", _at(9))
        store.close_window("old")
        store.release_lease("old")
        kept = _lease(tmp_path)
        rows = _observe(
            tmp_path, lambda connection: connection.execute("SELECT COUNT(*) FROM run_leases WHERE run_id = ?", (RUN_A,)).fetchone()[0]
        )
        store.release_lease("new")
        after = (_lease(tmp_path), _lease(tmp_path, RUN_B))
    finally:
        store.close()
        other.close()

    assert (kept, fresh.accepting, rows) == (fresh, True, 1)
    assert after == (None, theirs)


def test_a_request_from_another_connection_is_pending_for_its_lease_only(tmp_path):
    store = _store(tmp_path)
    try:
        first = _plant_control(tmp_path, "pause", token="t1")
        second = _plant_control(tmp_path, "cancel", token="old")
        before = store.pending_controls("t1")
        store.mark_control_handled(0, _at(1))
        after = store.pending_controls("t1")
    finally:
        store.close()

    assert first == ControlRow(run_id=RUN_A, seq=0, lease="t1", command="pause", requested_at=NOW, handled_at=None)
    assert (second.seq, before, after) == (1, [first], [])
    assert _handled_at(tmp_path) == [_at(1), None]
    assert [row.seq for row in _leases(tmp_path, lambda leases: leases.control_requests(RUN_A, lease="old"))] == [1]
    assert _leases(tmp_path, lambda leases: leases.control_requests("run-never-controlled")) == []


def test_control_requests_are_handled_per_run(tmp_path):
    store = _store(tmp_path)
    try:
        a = _plant_control(tmp_path, "pause", token="t1")
        b = _plant_control(tmp_path, "cancel", token="t9", run_id=RUN_B)
        c = _plant_control(tmp_path, "cancel", token="t1")
        store.mark_control_handled(0, _at(2))
    finally:
        store.close()

    assert (a.seq, b.seq, c.seq) == (0, 0, 1)
    assert (_handled_at(tmp_path), _handled_at(tmp_path, RUN_B)) == ([_at(2), None], [None])


def test_take_lease_refuses_a_live_foreign_lease(tmp_path):
    mine, other = _store(tmp_path), _store(tmp_path)
    try:
        _take(mine)
        with pytest.raises(LeaseHeldError) as caught:
            _take(other, "t2", pid=2, now=_at(1), claims=["card:x"])
    finally:
        mine.close()
        other.close()

    kept = _lease(tmp_path)
    assert caught.value.holder.token == "t1"
    assert kept is not None and kept.token == "t1"
    assert _leases(tmp_path, lambda leases: leases.held_claims(RUN_A, "t2")) == []


def test_take_lease_takes_over_a_dead_lease(tmp_path):
    first, second, fresh_store = _store(tmp_path), _store(tmp_path), _store(tmp_path, RUN_B)
    try:
        _take(first)
        first.close_window("t1")
        took = _take(second, "t2", pid=2, host="h2", now=_at(5), live=False)
        fresh = _take(fresh_store, "t3", pid=3)
    finally:
        first.close()
        second.close()
        fresh_store.close()

    assert took.displaced is not None and took.displaced.token == "t1"
    assert took.lease == LeaseRow(
        run_id=RUN_A, token="t2", pid=2, host="h2", acquired_at=_at(5), heartbeat_at=_at(5), accepting=True
    )
    assert _lease(tmp_path) == took.lease
    assert fresh.displaced is None


def test_claims_are_all_or_nothing(tmp_path):
    a, b = _store(tmp_path), _store(tmp_path, RUN_B)
    try:
        _take(a, "ta", claims=["card:x"])
        with pytest.raises(ClaimHeldError) as caught:
            _take(b, "tb", pid=2, claims=["card:y", "card:x"])
    finally:
        a.close()
        b.close()

    assert caught.value.key == "card:x"
    assert (caught.value.holder.run_id, caught.value.holder.token) == (RUN_A, "ta")
    assert _lease(tmp_path, RUN_B) is None
    assert _claims(tmp_path) == [("card:x", RUN_A)]


def test_a_claim_under_a_dead_lease_is_overwritten(tmp_path):
    a, b = _store(tmp_path), _store(tmp_path, RUN_B)
    try:
        _take(a, "ta", claims=["card:x"])
        took = _take(b, "tb", pid=2, now=_at(3), live=False, claims=["card:x"])
    finally:
        a.close()
        b.close()

    kept = _lease(tmp_path)
    assert took.displaced is None
    assert _leases(tmp_path, lambda leases: leases.held_claims(RUN_B, "tb")) == [
        ClaimRow(key="card:x", run_id=RUN_B, token="tb", claimed_at=_at(3))
    ]
    assert _leases(tmp_path, lambda leases: leases.held_claims(RUN_A, "ta")) == []
    assert kept is not None and kept.token == "ta"


def test_a_resume_rewrites_its_own_runs_claims(tmp_path):
    keys = ["card:x", "branch:m10/x"]
    first, second = _store(tmp_path), _store(tmp_path)
    try:
        _take(first, claims=keys)
        took = _take(second, "t2", pid=2, now=_at(4), live=False, claims=keys)
    finally:
        first.close()
        second.close()

    held = _leases(tmp_path, lambda leases: leases.held_claims(RUN_A, "t2"))
    assert took.displaced is not None and took.displaced.token == "t1"
    assert [(claim.key, claim.token, claim.claimed_at) for claim in held] == [
        ("branch:m10/x", "t2", _at(4)),
        ("card:x", "t2", _at(4)),
    ]
    assert _leases(tmp_path, lambda leases: leases.held_claims(RUN_A, "t1")) == []


def test_release_claims_deletes_only_its_own_tokens_rows(tmp_path):
    a, b = _store(tmp_path), _store(tmp_path, RUN_B)
    try:
        _take(a, "ta", claims=["card:x", "card:y"])
        _take(b, "tb", pid=2, claims=["card:z"])
        _plant_claim(tmp_path, "card:q", run_id=RUN_A, token="stale")
        a.release_claims("nobody")
        a.release_claims("ta")
    finally:
        a.close()
        b.close()

    kept = _lease(tmp_path)
    assert _leases(tmp_path, lambda leases: leases.held_claims(RUN_A, "ta")) == []
    assert [claim.key for claim in _leases(tmp_path, lambda leases: leases.held_claims(RUN_A, "stale"))] == ["card:q"]
    assert [claim.key for claim in _leases(tmp_path, lambda leases: leases.held_claims(RUN_B, "tb"))] == ["card:z"]
    assert kept is not None and kept.token == "ta"


class _BusyAfterReplace(DbLeases):
    """`DbLeases` whose first `replace_claims` writes and then raises SQLite busy; each call appends its keys to `calls`."""

    def __init__(self, store: SqliteClient, calls: list[list[str]]) -> None:
        super().__init__(store)
        self._calls = calls

    def replace_claims(self, run_id: str, **fields: Any) -> None:
        self._calls.append(list(fields["claims"]))
        super().replace_claims(run_id, **fields)
        if len(self._calls) == 1:
            raise _busy()


def test_a_lost_lease_refuses_the_swap(tmp_path):
    store = _store(tmp_path)
    try:
        _take(store, claims=["k1"])
        _steal(tmp_path)
        with pytest.raises(LeaseLostError):
            store.replace_claims("t1", now=NOW, is_live=lambda row: True, claims=["k2"])
    finally:
        store.close()

    assert [claim.key for claim in _leases(tmp_path, lambda leases: leases.held_claims(RUN_A, "t1"))] == ["k1"]
    assert [event.kind for event in _events(tmp_path)] == ["lease_acquired"]


def test_no_event_is_written(tmp_path):
    other, store = _store(tmp_path, RUN_B), _store(tmp_path)
    try:
        _take(store, claims=["k1"])
        _take(other, "tb", pid=2, host="h2", claims=["k3"])
        store.replace_claims("t1", now=NOW, is_live=lambda row: True, claims=["k2"])
        with pytest.raises(ClaimHeldError) as caught:
            store.replace_claims("t1", now=NOW, is_live=lambda row: True, claims=["k2", "k3"])
    finally:
        store.close()
        other.close()

    assert (caught.value.key, caught.value.holder.run_id) == ("k3", RUN_B)
    assert [(event.kind, event.run_seq) for event in _events(tmp_path)] == [("lease_acquired", 1)]
    assert _claims(tmp_path) == [("k2", RUN_A), ("k3", RUN_B)]


def test_a_busy_re_run_of_replace_claims_writes_the_same_keys(tmp_path):
    pauses: list[float] = []
    calls: list[list[str]] = []
    store = _store(tmp_path, retry=_retry(pauses), leases=lambda client: _BusyAfterReplace(client, calls))
    try:
        _take(store, claims=["k1"])
        store.replace_claims("t1", now=NOW, is_live=lambda row: True, claims=(key for key in ["k2", "k3"]))
    finally:
        store.close()

    assert (calls, len(pauses)) == ([["k2", "k3"], ["k2", "k3"]], 1)
    assert _claims(tmp_path) == [("k2", RUN_A), ("k3", RUN_A)]
    assert [event.kind for event in _events(tmp_path)] == ["lease_acquired"]


def test_the_new_owner_continues_the_sequence(tmp_path):
    repo = tmp_path / "repo"
    a, b = _store(tmp_path), _store(tmp_path)
    try:
        _take(a)
        a_line = a.record_run(_run(repo))
        _take(b, "t2", pid=2, now=_at(1), live=False)
        b_line = b.record_run(_run(repo, status="stopped"))
    finally:
        a.close()
        b.close()

    assert (a_line.seq, b_line.seq) == (2, 4)
    assert [line.seq for line in _lines(tmp_path)] == [2, 4]


@pytest.mark.parametrize("prepare, write, comment", [
    pytest.param(lambda store: None, lambda store: _save(store), None, id="save_checkpoint"),
    pytest.param(lambda store: None, lambda store: _save(store, floor=FLOOR), None, id="save_checkpoint-with-floor"),
    pytest.param(lambda store: None, lambda store: _enqueue(store, "k1"), None, id="enqueue_comment"),
    pytest.param(
        lambda store: _enqueue(store, "k1"),
        lambda store: store.mark_comment_posted("k1", "c-101", _at(2)),
        ("pending", None, 0, None),
        id="mark_comment_posted",
    ),
    pytest.param(
        lambda store: _enqueue(store, "k1"),
        lambda store: store.record_comment_failure("k1"),
        ("pending", None, 0, None),
        id="record_comment_failure",
    ),
    pytest.param(lambda store: None, lambda store: store.record_run(_run(Path("/repo"))), None, id="record_run"),
])
def test_every_fenced_write_of_a_store_taken_over_by_take_lease_raises_and_writes_nothing(tmp_path, prepare, write, comment):
    store, thief = _store(tmp_path), _store(tmp_path)
    try:
        _take(store)
        prepare(store)
        _take(thief, "t2", pid=2, now=_at(1), live=False)
        with pytest.raises(LeaseLostError) as caught:
            write(store)
    finally:
        store.close()
        thief.close()

    counts = (_count(tmp_path, "checkpoints"), _count(tmp_path, "checkpoint_floors"), _count(tmp_path, "runs"))
    assert (caught.value.run_id, caught.value.holder.token) == (RUN_A, "t2")
    assert (counts, _state(tmp_path, "k1")) == ((0, 0, 0), comment)


def test_a_refused_floor_under_a_lease_taken_by_take_lease_keeps_the_lease(tmp_path):
    store = _store(tmp_path)
    try:
        _take(store)
        with pytest.raises(sqlite3.IntegrityError):
            _save(store, floor=replace(FLOOR, floor=-1))
        counts = (_count(tmp_path, "checkpoints"), _count(tmp_path, "checkpoint_floors"))
        lease = _lease(tmp_path)
        saved = _save(store, floor=FLOOR)
    finally:
        store.close()

    assert (counts, lease.token) == ((0, 0), "t1")
    assert (saved.seq, saved.floor) == (0, FLOOR)


def test_a_refused_enqueue_under_a_taken_lease_writes_nothing(tmp_path):
    store = _store(tmp_path)
    try:
        _take(store)
        _refuse(tmp_path, "board_comments")
        with pytest.raises(sqlite3.IntegrityError):
            _enqueue(store, "k1")
        refused = _comment(tmp_path, "k1")
        _allow(tmp_path, "board_comments")
        again = _enqueue(store, "k1")
    finally:
        store.close()

    assert (refused, again, _state(tmp_path, "k1")) == (None, True, ("pending", None, 0, None))


def test_pending_controls_sees_only_committed_requests(tmp_path):
    inserted, release = threading.Event(), threading.Event()
    store = _store(tmp_path)

    def held_open(connection: sqlite3.Connection) -> None:
        _insert_request(connection, store.project_id, 0, "t1")
        inserted.set()
        assert release.wait(TIMEOUT)

    def insert_then_read(connection: sqlite3.Connection) -> list[ControlRow]:
        _insert_request(connection, store.project_id, 1, "t2")
        return store.pending_controls("t2")

    try:
        writing = _Caller(store.submit, held_open, operation="held_open")
        assert inserted.wait(TIMEOUT)
        during = _Caller(store.pending_controls, "t1").wait()
        release.set()
        writing.wait()
        inside = _Caller(store.submit, insert_then_read, operation="insert_then_read").wait()
        after = ([row.seq for row in store.pending_controls("t1")], [row.seq for row in store.pending_controls("t2")])
    finally:
        release.set()
        store.close()

    assert (during.value, during.error, writing.error) == ([], None, None)
    assert (inside.value, inside.error) == ([], None)
    assert after == ([0], [1])


RUN_C = "run-2026-10-07-03"

_PLAN = PhaseRun(name="plan", kind="agent", status="done", started_at=NOW, ended_at=NOW)

_TREE_TABLES = ("attempts", "phases", "subtasks", "stories", "runs")


_OWN_STEPS_OUT_OF_NAME_ORDER = {
    "name": "task",
    "step": {
        "zed": {"after": "implement", "run": ["true"]},
        "alpha": {"after": "implement", "run": ["true"]},
        "lint": {"after": "review", "run": ["true"]},
        "build": {"after": "lint", "run": ["true"]},
    },
}
"""A flow whose step tables are written out of their names' order."""


def _configured(repo: Path, **fields: Any) -> Run:
    run = _run(repo)
    return run.model_copy(update={"config": run.config.model_copy(update=fields)})


def _tree(repo: Path, run_id: str = RUN_A) -> Run:
    """One run, `_STORY`, two subtasks, three phases and two attempts: one finished `ok` with exit code 0, one
    `started`."""
    implement = _PHASE.model_copy(
        update={"attempts": [_attempt(repo, 1, status="ok", exit_code=0, duration=4.5), _attempt(repo, 2)]}
    )
    subtasks = [
        _subtask("card-a").model_copy(update={"phases": [_PLAN, implement]}),
        _subtask("card-b").model_copy(update={"phases": [_PHASE]}),
    ]
    return _run(repo, run_id).model_copy(update={"stories": [_STORY.model_copy(update={"subtasks": subtasks})]})


def _record_tree(store: DbRunStore, repo: Path) -> Run:
    """Record `_tree(repo, store.run_id)` node by node, parents first, and return it."""
    tree = _tree(repo, store.run_id)
    store.record_run(tree)
    for story in tree.stories:
        store.record_story(story)
        for subtask in story.subtasks:
            store.record_subtask(story.card_id, subtask)
            for phase in subtask.phases:
                store.record_phase(story.card_id, subtask.card_id, phase)
                for attempt in phase.attempts:
                    store.record_attempt(story.card_id, subtask.card_id, phase.name, attempt)
    return tree


def _wipe_tree(tmp_path: Path) -> None:
    def wipe(connection: sqlite3.Connection) -> None:
        for table in _TREE_TABLES:
            connection.execute(f"DELETE FROM {table}")
        connection.commit()

    _observe(tmp_path, wipe)


def _tables(tmp_path: Path) -> dict[str, list[tuple]]:
    """Every row of every table, each table's rows as tuples in one stable order."""

    def query(connection: sqlite3.Connection) -> dict[str, list[tuple]]:
        names = [row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")]
        return {name: sorted((tuple(row) for row in connection.execute(f"SELECT * FROM {name}")), key=repr) for name in names}

    return _observe(tmp_path, query)


def _files(tmp_path: Path) -> list[Path]:
    """Every path under `tmp_path`, but SQLite's `-wal` and `-shm` files, which come and go with connections."""
    return sorted(path for path in tmp_path.rglob("*") if not path.name.endswith(("-wal", "-shm")))


def _plant(
    tmp_path: Path,
    kind: str,
    payload: dict[str, Any],
    *,
    run_id: str = RUN_A,
    run_seq: int | None = None,
    story: str | None = None,
    card: str | None = None,
    phase: str | None = None,
    attempt: int | None = None,
) -> None:
    observer = _parts(tmp_path)[0]
    try:
        with observer.connect() as connection:
            project_id = connection.execute("SELECT MIN(id) FROM projects").fetchone()[0]
            DbEvents(observer).insert(
                project_id=project_id,
                run_id=run_id,
                ts=JournalLine.ts_text(NOW),
                kind=kind,
                payload=payload,
                source="live",
                story_id=story,
                card_id=card,
                phase=phase,
                attempt=attempt,
                run_seq=run_seq,
            )
            connection.commit()
    finally:
        observer.close()


def _plant_raw(tmp_path: Path, kind: str, text: str) -> int:
    """Insert one event of `RUN_A` whose payload is `text` as stored, the next `run_seq`, and return that `run_seq`."""

    def plant(connection: sqlite3.Connection) -> int:
        project_id = connection.execute("SELECT MIN(id) FROM projects").fetchone()[0]
        run_seq = connection.execute("SELECT COALESCE(MAX(run_seq), 0) + 1 FROM events WHERE run_id = ?", (RUN_A,)).fetchone()[0]
        connection.execute(
            "INSERT INTO events (project_id, run_id, run_seq, ts, kind, payload, source) VALUES (?, ?, ?, ?, ?, ?, 'live')",
            (project_id, RUN_A, run_seq, JournalLine.ts_text(NOW), kind, text),
        )
        connection.commit()
        return run_seq

    return _observe(tmp_path, plant)


def _serves(store: DbRunStore) -> bool:
    """Whether a following `record_story` returns: the writer is serving."""
    return store.record_story(_STORY).event == "story_upsert"


def _loaded(tmp_path: Path, run_id: str = RUN_A) -> Run | None:
    observer = _parts(tmp_path)[0]
    try:
        return RunQueries(observer).load_run(run_id)
    finally:
        observer.close()


def test_load_run_returns_the_tree_the_records_wrote(tmp_path):
    store = _store(tmp_path)
    try:
        tree = _record_tree(store, tmp_path / "repo")
        loaded = store.load_run(RUN_A)
    finally:
        store.close()

    assert loaded == tree


def test_load_run_of_a_run_with_no_row_is_none_and_writes_nothing(tmp_path):
    store = _store(tmp_path)
    try:
        tables, files = _tables(tmp_path), _files(tmp_path)
        loaded = store.load_run("run-never-started")
        after = (_tables(tmp_path), _files(tmp_path))
    finally:
        store.close()

    assert (loaded, after) == (None, (tables, files))


@pytest.mark.parametrize("call, run_id, plant", [
    pytest.param(
        lambda store, run_id: store.rebuild_from_events(run_id), "run-never-started", lambda tmp_path: None, id="rebuild-no-events"
    ),
    pytest.param(
        lambda store, run_id: store.rebuild_from_events(run_id),
        RUN_B,
        lambda tmp_path: _plant(tmp_path, "lease_acquired", {"token": "t1", "pid": 1, "host": "h", "claims": []}, run_id=RUN_B),
        id="rebuild-only-a-lease-event",
    ),
    pytest.param(
        lambda store, run_id: store.replay_events(run_id), "run-never-started", lambda tmp_path: None, id="replay-no-events"
    ),
    pytest.param(
        lambda store, run_id: store.replay_events(run_id),
        RUN_B,
        lambda tmp_path: _plant(tmp_path, "lease_acquired", {"token": "t1", "pid": 1, "host": "h", "claims": []}, run_id=RUN_B),
        id="replay-only-a-lease-event",
    ),
])
def test_a_run_with_no_node_event_cannot_be_rebuilt_or_replayed(tmp_path, call, run_id, plant):
    store = _store(tmp_path)
    try:
        _record_tree(store, tmp_path / "repo")
        plant(tmp_path)
        tables, files = _tables(tmp_path), _files(tmp_path)
        with pytest.raises(JournalError) as caught:
            call(store, run_id)
        loaded = store.load_run(run_id)
        after = (_tables(tmp_path), _files(tmp_path))
    finally:
        store.close()

    assert type(caught.value) is JournalError
    assert str(caught.value) == f"run {run_id!r} has no events to replay"
    assert (loaded, after) == (None, (tables, files))


def test_replay_events_reads_on_the_caller_while_a_write_runs(tmp_path):
    store = _store(tmp_path)
    try:
        tree = _record_tree(store, tmp_path / "repo")
        with _Gate(store):
            during = _Caller(store.replay_events, RUN_A).wait()
        store.record_subtask("story-a", _subtask("card-c"))
        after = store.replay_events(RUN_A)
    finally:
        store.close()

    assert (during.value, during.error) == (tree, None)
    assert [subtask.card_id for subtask in after.stories[0].subtasks] == ["card-a", "card-b", "card-c"]


def test_replay_events_of_another_run_writes_nothing(tmp_path):
    repo = tmp_path / "repo"
    other = _store(tmp_path, RUN_B)
    try:
        other_tree = _record_tree(other, repo)
    finally:
        other.close()

    def delete_attempts(connection: sqlite3.Connection) -> None:
        connection.execute("DELETE FROM attempts WHERE run_id = ?", (RUN_A,))
        connection.commit()

    store = _store(tmp_path)
    try:
        tree = _record_tree(store, repo)
        _observe(tmp_path, delete_attempts)
        tables, files = _tables(tmp_path), _files(tmp_path)
        replayed = (store.replay_events(RUN_B), store.replay_events(RUN_A))
        after = (_tables(tmp_path), _files(tmp_path))
    finally:
        store.close()

    assert replayed == (other_tree, tree)
    assert after == (tables, files)
    assert StoreLayout(tmp_path / "data").run_path(RUN_A).exists() is False


def _failed_phase(store: DbRunStore, repo: Path, detail: str = "gate failed: 2 tests") -> None:
    store.record_run(_run(repo))
    store.record_story(_STORY)
    store.record_subtask("story-a", _subtask("card-a"))
    store.record_phase("story-a", "card-a", _PHASE.model_copy(update={"status": "failed", "detail": detail}))


@pytest.mark.parametrize("record, read, expected", [
    pytest.param(lambda store, repo: store.record_run(_run(repo, status="stopped")), lambda run: run.status, "stopped", id="stopped-run"),
    pytest.param(
        _failed_phase, lambda run: run.stories[0].subtasks[0].phases[0].detail, "gate failed: 2 tests", id="failed-phase-detail"
    ),
    pytest.param(
        lambda store, repo: store.record_run(_run(repo).model_copy(update={"milestone_id": "m-42"})),
        lambda run: run.milestone_id,
        "m-42",
        id="milestone-id",
    ),
    pytest.param(
        lambda store, repo: store.record_run(_configured(repo, story_id="story-7")),
        lambda run: run.config.story_id,
        "story-7",
        id="config-story-id",
    ),
    pytest.param(
        lambda store, repo: store.record_run(_configured(repo, verify=["uv run pytest -q"], allow_no_verification=True)),
        lambda run: (run.config.verify, run.config.allow_no_verification),
        (["uv run pytest -q"], True),
        id="config-verify-and-opt-out",
    ),
    pytest.param(
        lambda store, repo: store.record_run(_configured(repo, harness_timeout=600.0, harness_timeouts={"implement": 1200.0})),
        lambda run: (run.config.harness_timeout, run.config.harness_timeouts),
        (600.0, {"implement": 1200.0}),
        id="harness-timeouts",
    ),
    pytest.param(
        lambda store, repo: store.record_run(_run(repo, status="cancelled")), lambda run: run.status, "canceled", id="legacy-cancelled"
    ),
    pytest.param(
        lambda store, repo: store.record_run(_configured(repo, task_edits=_OWN_STEPS_OUT_OF_NAME_ORDER)),
        lambda run: list(run.config.task_edits["step"]),
        ["zed", "alpha", "lint", "build"],
        id="flow-step-order",
    ),
])
def test_a_recorded_value_round_trips_through_load_run_and_a_rebuild(tmp_path, record, read, expected):
    store = _store(tmp_path)
    try:
        record(store, tmp_path / "repo")
        loaded = store.load_run(RUN_A)
        _wipe_tree(tmp_path)
        rebuilt = store.rebuild_from_events(RUN_A)
        reloaded = store.load_run(RUN_A)
    finally:
        store.close()

    assert (read(loaded), read(rebuilt)) == (expected, expected)
    assert reloaded == rebuilt


@pytest.mark.parametrize("first, second, read, expected", [
    pytest.param(
        lambda store, repo: _failed_phase(store, repo, "first detail"),
        lambda store, repo: store.record_phase(
            "story-a", "card-a", _PHASE.model_copy(update={"status": "failed", "detail": "second detail"})
        ),
        lambda run: [phase.detail for phase in run.stories[0].subtasks[0].phases],
        ["second detail"],
        id="phase-detail",
    ),
    pytest.param(
        lambda store, repo: store.record_run(_run(repo).model_copy(update={"milestone_id": "m-1"})),
        lambda store, repo: store.record_run(_run(repo).model_copy(update={"milestone_id": "m-2"})),
        lambda run: run.milestone_id,
        "m-2",
        id="milestone-id",
    ),
])
def test_recording_a_node_again_overwrites_it_in_load_run(tmp_path, first, second, read, expected):
    store = _store(tmp_path)
    try:
        first(store, tmp_path / "repo")
        second(store, tmp_path / "repo")
        loaded = store.load_run(RUN_A)
    finally:
        store.close()

    assert read(loaded) == expected


_FULL_CONFIG: dict[str, Any] = {"story_id": "story-7", "verify": ["uv run pytest -q", "uv run ruff check"], "allow_no_verification": True}


def _full_run(repo: Path) -> Run:
    return _configured(repo, **_FULL_CONFIG).model_copy(update={"milestone_id": "m-7"})


def _head_without(repo: Path, *keys: str) -> dict[str, Any]:
    """`_full_run(repo)`'s `run_upsert` payload with each key removed: `milestone_id` from the run, any other from its
    config."""
    payload = _full_run(repo).model_dump(mode="json", exclude={"stories"})
    for key in keys:
        (payload if key == "milestone_id" else payload["config"]).pop(key)
    return payload


def _strip_config(tmp_path: Path, *keys: str) -> None:
    def strip(connection: sqlite3.Connection) -> None:
        for key in keys:
            connection.execute("UPDATE runs SET config = json_remove(config, ?) WHERE id = ?", (f"$.{key}", RUN_A))
        connection.commit()

    _observe(tmp_path, strip)


def _row_without(*keys: str) -> Callable[[DbRunStore, Path], Run | None]:
    def prepare(store: DbRunStore, tmp_path: Path) -> Run | None:
        store.record_run(_full_run(tmp_path / "repo"))
        _strip_config(tmp_path, *keys)
        return store.load_run(RUN_A)

    return prepare


def _event_without(*keys: str) -> Callable[[DbRunStore, Path], Run | None]:
    def prepare(store: DbRunStore, tmp_path: Path) -> Run | None:
        _plant(tmp_path, "run_upsert", _head_without(tmp_path / "repo", *keys))
        return store.rebuild_from_events(RUN_A)

    return prepare


@pytest.mark.parametrize("prepare, read, expected", [
    pytest.param(_row_without("story_id"), lambda run: run.config.story_id, None, id="row-without-story-id"),
    pytest.param(
        _row_without("verify", "allow_no_verification"),
        lambda run: (run.config.verify, run.config.allow_no_verification),
        ([], False),
        id="row-without-verify",
    ),
    pytest.param(_event_without("story_id"), lambda run: run.config.story_id, None, id="event-without-story-id"),
    pytest.param(
        _event_without("verify", "allow_no_verification"),
        lambda run: (run.config.verify, run.config.allow_no_verification),
        ([], False),
        id="event-without-verify-or-opt-out",
    ),
    pytest.param(_event_without("milestone_id"), lambda run: run.milestone_id, None, id="event-without-milestone-id"),
])
def test_a_row_or_event_from_before_a_field_reads_its_default(tmp_path, prepare, read, expected):
    store = _store(tmp_path)
    try:
        prepared = prepare(store, tmp_path)
        loaded = store.load_run(RUN_A)
    finally:
        store.close()

    assert (read(prepared), read(loaded)) == (expected, expected)


def test_a_runs_head_event_names_its_story_and_milestone_once(tmp_path):
    repo = tmp_path / "repo"
    store = _store(tmp_path)
    try:
        store.record_run(_configured(repo, story_id="story-a").model_copy(update={"milestone_id": "m-1"}))
        store.record_story(_STORY)
        store.record_subtask("story-a", _subtask("card-a"))
    finally:
        store.close()
    other = _store(tmp_path, RUN_B)
    try:
        other.record_run(_run(repo, RUN_B).model_copy(update={"milestone_id": "m-2"}))
        other.record_story(_STORY)
        story_run, milestone_run = other.replay_events(RUN_A), other.replay_events(RUN_B)
    finally:
        other.close()

    carriers = [
        line.event
        for run_id in (RUN_A, RUN_B)
        for line in _lines(tmp_path, run_id)
        if "milestone_id" in line.payload or "config" in line.payload
    ]
    assert carriers == ["run_upsert", "run_upsert"]
    assert (story_run.milestone_id, story_run.config.story_id, milestone_run.milestone_id, milestone_run.config.story_id) == (
        "m-1",
        "story-a",
        "m-2",
        None,
    )


def test_a_wiped_projection_is_rebuilt_from_the_events_alone(tmp_path):
    def attempt_row(connection: sqlite3.Connection) -> tuple:
        return tuple(connection.execute("SELECT status, exit_code, duration FROM attempts WHERE n = 2").fetchone())

    store = _store(tmp_path)
    try:
        _record_tree(store, tmp_path / "repo")
        store.record_story(_STORY.model_copy(update={"status": "done"}))
        store.record_subtask("story-a", _subtask("card-b", "done"))
        store.record_phase("story-a", "card-b", _PHASE.model_copy(update={"status": "done"}))
        before = store.load_run(RUN_A)
        _wipe_tree(tmp_path)
        gone = store.load_run(RUN_A)
        rebuilt = store.rebuild_from_events(RUN_A)
        after = store.load_run(RUN_A)
        row = _observe(tmp_path, attempt_row)
    finally:
        store.close()

    story = rebuilt.stories[0]
    started = story.subtasks[0].phases[1].attempts[1]
    assert gone is None
    assert rebuilt == before == after
    assert (story.status, [subtask.status for subtask in story.subtasks]) == ("done", ["started", "done"])
    assert [phase.name for phase in story.subtasks[0].phases] == ["plan", "implement"]
    assert (started.status, started.exit_code, started.duration) == ("started", None, None)
    assert row == ("started", None, None)


def test_a_journal_file_line_no_event_holds_is_not_rebuilt(tmp_path):
    repo = tmp_path / "repo"
    run = _run(repo)
    store = _store(tmp_path)
    journal = StoreLayout(tmp_path / "data").journal_path(RUN_A)
    journal.parent.mkdir(parents=True)
    texts = [
        JournalLine(
            seq=1, ts=NOW, run_id=RUN_A, event="run_upsert", payload=run.model_dump(mode="json", exclude={"stories"})
        ).model_dump_json(),
        JournalLine(
            seq=2, ts=NOW, run_id=RUN_A, event="story_upsert", story="story-a", payload=_STORY.model_dump(mode="json", exclude={"subtasks"})
        ).model_dump_json(),
    ]
    journal.write_text("\n".join(texts) + "\n", encoding="utf-8")
    written = journal.read_bytes()
    try:
        store.record_run(run)
        rebuilt = store.rebuild_from_events(RUN_A)
    finally:
        store.close()

    assert (rebuilt.stories, _count(tmp_path, "stories")) == ([], 0)
    assert journal.read_bytes() == written


def test_rebuilding_another_run_rewrites_only_that_run(tmp_path):
    repo = tmp_path / "repo"
    other = _store(tmp_path, RUN_B)
    try:
        other.record_run(_run(repo, RUN_B))
        other.record_story(_STORY)
    finally:
        other.close()

    def drop_stories(connection: sqlite3.Connection) -> None:
        connection.execute("DELETE FROM stories WHERE run_id = ?", (RUN_B,))
        connection.commit()

    store = _store(tmp_path)
    try:
        tree = _record_tree(store, repo)
        _observe(tmp_path, drop_stories)
        rebuilt = store.rebuild_from_events(RUN_B)
        loaded = (store.load_run(RUN_B), store.load_run(RUN_A))
    finally:
        store.close()

    expected = _run(repo, RUN_B).model_copy(update={"stories": [_STORY]})
    assert (rebuilt, loaded) == (expected, (expected, tree))


def test_rebuilding_twice_changes_nothing_and_duplicates_nothing(tmp_path):
    store = _store(tmp_path)
    try:
        tree = _record_tree(store, tmp_path / "repo")
        first = store.rebuild_from_events(RUN_A)
        first_load = store.load_run(RUN_A)
        second = store.rebuild_from_events(RUN_A)
        second_load = store.load_run(RUN_A)
    finally:
        store.close()

    assert first == first_load == second == second_load == tree
    assert {table: _count(tmp_path, table) for table in _TREE_TABLES} == {
        "attempts": 2,
        "phases": 3,
        "subtasks": 2,
        "stories": 1,
        "runs": 1,
    }


def test_rebuild_writes_a_row_an_event_holds_and_the_projection_lacks(tmp_path):
    extra = StoryRun(card_id="story-b", title="Second", level=1, status="pending")
    store = _store(tmp_path)
    try:
        _record_tree(store, tmp_path / "repo")
        _plant(tmp_path, "story_upsert", extra.model_dump(mode="json", exclude={"subtasks"}), story="story-b")
        rebuilt = store.rebuild_from_events(RUN_A)
        loaded = store.load_run(RUN_A)
    finally:
        store.close()

    assert [story.card_id for story in rebuilt.stories] == ["story-a", "story-b"]
    assert (loaded, _count(tmp_path, "stories")) == (rebuilt, 2)


def test_rebuild_folds_events_in_run_seq_order_not_insert_order(tmp_path):
    repo = tmp_path / "repo"
    story = _STORY.model_dump(mode="json", exclude={"subtasks"})
    store = _store(tmp_path)
    try:
        _plant(tmp_path, "run_upsert", _run(repo).model_dump(mode="json", exclude={"stories"}), run_seq=1)
        _plant(tmp_path, "story_upsert", {**story, "status": "done"}, run_seq=3, story="story-a")
        _plant(tmp_path, "story_upsert", {**story, "status": "started"}, run_seq=2, story="story-a")
        rebuilt = store.rebuild_from_events(RUN_A)
    finally:
        store.close()

    assert [story.status for story in rebuilt.stories] == ["done"]


def _unknown_payload_key(tmp_path: Path, repo: Path) -> tuple[str, str]:
    _plant(tmp_path, "story_upsert", {**_STORY.model_dump(mode="json", exclude={"subtasks"}), "bogus": 1}, story="story-a")
    return RUN_A, "bogus"


def _other_unknown_attempt_key(tmp_path: Path, repo: Path) -> tuple[str, str]:
    payload = {**_attempt(repo, 3).model_dump(mode="json"), "tokens_in": None, "tokens_out": None, "cost": None, "gpu_seconds": 1}
    _plant(tmp_path, "attempt_upsert", payload, story="story-a", card="card-a", phase="implement", attempt=3)
    return RUN_A, "gpu_seconds"


def _invalid_status(tmp_path: Path, repo: Path) -> tuple[str, str]:
    _plant(tmp_path, "story_upsert", {**_STORY.model_dump(mode="json", exclude={"subtasks"}), "status": "exploded"}, story="story-a")
    return RUN_A, "exploded"


def _missing_head(tmp_path: Path, repo: Path) -> tuple[str, str]:
    _plant(tmp_path, "story_upsert", _STORY.model_dump(mode="json", exclude={"subtasks"}), run_id=RUN_B, story="story-a")
    return RUN_B, "no run_upsert preceded it"


def _unknown_parent(tmp_path: Path, repo: Path) -> tuple[str, str]:
    _plant(
        tmp_path, "subtask_upsert", _subtask("card-z").model_dump(mode="json", exclude={"phases"}), story="story-zz", card="card-z"
    )
    return RUN_A, "names story 'story-zz'"


def _run_upsert_of_another_run(tmp_path: Path, repo: Path) -> tuple[str, str]:
    _plant(tmp_path, "run_upsert", _run(repo).model_dump(mode="json", exclude={"stories"}), run_id=RUN_B)
    return RUN_B, f"journal of run {RUN_B!r} has a run_upsert naming run {RUN_A!r}: refusing to key its projection under two ids"


def _payload_not_json(tmp_path: Path, repo: Path) -> tuple[str, str]:
    _set_status(tmp_path, RUN_A, "canceled")
    run_seq = _plant_raw(tmp_path, "story_upsert", "{not json")
    return RUN_A, f"event run_seq {run_seq} of run {RUN_A!r} has a payload that is not JSON"


@pytest.mark.parametrize("plant, error, absent", [
    pytest.param(_unknown_payload_key, ValueError, (), id="unknown-payload-key"),
    pytest.param(_other_unknown_attempt_key, ValueError, ("tokens_in", "tokens_out", "cost"), id="other-unknown-attempt-key"),
    pytest.param(_invalid_status, ValueError, (), id="invalid-status"),
    pytest.param(_missing_head, JournalError, (), id="missing-head"),
    pytest.param(_unknown_parent, JournalError, (), id="unknown-parent"),
    pytest.param(_run_upsert_of_another_run, JournalError, (), id="run-upsert-of-another-run"),
    pytest.param(_payload_not_json, JournalError, (), id="payload-not-json"),
])
def test_a_journal_the_records_refuse_raises_out_of_rebuild_and_writes_nothing(tmp_path, plant, error, absent):
    repo = tmp_path / "repo"
    store = _store(tmp_path)
    try:
        _record_tree(store, repo)
        run_id, fragment = plant(tmp_path, repo)
        tables = _tables(tmp_path)
        with pytest.raises(error, match=re.escape(fragment)) as caught:
            store.rebuild_from_events(run_id)
        after = _tables(tmp_path)
        served = _serves(store)
    finally:
        store.close()

    assert [word for word in absent if word in str(caught.value)] == []
    assert (after, served) == (tables, True)


def test_retired_usage_keys_are_shed_only_from_attempt_lines(tmp_path):
    repo = tmp_path / "repo"
    retired = {"tokens_in": 10, "tokens_out": 20, "cost": 0.5}
    store = _store(tmp_path)
    try:
        _record_tree(store, repo)
        _plant(
            tmp_path,
            "attempt_upsert",
            {**_attempt(repo, 3).model_dump(mode="json"), **retired},
            story="story-a",
            card="card-a",
            phase="implement",
            attempt=3,
        )
        rebuilt = store.rebuild_from_events(RUN_A)
        attempts = _count(tmp_path, "attempts")
        columns = _observe(tmp_path, lambda connection: [column[1] for column in connection.execute("PRAGMA table_info(attempts)")])
        _plant(tmp_path, "story_upsert", {**_STORY.model_dump(mode="json", exclude={"subtasks"}), "cost": 0.5}, story="story-a")
        with pytest.raises(ValueError, match="cost"):
            store.rebuild_from_events(RUN_A)
    finally:
        store.close()

    assert [attempt.n for attempt in rebuilt.stories[0].subtasks[0].phases[1].attempts] == [1, 2, 3]
    assert attempts == 3
    assert set(retired) & set(columns) == set()


def test_replay_and_rebuild_skip_events_of_another_kind(tmp_path):
    repo = tmp_path / "repo"
    lease = {"token": "t0", "pid": 1, "host": "h", "claims": []}
    other = _store(tmp_path, RUN_B)
    try:
        _plant(tmp_path, "lease_acquired", lease, run_id=RUN_B, run_seq=1)
        other_tree = _record_tree(other, repo)
        _plant(tmp_path, "future_upsert", {"anything": True}, run_id=RUN_B)
    finally:
        other.close()
    store = _store(tmp_path)
    try:
        tree = _record_tree(store, repo)
        _plant(tmp_path, "lease_acquired", lease)
        _plant(tmp_path, "future_upsert", {"anything": True})
        found = (
            store.replay_events(RUN_B),
            store.replay_events(RUN_A),
            store.rebuild_from_events(RUN_A),
            store.load_run(RUN_A),
        )
    finally:
        store.close()

    assert [event.kind for event in _events(tmp_path, RUN_B)][:2] == ["lease_acquired", "run_upsert"]
    assert found == (other_tree, tree, tree, tree)


def test_a_rebuild_leaves_the_row_only_tables_and_the_events_alone(tmp_path):
    kept = ("checkpoints", "checkpoint_floors", "run_controls", "run_leases", "run_claims", "board_comments", "events")
    store = _store(tmp_path)
    try:
        _record_tree(store, tmp_path / "repo")
        saved = _save(store, floor=FLOOR)
        _enqueue(store, "k1")
        _take(store, claims=["k-claim"])
        _plant_control(tmp_path)
        before = _tables(tmp_path)
        store.rebuild_from_events(RUN_A)
        after = _tables(tmp_path)
        latest = store.latest_checkpoint("card-a")
    finally:
        store.close()

    assert all(before[table] for table in kept)
    assert {table: after[table] for table in kept} == {table: before[table] for table in kept}
    assert after == before
    assert (latest, latest.floor) == (saved, FLOOR)


def test_rebuild_over_a_legacy_journal_writes_canceled_and_still_agrees(tmp_path):
    repo = tmp_path / "repo"

    def statuses(connection: sqlite3.Connection) -> list[str]:
        return [row[0] for table in ("runs", "stories", "subtasks") for row in connection.execute(f"SELECT status FROM {table}")]

    store = _store(tmp_path)
    try:
        _plant(tmp_path, "run_upsert", {**_run(repo).model_dump(mode="json", exclude={"stories"}), "status": "cancelled"})
        _plant(tmp_path, "story_upsert", {**_STORY.model_dump(mode="json", exclude={"subtasks"}), "status": "cancelled"}, story="story-a")
        _plant(
            tmp_path,
            "subtask_upsert",
            {**_subtask("card-a").model_dump(mode="json", exclude={"phases"}), "status": "cancelled"},
            story="story-a",
            card="card-a",
        )
        first = store.rebuild_from_events(RUN_A)
        stored = _observe(tmp_path, statuses)
        second = store.rebuild_from_events(RUN_A)
    finally:
        store.close()

    assert stored == ["canceled"] * 3
    assert (first.status, first.stories[0].status, first.stories[0].subtasks[0].status) == ("canceled",) * 3
    assert second == first


def test_a_run_recorded_only_through_the_store_diverges_nowhere(tmp_path):
    store = _store(tmp_path)
    try:
        _record_tree(store, tmp_path / "repo")
        store.record_story(_STORY.model_copy(update={"status": "done"}))
        projection = store.load_run(RUN_A)
    finally:
        store.close()

    assert RunReplay().diverging(_lines(tmp_path), projection) == []


_RUN_NODE: dict[str, str | int | None] = {"story": None, "card": None, "phase": None, "attempt": None}


def _escalated_set_canceled(store: DbRunStore, tmp_path: Path) -> None:
    store.record_run(_run(tmp_path / "repo", status="escalated"))
    _set_status(tmp_path, RUN_A, "canceled")


def _hand_inserted_subtask(store: DbRunStore, tmp_path: Path) -> None:
    def insert(connection: sqlite3.Connection) -> None:
        connection.execute(
            "INSERT INTO subtasks (project_id, run_id, story_id, card_id, branch, base_branch, status, position)"
            " VALUES (?, ?, 'story-a', 'deadbeef', 'b', 'main', 'done', 2)",
            (store.project_id, RUN_A),
        )
        connection.commit()

    _observe(tmp_path, insert)


def _stale_story_and_foreign_run(store: DbRunStore, tmp_path: Path) -> None:
    store.record_story(_STORY.model_copy(update={"status": "done"}))

    def edit(connection: sqlite3.Connection) -> None:
        connection.execute("UPDATE stories SET status = 'started' WHERE run_id = ?", (RUN_A,))
        connection.execute("UPDATE runs SET status = 'canceled' WHERE id = ?", (RUN_A,))
        connection.commit()

    _observe(tmp_path, edit)


@pytest.mark.parametrize("edit, mismatches, present, absent", [
    pytest.param(
        _escalated_set_canceled,
        [Mismatch(node=_RUN_NODE, field="status", journal="escalated", projection="canceled", kind="foreign")],
        (
            f"projection of run {RUN_A!r} holds values its events never recorded",
            "run status: journal 'escalated', projection 'canceled'",
            "rebuild_from_events(..., force=True)",
        ),
        (),
        id="hand-edited-run-status",
    ),
    pytest.param(
        _hand_inserted_subtask,
        [
            Mismatch(
                node={"story": "story-a", "card": "deadbeef", "phase": None, "attempt": None},
                field=None,
                journal=None,
                projection="done",
                kind="foreign",
            )
        ],
        ("story=story-a card=deadbeef shape: journal None, projection 'done'",),
        (),
        id="hand-inserted-subtask",
    ),
    pytest.param(
        _stale_story_and_foreign_run,
        [Mismatch(node=_RUN_NODE, field="status", journal="started", projection="canceled", kind="foreign")],
        ("run status: journal 'started', projection 'canceled'",),
        ("story=",),
        id="only-the-foreign-named",
    ),
])
def test_rebuild_refuses_a_foreign_projection_value_and_touches_no_row(tmp_path, edit, mismatches, present, absent):
    store = _store(tmp_path)
    try:
        _record_tree(store, tmp_path / "repo")
        edit(store, tmp_path)
        tables = _tables(tmp_path)
        with pytest.raises(ProjectionDivergedError) as caught:
            store.rebuild_from_events(RUN_A)
        after = _tables(tmp_path)
        served = _serves(store)
    finally:
        store.close()

    error = caught.value
    text = str(error)
    assert (isinstance(error, RuntimeError), isinstance(error, JournalError), error.run_id, error.mismatches) == (
        True,
        False,
        RUN_A,
        mismatches,
    )
    assert ([part for part in present if part not in text], [part for part in absent if part in text]) == ([], [])
    assert (after, served) == (tables, True)


def test_rebuild_with_force_overwrites_a_foreign_value(tmp_path):
    store = _store(tmp_path)
    try:
        _record_tree(store, tmp_path / "repo")
        saved = _save(store)
        _escalated_set_canceled(store, tmp_path)
        rebuilt = store.rebuild_from_events(RUN_A, force=True)
        loaded = store.load_run(RUN_A)
        latest = store.latest_checkpoint("card-a")
    finally:
        store.close()

    assert (rebuilt.status, loaded.status, _row(tmp_path, "runs")["status"]) == ("escalated",) * 3
    assert latest == saved


def test_rebuild_repairs_a_status_set_back_to_an_earlier_journaled_value(tmp_path):
    store = _store(tmp_path)
    try:
        _record_tree(store, tmp_path / "repo")
        store.record_run(_run(tmp_path / "repo", status="escalated"))
        _set_status(tmp_path, RUN_A, "started")
        rebuilt = store.rebuild_from_events(RUN_A)
    finally:
        store.close()

    assert (rebuilt.status, _row(tmp_path, "runs")["status"]) == ("escalated", "escalated")


def test_an_unloadable_projection_refuses_a_rebuild_and_force_repairs_it(tmp_path):
    store = _store(tmp_path)
    try:
        _record_tree(store, tmp_path / "repo")
        _set_status(tmp_path, RUN_A, "bogus")
        tables = _tables(tmp_path)
        with pytest.raises(ValueError, match="bogus"):
            store.rebuild_from_events(RUN_A)
        after = _tables(tmp_path)
        forced = store.rebuild_from_events(RUN_A, force=True)
        loaded = store.load_run(RUN_A)
    finally:
        store.close()

    assert after == tables
    assert (forced.status, loaded.status) == ("started", "started")


class _FailingRows(DbRunRows):
    """`DbRunRows` whose first `write_story` after a `delete_run` raises `error`; every other write lands."""

    def __init__(self, store: SqliteClient, error: BaseException) -> None:
        super().__init__(store)
        self._error = error
        self._deleted = False

    def delete_run(self, run_id: str) -> None:
        super().delete_run(run_id)
        self._deleted = True

    def write_story(self, **fields: Any) -> None:
        if self._deleted:
            self._deleted = False
            raise self._error
        super().write_story(**fields)


def _here() -> str:
    return threading.current_thread().name


class _NotingEvents(DbEvents):
    """`DbEvents` noting `("run_lines", thread)` on each `run_lines`."""

    def __init__(self, store: SqliteClient, notes: list[tuple[str, str]]) -> None:
        super().__init__(store)
        self._notes = notes

    def run_lines(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> list[JournalLine]:
        self._notes.append(("run_lines", _here()))
        return super().run_lines(run_id, connection=connection)


class _NotingQueries(RunQueries):
    """`RunQueries` noting `("load_run", thread)` on each `load_run`."""

    def __init__(self, store: SqliteClient, notes: list[tuple[str, str]]) -> None:
        super().__init__(store)
        self._notes = notes

    def load_run(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> Run | None:
        self._notes.append(("load_run", _here()))
        return super().load_run(run_id, connection=connection)


class _NotingRows(DbRunRows):
    """`DbRunRows` noting `("delete_run", thread)` and `("write_attempt", thread)`."""

    def __init__(self, store: SqliteClient, notes: list[tuple[str, str]]) -> None:
        super().__init__(store)
        self._notes = notes

    def delete_run(self, run_id: str) -> None:
        self._notes.append(("delete_run", _here()))
        super().delete_run(run_id)

    def write_attempt(self, **fields: Any) -> None:
        self._notes.append(("write_attempt", _here()))
        super().write_attempt(**fields)


def _bound_and_refusing_stories(store: DbRunStore, tmp_path: Path) -> None:
    _take(store)
    _refuse(tmp_path, "stories")


@pytest.mark.parametrize("rows, prepare, cleanup, error, match", [
    pytest.param(
        lambda client: _FailingRows(client, RuntimeError("the rewrite fails after the delete")),
        lambda store, tmp_path: None,
        lambda tmp_path: None,
        RuntimeError,
        "the rewrite fails after the delete",
        id="unbound",
    ),
    pytest.param(
        DbRunRows,
        _bound_and_refusing_stories,
        lambda tmp_path: _allow(tmp_path, "stories"),
        sqlite3.IntegrityError,
        "stories refused",
        id="bound",
    ),
])
def test_a_rebuild_failing_after_the_delete_leaves_every_row_as_it_was(tmp_path, rows, prepare, cleanup, error, match):
    store = _store(tmp_path, rows=rows)
    try:
        tree = _record_tree(store, tmp_path / "repo")
        prepare(store, tmp_path)
        tables = _tables(tmp_path)
        with pytest.raises(error, match=match):
            store.rebuild_from_events(RUN_A)
        after = (store.load_run(RUN_A), _tables(tmp_path), store.read_connection.in_transaction)
        cleanup(tmp_path)
        served = _serves(store)
    finally:
        store.close()

    assert after == (tree, tables, False)
    assert served is True


def test_rebuild_runs_on_the_writer_thread_and_load_run_on_the_caller(tmp_path):
    notes: list[tuple[str, str]] = []
    store = _store(
        tmp_path,
        events=lambda client: _NotingEvents(client, notes),
        queries=lambda client: _NotingQueries(client, notes),
        rows=lambda client: _NotingRows(client, notes),
    )
    try:
        _record_tree(store, tmp_path / "repo")
        notes.clear()
        rebuilt = store.rebuild_from_events(RUN_A)
        loaded = store.load_run(RUN_A)
    finally:
        store.close()

    writer, caller = f"unlit-store-writer-{RUN_A}", _here()
    assert notes == [
        ("run_lines", writer),
        ("load_run", writer),
        ("delete_run", writer),
        ("write_attempt", writer),
        ("write_attempt", writer),
        ("load_run", caller),
    ]
    assert rebuilt == loaded


@pytest.mark.parametrize("rebuilt", [
    pytest.param(RUN_A, id="own-run"),
    pytest.param(RUN_B, id="another-run"),
])
def test_a_store_that_lost_its_lease_rebuilds_nothing(tmp_path, rebuilt):
    notes: list[tuple[str, str]] = []
    store = _store(tmp_path, events=lambda client: _NotingEvents(client, notes))
    try:
        _record_tree(store, tmp_path / "repo")
        _take(store, "t1")
        _steal(tmp_path, "t2")
        tables = _tables(tmp_path)
        notes.clear()
        with pytest.raises(LeaseLostError) as caught:
            store.rebuild_from_events(rebuilt)
        after = _tables(tmp_path)
    finally:
        store.close()

    assert (caught.value.run_id, caught.value.holder.token) == (RUN_A, "t2")
    assert (notes, after) == ([], tables)


@pytest.mark.parametrize("prepare", [
    pytest.param(lambda store, tmp_path: _seed_lease(tmp_path, "t9", store.project_id), id="unbound-beside-a-live-lease"),
    pytest.param(lambda store, tmp_path: _take(store), id="bound-holding-the-lease"),
])
def test_a_rebuild_lands_inside_or_without_a_fence(tmp_path, prepare):
    store = _store(tmp_path)
    try:
        tree = _record_tree(store, tmp_path / "repo")
        prepare(store, tmp_path)
        lease = _lease(tmp_path)
        _wipe_tree(tmp_path)
        rebuilt = store.rebuild_from_events(RUN_A)
        seen = _loaded(tmp_path)
        lease_after = _lease(tmp_path)
    finally:
        store.close()

    assert rebuilt == seen == tree
    assert lease is not None
    assert lease_after == lease


def test_a_bound_store_refusing_a_rebuild_keeps_its_lease_and_serves_on(tmp_path):
    store = _store(tmp_path)
    try:
        _record_tree(store, tmp_path / "repo")
        _take(store)
        _set_status(tmp_path, RUN_A, "canceled")
        lease = _lease(tmp_path)
        with pytest.raises(ProjectionDivergedError):
            store.rebuild_from_events(RUN_A)
        after = (store.read_connection.in_transaction, _lease(tmp_path))
        served = _serves(store)
    finally:
        store.close()

    assert after == (False, lease)
    assert served is True


def _record_attempts(store: DbRunStore, repo: Path, phase_name: str) -> None:
    for n in range(1, 6):
        store.record_attempt("story-a", "card-a", phase_name, _attempt(repo, n))


def test_eight_threads_recording_agree_with_the_rebuilt_tree(tmp_path):
    repo = tmp_path / "repo"
    phases = [f"phase-{thread}" for thread in range(8)]
    store = _store(tmp_path)
    try:
        store.record_run(_run(repo))
        store.record_story(_STORY)
        store.record_subtask("story-a", _subtask("card-a"))
        for name in phases:
            store.record_phase("story-a", "card-a", _PHASE.model_copy(update={"name": name}))
        callers = [_Caller(_record_attempts, store, repo, name) for name in phases]
        _wait_all(callers)
        before = store.load_run(RUN_A)
        rebuilt = store.rebuild_from_events(RUN_A)
        after = store.load_run(RUN_A)
    finally:
        store.close()

    assert [caller.error for caller in callers] == [None] * 8
    assert before == rebuilt == after
    assert sum(len(phase.attempts) for phase in after.stories[0].subtasks[0].phases) == 40


def test_load_run_after_a_busy_re_run_holds_one_row_and_agrees_with_the_events(tmp_path):
    calls: list[int] = []
    store = _store(tmp_path, retry=_retry([]), events=lambda client: _BusyAfterInsert(client, calls))
    try:
        store.record_run(_run(tmp_path / "repo"))
        store.record_story(_STORY)
        loaded = store.load_run(RUN_A)
        replayed = store.replay_events(RUN_A)
    finally:
        store.close()

    assert len(calls) == 3
    assert (_count(tmp_path, "runs"), [story.card_id for story in loaded.stories]) == (1, ["story-a"])
    assert replayed == loaded


def test_replay_events_agrees_with_load_run_after_a_store_is_abandoned(tmp_path):
    abandoned = _store(tmp_path, RUN_C)
    _record_tree(abandoned, tmp_path / "repo")
    _refuse(tmp_path, "stories")
    with pytest.raises(sqlite3.IntegrityError, match="stories refused"):
        abandoned.record_story(_STORY.model_copy(update={"card_id": "story-z"}))
    abandoned.inherit_across_fork()
    _allow(tmp_path, "stories")
    store = _store(tmp_path)
    try:
        replayed, loaded = store.replay_events(RUN_C), store.load_run(RUN_C)
    finally:
        store.close()

    assert replayed == loaded
    assert [story.card_id for story in loaded.stories] == ["story-a"]


_PROJECT_TABLES = {
    "runs",
    "stories",
    "subtasks",
    "phases",
    "attempts",
    "checkpoints",
    "checkpoint_floors",
    "run_controls",
    "run_leases",
    "run_claims",
    "board_comments",
    "events",
}


def _project_ids(tmp_path: Path) -> dict[str, list[int]]:
    """Each table with a `project_id` column and at least one row, with its distinct `project_id`s, ascending."""

    def query(connection: sqlite3.Connection) -> dict[str, list[int]]:
        names = [row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")]
        found: dict[str, list[int]] = {}
        for name in names:
            if "project_id" in [column[1] for column in connection.execute(f"PRAGMA table_info({name})")]:
                ids = [row[0] for row in connection.execute(f"SELECT DISTINCT project_id FROM {name} ORDER BY project_id")]
                if ids:
                    found[name] = ids
        return found

    return _observe(tmp_path, query)


def test_every_row_the_store_writes_carries_its_project_id(tmp_path):
    other_repo = tmp_path / "other"
    other_repo.mkdir()
    _open(tmp_path, other_repo, RUN_B).close()
    store = _store(tmp_path)

    def plant_control(connection: sqlite3.Connection) -> None:
        _insert_request(connection, store.project_id, 0, "t1")
        connection.commit()

    try:
        _record_tree(store, tmp_path / "repo")
        _save(store, floor=FLOOR)
        _enqueue(store, "k1")
        _take(store, claims=["k-claim"])
        _observe(tmp_path, plant_control)
        before = _project_ids(tmp_path)
        store.rebuild_from_events(RUN_A)
        after = _project_ids(tmp_path)
        own = store.project_id
    finally:
        store.close()

    other = _observe(tmp_path, lambda connection: connection.execute("SELECT MIN(id) FROM projects").fetchone()[0])
    assert set(before) == _PROJECT_TABLES
    assert before == {table: [own] for table in _PROJECT_TABLES}
    assert other != own
    assert after == before


def test_rebuilding_a_run_of_another_project_writes_this_stores_project_id(tmp_path):
    other_repo = tmp_path / "other"
    other_repo.mkdir()
    other = _open(tmp_path, other_repo, RUN_B)
    try:
        other.record_run(_run(other_repo, RUN_B))
        other.record_story(_STORY)
        theirs = other.project_id
    finally:
        other.close()

    def run_b_projects(connection: sqlite3.Connection) -> list[int]:
        return [
            row[0]
            for row in connection.execute(
                "SELECT project_id FROM runs WHERE id = ? UNION ALL SELECT project_id FROM stories WHERE run_id = ?", (RUN_B, RUN_B)
            )
        ]

    store = _store(tmp_path)
    try:
        before = _observe(tmp_path, run_b_projects)
        store.rebuild_from_events(RUN_B)
        after = _observe(tmp_path, run_b_projects)
        own = store.project_id
    finally:
        store.close()

    assert (before, after) == ([theirs, theirs], [own, own])
    assert own != theirs
