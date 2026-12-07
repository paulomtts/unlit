from collections.abc import Iterator
from contextlib import AbstractContextManager, contextmanager
from pathlib import Path

from tests.fakes.fake_board_port import FakeBoardPort
from unlit.modules.runs.domain.board import BoardComment
from unlit.modules.runs.domain.errors import BoardError, BoardLockError
from unlit.modules.runs.domain.published import Card, CardNode
from unlit.modules.workflow.domain.board import CardNode as WorkflowCardNode
from unlit.modules.workflow.domain.errors import BoardError as WorkflowBoardError


class FakeRunsBoard:
    """`RunsBoard` over a `FakeBoardPort`, kept as `board`: each operation is the fake board's, each card turned into
    `runs`' `CardNode` (same fields, nested), its comments as `runs`' `BoardComment`, its `BoardError` re-raised as
    `runs`' with the same message and `error_type`. `board`'s `writes`, `calls`, `call_dirs`, `lock_entries`,
    `lock_dirs`, `comments` and its seeding read and work as on `FakeBoardPort`.

    Each `show` first appends `("show", card_id, repo_dir)` to `journal` (the list given, kept as that very object, else
    a new list), a refused one too.

    Scripted failures: while `down` is true, every operation raises `BoardError("the board is down")`; a `tree`, `show`
    or comment operation on a card in `failing` raises `BoardError(f"card {card_id} is failing")`; when `lock_error` is
    set, entering `write_lock` raises it. Each is raised before `board` is reached, so nothing is recorded and nothing
    is held.
    """

    def __init__(self, board: FakeBoardPort | None = None, *, journal: list[tuple] | None = None) -> None:
        self.board = board if board is not None else FakeBoardPort()
        self.down = False
        self.failing: set[str] = set()
        self.journal: list[tuple] = journal if journal is not None else []
        self.lock_error: BoardLockError | None = None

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

    def comment_add(self, card_id: str, body: str, *, author: str = "unlit", repo_dir: Path | None = None) -> str:
        self.refuse(card_id)
        try:
            return self.board.comment_add(card_id, body, author=author, repo_dir=repo_dir)
        except WorkflowBoardError as error:
            raise BoardError(error.message, error_type=error.error_type) from error

    def comment_list(self, card_id: str, *, repo_dir: Path | None = None) -> list[BoardComment]:
        self.refuse(card_id)
        try:
            listed = self.board.comment_list(card_id, repo_dir=repo_dir)
        except WorkflowBoardError as error:
            raise BoardError(error.message, error_type=error.error_type) from error
        return [BoardComment(id=each.id, body=each.body, author=each.author) for each in listed]

    def write_lock(self, repo_dir: Path | None) -> AbstractContextManager[None]:
        return self.locked(repo_dir)

    @contextmanager
    def locked(self, repo_dir: Path | None) -> Iterator[None]:
        if self.lock_error is not None:
            raise self.lock_error
        with self.board.write_lock(repo_dir):
            yield

    def refuse(self, card_id: str) -> None:
        if self.down:
            raise BoardError("the board is down")
        if card_id in self.failing:
            raise BoardError(f"card {card_id} is failing")


def as_runs_node(node: WorkflowCardNode) -> CardNode:
    return CardNode.model_validate(node.model_dump())
