from pathlib import Path
from typing import Protocol

from unlit.modules.board.domain.published import Owner, ProjectRecord


class CurrentProject(Protocol):
    def at(self, cwd: Path) -> Owner | None:
        """The project the folder `cwd` belongs to, the deepest registered one at or above it; `None` when it belongs
        to none. Reads only."""
        ...

    def root(self, project_id: str) -> Path:
        """The root folder of the registered project whose id is `project_id`, as it was stored, not made real;
        `LookupError` when no registered project has that id. Reads only."""
        ...

    def registered(self) -> tuple[ProjectRecord, ...]:
        """Every registered project, oldest `created_at` first, each as the registry stores it, its root not made real;
        `()` when none is. Reads only."""
        ...
