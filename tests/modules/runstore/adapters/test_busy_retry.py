import sqlite3
from collections.abc import Callable
from contextlib import closing
from pathlib import Path

import pytest

from unlit.infra.sql.transactions import immediate, is_busy
from unlit.modules.runstore.adapters.busy_retry import BusyRetry
from unlit.modules.runstore.adapters.runs_database import SCHEMA
from unlit.modules.runstore.domain.errors import LeaseLostError, StoreBusyError, StoreSchemaError

_STAMP = "2026-10-07T12:00:00+00:00"

_BASES = [0.1, 0.2, 0.4, 0.8, 1.6, 2.0, 2.0]


class _Clock:
    def __init__(self) -> None:
        self.now = 1000.0
        self.pauses: list[float] = []

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.pauses.append(seconds)
        self.now += seconds

    def advance(self, seconds: float) -> None:
        self.now += seconds

    def move_to(self, now: float) -> None:
        self.now = now


class _Job:
    def __init__(self, *actions: Callable[[], object], before: Callable[[int], object] = lambda calls: None) -> None:
        self._actions = actions
        self._before = before
        self.calls = 0
        self.seen: list[BaseException] = []

    def __call__(self) -> object:
        self.calls += 1
        self._before(self.calls)
        action = self._actions[min(self.calls, len(self._actions)) - 1]
        try:
            return action()
        except BaseException as error:
            self.seen.append(error)
            raise


def _coded(code: int | None, message: str = "database is locked") -> sqlite3.OperationalError:
    error = sqlite3.OperationalError(message)
    error.sqlite_errorcode = code
    return error


def _raises(error: BaseException) -> Callable[..., object]:
    def action(*_: object) -> object:
        raise error

    return action


def _returns(value: object) -> Callable[[], object]:
    return lambda: value


def _busy(code: int = sqlite3.SQLITE_BUSY) -> Callable[[], object]:
    def action() -> object:
        raise _coded(code)

    return action


def _drawing(draws: list[float]) -> Callable[[], float]:
    def rng() -> float:
        draws.append(0.5)
        return 0.5

    return rng


def _on_call(n: int, action: Callable[[], object]) -> Callable[[int], object]:
    return lambda calls: action() if calls == n else None


def _retry(clock: _Clock, rng: Callable[[], float] = lambda: 0.5, **budget: float) -> BusyRetry:
    return BusyRetry(monotonic=clock.monotonic, sleep=clock.sleep, rng=rng, **budget)


def _update_an_event() -> None:
    with closing(sqlite3.connect(":memory:")) as connection:
        for statement in SCHEMA:
            connection.execute(statement)
        connection.execute("INSERT INTO projects (repo_dir, created_at) VALUES ('/repo', ?)", (_STAMP,))
        connection.execute(
            "INSERT INTO events (project_id, run_id, run_seq, ts, kind, payload, source)"
            " VALUES (1, 'run-2026-09-23-01', 1, ?, 'run_upsert', '{}', 'live')",
            (_STAMP,),
        )
        connection.execute("UPDATE events SET kind = 'changed'")


def _holding(path: Path) -> sqlite3.Connection:
    holder = sqlite3.connect(path, isolation_level=None, timeout=0)
    holder.execute("CREATE TABLE t (x INTEGER)")
    holder.execute("BEGIN IMMEDIATE")
    return holder


def _rolling_back(holder: sqlite3.Connection) -> Callable[[float], None]:
    def release(seconds: float) -> None:
        if holder.in_transaction:
            holder.execute("ROLLBACK")

    return release


def _insert_one(writer: sqlite3.Connection) -> None:
    with immediate(writer):
        writer.execute("INSERT INTO t VALUES (1)")


@pytest.mark.parametrize("error, busy", [
    pytest.param(_coded(sqlite3.SQLITE_BUSY), True, id="BUSY is busy"),
    pytest.param(_coded(sqlite3.SQLITE_LOCKED), True, id="LOCKED is busy"),
    pytest.param(_coded(517), True, id="BUSY_SNAPSHOT is busy"),
    pytest.param(_coded(773), True, id="BUSY_TIMEOUT is busy"),
    pytest.param(_coded(262), True, id="LOCKED_SHAREDCACHE is busy"),
    pytest.param(_coded(sqlite3.SQLITE_READONLY), False, id="READONLY is not busy whatever its message"),
    pytest.param(_coded(sqlite3.SQLITE_ERROR), False, id="ERROR is not busy whatever its message"),
    pytest.param(sqlite3.OperationalError("database is locked"), False, id="an uncoded locked error is not busy"),
    pytest.param(_coded(None), False, id="a None-coded locked error is not busy"),
])
def test_is_busy_reads_only_the_primary_code(error: sqlite3.OperationalError, busy: bool):
    assert is_busy(error) is busy


def test_run_returns_the_jobs_value_without_sleeping():
    clock, draws, job = _Clock(), [], _Job(_returns("written"))
    value = _retry(clock, rng=_drawing(draws)).run(job, operation="beat")
    assert (value, job.calls, clock.pauses, draws) == ("written", 1, [], [])


def test_run_retries_busy_then_returns():
    clock, job = _Clock(), _Job(_busy(), _busy(), _returns("written"))
    value = _retry(clock).run(job, operation="beat")
    assert (value, job.calls, clock.pauses) == ("written", 3, pytest.approx([0.075, 0.15]))


@pytest.mark.parametrize("code", [
    pytest.param(sqlite3.SQLITE_LOCKED, id="LOCKED"),
    pytest.param(517, id="BUSY_SNAPSHOT"),
    pytest.param(773, id="BUSY_TIMEOUT"),
    pytest.param(262, id="LOCKED_SHAREDCACHE"),
])
def test_run_retries_locked_and_extended_busy_codes(code: int):
    clock, job = _Clock(), _Job(_busy(code), _returns("written"))
    value = _retry(clock).run(job, operation="beat")
    assert (value, job.calls, len(clock.pauses)) == ("written", 2, 1)


def test_run_gives_up_after_the_attempt_budget():
    clock, job = _Clock(), _Job(_busy())
    with pytest.raises(StoreBusyError) as caught:
        _retry(clock).run(job, operation="beat")
    error, message = caught.value, str(caught.value)
    assert (
        job.calls,
        error.__cause__ is job.seen[-1],
        error.__cause__ is not job.seen[0],
        (error.operation, error.attempts, error.elapsed),
        ("beat" in message, "5 attempt" in message, "10 s" in message),
        len(clock.pauses),
    ) == (5, True, True, ("beat", 5, pytest.approx(0.075 + 0.15 + 0.3 + 0.6)), (True, True, True), 4)


def test_run_stops_at_the_deadline_before_the_attempt_budget():
    clock = _Clock()
    job = _Job(_busy(), before=lambda calls: clock.advance(6.0))
    with pytest.raises(StoreBusyError) as caught:
        _retry(clock).run(job, operation="beat")
    assert (job.calls, caught.value.attempts, caught.value.elapsed, clock.pauses) == (
        2,
        2,
        pytest.approx(12.075),
        pytest.approx([0.075]),
    )


def test_run_clamps_the_pause_to_the_time_left():
    clock = _Clock()
    job = _Job(_busy(), _busy(), _returns("written"), before=_on_call(2, lambda: clock.move_to(1000.0 + 9.95)))
    value = _retry(clock).run(job, operation="beat")
    assert (value, clock.pauses) == ("written", pytest.approx([0.075, 0.05]))


@pytest.mark.parametrize("draw, pauses", [
    pytest.param(0.0, [0.05, 0.1, 0.2, 0.4, 0.8, 1.0, 1.0], id="the lowest draw halves each doubling base up to the cap"),
    pytest.param(0.999999, _BASES, id="the highest draw stays just under each doubling base up to the cap"),
])
def test_run_backoff_doubles_is_jittered_and_capped(draw: float, pauses: list[float]):
    clock = _Clock()
    with pytest.raises(StoreBusyError):
        _retry(clock, rng=lambda: draw, attempts=8, deadline_seconds=100.0).run(_Job(_busy()), operation="beat")
    below = all(pause < base for pause, base in zip(clock.pauses, _BASES, strict=True))
    assert (clock.pauses, below) == (pytest.approx(pauses, rel=1e-5), True)


def test_run_uses_the_budget_it_was_given():
    clock, job = _Clock(), _Job(_busy())
    with pytest.raises(StoreBusyError) as caught:
        _retry(clock, attempts=2).run(job, operation="beat")
    assert (job.calls, caught.value.attempts, "2 attempts within" in str(caught.value)) == (2, 2, True)


@pytest.mark.parametrize("action, kind", [
    pytest.param(
        _raises(_coded(sqlite3.SQLITE_READONLY, "attempt to write a readonly database")),
        sqlite3.OperationalError,
        id="READONLY",
    ),
    pytest.param(_raises(_coded(sqlite3.SQLITE_ERROR, "no such table: nope")), sqlite3.OperationalError, id="ERROR"),
    pytest.param(_raises(sqlite3.OperationalError("database is locked")), sqlite3.OperationalError, id="uncoded-locked"),
    pytest.param(_raises(_coded(None)), sqlite3.OperationalError, id="code-None"),
    pytest.param(
        _raises(sqlite3.IntegrityError("UNIQUE constraint failed: projects.repo_dir")),
        sqlite3.IntegrityError,
        id="IntegrityError",
    ),
    pytest.param(_raises(StoreSchemaError(Path("/data/runs.db"), 2, 1)), StoreSchemaError, id="StoreSchemaError"),
    pytest.param(_raises(StoreBusyError("beat", 5, 10.0)), StoreBusyError, id="StoreBusyError"),
    pytest.param(_raises(ValueError("not a card id")), ValueError, id="ValueError"),
    pytest.param(_update_an_event, sqlite3.IntegrityError, id="append-only-trigger"),
])
def test_run_does_not_retry_other_errors(action: Callable[[], object], kind: type[BaseException]):
    clock, job = _Clock(), _Job(action)
    with pytest.raises(kind) as caught:
        _retry(clock).run(job, operation="beat")
    assert (type(caught.value), caught.value is job.seen[0], caught.value.__cause__, job.calls, clock.pauses) == (
        kind,
        True,
        None,
        1,
        [],
    )


@pytest.mark.parametrize("error", [
    pytest.param(KeyboardInterrupt(), id="KeyboardInterrupt"),
    pytest.param(SystemExit(3), id="SystemExit"),
    pytest.param(LeaseLostError("run-a", None), id="LeaseLostError"),
])
def test_run_lets_base_exceptions_through(error: BaseException):
    clock, job = _Clock(), _Job(_raises(error))
    with pytest.raises(type(error)) as caught:
        _retry(clock).run(job, operation="beat")
    assert (caught.value is error, caught.value.__cause__, job.calls, clock.pauses) == (True, None, 1, [])


def test_run_lets_an_interrupt_during_a_pause_through():
    interrupt, job = KeyboardInterrupt(), _Job(_busy())
    retry = BusyRetry(monotonic=lambda: 0.0, sleep=_raises(interrupt), rng=lambda: 0.5)
    with pytest.raises(KeyboardInterrupt) as caught:
        retry.run(job, operation="beat")
    assert (caught.value is interrupt, job.calls) == (True, 1)


def test_run_with_no_time_left_raises_after_one_attempt_without_sleeping():
    clock, job = _Clock(), _Job(_busy())
    with pytest.raises(StoreBusyError) as caught:
        _retry(clock, deadline_seconds=0.0).run(job, operation="beat")
    assert (job.calls, caught.value.attempts, clock.pauses) == (1, 1, [])


@pytest.mark.parametrize("value", [
    pytest.param(None, id="None"),
    pytest.param(0, id="zero"),
    pytest.param("", id="empty-str"),
    pytest.param([], id="empty-list"),
])
def test_run_returns_a_falsy_value_unchanged(value: object):
    clock, job = _Clock(), _Job(_returns(value))
    returned = _retry(clock).run(job, operation="beat")
    assert (returned is value, job.calls, clock.pauses) == (True, 1, [])


def test_run_reruns_an_immediate_write_refused_by_a_real_lock(tmp_path: Path):
    path = tmp_path / "contended.db"
    with closing(_holding(path)) as holder, closing(sqlite3.connect(path, timeout=0)) as writer:
        job = _Job(lambda: _insert_one(writer))
        BusyRetry(monotonic=lambda: 0.0, sleep=_rolling_back(holder), rng=lambda: 0.5).run(job, operation="insert")
        rows = writer.execute("SELECT COUNT(*) FROM t").fetchone()[0]
    assert (job.calls, rows) == (2, 1)


def test_one_busy_retry_runs_each_write_on_a_fresh_budget():
    clock = _Clock()
    retry = _retry(clock, attempts=2)
    first = retry.run(_Job(_busy(), _returns("first")), operation="beat")
    second = retry.run(_Job(_busy(), _returns("second")), operation="beat")
    assert (first, second, clock.pauses) == ("first", "second", pytest.approx([0.075, 0.075]))


def test_a_single_attempt_budget_raises_on_the_first_busy_without_a_pause():
    clock, draws, job = _Clock(), [], _Job(_busy())
    with pytest.raises(StoreBusyError) as caught:
        _retry(clock, rng=_drawing(draws), attempts=1).run(job, operation="beat")
    assert (job.calls, caught.value.attempts, caught.value.__cause__ is job.seen[0], clock.pauses, draws) == (
        1,
        1,
        True,
        [],
        [],
    )
