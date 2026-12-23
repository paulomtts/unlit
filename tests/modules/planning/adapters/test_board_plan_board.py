from pathlib import Path

import pytest

from unlit.modules.board.contract import (
    AddCard,
    AddCardResult,
    Added,
    BlockCard,
    BlockCardResult,
    Blocked,
    Blocker,
    Card,
    CardDetail,
    CardTree,
    Foreign,
    Grown,
    Looped,
    Missing,
    Outside,
    Owner,
    ShowTree,
    ShowTreeResult,
    Unfit,
    Unknown,
)
from unlit.modules.planning.adapters.board_plan_board import BoardPlanBoard
from unlit.modules.planning.domain.board_card import BoardCard
from unlit.modules.planning.domain.errors import PlanBoardRefused

REPO = Path("/w/repo")


class _StubBoard:
    """Answers every `tree`, `add` and `block` with `answer`; keeps each command asked, in order."""

    def __init__(self, answer: ShowTreeResult | AddCardResult | BlockCardResult) -> None:
        self.answer = answer
        self.asked: list[ShowTree | AddCard | BlockCard] = []

    def tree(self, cmd: ShowTree) -> ShowTreeResult:
        self.asked.append(cmd)
        return self.answer

    def add(self, cmd: AddCard) -> AddCardResult:
        self.asked.append(cmd)
        return self.answer

    def block(self, cmd: BlockCard) -> BlockCardResult:
        self.asked.append(cmd)
        return self.answer


def _tree(card_id: str, description: str | None = None, *, status: str = "todo", blockers: tuple[Blocker, ...] = (),
          children: tuple[CardTree, ...] = (), parent_id: str | None = None) -> CardTree:
    card = Card(id=card_id, title=f"Card {card_id}", description=description, status=status, parent_id=parent_id,
                created_at="2026-01-01T00:00:00+00:00", updated_at="2026-01-01T00:00:00+00:00")
    return CardTree(card=card, status=status, blockers=blockers, children=children)


def _blocker(blocker_id: str, kind: str | None) -> Blocker:
    return Blocker(id=blocker_id, kind=kind, project=None, title=None, status=None, released=False)


def _detail(card_id: str) -> CardDetail:
    return CardDetail(card=_tree(card_id).card, children=(), owner=Owner("p", "repo"), status="todo", blockers=())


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


def test_a_card_s_parent_is_listed_by_id():
    board = _StubBoard(Grown((_tree("r1", "root", children=(_tree("c1", "child", parent_id="r1"),)),)))

    assert BoardPlanBoard(board).cards(REPO) == (BoardCard("r1", "root", (), None), BoardCard("c1", "child", (), "r1"))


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


def test_add_answers_the_new_card_s_id():
    assert BoardPlanBoard(_StubBoard(Added(_detail("n1")))).add(REPO, "T", "text", None, ()) == "n1"


def test_add_sends_the_parent_and_the_blockers():
    board = _StubBoard(Added(_detail("n1")))

    BoardPlanBoard(board).add(REPO, "T", "text", "p1", ("b1", "b2"))

    assert board.asked == [AddCard(REPO, "T", "text", "p1", ("b1", "b2"))]


def test_block_adds_an_edge():
    board = _StubBoard(Blocked(_detail("c1")))

    assert BoardPlanBoard(board).block(REPO, "c1", "b1") is None
    assert board.asked == [BlockCard(REPO, "c1", "b1")]


@pytest.mark.parametrize("answer, message", [
    pytest.param(Outside("/w/repo"), "no registered project at or above /w/repo; run `unlit init` there", id="outside"),
    pytest.param(Missing("p1"), "no card with id p1", id="missing"),
    pytest.param(Foreign("p1", Owner("p", "other")), "card p1 belongs to project other", id="foreign"),
    pytest.param(Unknown("b1"), "no card or issue with id b1", id="unknown"),
    pytest.param(Unfit("document"), "a document can't block a card; only cards and issues can", id="unfit"),
])
def test_a_refused_add_is_raised_with_the_board_s_reason(answer, message):
    with pytest.raises(PlanBoardRefused) as refused:
        BoardPlanBoard(_StubBoard(answer)).add(REPO, "T", "text", "p1", ("b1",))

    assert refused.value.message == message


def test_a_loop_is_refused_naming_both_cards():
    with pytest.raises(PlanBoardRefused) as refused:
        BoardPlanBoard(_StubBoard(Looped("c1", "b1"))).block(REPO, "c1", "b1")

    assert refused.value.message == "c1 blocked by b1 would close a loop"


@pytest.mark.parametrize("answer, message", [
    pytest.param(Outside("/w/repo"), "no registered project at or above /w/repo; run `unlit init` there", id="outside"),
    pytest.param(Missing("c1"), "no card with id c1", id="missing"),
    pytest.param(Foreign("c1", Owner("p", "other")), "card c1 belongs to project other", id="foreign"),
    pytest.param(Unknown("b1"), "no card or issue with id b1", id="unknown"),
    pytest.param(Unfit("document"), "a document can't block a card; only cards and issues can", id="unfit"),
])
def test_a_refused_block_is_raised_with_the_board_s_reason(answer, message):
    with pytest.raises(PlanBoardRefused) as refused:
        BoardPlanBoard(_StubBoard(answer)).block(REPO, "c1", "b1")

    assert refused.value.message == message
