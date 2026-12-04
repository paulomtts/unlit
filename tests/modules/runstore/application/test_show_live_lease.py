"""Use case: show a run's lease while it is live."""
from datetime import timedelta
from pathlib import Path

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_processes import FakeProcesses
from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.fakes.fake_run_reads import FakeRunReads
from tests.modules.runstore.application.helpers import HERE, NOW, controller
from unlit.modules.runstore.contract import HolderEntry, LeaseShown, ReadRefused, ShowLiveLease
from unlit.modules.runstore.domain.errors import StoreBusyError
from unlit.modules.runstore.domain.lease_row import LeaseRow

GIVEN = Path("~/repo")
ROOT = Path("/home/me/repo")
NOWHERE = Path("/nowhere")
NOT_A_FOLDER = "--repo-dir '/nowhere' is not a directory (resolved to /nowhere)"


def a_controller(reads: FakeRunReads):
    return controller(
        folders=FakeRepoFolders({GIVEN: ROOT}, {ROOT}), reads=reads, clock=FakeClock(NOW),
        processes=FakeProcesses(HERE, {}),
    )

BUSY = StoreBusyError("read", 1, 5.0)
FRESH = LeaseRow("r9", "t9", 77, "elsewhere", NOW, NOW, True)
STALE = LeaseRow("r9", "t9", 77, "elsewhere", NOW, NOW - timedelta(minutes=5), True)
WHEN = ShowLiveLease(GIVEN, "r9")


@pytest.mark.parametrize("given, when, then", [
    pytest.param(FakeRunReads({"live_lease": FRESH}), WHEN, LeaseShown(HolderEntry("r9", 77, "elsewhere", NOW)), id="live"),
    pytest.param(FakeRunReads(), WHEN, LeaseShown(None), id="none"),
    pytest.param(
        FakeRunReads(raises={"live_lease": BUSY}), WHEN, ReadRefused("StoreBusyError", str(BUSY)), id="refused busy"
    ),
    pytest.param(FakeRunReads(), ShowLiveLease(NOWHERE, "r9"), ReadRefused("RepoDirError", NOT_A_FOLDER), id="refused"),
])
def test_show_live_lease_result(given, when, then):
    assert a_controller(given).show_live_lease(when) == then


def test_liveness_is_judged_at_the_clocks_now_on_this_host() -> None:
    reads = FakeRunReads()
    a_controller(reads).show_live_lease(WHEN)
    ((run_id, is_live),) = reads.called("live_lease")
    assert (run_id, is_live(FRESH), is_live(STALE)) == ("r9", True, False)
