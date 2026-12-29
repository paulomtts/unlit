from datetime import datetime
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

from unlit.kernel.logic.canceled import canonical_status
from unlit.modules.runstore.domain.run_config import DEFAULT_HARNESS_TIMEOUT, HarnessSeconds, RunConfig

Status = Annotated[Literal["pending", "started", "done", "failed", "escalated", "stopped", "canceled"], BeforeValidator(canonical_status)]
"""Where a stored run, story, subtask or phase is in its life: one of the seven; the legacy spelling `cancelled` is read as
`canceled`."""

PhaseKind = Literal["agent", "deterministic"]
"""A stored phase either dispatched a harness or ran a registered function."""

AttemptStatus = Literal["started", "ok", "schema_invalid", "gate_failed", "harness_error"]
"""A stored attempt is `started` until it ends, then one of the four recorded outcomes."""


class _Model(BaseModel):
    """Shared config of the stored run tree records: an unknown key is a validation error, never a silent drop."""

    model_config = ConfigDict(extra="forbid")


class Dispatch(_Model):
    """Everything a stored attempt launched its harness process with: three non-empty names, three paths and a timeout."""

    harness: str = Field(min_length=1)
    model: str = Field(min_length=1)
    role: str = Field(min_length=1)
    cwd: Path
    prompt_path: Path
    result_path: Path
    timeout: HarnessSeconds = DEFAULT_HARNESS_TIMEOUT
    """Wall-clock seconds the harness gets before it is killed, finite and positive. A payload without this key loads with
    `DEFAULT_HARNESS_TIMEOUT`."""


class Attempt(_Model):
    """One dispatch of one phase as stored, numbered from 1 within its phase; an attempt in flight is `started`, with no
    exit code and no duration."""

    n: int = Field(gt=0, strict=True)
    dispatch: Dispatch
    status: AttemptStatus = "started"
    exit_code: int | None = None
    duration: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    prompt_path: Path | None = None
    result_path: Path | None = None
    stdout_path: Path | None = None


class PhaseRun(_Model):
    """One phase of one stored subtask, with every attempt made at it, in order."""

    name: str = Field(min_length=1)
    kind: PhaseKind
    status: Status = "pending"
    started_at: datetime | None = None
    ended_at: datetime | None = None
    detail: str | None = None
    """Why a `failed` phase failed. Empty for every other status."""

    attempts: list[Attempt] = Field(default_factory=list)


class SubtaskRun(_Model):
    """One stored subtask card: its branch, the branch it is based on, its worktree once there is one, and its phases."""

    card_id: str = Field(min_length=1)
    branch: str = Field(min_length=1)
    base_branch: str = Field(min_length=1)
    status: Status = "pending"
    worktree_path: Path | None = None
    phases: list[PhaseRun] = Field(default_factory=list)


class StoryRun(_Model):
    """One stored story card, at a level of 0 or more, with its subtasks in the order they run, stacked on each other."""

    card_id: str = Field(min_length=1)
    title: str
    level: int = Field(ge=0)
    status: Status = "pending"
    tip_branch: str | None = None
    subtasks: list[SubtaskRun] = Field(default_factory=list)


class Run(_Model):
    """The root of a stored run tree: one invocation of one workflow."""

    id: str = Field(min_length=1)
    workflow: str = Field(min_length=1)
    repo_dir: Path
    base_branch: str = Field(min_length=1)
    branch_prefix: str = Field(min_length=1)
    status: Status = "pending"
    started_at: datetime | None = None
    config: RunConfig = Field(default_factory=RunConfig)
    milestone_id: str | None = None
    """The full id of the milestone card a stored `milestone` run drives; `None` for a task run. A payload without this key
    loads with `None`."""

    stories: list[StoryRun] = Field(default_factory=list)
