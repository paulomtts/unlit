from pathlib import Path
from typing import Protocol

from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.watch_read import WatchPoll, WatchStart


class WatchReader(Protocol):
    def start(self) -> WatchStart:
        """The machine-wide head of the events and the run database's store id, read in one snapshot; `WatchStart(0,
        None)` with no database file. Writes nothing."""
        ...

    def check_run(self, run_id: str) -> None:
        """Return when an `events` row or a `runs` row knows `run_id`, read in one snapshot of the run database; else
        `UnknownRunError(run_id, None)`. The id is never joined onto a path. Writes nothing."""
        ...

    def read(self, run_id: str | None, project: Path | None, after_seq: int) -> tuple[EventRow, ...]:
        """Every event whose `seq` is above `after_seq`, ascending by `seq`, narrowed to `run_id` and to the resolved
        folder `project` when given, read in one snapshot of the run database. A `run_id` no event and no `runs` row
        knows raises `UnknownRunError` first; a `project` with no `projects` row reads as no row. Writes nothing."""
        ...

    def poll(self, after_seq: int, run_id: str | None, project: Path | None, project_id: int | None) -> WatchPoll:
        """One poll, read in one snapshot on a connection of its own, closed before it returns: with a `project` whose
        `project_id` is still `None`, the project is looked up first, and while it has no `projects` row the poll is
        `WatchPoll(None, ())` with no row read; otherwise the rows above `after_seq`, ascending by `seq`, narrowed to
        `run_id` and to the project id when given, with that id. Writes nothing."""
        ...
