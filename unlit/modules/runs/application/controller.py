import asyncio
from pathlib import Path
from typing import Any

from unlit.kernel.stop import Command
from unlit.modules.runs.application.logic.board_prefix_of import board_prefix_of
from unlit.modules.runs.application.logic.suite_warnings import with_trailing_warnings
from unlit.modules.runs.application.services.board_run_service import BoardRunService
from unlit.modules.runs.application.services.card_run_service import CardRunService
from unlit.modules.runs.application.services.control_service import ControlService
from unlit.modules.runs.application.services.detach_board_service import DetachBoardService
from unlit.modules.runs.application.services.detach_run_service import DetachRunService
from unlit.modules.runs.application.services.dry_run_service import DryRunService
from unlit.modules.runs.application.services.milestone_run_service import MilestoneRunService
from unlit.modules.runs.application.services.reset_service import ResetService
from unlit.modules.runs.application.services.resume_service import ResumeService
from unlit.modules.runs.application.services.run_flags_service import RunFlagsService
from unlit.modules.runs.application.services.shape_check_service import ShapeCheckService
from unlit.modules.runs.application.services.story_run_service import StoryRunService
from unlit.modules.runs.contract import (
    BlockerCycle,
    BoardFailed,
    CancelResult,
    CancelRun,
    CheckpointMismatched,
    CheckRefused,
    CheckResult,
    CheckShape,
    Claimed,
    ControlRefused,
    ControlRequested,
    MilestoneBlockers,
    MilestoneNotFound,
    ParentlessCard,
    PauseResult,
    PauseRun,
    RecordsRefused,
    RepositoryBusy,
    ResetRefused,
    ResetResult,
    ResetRun,
    ResumeRefused,
    ResumeResult,
    ResumeRun,
    RunCard,
    RunDetached,
    RunFlagRefused,
    RunIsLive,
    RunMilestone,
    RunPreviewed,
    RunRefused,
    RunReported,
    RunReset,
    RunResult,
    RunResumed,
    RunStory,
    SettleRefused,
    SettleResult,
    SettleRun,
    ShapeChecked,
    SiblingsUnordered,
    StartRun,
    StoryBlocked,
    StoryNotFound,
    WalkFailed,
    WorkflowStepFailed,
)
from unlit.modules.runs.domain.errors import (
    BaseBranchError,
    BoardError,
    CensusOrderError,
    CheckpointMismatchError,
    ClaimedError,
    ControlRefusedError,
    DependencyCycleError,
    DetachRefusedError,
    InvalidProfileError,
    MilestoneBlockersError,
    MilestoneNotFoundError,
    NotResettableError,
    NotResumableError,
    ParentlessCardError,
    RecordsRefusedError,
    RepositoryBusyError,
    ResetOfLiveRunError,
    RunFlagError,
    RunIsLiveError,
    StoryBlockedError,
    StoryNotFoundError,
    SubtaskWalkError,
    UnknownRunError,
    UnreadableProfileError,
    WorkflowStepError,
)


class RunsController:
    """The runs module's use cases. Construction does nothing."""

    def __init__(
        self,
        card: CardRunService,
        story: StoryRunService,
        milestone: MilestoneRunService,
        board: BoardRunService,
        detached: DetachRunService,
        detached_board: DetachBoardService,
        dry: DryRunService,
        *,
        control: ControlService,
        reset: ResetService,
        resume: ResumeService,
        flags: RunFlagsService,
        check: ShapeCheckService,
    ) -> None:
        self._card = card
        self._story = story
        self._milestone = milestone
        self._board = board
        self._detached = detached
        self._detached_board = detached_board
        self._dry = dry
        self._control = control
        self._reset = reset
        self._resume = resume
        self._flags = flags
        self._shape_check = check

    def run(self, cmd: StartRun) -> RunResult:
        """Run `cmd`'s target once, fresh, to its end, and answer `RunReported` with its report, or the variant naming
        why it stopped short.

        A card, a milestone and a board run start no event loop of their own before their arguments are checked; a
        story run is driven in one event loop of its own, so calling `run` with a story target inside a running loop
        raises `RuntimeError`. With `cmd.detach` the run's engine runs in a detached child instead and the answer is
        `RunDetached` with the hand-off's payload; a detached run, a story run included, starts no event loop here.
        When `cmd.isolation_warning` is not `None`, a reported or detached payload's `warnings` (created when missing)
        ends with it, once, at the top level only. Each milestone of a board run runs on the prefix `<stem>`, or
        `<branch_prefix>-<stem>` when the target's `branch_prefix` is given, `<stem>` the milestone card's own.
        Every refusal and what is written are the run's, with or without `detach`: each `runs` error a fresh run can
        raise becomes its variant, its message `str(error)`, except `RecordsRefused`, which carries the store's kind
        and message alone; a `ValueError` is `RunRefused` with its class name as `kind`. Any other exception,
        `DetachRefusedError` included, and every `BaseException` that is not an `Exception`, propagates unchanged.

        With `cmd.dry_run` nothing runs and nothing is written: `detach` is refused first, as `RunRefused("a dry run
        writes nothing and cannot be detached")`, then a card target, as `RunRefused("a dry run previews a milestone, a
        story or the board and does not apply to a card")`, both before anything is read; otherwise the answer is
        `RunPreviewed` with the preview of the target's fresh run. A preview reads no run-only value, checks no claim
        and starts no event loop; its refusals are the run's, each mapped to the variant the run's gets.
        """
        try:
            if cmd.dry_run:
                return self._previewed(cmd)
            if cmd.detach:
                return RunDetached(with_trailing_warnings(self._detach(cmd), cmd.isolation_warning))
            return RunReported(with_trailing_warnings(self._started(cmd), cmd.isolation_warning))
        except StoryNotFoundError as error:
            return StoryNotFound(str(error))
        except StoryBlockedError as error:
            return StoryBlocked(error.story_id, error.blockers, str(error))
        except MilestoneNotFoundError as error:
            return MilestoneNotFound(str(error))
        except CensusOrderError as error:
            return SiblingsUnordered(str(error))
        except DependencyCycleError as error:
            return BlockerCycle(str(error))
        except MilestoneBlockersError as error:
            return MilestoneBlockers(str(error))
        except ValueError as error:
            return RunRefused(str(error), type(error).__name__)
        except ParentlessCardError as error:
            return ParentlessCard(str(error))
        except ClaimedError as error:
            return Claimed(error.key, error.run_id, str(error))
        except RunIsLiveError as error:
            return RunIsLive(error.run_id, str(error))
        except BoardError as error:
            return BoardFailed(str(error), error.error_type)
        except RecordsRefusedError as error:
            return RecordsRefused(error.kind, error.message)
        except RepositoryBusyError as error:
            return RepositoryBusy(error.repo, str(error))
        except WorkflowStepError as error:
            return WorkflowStepFailed(str(error))
        except SubtaskWalkError as error:
            return WalkFailed(str(error))
        except CheckpointMismatchError as error:
            return CheckpointMismatched(str(error))

    def pause(self, cmd: PauseRun) -> PauseResult:
        """Ask the process that holds `cmd.run_id` to park the run at its next phase boundary, with `cmd.repo_dir` as
        given: `ControlRequested` with the answer's payload, or `ControlRefused` with the store's refusal (its kind and
        message), nothing recorded. Reads no setting, no clock and no board, and starts no event loop; any other
        exception propagates."""
        return self._requested("pause", cmd.run_id, cmd.repo_dir)

    def cancel(self, cmd: CancelRun) -> CancelResult:
        """Ask the process that holds `cmd.run_id` to stop the run at its next phase boundary and close it for good, with
        `cmd.repo_dir` as given: `ControlRequested` with the answer's payload, or `ControlRefused` with the store's
        refusal (its kind and message), nothing recorded. Reads no setting, no clock and no board, and starts no event
        loop; any other exception propagates."""
        return self._requested("cancel", cmd.run_id, cmd.repo_dir)

    def reset(self, cmd: ResetRun) -> ResetResult:
        """Close the run `cmd.run_id` nobody is driving, as the repository `cmd.repo_dir` (as typed) recorded it:
        `RunReset` with the answer's payload, or `ResetRefused` with the refusal's kind and message, nothing written.

        The kinds are `UnknownRunError`, `RunIsLiveError` (a live lease, whether seen before the hold or met on
        entering it), `NotResettableError`, and the store's own (`RepoDirError`, `StoreBusyError`, ...) with its
        message alone. Reads no setting and no board, and starts no event loop; any other exception propagates.
        """
        try:
            return RunReset(self._reset.reset(cmd.run_id, cmd.repo_dir))
        except UnknownRunError as error:
            return ResetRefused("UnknownRunError", str(error))
        except (ResetOfLiveRunError, RunIsLiveError) as error:
            return ResetRefused("RunIsLiveError", str(error))
        except NotResettableError as error:
            return ResetRefused("NotResettableError", str(error))
        except RecordsRefusedError as error:
            return ResetRefused(error.kind, error.message)

    def resume(self, cmd: ResumeRun) -> ResumeResult:
        """Pick the run `cmd.run_id` of the repository `cmd.repo_dir` (as typed) back up from its checkpoints and drive
        it to an end, with the run's recorded settings and only `cmd`'s flags over them: `RunResumed` with its report,
        `RunFlagRefused` with the option and text of a flag that is malformed or does not fit the loaded run, or
        `ResumeRefused` with the refusal's kind and message.

        The flags are checked first (the suite, then the `--harness-timeout` values against every agent phase a run can
        dispatch, then the `--max-concurrent` and `--max-limit-wait` values), before anything is located or read; a
        `--max-concurrent` for a run that drives one card or one story is refused once the run is loaded, before
        anything is held or written. A given `max_concurrent` or `max_limit_wait_hours` replaces the recorded value in
        the resumed run's row; one not given keeps the recorded value. The kinds are the store's own (`RepoDirError`,
        `StoreBusyError`, ...) with its message alone, and otherwise the refusing error's class name with its text:
        `UnknownRunError`, `NotResumableError`, `RunIsLiveError`, `ClaimedError`, `CheckpointMismatchError`,
        `BoardError`, `RepositoryBusyError`, `WorkflowStepError`, `SubtaskWalkError`, and every other `ValueError`
        (`IsolationUnavailableError` among them). Reads no profile. A milestone run is driven in one event loop of its
        own, so resuming one inside a running loop raises `RuntimeError`; any other exception propagates.

        With `cmd.detach` the refusals are the same, `RunResumed` holds the hand-off's payload and the run is driven in a
        detached child, no event loop here. A log that cannot be opened or a child that cannot be started is
        `ResumeRefused` with its own kind and message, the run recorded `started` and its lease free.
        """
        try:
            commands, override = self._flags.resume_flags(
                cmd.verify, from_env=cmd.verify_from_env, verify_json=cmd.verify_json,
                harness_timeouts=cmd.harness_timeouts,
            )
            self._flags.resume_bounds(cmd.max_concurrent, cmd.max_limit_wait_hours)
            return RunResumed(self._resume.resume(
                cmd.run_id,
                cmd.repo_dir,
                commands=commands,
                allow_no_verification=cmd.allow_no_verification,
                isolation=cmd.isolation,
                harness_override=override,
                max_concurrent=cmd.max_concurrent,
                max_limit_wait_hours=cmd.max_limit_wait_hours,
                detach=cmd.detach,
            ))
        except RunFlagError as error:
            return RunFlagRefused(error.option, error.message)
        except (RecordsRefusedError, DetachRefusedError) as error:
            return ResumeRefused(error.kind, error.message)
        except (
            UnknownRunError,
            NotResumableError,
            RunIsLiveError,
            ClaimedError,
            CheckpointMismatchError,
            BoardError,
            RepositoryBusyError,
            WorkflowStepError,
            SubtaskWalkError,
            ValueError,
        ) as error:
            return ResumeRefused(type(error).__name__, str(error))

    def settle(self, cmd: SettleRun) -> SettleResult:
        """Check `run`'s flags and settle what a new run of `cmd`'s target starts with: `RunSettled` with the located
        repository, the settings (each the flag's when given, else the profile's, else the default), the existing
        branch it starts from, and the launcher and warning its isolation gives (both `None` for a dry run);
        `RunFlagRefused` with the option and text of a flag that is malformed or does not fit, decided before anything
        is located or read, or of a `--workflow` the profile does not hold, decided after the profile is read and
        before anything is probed; or `SettleRefused` with the store's kind and message for a repository it cannot locate (no
        profile read), or with the error's class name and text for an invalid or unreadable profile, a value that
        breaks a settings rule, an isolation this host cannot start (`IsolationUnavailableError`, no git run) or a base
        branch that does not exist (`BaseBranchError`). Writes nothing and starts no event loop; any other exception
        propagates."""
        try:
            return self._flags.settle(cmd)
        except RunFlagError as error:
            return RunFlagRefused(error.option, error.message)
        except RecordsRefusedError as error:
            return SettleRefused(error.kind, error.message)
        except BaseBranchError as error:
            return SettleRefused("BaseBranchError", str(error))
        except (InvalidProfileError, UnreadableProfileError, ValueError) as error:
            return SettleRefused(type(error).__name__, str(error))

    def check(self, cmd: CheckShape) -> CheckResult:
        """Check that the board of the repository `cmd.repo_dir` (as typed) has the shape a run accepts, for the
        milestone `cmd.milestone` names or, when it is `None`, for every open milestone: `ShapeChecked` with the
        answer's payload, unchanged, or `CheckRefused` with the refusal's kind and message, nothing written.

        The kinds are `MilestoneNotFoundError`, `CensusOrderError`, `DependencyCycleError`, `CardShapeError` (one line
        per misshapen milestone) and every other `ValueError` by its class name with its text, `BoardError` with its
        text, and the store's own (`RepoDirError`, `StoreBusyError`, ...) with its message alone. Plans nothing, reads
        no setting and starts no event loop; any other exception propagates.
        """
        try:
            return ShapeChecked(self._shape_check.check(cmd.repo_dir, cmd.milestone))
        except RecordsRefusedError as error:
            return CheckRefused(error.kind, error.message)
        except BoardError as error:
            return CheckRefused("BoardError", str(error))
        except ValueError as error:
            return CheckRefused(type(error).__name__, str(error))

    def _requested(self, command: Command, run_id: str, repo_dir: Path) -> ControlRequested | ControlRefused:
        try:
            return ControlRequested(self._control.request(run_id, command, repo_dir))
        except ControlRefusedError as error:
            return ControlRefused(error.kind, error.message)

    def _previewed(self, cmd: StartRun) -> RunResult:
        target = cmd.target
        if cmd.detach:
            return RunRefused("a dry run writes nothing and cannot be detached")
        if isinstance(target, RunCard):
            return RunRefused("a dry run previews a milestone, a story or the board and does not apply to a card")
        if isinstance(target, RunStory):
            return RunPreviewed(self._dry.story(
                target.story, root=cmd.root, base_branch=cmd.base_branch, branch_prefix=target.branch_prefix,
            ))
        if isinstance(target, RunMilestone):
            return RunPreviewed(self._dry.milestone(
                target.milestone, root=cmd.root, base_branch=cmd.base_branch, branch_prefix=target.branch_prefix,
                max_concurrent=target.max_concurrent,
            ))
        return RunPreviewed(self._dry.board(
            root=cmd.root, base_branch=cmd.base_branch, branch_prefix_of=board_prefix_of(target.branch_prefix),
            max_concurrent=target.max_concurrent,
        ))

    def _started(self, cmd: StartRun) -> dict[str, Any]:
        given = _arguments(cmd)
        target = cmd.target
        if isinstance(target, RunCard):
            return self._card.run(target.card_id, branch_prefix=target.branch_prefix, **given)
        if isinstance(target, RunStory):
            return asyncio.run(self._story.run(target.story, branch_prefix=target.branch_prefix, **given))
        if isinstance(target, RunMilestone):
            return self._milestone.run(
                target.milestone, branch_prefix=target.branch_prefix, max_concurrent=target.max_concurrent, **given,
            )
        return self._board.run(branch_prefix_of=board_prefix_of(target.branch_prefix), max_concurrent=target.max_concurrent, **given)

    def _detach(self, cmd: StartRun) -> dict[str, Any]:
        given = _arguments(cmd)
        target = cmd.target
        if isinstance(target, RunCard):
            return self._detached.card(target.card_id, branch_prefix=target.branch_prefix, **given)
        if isinstance(target, RunStory):
            return self._detached.story(target.story, branch_prefix=target.branch_prefix, **given)
        if isinstance(target, RunMilestone):
            return self._detached.milestone(
                target.milestone, branch_prefix=target.branch_prefix, max_concurrent=target.max_concurrent, **given,
            )
        return self._detached_board.run(
            branch_prefix_of=board_prefix_of(target.branch_prefix), max_concurrent=target.max_concurrent, **given,
        )


def _arguments(cmd: StartRun) -> dict[str, Any]:
    return {
        "root": cmd.root,
        "base_branch": cmd.base_branch,
        "commands": cmd.commands,
        "allow_no_verification": cmd.allow_no_verification,
        "launcher": cmd.launcher,
        "isolation_warning": cmd.isolation_warning,
        "harness_timeout": cmd.harness_timeout,
        "harness_timeouts": cmd.harness_timeouts,
        "max_limit_wait_hours": cmd.max_limit_wait_hours,
        "checks": cmd.checks,
        "task_edits": cmd.task_edits,
    }
