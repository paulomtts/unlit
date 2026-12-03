"""Unit: `ProcessProjectLocks` hands out a lock already held, as a handle whose `with` neither waits nor takes the lock
again, and whose exit releases one level."""
import threading
from contextlib import AbstractContextManager
from pathlib import Path

import pytest

from tests.modules.harness.adapters.lock_children import HANG_GUARD, FakeTime
from unlit.modules.harness.adapters.process_lock import ProcessLocks
from unlit.modules.harness.adapters.process_project_locks import ProcessProjectLocks
from unlit.modules.harness.domain.errors import LockOrderError, LockTimeoutError

STUB_FD = 7


class GrantingFlocks:
    """A `flock` client that grants every try; it records what it was asked."""

    def __init__(self) -> None:
        self.opened: list[Path] = []
        self.tries = 0
        self.closed: list[int] = []

    def open(self, path: Path) -> int:
        self.opened.append(path)
        return STUB_FD

    def try_lock(self, fd: int) -> bool:
        self.tries += 1
        return True

    def unlock(self, fd: int) -> None:
        self.closed.append(fd)

    def close(self, fd: int) -> None:
        self.closed.append(fd)


class RefusingFlocks:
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


def raise_in_the_body(handle: AbstractContextManager[None]) -> None:
    """Enter `handle` and raise `ValueError("body")` inside it."""
    with handle:
        raise ValueError("body")


def run_the_body(handle: AbstractContextManager[None]) -> None:
    """Enter `handle`; the body fails the test if it ever runs."""
    with handle:
        pytest.fail("the body ran on a used handle")


def from_another_thread(locks: ProcessProjectLocks, root: Path, name: str) -> str:
    """`"held"` when another thread gets the lock with one try (and leaves it at once), `"timed out"` when it does not."""
    outcome: list[str] = []

    def take() -> None:
        try:
            handle = locks.hold(root, name, 0)
        except LockTimeoutError:
            outcome.append("timed out")
        else:
            with handle:
                outcome.append("held")

    worker = threading.Thread(target=take)
    worker.start()
    worker.join(HANG_GUARD)
    assert not worker.is_alive()
    return outcome[0]


def test_a_hold_is_held_until_its_with_block_is_left(tmp_path: Path):
    locks = ProcessProjectLocks(ProcessLocks(tmp_path / "data"))
    root = tmp_path / "repo"
    handle = locks.hold(root, "board", 0)
    with handle as bound:
        inside = from_another_thread(locks, root, "board")
    assert (bound, inside, from_another_thread(locks, root, "board")) == (None, "timed out", "held")


def test_entering_the_handle_does_not_take_the_lock_again(tmp_path: Path):
    clock = FakeTime()
    flocks = GrantingFlocks()
    locks = ProcessProjectLocks(ProcessLocks(tmp_path, monotonic=clock.monotonic, sleep=clock.sleep, flocks=flocks))
    handle = locks.hold(tmp_path / "repo", "board", None)
    after_hold = (flocks.tries, list(flocks.opened), list(clock.pauses))
    with handle:
        after_entry = (flocks.tries, list(flocks.opened), list(clock.pauses))
    assert (after_hold[0], after_entry) == (1, after_hold)
    assert flocks.closed == [STUB_FD]


def test_a_second_hold_on_one_thread_is_one_more_level(tmp_path: Path):
    locks = ProcessProjectLocks(ProcessLocks(tmp_path / "data"))
    root = tmp_path / "repo"
    with locks.hold(root, "git", 0):
        with locks.hold(root, "git", 0):
            pass
        after_inner = from_another_thread(locks, root, "git")
    assert (after_inner, from_another_thread(locks, root, "git")) == ("timed out", "held")


def test_an_exception_in_the_body_frees_the_lock(tmp_path: Path):
    locks = ProcessProjectLocks(ProcessLocks(tmp_path / "data"))
    root = tmp_path / "repo"
    handle = locks.hold(root, "board", 0)
    with pytest.raises(ValueError, match="body"):
        raise_in_the_body(handle)
    assert from_another_thread(locks, root, "board") == "held"


def test_a_timeout_reports_the_wait_and_leaves_nothing_held(tmp_path: Path):
    clock = FakeTime()
    flocks = RefusingFlocks()
    busy = ProcessProjectLocks(
        ProcessLocks(tmp_path / "busy", timeout=3.0, monotonic=clock.monotonic, sleep=clock.sleep, flocks=flocks)
    )
    root = tmp_path / "repo"
    with pytest.raises(LockTimeoutError) as given:
        busy.hold(root, "git", 2.0)
    with pytest.raises(LockTimeoutError) as default:
        busy.hold(root, "git", None)
    assert (given.value.timeout, given.value.path.parent) == (2.0, tmp_path / "busy" / "locks")
    assert default.value.timeout == 3.0
    assert flocks.closed == [STUB_FD, STUB_FD]
    free = ProcessProjectLocks(ProcessLocks(tmp_path / "free"))
    with free.hold(root, "board", 0) as bound:
        pass
    assert bound is None


def test_a_different_lock_while_holding_one_is_refused_and_the_first_stays_held(tmp_path: Path):
    locks = ProcessProjectLocks(ProcessLocks(tmp_path / "data"))
    root = tmp_path / "repo"
    with locks.hold(root, "board", 0):
        with pytest.raises(LockOrderError):
            locks.hold(root, "git", 0)
        still = from_another_thread(locks, root, "board")
    assert (still, from_another_thread(locks, root, "board")) == ("timed out", "held")


def test_a_used_handle_entered_again_raises_and_does_not_take_the_lock(tmp_path: Path):
    locks = ProcessProjectLocks(ProcessLocks(tmp_path / "data"))
    root = tmp_path / "repo"
    handle = locks.hold(root, "board", 0)
    with handle:
        pass
    with pytest.raises(RuntimeError):
        run_the_body(handle)
    assert from_another_thread(locks, root, "board") == "held"
