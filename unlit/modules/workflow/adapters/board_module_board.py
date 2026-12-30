import sqlite3
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Protocol

from unlit.modules.board.contract import (
    AddComment,
    AddCommentResult,
    Alien,
    Anonymous,
    Blank,
    CardDetail,
    CardTree,
    Commented,
    Cyclic,
    Derived,
    Displayed,
    Escaped,
    Foreign,
    Grown,
    Invalid,
    ListComments,
    ListCommentsResult,
    Missing,
    Mute,
    Nowhere,
    Outside,
    Owner,
    ShowCard,
    ShowCardResult,
    Shown,
    ShowTree,
    ShowTreeResult,
    Thread,
    UpdateCard,
    UpdateCardResult,
    Updated,
    Viewed,
)
from unlit.modules.harness.contract import HoldProjectLock, HoldProjectLockResult, LockHeld, LockRefused, LockTimedOut
from unlit.modules.workflow.application.ports.board import BoardPort
from unlit.modules.workflow.domain.board import BoardComment, Card, CardNode
from unlit.modules.workflow.domain.errors import BoardError, BoardLockError

_LOCK_NAME = "board"
_STATUSES = "todo, in_progress, done, merged, canceled, archived"
_NOT_FOUND = {"card": "CardNotFoundError", "issue": "IssueNotFoundError", "document": "DocumentNotFoundError"}


class _Board(Protocol):
    def show(self, cmd: ShowCard) -> ShowCardResult: ...

    def tree(self, cmd: ShowTree) -> ShowTreeResult: ...

    def update(self, cmd: UpdateCard) -> UpdateCardResult: ...

    def add_comment(self, cmd: AddComment) -> AddCommentResult: ...

    def list_comments(self, cmd: ListComments) -> ListCommentsResult: ...


class _Harness(Protocol):
    def hold_project_lock(self, cmd: HoldProjectLock) -> HoldProjectLockResult: ...


class _Paths(Protocol):
    def real_path(self, path: Path) -> Path: ...


class BoardModuleBoard(BoardPort):
    """The `board` module's board, called in-process, with the `harness` module's project lock `board` as its write
    lock. `repo_dir` is made real at each call, the working directory when it is `None`; a failure carries the message
    and error type the `unlit` command line gives for the same answer. `lock_timeout` is the wait for the write lock, in
    seconds; `None` is the harness's default wait. An `OperationalError` of the board's database, as when another
    process keeps it locked, is a `BoardError` too, of the type `OperationalError`."""

    def __init__(self, board: _Board, harness: _Harness, paths: _Paths, lock_timeout: float | None = None) -> None:
        self._board = board
        self._harness = harness
        self._paths = paths
        self._lock_timeout = lock_timeout

    def show(self, card_id: str, *, repo_dir: Path | None = None) -> Card:
        match _asked(self._board.show, ShowCard(self._paths.real_path(_spelled(repo_dir)), card_id)):
            case Shown(detail):
                return _card(detail)
            case Viewed() | Displayed():
                raise BoardError(f"no card with id {card_id}", error_type="CardNotFoundError")
            case Outside(start):
                raise _outside(start)
            case Missing(missing_id):
                raise BoardError(f"no card, issue, or document with id {missing_id}", error_type="CardNotFoundError")
            case Escaped(path, root):
                raise BoardError(f"{path} is outside the project root {root}", error_type="PathOutsideProjectError")

    def tree(self, card_id: str, *, repo_dir: Path | None = None) -> CardNode:
        match _asked(self._board.tree, ShowTree(self._paths.real_path(_spelled(repo_dir)), card_id)):
            case Grown((tree,)):
                return _node(tree)
            case Grown(trees):
                raise BoardError(f"unlit tree {card_id} returned {len(trees)} where exactly one root was expected")
            case Outside(start):
                raise _outside(start)
            case Missing(missing_id):
                raise _missing(missing_id)
            case Foreign(foreign_id, owner):
                raise _foreign("card", foreign_id, owner)

    def roots(self, *, repo_dir: Path | None = None) -> list[CardNode]:
        match _asked(self._board.tree, ShowTree(self._paths.real_path(_spelled(repo_dir)), None)):
            case Grown(trees):
                return [_node(tree) for tree in trees]
            case Outside(start):
                raise _outside(start)
            case Missing(missing_id):
                raise _missing(missing_id)
            case Foreign(foreign_id, owner):
                raise _foreign("card", foreign_id, owner)

    def set_status(self, card_id: str, status: str, *, repo_dir: Path | None = None) -> Card:
        where = self._paths.real_path(_spelled(repo_dir))
        with self._locked(where):
            answer = _asked(self._board.update, UpdateCard(where, card_id, None, None, status, None, False))
        match answer:
            case Updated(detail):
                return _card(detail)
            case Outside(start):
                raise _outside(start)
            case Missing(missing_id):
                raise _missing(missing_id)
            case Foreign(foreign_id, owner):
                raise _foreign("card", foreign_id, owner)
            case Derived():
                raise BoardError("status cannot be set to 'blocked' directly; it is derived", error_type="InvalidStatusError")
            case Invalid(invalid):
                raise BoardError(f"invalid card status {invalid!r}; use one of {_STATUSES}", error_type="InvalidStatusError")
            case Cyclic(child_id, parent_id):
                raise BoardError(f"setting {child_id}'s parent to {parent_id} would create a cycle", error_type="CycleError")

    def comment_add(self, card_id: str, body: str, *, author: str = "unlit", repo_dir: Path | None = None) -> str:
        match _asked(self._board.add_comment, AddComment(self._paths.real_path(_spelled(repo_dir)), card_id, body, author)):
            case Commented(comment):
                return comment.id
            case Outside(start):
                raise _outside(start)
            case Anonymous():
                raise BoardError("no comment author; pass --author or set $UNLIT_AUTHOR", error_type="NoAuthorError")
            case Nowhere(entity_id):
                raise _nowhere(entity_id)
            case Alien(entity_id, kind, owner):
                raise _foreign(kind, entity_id, owner)
            case Mute(kind):
                raise BoardError(f"{kind}s can't be commented on", error_type="NotCommentableError")
            case Blank():
                raise BoardError("comment body is empty", error_type="EmptyCommentError")

    def comment_list(self, card_id: str, *, repo_dir: Path | None = None) -> list[BoardComment]:
        match _asked(self._board.list_comments, ListComments(self._paths.real_path(_spelled(repo_dir)), card_id)):
            case Thread(comments):
                return [BoardComment(id=each.id, body=each.body, author=each.author) for each in comments]
            case Outside(start):
                raise _outside(start)
            case Nowhere(entity_id):
                raise _nowhere(entity_id)
            case Alien(entity_id, kind, owner):
                raise _foreign(kind, entity_id, owner)

    @contextmanager
    def write_lock(self, repo_dir: Path | None) -> Iterator[None]:
        with self._locked(self._paths.real_path(_spelled(repo_dir))):
            yield

    @contextmanager
    def _locked(self, where: Path) -> Iterator[None]:
        match self._harness.hold_project_lock(HoldProjectLock(where, _LOCK_NAME, self._lock_timeout)):
            case LockHeld(held):
                with held:
                    yield
            case LockTimedOut(path, timeout):
                raise BoardLockError(f"timed out after {timeout}s waiting for the lock {path}", kind="LockTimeoutError")
            case LockRefused(kind, message):
                raise BoardLockError(message, kind=kind)


def _asked[Command, Answer](ask: Callable[[Command], Answer], cmd: Command) -> Answer:
    try:
        return ask(cmd)
    except sqlite3.OperationalError as error:
        raise BoardError(f"the board's database cannot be used: {error}", error_type="OperationalError") from error


def _spelled(repo_dir: Path | None) -> Path:
    return Path(".") if repo_dir is None else repo_dir


def _card(detail: CardDetail) -> Card:
    card = detail.card
    return Card(id=card.id, title=card.title, status=detail.status, parent_id=card.parent_id, description=card.description,
                blocked_by=[each.id for each in detail.blockers], created_at=card.created_at)


def _node(tree: CardTree) -> CardNode:
    card = tree.card
    return CardNode(id=card.id, title=card.title, status=tree.status, description=card.description,
                    blocked_by=[each.id for each in tree.blockers], created_at=card.created_at,
                    written_at=card.updated_at, children=[_node(child) for child in tree.children])


def _outside(start: str) -> BoardError:
    return BoardError(f"no registered project at or above {start}; run `unlit init` there", error_type="ProjectNotFoundError")


def _missing(card_id: str) -> BoardError:
    return BoardError(f"no card with id {card_id}", error_type="CardNotFoundError")


def _nowhere(entity_id: str) -> BoardError:
    return BoardError(f"no entity with id {entity_id}", error_type="EntityNotFoundError")


def _foreign(kind: str, item_id: str, owner: Owner) -> BoardError:
    return BoardError(f"no {kind} with id {item_id} in this project; it belongs to project {owner.name} ({owner.id})",
                      error_type=_NOT_FOUND[kind])
