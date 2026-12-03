from dataclasses import dataclass

from unlit.modules.workflow.domain.published import SubtaskSummary


@dataclass(frozen=True)
class SubtaskWalked:
    """The walk ended `done`, `escalated` or `stopped`, as `summary` says."""

    summary: SubtaskSummary


@dataclass(frozen=True)
class WalkRefused:
    """The walk was refused for a wiring or workflow fault, nothing more recorded: `phase` names the phase at fault, or
    is `None`; `message` says why."""

    phase: str | None
    message: str


@dataclass(frozen=True)
class CheckpointMismatched:
    """The checkpoint to resume was saved under another digest of the workflow; nothing was run or recorded."""

    message: str


@dataclass(frozen=True)
class WalkBusy:
    """A journal write gave up; the walk's stop was triggered when it has one, and nothing more was written."""

    message: str


WalkSubtaskResult = SubtaskWalked | WalkRefused | CheckpointMismatched | WalkBusy
"""What walking one subtask answers."""
