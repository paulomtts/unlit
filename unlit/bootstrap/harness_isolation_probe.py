from typing import Protocol, cast

from unlit.modules.harness.contract import (
    IsolationResolved,
    IsolationUnavailable,
    ResolveIsolation,
    ResolveIsolationResult,
)
from unlit.modules.runs.domain.errors import IsolationUnavailableError
from unlit.modules.runs.domain.models import Launcher


class _Harness(Protocol):
    def resolve_isolation(self, command: ResolveIsolation) -> ResolveIsolationResult: ...


class HarnessIsolationProbe:
    """`IsolationProbe` over the `harness` module's controller."""

    def __init__(self, harness: _Harness) -> None:
        self._harness = harness

    def resolve(self, requested: str) -> tuple[Launcher, str | None]:
        match self._harness.resolve_isolation(ResolveIsolation(requested)):
            case IsolationResolved(isolation):
                return cast(Launcher, isolation.mode), isolation.warning
            case IsolationUnavailable(mode, detail):
                raise IsolationUnavailableError(mode, detail)
