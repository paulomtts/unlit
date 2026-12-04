"""Use case: adopt a handed-off run."""
from pathlib import Path

import pytest

from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.fakes.fake_run_holds import FakeRunHolds
from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.contract import AdoptRun, HoldRefused, LeaseNotHeld, RunAdopted
from unlit.modules.runstore.domain.errors import LeaseLostError

GIVEN = Path("~/repo")
ROOT = Path("/home/me/repo")
NOT_A_FOLDER = "--repo-dir '/nowhere' is not a directory (resolved to /nowhere)"


def folders() -> FakeRepoFolders:
    return FakeRepoFolders({GIVEN: ROOT}, {ROOT})


@pytest.mark.parametrize("given, when, then", [
    pytest.param(FakeRunHolds(), AdoptRun(GIVEN, "r1", "t1"), RunAdopted(), id="adopted"),
    pytest.param(
        FakeRunHolds(raises={"adopt": LeaseLostError("r1", None)}),
        AdoptRun(GIVEN, "r1", "t1"),
        LeaseNotHeld("LeaseLostError", "this process lost the lease of run 'r1': no process holds it now"),
        id="lease not held",
    ),
    pytest.param(
        FakeRunHolds(), AdoptRun(Path("/nowhere"), "r1", "t1"), HoldRefused("RepoDirError", NOT_A_FOLDER),
        id="refused",
    ),
])
def test_adopt_run_result(given, when, then):
    assert controller(folders=folders(), holds=given).adopt_run(when) == then


def test_the_lease_is_adopted_in_the_located_repository_under_its_token() -> None:
    holds = FakeRunHolds()
    controller(folders=folders(), holds=holds).adopt_run(AdoptRun(GIVEN, "r1", "t1"))
    assert holds.called("adopt") == [(ROOT, "r1", "t1")]
