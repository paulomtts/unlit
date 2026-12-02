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


@dataclass(frozen=True)
class LogsShown:
    """The `logs` payload: `run_id`, `story_id`, `card`, `phase`, `attempt`, `status`, `exit_code` and `artifacts` (each
    of `prompt`, `result`, `stdout`, `stderr` as `{path, present, text}`), paths kept as `Path` objects."""

    data: dict[str, object]


@dataclass(frozen=True)
class LogsRefused:
    """`logs` refused: `kind` is the refusing error's class name, `message` its text."""

    kind: str
    message: str


LogsResult = LogsShown | LogsRefused
