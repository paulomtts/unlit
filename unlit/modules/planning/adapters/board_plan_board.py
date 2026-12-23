from pathlib import Path
from typing import Protocol

from unlit.modules.board.contract import CardTree, Foreign, Grown, Missing, Outside, ShowTree, ShowTreeResult
from unlit.modules.planning.application.ports.plan_board import PlanBoard
from unlit.modules.planning.domain.board_card import BoardCard
from unlit.modules.planning.domain.errors import PlanBoardRefused


class _Board(Protocol):
    def tree(self, cmd: ShowTree) -> ShowTreeResult: ...


class BoardPlanBoard(PlanBoard):
    """The board module's board, read through its controller's `tree`; every blocker's id is kept, whatever its kind,
    and a refusal's message is the board command's own words."""

    def __init__(self, board: _Board) -> None:
        self._board = board

    def cards(self, repo_dir: Path) -> tuple[BoardCard, ...]:
        match self._board.tree(ShowTree(repo_dir, None)):
            case Grown(trees):
                return tuple(card for tree in trees for card in _flattened(tree))
            case Outside(start):
                raise PlanBoardRefused(f"no registered project at or above {start}; run `unlit init` there")
            case Missing(card_id):
                raise PlanBoardRefused(f"no card with id {card_id}")
            case Foreign(card_id, owner):
                raise PlanBoardRefused(f"card {card_id} belongs to project {owner.name}")


def _flattened(tree: CardTree) -> tuple[BoardCard, ...]:
    card = BoardCard(card_id=tree.card.id, description=tree.card.description,
                     blocked_by=tuple(blocker.id for blocker in tree.blockers))
    return (card, *(each for child in tree.children for each in _flattened(child)))
