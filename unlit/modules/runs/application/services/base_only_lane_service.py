from collections.abc import Sequence
from pathlib import Path

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.merged_base import resolver_card_id
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.services.bases_service import BasesService
from unlit.modules.runs.application.services.story_recorder_service import StoryRecorderService
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.errors import BaseFailed
from unlit.modules.runs.domain.lane import LaneEscalated, LaneOutcome, LaneStopped
from unlit.modules.runs.domain.stack import RootPlan
from unlit.modules.runs.domain.supervisor_plan import SupervisorPlan


class BaseOnlyLaneService:
    """The lane of a story with no subtasks: it builds the story's merged base through `bases` and answers the story's
    tip.

    The lane writes no row of its own: every outcome it builds has `level=None`, no subtask and no warnings. The rows a
    base's resolver writes are `bases`'. The caller decides that the lane runs, and holds a concurrency slot around
    `run` when it needs one. Construction does nothing.
    """

    def __init__(self, bases: BasesService, records: RunRecords) -> None:
        self._bases = bases
        self._records = records

    def run(
        self,
        story: StoryPlan,
        root_plan: RootPlan,
        tips: Sequence[str],
        *,
        plan: SupervisorPlan,
        repo_dir: Path,
        commands: Sequence[str],
        allow_no_verification: bool,
        stop: StopSignal,
        finished: dict[str, LaneOutcome],
    ) -> str:
        """Build `root_plan`'s branch from `tips` (the blockers' tips, in `root_plan.blockers` order) and answer
        `plan.tips[story.id]`.

        A stop already triggered raises `LaneStopped` with the `stopped` outcome before anything is built, and the stop
        is not triggered again. The base's resolver continues from `plan.checkpoints[base-<story id>]` when the plan
        holds one; no other checkpoint is handed on. A resolver a stop parked raises `LaneStopped` with the `stopped`
        outcome and leaves the stop as it was. A failed base triggers the stop for the story, then raises
        `LaneEscalated` with `failed_phase="base"` and the failure's detail. Any other `Exception` triggers the stop
        for the story, then raises `LaneEscalated` with no phase and the detail `<type name>: <message>`. Each lane
        exception is chained from the error that caused it. A `BaseException` that is not an `Exception` propagates
        untouched, the stop left as it was. Only a built base writes `finished[story.id]`, the `done` outcome carrying
        `root_plan` as its base; every other key of `finished` is left as it was.
        """
        recorder = StoryRecorderService.without_rows(self._records, story.id)
        if stop.triggered:
            raise LaneStopped(recorder.stopped(None, None))
        try:
            self._bases.build(
                root_plan,
                tips,
                repo_dir=repo_dir,
                commands=commands,
                allow_no_verification=allow_no_verification,
                story_id=story.id,
                stop=stop,
                resume_from=plan.checkpoints.get(resolver_card_id(story.id)),
            )
        except BaseFailed as error:
            if error.stopped:
                raise LaneStopped(recorder.stopped(None, None)) from error
            stop.trigger(story.id)
            raise LaneEscalated(recorder.escalated(None, "base", error.detail)) from error
        except Exception as error:
            stop.trigger(story.id)
            raise LaneEscalated(recorder.escalated(None, None, f"{type(error).__name__}: {error}")) from error
        recorder.base_built(root_plan)
        finished[story.id] = recorder.done()
        return plan.tips[story.id]
