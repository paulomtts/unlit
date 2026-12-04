from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.continuable_checkpoint import is_continuable
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.ports.subtask_driver import SubtaskDriver
from unlit.modules.runs.application.services.base_only_lane_service import BaseOnlyLaneService
from unlit.modules.runs.application.services.bases_service import BasesService
from unlit.modules.runs.application.services.story_recorder_service import StoryRecorderService
from unlit.modules.runs.domain.census import StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.lane import LaneEscalated, LaneOutcome, LaneStopped
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.resume import CARD_WORKFLOW, RunCheckpoint
from unlit.modules.runs.domain.supervisor_plan import SupervisorPlan

RecorderFactory = Callable[[RunRecords, str, int | None, StoryRun | None, Mapping[str, SubtaskRun]], StoryRecorderService]
"""Builds one story's recorder from its records, story id, level, story row and subtask rows, as `StoryRecorderService`
does."""


class LaneService:
    """One story's lane: it drives the story's remaining subtasks in order through `driver` and answers the story's tip.

    Every row the lane writes and every outcome it builds go through one recorder per call, built by `recorders` over
    `records`. The lane is synchronous and takes no concurrency slot: the caller holds one around `run` when it needs one. Construction
    does nothing.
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

        A story with no entry in `plan.planned` answers `plan.tips[story.id]` with nothing read, written or driven.
        Otherwise, for each remaining subtask in order: a stop already triggered raises `LaneStopped` at that subtask,
        nothing more read or driven and the stop not triggered again; the subtask's card and its story's card are read
        from `board`, the subtask is recorded `started` (the story too, on the first), and it is driven with `commands`
        as a tuple and `stop` as it is. The checkpoint handed on is `plan.checkpoints[subtask id]` on a resume
        (`plan.resuming`); on any other run it is the subtask's newest open `task` checkpoint when it was saved under
        `task_digest` and still holds a turn, else `None`. The drive's warnings are kept whatever its status. A
        `stopped` drive raises `LaneStopped` before the phase it names, the stop left as it was; an `escalated` drive
        triggers the stop for the story, then raises `LaneEscalated` at its phase with its detail.

        Any other `Exception` triggers the stop for the story, then raises `LaneEscalated`, chained from it, with no
        phase and the detail `<type name>: <message>`, writing the planned row of the subtask in hand `escalated` when
        there is one. A `LaneEscalated` or `LaneStopped` is never wrapped; a `BaseException` that is not an `Exception`
        propagates untouched, nothing more written and the stop left as it was. Every outcome carries the subtasks
        completed and the warnings kept before it, in order, and the story's planned level. Only a lane that drove every
        remaining subtask writes `finished[story.id]`, the `done` outcome, and answers the planned tip; every other key
        of `finished` is left as it was.
        """
        planned = plan.planned.get(story.id)
        suite = tuple(commands)
        if planned is None:
            return plan.tips[story.id]
        story_row, subtask_rows = plan.rows[story.id]
        recorder = self._recorders(self._records, story.id, planned.level, story_row, subtask_rows)
        remaining = remaining_subtasks(planned.story)
        current: SubtaskPlan | None = None
        try:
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
