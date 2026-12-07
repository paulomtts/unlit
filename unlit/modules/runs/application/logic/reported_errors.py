from unlit.modules.runs.domain.errors import (
    BoardError,
    CheckpointMismatchError,
    ClaimedError,
    ParentlessCardError,
    RecordsRefusedError,
    RunIsLiveError,
    SubtaskWalkError,
    WorkflowStepError,
)

REPORTED_ERRORS: tuple[type[Exception], ...] = (
    ValueError,
    ParentlessCardError,
    ClaimedError,
    RunIsLiveError,
    BoardError,
    RecordsRefusedError,
    WorkflowStepError,
    SubtaskWalkError,
    CheckpointMismatchError,
)
"""The errors a fresh run raises as refusals, not bugs: a detached child reports each as an error report. Every other
exception is not reported."""
