from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class ClaimHolder:
    """A claim key and the lease of the run that holds it.

    `key` is the claim key (`card:<id>` or `branch:<name>`), `run_id` the run whose lease holds it, `pid` and `host`
    that lease's process, `heartbeat_at` its last heartbeat, an aware UTC datetime. Equal by value.
    """

    key: str
    run_id: str
    pid: int
    host: str
    heartbeat_at: datetime


@dataclass(frozen=True)
class LeaseHolder:
    """The live lease that holds a run: `run_id` the run, `pid` and `host` its process, `heartbeat_at` its last
    heartbeat, an aware UTC datetime. Equal by value."""

    run_id: str
    pid: int
    host: str
    heartbeat_at: datetime
