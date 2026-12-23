from pathlib import Path
from typing import Protocol

from unlit.modules.planning.domain.board_card import BoardCard


class PlanBoard(Protocol):
    def cards(self, repo_dir: Path) -> tuple[BoardCard, ...]:
        """Every card of the board of the project at or above `repo_dir`, whatever its status, each card before the
        cards below it (its children, theirs, and so on). Raises `PlanBoardRefused` with the board's reason when the
        board does not answer. Reads only."""
        ...

    def add(self, repo_dir: Path, title: str, text: str, parent_id: str | None, blocked_by: tuple[str, ...]) -> str:
        """Creates one card on the board of the project at or above `repo_dir`, below `parent_id` (`None`: a root card),
        blocked by each id of `blocked_by`, with `text` as its description; answers the new card's id. Raises
        `PlanBoardRefused` with the board's reason when the board refuses; then no card was created."""
        ...

    def block(self, repo_dir: Path, card_id: str, blocker_id: str) -> None:
        """Marks the card `card_id` of the board of the project at or above `repo_dir` blocked by `blocker_id`. Raises
        `PlanBoardRefused` with the board's reason when the board refuses; then no edge was added."""
        ...
