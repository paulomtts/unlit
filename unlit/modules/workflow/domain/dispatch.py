"""One attempt's dispatch record, how its harness process ended, and the verdict on how the attempt ended."""

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from unlit.kernel.limits import LimitHit
from unlit.kernel.usage import ResourceUse

RESULT_NAME = "result.json"
"""The result file in every attempt folder."""

DEFAULT_TIMEOUT = 1800.0
"""Seconds one attempt gets unless told otherwise."""

MAX_LIMIT_WAITS = 5
"""Usage-limit waits one phase call accepts before escalating."""

LIMIT_MARGIN = 60.0
"""Seconds past a stated reset the phase waits before dispatching again."""

UNKNOWN_RESET_BACKOFF = 3600.0
"""Seconds waited when a limit hit names no reset time."""

UNKNOWN_RESET_RETRIES = 5
"""Waits a phase call spends on limit hits with no reset time."""

LIMIT_POLL = 5.0
"""Longest sleep slice of a limit wait, in seconds; a stop is noticed between slices."""

STDOUT_NAME = "stdout.log"
"""The captured log of one attempt, in its attempt folder: a log, never read as a result."""

VerdictStatus = Literal["ok", "schema_invalid", "gate_failed", "harness_error"]
"""The four ways one attempt ends."""


class _Record(BaseModel):
    """Every dispatch record: frozen, and unknown keys are refused."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class HarnessAssignment(_Record):
    """Which harness, by name, and which model a role is dispatched to."""

    harness: str = Field(min_length=1)
    model: str = Field(min_length=1)


class Dispatch(_Record):
    """Everything one harness process needs for one attempt. `timeout` is in seconds, finite and greater than 0."""

    harness: str = Field(min_length=1)
    model: str = Field(min_length=1)
    role: str = Field(min_length=1)
    cwd: Path
    prompt_path: Path
    result_path: Path
    timeout: float = Field(default=DEFAULT_TIMEOUT, gt=0, allow_inf_nan=False)


@dataclass(frozen=True)
class Target:
    """The harness, by name, and the model one phase's role is dispatched to."""

    harness: str
    model: str


@dataclass(frozen=True)
class HarnessNames:
    """The harness names that have an adapter, and `default`, the harness a role with no assignment goes to."""

    names: frozenset[str]
    default: str


@dataclass(frozen=True)
class RunnerSettings:
    """What a runner of one card's agent phases is bound to.

    The card's attempt folders are in `run_folder / card_id`. `launcher_mode` is the run's launcher mode. `harness_map`
    assigns a harness and model per role name. `harness_timeout` is the run's default attempt timeout in seconds, or
    `None` when the run has none; `harness_timeouts` overrides it per phase name. `max_limit_wait_hours` is the
    longest wait for a usage-limit reset, in hours; 0 never waits. `limit_margin` is the seconds waited past a stated
    reset, `unknown_reset_backoff` the seconds waited when no reset is stated, and `poll_interval` the longest sleep
    slice of a wait, in seconds. `agents_max` is the most agent slots this runner's process may hold at once; `None`
    leaves the limit to the machine's governor.
    """

    story_id: str
    card_id: str
    run_folder: Path
    launcher_mode: str
    harness_map: Mapping[str, HarnessAssignment] = field(default_factory=dict)
    harness_timeout: float | None = None
    harness_timeouts: Mapping[str, float] = field(default_factory=dict)
    max_limit_wait_hours: float = 0.0
    limit_margin: float = LIMIT_MARGIN
    unknown_reset_backoff: float = UNKNOWN_RESET_BACKOFF
    poll_interval: float = LIMIT_POLL
    agents_max: int | None = None


@dataclass(frozen=True)
class Adopted:
    """An earlier attempt's result, reused instead of dispatching again.

    `result` is the result as re-validated (`None` for a phase with no result), `attempt` the recorded number of the
    attempt it came from, `source_run` the run that recorded it. Two with the same fields are equal.
    """

    result: Any
    attempt: int
    source_run: str


@dataclass(frozen=True)
class ProcessEnd:
    """How one harness process ended.

    `exit_code` is `None` when the process reported none; `duration` is in seconds; `limit` is the usage-limit hit its
    log reported, already read, or `None`; `usage` is what the process used when it could be measured, else `None`.
    """

    exit_code: int | None
    timed_out: bool
    duration: float
    limit: LimitHit | None
    usage: ResourceUse | None = None


class ResultModel(Protocol):
    """A result model, as far as judging a result needs it.

    `model_validate` returns the validated instance or raises pydantic's `ValidationError`; the instance's
    `model_dump(mode="json")` is its plain JSON value. Every model of `domain/results.py` satisfies it.
    """

    @classmethod
    def model_validate(cls, obj: Any) -> Any: ...


@dataclass(frozen=True)
class Verdict:
    """How one attempt ended.

    `result` is the validated result's JSON dump on `ok`, else `None`; `detail` says why on a failure. `fatal` marks a
    failure no retry may fix; `timed_out` a `harness_error` whose process ran out its timeout; `limit` the usage-limit
    hit of a failing exit. Two verdicts with the same fields are equal.
    """

    status: VerdictStatus
    result: Any = None
    detail: str | None = None
    fatal: bool = False
    timed_out: bool = False
    limit: LimitHit | None = None

    @classmethod
    def of_result_text(cls, result_path: Path, text: str, model: type[ResultModel]) -> "Verdict":
        """The verdict on `text`, the content of the result file at `result_path`, judged by `model`.

        Text that is not JSON, or JSON the model refuses, is `schema_invalid` with the decoder's or the model's own
        message; otherwise `ok` with the validated instance's `model_dump(mode="json")`, a plain value, never the model.
        """
        try:
            data = json.loads(text)
        except json.JSONDecodeError as error:
            return cls("schema_invalid", detail=f"{result_path} is not valid JSON: {error}")
        try:
            validated = model.model_validate(data)
        except ValidationError as error:
            return cls("schema_invalid", detail=str(error))
        return cls("ok", result=validated.model_dump(mode="json"))
