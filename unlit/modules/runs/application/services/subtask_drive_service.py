from collections.abc import Sequence
from pathlib import Path

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.gate_context import gate_context
from unlit.modules.runs.application.ports.subtask_walker import SubtaskWalker
from unlit.modules.runs.domain.models import SubtaskRun
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.steps import SubtaskDrive


class SubtaskDriveService:
    """Drives one subtask of a run through the `task` workflow over `walker`, a walker bound to that run; it fits
    `SubtaskDriver`."""

    def __init__(self, walker: SubtaskWalker) -> None:
        self._walker = walker

    def drive(
        self,
        *,
        card: Card,
        parent: Card,
        subtask: SubtaskRun,
        repo_dir: Path,
        commands: Sequence[str],
        allow_no_verification: bool,
        stop: StopSignal,
        resume_from: RunCheckpoint | None,
    ) -> SubtaskDrive:
        """Walk `subtask` of the story `parent` through the `task` workflow once, and answer the walk's drive unchanged.

        The walk gets `commands` as a tuple, `card` and `parent`, the four gate keys `gate_context` gives for
        `commands` and `allow_no_verification`, `stop` itself and `resume_from` as given. Nothing is caught: an
        escalation is `status == "escalated"`, a stop `"stopped"`, and `CheckpointMismatchError`, `SubtaskWalkError`,
        `RecordsRefusedError` or any other exception of the walk propagates unchanged.
        """
        return self._walker.walk_task(
            story_id=parent.id,
            subtask=subtask,
            repo_dir=repo_dir,
            commands=tuple(commands),
            card=card,
            parent_story=parent,
            extra_context=gate_context(commands, allow_no_verification),
            stop=stop,
            resume_from=resume_from,
        )
