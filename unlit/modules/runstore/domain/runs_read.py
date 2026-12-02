from dataclasses import dataclass

from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.run_summary import RunSummary


@dataclass(frozen=True)
class RunsEntry:
    """One run of a `runs` listing: its summary as listed (`lease` unset), its lease row (`None` when it has none), and
    whether that lease is live (`False` without one)."""

    summary: RunSummary
    lease: LeaseRow | None
    live: bool


@dataclass(frozen=True)
class RunsRead:
    """One snapshot of the run database, as `runs` reads it: the events' head (`as_of_seq`), the database's id
    (`store_id`, `None` when it has none), and the listed runs in listing order (newest first)."""

    as_of_seq: int
    store_id: str | None
    entries: tuple[RunsEntry, ...]
