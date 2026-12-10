"""Integration: a card's status written on the board and rolled up its ancestors, answered as a result through the
controller."""

from collections.abc import Iterable
from pathlib import Path
from uuid import UUID

import pytest

from tests.modules.workflow.application.wired import REPO, Wired, lock_path, no_wait_lock, wired
from unlit.modules.workflow.contract import BoardFailed, Card, CardStatusSet, SetCardStatus, StepRefused
from unlit.modules.workflow.domain.errors import BoardLockError

MILESTONE, STORY, FINISHED, OPEN = (str(UUID(int=number)) for number in range(101, 105))
CARDS = (
    Card(id=MILESTONE, title="Milestone", status="in_progress"),
    Card(id=STORY, title="Story", status="in_progress", parent_id=MILESTONE),
    Card(id=FINISHED, title="Finished subtask", status="done", parent_id=STORY),
    Card(id=OPEN, title="Open subtask", status="in_progress", parent_id=STORY),
)
AS_GIVEN = {card.id: card.status for card in CARDS}
BOARD_LOCK = lock_path(REPO, "board")


def statuses(w: Wired) -> dict[str, str]:
    """The status the real board shows for each of `CARDS`, by card id."""
    return {card.id: w.app.workflow_board.show(card.id, repo_dir=REPO).status for card in CARDS}


def board_locks() -> list[Path]:
    """The board lock files on disk, of whichever repository."""
    return sorted(BOARD_LOCK.parent.glob("*.board.lock"))


def boarded(cards: Iterable[Card]) -> Wired:
    """The wired program with `cards` on its board and no board lock file left, so a file there later is a lock taken
    since."""
    w = wired(cards=cards)
    for path in board_locks():
        path.unlink()
    return w


@pytest.mark.parametrize("given, when, then, stored, locked", [
    pytest.param(CARDS, SetCardStatus(REPO, OPEN, "done"), CardStatusSet(OPEN, "done"), dict.fromkeys(AS_GIVEN, "done"),
                 [BOARD_LOCK], id="a status is written and rolled up to the milestone"),
    pytest.param(CARDS, SetCardStatus(REPO, "no-such-card", "done"),
                 BoardFailed("no card, issue, or document with id no-such-card"), AS_GIVEN, [BOARD_LOCK],
                 id="an unknown card is a board failure"),
    pytest.param(CARDS, SetCardStatus(Path("repo"), OPEN, "done"),
                 StepRefused("set_card_status needs an absolute path for repo, got PosixPath('repo')"), AS_GIVEN, [],
                 id="a relative repo is refused before the board"),
])
def test_set_card_status(given, when, then, stored, locked):
    w = boarded(given)

    result = w.workflow.set_card_status(when)
    taken = board_locks()

    assert (result, taken, statuses(w)) == (then, locked, stored)


def test_a_lock_not_taken_propagates():
    w = wired(cards=CARDS)

    with no_wait_lock(w).held(str(REPO)), pytest.raises(BoardLockError) as raised:
        w.workflow.set_card_status(SetCardStatus(REPO, OPEN, "done"))

    assert (raised.value.kind, raised.value.message.startswith(f"{BOARD_LOCK}: "), statuses(w)) == (
        "LockOrderError", True, AS_GIVEN)
