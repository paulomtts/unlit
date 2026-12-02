from dataclasses import dataclass

from unlit.modules.runstore.domain.event_row import EventRow


@dataclass(frozen=True)
class EventsRead:
    """One snapshot of the run database, as `events` reads it: the events' head (machine-wide, read first) and the rows
    of the window, ascending by `seq`, none above `head`."""

    head: int
    rows: tuple[EventRow, ...]
