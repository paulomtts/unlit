from datetime import datetime
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    SerializerFunctionWrapHandler,
    model_serializer,
    model_validator,
)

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

BoardStatus = Literal["done", "escalated", "stopped", "canceled", "blocked"]
"""How one milestone of a board run ended: its own run's outcome, or `blocked` when a blocker did not finish `done` and it
was never dispatched."""

HarnessSeconds = Annotated[float, Field(gt=0, allow_inf_nan=False)]
"""A recorded harness timeout in seconds: finite and positive, nothing more."""

DEFAULT_HARNESS_TIMEOUT = 1800.0
"""The harness timeout in seconds when a dispatch or a run sets none."""

DEFAULT_MAX_LIMIT_WAIT_HOURS = 5.0
"""The longest wait for a usage-limit reset, in hours, when no flag sets it: five hours."""

DEFAULT_MAX_CONCURRENT = 4
"""How many stories run at once when neither a flag nor the profile sets it."""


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
    timeout: HarnessSeconds = DEFAULT_HARNESS_TIMEOUT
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


class HarnessAssignment(_Model):
    """One entry of `RunConfig.harness_map`: which harness and model a role gets."""

    harness: str = Field(min_length=1)
    model: str = Field(min_length=1)


class CheckConfig(BaseModel):
    """The checker of a run: the commands that check a subtask's work, how many times the fixer may run for one
    subtask, and the paths, relative to the repository, the fixer may not change.

    `commands` holds at least one command, each a non-empty string, kept in order. `max_fixes` is 1 to 5, 2 when not
    given. `protected` is `[]` when not given. An unknown key or a value out of bounds is a validation error, and so is
    assigning a field. What `model_dump(mode="json")` or `model_dump_json()` gives loads back equal.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    commands: list[Annotated[str, Field(min_length=1)]] = Field(min_length=1)
    max_fixes: int = Field(default=2, ge=1, le=5)
    protected: list[str] = Field(default_factory=list)


STEP_ORDER_KEY = "task_step_order"
"""The key of a dumped `RunConfig` that keeps the order of its flow's step tables."""


class RunConfig(_Model):
    """The knobs a run was started with, recorded so resume reuses them. A payload without any one key loads with that
    key's default."""

    max_concurrent_stories: int = Field(default=DEFAULT_MAX_CONCURRENT, gt=0)
    dry_run: bool = False
    launcher: Launcher = "direct"
    harness_map: dict[str, HarnessAssignment] = Field(default_factory=dict)
    story_id: str | None = None
    """The story card a run is restricted to; `None` when the run is not a story run."""
    verify: list[str] = Field(default_factory=list)
    """The verification suite the run was started with, verbatim; `[]` when none. Resume reads it when `--verify` is
    omitted."""
    allow_no_verification: bool = False
    """Whether the run was started opted out of verification. Resume reads it, and a resume's flag can only add it."""
    isolation_warning: str | None = None
    """The warning `--isolation auto` gave when it fell back to `direct`; else `None`. `unlit status` and `unlit resume`
    show it, so a detached run whose envelope is gone still says it is un-isolated."""

    harness_timeout: HarnessSeconds | None = None
    """The run's default harness timeout in seconds, as `--harness-timeout` gave it. `None` means `DEFAULT_HARNESS_TIMEOUT`. It
    is stored as `None` and never resolved here."""

    harness_timeouts: dict[Annotated[str, Field(min_length=1)], HarnessSeconds] = Field(default_factory=dict)
    """Per-agent-phase overrides of `harness_timeout`, keyed by phase name. The keys are not checked against any
    workflow."""

    max_limit_wait_hours: float = Field(default=DEFAULT_MAX_LIMIT_WAIT_HOURS, ge=0, allow_inf_nan=False)
    """The longest wait for a usage-limit reset before the phase escalates; 0 never waits."""

    check: CheckConfig | None = None
    """The checker the run runs with; `None` means the run has no checker. A config without a checker dumps without the
    `check` key in every dump mode, nested or not; a payload without the key, or with `null`, loads as `None`."""

    task_edits: dict[str, Any] | None = None
    """The document of the flow the run walks, as the profile handed it; `None` means the run has no declaration. Any
    JSON object is accepted and dumped as given; a value that is not an object is a validation error. A config without
    it dumps without the `task_edits` key in every dump mode, nested or not; a payload without the key, or with `null`,
    loads as `None`.

    The order of the tables of its `step` table is the flow's order, and it survives a store that sorts the keys of what
    it keeps: when that table holds two tables or more, every dump also carries `task_step_order`, their names in order,
    and a payload with `task_step_order` loads with the `step` table in that order. A `task_step_order` that does not
    name exactly the tables of the `step` table, or that comes without one, is a validation error."""

    @model_validator(mode="before")
    @classmethod
    def _step_order_restored(cls, data: Any) -> Any:
        if not isinstance(data, dict) or STEP_ORDER_KEY not in data:
            return data
        restored = dict(data)
        order = restored.pop(STEP_ORDER_KEY)
        edits = restored.get("task_edits")
        tables = edits.get("step") if isinstance(edits, dict) else None
        if not (isinstance(tables, dict) and isinstance(order, list) and sorted(map(str, order)) == sorted(tables)):
            raise ValueError(f"{STEP_ORDER_KEY} must name exactly the tables of task_edits.step")
        restored["task_edits"] = {**edits, "step": {name: tables[name] for name in order}}
        return restored

    @model_serializer(mode="wrap")
    def _without_absent_values(self, handler: SerializerFunctionWrapHandler) -> dict[str, object]:
        dumped = handler(self)
        for key in ("check", "task_edits"):
            if getattr(self, key) is None:
                dumped.pop(key, None)
        tables = self.task_edits.get("step") if self.task_edits is not None else None
        if isinstance(tables, dict) and len(tables) > 1:
            dumped[STEP_ORDER_KEY] = list(tables)
        return dumped


class Run(_Model):
    """The root of the state tree: one invocation of one workflow."""

    id: str = Field(min_length=1)
    workflow: str = Field(min_length=1)
    repo_dir: Path
    base_branch: str = Field(min_length=1)
    branch_prefix: str = Field(min_length=1)
    status: Status = "pending"
    started_at: datetime | None = None
    config: RunConfig = Field(default_factory=RunConfig)
    milestone_id: str | None = None
    """The full id of the milestone card a `milestone` run drives; resume finds its milestone by this id. `None` for a
    task run. A payload without this key loads with the default."""

    stories: list[StoryRun] = Field(default_factory=list)
