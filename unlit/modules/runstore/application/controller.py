from collections.abc import Callable, Iterator

from unlit.modules.runstore.application.services.backup_service import BackupService
from unlit.modules.runstore.application.services.control_service import ControlService
from unlit.modules.runstore.application.services.events_service import EventsService
from unlit.modules.runstore.application.services.journal_service import JournalService
from unlit.modules.runstore.application.services.logs_service import LogsService
from unlit.modules.runstore.application.services.runs_service import RunsService
from unlit.modules.runstore.application.services.status_service import StatusService
from unlit.modules.runstore.application.services.store_folders_service import StoreFoldersService
from unlit.modules.runstore.application.services.watch_service import WatchService
from unlit.modules.runstore.contract import (
    BackupRefused,
    BackupResult,
    BackupTaken,
    ControlRecorded,
    ControlRequestRefused,
    EventsRefused,
    EventsResult,
    EventsShown,
    FolderOpened,
    FolderRefused,
    ListRuns,
    LogsBroken,
    LogsFollowing,
    LogsRefused,
    LogsResult,
    LogsShown,
    OpenBoardsFolder,
    OpenBoardsFolderResult,
    OpenRunFolder,
    OpenRunFolderResult,
    Recorded,
    RecordPhase,
    RecordPhaseResult,
    RecordRefused,
    RecordSubtask,
    RecordSubtaskResult,
    RequestControl,
    RequestControlResult,
    RunsRefused,
    RunsResult,
    RunsShown,
    SaveCheckpoint,
    SaveCheckpointResult,
    ShowEvents,
    ShowLogs,
    ShowStatus,
    StatusRefused,
    StatusResult,
    StatusShown,
    TakeBackup,
    WatchBroken,
    WatchEvents,
    WatchFollowing,
    WatchRefused,
    WatchResult,
    WatchShown,
)
from unlit.modules.runstore.domain.errors import (
    BackupRefusedError,
    CliError,
    CorruptJournalError,
    NoRunOpenError,
    RepoDirError,
    StoreBusyError,
    StoreColumnsError,
    StoreReadError,
    StoreSchemaError,
    UnknownRunError,
)

_REFUSED = (
    CliError,
    UnknownRunError,
    RepoDirError,
    StoreSchemaError,
    StoreColumnsError,
    StoreReadError,
    StoreBusyError,
    CorruptJournalError,
    BackupRefusedError,
    ValueError,
)


class RunstoreController:
    def __init__(
        self,
        status: StatusService,
        runs: RunsService,
        events: EventsService,
        logs: LogsService,
        watch: WatchService,
        backup: BackupService,
        folders: StoreFoldersService,
        *,
        journal: JournalService,
        control: ControlService,
    ) -> None:
        self._status = status
        self._runs = runs
        self._events = events
        self._logs = logs
        self._watch = watch
        self._backup = backup
        self._folders = folders
        self._journal = journal
        self._control = control

    def status(self, cmd: ShowStatus) -> StatusResult:
        try:
            data = self._status.status(cmd.run_id, cmd.repo_dir)
        except _REFUSED as error:
            return StatusRefused(kind=type(error).__name__, message=str(error))
        return StatusShown(data)

    def runs(self, cmd: ListRuns) -> RunsResult:
        try:
            data = self._runs.runs(cmd.repo_dir, cmd.all_projects, cmd.limit, cmd.before)
        except _REFUSED as error:
            return RunsRefused(kind=type(error).__name__, message=str(error))
        return RunsShown(data)

    def events(self, cmd: ShowEvents) -> EventsResult:
        try:
            data = self._events.events(cmd.run_id, cmd.escalations, cmd.project, cmd.after_seq, cmd.limit, cmd.tail, cmd.before_seq)
        except _REFUSED as error:
            return EventsRefused(kind=type(error).__name__, message=str(error))
        return EventsShown(data)

    def logs(self, cmd: ShowLogs) -> LogsResult:
        try:
            if cmd.since_offset is not None and not cmd.follow:
                raise CliError("--since-offset needs --follow: it resumes a stream, and without --follow there is no stream")
            if cmd.follow:
                hello, lines = self._logs.follow(cmd.run_id, cmd.card, cmd.phase, cmd.attempt, cmd.since_offset or 0, cmd.repo_dir)
                return LogsFollowing(hello, _until_refused(lines, LogsBroken))
            data = self._logs.show(cmd.run_id, cmd.card, cmd.phase, cmd.attempt, cmd.repo_dir)
        except _REFUSED as error:
            return LogsRefused(kind=type(error).__name__, message=str(error))
        return LogsShown(data)

    def watch(self, cmd: WatchEvents) -> WatchResult:
        try:
            if cmd.follow:
                hello, lines = self._watch.follow(cmd.run_id, cmd.all_runs, cmd.project, cmd.since, cmd.since_seq, cmd.from_now)
                return WatchFollowing(hello, _until_refused(lines, WatchBroken))
            data = self._watch.show(cmd.run_id, cmd.all_runs, cmd.project, cmd.since, cmd.since_seq, cmd.from_now)
        except _REFUSED as error:
            return WatchRefused(kind=type(error).__name__, message=str(error))
        return WatchShown(data)

    def backup(self, cmd: TakeBackup) -> BackupResult:
        try:
            data = self._backup.backup(cmd.out)
        except _REFUSED as error:
            return BackupRefused(kind=type(error).__name__, message=str(error))
        return BackupTaken(data)

    def open_run_folder(self, cmd: OpenRunFolder) -> OpenRunFolderResult:
        """`FolderOpened(path)` once the run's folder exists; `FolderRefused` with the `OSError`'s class name and text
        when it cannot be made. Any other exception propagates."""
        try:
            path = self._folders.run_folder(cmd.run_id)
        except OSError as error:
            return FolderRefused(kind=type(error).__name__, message=str(error))
        return FolderOpened(path)

    def open_boards_folder(self, cmd: OpenBoardsFolder) -> OpenBoardsFolderResult:
        """`FolderOpened(path)` once the boards folder exists; `FolderRefused` with the `OSError`'s class name and text
        when it cannot be made. Any other exception propagates."""
        try:
            path = self._folders.boards_folder()
        except OSError as error:
            return FolderRefused(kind=type(error).__name__, message=str(error))
        return FolderOpened(path)

    def record_phase(self, cmd: RecordPhase) -> RecordPhaseResult:
        """`Recorded()` once the phase is written; `RecordRefused` with the error's class name and text when the store
        gave up after its retries (`StoreBusyError`) or this process holds no run (`NoRunOpenError`). Any other
        exception propagates."""
        try:
            self._journal.record_phase(cmd)
        except (StoreBusyError, NoRunOpenError) as error:
            return RecordRefused(kind=type(error).__name__, message=str(error))
        return Recorded()

    def record_subtask(self, cmd: RecordSubtask) -> RecordSubtaskResult:
        """`Recorded()` once the subtask is written; `RecordRefused` with the error's class name and text when the store
        gave up after its retries (`StoreBusyError`) or this process holds no run (`NoRunOpenError`). Any other
        exception propagates."""
        try:
            self._journal.record_subtask(cmd)
        except (StoreBusyError, NoRunOpenError) as error:
            return RecordRefused(kind=type(error).__name__, message=str(error))
        return Recorded()

    def save_checkpoint(self, cmd: SaveCheckpoint) -> SaveCheckpointResult:
        """`Recorded()` once the checkpoint is saved; `RecordRefused` with the error's class name and text when the
        store gave up after its retries (`StoreBusyError`) or this process holds no run (`NoRunOpenError`). Any other
        exception propagates."""
        try:
            self._journal.save_checkpoint(cmd)
        except (StoreBusyError, NoRunOpenError) as error:
            return RecordRefused(kind=type(error).__name__, message=str(error))
        return Recorded()

    def request_control(self, cmd: RequestControl) -> RequestControlResult:
        """`ControlRecorded` with the store's record once the request is recorded or found already covered;
        `ControlRequestRefused` with the error's class name and text for every refusal (`UnknownRunError`,
        `NotRunningError`, `DeadRunError`, `NotAcceptingError`, `RepoDirError`, an unknown command's `ValueError`, the
        store's schema, column, read and busy errors), nothing written. Any other exception, a busy write's
        `sqlite3.OperationalError` included, propagates."""
        try:
            record = self._control.request(cmd.run_id, cmd.command, cmd.repo_dir)
        except _REFUSED as error:
            return ControlRequestRefused(kind=type(error).__name__, message=str(error))
        return ControlRecorded(record)


def _until_refused[B](lines: Iterator[dict[str, object]], broken: Callable[[str, str], B]) -> Iterator[dict[str, object] | B]:
    try:
        yield from lines
    except _REFUSED as error:
        yield broken(type(error).__name__, str(error))
