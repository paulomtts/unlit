"""Use case: open a detached run's log in its folder and name its report."""
from pathlib import Path
from unittest.mock import call

import pytest

from tests.fakes.fake_run_folders import FakeRunFolders
from tests.modules.harness.application.helpers import ROOT, detach_controller
from unlit.modules.harness.contract import DetachRefused, LogOpened, OpenRunLog
from unlit.modules.harness.domain.errors import RunFolderUnavailableError

LOG = Path("/d/runs/R/run.log")
REPORT = Path("/d/runs/R/report.json")


@pytest.mark.parametrize("given, when, then, calls", [
    pytest.param({}, OpenRunLog("R"), LogOpened(LOG, REPORT), [call(LOG, exclusive=False)], id="opened"),
    pytest.param(
        {"folders": FakeRunFolders(ROOT, refusal=RunFolderUnavailableError("FileExistsError", "x"))}, OpenRunLog("R"),
        DetachRefused("RunFolderUnavailableError", "FileExistsError: x"), [], id="refused-folder",
    ),
    pytest.param(
        {"open_log": PermissionError("denied")}, OpenRunLog("R"), DetachRefused("PermissionError", "denied"),
        [call(LOG, exclusive=False)], id="refused-open",
    ),
])
def test_open_run_log_result(given, when, then, calls):
    controller, files, _ = detach_controller(**given)
    result = controller.open_run_log(when)
    assert (result, files.open_log.call_args_list) == (then, calls)
