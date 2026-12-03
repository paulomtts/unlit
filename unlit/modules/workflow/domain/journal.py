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
    """One phase of a card as recorded: `ended_at` is `None` while it is `started`; `detail` says why a `failed` phase
    failed and is `None` otherwise."""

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
