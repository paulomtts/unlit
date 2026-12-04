import asyncio
from typing import Any

from unlit.modules.runs.application.services.board_run_service import BoardRunService
from unlit.modules.runs.application.services.card_run_service import CardRunService
from unlit.modules.runs.application.services.detach_board_service import DetachBoardService
from unlit.modules.runs.application.services.detach_run_service import DetachRunService
from unlit.modules.runs.application.services.milestone_run_service import MilestoneRunService
from unlit.modules.runs.application.services.story_run_service import StoryRunService
from unlit.modules.runs.contract import (
    BlockerCycle,
    BoardFailed,
    CheckpointMismatched,
    Claimed,
    MilestoneBlockers,
    MilestoneNotFound,
    ParentlessCard,
    RecordsRefused,
    RepositoryBusy,
    RunCard,
    RunDetached,
    RunIsLive,
    RunMilestone,
    RunRefused,
    RunReported,
    RunResult,
    RunStory,
    SiblingsUnordered,
    StartRun,
    StoryBlocked,
    StoryNotFound,
    WalkFailed,
    WorkflowStepFailed,
)
from unlit.modules.runs.domain.errors import (
    BoardError,
    CensusOrderError,
    CheckpointMismatchError,
    ClaimedError,
    DependencyCycleError,
    MilestoneBlockersError,
    MilestoneNotFoundError,
    ParentlessCardError,
    RecordsRefusedError,
    RepositoryBusyError,
    RunIsLiveError,
    StoryBlockedError,
    StoryNotFoundError,
    SubtaskWalkError,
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
    ) -> None:
        self._card = card
        self._story = story
        self._milestone = milestone
        self._board = board
        self._detached = detached
        self._detached_board = detached_board

    def run(self, cmd: StartRun) -> RunResult:
        """Run `cmd`'s target once, fresh, to its end, and answer `RunReported` with its report, or the variant naming
        why it stopped short.

        A card, a milestone and a board run start no event loop of their own before their arguments are checked; a
        story run is driven in one event loop of its own, so calling `run` with a story target inside a running loop
        raises `RuntimeError`. With `cmd.detach` the run's engine runs in a detached child instead and the answer is
        `RunDetached` with the hand-off's payload; a detached run, a story run included, starts no event loop here.
        Every refusal and what is written are the run's, with or without `detach`: each `runs` error a fresh run can
        raise becomes its variant, its message `str(error)`; any other exception, `DetachRefusedError` included, and
        every `BaseException` that is not an `Exception`, propagates unchanged.
        """
        try:
            if cmd.detach:
                return RunDetached(self._detach(cmd))
            return RunReported(self._started(cmd))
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
            return RunRefused(str(error))
        except ParentlessCardError as error:
            return ParentlessCard(str(error))
        except ClaimedError as error:
            return Claimed(error.key, error.run_id, str(error))
        except RunIsLiveError as error:
            return RunIsLive(error.run_id, str(error))
        except BoardError as error:
            return BoardFailed(str(error), error.error_type)
        except RecordsRefusedError as error:
            return RecordsRefused(error.kind, str(error))
        except RepositoryBusyError as error:
            return RepositoryBusy(error.repo, str(error))
        except WorkflowStepError as error:
            return WorkflowStepFailed(str(error))
        except SubtaskWalkError as error:
            return WalkFailed(str(error))
        except CheckpointMismatchError as error:
            return CheckpointMismatched(str(error))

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
        return self._board.run(branch_prefix_of=target.branch_prefix_of, max_concurrent=target.max_concurrent, **given)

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
            branch_prefix_of=target.branch_prefix_of, max_concurrent=target.max_concurrent, **given,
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
    }
