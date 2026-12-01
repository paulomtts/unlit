from datetime import datetime
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

from unlit.kernel.logic.canceled import canonical_status

Status = Annotated[
    Literal[
        "pending",
        "started",
        "done",
        "failed",
        "escalated",
        "stopped",
        "canceled",
    ],
    BeforeValidator(canonical_status),
]
"""Lifecycle of a run, story, subtask or phase. `started` is the non-terminal state resume keys off. `stopped` is a
clean stop on request between phases: it is not `failed`, and relaunching the same command continues it. `canceled` is
a run closed for good: its checkpoints are never continued and it is never resumed. The legacy spelling `cancelled` is
read as `canceled`."""

PhaseKind = Literal["agent", "deterministic"]
"""A phase either dispatches a harness or runs a registered function."""

AttemptStatus = Literal["started", "ok", "schema_invalid", "gate_failed", "harness_error"]
"""`started` (no terminal event yet) plus the four recorded outcomes of an attempt."""

Launcher = Literal["direct", "bwrap", "unshare", "container"]
"""How a harness process is contained when it runs."""

HarnessSeconds = Annotated[float, Field(gt=0, allow_inf_nan=False)]
"""A recorded harness timeout in seconds: finite and positive, nothing more."""


class _Model(BaseModel):
    """Shared config for every run-state record: an unknown key is a validation error, never a silent drop."""

    model_config = ConfigDict(extra="forbid")


class Dispatch(_Model):
    """Everything needed to launch one harness process for one attempt."""

    harness: str = Field(min_length=1)
    model: str = Field(min_length=1)
    role: str = Field(min_length=1)
    cwd: Path
    prompt_path: Path
    result_path: Path
    timeout: float = Field(default=1800.0, gt=0, allow_inf_nan=False)
    """Wall-clock seconds the harness gets before it is killed. A payload without this key loads with the default."""


class Attempt(_Model):
    """One dispatch of one phase, numbered from 1 within its phase. Everything terminal is optional: an attempt in
    flight is `started`, with no exit code and no duration."""

    n: int = Field(gt=0, strict=True)
    dispatch: Dispatch
    status: AttemptStatus = "started"
    exit_code: int | None = None
    duration: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    prompt_path: Path | None = None
    result_path: Path | None = None
    stdout_path: Path | None = None


class PhaseRun(_Model):
    """One phase of one subtask, with every attempt made at it."""

    name: str = Field(min_length=1)
    kind: PhaseKind
    status: Status = "pending"
    started_at: datetime | None = None
    ended_at: datetime | None = None
    detail: str | None = None
    """Why a `failed` phase failed. Empty for every other status."""

    attempts: list[Attempt] = Field(default_factory=list)


class SubtaskRun(_Model):
    """One subtask card, driven on its own branch in its own worktree."""

    card_id: str = Field(min_length=1)
    branch: str = Field(min_length=1)
    base_branch: str = Field(min_length=1)
    status: Status = "pending"
    worktree_path: Path | None = None
    phases: list[PhaseRun] = Field(default_factory=list)


class StoryRun(_Model):
    """One story card. Its subtasks run sequentially, stacked on each other."""

    card_id: str = Field(min_length=1)
    title: str
    level: int = Field(ge=0)
    status: Status = "pending"
    tip_branch: str | None = None
    subtasks: list[SubtaskRun] = Field(default_factory=list)
