from datetime import datetime
from pathlib import Path
from unittest.mock import Mock
from zoneinfo import ZoneInfo

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_detacher import FakeDetacher
from tests.fakes.fake_log_tail import FakeLogTail
from tests.fakes.fake_probe_runner import FakeProbeRunner
from tests.fakes.fake_process_launcher import FakeProcessLauncher
from tests.fakes.fake_project_locks import FakeProjectLocks
from tests.fakes.fake_run_folders import FakeRunFolders
from unlit.modules.harness.application.controller import HarnessController
from unlit.modules.harness.application.ports.detach_files import DetachFiles
from unlit.modules.harness.application.ports.reexec import Reexec
from unlit.modules.harness.application.services.detach_service import DetachService
from unlit.modules.harness.application.services.isolation_service import IsolationService
from unlit.modules.harness.application.services.launch_service import LaunchService
from unlit.modules.harness.application.services.limit_service import LimitService
from unlit.modules.harness.application.services.lock_service import LockService
from unlit.modules.harness.application.services.reexec_neutral_service import ReexecNeutralService

NOON_ISH = datetime(2026, 10, 7, 13, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))

LOG = Path("/d/unlit/runs/r1/card/plan.1/stdout.log")

ROOT = Path("/d")


def limits() -> LimitService:
    return LimitService(FakeLogTail(), FakeClock(NOON_ISH))


def controller(
    log: FakeLogTail | None = None,
    clock: FakeClock | None = None,
    runner: FakeProbeRunner | None = None,
    locks: FakeProjectLocks | None = None,
    launcher: FakeProcessLauncher | None = None,
) -> HarnessController:
    limit_service = LimitService(log or FakeLogTail(), clock or FakeClock(NOON_ISH))
    isolation_service = IsolationService(FakeProbeRunner() if runner is None else runner)
    return HarnessController(
        limits=limit_service,
        reexec_neutral=ReexecNeutralService(Mock(spec=Reexec)),
        detach=DetachService(folders=FakeRunFolders(ROOT), files=Mock(spec=DetachFiles), detacher=FakeDetacher()),
        isolation=isolation_service,
        locks=LockService(FakeProjectLocks() if locks is None else locks),
        launch=LaunchService(
            FakeProcessLauncher() if launcher is None else launcher, isolation_service, limit_service
        ),
    )
