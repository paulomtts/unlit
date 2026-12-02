from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_log_tail import FakeLogTail
from tests.fakes.fake_probe_runner import FakeProbeRunner
from unlit.modules.harness.application.controller import HarnessController
from unlit.modules.harness.application.services.isolation_service import IsolationService
from unlit.modules.harness.application.services.limit_service import LimitService

NOON_ISH = datetime(2026, 10, 7, 13, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))

LOG = Path("/d/unlit/runs/r1/card/plan.1/stdout.log")


def controller(
    log: FakeLogTail | None = None, clock: FakeClock | None = None, runner: FakeProbeRunner | None = None
) -> HarnessController:
    return HarnessController(
        LimitService(log or FakeLogTail(), clock or FakeClock(NOON_ISH)),
        IsolationService(FakeProbeRunner() if runner is None else runner),
    )
