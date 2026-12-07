"""Unit: `ProcessLock` and `ProcessLocks` serialise the threads of this process and other processes on one lock file,
with the clock and the sleeper injected."""
import hashlib
import threading
from pathlib import Path

import pytest

from tests.modules.harness.adapters.lock_children import (
    HANG_GUARD,
    FakeTime,
    free_to_another_thread,
    hold,
    idle_child,
    let_go,
    lock_path_from,
    probe,
    reap,
)
from unlit.infra.files import LocalFiles
from unlit.modules.harness.adapters.process_lock import LOCK_TIMEOUT_SECONDS, ProcessLock, ProcessLocks
from unlit.modules.harness.domain.errors import LockOrderError, LockTimeoutError

VECTOR = "5b6e8e2d129e523b4fabf8a73dcdc18cb7f253565385fd9e6e5c0888ba865785.git.lock"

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


@pytest.mark.parametrize("budget", [0, -1])
def test_a_zero_or_negative_budget_does_not_wait_for_another_thread(tmp_path: Path, budget: float):
    lock = ProcessLock(tmp_path / "board.lock")
    outcome: list[object] = []

    def contend() -> None:
        try:
            lock.acquire(timeout=budget)
        except LockTimeoutError as error:
            outcome.append(error.timeout)
        else:
            lock.release()
            outcome.append("acquired")

    with lock:
        worker = threading.Thread(target=contend, daemon=True)
        worker.start()
        worker.join(HANG_GUARD)
        assert not worker.is_alive()
    assert outcome == [budget]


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


def _dirs(tmp_path: Path) -> tuple[Path, Path]:
    repo = tmp_path / "repo"
    repo.mkdir()
    return tmp_path / "data", repo


def test_a_lock_held_by_another_process_times_out_then_is_acquired(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    child = hold(data, repo, "git")
    try:
        lock = ProcessLocks(data).lock(repo, "git")
        with pytest.raises(LockTimeoutError) as caught:
            lock.acquire(timeout=0)
        assert caught.value.path == lock.path
        let_go(child)
        lock.acquire(timeout=0)
        lock.release()
    finally:
        reap(child)


def test_a_killed_holder_releases_the_lock(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    child = hold(data, repo, "board")
    try:
        child.kill()
        child.wait()
        lock = ProcessLocks(data).lock(repo, "board")
        lock.acquire(timeout=0)
        lock.release()
    finally:
        reap(child)


def test_two_threads_serialise_on_the_in_process_layer(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    lock = ProcessLocks(data).lock(repo, "board")
    events: list[str] = []
    failures: list[BaseException] = []
    refused = threading.Event()

    def second() -> None:
        try:
            try:
                lock.acquire(timeout=0)
            except LockTimeoutError:
                events.append("second refused")
            else:
                lock.release()
                events.append("second got it while the first held it")
            refused.set()
            lock.acquire()
            events.append("second acquired")
            assert probe(lock.path) == "busy"
            lock.release()
        except BaseException as error:
            failures.append(error)
            refused.set()

    lock.acquire()
    worker = threading.Thread(target=second)
    worker.start()
    assert refused.wait(HANG_GUARD)
    events.append("first releasing")
    lock.release()
    worker.join(HANG_GUARD)
    assert not worker.is_alive()
    assert failures == []
    assert events == ["second refused", "first releasing", "second acquired"]
    assert probe(lock.path) == "free"


def test_holding_one_project_lock_and_asking_for_another_is_refused(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    board_local = threading.RLock()
    git = ProcessLocks(data).lock(repo, "git")
    board = ProcessLocks(data).lock(repo, "board", local=board_local)
    with git:
        with pytest.raises(LockOrderError) as caught:
            board.acquire()
        assert str(git.path) in str(caught.value)
        assert probe(board.path) == "free"
        assert free_to_another_thread(board_local)
    board.acquire(timeout=0)
    board.release()


def test_the_lock_file_is_under_the_data_folder_not_the_repository(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    with ProcessLocks(data).lock(repo, "board") as lock:
        pass
    assert lock.path.exists()
    assert lock.path.is_relative_to(data / "locks")
    assert not lock.path.is_relative_to(repo)
    assert list(repo.iterdir()) == []


def test_a_timeout_releases_the_in_process_layer(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    local = threading.RLock()
    child = hold(data, repo, "git")
    try:
        lock = ProcessLocks(data).lock(repo, "git", local=local)
        with pytest.raises(LockTimeoutError):
            lock.acquire(timeout=0)
        assert free_to_another_thread(local)
        let_go(child)
        lock.acquire(timeout=0)
        lock.release()
    finally:
        reap(child)


def test_a_positive_timeout_polls_until_it_runs_out(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    clock = FakeTime()
    local = threading.RLock()
    child = hold(data, repo, "git")
    try:
        lock = ProcessLocks(data, monotonic=clock.monotonic, sleep=clock.sleep).lock(repo, "git", local=local)
        with pytest.raises(LockTimeoutError) as caught:
            lock.acquire(timeout=0.2)
        assert (caught.value.path, caught.value.timeout) == (lock.path, 0.2)
        assert clock.pauses == pytest.approx([0.05, 0.1, 0.05])
        assert free_to_another_thread(local)
    finally:
        reap(child)


def test_a_positive_timeout_retries_and_gets_the_lock_once_it_is_freed(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    child = hold(data, repo, "git")
    try:
        clock = FakeTime(on_sleep=lambda: let_go(child))
        lock = ProcessLocks(data, monotonic=clock.monotonic, sleep=clock.sleep).lock(repo, "git")
        lock.acquire(timeout=30)
        lock.release()
        assert clock.pauses == [0.05]
    finally:
        reap(child)


def test_the_instance_timeout_applies_when_acquire_gets_none(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    child = hold(data, repo, "git")
    try:
        lock = ProcessLock(ProcessLocks(data).lock(repo, "git").path, timeout=0)
        with pytest.raises(LockTimeoutError) as caught:
            lock.acquire()
        assert caught.value.timeout == 0
    finally:
        reap(child)


def test_an_interrupted_wait_closes_the_file_and_frees_both_layers(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    local = threading.RLock()

    def interrupt() -> None:
        raise KeyboardInterrupt

    clock = FakeTime(on_sleep=interrupt)
    child = hold(data, repo, "git")
    try:
        lock = ProcessLocks(data, monotonic=clock.monotonic, sleep=clock.sleep).lock(repo, "git", local=local)
        with pytest.raises(KeyboardInterrupt):
            lock.acquire(timeout=5)
        assert free_to_another_thread(local)
        let_go(child)
        assert probe(lock.path) == "free"
    finally:
        reap(child)


def test_one_object_per_real_path(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    (repo / "sub").mkdir()
    link = tmp_path / "link"
    link.symlink_to(repo)
    locks = ProcessLocks(data)
    lock = locks.lock(repo, "board")
    assert locks.lock(repo, "board") is lock
    assert locks.lock(link, "board") is lock
    assert locks.lock(repo / "sub" / "..", "board") is lock
    assert locks.lock(repo, "git") is not lock
    digest = hashlib.sha256(str(LocalFiles().real_path(repo)).encode()).hexdigest()
    assert lock.path == data / "locks" / f"{digest}.board.lock"
    with locks.lock(repo, "board"):
        with locks.lock(link, "board"):
            assert probe(lock.path) == "busy"
    assert probe(lock.path) == "free"


def test_two_registries_share_one_object_per_file(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    assert ProcessLocks(data).lock(repo, "git") is ProcessLocks(data).lock(repo, "git")


def test_a_relative_spelling_names_the_same_file(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    assert lock_path_from(tmp_path, data, "repo", "git") == ProcessLocks(data).lock(repo, "git").path


def test_the_file_name_matches_a_fixed_vector(tmp_path: Path):
    assert ProcessLocks(tmp_path / "data").lock(Path("/nonexistent/repo"), "git").path.name == VECTOR


def test_lock_makes_the_folder_but_not_the_file(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    assert not (data / "locks").exists()
    lock = ProcessLocks(data).lock(repo, "git")
    assert (data / "locks").is_dir()
    assert not lock.path.exists()


def test_concurrent_first_lookups_all_get_the_same_object(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    data, repo = _dirs(tmp_path)
    lanes = 8
    arrived = threading.Barrier(lanes)
    building = ProcessLock.__init__

    def met(root: Path) -> Path:
        arrived.wait(HANG_GUARD)
        return LocalFiles().real_path(root)

    def slow(self: ProcessLock, *args: object, **kwargs: object) -> None:
        threading.Event().wait(0.05)
        building(self, *args, **kwargs)

    monkeypatch.setattr(ProcessLock, "__init__", slow)
    locks = ProcessLocks(data, real_path=met)
    found: list[ProcessLock] = []
    workers = [threading.Thread(target=lambda: found.append(locks.lock(repo, "git"))) for _ in range(lanes)]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join(HANG_GUARD)

    assert (len(found), len({id(each) for each in found})) == (lanes, 1)


def test_the_file_differs_per_name_and_per_root(tmp_path: Path):
    data = tmp_path / "data"
    one, two = tmp_path / "repo1", tmp_path / "repo2"
    one.mkdir()
    two.mkdir()
    locks = ProcessLocks(data)
    assert locks.lock(one, "board").path != locks.lock(one, "git").path
    assert locks.lock(one, "git").path != locks.lock(two, "git").path
    assert locks.lock(one, "git").path == ProcessLocks(data).lock(one, "git").path


def test_lock_refuses_a_different_local_for_a_registered_file(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    local = threading.RLock()
    locks = ProcessLocks(data)
    lock = locks.lock(repo, "board", local=local)
    assert locks.lock(repo, "board", local=local) is lock
    assert locks.lock(repo, "board") is lock
    with pytest.raises(ValueError, match="board.lock"):
        locks.lock(repo, "board", local=threading.RLock())


def test_lock_refuses_an_explicit_local_after_a_default_one(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    locks = ProcessLocks(data)
    locks.lock(repo, "git")
    with pytest.raises(ValueError, match="git.lock"):
        locks.lock(repo, "git", local=threading.RLock())


def test_a_file_where_the_locks_folder_must_be_raises(tmp_path: Path):
    data, repo = _dirs(tmp_path)
    data.mkdir()
    (data / "locks").write_text("in the way")
    with pytest.raises(FileExistsError):
        ProcessLocks(data).lock(repo, "git")
