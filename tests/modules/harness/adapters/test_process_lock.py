"""Unit: `ProcessLock` and `ProcessLocks` serialise the threads of this process and other processes on one lock file,
with the clock and the sleeper injected."""
import threading
from pathlib import Path

import pytest

from tests.modules.harness.adapters.lock_children import (
    HANG_GUARD,
    FakeTime,
    free_to_another_thread,
    idle_child,
    probe,
    reap,
)
from unlit.modules.harness.adapters.process_lock import LOCK_TIMEOUT_SECONDS, ProcessLock
from unlit.modules.harness.domain.errors import LockTimeoutError

STUB_FD = 7


class BusyFlocks:
    """A `flock` client whose file is always held by someone else; it records what it was asked."""

    def __init__(self) -> None:
        self.opened: list[Path] = []
        self.tries = 0
        self.closed: list[int] = []

    def open(self, path: Path) -> int:
        self.opened.append(path)
        return STUB_FD

    def try_lock(self, fd: int) -> bool:
        self.tries += 1
        return False

    def unlock(self, fd: int) -> None:
        self.closed.append(fd)

    def close(self, fd: int) -> None:
        self.closed.append(fd)


class SlowLocal:
    """An in-process lock that is always got, but whose wait uses `spent` seconds of the test clock."""

    def __init__(self, clock: FakeTime, spent: float) -> None:
        self.calls: list[tuple[bool, float]] = []
        self.releases = 0
        self._clock = clock
        self._spent = spent

    def acquire(self, blocking: bool = True, timeout: float = -1) -> bool:
        self.calls.append((blocking, timeout))
        self._clock.now += self._spent
        return True

    def release(self) -> None:
        self.releases += 1


def test_nesting_on_one_thread_takes_one_flock(tmp_path: Path):
    lock = ProcessLock(tmp_path / "board.lock")
    with lock:
        with lock:
            assert probe(lock.path) == "busy"
        assert probe(lock.path) == "busy"
    assert probe(lock.path) == "free"


def test_the_flock_gets_only_what_the_in_process_wait_left():
    clock = FakeTime()
    local = SlowLocal(clock, 0.7)
    flocks = BusyFlocks()
    lock = ProcessLock(Path("/nonexistent/x.lock"), local=local, monotonic=clock.monotonic, sleep=clock.sleep, flocks=flocks)
    with pytest.raises(LockTimeoutError) as caught:
        lock.acquire(timeout=1.0)
    assert caught.value.timeout == 1.0
    assert local.calls == [(True, 1.0)]
    assert sum(clock.pauses) == pytest.approx(0.3)
    assert local.releases == 1
    assert flocks.closed == [STUB_FD]


def test_the_default_timeout_is_ten_minutes():
    assert LOCK_TIMEOUT_SECONDS == 600.0
    clock = FakeTime()
    lock = ProcessLock(Path("/nonexistent/x.lock"), monotonic=clock.monotonic, sleep=clock.sleep, flocks=BusyFlocks())
    assert lock.path == Path("/nonexistent/x.lock")
    assert repr(lock) == "ProcessLock('/nonexistent/x.lock')"
    with pytest.raises(LockTimeoutError) as caught:
        lock.acquire()
    assert caught.value.timeout == 600.0
    assert sum(clock.pauses) == pytest.approx(600.0)


def test_the_backoff_doubles_then_caps_and_never_overflows():
    clock = FakeTime()
    lock = ProcessLock(Path("/nonexistent/x.lock"), timeout=6000.0, monotonic=clock.monotonic, sleep=clock.sleep,
                       flocks=BusyFlocks())
    with pytest.raises(LockTimeoutError):
        lock.acquire()
    pauses = clock.pauses
    assert pauses[:5] == pytest.approx([0.05, 0.1, 0.2, 0.4, 0.5])
    assert len(pauses) > 10_000
    assert all(pause == 0.5 for pause in pauses[5:-1])
    assert pauses[-1] <= 0.5
    assert sum(pauses) == pytest.approx(6000.0)


@pytest.mark.parametrize("budget", [0, -1])
def test_a_zero_or_negative_budget_tries_the_flock_once(budget: float):
    clock = FakeTime()
    flocks = BusyFlocks()
    lock = ProcessLock(Path("/nonexistent/x.lock"), monotonic=clock.monotonic, sleep=clock.sleep, flocks=flocks)
    with pytest.raises(LockTimeoutError) as caught:
        lock.acquire(timeout=budget)
    assert (caught.value.timeout, flocks.tries, clock.pauses, flocks.closed) == (budget, 1, [], [STUB_FD])


def test_release_by_a_thread_that_does_not_hold_it_is_refused(tmp_path: Path):
    lock = ProcessLock(tmp_path / "board.lock")
    with pytest.raises(RuntimeError):
        lock.release()
    failures: list[BaseException] = []

    def stray_release() -> None:
        try:
            lock.release()
        except BaseException as error:
            failures.append(error)

    with lock:
        worker = threading.Thread(target=stray_release)
        worker.start()
        worker.join(HANG_GUARD)
        assert not worker.is_alive()
        assert len(failures) == 1 and isinstance(failures[0], RuntimeError)
        assert probe(lock.path) == "busy"
    assert probe(lock.path) == "free"


def _raise_in_a_nested_body(lock: ProcessLock) -> None:
    with lock:
        with lock:
            raise KeyError("boom")


def test_an_exception_in_the_body_releases_both_layers(tmp_path: Path):
    local = threading.RLock()
    lock = ProcessLock(tmp_path / "board.lock", local=local)
    with pytest.raises(KeyError):
        _raise_in_a_nested_body(lock)
    assert probe(lock.path) == "free"
    assert free_to_another_thread(local)
    lock.acquire(timeout=0)
    lock.release()


def test_a_flock_failure_releases_the_in_process_layer(tmp_path: Path):
    local = threading.RLock()
    lock = ProcessLock(tmp_path / "missing" / "x.lock", local=local)
    with pytest.raises(FileNotFoundError):
        lock.acquire(timeout=0)
    assert free_to_another_thread(local)
    assert not (tmp_path / "missing").exists()


def test_a_child_of_the_holder_does_not_keep_the_lock(tmp_path: Path):
    lock = ProcessLock(tmp_path / "git.lock")
    child = None
    try:
        with lock:
            child = idle_child()
        assert child.poll() is None
        assert probe(lock.path) == "free"
    finally:
        if child is not None:
            reap(child)
