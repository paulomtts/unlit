from pathlib import Path
from typing import Protocol

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.domain.models import SubtaskRun
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.steps import SubtaskDrive


class SubtaskDriver(Protocol):
    """What `runs` needs to drive one subtask of a run through its workflow. A driver is bound to one run (its id, its
    records and its runner) by whoever builds it."""

    def drive(
        self,
        *,
        card: Card,
        parent: Card,
        subtask: SubtaskRun,
        repo_dir: Path,
        commands: tuple[str, ...],
        allow_no_verification: bool,
        stop: StopSignal,
        resume_from: RunCheckpoint | None,
    ) -> SubtaskDrive:
        """Drive `subtask` through its workflow to an end, and say what the drive did.

        `card` is the subtask's card and `parent` its story's, as the board shows them; `subtask` is its started row;
        `stop` is the run's only stop, handed to the walk as it is; `resume_from` is a checkpoint to continue, or `None`
        to start at the first phase. An escalation is `status == "escalated"`, a stop `"stopped"`; the driver catches
        nothing, so any other failure propagates.
        """
        ...
