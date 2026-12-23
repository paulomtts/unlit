from pathlib import Path
from typing import Protocol

from unlit.modules.planning.domain.board_card import BoardCard


class PlanBoard(Protocol):
    def cards(self, repo_dir: Path) -> tuple[BoardCard, ...]:
        """Every card of the board of the project at or above `repo_dir`, whatever its status, each card before the
        cards below it (its children, theirs, and so on). Raises `PlanBoardRefused` with the board's reason when the
        board does not answer. Reads only."""
        ...
