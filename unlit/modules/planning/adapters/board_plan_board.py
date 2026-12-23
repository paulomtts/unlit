from pathlib import Path
from typing import Protocol

from unlit.modules.board.contract import (
    AddCard,
    AddCardResult,
    Added,
    BlockCard,
    BlockCardResult,
    Blocked,
    CardTree,
    Foreign,
    Grown,
    Looped,
    Missing,
    Outside,
    ShowTree,
    ShowTreeResult,
    Unfit,
    Unknown,
)
from unlit.modules.planning.application.ports.plan_board import PlanBoard
from unlit.modules.planning.domain.board_card import BoardCard
from unlit.modules.planning.domain.errors import PlanBoardRefused


class _Board(Protocol):
    def tree(self, cmd: ShowTree) -> ShowTreeResult: ...

    def add(self, cmd: AddCard) -> AddCardResult: ...

    def block(self, cmd: BlockCard) -> BlockCardResult: ...


class BoardPlanBoard(PlanBoard):
    """The board module's board, read through its controller's `tree` and written through its `add` and `block`; every
    blocker's id is kept, whatever its kind, and a refusal's message is the board command's own words."""

    def __init__(self, board: _Board) -> None:
        self._board = board

    def cards(self, repo_dir: Path) -> tuple[BoardCard, ...]:
        match self._board.tree(ShowTree(repo_dir, None)):
            case Grown(trees):
                return tuple(card for tree in trees for card in _flattened(tree))
            case Outside() | Missing() | Foreign() as refused:
                raise _refused(refused)

    def add(self, repo_dir: Path, title: str, text: str, parent_id: str | None, blocked_by: tuple[str, ...]) -> str:
        match self._board.add(AddCard(repo_dir, title, text, parent_id, blocked_by)):
            case Added(detail):
                return detail.card.id
            case Outside() | Missing() | Foreign() | Unknown() | Unfit() as refused:
                raise _refused(refused)

    def block(self, repo_dir: Path, card_id: str, blocker_id: str) -> None:
        match self._board.block(BlockCard(repo_dir, card_id, blocker_id)):
            case Blocked():
                pass
            case Outside() | Missing() | Foreign() | Unknown() | Unfit() | Looped() as refused:
                raise _refused(refused)


def _flattened(tree: CardTree) -> tuple[BoardCard, ...]:
    card = BoardCard(card_id=tree.card.id, description=tree.card.description,
                     blocked_by=tuple(blocker.id for blocker in tree.blockers), parent_id=tree.card.parent_id)
    return (card, *(each for child in tree.children for each in _flattened(child)))


def _refused(answer: Outside | Missing | Foreign | Unknown | Unfit | Looped) -> PlanBoardRefused:
    match answer:
        case Outside(start):
            return PlanBoardRefused(f"no registered project at or above {start}; run `unlit init` there")
        case Missing(card_id):
            return PlanBoardRefused(f"no card with id {card_id}")
        case Foreign(card_id, owner):
            return PlanBoardRefused(f"card {card_id} belongs to project {owner.name}")
        case Unknown(blocker_id):
            return PlanBoardRefused(f"no card or issue with id {blocker_id}")
        case Unfit(kind):
            return PlanBoardRefused(f"a {kind} can't block a card; only cards and issues can")
        case Looped(card_id, blocker_id):
            return PlanBoardRefused(f"{card_id} blocked by {blocker_id} would close a loop")
