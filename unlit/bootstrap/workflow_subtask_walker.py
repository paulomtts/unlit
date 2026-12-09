from collections.abc import Mapping
from pathlib import Path
from typing import Protocol

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.contract import Run, SubtaskRun
from unlit.modules.runs.domain.errors import CheckpointMismatchError, RecordsRefusedError, SubtaskWalkError
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.steps import SubtaskDrive, WalkEnd
from unlit.modules.workflow.contract import (
    Adoption,
    AgentSettings,
    CheckpointMismatched,
    CheckpointRecord,
    HarnessAssignment,
    RunPlace,
    SavedCheckpoint,
    SubtaskSummary,
    SubtaskWalked,
    WalkBusy,
    WalkRefused,
    WalkSubtask,
    WalkSubtaskResult,
)
from unlit.modules.workflow.contract import Card as WorkflowCard


class _Workflow(Protocol):
    def walk_subtask(self, cmd: WalkSubtask) -> WalkSubtaskResult: ...


class WorkflowSubtaskWalker:
    """`SubtaskWalker` over the `workflow` module's controller, bound to the run `run` whose folder is `folder`: every
    walk records into that run and runs its agents with `run.config`'s launcher, harness map, timeouts and limit wait.
    Every `task` and `repair` walk carries `run.config.check` as its checker: its commands, its `max_fixes` and its
    protected paths; with no checker, and on every `integrate` walk, the walk carries none, and the workflow refuses a
    `repair` walk that carries none. A `repair` walk starts at its first phase, or continues the checkpoint it is
    given. Every `task` and `repair` walk carries `run.config.task_edits` as its flow; an `integrate` walk carries
    none."""

    def __init__(self, workflow: _Workflow, run: Run, folder: Path) -> None:
        self._workflow = workflow
        self._place = RunPlace(run.id, folder)
        config = run.config
        self._agents = AgentSettings(
            config.launcher,
            {role: HarnessAssignment(harness=each.harness, model=each.model) for role, each in config.harness_map.items()},
            config.harness_timeout,
            dict(config.harness_timeouts),
            config.max_limit_wait_hours,
        )
        check = config.check
        self._check_commands: tuple[str, ...] = () if check is None else tuple(check.commands)
        self._max_fixes = 2 if check is None else check.max_fixes
        self._protected: tuple[str, ...] = () if check is None else tuple(check.protected)
        self._task_edits = config.task_edits

    def walk_integrate(
        self,
        *,
        story_id: str,
        subtask: SubtaskRun,
        repo_dir: Path,
        commands: tuple[str, ...],
        extra_context: Mapping[str, object],
        stop: StopSignal | None,
        resume_from: object | None,
    ) -> WalkEnd:
        summary = self._walked(WalkSubtask(
            workflow="integrate", story_id=story_id, subtask=subtask, repo_dir=repo_dir, run=self._place,
            agents=self._agents, commands=commands, extra_context=extra_context, stop=stop,
            resume_from=_saved(resume_from) if isinstance(resume_from, RunCheckpoint) else None,
        ))
        return WalkEnd(summary.status, summary.failed_phase, summary.detail)

    def walk_task(
        self,
        *,
        story_id: str,
        subtask: SubtaskRun,
        repo_dir: Path,
        commands: tuple[str, ...],
        card: Card,
        parent_story: Card,
        extra_context: Mapping[str, object],
        stop: StopSignal,
        resume_from: RunCheckpoint | None,
    ) -> SubtaskDrive:
        summary = self._walked(WalkSubtask(
            workflow="task", story_id=story_id, subtask=subtask, repo_dir=repo_dir, run=self._place,
            agents=self._agents, commands=commands, card=_card(card), parent_story=_card(parent_story),
            extra_context=extra_context, stop=stop, resume_from=None if resume_from is None else _saved(resume_from),
            check_commands=self._check_commands, max_fixes=self._max_fixes, protected=self._protected,
            task_edits=self._task_edits,
        ))
        return SubtaskDrive(
            status=summary.status,
            failed_phase=summary.failed_phase,
            detail=summary.detail,
            before_phase=summary.before_phase,
            resumed_at=summary.resumed_at,
            results=dict(summary.results),
            warnings=tuple(summary.warnings),
            skipped=tuple(summary.skipped),
        )

    def walk_repair(
        self,
        *,
        story_id: str,
        subtask: SubtaskRun,
        repo_dir: Path,
        commands: tuple[str, ...],
        extra_context: Mapping[str, object],
        stop: StopSignal | None,
        resume_from: RunCheckpoint | None,
    ) -> WalkEnd:
        summary = self._walked(WalkSubtask(
            workflow="repair", story_id=story_id, subtask=subtask, repo_dir=repo_dir, run=self._place,
            agents=self._agents, commands=commands, extra_context=extra_context, stop=stop,
            resume_from=None if resume_from is None else _saved(resume_from),
            check_commands=self._check_commands, max_fixes=self._max_fixes, protected=self._protected,
            task_edits=self._task_edits,
        ))
        return WalkEnd(summary.status, summary.failed_phase, summary.detail)

    def _walked(self, cmd: WalkSubtask) -> SubtaskSummary:
        match self._workflow.walk_subtask(cmd):
            case SubtaskWalked(summary):
                return summary
            case WalkRefused(_phase, message):
                raise SubtaskWalkError(message)
            case WalkBusy(message):
                raise RecordsRefusedError("StoreBusyError", message)
            case CheckpointMismatched(message):
                raise CheckpointMismatchError(message)


def _card(card: Card) -> WorkflowCard:
    return WorkflowCard.model_validate(card.model_dump())


def _saved(checkpoint: RunCheckpoint) -> SavedCheckpoint:
    if checkpoint.saved_at is None:
        raise ValueError(f"checkpoint {checkpoint.card_id}#{checkpoint.seq} carries no saved time to continue from")
    floor = checkpoint.floor
    return SavedCheckpoint(
        checkpoint.run_id,
        checkpoint.card_id,
        checkpoint.seq,
        CheckpointRecord(
            checkpoint.workflow,
            checkpoint.digest,
            checkpoint.reason,
            dict(checkpoint.agent),
            checkpoint.saved_at,
            None if floor is None else Adoption(floor.phase, floor.loop, floor.source_run, floor.floor),
        ),
    )
