from unlit.modules.harness.application.services.isolation_service import IsolationService
from unlit.modules.harness.application.services.limit_service import LimitService
from unlit.modules.harness.contract import (
    IsolationResolved,
    IsolationUnavailable,
    LimitReached,
    NoLimitReached,
    ReadLimit,
    ReadLimitResult,
    ResolveIsolation,
    ResolveIsolationResult,
)
from unlit.modules.harness.domain.errors import IsolationUnavailableError


class HarnessController:
    def __init__(self, limits: LimitService, isolation: IsolationService) -> None:
        self._limits = limits
        self._isolation = isolation

    def read_limit(self, command: ReadLimit) -> ReadLimitResult:
        hit = self._limits.read_limit(command.log)
        return NoLimitReached() if hit is None else LimitReached(hit)

    def resolve_isolation(self, command: ResolveIsolation) -> ResolveIsolationResult:
        try:
            return IsolationResolved(self._isolation.resolve(command.requested))
        except IsolationUnavailableError as error:
            return IsolationUnavailable(error.mode, error.detail)
