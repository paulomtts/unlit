from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.builds_a_base_alone import builds_a_base_alone
from unlit.modules.runs.application.logic.continuable_checkpoint import is_continuable
from unlit.modules.runs.application.logic.merged_base import resolver_card_id
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.ports.subtask_driver import SubtaskDriver
from unlit.modules.runs.application.services.base_only_lane_service import BaseOnlyLaneService
from unlit.modules.runs.application.services.bases_service import BasesService
from unlit.modules.runs.application.services.story_recorder_service import StoryRecorderService
from unlit.modules.runs.domain.census import StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.errors import BaseFailed
from unlit.modules.runs.domain.lane import LaneEscalated, LaneOutcome, LaneStopped
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.resume import CARD_WORKFLOW, RunCheckpoint
from unlit.modules.runs.domain.stack import RootPlan
from unlit.modules.runs.domain.supervisor_plan import SupervisorPlan

RecorderFactory = Callable[[RunRecords, str, int | None, StoryRun | None, Mapping[str, SubtaskRun]], StoryRecorderService]
"""Builds one story's recorder from its records, story id, level, story row and subtask rows, as `StoryRecorderService`
does."""


class LaneService:
    """One story's lane: it drives the story's remaining subtasks in order through `driver`, building the story's merged
    base through `bases` first when its root is `merged`, and answers the story's tip.

    A story the plan holds no pending entry for runs no lane of its own: it answers its tip, or, when it must still
    build its merged base alone, is handed to `base_only`. Every row the lane writes and every outcome it builds go
    through one recorder per call, built by `recorders` over `records`. The lane is synchronous and takes no concurrency
    slot: the caller holds one around `run` when it needs one, the paths that run no lane included. Construction does nothing.
    """

    def __init__(
        self,
        records: RunRecords,
        board: RunsBoard,
        bases: BasesService,
        base_only: BaseOnlyLaneService,
        driver: SubtaskDriver,
        recorders: RecorderFactory,
    ) -> None:
        self._records = records
        self._board = board
        self._bases = bases
        self._base_only = base_only
        self._driver = driver
        self._recorders = recorders

    def run(
        self,
        story: StoryPlan,
        *,
        plan: SupervisorPlan,
        repo_dir: Path,
        commands: Sequence[str],
        allow_no_verification: bool,
        task_digest: str,
        stop: StopSignal,
        finished: dict[str, LaneOutcome],
    ) -> str:
        """Run the lane of `story` under `plan` and answer the branch its stack ends on.

        `plan.roots[story.id]` and, on a merged root, `plan.tips` of every blocker, in `blockers` order, are read first;
        a missing one raises `KeyError` before anything is written. A story with no entry in `plan.planned` answers
        `plan.tips[story.id]` with nothing read, written or driven, unless it must build its merged base alone: then
        `base_only` runs it, and its answer and its exceptions are this call's. Otherwise `plan.rows[story.id]` is read,
        a missing entry raising `KeyError`, and `commands` reaches every callee as a tuple.

        On a merged root the base is built from the blockers' tips before the first subtask, its resolver continuing
        from `plan.checkpoints[base-<story id>]` when the plan holds one; once built, every outcome carries the root as
        its base. A failed base triggers the stop for the story, then raises `LaneEscalated` with no subtask,
        `failed_phase="base"` and the failure's detail; a base whose resolver a stop parked raises `LaneStopped` with no
        subtask, the stop left as it was.

        Before the base and before each subtask, a stop already triggered raises `LaneStopped` at that subtask (the
        first remaining one, for the base), nothing more built, read or driven and the stop not triggered again. For
        each remaining subtask in order, its card and its story's card are read from `board`, the subtask is recorded
        `started` (the story too, on the first), and it is driven with `stop` as it is. The checkpoint handed on is
        `plan.checkpoints[subtask id]` on a resume (`plan.resuming`); on any other run it is the subtask's newest open
        `task` checkpoint when it was saved under `task_digest` and still holds a turn, else `None`. The drive's
        warnings are kept whatever its status. A `stopped` drive raises `LaneStopped` before the phase it names, the
        stop left as it was; an `escalated` drive triggers the stop for the story, then raises `LaneEscalated` at its
        phase with its detail.

        Any other `Exception` triggers the stop for the story, then raises `LaneEscalated` with no phase and the detail
        `<type name>: <message>`, writing the planned row of the subtask in hand `escalated` when there is one. A
        `LaneEscalated` or `LaneStopped` is never wrapped; a `BaseException` that is not an `Exception` propagates
        untouched, nothing more written and the stop left as it was. Every lane exception raised for an error is
        chained from it. Every outcome carries the subtasks completed and the warnings kept before it, in order, and the
        story's planned level. Only a lane that drove every remaining subtask writes `finished[story.id]`, the `done`
        outcome, and answers the planned tip; every other key of `finished` is left as it was.
        """
        root_plan = plan.roots[story.id]
        planned = plan.planned.get(story.id)
        tips = [plan.tips[blocker] for blocker in root_plan.blockers] if root_plan.kind == "merged" else []
        suite = tuple(commands)
        if planned is None:
            if not builds_a_base_alone(story, root_plan):
                return plan.tips[story.id]
            return self._base_only.run(
                story, root_plan, tips, plan=plan, repo_dir=repo_dir, commands=suite,
                allow_no_verification=allow_no_verification, stop=stop, finished=finished,
            )
        story_row, subtask_rows = plan.rows[story.id]
        recorder = self._recorders(self._records, story.id, planned.level, story_row, subtask_rows)
        remaining = remaining_subtasks(planned.story)
        current: SubtaskPlan | None = None
        try:
            if root_plan.kind == "merged":
                self._build_base(
                    recorder, story.id, root_plan, tips, remaining, plan=plan, repo_dir=repo_dir, commands=suite,
                    allow_no_verification=allow_no_verification, stop=stop,
                )
            for position, subtask in enumerate(remaining):
                current = subtask
                self._run_subtask(
                    recorder, story.id, subtask, position == 0, plan=plan, repo_dir=repo_dir, commands=suite,
                    allow_no_verification=allow_no_verification, task_digest=task_digest, stop=stop,
                )
            outcome = recorder.done()
        except (LaneEscalated, LaneStopped):
            raise
        except Exception as error:
            stop.trigger(story.id)
            raise LaneEscalated(
                recorder.escalated(
                    None if current is None else current.id,
                    None,
                    f"{type(error).__name__}: {error}",
                    subtask_row=None if current is None else "planned",
                )
            ) from error
        finished[story.id] = outcome
        return planned.tip

    def _build_base(
        self,
        recorder: StoryRecorderService,
        story_id: str,
        root_plan: RootPlan,
        tips: Sequence[str],
        remaining: Sequence[SubtaskPlan],
        *,
        plan: SupervisorPlan,
        repo_dir: Path,
        commands: tuple[str, ...],
        allow_no_verification: bool,
        stop: StopSignal,
    ) -> None:
        if stop.triggered:
            raise LaneStopped(recorder.stopped(remaining[0].id, None))
        try:
            self._bases.build(
                root_plan,
                tips,
                repo_dir=repo_dir,
                commands=commands,
                allow_no_verification=allow_no_verification,
                story_id=story_id,
                stop=stop,
                resume_from=plan.checkpoints.get(resolver_card_id(story_id)),
            )
        except BaseFailed as error:
            if error.stopped:
                raise LaneStopped(recorder.stopped(None, None)) from error
            stop.trigger(story_id)
            raise LaneEscalated(recorder.escalated(None, "base", error.detail)) from error
        recorder.base_built(root_plan)

    def _run_subtask(
        self,
        recorder: StoryRecorderService,
        story_id: str,
        subtask: SubtaskPlan,
        first: bool,
        *,
        plan: SupervisorPlan,
        repo_dir: Path,
        commands: tuple[str, ...],
        allow_no_verification: bool,
        task_digest: str,
        stop: StopSignal,
    ) -> None:
        if stop.triggered:
            raise LaneStopped(recorder.stopped(subtask.id, None))
        card = self._board.show(subtask.id, repo_dir=repo_dir)
        parent = self._board.show(story_id, repo_dir=repo_dir)
        row = recorder.started(subtask_id=subtask.id, first=first)
        checkpoint = plan.checkpoints.get(subtask.id) if plan.resuming else self._open_checkpoint(subtask.id, task_digest)
        result = self._driver.drive(
            card=card, parent=parent, subtask=row, repo_dir=repo_dir, commands=commands,
            allow_no_verification=allow_no_verification, stop=stop, resume_from=checkpoint,
        )
        recorder.add_warnings(result.warnings)
        if result.status == "stopped":
            raise LaneStopped(recorder.stopped(subtask.id, result.before_phase, subtask_row="started"))
        if result.status == "escalated":
            stop.trigger(story_id)
            raise LaneEscalated(recorder.escalated(subtask.id, result.failed_phase, result.detail, subtask_row="started"))
        recorder.subtask_done(subtask.id, row.branch)

    def _open_checkpoint(self, card_id: str, task_digest: str) -> RunCheckpoint | None:
        found = self._records.latest_open_checkpoint(card_id, CARD_WORKFLOW)
        if found is not None and is_continuable(found.digest, found.agent, task_digest):
            return found
        return None
