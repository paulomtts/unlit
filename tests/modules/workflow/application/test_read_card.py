"""Integration: one card of the board of an absolute repository, read through the controller and answered as a
result."""

from pathlib import Path
from uuid import UUID

import pytest

from tests.fakes.edges import NOW, SANDBOX
from tests.modules.workflow.application.wired import REPO, lock_path, wired
from unlit.modules.workflow.contract import BoardRefused, Card, CardRead, ReadCard, StepRefused

STORY, PREREQUISITE, SUBTASK, ABSENT = (str(UUID(int=number)) for number in range(201, 205))
CARDS = (
    Card(id=STORY, title="Story", status="in_progress"),
    Card(id=PREREQUISITE, title="Prerequisite", status="todo", parent_id=STORY),
    Card(id=SUBTASK, title="Subtask", status="todo", parent_id=STORY, blocked_by=[PREREQUISITE]),
)
SHOWN = Card(
    id=SUBTASK, title="Subtask", status="blocked", parent_id=STORY, blocked_by=[PREREQUISITE], created_at=NOW.isoformat()
)
ELSEWHERE = SANDBOX / "elsewhere"


@pytest.mark.parametrize("given, when, then", [
    pytest.param(CARDS, ReadCard(REPO, SUBTASK), CardRead(SHOWN),
                 id="a card is read as the board shows it, its derived status included"),
    pytest.param(CARDS, ReadCard(str(REPO), SUBTASK), CardRead(SHOWN), id="an absolute repo given as text is read too"),
    pytest.param(CARDS, ReadCard(REPO, ABSENT),
                 BoardRefused(f"no card, issue, or document with id {ABSENT}", "CardNotFoundError"),
                 id="an unknown card is refused with the board's message and type"),
    pytest.param(CARDS, ReadCard(ELSEWHERE, SUBTASK),
                 BoardRefused(f"no registered project at or above {ELSEWHERE}; run `unlit init` there", "ProjectNotFoundError"),
                 id="a folder with no project is refused with the board's message and type"),
    pytest.param(CARDS, ReadCard(Path(f"{REPO} "), SUBTASK),
                 BoardRefused(f"no registered project at or above {REPO} ; run `unlit init` there", "ProjectNotFoundError"),
                 id="a folder whose name ends in a space is not read as the folder without it"),
    pytest.param(CARDS, ReadCard(Path("repo"), SUBTASK),
                 StepRefused("read_card needs an absolute path for repo, got PosixPath('repo')"),
                 id="a relative repo is refused before the board"),
    pytest.param(CARDS, ReadCard("  ", SUBTASK), StepRefused("read_card needs an absolute path for repo, got '  '"),
                 id="a blank repo is refused before the board"),
    pytest.param(CARDS, ReadCard(None, SUBTASK), StepRefused("read_card needs an absolute path for repo, got None"),
                 id="a repo that is no path is refused before the board"),
])
def test_read_card(given, when, then):
    w = wired(cards=given)

    assert w.workflow.read_card(when) == then


def test_a_read_takes_no_board_lock():
    w = wired(cards=CARDS)
    board_lock = lock_path(REPO, "board")
    for path in board_lock.parent.glob("*.board.lock"):
        path.unlink()

    result = w.workflow.read_card(ReadCard(REPO, SUBTASK))

    assert (result, sorted(board_lock.parent.glob("*.board.lock"))) == (CardRead(SHOWN), [])
