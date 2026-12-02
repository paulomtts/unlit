from dataclasses import dataclass
from typing import Literal

from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow
from unlit.modules.runstore.domain.mismatch import Mismatch


@dataclass(frozen=True)
class EventCheck:
    """What comparing a run's events with its projection found.

    `live`: the run's lease is live, so no event was read. `no_events`: the run has no node event. `unreadable`: the
    events could not be read or replayed, and `error` says why. `compared`: they were compared, and `mismatches` holds
    every disagreement in tree-walk order (empty when they agree).
    """

    state: Literal["live", "no_events", "unreadable", "compared"]
    error: str | None = None
    mismatches: tuple[Mismatch, ...] = ()


@dataclass(frozen=True)
class StatusRead:
    """One snapshot of the run database, as `status` reads it.

    `as_of_seq` is the events' head and `store_id` the database's id, both read first. `run_id` is the run asked for, or
    the default one, or `None` when there was no run to default to; `tree` is the run's tree as a plain dict (`None`
    when the run is not there). The rest is set only with a `tree`: the run's lease row and whether it is `live`; the
    `claims` the live lease holds, in key order (empty unless `live`); every control request, in `seq` order; and the
    event check.
    """

    as_of_seq: int
    store_id: str | None
    run_id: str | None
    tree: dict[str, object] | None
    lease: LeaseRow | None = None
    live: bool = False
    claims: tuple[str, ...] = ()
    requests: tuple[ControlRow, ...] = ()
    events: EventCheck | None = None
