from unlit.modules.harness.application.services.limit_service import LimitService
from unlit.modules.harness.contract import LimitReached, NoLimitReached, ReadLimit, ReadLimitResult


class HarnessController:
    def __init__(self, limits: LimitService) -> None:
        self._limits = limits

    def read_limit(self, command: ReadLimit) -> ReadLimitResult:
        hit = self._limits.read_limit(command.log)
        return NoLimitReached() if hit is None else LimitReached(hit)
