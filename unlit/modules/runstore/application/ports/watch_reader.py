from pathlib import Path
from typing import Protocol

from unlit.modules.runstore.domain.event_row import EventRow


class WatchReader(Protocol):
    def check_run(self, run_id: str) -> None:
        """Return when an `events` row or a `runs` row knows `run_id`, read in one snapshot of the run database; else
        `UnknownRunError(run_id, None)`. The id is never joined onto a path. Writes nothing."""
        ...

    def read(self, run_id: str | None, project: Path | None, after_seq: int) -> tuple[EventRow, ...]:
        """Every event whose `seq` is above `after_seq`, ascending by `seq`, narrowed to `run_id` and to the resolved
        folder `project` when given, read in one snapshot of the run database. A `run_id` no event and no `runs` row
        knows raises `UnknownRunError` first; a `project` with no `projects` row reads as no row. Writes nothing."""
        ...
