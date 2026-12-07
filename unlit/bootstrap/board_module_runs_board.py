from collections.abc import Iterator
from contextlib import AbstractContextManager, contextmanager
from pathlib import Path

from unlit.modules.runs.domain.board import BoardComment
from unlit.modules.runs.domain.errors import BoardError, BoardLockError
from unlit.modules.runs.domain.published import Card, CardNode
from unlit.modules.workflow.application.ports.board import BoardPort
from unlit.modules.workflow.domain import board as workflow_board
from unlit.modules.workflow.domain import errors as workflow_errors


class BoardModuleRunsBoard:
    """`RunsBoard` over the workflow module's board port: the same board, the same write lock, answered in `runs`' own
    cards and nodes, a failure raised as `runs`' own `BoardError` or `BoardLockError` with the same message and type."""

    def __init__(self, board: BoardPort) -> None:
        self._board = board

    def roots(self, *, repo_dir: Path | None = None) -> list[CardNode]:
        with _translated():
            return [_node(each) for each in self._board.roots(repo_dir=repo_dir)]

    def tree(self, card_id: str, *, repo_dir: Path | None = None) -> CardNode:
        with _translated():
            return _node(self._board.tree(card_id, repo_dir=repo_dir))

    def show(self, card_id: str, *, repo_dir: Path | None = None) -> Card:
        with _translated():
            return Card.model_validate(self._board.show(card_id, repo_dir=repo_dir).model_dump())

    def comment_add(self, card_id: str, body: str, *, author: str = "unlit", repo_dir: Path | None = None) -> str:
        with _translated():
            return self._board.comment_add(card_id, body, author=author, repo_dir=repo_dir)

    def comment_list(self, card_id: str, *, repo_dir: Path | None = None) -> list[BoardComment]:
        with _translated():
            return [BoardComment.model_validate(each.model_dump()) for each in self._board.comment_list(card_id, repo_dir=repo_dir)]

    def write_lock(self, repo_dir: Path | None) -> AbstractContextManager[None]:
        return self._locked(repo_dir)

    @contextmanager
    def _locked(self, repo_dir: Path | None) -> Iterator[None]:
        with _translated(), self._board.write_lock(repo_dir):
            yield


@contextmanager
def _translated() -> Iterator[None]:
    try:
        yield
    except workflow_errors.BoardLockError as error:
        raise BoardLockError(error.message, kind=error.kind) from error
    except workflow_errors.BoardError as error:
        raise BoardError(error.message, error_type=error.error_type) from error


def _node(node: workflow_board.CardNode) -> CardNode:
    return CardNode.model_validate(node.model_dump())
