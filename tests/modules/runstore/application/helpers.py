from datetime import UTC, datetime

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_events_reader import FakeEventsReader
from tests.fakes.fake_processes import FakeProcesses
from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.fakes.fake_runs_reader import FakeRunsReader
from tests.fakes.fake_status_reader import FakeStatusReader
from unlit.modules.runstore.application.controller import RunstoreController
from unlit.modules.runstore.application.services.events_service import EventsService
from unlit.modules.runstore.application.services.runs_service import RunsService
from unlit.modules.runstore.application.services.status_service import StatusService

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

HERE = "this-host"


def controller(
    reader: FakeStatusReader | None = None,
    folders: FakeRepoFolders | None = None,
    processes: FakeProcesses | None = None,
    runs_reader: FakeRunsReader | None = None,
    clock: FakeClock | None = None,
    events_reader: FakeEventsReader | None = None,
) -> RunstoreController:
    folders = FakeRepoFolders({}, set()) if folders is None else folders
    processes = FakeProcesses(HERE, {}) if processes is None else processes
    clock = FakeClock(NOW) if clock is None else clock
    return RunstoreController(
        status=StatusService(
            reader=FakeStatusReader() if reader is None else reader, folders=folders, clock=clock, processes=processes
        ),
        runs=RunsService(
            reader=FakeRunsReader() if runs_reader is None else runs_reader, folders=folders, clock=clock, processes=processes
        ),
        events=EventsService(reader=FakeEventsReader() if events_reader is None else events_reader, folders=folders),
    )
