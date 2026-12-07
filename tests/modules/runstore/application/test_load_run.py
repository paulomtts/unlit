"""Use case: load a run of a repository's project."""
from pathlib import Path

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_processes import FakeProcesses
from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.fakes.fake_run_reads import FakeRunReads
from tests.modules.runstore.application.helpers import HERE, NOW, controller
from unlit.modules.runstore.contract import LoadRun, ReadRefused, RunLoaded
from unlit.modules.runstore.domain.errors import StoreBusyError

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


@pytest.mark.parametrize("given, when, then", [
    pytest.param(FakeRunReads({"load_run": {"id": "r1"}}), LoadRun(GIVEN, "r1"), RunLoaded({"id": "r1"}), id="loaded"),
    pytest.param(FakeRunReads(), LoadRun(GIVEN, "r1"), RunLoaded(None), id="none"),
    pytest.param(
        FakeRunReads(raises={"load_run": BUSY}), LoadRun(GIVEN, "r1"), ReadRefused("StoreBusyError", str(BUSY)),
        id="refused busy",
    ),
    pytest.param(FakeRunReads(), LoadRun(NOWHERE, "r1"), ReadRefused("RepoDirError", NOT_A_FOLDER), id="refused no folder"),
])
def test_load_run_result(given, when, then):
    assert a_controller(given).load_run(when) == then


def test_the_run_is_loaded_from_the_located_repository() -> None:
    reads = FakeRunReads()
    a_controller(reads).load_run(LoadRun(GIVEN, "r1"))
    assert reads.called("load_run") == [(ROOT, "r1")]
