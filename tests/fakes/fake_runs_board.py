from pathlib import Path

from tests.fakes.fake_board_port import FakeBoardPort
from unlit.modules.runs.domain.errors import BoardError
from unlit.modules.runs.domain.published import Card, CardNode
from unlit.modules.workflow.domain.board import CardNode as WorkflowCardNode
from unlit.modules.workflow.domain.errors import BoardError as WorkflowBoardError


class FakeRunsBoard:
    """`RunsBoard` over a `FakeBoardPort`, kept as `board`: each operation is the fake board's, each card turned into
    `runs`' `CardNode` (same fields, nested), its `BoardError` re-raised as `runs`' with the same message and
    `error_type`. `board`'s `calls`, `call_dirs` and its seeding read and work as on `FakeBoardPort`.

    Each `show` first appends `("show", card_id, repo_dir)` to `journal` (the list given, kept as that very object, else
    a new list), a refused one too.

    Scripted failures: while `down` is true, every operation raises `BoardError("the board is down")`; a `tree` or
    `show` of a card in `failing` raises `BoardError(f"card {card_id} is failing")`. Each is raised before `board` is
    reached, so nothing is recorded on it.
    """

    def __init__(self, board: FakeBoardPort | None = None, *, journal: list[tuple] | None = None) -> None:
        self.board = board if board is not None else FakeBoardPort()
        self.down = False
        self.failing: set[str] = set()
        self.journal: list[tuple] = journal if journal is not None else []

    def roots(self, *, repo_dir: Path | None = None) -> list[CardNode]:
        if self.down:
            raise BoardError("the board is down")
        try:
            listed = self.board.roots(repo_dir=repo_dir)
        except WorkflowBoardError as error:
            raise BoardError(error.message, error_type=error.error_type) from error
        return [as_runs_node(node) for node in listed]

    def tree(self, card_id: str, *, repo_dir: Path | None = None) -> CardNode:
        self.refuse(card_id)
        try:
            node = self.board.tree(card_id, repo_dir=repo_dir)
        except WorkflowBoardError as error:
            raise BoardError(error.message, error_type=error.error_type) from error
        return as_runs_node(node)

    def show(self, card_id: str, *, repo_dir: Path | None = None) -> Card:
        self.journal.append(("show", card_id, repo_dir))
        self.refuse(card_id)
        try:
            found = self.board.show(card_id, repo_dir=repo_dir)
        except WorkflowBoardError as error:
            raise BoardError(error.message, error_type=error.error_type) from error
        return Card.model_validate(found.model_dump())

    def refuse(self, card_id: str) -> None:
        if self.down:
            raise BoardError("the board is down")
        if card_id in self.failing:
            raise BoardError(f"card {card_id} is failing")


def as_runs_node(node: WorkflowCardNode) -> CardNode:
    return CardNode.model_validate(node.model_dump())
