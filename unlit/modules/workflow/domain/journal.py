"""What the runner records about a phase and about each attempt at it."""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal

from unlit.modules.workflow.domain.dispatch import Dispatch, VerdictStatus

PhaseKind = Literal["agent", "deterministic"]
"""Whether an agent or a step carries a phase out."""

PhaseStatus = Literal["started", "done", "failed"]
"""Where a phase stands."""

AttemptStatus = Literal["started"] | VerdictStatus
"""Where an attempt stands: `started` until it ends, then how it ended."""


@dataclass(frozen=True)
class PhaseRecord:
    """One phase of a card as recorded: `ended_at` is `None` while it is `started`. `detail` says why a `failed` phase
    failed, or, on a `started` phase, what it waits for (a usage-limit reset or an interrupted wait); `None` otherwise."""

    name: str
    kind: PhaseKind
    status: PhaseStatus
    started_at: datetime
    ended_at: datetime | None
    detail: str | None


@dataclass(frozen=True)
class AttemptRecord:
    """One attempt at a phase as recorded, numbered from 1 within the phase: `exit_code` and `duration` are `None`
    while it is `started`."""

    n: int
    dispatch: Dispatch
    status: AttemptStatus
    exit_code: int | None
    duration: float | None
    prompt_path: Path
    result_path: Path
    stdout_path: Path


@dataclass(frozen=True)
class RecordedPhase:
    """One phase of a recorded run: its record, and its attempts with the statuses the run's events last recorded."""

    phase: PhaseRecord
    attempts: tuple[AttemptRecord, ...]


@dataclass(frozen=True)
class RecordedSubtask:
    """One subtask card of a recorded run: the story holding it, the card, and its recorded phases in order."""

    story_id: str
    card_id: str
    phases: tuple[RecordedPhase, ...]


@dataclass(frozen=True)
class RecordedRun:
    """A run as its events last recorded it: its subtasks in story order, then in subtask order within a story."""

    run_id: str
    subtasks: tuple[RecordedSubtask, ...]
