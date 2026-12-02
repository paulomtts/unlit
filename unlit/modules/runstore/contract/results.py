from dataclasses import dataclass


@dataclass(frozen=True)
class StatusShown:
    """The run's status payload: `run`, `stories`, `rows`, `control`, `warnings`, `integrity`, `as_of_seq`,
    `store_id`, its values keeping their `Path` and `datetime` objects."""

    data: dict[str, object]


@dataclass(frozen=True)
class StatusRefused:
    """`status` refused: `kind` is the refusing error's class name, `message` its text."""

    kind: str
    message: str


StatusResult = StatusShown | StatusRefused


@dataclass(frozen=True)
class RunsShown:
    """The `runs` payload: `runs` (one entry per run, newest first), `as_of_seq` and `store_id`, its values keeping their
    `Path` and `datetime` objects."""

    data: dict[str, object]


@dataclass(frozen=True)
class RunsRefused:
    """`runs` refused: `kind` is the refusing error's class name, `message` its text."""

    kind: str
    message: str


RunsResult = RunsShown | RunsRefused




@dataclass(frozen=True)
class EventsShown:
    """The `events` payload: `events` (one line per event, ascending by `gseq`) and `head`, the machine-wide head."""

    data: dict[str, object]


@dataclass(frozen=True)
class EventsRefused:
    """`events` refused: `kind` is the refusing error's class name, `message` its text."""

    kind: str
    message: str


EventsResult = EventsShown | EventsRefused
