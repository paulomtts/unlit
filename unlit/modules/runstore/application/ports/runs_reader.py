from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.runs_read import RunsRead


class RunsReader(Protocol):
    def read(
        self, project: Path | None, limit: int | None, before: str | None, is_live: Callable[[LeaseRow], bool]
    ) -> RunsRead:
        """`project`'s runs, newest first, each with its lease, read in one snapshot of the run database.

        `project` is a resolved folder (one with no `projects` row lists no run), or `None` for every project. `limit`
        keeps at most that many runs. `before` starts the page after a run of the scope, or keeps the runs started
        strictly before an ISO 8601 timestamp; a run outside the scope, or a value that is neither, raises
        `UnknownRunError`. `is_live` is asked once per lease row. Writes nothing.
        """
        ...
