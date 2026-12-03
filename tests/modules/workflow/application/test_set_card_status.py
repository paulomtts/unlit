"""Integration: a card's status written on the board and rolled up its ancestors, answered as a result through the
controller."""

from pathlib import Path

import pytest

from tests.fakes.fake_board_port import FakeBoardPort
from tests.modules.workflow.application.helpers import step_parts
from unlit.modules.workflow.contract import BoardFailed, CardStatusSet, SetCardStatus, StepRefused
from unlit.modules.workflow.domain.errors import BoardLockError

REPO = Path("/abs/repo")
MILESTONE, STORY, FINISHED, OPEN = "milestone-1", "story-1", "subtask-1", "subtask-2"


def a_board() -> FakeBoardPort:
    board = FakeBoardPort()
    board.add_card("Milestone", card_id=MILESTONE, status="in_progress")
    board.add_card("Story", parent_id=MILESTONE, card_id=STORY, status="in_progress")
    board.add_card("Finished subtask", parent_id=STORY, card_id=FINISHED, status="done")
    board.add_card("Open subtask", parent_id=STORY, card_id=OPEN, status="in_progress")
    return board


@pytest.mark.parametrize("given, when, then, writes, locked", [
    pytest.param(a_board(), SetCardStatus(REPO, OPEN, "done"), CardStatusSet(OPEN, "done"),
                 [("set_status", OPEN, "done"), ("set_status", STORY, "done"), ("set_status", MILESTONE, "done")], [REPO],
                 id="a status is written and rolled up to the milestone"),
    pytest.param(a_board(), SetCardStatus(REPO, "no-such-card", "done"),
                 BoardFailed("no card, issue, or document with id no-such-card"), [], [REPO],
                 id="an unknown card is a board failure"),
    pytest.param(a_board(), SetCardStatus(Path("repo"), OPEN, "done"),
                 StepRefused("set_card_status needs an absolute path for repo, got PosixPath('repo')"), [], [],
                 id="a relative repo is refused before the board"),
])
def test_set_card_status(given, when, then, writes, locked):
    parts = step_parts(board=given)

    assert (parts.controller.set_card_status(when), given.writes, given.lock_dirs) == (then, writes, locked)


def test_a_lock_not_taken_propagates():
    board = a_board()
    board.lock_error = BoardLockError("the board's write lock is held by another holder", kind="LockTimeoutError")

    with pytest.raises(BoardLockError) as raised:
        step_parts(board=board).controller.set_card_status(SetCardStatus(REPO, OPEN, "done"))

    assert (raised.value is board.lock_error, board.writes) == (True, [])
