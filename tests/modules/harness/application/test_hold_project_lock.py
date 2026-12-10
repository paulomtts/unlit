"""Use case: take a project lock and hand the caller a hold to leave with `with`."""
import threading
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager, nullcontext
from pathlib import Path
from unittest.mock import ANY

import pytest

from tests.fakes.edges import DATA, REPO
from tests.modules.harness.application.wired import controller, on_disk, wired
from unlit.kernel.logic.project_digest import project_digest
from unlit.modules.harness.contract import HoldProjectLock, HoldProjectLockResult, LockHeld, LockRefused, LockTimedOut

LOCKS = DATA / "unlit" / "locks"
JOIN = 5.0


def lock(name: str) -> Path:
    """The lock file of project `REPO` and `name`."""
    return LOCKS / f"{project_digest(REPO.resolve())}.{name}.lock"


def raise_in_the_body(handle: AbstractContextManager[None]) -> None:
    """Enter `handle` and raise `ValueError("body")` inside it."""
    with handle:
        raise ValueError("body")


def run_the_body(handle: AbstractContextManager[None]) -> None:
    """Enter `handle`; the body fails the test if it ever runs."""
    with handle:
        pytest.fail("the body ran on a used handle")


def released(result: HoldProjectLockResult) -> HoldProjectLockResult:
    """`result`, after its hold was entered and left when it is a `LockHeld`."""
    if isinstance(result, LockHeld):
        with result.lock:
            pass
    return result


def ask(name: str, repo: Path = REPO) -> HoldProjectLockResult:
    """What a new wired controller answers for lock `name` of `repo`, waiting 0 s."""
    return controller().hold_project_lock(HoldProjectLock(repo, name, 0))


def elsewhere(name: str) -> HoldProjectLockResult:
    """What `ask(name)` answers on another thread; a hold it gets is released on that thread before it ends."""
    answers: list[HoldProjectLockResult] = []
    thread = threading.Thread(target=lambda: answers.append(released(ask(name))))
    thread.start()
    thread.join(timeout=JOIN)
    assert not thread.is_alive()
    return answers[0]


@contextmanager
def held_elsewhere(name: str) -> Iterator[None]:
    """Another thread holds lock `name` of `REPO`, through its own wired controller, for the body; it releases the
    lock there and ends before this returns."""
    answers: list[HoldProjectLockResult] = []
    held, leave = threading.Event(), threading.Event()

    def hold() -> None:
        result = ask(name)
        answers.append(result)
        if isinstance(result, LockHeld):
            with result.lock:
                held.set()
                leave.wait(timeout=JOIN)
        held.set()

    thread = threading.Thread(target=hold)
    thread.start()
    try:
        assert held.wait(timeout=JOIN)
        assert answers == [LockHeld(ANY)]
        yield
    finally:
        leave.set()
        thread.join(timeout=JOIN)
        assert not thread.is_alive()


@contextmanager
def held_here(name: str) -> Iterator[None]:
    """This thread holds lock `name` of `REPO`, through a wired controller, for the body."""
    result = ask(name)
    assert result == LockHeld(ANY)
    with result.lock:
        yield


@contextmanager
def unopenable(name: str) -> Iterator[None]:
    """The lock file of `REPO` and `name` exists with mode 0."""
    wired(logs={lock(name): ""})
    lock(name).chmod(0)
    yield


@contextmanager
def a_file_where_the_data_folder_goes() -> Iterator[None]:
    """A regular file stands at `DATA / "unlit"`, where the locks folder's parent must be made."""
    wired(logs={DATA / "unlit": ""})
    yield


def order(asked: str, holding: str) -> str:
    """The message of a `LockOrderError` for lock `asked` of `REPO` while this thread holds lock `holding` of `REPO`."""
    return f"{lock(asked)}: this thread already holds ['{lock(holding)}']"


def answered(
    given: Callable[[], AbstractContextManager[None]], when: HoldProjectLock
) -> tuple[HoldProjectLockResult, tuple[bool, HoldProjectLockResult]]:
    """Inside `given()`: what a new wired controller answers for `when`, then, while that answer stands, whether the lock
    file of `when.name` exists and what `elsewhere(when.name)` answers. A hold `when` got is left before this returns."""
    with given():
        result = controller().hold_project_lock(when)
        try:
            return result, (lock(when.name).exists(), elsewhere(when.name))
        finally:
            released(result)


@pytest.mark.parametrize("given, when, then, after", [
    pytest.param(
        nullcontext, HoldProjectLock(REPO, "board"), LockHeld(ANY), (True, LockTimedOut(lock("board"), 0)),
        id="a free lock is held",
    ),
    pytest.param(
        nullcontext, HoldProjectLock(REPO, "git", 2.5), LockHeld(ANY), (True, LockTimedOut(lock("git"), 0)),
        id="the wait is passed as given",
    ),
    pytest.param(
        nullcontext, HoldProjectLock(REPO, "git", 0), LockHeld(ANY), (True, LockTimedOut(lock("git"), 0)),
        id="a zero wait is passed as given",
    ),
    pytest.param(
        lambda: held_elsewhere("board"), HoldProjectLock(REPO, "board", 0), LockTimedOut(lock("board"), 0),
        (True, LockTimedOut(lock("board"), 0)), id="a lock held past the wait times out",
    ),
    pytest.param(
        lambda: held_here("board"), HoldProjectLock(REPO, "git"), LockRefused("LockOrderError", order("git", "board")),
        (False, LockHeld(ANY)), id="a different lock already held is refused",
    ),
    pytest.param(
        lambda: unopenable("board"), HoldProjectLock(REPO, "board"),
        LockRefused("PermissionError", f"[Errno 13] Permission denied: '{lock('board')}'"),
        (True, LockRefused("PermissionError", f"[Errno 13] Permission denied: '{lock('board')}'")),
        id="a lock file that cannot be opened is refused",
    ),
    pytest.param(
        a_file_where_the_data_folder_goes, HoldProjectLock(REPO, "board"),
        LockRefused("NotADirectoryError", f"[Errno 20] Not a directory: '{LOCKS}'"),
        (False, LockRefused("NotADirectoryError", f"[Errno 20] Not a directory: '{LOCKS}'")),
        id="a locks folder that cannot be made is refused",
    ),
])
def test_hold_project_lock(given, when, then, after):
    assert answered(given, when) == (then, after)


@pytest.mark.parametrize("name", [
    pytest.param("", id="empty"),
    pytest.param(".", id="dot"),
    pytest.param("..", id="dot-dot"),
    pytest.param("a/b", id="a slash"),
    pytest.param("../x", id="a climb out of the locks folder"),
    pytest.param("a\0b", id="a NUL"),
])
def test_a_name_that_is_not_one_path_component_is_refused_before_the_port_is_asked(name):
    result = controller().hold_project_lock(HoldProjectLock(REPO, name))
    assert (result, on_disk(LOCKS)) == (LockRefused("UnsafeNameError", f"{name!r} is not a single path component"), None)


def test_leaving_the_held_lock_releases_it_once():
    harness = controller()
    result = harness.hold_project_lock(HoldProjectLock(REPO, "board"))
    assert isinstance(result, LockHeld)
    with result.lock as bound:
        inside = harness.hold_project_lock(HoldProjectLock(REPO, "git"))
    after = released(harness.hold_project_lock(HoldProjectLock(REPO, "git")))
    assert (bound, inside, after) == (None, LockRefused("LockOrderError", order("git", "board")), LockHeld(ANY))


def test_an_exception_in_the_body_propagates_and_releases_the_hold():
    result = controller().hold_project_lock(HoldProjectLock(REPO, "board"))
    assert isinstance(result, LockHeld)
    with pytest.raises(ValueError, match="body"):
        raise_in_the_body(result.lock)
    assert elsewhere("board") == LockHeld(ANY)


def test_a_handle_entered_twice_raises_and_takes_nothing():
    result = controller().hold_project_lock(HoldProjectLock(REPO, "board"))
    assert isinstance(result, LockHeld)
    with result.lock:
        pass
    with pytest.raises(RuntimeError):
        run_the_body(result.lock)
    assert elsewhere("board") == LockHeld(ANY)


def test_an_error_the_controller_does_not_handle_propagates():
    with pytest.raises(ValueError, match="embedded null"):
        controller().hold_project_lock(HoldProjectLock(REPO / "a\0b", "board"))
    assert on_disk(LOCKS) == {}
