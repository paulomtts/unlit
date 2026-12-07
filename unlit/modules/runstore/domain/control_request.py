from dataclasses import dataclass
from datetime import datetime

from unlit.kernel.stop import Command
from unlit.modules.runstore.domain.errors import DeadRunError, NotAcceptingError, NotRunningError, UnknownRunError
from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow

CONTROL_SUBSUMES: dict[str, tuple[str, ...]] = {"pause": ("pause", "cancel"), "cancel": ("cancel",)}
"""The recorded commands that make a new request a no-op: a pause is covered by a pause or a cancel, a cancel only by a
cancel, so a cancel after a pause is recorded."""


@dataclass(frozen=True)
class ControlTarget:
    """What a pause or cancel request to the run `run_id` finds in the run database.

    `project_id` is the requesting repository's project id, `None` when the repository has no `projects` row;
    `run_project_id` and `status` are the run's, both `None` when the run has no `runs` row (`status` canonical, a stored
    `cancelled` read as `canceled`); `lease` is the run's lease, `None` when no process holds one; `live` whether that
    lease still holds the run, `False` when there is none.
    """

    run_id: str
    project_id: int | None
    run_project_id: int | None
    status: str | None
    lease: LeaseRow | None
    live: bool

    def lease_for(self, command: str, *, now: datetime) -> LeaseRow:
        """The lease a request of `command` is addressed to, or the first refusal that applies, in this order:
        `UnknownRunError` (its control form) when the run has no row, or the requesting repository has none, or the run
        belongs to another project; `NotRunningError` when the status is not `started`; `DeadRunError` when there is no
        lease, or the lease is not live (its text naming the heartbeat's age at `now`); `NotAcceptingError` when the
        lease no longer accepts requests."""
        if self.status is None or self.project_id is None or self.run_project_id != self.project_id:
            raise UnknownRunError(self.run_id, None, control=True)
        if self.status != "started":
            raise NotRunningError(self.run_id, self.status, command)
        if self.lease is None:
            raise DeadRunError(self.run_id, None, now)
        if not self.live:
            raise DeadRunError(self.run_id, self.lease, now)
        if not self.lease.accepting:
            raise NotAcceptingError(self.run_id)
        return self.lease


@dataclass(frozen=True)
class ControlLife:
    """The control requests addressed to one lease token, in `seq` order."""

    rows: tuple[ControlRow, ...]

    def covering(self, command: str) -> ControlRow | None:
        """The first row, in `seq` order, whose command covers a new `command` by `CONTROL_SUBSUMES`; `None` when none
        does. `command` is `pause` or `cancel`."""
        return next((row for row in self.rows if row.command in CONTROL_SUBSUMES[command]), None)

    def effective(self) -> Command:
        """`cancel` when any row is a cancel, otherwise `pause`."""
        return "cancel" if any(row.command == "cancel" for row in self.rows) else "pause"
