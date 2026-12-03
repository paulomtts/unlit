import threading
import uuid
from collections.abc import Iterator, Sequence
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from unlit.modules.workflow.domain.board import BoardComment, Card, CardNode
from unlit.modules.workflow.domain.errors import BoardError

START = datetime(2026, 1, 1, tzinfo=UTC)
"""The fake clock's first reading; every stamp is one microsecond past the last."""

STATUSES = ("todo", "in_progress", "done", "merged", "canceled", "archived")
"""The statuses `set_status` stores, matched exactly, as the board's; `blocked` is derived, never stored."""


RELEASING = frozenset({"done", "merged", "canceled", "archived"})
"""The statuses a blocker reads when it no longer holds back the cards it blocks, as the board's own rule has them."""


@dataclass
class StoredCard:
    """A card as the fake board stores it: `status` as stored, never `blocked`."""

    id: str
    title: str
    status: str
    parent_id: str | None
    description: str | None
    blocked_by: list[str]
    created_at: str


@dataclass
class StoredComment:
    """A comment as the fake board stores it."""

    id: str
    card_id: str
    body: str
    author: str
    created_at: str


class FakeBoardPort:
    """One in-memory board. `repo_dir` selects nothing. `set_status` stores only a status of `STATUSES`, and `show` and
    `tree` answer `blocked_by` ascending by id, as the board does. A `todo` card reads `blocked` when a blocker id is not on
    the board or is a card that is not released (`RELEASING`, or children all released), or when its parent reads `blocked`.

    `writes` holds each successful write in call order; `calls` holds every operation called, as `(name, held)`, where
    `held` says whether the calling thread held the write lock; `call_dirs` holds the `repo_dir` each was given. The
    write lock is one reentrant lock: `lock_entries` counts its passages from free to held, `lock_dirs` the `repo_dir`
    of each `write_lock` call, and `lock_error`, when set, is raised on entry without holding anything.
    """

    def __init__(self) -> None:
        self.cards: dict[str, StoredCard] = {}
        self.comments: list[StoredComment] = []
        self.writes: list[tuple[str, ...]] = []
        self.calls: list[tuple[str, bool]] = []
        self.call_dirs: list[Path | None] = []
        self.lock_entries = 0
        self.lock_dirs: list[Path | None] = []
        self.lock_error: BaseException | None = None
        self.lock = threading.RLock()
        self.depth = 0
        self.owner: int | None = None
        self.clock = START

    @property
    def lock_held(self) -> bool:
        return self.depth > 0

    def add_card(
        self,
        title: str,
        *,
        parent_id: str | None = None,
        card_id: str | None = None,
        status: str = "todo",
        description: str | None = None,
        blocked_by: Sequence[str] = (),
        created_at: str | None = None,
    ) -> str:
        if parent_id is not None and parent_id not in self.cards:
            raise AssertionError(f"FakeBoardPort.add_card: unknown parent {parent_id!r}")
        if status == "blocked":
            raise AssertionError("FakeBoardPort.add_card: 'blocked' is derived, never stored; seed blocked_by instead")
        new_id = card_id if card_id is not None else str(uuid.uuid4())
        if new_id in self.cards:
            raise AssertionError(f"FakeBoardPort.add_card: duplicate card id {new_id!r}")
        if created_at is not None:
            self.observe(created_at)
        self.cards[new_id] = StoredCard(
            id=new_id,
            title=title,
            status=status,
            parent_id=parent_id,
            description=description,
            blocked_by=list(blocked_by),
            created_at=created_at if created_at is not None else self.stamp(),
        )
        return new_id

    def block(self, card_id: str, by: str) -> None:
        if card_id not in self.cards:
            raise AssertionError(f"FakeBoardPort.block: unknown card {card_id!r}")
        self.cards[card_id].blocked_by.append(by)

    def add_comment(
        self,
        card_id: str,
        body: str,
        *,
        author: str = "unlit",
        comment_id: str | None = None,
        created_at: str | None = None,
    ) -> str:
        if card_id not in self.cards:
            raise AssertionError(f"FakeBoardPort.add_comment: unknown card {card_id!r}")
        if not body.strip():
            raise AssertionError("FakeBoardPort.add_comment: the board stores no empty body")
        if created_at is not None:
            self.observe(created_at)
        comment = StoredComment(
            id=comment_id if comment_id is not None else str(uuid.uuid4()),
            card_id=card_id,
            body=body,
            author=author,
            created_at=created_at if created_at is not None else self.stamp(),
        )
        self.comments.append(comment)
        return comment.id

    def show(self, card_id: str, *, repo_dir: Path | None = None) -> Card:
        self.record("show", repo_dir)
        stored = self.cards.get(card_id)
        if stored is None:
            raise BoardError(f"no card, issue, or document with id {card_id}", error_type="CardNotFoundError")
        return self.card(stored)

    def tree(self, card_id: str, *, repo_dir: Path | None = None) -> CardNode:
        self.record("tree", repo_dir)
        return self.node(self.require_card(card_id))

    def roots(self, *, repo_dir: Path | None = None) -> list[CardNode]:
        self.record("roots", repo_dir)
        return [self.node(stored) for stored in self.children_of(None)]

    def set_status(self, card_id: str, status: str, *, repo_dir: Path | None = None) -> Card:
        self.record("set_status", repo_dir)
        stored = self.require_card(card_id)
        if status == "blocked":
            raise BoardError("status cannot be set to 'blocked' directly; it is derived", error_type="InvalidStatusError")
        if status not in STATUSES:
            raise BoardError(f"invalid card status {status!r}; use one of {', '.join(STATUSES)}",
                             error_type="InvalidStatusError")
        stored.status = status
        self.writes.append(("set_status", card_id, status))
        return self.card(stored)

    def comment_add(self, card_id: str, body: str, *, author: str = "unlit", repo_dir: Path | None = None) -> str:
        self.record("comment_add", repo_dir)
        self.require_entity(card_id)
        if not body.strip():
            raise BoardError("comment body is empty", error_type="EmptyCommentError")
        comment = StoredComment(id=str(uuid.uuid4()), card_id=card_id, body=body, author=author, created_at=self.stamp())
        self.comments.append(comment)
        self.writes.append(("comment_add", card_id, body, author))
        return comment.id

    def comment_list(self, card_id: str, *, repo_dir: Path | None = None) -> list[BoardComment]:
        self.record("comment_list", repo_dir)
        self.require_entity(card_id)
        mine = sorted((each for each in self.comments if each.card_id == card_id), key=lambda each: each.created_at)
        return [BoardComment(id=each.id, body=each.body, author=each.author) for each in mine]

    def write_lock(self, repo_dir: Path | None) -> AbstractContextManager[None]:
        self.lock_dirs.append(repo_dir)
        return self.holding()

    @contextmanager
    def holding(self) -> Iterator[None]:
        if self.lock_error is not None:
            raise self.lock_error
        with self.lock:
            if self.depth == 0:
                self.lock_entries += 1
                self.owner = threading.get_ident()
            self.depth += 1
            try:
                yield
            finally:
                self.depth -= 1
                if self.depth == 0:
                    self.owner = None

    def record(self, name: str, repo_dir: Path | None) -> None:
        self.calls.append((name, self.owner == threading.get_ident()))
        self.call_dirs.append(repo_dir)

    def stamp(self) -> str:
        self.clock += timedelta(microseconds=1)
        return self.clock.isoformat(timespec="microseconds")

    def observe(self, stamp: str) -> None:
        self.clock = max(self.clock, datetime.fromisoformat(stamp))

    def require_card(self, card_id: str) -> StoredCard:
        stored = self.cards.get(card_id)
        if stored is None:
            raise BoardError(f"no card with id {card_id}", error_type="CardNotFoundError")
        return stored

    def require_entity(self, card_id: str) -> None:
        if card_id not in self.cards:
            raise BoardError(f"no entity with id {card_id}", error_type="EntityNotFoundError")

    def children_of(self, parent_id: str | None) -> list[StoredCard]:
        return sorted((each for each in self.cards.values() if each.parent_id == parent_id), key=lambda each: each.created_at)

    def resolved(self, stored: StoredCard, seen: frozenset[str] = frozenset()) -> str:
        if stored.status != "todo":
            return stored.status
        if stored.id in seen:
            return "todo"
        path = seen | {stored.id}
        if any(self.holds_back(blocker_id, path) for blocker_id in stored.blocked_by):
            return "blocked"
        parent = self.cards.get(stored.parent_id) if stored.parent_id is not None else None
        if parent is not None and self.resolved(parent, path) == "blocked":
            return "blocked"
        return "todo"

    def holds_back(self, blocker_id: str, seen: frozenset[str]) -> bool:
        blocker = self.cards.get(blocker_id)
        return blocker is None or not self.released(blocker, seen)

    def released(self, stored: StoredCard, seen: frozenset[str]) -> bool:
        if self.resolved(stored, seen) in RELEASING:
            return True
        if stored.id in seen:
            return False
        path = seen | {stored.id}
        kids = self.children_of(stored.id)
        return bool(kids) and all(self.released(child, path) for child in kids)

    def card(self, stored: StoredCard) -> Card:
        return Card(
            id=stored.id,
            title=stored.title,
            status=self.resolved(stored),
            parent_id=stored.parent_id,
            description=stored.description,
            blocked_by=sorted(stored.blocked_by),
            created_at=stored.created_at,
        )

    def node(self, stored: StoredCard) -> CardNode:
        return CardNode(
            id=stored.id,
            title=stored.title,
            status=self.resolved(stored),
            description=stored.description,
            blocked_by=sorted(stored.blocked_by),
            created_at=stored.created_at,
            children=[self.node(child) for child in self.children_of(stored.id)],
        )
