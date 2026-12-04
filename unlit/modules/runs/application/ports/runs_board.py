from pathlib import Path
from typing import Protocol

from unlit.modules.runs.domain.published import Card, CardNode


class RunsBoard(Protocol):
    """The board `runs` reads its milestones and cards from.

    `repo_dir` names the directory whose board is meant; `None` means the working directory's. Every failure of an
    operation is a `BoardError` carrying the board's own message, unchanged. Reads take no lock and nothing is cached.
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
