"""Use case: locate a repository."""
from pathlib import Path

import pytest

from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.contract import LocateRepo, ReadRefused, RepoLocated

GIVEN = Path("~/repo")
ROOT = Path("/home/me/repo")
NOT_A_FOLDER = "--repo-dir '/nowhere' is not a directory (resolved to /nowhere)"


@pytest.mark.parametrize("given, when, then", [
    pytest.param(GIVEN, LocateRepo(GIVEN), RepoLocated(ROOT), id="located"),
    pytest.param(GIVEN, LocateRepo(Path("/nowhere")), ReadRefused("RepoDirError", NOT_A_FOLDER), id="refused"),
])
def test_locate_repo_result(given, when, then):
    assert controller(folders=FakeRepoFolders({given: ROOT}, {ROOT})).locate_repo(when) == then
