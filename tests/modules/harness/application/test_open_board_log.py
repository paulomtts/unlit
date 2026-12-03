"""Use case: create a detached board run's log in the boards folder and name its report."""
from pathlib import Path
from unittest.mock import call

import pytest

from tests.fakes.fake_run_folders import FakeRunFolders
from tests.modules.harness.application.helpers import ROOT, STEM, detach_controller
from unlit.modules.harness.contract import BoardLogTaken, DetachRefused, LogOpened, OpenBoardLog
from unlit.modules.harness.domain.errors import RunFolderUnavailableError

LOG = Path(f"/d/boards/{STEM}.log")
REPORT = Path(f"/d/boards/{STEM}.report.json")
TAKEN = FileExistsError(17, "File exists", str(LOG))


@pytest.mark.parametrize("given, when, then, calls", [
    pytest.param({}, OpenBoardLog(STEM), LogOpened(LOG, REPORT), [call(LOG, exclusive=True)], id="opened"),
    pytest.param({"open_log": TAKEN}, OpenBoardLog(STEM), BoardLogTaken(LOG), [call(LOG, exclusive=True)], id="taken"),
    pytest.param(
        {"folders": FakeRunFolders(ROOT, refusal=RunFolderUnavailableError("NotADirectoryError", "y"))}, OpenBoardLog(STEM),
        DetachRefused("RunFolderUnavailableError", "NotADirectoryError: y"), [], id="refused-folder",
    ),
    pytest.param(
        {"open_log": OSError("disk full")}, OpenBoardLog(STEM), DetachRefused("OSError", "disk full"),
        [call(LOG, exclusive=True)], id="refused-open",
    ),
])
def test_open_board_log_result(given, when, then, calls):
    controller, files, _ = detach_controller(**given)
    result = controller.open_board_log(when)
    assert (result, files.open_log.call_args_list) == (then, calls)


def test_a_taken_board_log_spawns_nothing_and_writes_nothing():
    controller, files, detacher = detach_controller(open_log=TAKEN)
    result = controller.open_board_log(OpenBoardLog(STEM))
    assert (result, files.replace_whole.call_args_list, detacher.spawns) == (BoardLogTaken(LOG), [], [])


@pytest.mark.parametrize("name", ["../x", "a/b", "/etc/x", "", ".", ".."])
def test_a_stem_that_is_not_one_path_component_is_refused_before_anything_opens(name):
    controller, files, _ = detach_controller()
    result = controller.open_board_log(OpenBoardLog(name))
    assert (result, files.open_log.call_args_list) == (
        DetachRefused("UnsafeNameError", f"{name!r} is not a single path component"), [],
    )
