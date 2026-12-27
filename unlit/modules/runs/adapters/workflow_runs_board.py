from pathlib import Path
from typing import Protocol

from unlit.modules.runs.domain.board import BoardComment
from unlit.modules.runs.domain.errors import BoardError
from unlit.modules.runs.domain.published import Card, CardNode
from unlit.modules.workflow.contract import (
    AddCardComment,
    AddCardCommentResult,
    BoardRefused,
    BoardRootsRead,
    CardCommentAdded,
    CardCommentsListed,
    CardRead,
    CardTreeRead,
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


class WorkflowRunsBoard:
    """`RunsBoard`'s card reads and comments over the `workflow` module's controller, called in-process. Reads answer
    `runs`' own `Card` and `CardNode` with every field and every descendant at its depth; `comment_add` answers the
    board's new comment id, `comment_list` answers `runs`' own `BoardComment`s oldest first. Every refusal is a
    `BoardError` carrying the board's or the workflow's message unchanged, with the board's `error_type` (`None` when the
    board gave none or the workflow refused the input). A call with no repository is refused."""

    def __init__(self, workflow: _Workflow) -> None:
        self._workflow = workflow

    def roots(self, *, repo_dir: Path | None = None) -> list[CardNode]:
        match self._workflow.read_board_roots(ReadBoardRoots(_repo(repo_dir))):
            case BoardRootsRead(nodes):
                return [CardNode.model_validate(each.model_dump()) for each in nodes]
            case BoardRefused() | StepRefused() as refused:
                raise _refusal(refused)

    def tree(self, card_id: str, *, repo_dir: Path | None = None) -> CardNode:
        match self._workflow.read_card_tree(ReadCardTree(_repo(repo_dir), card_id)):
            case CardTreeRead(node):
                return CardNode.model_validate(node.model_dump())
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


def _repo(repo_dir: Path | None) -> Path:
    return Path("") if repo_dir is None else repo_dir


def _refusal(refused: BoardRefused | StepRefused) -> BoardError:
    match refused:
        case BoardRefused(message, error_type):
            return BoardError(message, error_type=error_type)
        case StepRefused(message):
            return BoardError(message)
