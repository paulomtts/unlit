"""Use case: open a detached run's log in its folder and name its report."""
import pytest

from tests.fakes.edges import DATA, SANDBOX
from tests.modules.harness.application.wired import controller, on_disk
from unlit.modules.harness.contract import DetachRefused, LogOpened, OpenRunLog

RUNS = DATA / "unlit" / "runs"
LOG = RUNS / "R" / "run.log"
REPORT = LOG.with_name("report.json")


def nothing_made() -> None:
    return None


def a_file_where_runs_goes() -> None:
    RUNS.parent.mkdir(parents=True)
    RUNS.write_text("x")
    RUNS.chmod(0o600)


def the_log_is_a_folder() -> None:
    LOG.mkdir(parents=True)


def an_earlier_life() -> None:
    LOG.parent.mkdir(parents=True)
    LOG.write_text("before\n")
    LOG.chmod(0o600)
    REPORT.write_text("{}\n")


@pytest.mark.parametrize("given, when, then, left", [
    pytest.param(nothing_made, OpenRunLog("R"), LogOpened(LOG, REPORT), {"R": {"run.log": ("", 0o600)}}, id="opened"),
    pytest.param(
        an_earlier_life, OpenRunLog("R"), LogOpened(LOG, REPORT), {"R": {"run.log": ("before\n", 0o600)}},
        id="the log is kept and the earlier report is gone",
    ),
    pytest.param(
        a_file_where_runs_goes, OpenRunLog("R"),
        DetachRefused("RunFolderUnavailableError", f"NotADirectoryError: [Errno 20] Not a directory: '{LOG.parent}'"),
        ("x", 0o600), id="refused-folder",
    ),
    pytest.param(
        the_log_is_a_folder, OpenRunLog("R"), DetachRefused("IsADirectoryError", f"[Errno 21] Is a directory: '{LOG}'"),
        {"R": {"run.log": {}}}, id="refused-open",
    ),
])
def test_open_run_log_result(given, when, then, left):
    given()
    result = controller().open_run_log(when)
    assert (result, on_disk(RUNS)) == (then, left)


UNSAFE = ["../x", "a/b", "/etc/x", "", ".", ".."]


@pytest.mark.parametrize("name", UNSAFE)
def test_a_run_id_that_is_not_one_path_component_is_refused_before_anything_opens(name):
    result = controller().open_run_log(OpenRunLog(name))
    assert (result, on_disk(SANDBOX)) == (DetachRefused("UnsafeNameError", f"{name!r} is not a single path component"), {})
