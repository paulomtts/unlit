from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, SerializerFunctionWrapHandler, model_serializer, model_validator

from unlit.kernel.logic.step_order import config_dump, step_order_restored

Launcher = Literal["direct", "bwrap", "unshare", "container"]
"""How a stored run contains a harness process when it runs."""

HarnessSeconds = Annotated[float, Field(gt=0, allow_inf_nan=False)]
"""A stored harness timeout in seconds: finite and positive, nothing more."""

DEFAULT_HARNESS_TIMEOUT = 1800.0
"""The harness timeout in seconds when a stored run sets none."""

DEFAULT_MAX_LIMIT_WAIT_HOURS = 5.0
"""The longest wait for a usage-limit reset, in hours, a stored run config without the key loads with: five hours."""

DEFAULT_MAX_CONCURRENT = 4
"""How many stories run at once, a stored run config without the key loads with."""


class _Model(BaseModel):
    """Shared config of the stored run config records: an unknown key is a validation error, never a silent drop."""

    model_config = ConfigDict(extra="forbid")


class HarnessAssignment(_Model):
    """One entry of a stored `RunConfig.harness_map`: the harness and the model a role gets, each a non-empty string and
    both required."""

    harness: str = Field(min_length=1)
    model: str = Field(min_length=1)


class CheckConfig(BaseModel):
    """The checker of a stored run: the commands that check a subtask's work, how many times the fixer may run for one
    subtask, and the paths, relative to the repository, the fixer may not change.

    `commands` holds at least one command, each a non-empty string, kept in order. `max_fixes` is 1 to 5, 2 when not
    given. `protected` is `[]` when not given. An unknown key or a value out of bounds is a validation error, and so is
    assigning a field. What `model_dump(mode="json")` or `model_dump_json()` gives loads back equal.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    commands: list[Annotated[str, Field(min_length=1)]] = Field(min_length=1)
    max_fixes: int = Field(default=2, ge=1, le=5)
    protected: list[str] = Field(default_factory=list)


class RunConfig(_Model):
    """The knobs a run was started with, as the store keeps them so resume reuses them. A payload without any one key
    loads with that key's default; an unknown key is a validation error."""

    max_concurrent_stories: int = Field(default=DEFAULT_MAX_CONCURRENT, gt=0)
    dry_run: bool = False
    launcher: Launcher = "direct"
    harness_map: dict[str, HarnessAssignment] = Field(default_factory=dict)
    story_id: str | None = None
    """The story card the stored run is restricted to; `None` when it is not a story run."""
    verify: list[str] = Field(default_factory=list)
    """The verification suite the run was started with, kept verbatim and in order; `[]` when none. Resume reads it when
    `--verify` is omitted."""
    allow_no_verification: bool = False
    """Whether the run was started opted out of verification. Resume reads it, and a resume's flag can only add it."""
    isolation_warning: str | None = None
    """The warning `--isolation auto` gave when it fell back to `direct`; else `None`. `unlit status` and `unlit resume`
    show it, so a detached run whose envelope is gone still says it is un-isolated."""

    harness_timeout: HarnessSeconds | None = None
    """The run's default harness timeout in seconds, as `--harness-timeout` gave it. `None` means `DEFAULT_HARNESS_TIMEOUT`;
    the store keeps `None` as it is and never resolves it."""

    harness_timeouts: dict[Annotated[str, Field(min_length=1)], HarnessSeconds] = Field(default_factory=dict)
    """Per-agent-phase overrides of `harness_timeout`, keyed by a non-empty phase name. The keys are not checked against
    any workflow."""

    max_limit_wait_hours: float = Field(default=DEFAULT_MAX_LIMIT_WAIT_HOURS, ge=0, allow_inf_nan=False)
    """The longest wait for a usage-limit reset before the phase escalates, finite and not negative; 0 never waits."""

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
        return step_order_restored(data)

    @model_serializer(mode="wrap")
    def _without_absent_values(self, handler: SerializerFunctionWrapHandler) -> dict[str, object]:
        return config_dump(handler(self), self.check, self.task_edits)
