from contextlib import AbstractContextManager
from pathlib import Path
from typing import Protocol

from unlit.modules.workflow.domain.board import BoardComment, Card, CardNode


class BoardPort(Protocol):
    """The board the workflow reads cards from and writes statuses and comments to.

    `repo_dir` names the directory whose board is meant; `None` means the working directory's. Every failure of an
    operation is a `BoardError` carrying the board's own message, unchanged. Reads take no lock and nothing is cached.
    """

    def show(self, card_id: str, *, repo_dir: Path | None = None) -> Card:
        """The card `card_id`, read fresh, its status as the board resolves it (`blocked` is derived)."""
        ...

    def tree(self, card_id: str, *, repo_dir: Path | None = None) -> CardNode:
        """The card `card_id` with its descendants nested, in the board's order, every status resolved."""
        ...

    def roots(self, *, repo_dir: Path | None = None) -> list[CardNode]:
        """One node per top-level card, each with its descendants, in the board's order; `[]` for an empty board."""
        ...

    def set_status(self, card_id: str, status: str, *, repo_dir: Path | None = None) -> Card:
        """Stores `status` on the card and answers the card as it is after the write. Safe to repeat: the same value
        twice is two successes."""
        ...

    def comment_add(self, card_id: str, body: str, *, author: str = "unlit", repo_dir: Path | None = None) -> str:
        """Adds a comment with `body` exactly as given and answers its new id. Not safe to repeat: a second call adds a
        second comment."""
        ...

    def comment_list(self, card_id: str, *, repo_dir: Path | None = None) -> list[BoardComment]:
        """Every comment on the card, oldest first, every author included; `[]` when it has none."""
        ...

    def write_lock(self, repo_dir: Path | None) -> AbstractContextManager[None]:
        """The board's write lock for `repo_dir`, held with `with`: reentrant on one thread, exclusive across threads
        and processes. A failure to take it is raised as a `BoardLockError` on entry, holding nothing, never as a
        `BoardError`."""
        ...
