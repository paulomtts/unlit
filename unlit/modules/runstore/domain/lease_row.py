from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class LeaseRow:
    """The running process's claim on a run: a row of `run_leases`.

    `accepting` is a real `bool`: it is `False` once the control window closes, and a new request must then be refused by
    the requester.
    """

    run_id: str
    token: str
    pid: int
    host: str
    acquired_at: datetime
    heartbeat_at: datetime
    accepting: bool


@dataclass(frozen=True)
class ClaimRow:
    """One key a run's lease owns: a row of `run_claims`.

    It counts only while the `run_leases` row of `run_id` still carries `token` and is live; otherwise the next
    `DbLeases.take_lease` naming the key overwrites it.
    """

    key: str
    run_id: str
    token: str
    claimed_at: datetime


@dataclass(frozen=True)
class ControlRow:
    """One `unlit pause` / `unlit cancel` request: a row of `run_controls`.

    `lease` is the token the request was addressed to, so a row under an old lease never reaches a resumed run.
    """

    run_id: str
    seq: int
    lease: str
    command: str
    requested_at: datetime
    handled_at: datetime | None


@dataclass(frozen=True)
class LeaseTake:
    """What `DbLeases.take_lease` took, and the earlier lease row it replaced, if any."""

    lease: LeaseRow
    displaced: LeaseRow | None
