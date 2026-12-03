from contextlib import AbstractContextManager
from dataclasses import dataclass
from pathlib import Path

from unlit.kernel.limits import LimitHit
from unlit.modules.harness.domain.published import Isolation, Spawned


@dataclass(frozen=True)
class LimitReached:
    """The log reports a usage-limit hit: `hit`, the last limit line of its end."""

    hit: LimitHit


@dataclass(frozen=True)
class NoLimitReached:
    """The log reports no usage-limit hit: its end holds no limit line, or it cannot be read."""


ReadLimitResult = LimitReached | NoLimitReached


@dataclass(frozen=True)
class ArgvLeftAlone:
    """Nothing to move: the process goes on with its argv, and there is no warning."""


@dataclass(frozen=True)
class ArgvVisible:
    """The re-exec failed: the process goes on with its original argv and environment, and `warning` says the
    verification commands are visible in its command line."""

    warning: str


ReexecNeutralResult = ArgvLeftAlone | ArgvVisible


@dataclass(frozen=True)
class LogOpened:
    """The log exists at `log`, at mode exactly 0600, empty or with its earlier content; `report` is where its report
    will be written, not created."""

    log: Path
    report: Path


@dataclass(frozen=True)
class BoardLogTaken:
    """A board log already exists at `log`; it was left exactly as it was, and nothing was written."""

    log: Path


@dataclass(frozen=True)
class ReportWritten:
    """The report at `report` holds the text and one newline, at mode exactly 0600, replaced whole."""

    report: Path


@dataclass(frozen=True)
class Detached:
    """The child exists, in its own session, and has not run its body: call exactly one of `spawned.go` and
    `spawned.abort`, once."""

    spawned: Spawned


@dataclass(frozen=True)
class DetachRefused:
    """The files or the child could not be had, and nothing was spawned: `kind` is the refusing error's class name,
    `message` its text."""

    kind: str
    message: str


OpenRunLogResult = LogOpened | DetachRefused

OpenBoardLogResult = LogOpened | BoardLogTaken | DetachRefused

WriteReportResult = ReportWritten | DetachRefused

DetachResult = Detached | DetachRefused


@dataclass(frozen=True)
class IsolationResolved:
    """The request resolved: `isolation` is the launcher mode the run uses and the warning to show, if any."""

    isolation: Isolation


@dataclass(frozen=True)
class IsolationUnavailable:
    """The isolation mode `mode` was asked for by name and cannot start on this host; `detail` is the failed probe's
    reason, which starts with the probe's argv."""

    mode: str
    detail: str


ResolveIsolationResult = IsolationResolved | IsolationUnavailable


@dataclass(frozen=True)
class LockHeld:
    """The lock is held by the calling thread. Enter `lock` with `with` on that thread, at once: entering does not wait,
    and leaving the block, normally or by an exception, releases this hold and lets the exception through. The handle
    is entered once: entering it again raises `RuntimeError` and takes nothing."""

    lock: AbstractContextManager[None]


@dataclass(frozen=True)
class LockTimedOut:
    """The lock was not had within the wait: `path` is the lock file, `timeout` the wait used, in seconds. Nothing is
    held."""

    path: Path
    timeout: float


@dataclass(frozen=True)
class LockRefused:
    """The lock could not be asked for, and nothing new is held: `kind` is the refusing error's class name, `message`
    its text."""

    kind: str
    message: str


HoldProjectLockResult = LockHeld | LockTimedOut | LockRefused
