from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Protocol

from unlit.kernel.stop import Command
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.published import ControlRecord


class ControlRequests(Protocol):
    def request(
        self, run_id: str, command: Command, root: Path, now: datetime, is_live: Callable[[LeaseRow], bool]
    ) -> ControlRecord:
        """Record `command` at `now` for the process that holds the run `run_id`, as the repository folder `root`
        (resolved) asks, and answer the request reported, whether an earlier one of the lease's life already covered it,
        and the command now in effect. The refusal is raised with nothing written: `UnknownRunError` (control form)
        when the run is not the repository's project's, `NotRunningError`, `DeadRunError` (a lease is live when
        `is_live` says so; it is asked at most once, never without a lease), `NotAcceptingError`; and the store's own
        errors."""
        ...
