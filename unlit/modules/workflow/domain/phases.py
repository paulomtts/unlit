"""The workflow as declared data: frozen records, and two pure checks, `Workflow.validate()` and `Workflow.digest()`."""

import hashlib
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, fields
from datetime import timedelta
from types import MappingProxyType
from typing import Any

from pydantic import BaseModel

from unlit.modules.workflow.domain.dispatch import DEFAULT_TIMEOUT
from unlit.modules.workflow.domain.errors import WorkflowError

LAUNCHER_MARGIN = timedelta(minutes=5)
"""How far an agent phase's turn timeout must stay above its launcher timeout."""

DEFAULT_AGENT_TIMEOUT = timedelta(seconds=DEFAULT_TIMEOUT) + LAUNCHER_MARGIN
"""An agent phase's timeout when it declares none: the default launcher timeout plus `LAUNCHER_MARGIN`."""


@dataclass(frozen=True)
class Goto:
    """Send a failed agent phase, or a step a gate failed, back to an earlier phase, at most `max_loops` times."""

    phase: str
    max_loops: int = 1


@dataclass(frozen=True)
class Retry:
    """Run an agent phase again, up to `max_attempts` times, when it ends on one of the outcomes in `on`."""

    max_attempts: int
    on: tuple[str, ...]


def _loop_back(on_fail: Goto | None, loop: int) -> Goto | None:
    """`on_fail` while `loop` is below its `max_loops`, else `None`; `None` when there is no `on_fail`."""
    if on_fail is not None and loop < on_fail.max_loops:
        return on_fail
    return None


@dataclass(frozen=True)
class Step:
    """A deterministic phase of a workflow.

    A step may run more than once for one walk (a resume re-runs a step whose completion was not checkpointed); it must
    be idempotent. When a gate fails it, the walk goes back to `on_fail` while its `max_loops` lasts; only a gate's
    verdict loops, a step that raises never does. `heavy` says whether the step runs a suite and so holds a `gate` slot
    while it runs; it takes no part in `Workflow.digest`.
    """

    name: str
    run: Callable[..., Any]
    args: Mapping[str, Any] = field(default_factory=dict)
    gates: tuple[Callable[..., Any], ...] = ()
    best_effort: bool = False
    when: Callable[..., bool] | None = None
    skip_to: str | None = None
    on_fail: Goto | None = None
    heavy: bool = False

    def loop_back(self, loop: int) -> Goto | None:
        """Where a gate failure at `loop` goes: `on_fail` while `loop` is below its `max_loops`, else `None`."""
        return _loop_back(self.on_fail, loop)


@dataclass(frozen=True)
class AgentPhase:
    """A phase an agent of `role` carries out, from the named `inputs`, answering with a `result` record or nothing.

    What a phase carries of a repository: `prompt`, the text of a repository's prompt that replaces the role's;
    `instructions`, a text added to the role's prompt; `model`, the model the step runs on; `limit`, the step's launcher
    time limit; `blocks`, whether a failed answer stops the card; `notes`, the names of the engine notes the step's
    brief gets.
    """

    name: str
    role: str
    inputs: tuple[str, ...]
    result: type[BaseModel] | None
    gates: tuple[Callable[..., Any], ...] = ()
    retry: Retry | None = None
    writes: str | None = None
    timeout: timedelta = DEFAULT_AGENT_TIMEOUT
    on_fail: Goto | None = None
    prompt: str | None = None
    instructions: str | None = None
    model: str | None = None
    limit: timedelta | None = None
    blocks: bool = True
    notes: tuple[str, ...] = ()

    def turn_timeout(self, launcher_timeout: float | None, allowance: float = 0.0) -> float:
        """The seconds a turn of this phase gets: `timeout`, raised to `launcher_timeout` plus `LAUNCHER_MARGIN` when
        that is given and larger, then grown by `allowance`."""
        timeout = self.timeout.total_seconds()
        if launcher_timeout is not None:
            timeout = max(timeout, launcher_timeout + LAUNCHER_MARGIN.total_seconds())
        return timeout + allowance

    def loop_back(self, loop: int) -> Goto | None:
        """Where a failure at `loop` goes: `on_fail` while `loop` is below its `max_loops`, else `None`."""
        return _loop_back(self.on_fail, loop)


def _qual(fn: object) -> str:
    """A callable's stable identity for the digest: `module.qualname`."""
    return f"{getattr(fn, '__module__', '?')}.{getattr(fn, '__qualname__', repr(fn))}"


def _sha256(text: str | None) -> str:
    """The sha256 hex digest of `text` as UTF-8, or `-` for `None`."""
    return "-" if text is None else hashlib.sha256(text.encode()).hexdigest()


def _dash_or(value: str | None) -> str:
    """`value`, or `-` for `None`."""
    return "-" if value is None else value


def _seconds_or_dash(limit: timedelta | None) -> str:
    """`limit`'s total seconds as a float's text (`1800.0`), or `-` for `None`."""
    return "-" if limit is None else str(limit.total_seconds())


_REPOSITORY: Mapping[str, Callable[[Any], str]] = MappingProxyType({
    "prompt": _sha256,
    "instructions": _sha256,
    "model": _dash_or,
    "limit": _seconds_or_dash,
    "blocks": str,
    "notes": ",".join,
})
"""The six fields of what an agent phase carries of a repository, in digest order, each with how its value is written."""

_REPOSITORY_DEFAULTS: tuple[object, ...] = tuple(
    {f.name: f.default for f in fields(AgentPhase)}[name] for name in _REPOSITORY
)
"""The `AgentPhase` defaults of the six fields of `_REPOSITORY`, in its order."""


def _repository_fields(phase: AgentPhase) -> list[str]:
    """The six fields of what `phase` carries of a repository, as digest fields; none when all six hold their
    defaults."""
    carried = tuple(getattr(phase, name) for name in _REPOSITORY)
    if carried == _REPOSITORY_DEFAULTS:
        return []
    return [f"{name}={show(value)}" for (name, show), value in zip(_REPOSITORY.items(), carried, strict=True)]


def _refuse_a_goto_that_cannot_loop(goto: Goto, phase: str, index: int, order: Mapping[str, int]) -> None:
    """Raise a `WorkflowError` at `phase` when `goto` loops less than once or names no phase declared before `index`."""
    if goto.max_loops < 1:
        raise WorkflowError("Goto max_loops must be at least 1", phase=phase)
    if order.get(goto.phase, index) >= index:
        raise WorkflowError(f"Goto {goto.phase!r} must name an earlier phase", phase=phase)


@dataclass(frozen=True)
class Workflow:
    """A named sequence of phases, walked in declared order."""

    name: str
    phases: tuple[Step | AgentPhase, ...]

    @property
    def phase_names(self) -> tuple[str, ...]:
        """The phases' names, in declared order."""
        return tuple(p.name for p in self.phases)

    def phase(self, name: str) -> Step | AgentPhase:
        """The first phase named `name`; a `WorkflowError` with no phase when there is none."""
        for p in self.phases:
            if p.name == name:
                return p
        raise WorkflowError(f"no phase named {name!r} (phases: {', '.join(self.phase_names)})")

    def skipped_between(self, phase: str, skip_to: str) -> tuple[str, ...]:
        """The names of the phases declared after `phase` and before `skip_to`, in declared order; a name not in the
        workflow raises `ValueError`."""
        names = self.phase_names
        return names[names.index(phase) + 1:names.index(skip_to)]

    def fresh_loop_after(self) -> frozenset[str]:
        """The names of the looping phases whose pass resets the loop count of what follows.

        A looping phase is a step or an agent phase with an `on_fail`. It is in the set unless a later looping phase's
        `on_fail` names it or a phase before it. A phase without an `on_fail` never is. A later looping phase's
        `on_fail` naming no phase of the workflow raises `ValueError`.
        """
        names = self.phase_names
        fresh: set[str] = set()
        for index, p in enumerate(self.phases):
            if p.on_fail is None:
                continue
            if not any(q.on_fail is not None and names.index(q.on_fail.phase) <= index for q in self.phases[index + 1:]):
                fresh.add(p.name)
        return frozenset(fresh)

    def loop_after(self, phase: str, loop: int) -> int:
        """The loop count of the turn after `phase` passes at `loop`: `0` when `phase` is in `fresh_loop_after()`, else
        `loop`. Raises what `fresh_loop_after()` raises."""
        return 0 if phase in self.fresh_loop_after() else loop

    def validate(
        self,
        *,
        launcher_timeout: timedelta,
        input_names: frozenset[str],
        role_errors: Mapping[str, Exception],
    ) -> None:
        """Refuse a workflow that must not run, with a `WorkflowError` naming the first phase at fault.

        Phase names must be unique. A step's `when` and `skip_to` go together, and `skip_to` names a later phase; its
        `on_fail` loops at least once back to an earlier phase and is not given with `best_effort`. An agent phase's role
        must not be a key of `role_errors`, whose value is the error that role's loader raised and becomes the refusal's
        cause. Each of its inputs is in `input_names` or names an earlier phase, its `timeout` exceeds
        `launcher_timeout`, and its `on_fail` loops at least once back to an earlier phase.
        """
        order: dict[str, int] = {}
        for index, p in enumerate(self.phases):
            if p.name in order:
                raise WorkflowError("duplicate phase name", phase=p.name)
            order[p.name] = index

        seen: list[str] = []
        for index, p in enumerate(self.phases):
            if isinstance(p, Step):
                if (p.when is None) != (p.skip_to is None):
                    raise WorkflowError("`when` and `skip_to` must be given together", phase=p.name)
                if p.skip_to is not None and order.get(p.skip_to, -1) <= index:
                    raise WorkflowError(f"skip_to {p.skip_to!r} must name a later phase", phase=p.name)
                if p.on_fail is not None:
                    _refuse_a_goto_that_cannot_loop(p.on_fail, p.name, index, order)
                    if p.best_effort:
                        raise WorkflowError("`best_effort` and `on_fail` do not go together", phase=p.name)
            else:
                error = role_errors.get(p.role)
                if error is not None:
                    raise WorkflowError(f"role {p.role!r} does not load: {error}", phase=p.name) from error
                for name in p.inputs:
                    if name not in input_names and name not in seen:
                        raise WorkflowError(f"input {name!r} has no resolver and no earlier phase", phase=p.name)
                if p.timeout <= launcher_timeout:
                    raise WorkflowError(
                        f"timeout {p.timeout} must exceed the launcher timeout {launcher_timeout}",
                        phase=p.name,
                    )
                if p.on_fail is not None:
                    _refuse_a_goto_that_cannot_loop(p.on_fail, p.name, index, order)
            seen.append(p.name)

    def digest(self) -> str:
        """The sha256 hex digest of the name and one record per phase, in declared order.

        Fields are joined by `\\x1f` and each record ends with `\\x1e`, so no two different workflows can concatenate to
        the same bytes by shifting a value across a field boundary. A step's record ends with its `on_fail` only when it
        has one. An agent phase's record ends with six more fields only when one of `prompt`, `instructions`, `model`,
        `limit`, `blocks`, `notes` is not its default, then all six, in that order: `prompt=` and `instructions=` with
        the sha256 hex digest of the UTF-8 text, `model=` with the model, `limit=` with the limit's total seconds as a
        float (`1800.0`), each of these three `-` when `None`; `blocks=True` or `blocks=False`; `notes=` with the names
        joined by `,`. The prompt and instruction texts themselves are never hashed.
        """
        h = hashlib.sha256(self.name.encode())
        for p in self.phases:
            if isinstance(p, Step):
                parts = ["step", p.name, _qual(p.run), repr(sorted(p.args.items())),
                         *map(_qual, p.gates), str(p.best_effort),
                         _qual(p.when) if p.when else "-", p.skip_to or "-"]
                if p.on_fail is not None:
                    parts.append(repr(p.on_fail))
            else:
                parts = ["agent", p.name, p.role, ",".join(p.inputs),
                         _qual(p.result) if p.result else "-", *map(_qual, p.gates),
                         repr(p.retry), p.writes or "-", str(p.timeout), repr(p.on_fail),
                         *_repository_fields(p)]
            h.update("\x1f".join(parts).encode() + b"\x1e")
        return h.hexdigest()
