from dataclasses import dataclass

from unlit.modules.runstore.domain.event_row import EventRow


@dataclass(frozen=True)
class WatchStart:
    """Where a `watch --follow` stream starts: the events' machine-wide head and the run database's store id, read in one
    snapshot; `0` and `None` with no database file."""

    head: int
    store_id: str | None


@dataclass(frozen=True)
class WatchPoll:
    """One poll of a `watch --follow` stream: the rows above its cursor, ascending by `seq`, and the `--project` id the
    poll knew, `None` while that project has no `projects` row or when no project was asked for."""

    project_id: int | None
    rows: tuple[EventRow, ...]
