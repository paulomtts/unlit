from collections.abc import Mapping
from dataclasses import dataclass
from typing import Annotated, Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field

from unlit.modules.runs.domain.models import DEFAULT_MAX_CONCURRENT, DEFAULT_MAX_LIMIT_WAIT_HOURS, CheckConfig, HarnessSeconds

IsolationRequest = Literal["auto", "bwrap", "unshare", "none"]
"""The isolation an operator asks for; which launcher it resolves to is decided when the run runs, not recorded here."""

DEFAULT_ISOLATION: IsolationRequest = "auto"
"""The isolation asked for when neither a flag nor the profile sets it."""

DEFAULT_SPECS_DIR = "docs/superpowers/specs"
"""The folder holding specs when the profile does not set it, relative to the repository."""

DEFAULT_PLANS_DIR = "docs/superpowers/plans"
"""The folder holding plans when the profile does not set it, relative to the repository."""


@dataclass(frozen=True)
class ProfileValues:
    """What a repository's profile sets for a run; a field is `None` when the profile is silent about it.

    `harness_timeout` and `harness_timeouts` are in seconds; `harness_timeouts` is keyed by phase name. `check` is the
    profile's checker, `None` when the profile names no checker command. `task_edits` is the document of the
    profile's flow `task`, `None` when the profile declares none. `flows` is every flow of the profile that wrote a
    key, its document by its name; `None` when none did.
    """

    base_branch: str | None = None
    max_concurrent: int | None = None
    isolation: IsolationRequest | None = None
    verify: tuple[str, ...] | None = None
    harness_timeout: float | None = None
    harness_timeouts: Mapping[str, float] | None = None
    specs_dir: str | None = None
    plans_dir: str | None = None
    check: CheckConfig | None = None
    task_edits: Mapping[str, object] | None = None
    flows: Mapping[str, Mapping[str, object]] | None = None


@dataclass(frozen=True)
class SettingFlags:
    """What the caller's flags set for a run; a field is `None` when its flag was not given.

    `harness_timeout` and `harness_timeouts` are in seconds; `harness_timeouts` is keyed by phase name. `workflow` is
    the name `--workflow` gave.
    """

    base_branch: str | None = None
    max_concurrent: int | None = None
    isolation: IsolationRequest | None = None
    verify: tuple[str, ...] | None = None
    harness_timeout: float | None = None
    harness_timeouts: Mapping[str, float] | None = None
    max_limit_wait_hours: float | None = None
    workflow: str | None = None


class RecordedSettings(BaseModel):
    """The settings a run runs with, recorded with the run and read back on resume.

    An unknown key or a value out of bounds is a validation error. A stored payload missing a key loads with that
    key's default, and what `model_dump(mode="json")` stores loads back equal. Assigning a field raises.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    base_branch: Annotated[str, Field(min_length=1)] | None = None
    """The branch the run starts from; `None` means it is derived from the repository."""

    max_concurrent: int = Field(default=DEFAULT_MAX_CONCURRENT, gt=0)
    """How many stories run at once."""

    isolation: IsolationRequest = DEFAULT_ISOLATION
    """The isolation asked for."""

    verify: tuple[str, ...] = ()
    """The commands that gate a story, in order; empty when none is set."""

    harness_timeout: HarnessSeconds | None = None
    """The run's default harness timeout in seconds; `None` means the engine's default."""

    harness_timeouts: dict[Annotated[str, Field(min_length=1)], HarnessSeconds] = Field(default_factory=dict)
    """Per-phase overrides of `harness_timeout` in seconds, keyed by phase name; the keys are not checked against any
    workflow."""

    specs_dir: str = Field(default=DEFAULT_SPECS_DIR, min_length=1)
    """The folder holding specs, relative to the repository."""

    plans_dir: str = Field(default=DEFAULT_PLANS_DIR, min_length=1)
    """The folder holding plans, relative to the repository."""

    max_limit_wait_hours: float = Field(default=DEFAULT_MAX_LIMIT_WAIT_HOURS, ge=0, allow_inf_nan=False)
    """The longest wait for a usage-limit reset before a phase escalates, in hours; 0 never waits."""

    check: CheckConfig | None = None
    """The checker the run runs with; `None` means the run has no checker."""

    task_edits: dict[str, Any] | None = None
    """The document of the flow the run walks; `None` means the bundled workflow."""


@dataclass(frozen=True)
class AgentPhases:
    """The agent phase names a run of each shape can dispatch, each in declared order and kept as given: `task` is what
    a `task` run and a story run dispatch; `milestone` is what a milestone or board run dispatches, which ends in
    Integrate."""

    task: tuple[str, ...]
    milestone: tuple[str, ...]

    @classmethod
    def of(cls, task: tuple[str, ...], integrate: tuple[str, ...]) -> Self:
        """The agent phases of a `task` workflow whose agent phases are `task` and an `integrate` workflow whose agent
        phases are `integrate`: `task` as given, and `milestone` every name of `task` then every name of `integrate`,
        each name once at the place it first appears. Empty tuples are allowed; reads and raises nothing."""
        return cls(task=task, milestone=tuple(dict.fromkeys((*task, *integrate))))
