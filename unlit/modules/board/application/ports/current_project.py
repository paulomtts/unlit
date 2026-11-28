from pathlib import Path
from typing import Protocol

from unlit.modules.board.domain.published import Owner


class CurrentProject(Protocol):
    def at(self, cwd: Path) -> Owner | None:
        """The project the folder `cwd` belongs to, the deepest registered one at or above it; `None` when it belongs
        to none. Reads only."""
        ...
