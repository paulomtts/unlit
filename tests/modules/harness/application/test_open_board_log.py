"""Use case: create a detached board run's log in the boards folder and name its report."""
import pytest

from tests.fakes.edges import DATA, SANDBOX
from tests.modules.harness.application.wired import STEM, controller, on_disk, wired
from unlit.modules.harness.contract import BoardLogTaken, DetachRefused, LogOpened, OpenBoardLog

BOARDS = DATA / "unlit" / "boards"
LOG = BOARDS / f"{STEM}.log"
REPORT = BOARDS / f"{STEM}.report.json"
TOO_LONG = "a" * 252
EARLIER = "earlier\n"


def nothing_made() -> None:
    return None


def the_log_is_taken() -> None:
    BOARDS.mkdir(parents=True)
    LOG.write_text(EARLIER)
    LOG.chmod(0o640)


def a_file_where_boards_goes() -> None:
    BOARDS.parent.mkdir(parents=True)
    BOARDS.write_text("x")
    BOARDS.chmod(0o600)


@pytest.mark.parametrize("given, when, then, left", [
    pytest.param(nothing_made, OpenBoardLog(STEM), LogOpened(LOG, REPORT), {LOG.name: ("", 0o600)}, id="opened"),
    pytest.param(the_log_is_taken, OpenBoardLog(STEM), BoardLogTaken(LOG), {LOG.name: (EARLIER, 0o640)}, id="taken"),
    pytest.param(
        a_file_where_boards_goes, OpenBoardLog(STEM),
        DetachRefused("RunFolderUnavailableError", f"FileExistsError: [Errno 17] File exists: '{BOARDS}'"),
        ("x", 0o600), id="refused-folder",
    ),
    pytest.param(
        nothing_made, OpenBoardLog(TOO_LONG),
        DetachRefused("OSError", f"[Errno 36] File name too long: '{BOARDS / (TOO_LONG + '.log')}'"),
        {}, id="refused-open",
    ),
])
def test_open_board_log_result(given, when, then, left):
    given()
    result = controller().open_board_log(when)
    assert (result, on_disk(BOARDS)) == (then, left)


def test_a_taken_board_log_spawns_nothing_and_writes_nothing():
    the_log_is_taken()
    w = wired()
    result = w.harness.open_board_log(OpenBoardLog(STEM))
    assert (result, on_disk(BOARDS), w.fakes.detacher.spawns) == (BoardLogTaken(LOG), {LOG.name: (EARLIER, 0o640)}, [])


@pytest.mark.parametrize("name", ["../x", "a/b", "/etc/x", "", ".", ".."])
def test_a_stem_that_is_not_one_path_component_is_refused_before_anything_opens(name):
    result = controller().open_board_log(OpenBoardLog(name))
    assert (result, on_disk(SANDBOX)) == (DetachRefused("UnsafeNameError", f"{name!r} is not a single path component"), {})
