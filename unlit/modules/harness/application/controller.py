from pathlib import Path

from unlit.modules.harness.application.logic.argv_guard import ARGV_VISIBLE_WARNING
from unlit.modules.harness.application.services.detach_service import DetachService
from unlit.modules.harness.application.services.isolation_service import IsolationService
from unlit.modules.harness.application.services.limit_service import LimitService
from unlit.modules.harness.application.services.lock_service import LockService
from unlit.modules.harness.application.services.reexec_neutral_service import ReexecNeutralService
from unlit.modules.harness.contract import (
    ArgvLeftAlone,
    ArgvVisible,
    BoardLogTaken,
    Detach,
    Detached,
    DetachRefused,
    DetachResult,
    HoldProjectLock,
    HoldProjectLockResult,
    IsolationResolved,
    IsolationUnavailable,
    LimitReached,
    LockHeld,
    LockRefused,
    LockTimedOut,
    LogOpened,
    NoLimitReached,
    OpenBoardLog,
    OpenBoardLogResult,
    OpenRunLog,
    OpenRunLogResult,
    ReadLimit,
    ReadLimitResult,
    ReexecNeutral,
    ReexecNeutralResult,
    ReportWritten,
    ResolveIsolation,
    ResolveIsolationResult,
    WriteReport,
    WriteReportResult,
)
from unlit.modules.harness.domain.errors import (
    IsolationUnavailableError,
    LockOrderError,
    LockTimeoutError,
    RunFolderUnavailableError,
    UnsafeNameError,
)

_REFUSED = (OSError, RunFolderUnavailableError, UnsafeNameError)
_LOCK_REFUSED = (LockOrderError, UnsafeNameError, OSError)


class HarnessController:
    def __init__(
        self,
        limits: LimitService,
        reexec_neutral: ReexecNeutralService,
        detach: DetachService,
        isolation: IsolationService,
        locks: LockService,
    ) -> None:
        self._limits = limits
        self._reexec_neutral = reexec_neutral
        self._detach = detach
        self._isolation = isolation
        self._locks = locks

    def read_limit(self, command: ReadLimit) -> ReadLimitResult:
        hit = self._limits.read_limit(command.log)
        return NoLimitReached() if hit is None else LimitReached(hit)

    def reexec_neutral(self, cmd: ReexecNeutral) -> ReexecNeutralResult:
        """Re-exec this process with no verification text in its argv; nothing comes back when the exec succeeds.

        `ArgvLeftAlone()` when there is nothing to move. `ArgvVisible(ARGV_VISIBLE_WARNING)` when the exec raised
        `OSError`: the process goes on with its argv and environment as they were. Any other exception propagates.
        """
        try:
            self._reexec_neutral.reexec_neutral(cmd.argv, cmd.environ)
        except OSError:
            return ArgvVisible(ARGV_VISIBLE_WARNING)
        return ArgvLeftAlone()

    def open_run_log(self, cmd: OpenRunLog) -> OpenRunLogResult:
        """`LogOpened(log, report)` once the run's log exists at mode 0600 (its folder made, its content kept); the
        report is not created. `DetachRefused` when the folder or the file cannot be had. Any other exception
        propagates."""
        try:
            log, report = self._detach.open_run_log(cmd.run_id)
        except _REFUSED as error:
            return DetachRefused(kind=type(error).__name__, message=str(error))
        return LogOpened(log=log, report=report)

    def open_board_log(self, cmd: OpenBoardLog) -> OpenBoardLogResult:
        """`LogOpened(log, report)` once the board's log is created empty at mode 0600; the report is not created.
        `BoardLogTaken(log)` when that log already exists, left as it was. `DetachRefused` when the folder or the file
        cannot be had. Any other exception propagates."""
        try:
            log, report = self._detach.open_board_log(cmd.stem)
        except FileExistsError as error:
            return BoardLogTaken(log=Path(error.filename))
        except _REFUSED as error:
            return DetachRefused(kind=type(error).__name__, message=str(error))
        return LogOpened(log=log, report=report)

    def write_report(self, cmd: WriteReport) -> WriteReportResult:
        """`ReportWritten(report)` once the report holds the text and one newline, replaced whole at mode 0600.
        `DetachRefused` when it cannot be written: an earlier report is kept and no temp file stays. Any other exception
        propagates."""
        try:
            report = self._detach.write_report(cmd.report, cmd.text)
        except _REFUSED as error:
            return DetachRefused(kind=type(error).__name__, message=str(error))
        return ReportWritten(report=report)

    def detach(self, cmd: Detach) -> DetachResult:
        """`Detached(spawned)` once the log is opened (created when missing, content kept, mode 0600) and the child
        forked; the child has not run `body`. `DetachRefused` when the log cannot be opened or the fork fails, and no
        child exists. Any other exception propagates."""
        try:
            spawned = self._detach.detach(cmd.body, cmd.log)
        except _REFUSED as error:
            return DetachRefused(kind=type(error).__name__, message=str(error))
        return Detached(spawned=spawned)

    def resolve_isolation(self, command: ResolveIsolation) -> ResolveIsolationResult:
        try:
            return IsolationResolved(self._isolation.resolve(command.requested))
        except IsolationUnavailableError as error:
            return IsolationUnavailable(error.mode, error.detail)

    def hold_project_lock(self, cmd: HoldProjectLock) -> HoldProjectLockResult:
        """`LockHeld(lock)` once the calling thread holds the lock: enter `lock` with `with` on this thread, at once.
        `LockTimedOut(path, timeout)` when the wait ran out, nothing held. `LockRefused` when this thread holds a
        different project lock, when `name` is not one path component (nothing made), or when the lock's folder or
        file cannot be had; nothing new is held. Any other exception propagates."""
        try:
            lock = self._locks.hold(cmd.repo_dir, cmd.name, cmd.timeout)
        except LockTimeoutError as error:
            return LockTimedOut(path=error.path, timeout=error.timeout)
        except _LOCK_REFUSED as error:
            return LockRefused(kind=type(error).__name__, message=str(error))
        return LockHeld(lock=lock)
