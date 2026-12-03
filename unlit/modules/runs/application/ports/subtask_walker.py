from collections.abc import Mapping
from pathlib import Path
from typing import Protocol

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.domain.models import SubtaskRun
from unlit.modules.runs.domain.steps import WalkEnd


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
        `SubtaskWalkError`, its message the workflow's, when the workflow refused the walk or a journal write gave up.
        """
        ...
