import gc
import os
import re
import signal
import sqlite3
import threading
import time
import warnings
import weakref
from collections.abc import Callable
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

import pytest

from unlit.infra.files import LocalFiles
from unlit.infra.ids import RandomIds
from unlit.infra.sql.client import Migration, SqliteClient
from unlit.modules.runstore.adapters.busy_retry import BusyRetry
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.adapters.runs_database import SCHEMA, SCHEMA_VERSION, RunsDatabase
from unlit.modules.runstore.domain.errors import RETRY_ATTEMPTS, LeaseLostError, StoreBusyError, StoreSchemaError
from unlit.modules.runstore.domain.lease_row import LeaseRow

RUN_A, RUN_B = "run-2026-10-07-01", "run-2026-10-07-02"

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

TIMEOUT = 5.0
"""Bounds a wait on another thread; it only expires on failure."""


def _parts(tmp_path: Path) -> tuple[SqliteClient, RunsDatabase]:
    path = tmp_path / "data" / "runs.db"
    return SqliteClient(path, (Migration(SCHEMA_VERSION, SCHEMA),)), RunsDatabase(path, RandomIds())


def _open(tmp_path: Path, repo: Path, run_id: str, retry: BusyRetry | None = None) -> DbRunStore:
    client, database = _parts(tmp_path)
    retry = BusyRetry() if retry is None else retry
    return DbRunStore.open(client, database, DbProjects(client, LocalFiles()), DbLeases(client), retry, repo, run_id, NOW)


def _store(tmp_path: Path, run_id: str = RUN_A, retry: BusyRetry | None = None) -> DbRunStore:
    repo = tmp_path / "repo"
    repo.mkdir(parents=True, exist_ok=True)
    return _open(tmp_path, repo, run_id, retry)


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
    deadline = time.monotonic() + TIMEOUT
    while store.waiting < count:
        assert time.monotonic() < deadline, f"{count} job(s) were never enqueued"
        time.sleep(0.001)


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
    store = DbRunStore(client, database, DbLeases(client), BusyRetry(), RUN_A, 7)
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


def test_the_writer_waits_as_long_for_a_lock_as_runs_database(tmp_path):
    store = _store(tmp_path)
    try:
        timeout = store.submit(lambda connection: connection.execute("PRAGMA busy_timeout").fetchone()[0], operation="timeout")
    finally:
        store.close()

    assert timeout == 30000


def test_a_db_adapter_called_in_a_job_joins_its_transaction(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    client, database = _parts(tmp_path)
    leases = DbLeases(client)
    store = DbRunStore.open(client, database, DbProjects(client, LocalFiles()), leases, BusyRetry(), repo, RUN_A, NOW)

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
