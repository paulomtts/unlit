"""Integration: the board's write lock of an absolute repository held through the controller, answered as a result that
already holds it, and released when the caller leaves it."""

from collections.abc import Callable
from contextlib import AbstractContextManager, nullcontext
from pathlib import Path
from uuid import UUID

import pytest

from tests.modules.workflow.application.wired import REPO, Wired, lock_free, lock_path, no_wait_lock, wired
from unlit.modules.workflow.contract import (
    BoardLockHeld,
    BoardLockRefused,
    Card,
    HoldBoardLock,
    HoldBoardLockResult,
    StepRefused,
)

CARD = str(UUID(int=451))
CARDS = (Card(id=CARD, title="Card", status="todo"),)
BOARD_LOCK = lock_path(REPO, "board")
ORDER_REFUSAL = f"{BOARD_LOCK}: this thread already holds {[str(lock_path(REPO))]}"


class Thrown(Exception):
    """An exception raised by a test inside a held block."""


def nothing(w: Wired) -> AbstractContextManager[object]:
    """Holds nothing for the block."""
    return nullcontext()


def git_lock(w: Wired) -> AbstractContextManager[object]:
    """Holds the repository's git lock on this thread for the block."""
    return no_wait_lock(w).held(str(REPO))


def unlocked() -> Wired:
    """The wired program with `CARDS` on its board and no board lock file on disk, so a file there later is a lock asked
    for since."""
    w = wired(cards=CARDS)
    BOARD_LOCK.unlink(missing_ok=True)
    return w


def observed(result: HoldBoardLockResult) -> tuple[object, bool, bool, bool]:
    """`(answer, the board lock file exists, the board lock free while the answer is held, free once it is left)`:
    `answer` is the class `BoardLockHeld` for a held lock, which is entered and left here, and `result` itself
    otherwise."""
    made = BOARD_LOCK.exists()
    if isinstance(result, BoardLockHeld):
        with result.lock:
            inside = lock_free(REPO, "board")
        return BoardLockHeld, made, inside, lock_free(REPO, "board")
    return result, made, lock_free(REPO, "board"), lock_free(REPO, "board")


@pytest.mark.parametrize("given, when, then, made, free", [
    pytest.param(nothing, HoldBoardLock(REPO), BoardLockHeld, True, (False, True),
                 id="the lock is held until the block is left"),
    pytest.param(git_lock, HoldBoardLock(REPO), BoardLockRefused("LockOrderError", ORDER_REFUSAL), False, (True, True),
                 id="a lock not taken is refused and holds nothing"),
    pytest.param(nothing, HoldBoardLock(Path("repo")),
                 StepRefused("hold_board_lock needs an absolute path for repo, got PosixPath('repo')"), False, (True, True),
                 id="a relative repo is refused before the lock"),
    pytest.param(nothing, HoldBoardLock(None),
                 StepRefused("hold_board_lock needs an absolute path for repo, got None"), False, (True, True),
                 id="a repo that is no path is refused before the lock"),
])
def test_hold_board_lock(
    given: Callable[[Wired], AbstractContextManager[object]], when, then, made, free,
):
    w = unlocked()

    with given(w):
        seen = observed(w.workflow.hold_board_lock(when))

    assert seen == (then, made, *free)


def test_leaving_the_block_frees_the_lock():
    w = wired(cards=CARDS)

    held = w.workflow.hold_board_lock(HoldBoardLock(REPO))

    assert isinstance(held, BoardLockHeld)
    with held.lock:
        assert lock_free(REPO, "board") is False
    assert lock_free(REPO, "board") is True


def test_an_exception_inside_the_block_goes_on_and_frees_the_lock():
    w = wired(cards=CARDS)
    thrown = Thrown("inside")

    held = w.workflow.hold_board_lock(HoldBoardLock(REPO))

    assert isinstance(held, BoardLockHeld)
    with pytest.raises(Thrown) as raised, held.lock:
        raise thrown
    assert (raised.value is thrown, lock_free(REPO, "board")) == (True, True)


def test_the_lock_is_reentrant_on_the_asking_thread():
    w = wired(cards=CARDS)

    outer = w.workflow.hold_board_lock(HoldBoardLock(REPO))

    assert isinstance(outer, BoardLockHeld)
    with outer.lock:
        inner = w.workflow.hold_board_lock(HoldBoardLock(REPO))
        assert isinstance(inner, BoardLockHeld)
        with inner.lock:
            pass
        free_after_inner = lock_free(REPO, "board")
    assert (free_after_inner, lock_free(REPO, "board")) == (False, True)


def test_the_lock_can_be_held_again_once_left():
    w = wired(cards=CARDS)
    first = w.workflow.hold_board_lock(HoldBoardLock(REPO))
    assert isinstance(first, BoardLockHeld)
    with first.lock:
        pass

    second = w.workflow.hold_board_lock(HoldBoardLock(REPO))

    assert isinstance(second, BoardLockHeld)
    with second.lock:
        assert lock_free(REPO, "board") is False
    assert lock_free(REPO, "board") is True


def test_an_absolute_repo_given_as_text_is_held():
    w = wired(cards=CARDS)

    held = w.workflow.hold_board_lock(HoldBoardLock(str(REPO)))

    assert isinstance(held, BoardLockHeld)
    with held.lock:
        assert lock_free(REPO, "board") is False
    assert lock_free(REPO, "board") is True
