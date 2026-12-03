from unlit.modules.workflow.application.services.walk_service import WalkService
from unlit.modules.workflow.contract import (
    CheckpointMismatched,
    SubtaskWalked,
    WalkBusy,
    WalkRefused,
    WalkSubtask,
    WalkSubtaskResult,
)
from unlit.modules.workflow.domain.errors import CheckpointMismatch, EngineError, JournalBusy


class WorkflowController:
    """The workflow module's use cases."""

    def __init__(self, walk: WalkService) -> None:
        self._walk = walk

    def walk_subtask(self, cmd: WalkSubtask) -> WalkSubtaskResult:
        """Walk one subtask through its workflow to an end.

        `SubtaskWalked` with the summary when the walk ended `done`, `escalated` or `stopped`. `WalkRefused` with the
        phase at fault (or `None`) and the message for a wiring or workflow fault (an extra key the engine owns, a
        document path that cannot be resolved, a missing runner, an unresolvable input): nothing more recorded.
        `CheckpointMismatched` when `cmd.resume_from` was saved under another digest of the workflow: nothing run or
        recorded. `WalkBusy` when a journal write gave up: the walk's stop triggered when it has one, nothing more
        written. A `BaseException` that is not an `Exception` propagates.
        """
        try:
            return SubtaskWalked(self._walk.walk(cmd))
        except EngineError as error:
            return WalkRefused(error.phase, str(error))
        except CheckpointMismatch as error:
            return CheckpointMismatched(str(error))
        except JournalBusy as error:
            return WalkBusy(str(error))
