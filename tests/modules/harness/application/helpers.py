from datetime import datetime
from pathlib import Path
from unittest.mock import Mock
from zoneinfo import ZoneInfo

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_detacher import FakeDetacher
from tests.fakes.fake_log_tail import FakeLogTail
from tests.fakes.fake_probe_runner import FakeProbeRunner
from tests.fakes.fake_run_folders import FakeRunFolders
from unlit.modules.harness.application.controller import HarnessController
from unlit.modules.harness.application.ports.detach_files import DetachFiles
from unlit.modules.harness.application.ports.reexec import Reexec
from unlit.modules.harness.application.services.detach_service import DetachService
from unlit.modules.harness.application.services.isolation_service import IsolationService
from unlit.modules.harness.application.services.limit_service import LimitService
from unlit.modules.harness.application.services.reexec_neutral_service import ReexecNeutralService

ROOT = Path("/d")

STEM = "20261004T090000Z-" + "ab" * 32

NOON_ISH = datetime(2026, 10, 7, 13, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))

LOG = Path("/d/unlit/runs/r1/card/plan.1/stdout.log")


def detach_controller(
    folders: FakeRunFolders | None = None,
    open_log: BaseException | None = None,
    replace_whole: BaseException | None = None,
    detacher: FakeDetacher | None = None,
) -> tuple[HarnessController, Mock, FakeDetacher]:
    files = Mock(spec=DetachFiles)
    files.open_log.side_effect = open_log
    files.replace_whole.side_effect = replace_whole
    detacher = FakeDetacher() if detacher is None else detacher
    controller = HarnessController(
        reexec_neutral=ReexecNeutralService(Mock(spec=Reexec)),
        detach=DetachService(folders=FakeRunFolders(ROOT) if folders is None else folders, files=files, detacher=detacher),
    )
    return controller, files, detacher


def controller(
    log: FakeLogTail | None = None, clock: FakeClock | None = None, runner: FakeProbeRunner | None = None
) -> HarnessController:
    return HarnessController(
        reexec_neutral=ReexecNeutralService(Mock(spec=Reexec)),
        detach=DetachService(folders=FakeRunFolders(ROOT), files=Mock(spec=DetachFiles), detacher=FakeDetacher()),
        limits=LimitService(log or FakeLogTail(), clock or FakeClock(NOON_ISH)),
        isolation=IsolationService(FakeProbeRunner() if runner is None else runner),
    )
