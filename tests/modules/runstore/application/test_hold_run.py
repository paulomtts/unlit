"""Use case: hold a run."""
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.fakes.fake_run_holds import FakeRunHolds
from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.contract import ClaimEntry, ClaimHeld, HolderEntry, HoldRefused, HoldRun, LeaseHeld, RunHeld
from unlit.modules.runstore.domain.errors import ClaimHeldError, LeaseHeldError, StoreBusyError
from unlit.modules.runstore.domain.lease_row import LeaseRow

AT = datetime(2026, 12, 4, 9, 0, tzinfo=UTC)
GIVEN = Path("~/repo")
ROOT = Path("/home/me/repo")
ROW = LeaseRow("r1", "t0", 41, "box", AT, AT, True)
HOLDER = HolderEntry("r1", 41, "box", AT)
BUSY = StoreBusyError("take_lease", 5, 10.0)
NOT_A_FOLDER = "--repo-dir '/nowhere' is not a directory (resolved to /nowhere)"


def folders() -> FakeRepoFolders:
    return FakeRepoFolders({GIVEN: ROOT}, {ROOT})


@pytest.mark.parametrize("given, when, then", [
    pytest.param(FakeRunHolds({"hold": "t1"}), HoldRun(GIVEN, "r1", ("card:c1",)), RunHeld("t1"), id="held"),
    pytest.param(
        FakeRunHolds(raises={"hold": LeaseHeldError(ROW)}), HoldRun(GIVEN, "r1"), LeaseHeld(HOLDER), id="lease held"
    ),
    pytest.param(
        FakeRunHolds(raises={"hold": ClaimHeldError("card:c1", ROW)}),
        HoldRun(GIVEN, "r2", ("card:c1",)),
        ClaimHeld(ClaimEntry("card:c1", HOLDER)),
        id="claim held",
    ),
    pytest.param(
        FakeRunHolds(raises={"hold": BUSY}), HoldRun(GIVEN, "r1"), HoldRefused("StoreBusyError", str(BUSY)),
        id="refused busy",
    ),
    pytest.param(
        FakeRunHolds(), HoldRun(Path("/nowhere"), "r1"), HoldRefused("RepoDirError", NOT_A_FOLDER),
        id="refused no folder",
    ),
])
def test_hold_run_result(given, when, then):
    assert controller(folders=folders(), holds=given).hold_run(when) == then


def test_a_hold_is_taken_in_the_located_repository_with_its_claims_in_order() -> None:
    holds = FakeRunHolds({"hold": "t1"})
    controller(folders=folders(), holds=holds).hold_run(HoldRun(GIVEN, "r1", ("card:c1", "branch:b")))
    assert holds.called("hold") == [(ROOT, "r1", ("card:c1", "branch:b"))]


def test_a_repository_that_is_no_folder_takes_nothing() -> None:
    holds = FakeRunHolds()
    controller(folders=folders(), holds=holds).hold_run(HoldRun(Path("/nowhere"), "r1"))
    assert holds.calls == []
