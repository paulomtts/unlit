from pathlib import Path
from typing import Protocol

from unlit.modules.runstore.domain.events_read import EventsRead


class EventsReader(Protocol):
    def read_run(
        self, run_id: str, after_seq: int | None, limit: int | None, tail: int | None, before_seq: int | None
    ) -> EventsRead:
        """`run_id`'s events in one window, ascending by `seq`, with the machine-wide head, read in one snapshot of the
        run database whose first read is the head, so no row is above it.

        The flags are already checked. `tail` given keeps the run's last `tail` events; else `before_seq` given keeps
        the nearest `limit` below it (all with no `limit`); else the first `limit` above `after_seq` (0 when `None`). A
        run no event and no `runs` row knows raises `UnknownRunError`; a known run with no event in the window is an
        empty read. Writes nothing.
        """
        ...

    def read_escalations(self, project: Path | None, after_seq: int | None, limit: int | None) -> EventsRead:
        """Every run's escalation events, or only the resolved folder `project`'s, the first `limit` above `after_seq`
        (0 when `None`), ascending by `seq`, with the machine-wide head, read in one snapshot whose first read is the
        head. A `project` with no `projects` row is an empty read. Writes nothing.
        """
        ...
