from dataclasses import dataclass
from datetime import datetime

LEASE_STALE_SECONDS = 30.0
"""A lease whose heartbeat is older than this many seconds is dead."""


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

    def is_live(self, *, now: datetime, here: str, pid_alive: bool, stale_after: float = LEASE_STALE_SECONDS) -> bool:
        """Whether this lease still holds its run at `now`, judged on the machine named `here`.

        `False` when the heartbeat is more than `stale_after` seconds before `now` (exactly `stale_after` is live).
        Otherwise `True` for a row of another host, and `pid_alive` for a row of `here`: `pid_alive` is the caller's
        answer about this row's pid on `here`, ignored for a row of another host.
        """
        if (now - self.heartbeat_at).total_seconds() > stale_after:
            return False
        return self.host != here or pid_alive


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

    @staticmethod
    def card_claim(card_id: str) -> str:
        """The key that says a run is driving card `card_id`: `card:<card_id>`."""
        return f"card:{card_id}"

    @staticmethod
    def branch_claim(branch: str) -> str:
        """The key that says a run owns git branch `branch`: `branch:<branch>`."""
        return f"branch:{branch}"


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
