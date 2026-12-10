from collections.abc import Mapping
from pathlib import Path
from typing import Protocol

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.domain.models import SubtaskRun
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.steps import SubtaskDrive, WalkEnd


class SubtaskWalker(Protocol):
    """What `runs` needs to walk a subtask through a workflow. A walker is bound to one run (its id, its folder and its
    agent settings) by whoever builds it."""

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
        """Walk `subtask` of story `story_id` through the `integrate` workflow to an end, and say how it ended.

        `extra_context` holds more binding keys; `stop` is the walk's only stop, or `None`; `resume_from` is a saved
        checkpoint, as the run's records hand it back, passed through untouched, or `None` to start at the first phase.
        Raises `CheckpointMismatchError` when the checkpoint was saved under another digest of the workflow, nothing run;
        `ValueError` when `resume_from` is a `RunCheckpoint` that carries no saved time, nothing run; `SubtaskWalkError`,
        its message the workflow's, when the workflow refused the walk; `RecordsRefusedError` with kind
        `StoreBusyError`, its message the store's, when a journal write gave up.
        """
        ...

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
        """Walk `subtask` of story `story_id` through the `task` workflow to an end, and say what the walk did.

        `card` is the subtask's card and `parent_story` its story's, as the board shows them; `extra_context` holds more
        binding keys; `stop` is the walk's only stop; `resume_from` is a checkpoint to continue, or `None` to start at
        the first phase. The answer carries the walk's status, failed phase, detail, the phase it parked before, the
        phase it resumed at, the results by phase, the phases it skipped and every warning, the walk's own then its
        runner's, in order. Raises `CheckpointMismatchError` when the checkpoint was saved under another digest of the
        workflow, nothing run; `ValueError` when `resume_from` carries no saved time, nothing run; `SubtaskWalkError`,
        its message the workflow's, when the workflow refused the walk; `RecordsRefusedError` with kind
        `StoreBusyError`, its message the store's, when a journal write gave up.
        """
        ...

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
        """Walk `subtask` of story `story_id` through the `repair` workflow (`fix`, then `recheck`, capped at the run's
        `max_fixes`) to an end, and say how it ended: from its first phase, or, given `resume_from`, from that saved
        checkpoint of the walk, its context (the report it was seeded with among it) and loop count kept. The walk
        carries the run's checker.

        `commands` are the verification commands; `extra_context` holds more binding keys, the report to repair from
        under `check` on a fresh walk; `stop` is the walk's only stop, or `None`. Raises `CheckpointMismatchError` when
        the checkpoint was saved under another digest of the workflow, nothing run; `ValueError` when `resume_from`
        carries no saved time, nothing run; `SubtaskWalkError`, its message the workflow's, when the workflow refused
        the walk, a run with no checker among them; `RecordsRefusedError` with kind `StoreBusyError`, its message the
        store's, when a journal write gave up.
        """
        ...
