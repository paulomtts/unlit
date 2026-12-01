"""The workflow as declared data: frozen records, and two pure checks, `Workflow.validate()` and `Workflow.digest()`."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

from pydantic import BaseModel

from unlit.modules.workflow.domain.errors import WorkflowError

LAUNCHER_MARGIN = timedelta(minutes=5)
"""How far an agent phase's turn timeout must stay above its launcher timeout."""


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
    timeout: timedelta = timedelta(minutes=30)
    on_fail: Goto | None = None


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
