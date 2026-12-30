from collections.abc import Awaitable, Callable, Iterator, Mapping, Sequence
from contextlib import AbstractContextManager, contextmanager
from pathlib import Path
from typing import Protocol, cast

from unlit.kernel.stop import Command, StopSignal
from unlit.modules.runs.contract import Attempt, Run, StoryRun, SubtaskRun
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.control_request import ControlRequest
from unlit.modules.runs.domain.errors import ClaimHeldError, ControlRefusedError, LeaseHeldError, RecordsRefusedError
from unlit.modules.runs.domain.resume import CheckpointFloor, RunCheckpoint
from unlit.modules.runstore.contract import (
    AdoptRun,
    AdoptRunResult,
    Applied,
    ApplyControls,
    ApplyControlsAsync,
    CheckpointCardsShown,
    CheckpointShown,
    ClaimFound,
    ClaimHeld,
    ClaimsSwapped,
    ControlRecorded,
    ControlRequestRefused,
    ControlsApplied,
    FindLiveClaim,
    FindLiveClaimResult,
    HandOffRun,
    HolderEntry,
    HoldRefused,
    HoldRun,
    HoldRunResult,
    LeaseHeld,
    LeaseNotHeld,
    LeaseShown,
    ListCheckpointCards,
    ListCheckpointCardsResult,
    LoadRun,
    LoadRunResult,
    LocateRepo,
    LocateRepoResult,
    ReadRefused,
    RecordAttempt,
    RecordNotice,
    RecordRefused,
    RecordRowResult,
    RecordRun,
    RecordStory,
    RecordSubtaskRow,
    ReleaseHandedOff,
    ReleaseRun,
    RepoLocated,
    RequestControl,
    RequestControlResult,
    RunAdopted,
    RunHeld,
    RunLoaded,
    SavedEntry,
    SetLeaseHolder,
    ShowCheckpoint,
    ShowCheckpointResult,
    ShowLiveLease,
    ShowLiveLeaseResult,
    ShowOpenCheckpoint,
    ShowOpenCheckpointResult,
    ShowRunCheckpoint,
    ShowRunCheckpointResult,
    ShowTakeover,
    SwapClaims,
    SwapClaimsResult,
    TakeoverShown,
)

_NOT_LOCATED = "no repository was located before the run's records were used"


class _Runstore(Protocol):
    def locate_repo(self, cmd: LocateRepo) -> LocateRepoResult: ...

    def hold_run(self, cmd: HoldRun) -> HoldRunResult: ...

    def adopt_run(self, cmd: AdoptRun) -> AdoptRunResult: ...

    def release_run(self, cmd: ReleaseRun) -> Applied: ...

    def hand_off_run(self, cmd: HandOffRun) -> Applied: ...

    def swap_claims(self, cmd: SwapClaims) -> SwapClaimsResult: ...

    def show_takeover(self, cmd: ShowTakeover) -> TakeoverShown: ...

    def set_lease_holder(self, cmd: SetLeaseHolder) -> Applied: ...

    def release_handed_off(self, cmd: ReleaseHandedOff) -> Applied: ...

    def apply_controls(self, cmd: ApplyControls) -> ControlsApplied: ...

    async def apply_controls_async(self, cmd: ApplyControlsAsync) -> ControlsApplied: ...

    def record_run(self, cmd: RecordRun) -> RecordRowResult: ...

    def record_story(self, cmd: RecordStory) -> RecordRowResult: ...

    def record_subtask_row(self, cmd: RecordSubtaskRow) -> RecordRowResult: ...

    def record_attempt(self, cmd: RecordAttempt) -> RecordRowResult: ...

    def record_notice(self, cmd: RecordNotice) -> RecordRowResult: ...

    def show_checkpoint(self, cmd: ShowCheckpoint) -> ShowCheckpointResult: ...

    def load_run(self, cmd: LoadRun) -> LoadRunResult: ...

    def show_open_checkpoint(self, cmd: ShowOpenCheckpoint) -> ShowOpenCheckpointResult: ...
    def show_run_checkpoint(self, cmd: ShowRunCheckpoint) -> ShowRunCheckpointResult: ...

    def list_checkpoint_cards(self, cmd: ListCheckpointCards) -> ListCheckpointCardsResult: ...

    def find_live_claim(self, cmd: FindLiveClaim) -> FindLiveClaimResult: ...

    def show_live_lease(self, cmd: ShowLiveLease) -> ShowLiveLeaseResult: ...

    def request_control(self, cmd: RequestControl) -> RequestControlResult: ...


class RunstoreRunRecords:
    """`RunRecords` over the `runstore` module's controller, called in-process. The records are those of the repository
    the last `locate` answered; a call that needs a repository before any `locate` raises
    `RecordsRefusedError("RepoDirError", ...)` with nothing sent. A store refusal of `record_notice` is dropped; every
    other write's raises `RecordsRefusedError`. `LeaseLostError` crosses unchanged."""

    def __init__(self, runstore: _Runstore) -> None:
        self._runstore = runstore
        self._root: Path | None = None

    def locate(self, repo_dir: Path) -> Path:
        match self._runstore.locate_repo(LocateRepo(repo_dir)):
            case RepoLocated(root):
                self._root = root
                return root
            case ReadRefused(kind, message):
                raise RecordsRefusedError(kind, message)

    def hold(self, run_id: str, claims: Sequence[str]) -> AbstractContextManager[str]:
        return self._held(run_id, tuple(claims))

    @contextmanager
    def _held(self, run_id: str, claims: tuple[str, ...]) -> Iterator[str]:
        match self._runstore.hold_run(HoldRun(self._located(), run_id, claims)):
            case RunHeld(token):
                held = token
            case LeaseHeld(holder):
                raise LeaseHeldError(_lease(holder))
            case ClaimHeld(claim):
                raise ClaimHeldError(_claim(claim.key, claim.holder))
            case HoldRefused(kind, message):
                raise RecordsRefusedError(kind, message)
        failed = True
        try:
            yield held
            failed = False
        finally:
            self._runstore.release_run(ReleaseRun(held, failed))

    def hand_off(self, token: str) -> None:
        self._runstore.hand_off_run(HandOffRun(token))

    def reclaim(self, token: str, claims: Sequence[str]) -> None:
        match self._runstore.swap_claims(SwapClaims(token, tuple(claims))):
            case ClaimsSwapped():
                return
            case ClaimHeld(claim):
                raise ClaimHeldError(_claim(claim.key, claim.holder))
            case HoldRefused(kind, message):
                raise RecordsRefusedError(kind, message)

    def adopt(self, run_id: str, token: str) -> AbstractContextManager[None]:
        return self._adopted(run_id, token)

    @contextmanager
    def _adopted(self, run_id: str, token: str) -> Iterator[None]:
        match self._runstore.adopt_run(AdoptRun(self._located(), run_id, token)):
            case RunAdopted():
                pass
            case LeaseNotHeld(kind, message) | HoldRefused(kind, message):
                raise RecordsRefusedError(kind, message)
        failed = True
        try:
            yield None
            failed = False
        finally:
            self._runstore.release_run(ReleaseRun(token, failed))

    def set_holder(self, run_id: str, token: str, pid: int) -> None:
        self._runstore.set_lease_holder(SetLeaseHolder(self._located(), run_id, token, pid))

    def release_handed_off(self, run_id: str, token: str) -> None:
        self._runstore.release_handed_off(ReleaseHandedOff(self._located(), run_id, token))

    def took_over(self, token: str) -> LeaseHolder | None:
        holder = self._runstore.show_takeover(ShowTakeover(token)).holder
        return None if holder is None else _lease(holder)

    def controlled[T](self, work: Callable[[], T], *, token: str, stop: StopSignal) -> T:
        return cast(T, self._runstore.apply_controls(ApplyControls(token, work, stop)).value)

    async def controlled_async[T](self, work: Awaitable[T], *, token: str, stop: StopSignal) -> T:
        applied = await self._runstore.apply_controls_async(ApplyControlsAsync(token, work, stop))
        return cast(T, applied.value)

    def record_run(self, run: Run) -> None:
        _written(self._runstore.record_run(RecordRun(run.model_dump(mode="json"))))

    def record_story(self, story: StoryRun) -> None:
        _written(self._runstore.record_story(RecordStory(story.model_dump(mode="json"))))

    def record_subtask(self, story_id: str, subtask: SubtaskRun) -> None:
        _written(self._runstore.record_subtask_row(RecordSubtaskRow(story_id, subtask.model_dump(mode="json"))))

    def record_attempt(self, story_id: str, subtask_id: str, phase_name: str, attempt: Attempt) -> None:
        _written(self._runstore.record_attempt(
            RecordAttempt(story_id, subtask_id, phase_name, attempt.model_dump(mode="json"))
        ))

    def record_notice(
        self, kind: str, payload: Mapping[str, object], *, story_id: str | None = None, card_id: str | None = None,
    ) -> None:
        self._runstore.record_notice(RecordNotice(kind, dict(payload), story_id, card_id))

    def load_run(self, run_id: str) -> Run | None:
        match self._runstore.load_run(LoadRun(self._located(), run_id)):
            case RunLoaded(run):
                return None if run is None else Run.model_validate(run)
            case ReadRefused(kind, message):
                raise RecordsRefusedError(kind, message)

    def latest_checkpoint(self, card_id: str) -> RunCheckpoint | None:
        return _shown(self._runstore.show_checkpoint(ShowCheckpoint(card_id, False)))

    def run_checkpoint(self, run_id: str, card_id: str, *, turn_only: bool = False) -> RunCheckpoint | None:
        return _shown(self._runstore.show_run_checkpoint(ShowRunCheckpoint(run_id, card_id, turn_only)))

    def latest_open_checkpoint(self, card_id: str, workflow: str) -> RunCheckpoint | None:
        return _shown(self._runstore.show_open_checkpoint(ShowOpenCheckpoint(card_id, workflow)))

    def live_claim(self, keys: Sequence[str], *, excluding: str | None) -> ClaimHolder | None:
        match self._runstore.find_live_claim(FindLiveClaim(self._located(), tuple(keys), excluding)):
            case ClaimFound(claim):
                return None if claim is None else _claim(claim.key, claim.holder)
            case ReadRefused(kind, message):
                raise RecordsRefusedError(kind, message)

    def request_control(self, run_id: str, command: Command, repo_dir: Path) -> ControlRequest:
        match self._runstore.request_control(RequestControl(run_id, command, repo_dir)):
            case ControlRecorded(record):
                return ControlRequest(
                    command=command,
                    effective=record.effective,
                    requested_at=record.row.requested_at,
                    already_requested=record.already,
                )
            case ControlRequestRefused(kind, message):
                raise ControlRefusedError(kind, message)

    def live_lease(self, run_id: str) -> LeaseHolder | None:
        match self._runstore.show_live_lease(ShowLiveLease(self._located(), run_id)):
            case LeaseShown(holder):
                return None if holder is None else _lease(holder)
            case ReadRefused(kind, message):
                raise RecordsRefusedError(kind, message)

    def checkpoint_cards(self, run_id: str) -> list[tuple[str, str]]:
        match self._runstore.list_checkpoint_cards(ListCheckpointCards(run_id)):
            case CheckpointCardsShown(pairs):
                return list(pairs)
            case ReadRefused(kind, message):
                raise RecordsRefusedError(kind, message)

    def _located(self) -> Path:
        if self._root is None:
            raise RecordsRefusedError("RepoDirError", _NOT_LOCATED)
        return self._root


def _written(result: RecordRowResult) -> None:
    if isinstance(result, RecordRefused):
        raise RecordsRefusedError(result.kind, result.message)


def _shown(result: ShowCheckpointResult | ShowOpenCheckpointResult | ShowRunCheckpointResult) -> RunCheckpoint | None:
    match result:
        case CheckpointShown(saved):
            return None if saved is None else _checkpoint(saved)
        case RecordRefused(kind, message) | ReadRefused(kind, message):
            raise RecordsRefusedError(kind, message)


def _checkpoint(saved: SavedEntry) -> RunCheckpoint:
    entry = saved.checkpoint
    floor = entry.floor
    return RunCheckpoint(
        run_id=saved.run_id,
        card_id=saved.card_id,
        seq=saved.seq,
        workflow=entry.workflow,
        digest=entry.digest,
        reason=entry.reason,
        agent=entry.agent,
        saved_at=entry.saved_at,
        floor=None if floor is None else CheckpointFloor(floor.phase, floor.loop, floor.source_run, floor.floor),
    )


def _lease(holder: HolderEntry) -> LeaseHolder:
    return LeaseHolder(holder.run_id, holder.pid, holder.host, holder.heartbeat_at)


def _claim(key: str, holder: HolderEntry) -> ClaimHolder:
    return ClaimHolder(key, holder.run_id, holder.pid, holder.host, holder.heartbeat_at)
