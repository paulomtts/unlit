from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.status_read import StatusRead


class StatusReader(Protocol):
    def read(self, run_id: str | None, project: Path | None, is_live: Callable[[LeaseRow], bool]) -> StatusRead:
        """Everything `status` shows of one run, read in one snapshot of the run database.

        `run_id` `None` is `project`'s most recent run. `project` is a resolved folder, and a run of another project
        reads as absent; `None` finds the run whichever project recorded it. `is_live` is asked at most once, about the
        run's lease row: a live lease's claims are read and its events are not. Writes nothing.
        """
        ...
