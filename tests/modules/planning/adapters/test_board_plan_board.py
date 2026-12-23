from pathlib import Path

import pytest

from unlit.modules.board.contract import (
    Blocker,
    Card,
    CardTree,
    Foreign,
    Grown,
    Missing,
    Outside,
    Owner,
    ShowTree,
    ShowTreeResult,
)
from unlit.modules.planning.adapters.board_plan_board import BoardPlanBoard
from unlit.modules.planning.domain.board_card import BoardCard
from unlit.modules.planning.domain.errors import PlanBoardRefused

REPO = Path("/w/repo")


class _StubBoard:
    """Answers every `tree` with `answer`; keeps each command asked, in order."""

    def __init__(self, answer: ShowTreeResult) -> None:
        self.answer = answer
        self.asked: list[ShowTree] = []

    def tree(self, cmd: ShowTree) -> ShowTreeResult:
        self.asked.append(cmd)
        return self.answer


def _tree(card_id: str, description: str | None = None, *, status: str = "todo", blockers: tuple[Blocker, ...] = (),
          children: tuple[CardTree, ...] = ()) -> CardTree:
    card = Card(id=card_id, title=f"Card {card_id}", description=description, status=status, parent_id=None,
                created_at="2026-01-01T00:00:00+00:00", updated_at="2026-01-01T00:00:00+00:00")
    return CardTree(card=card, status=status, blockers=blockers, children=children)


def _blocker(blocker_id: str, kind: str | None) -> Blocker:
    return Blocker(id=blocker_id, kind=kind, project=None, title=None, status=None, released=False)


def test_every_card_is_listed_a_card_before_those_below_it():
    board = _StubBoard(Grown((
        _tree("r1", "root one", children=(_tree("c1", "child", children=(_tree("g1", "grandchild", status="done"),)),)),
        _tree("r2", None, status="archived"),
    )))

    cards = BoardPlanBoard(board).cards(REPO)

    assert cards == (
        BoardCard("r1", "root one", ()),
        BoardCard("c1", "child", ()),
        BoardCard("g1", "grandchild", ()),
        BoardCard("r2", None, ()),
    )
    assert board.asked == [ShowTree(REPO, None)]


def test_a_card_s_blockers_are_listed_by_id():
    blockers = (_blocker("b1", "card"), _blocker("i1", "issue"), _blocker("gone", None))
    board = _StubBoard(Grown((_tree("c1", "blocked", blockers=blockers),)))

    assert BoardPlanBoard(board).cards(REPO) == (BoardCard("c1", "blocked", ("b1", "i1", "gone")),)


def test_a_folder_outside_every_project_is_refused():
    with pytest.raises(PlanBoardRefused) as refused:
        BoardPlanBoard(_StubBoard(Outside("/w/repo"))).cards(REPO)

    assert refused.value.message == "no registered project at or above /w/repo; run `unlit init` there"


@pytest.mark.parametrize("answer, message", [
    (Missing("c1"), "no card with id c1"),
    (Foreign("c1", Owner("p", "other")), "card c1 belongs to project other"),
])
def test_a_missing_or_foreign_card_is_refused_naming_it(answer, message):
    with pytest.raises(PlanBoardRefused) as refused:
        BoardPlanBoard(_StubBoard(answer)).cards(REPO)

    assert refused.value.message == message
