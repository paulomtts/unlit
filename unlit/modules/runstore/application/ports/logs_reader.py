from pathlib import Path
from typing import Protocol


class LogsReader(Protocol):
    def run_tree(self, run_id: str, root: Path) -> dict[str, object] | None:
        """`run_id`'s tree, the run's `model_dump()` with its `Path` values kept, when the project of the resolved folder
        `root` recorded it, read in one snapshot of the run database. `None` for a run the projection does not hold,
        another project's run, or a `root` with no `projects` row. Writes nothing."""
        ...
