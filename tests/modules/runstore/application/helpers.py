from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import Mock

from tests.fakes.fake_attempt_files import FakeAttemptFiles
from tests.fakes.fake_backups import FakeBackups
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_control_requests import FakeControlRequests
from tests.fakes.fake_events_reader import FakeEventsReader
from tests.fakes.fake_logs_reader import FakeLogsReader
from tests.fakes.fake_polls import FakePolls
from tests.fakes.fake_processes import FakeProcesses
from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.fakes.fake_run_holds import FakeRunHolds
from tests.fakes.fake_run_reads import FakeRunReads
from tests.fakes.fake_runs_reader import FakeRunsReader
from tests.fakes.fake_status_reader import FakeStatusReader
from tests.fakes.fake_watch_reader import FakeWatchReader
from unlit.modules.runstore.application.controller import RunstoreController
from unlit.modules.runstore.application.ports.run_holds import RunHolds
from unlit.modules.runstore.application.ports.run_journal import RunJournal
from unlit.modules.runstore.application.ports.run_reads import RunReads
from unlit.modules.runstore.application.ports.store_folders import StoreFolders
from unlit.modules.runstore.application.services.backup_service import BackupService
from unlit.modules.runstore.application.services.control_service import ControlService
from unlit.modules.runstore.application.services.events_service import EventsService
from unlit.modules.runstore.application.services.hold_service import HoldService
from unlit.modules.runstore.application.services.journal_service import JournalService
from unlit.modules.runstore.application.services.logs_service import LogsService
from unlit.modules.runstore.application.services.record_read_service import RecordReadService
from unlit.modules.runstore.application.services.runs_service import RunsService
from unlit.modules.runstore.application.services.status_service import StatusService
from unlit.modules.runstore.application.services.store_folders_service import StoreFoldersService
from unlit.modules.runstore.application.services.watch_service import WatchService
from unlit.modules.runstore.domain.store_layout import StoreLayout

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

HERE = "this-host"

VERSION = "1.2.3"

RUNS_DIR = Path("/d/unlit/runs")


def controller(
    reader: FakeStatusReader | None = None,
    folders: FakeRepoFolders | None = None,
    processes: FakeProcesses | None = None,
    runs_reader: FakeRunsReader | None = None,
    clock: FakeClock | None = None,
    events_reader: FakeEventsReader | None = None,
    logs_reader: FakeLogsReader | None = None,
    attempt_files: FakeAttemptFiles | None = None,
    polls: FakePolls | None = None,
    watch_reader: FakeWatchReader | None = None,
    watch_polls: FakePolls | None = None,
    backups: FakeBackups | None = None,
    store_folders: StoreFolders | None = None,
    journal: RunJournal | None = None,
    control_requests: FakeControlRequests | None = None,
    holds: RunHolds | None = None,
    reads: RunReads | None = None,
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
        logs=LogsService(
            reader=FakeLogsReader() if logs_reader is None else logs_reader,
            files=FakeAttemptFiles() if attempt_files is None else attempt_files,
            folders=folders,
            polls=FakePolls() if polls is None else polls,
        ),
        watch=WatchService(
            reader=FakeWatchReader() if watch_reader is None else watch_reader,
            folders=folders,
            polls=FakePolls() if watch_polls is None else watch_polls,
            version=VERSION,
            runs_dir=RUNS_DIR,
        ),
        backup=BackupService(backups=FakeBackups() if backups is None else backups, clock=clock),
        folders=StoreFoldersService(StoreLayout(Path("/d/unlit")), Mock(spec=StoreFolders) if store_folders is None else store_folders),
        journal=JournalService(Mock(spec=RunJournal) if journal is None else journal),
        control=ControlService(
            reader=FakeControlRequests() if control_requests is None else control_requests,
            folders=folders,
            clock=clock,
            processes=processes,
        ),
        holds=HoldService(FakeRunHolds() if holds is None else holds, folders),
        reads=RecordReadService(
            reader=FakeRunReads() if reads is None else reads, folders=folders, clock=clock, processes=processes
        ),
    )
