"""The workflow as declared data: frozen records, and two pure checks, `Workflow.validate()` and `Workflow.digest()`."""

import hashlib
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import timedelta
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
    """Send a failed agent phase back to an earlier phase, at most `max_loops` times."""

    phase: str
    max_loops: int = 1


@dataclass(frozen=True)
class Retry:
    """Run an agent phase again, up to `max_attempts` times, when it ends on one of the outcomes in `on`."""

    max_attempts: int
    on: tuple[str, ...]


@dataclass(frozen=True)
class Step:
    """A step may run more than once for one walk (a resume re-runs a step whose completion was not checkpointed); it must be idempotent."""

    name: str
    run: Callable[..., Any]
    args: Mapping[str, Any] = field(default_factory=dict)
    gates: tuple[Callable[..., Any], ...] = ()
    best_effort: bool = False
    when: Callable[..., bool] | None = None
    skip_to: str | None = None


@dataclass(frozen=True)
class AgentPhase:
    """A phase an agent of `role` carries out, from the named `inputs`, answering with a `result` record or nothing."""

    name: str
    role: str
    inputs: tuple[str, ...]
    result: type[BaseModel] | None
    gates: tuple[Callable[..., Any], ...] = ()
    retry: Retry | None = None
    writes: str | None = None
    timeout: timedelta = DEFAULT_AGENT_TIMEOUT
    on_fail: Goto | None = None

    def turn_timeout(self, launcher_timeout: float | None, allowance: float = 0.0) -> float:
        """The seconds a turn of this phase gets: `timeout`, raised to `launcher_timeout` plus `LAUNCHER_MARGIN` when
        that is given and larger, then grown by `allowance`."""
        timeout = self.timeout.total_seconds()
        if launcher_timeout is not None:
            timeout = max(timeout, launcher_timeout + LAUNCHER_MARGIN.total_seconds())
        return timeout + allowance

    def loop_back(self, loop: int) -> Goto | None:
        """Where a failure at `loop` goes: `on_fail` while `loop` is below its `max_loops`, else `None`."""
        if self.on_fail is not None and loop < self.on_fail.max_loops:
            return self.on_fail
        return None


def _qual(fn: object) -> str:
    """A callable's stable identity for the digest: `module.qualname`."""
    return f"{getattr(fn, '__module__', '?')}.{getattr(fn, '__qualname__', repr(fn))}"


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
        """The names of the agent phases with an `on_fail` whose pass resets the loop count of what follows.

        An agent phase with an `on_fail` is in the set unless a later agent phase's `on_fail` names it or a phase before
        it. Steps, and agent phases without an `on_fail`, never are. A later agent phase's `on_fail` naming no phase of
        the workflow raises `ValueError`.
        """
        names = self.phase_names
        fresh: set[str] = set()
        for index, p in enumerate(self.phases):
            if not isinstance(p, AgentPhase) or p.on_fail is None:
                continue
            if not any(
                isinstance(q, AgentPhase) and q.on_fail is not None and names.index(q.on_fail.phase) <= index
                for q in self.phases[index + 1:]
            ):
                fresh.add(p.name)
        return frozenset(fresh)

    def validate(
        self,
        *,
        launcher_timeout: timedelta,
        input_names: frozenset[str],
        role_errors: Mapping[str, Exception],
    ) -> None:
        """Refuse a workflow that must not run, with a `WorkflowError` naming the first phase at fault.

        Phase names must be unique. A step's `when` and `skip_to` go together, and `skip_to` names a later phase. An
        agent phase's role must not be a key of `role_errors`, whose value is the error that role's loader raised and
        becomes the refusal's cause. Each of its inputs is in `input_names` or names an earlier phase, its `timeout`
        exceeds `launcher_timeout`, and its `on_fail` loops at least once back to an earlier phase.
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
                    if p.on_fail.max_loops < 1:
                        raise WorkflowError("Goto max_loops must be at least 1", phase=p.name)
                    if order.get(p.on_fail.phase, index) >= index:
                        raise WorkflowError(f"Goto {p.on_fail.phase!r} must name an earlier phase", phase=p.name)
            seen.append(p.name)

    def digest(self) -> str:
        """The sha256 hex digest of the name and one record per phase, in declared order.

        Fields are joined by `\\x1f` and each record ends with `\\x1e`, so no two different workflows can concatenate to
        the same bytes by shifting a value across a field boundary.
        """
        h = hashlib.sha256(self.name.encode())
        for p in self.phases:
            if isinstance(p, Step):
                parts = ["step", p.name, _qual(p.run), repr(sorted(p.args.items())),
                         *map(_qual, p.gates), str(p.best_effort),
                         _qual(p.when) if p.when else "-", p.skip_to or "-"]
            else:
                parts = ["agent", p.name, p.role, ",".join(p.inputs),
                         _qual(p.result) if p.result else "-", *map(_qual, p.gates),
                         repr(p.retry), p.writes or "-", str(p.timeout), repr(p.on_fail)]
            h.update("\x1f".join(parts).encode() + b"\x1e")
        return h.hexdigest()
