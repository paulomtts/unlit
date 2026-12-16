"""Use case: locate a repository."""
import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.runstore.application.wired import controller
from unlit.modules.runstore.contract import LocateRepo, ReadRefused, RepoLocated

NOWHERE = SANDBOX / "nowhere"


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, LocateRepo(REPO / ".." / "repo"), RepoLocated(REPO.resolve()), id="located"),
    pytest.param(
        {},
        LocateRepo(NOWHERE),
        ReadRefused("RepoDirError", f"--repo-dir {str(NOWHERE)!r} is not a directory (resolved to {NOWHERE.resolve()})"),
        id="refused",
    ),
])
def test_locate_repo_result(given, when, then):
    assert controller(**given).locate_repo(when) == then
