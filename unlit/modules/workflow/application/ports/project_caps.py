from pathlib import Path
from typing import Protocol

from unlit.modules.workflow.domain.slots import StepCaps


class ProjectCaps(Protocol):
    """Where a folder's project ceilings come from: the `[resources]` table of the `unlit.toml` at its root."""

    def caps(self, folder: Path) -> tuple[StepCaps, str | None]:
        """The ceilings and nice that `<folder>/unlit.toml` sets, and a warning, `None` when there is none.

        No file, or a file with no `[resources]` table, answers `StepCaps()` and no warning. A file that cannot be read
        or is invalid answers `StepCaps()` (no project ceiling) and one warning naming the file and the reason; it
        never raises for that. The answer for a folder, warning included, is read once per folder and process: a
        second call with the same `folder` answers the same tuple without reading the file again, and two different
        folders are two reads. `folder` is used as given."""
        ...
