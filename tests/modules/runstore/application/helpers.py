from datetime import UTC, datetime

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_processes import FakeProcesses
from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.fakes.fake_status_reader import FakeStatusReader
from unlit.modules.runstore.application.controller import RunstoreController
from unlit.modules.runstore.application.services.status_service import StatusService

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

HERE = "this-host"


def controller(
    reader: FakeStatusReader, folders: FakeRepoFolders | None = None, processes: FakeProcesses | None = None
) -> RunstoreController:
    return RunstoreController(
        status=StatusService(
            reader=reader,
            folders=FakeRepoFolders({}, set()) if folders is None else folders,
            clock=FakeClock(NOW),
            processes=FakeProcesses(HERE, {}) if processes is None else processes,
        )
    )
