"""Use case: find the first key another run's live lease holds."""
from datetime import timedelta
from pathlib import Path

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_processes import FakeProcesses
from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.fakes.fake_run_reads import FakeRunReads
from tests.modules.runstore.application.helpers import HERE, NOW, controller
from unlit.modules.runstore.contract import ClaimEntry, ClaimFound, FindLiveClaim, HolderEntry, ReadRefused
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

FRESH = LeaseRow("r9", "t9", 77, "elsewhere", NOW, NOW, True)
STALE = LeaseRow("r9", "t9", 77, "elsewhere", NOW, NOW - timedelta(minutes=5), True)


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        FakeRunReads({"live_claim": ("card:c1", FRESH)}),
        FindLiveClaim(GIVEN, ("card:c1",), None),
        ClaimFound(ClaimEntry("card:c1", HolderEntry("r9", 77, "elsewhere", NOW))),
        id="found",
    ),
    pytest.param(FakeRunReads(), FindLiveClaim(GIVEN, ("card:c1",), "r1"), ClaimFound(None), id="none"),
    pytest.param(
        FakeRunReads(), FindLiveClaim(NOWHERE, ("card:c1",), None), ReadRefused("RepoDirError", NOT_A_FOLDER),
        id="refused",
    ),
])
def test_find_live_claim_result(given, when, then):
    assert a_controller(given).find_live_claim(when) == then


def test_liveness_is_judged_at_the_clocks_now_on_this_host() -> None:
    reads = FakeRunReads()
    a_controller(reads).find_live_claim(FindLiveClaim(GIVEN, ("card:c1",), "r1"))
    ((root, keys, excluding, is_live),) = reads.called("live_claim")
    assert ((root, keys, excluding), is_live(FRESH), is_live(STALE)) == ((ROOT, ("card:c1",), "r1"), True, False)
