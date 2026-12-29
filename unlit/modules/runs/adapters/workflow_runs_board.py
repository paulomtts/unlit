from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Protocol

from unlit.modules.runs.domain.board import BoardComment
from unlit.modules.runs.domain.errors import BoardError, BoardLockError
from unlit.modules.runs.domain.published import Card, CardNode
from unlit.modules.workflow.contract import (
    AddCardComment,
    AddCardCommentResult,
    BoardLockHeld,
    BoardLockRefused,
    BoardRefused,
    BoardRootsRead,
    CardCommentAdded,
    CardCommentsListed,
    CardRead,
    CardTreeRead,
    HoldBoardLock,
    HoldBoardLockResult,
    ListCardComments,
    ListCardCommentsResult,
    ReadBoardRoots,
    ReadBoardRootsResult,
    ReadCard,
    ReadCardResult,
    ReadCardTree,
    ReadCardTreeResult,
    StepRefused,
)


class _Workflow(Protocol):
    def read_board_roots(self, cmd: ReadBoardRoots) -> ReadBoardRootsResult: ...

    def read_card_tree(self, cmd: ReadCardTree) -> ReadCardTreeResult: ...

    def read_card(self, cmd: ReadCard) -> ReadCardResult: ...

    def add_card_comment(self, cmd: AddCardComment) -> AddCardCommentResult: ...

    def list_card_comments(self, cmd: ListCardComments) -> ListCardCommentsResult: ...

    def hold_board_lock(self, cmd: HoldBoardLock) -> HoldBoardLockResult: ...


class WorkflowRunsBoard:
    """`RunsBoard` over the `workflow` module's controller, called in-process. Reads answer `runs`' own `Card` and
    `CardNode` with every field and every descendant at its depth; `comment_add` answers the board's new comment id,
    `comment_list` answers `runs`' own `BoardComment`s oldest first. Every refusal of a read or a comment call is a
    `BoardError` carrying the board's or the workflow's message unchanged, with the board's `error_type` (`None` when the
    board gave none or the workflow refused the input). `write_lock` asks for the lock only when entered; the block runs
    holding it and leaving the block releases it, letting any exception of the block go on unchanged. A lock not taken is
    a `BoardLockError` on entry with the lock's kind of failure (`ValueError` when the workflow refused the input) and
    its message, never a `BoardError`, and the block does not run. A call with no repository is refused."""

    def __init__(self, workflow: _Workflow) -> None:
        self._workflow = workflow

    def roots(self, *, repo_dir: Path | None = None) -> list[CardNode]:
        match self._workflow.read_board_roots(ReadBoardRoots(_repo(repo_dir))):
            case BoardRootsRead(nodes):
                return [CardNode.model_validate(each, from_attributes=True) for each in nodes]
            case BoardRefused() | StepRefused() as refused:
                raise _refusal(refused)

    def tree(self, card_id: str, *, repo_dir: Path | None = None) -> CardNode:
        match self._workflow.read_card_tree(ReadCardTree(_repo(repo_dir), card_id)):
            case CardTreeRead(node):
                return CardNode.model_validate(node, from_attributes=True)
            case BoardRefused() | StepRefused() as refused:
                raise _refusal(refused)

    def show(self, card_id: str, *, repo_dir: Path | None = None) -> Card:
        match self._workflow.read_card(ReadCard(_repo(repo_dir), card_id)):
            case CardRead(card):
                return Card.model_validate(card.model_dump())
            case BoardRefused() | StepRefused() as refused:
                raise _refusal(refused)

    def comment_add(self, card_id: str, body: str, *, author: str = "unlit", repo_dir: Path | None = None) -> str:
        match self._workflow.add_card_comment(AddCardComment(_repo(repo_dir), card_id, body, author)):
            case CardCommentAdded(comment_id):
                return comment_id
            case BoardRefused() | StepRefused() as refused:
                raise _refusal(refused)

    def comment_list(self, card_id: str, *, repo_dir: Path | None = None) -> list[BoardComment]:
        match self._workflow.list_card_comments(ListCardComments(_repo(repo_dir), card_id)):
            case CardCommentsListed(comments):
                return [BoardComment.model_validate(each.model_dump()) for each in comments]
            case BoardRefused() | StepRefused() as refused:
                raise _refusal(refused)

    @contextmanager
    def write_lock(self, repo_dir: Path | None) -> Iterator[None]:
        match self._workflow.hold_board_lock(HoldBoardLock(_repo(repo_dir))):
            case BoardLockHeld(lock):
                with lock:
                    yield
            case BoardLockRefused(kind, message):
                raise BoardLockError(message, kind=kind)
            case StepRefused(message):
                raise BoardLockError(message, kind="ValueError")


def _repo(repo_dir: Path | None) -> Path:
    return Path("") if repo_dir is None else repo_dir


def _refusal(refused: BoardRefused | StepRefused) -> BoardError:
    match refused:
        case BoardRefused(message, error_type):
            return BoardError(message, error_type=error_type)
        case StepRefused(message):
            return BoardError(message)
