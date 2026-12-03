"""Use case: take a project lock and hand the caller a hold to leave with `with`."""
from contextlib import AbstractContextManager
from pathlib import Path
from unittest.mock import ANY

import pytest

from tests.fakes.fake_project_locks import FakeProjectLocks
from tests.modules.harness.application.helpers import controller
from unlit.modules.harness.contract import HoldProjectLock, LockHeld, LockRefused, LockTimedOut
from unlit.modules.harness.domain.errors import LockOrderError, LockTimeoutError

REPO = Path("/r")
LOCK_FILE = Path("/d/locks/x.board.lock")
ORDER = "/d/locks/x.git.lock: this thread already holds ['/d/locks/x.board.lock']"


def raise_in_the_body(handle: AbstractContextManager[None]) -> None:
    """Enter `handle` and raise `ValueError("body")` inside it."""
    with handle:
        raise ValueError("body")


def run_the_body(handle: AbstractContextManager[None]) -> None:
    """Enter `handle`; the body fails the test if it ever runs."""
    with handle:
        pytest.fail("the body ran on a used handle")


@pytest.mark.parametrize("given, when, then, holds", [
    pytest.param(None, HoldProjectLock(REPO, "board"), LockHeld(ANY), [(REPO, "board", None)], id="a free lock is held"),
    pytest.param(
        None, HoldProjectLock(REPO, "git", 2.5), LockHeld(ANY), [(REPO, "git", 2.5)], id="the wait is passed as given",
    ),
    pytest.param(None, HoldProjectLock(REPO, "git", 0), LockHeld(ANY), [(REPO, "git", 0)], id="a zero wait is passed as given"),
    pytest.param(
        LockTimeoutError(LOCK_FILE, 2.5), HoldProjectLock(REPO, "board", 2.5), LockTimedOut(LOCK_FILE, 2.5),
        [(REPO, "board", 2.5)], id="a lock held past the wait times out",
    ),
    pytest.param(
        LockTimeoutError(LOCK_FILE, 600.0), HoldProjectLock(REPO, "board"), LockTimedOut(LOCK_FILE, 600.0),
        [(REPO, "board", None)], id="a default wait that runs out reports the wait the lock used",
    ),
    pytest.param(
        LockOrderError(ORDER), HoldProjectLock(REPO, "git"), LockRefused("LockOrderError", ORDER), [(REPO, "git", None)],
        id="a different lock already held is refused",
    ),
    pytest.param(
        PermissionError(13, "denied"), HoldProjectLock(REPO, "board"), LockRefused("PermissionError", "[Errno 13] denied"),
        [(REPO, "board", None)], id="a lock file that cannot be opened is refused",
    ),
    pytest.param(
        NotADirectoryError(20, "Not a directory"), HoldProjectLock(REPO, "board"),
        LockRefused("NotADirectoryError", "[Errno 20] Not a directory"), [(REPO, "board", None)],
        id="a locks folder that cannot be made is refused",
    ),
])
def test_hold_project_lock(given, when, then, holds):
    locks = FakeProjectLocks(given)
    result = controller(locks=locks).hold_project_lock(when)
    assert (result, locks.holds) == (then, holds)


@pytest.mark.parametrize("name", [
    pytest.param("", id="empty"),
    pytest.param(".", id="dot"),
    pytest.param("..", id="dot-dot"),
    pytest.param("a/b", id="a slash"),
    pytest.param("../x", id="a climb out of the locks folder"),
    pytest.param("a\0b", id="a NUL"),
])
def test_a_name_that_is_not_one_path_component_is_refused_before_the_port_is_asked(name):
    locks = FakeProjectLocks()
    result = controller(locks=locks).hold_project_lock(HoldProjectLock(REPO, name))
    assert (result, locks.holds) == (LockRefused("UnsafeNameError", f"{name!r} is not a single path component"), [])


def test_leaving_the_held_lock_releases_it_once():
    locks = FakeProjectLocks()
    result = controller(locks=locks).hold_project_lock(HoldProjectLock(REPO, "board"))
    assert isinstance(result, LockHeld)
    with result.lock as bound:
        inside = (locks.entered, locks.released)
    assert (bound, inside, locks.entered, locks.released) == (None, (1, 0), 1, 1)


def test_an_exception_in_the_body_propagates_and_releases_the_hold():
    locks = FakeProjectLocks()
    result = controller(locks=locks).hold_project_lock(HoldProjectLock(REPO, "board"))
    assert isinstance(result, LockHeld)
    with pytest.raises(ValueError, match="body"):
        raise_in_the_body(result.lock)
    assert locks.released == 1


def test_a_handle_entered_twice_raises_and_takes_nothing():
    locks = FakeProjectLocks()
    result = controller(locks=locks).hold_project_lock(HoldProjectLock(REPO, "board"))
    assert isinstance(result, LockHeld)
    with result.lock:
        pass
    with pytest.raises(RuntimeError):
        run_the_body(result.lock)
    assert (locks.entered, locks.released) == (1, 1)


def test_an_error_the_controller_does_not_handle_propagates():
    locks = FakeProjectLocks(KeyError("boom"))
    with pytest.raises(KeyError, match="boom"):
        controller(locks=locks).hold_project_lock(HoldProjectLock(REPO, "board"))
