from contextlib import AbstractContextManager
from pathlib import Path
from typing import Protocol

from unlit.modules.runs.domain.board import BoardComment
from unlit.modules.runs.domain.published import Card, CardNode


class RunsBoard(Protocol):
    """The board `runs` reads its milestones and cards from and writes its comments to.

    `repo_dir` names the directory whose board is meant; a call that names no absolute `repo_dir` is refused with the
    method's own error (`BoardError`; `BoardLockError` for `write_lock`). Every failure of an operation is a `BoardError`
    carrying the board's own message, unchanged. Reads take no lock and nothing is cached.
    """

    def roots(self, *, repo_dir: Path | None = None) -> list[CardNode]:
        """Every root card of the board, each with its whole subtree, in the board's order; `[]` when the board has
        none."""
        ...

    def tree(self, card_id: str, *, repo_dir: Path | None = None) -> CardNode:
        """The card `card_id` with its whole subtree; an unknown id is a `BoardError`."""
        ...

    def show(self, card_id: str, *, repo_dir: Path | None = None) -> Card:
        """The card `card_id` as the board shows it, without its children; an unknown id is a `BoardError`."""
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
