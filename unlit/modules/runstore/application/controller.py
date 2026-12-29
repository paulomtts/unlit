from collections.abc import Callable, Iterator

from unlit.modules.runstore.application.logic.holders import holder_entry
from unlit.modules.runstore.application.services.backup_service import BackupService
from unlit.modules.runstore.application.services.control_service import ControlService
from unlit.modules.runstore.application.services.events_service import EventsService
from unlit.modules.runstore.application.services.hold_service import HoldService
from unlit.modules.runstore.application.services.journal_service import JournalService
from unlit.modules.runstore.application.services.logs_service import LogsService
from unlit.modules.runstore.application.services.record_read_service import RecordReadService
from unlit.modules.runstore.application.services.runs_service import RunsService
from unlit.modules.runstore.application.services.status_service import StatusService
from unlit.modules.runstore.application.services.step_costs_service import StepCostsService
from unlit.modules.runstore.application.services.store_folders_service import StoreFoldersService
from unlit.modules.runstore.application.services.watch_service import WatchService
from unlit.modules.runstore.contract import (
    AdoptRun,
    AdoptRunResult,
    Applied,
    ApplyControls,
    ApplyControlsAsync,
    BackupRefused,
    BackupResult,
    BackupTaken,
    CheckpointCardsShown,
    CheckpointShown,
    ClaimEntry,
    ClaimFound,
    ClaimHeld,
    ClaimsSwapped,
    CommentsPending,
    ControlRecorded,
    ControlRequestRefused,
    ControlsApplied,
    EnqueueComment,
    EventsRefused,
    EventsResult,
    EventsShown,
    FailureCounted,
    FindLiveClaim,
    FindLiveClaimResult,
    FolderOpened,
    FolderRefused,
    HandOffRun,
    HoldRefused,
    HoldRun,
    HoldRunResult,
    LeaseHeld,
    LeaseNotHeld,
    LeaseShown,
    ListCheckpointCards,
    ListCheckpointCardsResult,
    ListRuns,
    LoadRun,
    LoadRunResult,
    LocateRepo,
    LocateRepoResult,
    LogsBroken,
    LogsFollowing,
    LogsRefused,
    LogsResult,
    LogsShown,
    MarkCommentPosted,
    OpenBoardsFolder,
    OpenBoardsFolderResult,
    OpenRunFolder,
    OpenRunFolderResult,
    PendingComments,
    PendingCommentsResult,
    ReadRecordedRun,
    ReadRecordedRunResult,
    ReadRefused,
    RecordAttempt,
    RecordCommentFailure,
    RecordCommentFailureResult,
    Recorded,
    RecordedUnreadable,
    RecordNotice,
    RecordPhase,
    RecordPhaseResult,
    RecordRefused,
    RecordRowResult,
    RecordRun,
    RecordStory,
    RecordSubtask,
    RecordSubtaskResult,
    RecordSubtaskRow,
    ReleaseHandedOff,
    ReleaseRun,
    RepoLocated,
    RequestControl,
    RequestControlResult,
    RunAdopted,
    RunHeld,
    RunLoaded,
    RunRecorded,
    RunsRefused,
    RunsResult,
    RunsShown,
    SaveCheckpoint,
    SaveCheckpointResult,
    SetLeaseHolder,
    ShowCheckpoint,
    ShowCheckpointResult,
    ShowEvents,
    ShowLiveLease,
    ShowLiveLeaseResult,
    ShowLogs,
    ShowOpenCheckpoint,
    ShowOpenCheckpointResult,
    ShowRunCheckpoint,
    ShowRunCheckpointResult,
    ShowStatus,
    ShowStepCosts,
    ShowStepCostsResult,
    ShowTakeover,
    StatusRefused,
    StatusResult,
    StatusShown,
    StepCostsRefused,
    StepCostsShown,
    SwapClaims,
    SwapClaimsResult,
    TakeBackup,
    TakeoverShown,
    WatchBroken,
    WatchEvents,
    WatchFollowing,
    WatchRefused,
    WatchResult,
    WatchShown,
)
from unlit.modules.runstore.domain.comment_row import COMMENT_ATTEMPTS
from unlit.modules.runstore.domain.errors import (
    BackupRefusedError,
    ClaimHeldError,
    CliError,
    CorruptJournalError,
    JournalError,
    LeaseHeldError,
    LeaseLostError,
    NoRunOpenError,
    RefusedValueError,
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
    RefusedValueError,
)


def _kind(error: BaseException) -> str:
    """The class name a refusal of `error` reports."""
    return error.kind if isinstance(error, RefusedValueError) else type(error).__name__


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
        holds: HoldService,
        reads: RecordReadService,
        step_costs: StepCostsService,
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
        self._holds = holds
        self._reads = reads
        self._step_costs = step_costs

    def status(self, cmd: ShowStatus) -> StatusResult:
        try:
            data = self._status.status(cmd.run_id, cmd.repo_dir)
        except _REFUSED as error:
            return StatusRefused(kind=_kind(error), message=str(error))
        return StatusShown(data)

    def runs(self, cmd: ListRuns) -> RunsResult:
        try:
            data = self._runs.runs(cmd.repo_dir, cmd.all_projects, cmd.limit, cmd.before)
        except _REFUSED as error:
            return RunsRefused(kind=_kind(error), message=str(error))
        return RunsShown(data)

    def events(self, cmd: ShowEvents) -> EventsResult:
        try:
            data = self._events.events(cmd.run_id, cmd.escalations, cmd.project, cmd.after_seq, cmd.limit, cmd.tail, cmd.before_seq)
        except _REFUSED as error:
            return EventsRefused(kind=_kind(error), message=str(error))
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
            return LogsRefused(kind=_kind(error), message=str(error))
        return LogsShown(data)

    def watch(self, cmd: WatchEvents) -> WatchResult:
        try:
            if cmd.follow:
                hello, lines = self._watch.follow(cmd.run_id, cmd.all_runs, cmd.project, cmd.since, cmd.since_seq, cmd.from_now)
                return WatchFollowing(hello, _until_refused(lines, WatchBroken))
            data = self._watch.show(cmd.run_id, cmd.all_runs, cmd.project, cmd.since, cmd.since_seq, cmd.from_now)
        except _REFUSED as error:
            return WatchRefused(kind=_kind(error), message=str(error))
        return WatchShown(data)

    def backup(self, cmd: TakeBackup) -> BackupResult:
        try:
            data = self._backup.backup(cmd.out)
        except _REFUSED as error:
            return BackupRefused(kind=_kind(error), message=str(error))
        return BackupTaken(data)

    def open_run_folder(self, cmd: OpenRunFolder) -> OpenRunFolderResult:
        """`FolderOpened(path)` once the run's folder exists; `FolderRefused` with the `OSError`'s class name and text
        when it cannot be made. Any other exception propagates."""
        try:
            path = self._folders.run_folder(cmd.run_id)
        except OSError as error:
            return FolderRefused(kind=_kind(error), message=str(error))
        return FolderOpened(path)

    def open_boards_folder(self, cmd: OpenBoardsFolder) -> OpenBoardsFolderResult:
        """`FolderOpened(path)` once the boards folder exists; `FolderRefused` with the `OSError`'s class name and text
        when it cannot be made. Any other exception propagates."""
        try:
            path = self._folders.boards_folder()
        except OSError as error:
            return FolderRefused(kind=_kind(error), message=str(error))
        return FolderOpened(path)

    def record_phase(self, cmd: RecordPhase) -> RecordPhaseResult:
        """`Recorded()` once the phase is written; `RecordRefused` with the error's class name and text when the store
        gave up after its retries (`StoreBusyError`) or this process holds no run (`NoRunOpenError`). Any other
        exception propagates."""
        try:
            self._journal.record_phase(cmd)
        except (StoreBusyError, NoRunOpenError) as error:
            return RecordRefused(kind=_kind(error), message=str(error))
        return Recorded()

    def record_subtask(self, cmd: RecordSubtask) -> RecordSubtaskResult:
        """`Recorded()` once the subtask is written; `RecordRefused` with the error's class name and text when the store
        gave up after its retries (`StoreBusyError`) or this process holds no run (`NoRunOpenError`). Any other
        exception propagates."""
        try:
            self._journal.record_subtask(cmd)
        except (StoreBusyError, NoRunOpenError) as error:
            return RecordRefused(kind=_kind(error), message=str(error))
        return Recorded()

    def save_checkpoint(self, cmd: SaveCheckpoint) -> SaveCheckpointResult:
        """`Recorded()` once the checkpoint is saved; `RecordRefused` with the error's class name and text when the
        store gave up after its retries (`StoreBusyError`) or this process holds no run (`NoRunOpenError`). Any other
        exception propagates."""
        try:
            self._journal.save_checkpoint(cmd)
        except (StoreBusyError, NoRunOpenError) as error:
            return RecordRefused(kind=_kind(error), message=str(error))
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
            return ControlRequestRefused(kind=_kind(error), message=str(error))
        return ControlRecorded(record)

    def hold_run(self, cmd: HoldRun) -> HoldRunResult:
        """`RunHeld(token)` once the lease is taken and the run's records are open; `LeaseHeld` when another live
        process holds the lease, `ClaimHeld` for the first claim another run's live lease holds, `HoldRefused` for a
        repository that is no folder or a store refusal; nothing taken. Any other exception propagates."""
        try:
            return RunHeld(self._holds.hold(cmd))
        except LeaseHeldError as error:
            return LeaseHeld(holder_entry(error.holder))
        except ClaimHeldError as error:
            return ClaimHeld(ClaimEntry(error.key, holder_entry(error.holder)))
        except _REFUSED as error:
            return HoldRefused(_kind(error), str(error))

    def swap_claims(self, cmd: SwapClaims) -> SwapClaimsResult:
        """`ClaimsSwapped()` once the claims of the open hold `cmd.token` are exactly `cmd.claims`, under the same token;
        `ClaimHeld` for the first key, in the order given, another run's live lease holds, the hold's claims as they
        were; `HoldRefused` for a token no open hold has, nothing written, or a store refusal, the hold's claims as they
        were. `LeaseLostError` and any other exception propagate."""
        try:
            self._holds.reclaim(cmd)
        except ClaimHeldError as error:
            return ClaimHeld(ClaimEntry(error.key, holder_entry(error.holder)))
        except (*_REFUSED, NoRunOpenError) as error:
            return HoldRefused(_kind(error), str(error))
        return ClaimsSwapped()

    def adopt_run(self, cmd: AdoptRun) -> AdoptRunResult:
        """`RunAdopted()` once the lease is taken over and the run's records are open; `LeaseNotHeld` when the lease
        is no longer under the token; `HoldRefused` for a repository that is no folder or a store refusal. Any other
        exception propagates."""
        try:
            self._holds.adopt(cmd)
        except LeaseLostError as error:
            return LeaseNotHeld(_kind(error), str(error))
        except _REFUSED as error:
            return HoldRefused(_kind(error), str(error))
        return RunAdopted()

    def release_run(self, cmd: ReleaseRun) -> Applied:
        """`Applied()` once the hold is ended; every error propagates."""
        self._holds.release(cmd)
        return Applied()

    def hand_off_run(self, cmd: HandOffRun) -> Applied:
        """`Applied()` once the hold is handed off; every error propagates."""
        self._holds.hand_off(cmd)
        return Applied()

    def show_takeover(self, cmd: ShowTakeover) -> TakeoverShown:
        """The lease the hold displaced, or `None`; reads only."""
        return TakeoverShown(self._holds.took_over(cmd))

    def set_lease_holder(self, cmd: SetLeaseHolder) -> Applied:
        """`Applied()` once the holder is recorded; every error propagates."""
        self._holds.set_holder(cmd)
        return Applied()

    def release_handed_off(self, cmd: ReleaseHandedOff) -> Applied:
        """`Applied()` once the claims and the lease are released; every error propagates."""
        self._holds.release_handed_off(cmd)
        return Applied()

    def apply_controls(self, cmd: ApplyControls) -> ControlsApplied:
        """The work's value, each control addressed to the hold applied while it ran; the work's error propagates."""
        return ControlsApplied(self._holds.controlled(cmd))

    async def apply_controls_async(self, cmd: ApplyControlsAsync) -> ControlsApplied:
        """The awaited work's value, each control addressed to the hold applied while it ran; the work's error and a
        cancellation propagate."""
        return ControlsApplied(await self._holds.controlled_async(cmd))

    def record_run(self, cmd: RecordRun) -> RecordRowResult:
        """`Recorded()` once the run row is written; `RecordRefused` when the store gave up after its retries or this
        process holds no run. Any other exception, `LeaseLostError` among them, propagates."""
        try:
            self._holds.record_run(cmd)
        except (StoreBusyError, NoRunOpenError) as error:
            return RecordRefused(kind=_kind(error), message=str(error))
        return Recorded()

    def record_story(self, cmd: RecordStory) -> RecordRowResult:
        """`Recorded()` once the story row is written; `RecordRefused` when the store gave up after its retries or this
        process holds no run. Any other exception, `LeaseLostError` among them, propagates."""
        try:
            self._holds.record_story(cmd)
        except (StoreBusyError, NoRunOpenError) as error:
            return RecordRefused(kind=_kind(error), message=str(error))
        return Recorded()

    def record_subtask_row(self, cmd: RecordSubtaskRow) -> RecordRowResult:
        """`Recorded()` once the subtask row is written; `RecordRefused` when the store gave up after its retries or this
        process holds no run. Any other exception, `LeaseLostError` among them, propagates."""
        try:
            self._holds.record_subtask_row(cmd)
        except (StoreBusyError, NoRunOpenError) as error:
            return RecordRefused(kind=_kind(error), message=str(error))
        return Recorded()

    def record_attempt(self, cmd: RecordAttempt) -> RecordRowResult:
        """`Recorded()` once the attempt row is written; `RecordRefused` when the store gave up after its retries or this
        process holds no run. Any other exception, `LeaseLostError` among them, propagates."""
        try:
            self._holds.record_attempt(cmd)
        except (StoreBusyError, NoRunOpenError) as error:
            return RecordRefused(kind=_kind(error), message=str(error))
        return Recorded()

    def record_notice(self, cmd: RecordNotice) -> RecordRowResult:
        """`Recorded()` once the notice event is written; `RecordRefused` when the store gave up after its retries or this
        process holds no run. Any other exception propagates: `LeaseLostError`, and `ValueError` for a kind that is not
        a notice."""
        try:
            self._holds.record_notice(cmd)
        except (StoreBusyError, NoRunOpenError) as error:
            return RecordRefused(kind=_kind(error), message=str(error))
        return Recorded()

    def show_checkpoint(self, cmd: ShowCheckpoint) -> ShowCheckpointResult:
        """`CheckpointShown` with the held run's checkpoint or `None`; `RecordRefused` when this process holds no run
        or the store gave up. Any other exception propagates."""
        try:
            return CheckpointShown(self._holds.latest_checkpoint(cmd))
        except (StoreBusyError, NoRunOpenError) as error:
            return RecordRefused(kind=_kind(error), message=str(error))

    def locate_repo(self, cmd: LocateRepo) -> LocateRepoResult:
        """`RepoLocated(root)`; `ReadRefused` with `RepoDirError` for a repository that is no folder."""
        try:
            return RepoLocated(self._reads.locate(cmd))
        except _REFUSED as error:
            return ReadRefused(_kind(error), str(error))

    def load_run(self, cmd: LoadRun) -> LoadRunResult:
        """`RunLoaded` with the run or `None`; `ReadRefused` for a repository that is no folder or a store refusal."""
        try:
            return RunLoaded(self._reads.load_run(cmd))
        except _REFUSED as error:
            return ReadRefused(_kind(error), str(error))

    def read_recorded_run(self, cmd: ReadRecordedRun) -> ReadRecordedRunResult:
        """`RunRecorded` with the replayed run; `RecordedUnreadable("<class>: <text>")` when its records cannot be
        read, a run with no events included."""
        try:
            return RunRecorded(self._reads.recorded_run(cmd))
        except (*_REFUSED, JournalError) as error:
            return RecordedUnreadable(f"{_kind(error)}: {error}")

    def show_open_checkpoint(self, cmd: ShowOpenCheckpoint) -> ShowOpenCheckpointResult:
        """`CheckpointShown` with the newest open checkpoint or `None`; `ReadRefused` for a store refusal."""
        try:
            return CheckpointShown(self._reads.open_checkpoint(cmd))
        except _REFUSED as error:
            return ReadRefused(_kind(error), str(error))

    def show_run_checkpoint(self, cmd: ShowRunCheckpoint) -> ShowRunCheckpointResult:
        """`CheckpointShown` with the run's checkpoint or `None` (an unknown run included); `ReadRefused` for a store
        refusal. Needs no hold: the answer is the same whether or not this process holds a run."""
        try:
            return CheckpointShown(self._reads.run_checkpoint(cmd))
        except _REFUSED as error:
            return ReadRefused(_kind(error), str(error))

    def list_checkpoint_cards(self, cmd: ListCheckpointCards) -> ListCheckpointCardsResult:
        """`CheckpointCardsShown` with the pairs; `ReadRefused` for a store refusal."""
        try:
            return CheckpointCardsShown(self._reads.checkpoint_cards(cmd))
        except _REFUSED as error:
            return ReadRefused(_kind(error), str(error))

    def find_live_claim(self, cmd: FindLiveClaim) -> FindLiveClaimResult:
        """`ClaimFound` with the first live conflict or `None`; `ReadRefused` for a repository that is no folder or a
        store refusal. Never creates the project."""
        try:
            return ClaimFound(self._reads.live_claim(cmd))
        except _REFUSED as error:
            return ReadRefused(_kind(error), str(error))

    def show_live_lease(self, cmd: ShowLiveLease) -> ShowLiveLeaseResult:
        """`LeaseShown` with the live lease or `None`; `ReadRefused` for a repository that is no folder or a store
        refusal. Never creates the project."""
        try:
            return LeaseShown(self._reads.live_lease(cmd))
        except _REFUSED as error:
            return ReadRefused(_kind(error), str(error))

    def enqueue_comment(self, cmd: EnqueueComment) -> RecordRowResult:
        """`Recorded()` once queued (a key already queued is left as it was); `RecordRefused` when this process holds
        no run or the store gave up. Any other exception propagates."""
        try:
            self._holds.enqueue_comment(cmd)
        except (StoreBusyError, NoRunOpenError) as error:
            return RecordRefused(kind=_kind(error), message=str(error))
        return Recorded()

    def mark_comment_posted(self, cmd: MarkCommentPosted) -> RecordRowResult:
        """`Recorded()` once marked; an unknown key changes nothing. `RecordRefused` as `enqueue_comment`."""
        try:
            self._holds.mark_comment_posted(cmd)
        except (StoreBusyError, NoRunOpenError) as error:
            return RecordRefused(kind=_kind(error), message=str(error))
        return Recorded()

    def record_comment_failure(self, cmd: RecordCommentFailure) -> RecordCommentFailureResult:
        """`FailureCounted` with the new count, 0 for an unknown key, and the limit; `RecordRefused` as
        `enqueue_comment`."""
        try:
            return FailureCounted(self._holds.record_comment_failure(cmd), COMMENT_ATTEMPTS)
        except (StoreBusyError, NoRunOpenError) as error:
            return RecordRefused(kind=_kind(error), message=str(error))

    def pending_comments(self, cmd: PendingComments) -> PendingCommentsResult:
        """`CommentsPending` with the pending comments, oldest first; `ReadRefused` for a store refusal."""
        try:
            return CommentsPending(self._reads.pending_comments(cmd))
        except _REFUSED as error:
            return ReadRefused(_kind(error), str(error))

    def show_step_costs(self, cmd: ShowStepCosts) -> ShowStepCostsResult:
        """`StepCostsShown` with the newest step costs of the class on the machine, newest first, `()` when none;
        `StepCostsRefused` with the error's class name and text for a limit outside 1 to 500 (`ValueError`) or a store
        refusal (busy, read, schema). Any other exception propagates."""
        try:
            costs = self._step_costs.show(cmd.kind, cmd.limit)
        except _REFUSED as error:
            return StepCostsRefused(kind=_kind(error), message=str(error))
        return StepCostsShown(costs)


def _until_refused[B](lines: Iterator[dict[str, object]], broken: Callable[[str, str], B]) -> Iterator[dict[str, object] | B]:
    try:
        yield from lines
    except _REFUSED as error:
        yield broken(_kind(error), str(error))
