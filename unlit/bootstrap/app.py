import importlib.metadata
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from typer import Typer

from unlit.bootstrap.migrations import MIGRATIONS
from unlit.bootstrap.settings import Settings
from unlit.cli import root
from unlit.cli.commands import backup as backup_commands
from unlit.cli.commands import board as board_commands
from unlit.cli.commands import comments as comments_commands
from unlit.cli.commands import documents as documents_commands
from unlit.cli.commands import events as events_commands
from unlit.cli.commands import issues as issues_commands
from unlit.cli.commands import logs as logs_commands
from unlit.cli.commands import profile as profile_commands
from unlit.cli.commands import projects as projects_commands
from unlit.cli.commands import prompt as prompt_commands
from unlit.cli.commands import refs as refs_commands
from unlit.cli.commands import runs as runs_commands
from unlit.cli.commands import snapshot as snapshot_commands
from unlit.cli.commands import status as status_commands
from unlit.cli.commands import tags as tags_commands
from unlit.cli.commands import watch as watch_commands
from unlit.infra.child_processes import ChildProcesses
from unlit.infra.clock import SystemClock
from unlit.infra.files import LocalFiles
from unlit.infra.ids import RandomIds
from unlit.infra.processes import LocalProcesses
from unlit.infra.sql.client import SqliteClient
from unlit.modules.board.adapters.db_board_loader import DbBoardLoader
from unlit.modules.board.adapters.db_card_repo import DbCardRepo
from unlit.modules.board.adapters.db_comment_repo import DbCommentRepo
from unlit.modules.board.adapters.db_document_repo import DbDocumentRepo
from unlit.modules.board.adapters.db_issue_repo import DbIssueRepo
from unlit.modules.board.adapters.db_ref_repo import DbRefRepo
from unlit.modules.board.adapters.db_tag_repo import DbTagRepo
from unlit.modules.board.adapters.local_document_backups import LocalDocumentBackups as BoardDocumentBackups
from unlit.modules.board.adapters.local_snapshot_file import LocalSnapshotFile
from unlit.modules.board.adapters.local_source_files import LocalSourceFiles
from unlit.modules.board.adapters.projects_current_project import ProjectsCurrentProject
from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.application.services.card_service import CardService
from unlit.modules.board.application.services.comment_service import CommentService
from unlit.modules.board.application.services.document_service import DocumentService
from unlit.modules.board.application.services.import_service import ImportService
from unlit.modules.board.application.services.issue_service import IssueService
from unlit.modules.board.application.services.link_service import LinkService
from unlit.modules.board.application.services.ref_service import RefService
from unlit.modules.board.application.services.snapshot_service import SnapshotService
from unlit.modules.board.application.services.tag_service import TagService
from unlit.modules.harness.adapters.direct_launcher import DirectLauncher
from unlit.modules.harness.adapters.fork_detacher import ForkDetacher
from unlit.modules.harness.adapters.interpreter_reexec import InterpreterReexec
from unlit.modules.harness.adapters.isolating_launcher import IsolatingLauncher
from unlit.modules.harness.adapters.launchers import Launchers
from unlit.modules.harness.adapters.local_detach_files import LocalDetachFiles
from unlit.modules.harness.adapters.local_log_tail import LocalLogTail
from unlit.modules.harness.adapters.local_process_launcher import LocalProcessLauncher
from unlit.modules.harness.adapters.process_lock import ProcessLocks
from unlit.modules.harness.adapters.process_project_locks import ProcessProjectLocks
from unlit.modules.harness.adapters.runstore_run_folders import RunstoreRunFolders
from unlit.modules.harness.adapters.subprocess_probe_runner import SubprocessProbeRunner
from unlit.modules.harness.application.controller import HarnessController
from unlit.modules.harness.application.services.detach_service import DetachService
from unlit.modules.harness.application.services.isolation_service import IsolationService
from unlit.modules.harness.application.services.launch_service import LaunchService
from unlit.modules.harness.application.services.limit_service import LimitService
from unlit.modules.harness.application.services.lock_service import LockService
from unlit.modules.harness.application.services.reexec_neutral_service import ReexecNeutralService
from unlit.modules.harness.domain.launcher_form import LauncherForm
from unlit.modules.profile.adapters.toml_profile_file import TomlProfileFile
from unlit.modules.profile.application.controller import ProfileController
from unlit.modules.profile.application.services.profile_service import ProfileService
from unlit.modules.projects.adapters.db_project_repo import DbProjectRepo
from unlit.modules.projects.adapters.local_data_folder import LocalDataFolder
from unlit.modules.projects.adapters.local_document_backups import LocalDocumentBackups
from unlit.modules.projects.application.controller import ProjectsController
from unlit.modules.projects.application.services.project_service import ProjectService
from unlit.modules.runstore.adapters.busy_retry import BusyRetry
from unlit.modules.runstore.adapters.db_checkpoints import DbCheckpoints
from unlit.modules.runstore.adapters.db_control_requests import DbControlRequests
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_events_reader import DbEventsReader
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_logs_reader import DbLogsReader
from unlit.modules.runstore.adapters.db_outbox import DbOutbox
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.db_run_holds import DbRunHolds
from unlit.modules.runstore.adapters.db_run_reads import DbRunReads
from unlit.modules.runstore.adapters.db_run_rows import DbRunRows
from unlit.modules.runstore.adapters.db_runs_reader import DbRunsReader
from unlit.modules.runstore.adapters.db_status_reader import DbStatusReader
from unlit.modules.runstore.adapters.db_watch_reader import DbWatchReader
from unlit.modules.runstore.adapters.live_control import Lease, LiveControl
from unlit.modules.runstore.adapters.local_attempt_files import LocalAttemptFiles
from unlit.modules.runstore.adapters.local_repo_folders import LocalRepoFolders
from unlit.modules.runstore.adapters.local_run_tree import LocalRunTree
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.run_replay import RunReplay
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
from unlit.modules.runstore.adapters.sleeping_polls import SleepingPolls
from unlit.modules.runstore.adapters.sqlite_backups import SqliteBackups
from unlit.modules.runstore.adapters.store_run_journal import StoreRunJournal
from unlit.modules.runstore.application.controller import RunstoreController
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
from unlit.modules.workflow.adapters.board_module_board import BoardModuleBoard


@dataclass
class App:
    cli: Typer
    version: str
    profile: ProfileController
    projects: ProjectsController
    board: BoardController
    settings: Settings
    store: SqliteClient
    runstore: RunstoreController
    run_store: SqliteClient
    harness: HarnessController
    workflow_board: BoardModuleBoard
    argv_warnings: tuple[str, ...] = ()

    @property
    def verify_json(self) -> str | None:
        """`UNLIT_VERIFY_JSON` as the program found it at start; `None` when it was unset."""
        return self.settings.verify_json


def build_app(settings: Settings) -> App:
    version = importlib.metadata.version("unlit")
    files = LocalFiles()
    clock = SystemClock()
    ids = RandomIds()
    store = SqliteClient(settings.data_dir / "unlit.db", MIGRATIONS)

    profile = _profile(files=files)
    projects = _projects(settings=settings, files=files, clock=clock, ids=ids, store=store)
    board = _board(settings=settings, files=files, clock=clock, ids=ids, store=store, projects=projects)
    runstore, run_store = _runstore(settings=settings, files=files, clock=clock, ids=ids, version=version)
    harness = _harness(files=files, clock=clock, runstore=runstore, data_dir=settings.data_dir)
    workflow_board = BoardModuleBoard(board, harness, files)
    cli = _cli()

    return App(
        cli=cli,
        version=version,
        profile=profile,
        projects=projects,
        board=board,
        settings=settings,
        store=store,
        runstore=runstore,
        run_store=run_store,
        harness=harness,
        workflow_board=workflow_board,
    )


def _profile(*, files: LocalFiles) -> ProfileController:
    profile_file = TomlProfileFile(files)

    profile_service = ProfileService(profile_file)

    return ProfileController(profile_service)


def _projects(*, settings: Settings, files: LocalFiles, clock: SystemClock, ids: RandomIds, store: SqliteClient) -> ProjectsController:
    project_repo = DbProjectRepo(store)
    document_backups = LocalDocumentBackups(files, settings.data_dir / "docs")
    data_folder = LocalDataFolder(store, files, settings.data_dir)

    project_service = ProjectService(
        repo=project_repo,
        clock=clock,
        ids=ids,
        backups=document_backups,
        folder=data_folder,
    )

    return ProjectsController(project_service)


def _board(
    *, settings: Settings, files: LocalFiles, clock: SystemClock, ids: RandomIds, store: SqliteClient, projects: ProjectsController
) -> BoardController:
    card_repo = DbCardRepo(store)
    comment_repo = DbCommentRepo(store)
    ref_repo = DbRefRepo(store)
    issue_repo = DbIssueRepo(store)
    document_repo = DbDocumentRepo(store)
    tag_repo = DbTagRepo(store)
    board_loader = DbBoardLoader(store)
    current_project = ProjectsCurrentProject(projects)
    document_backups = BoardDocumentBackups(files, settings.data_dir / "docs")
    source_files = LocalSourceFiles(files)
    snapshot_file = LocalSnapshotFile(files)

    link_service = LinkService(
        cards=card_repo,
        issues=issue_repo,
        comments=comment_repo,
        documents=document_repo,
        backups=document_backups,
        refs=ref_repo,
    )
    issue_service = IssueService(
        issues=issue_repo,
        cards=card_repo,
        current=current_project,
        clock=clock,
        ids=ids,
        comments=comment_repo,
        refs=ref_repo,
        links=link_service,
    )
    comment_service = CommentService(
        comments=comment_repo,
        cards=card_repo,
        current=current_project,
        clock=clock,
        ids=ids,
        author=settings.author,
        links=link_service,
    )
    document_service = DocumentService(
        documents=document_repo,
        sources=source_files,
        backups=document_backups,
        current=current_project,
        clock=clock,
        ids=ids,
        cards=card_repo,
        tags=tag_repo,
        refs=ref_repo,
        links=link_service,
    )
    card_service = CardService(
        repo=card_repo,
        current=current_project,
        clock=clock,
        ids=ids,
        issues=issue_service,
        comments=comment_repo,
        documents=document_service,
        refs=ref_repo,
        links=link_service,
    )
    snapshot_service = SnapshotService(
        current=current_project,
        cards=card_repo,
        issues=issue_repo,
        comments=comment_repo,
        tags=tag_repo,
        refs=ref_repo,
        documents=document_service,
    )
    import_service = ImportService(
        files=snapshot_file,
        current=current_project,
        cards=card_repo,
        issues=issue_repo,
        documents=document_repo,
        comments=comment_repo,
        backups=document_backups,
        loader=board_loader,
        ids=ids,
        clock=clock,
        sources=source_files,
        links=link_service,
    )
    tag_service = TagService(tags=tag_repo, cards=card_repo, current=current_project)
    ref_service = RefService(refs=ref_repo, cards=card_repo, current=current_project)

    return BoardController(
        service=card_service,
        issues=issue_service,
        comments=comment_service,
        documents=document_service,
        tags=tag_service,
        refs=ref_service,
        snapshots=snapshot_service,
        imports=import_service,
    )


def _runstore(
    *, settings: Settings, files: LocalFiles, clock: SystemClock, ids: RandomIds, version: str
) -> tuple[RunstoreController, SqliteClient]:
    layout = StoreLayout(settings.data_dir)
    db_path = layout.db_path
    run_store = SqliteClient(db_path, ())
    database = RunsDatabase(db_path, ids)
    queries = RunQueries(run_store)
    events = DbEvents(run_store)
    leases = DbLeases(run_store)
    projects = DbProjects(run_store, files)
    status_reader = DbStatusReader(
        database=database,
        queries=queries,
        events=events,
        leases=leases,
        projects=projects,
        replay=RunReplay(),
    )
    runs_reader = DbRunsReader(
        database=database,
        queries=queries,
        events=events,
        leases=leases,
        projects=projects,
    )
    events_reader = DbEventsReader(
        database=database,
        queries=queries,
        events=events,
        projects=projects,
    )
    logs_reader = DbLogsReader(
        database=database,
        queries=queries,
        projects=projects,
    )
    watch_reader = DbWatchReader(
        database=database,
        queries=queries,
        events=events,
        projects=projects,
    )
    attempt_files = LocalAttemptFiles(tree=LocalRunTree(layout, files), layout=layout)
    folders = LocalRepoFolders(files)
    processes = LocalProcesses()
    holds = DbRunHolds(
        client=run_store,
        database=database,
        projects=projects,
        leases=leases,
        events=events,
        rows=DbRunRows(run_store),
        checkpoints=DbCheckpoints(run_store),
        outbox=DbOutbox(run_store),
        queries=queries,
        clock=clock,
        ids=ids,
        processes=processes,
        replay=RunReplay(),
        retry=BusyRetry(),
        lease=Lease,
        control=LiveControl,
        journal=StoreRunJournal,
    )
    reads = DbRunReads(
        database=database,
        projects=projects,
        leases=leases,
        events=events,
        checkpoints=DbCheckpoints(run_store),
        outbox=DbOutbox(run_store),
        queries=queries,
        replay=RunReplay(),
    )

    status_service = StatusService(
        reader=status_reader,
        folders=folders,
        clock=clock,
        processes=processes,
    )
    runs_service = RunsService(
        reader=runs_reader,
        folders=folders,
        clock=clock,
        processes=processes,
    )
    events_service = EventsService(
        reader=events_reader,
        folders=folders,
    )

    logs_service = LogsService(
        reader=logs_reader,
        files=attempt_files,
        folders=folders,
        polls=SleepingPolls(),
    )
    watch_service = WatchService(
        reader=watch_reader,
        folders=folders,
        polls=SleepingPolls(),
        version=version,
        runs_dir=layout.runs_path,
    )
    backup_service = BackupService(
        backups=SqliteBackups(database=database, layout=layout, tree=LocalRunTree(layout, files), files=files),
        clock=clock,
    )
    store_folders_service = StoreFoldersService(layout, LocalRunTree(layout, files))
    control_service = ControlService(
        reader=DbControlRequests(
            client=run_store, database=database, projects=projects, queries=queries, leases=leases, events=events
        ),
        folders=folders,
        clock=clock,
        processes=processes,
    )

    return (
        RunstoreController(
            status=status_service,
            runs=runs_service,
            events=events_service,
            logs=logs_service,
            watch=watch_service,
            backup=backup_service,
            folders=store_folders_service,
            journal=JournalService(holds),
            control=control_service,
            holds=HoldService(holds, folders),
            reads=RecordReadService(reader=reads, folders=folders, clock=clock, processes=processes),
        ),
        run_store,
    )


def _harness(*, files: LocalFiles, clock: SystemClock, runstore: RunstoreController, data_dir: Path) -> HarnessController:
    log_tail = LocalLogTail(files)
    reexec = InterpreterReexec(sys.executable)
    run_folders = RunstoreRunFolders(runstore)
    detach_files = LocalDetachFiles()
    detacher = ForkDetacher()
    project_locks = ProcessProjectLocks(ProcessLocks(data_dir))
    child_processes = ChildProcesses()
    direct_launcher = DirectLauncher(child_processes, time.monotonic)
    launchers = Launchers(
        direct_launcher,
        IsolatingLauncher(direct_launcher, LauncherForm.of("bwrap")),
        IsolatingLauncher(direct_launcher, LauncherForm.of("unshare")),
    )
    process_launcher = LocalProcessLauncher(launchers, child_processes)

    limit_service = LimitService(log_tail, clock)
    reexec_neutral_service = ReexecNeutralService(reexec)
    detach_service = DetachService(folders=run_folders, files=detach_files, detacher=detacher)
    isolation_service = IsolationService(SubprocessProbeRunner(child_processes))
    lock_service = LockService(project_locks)
    launch_service = LaunchService(process_launcher, isolation_service, limit_service)

    return HarnessController(
        limits=limit_service,
        reexec_neutral=reexec_neutral_service,
        detach=detach_service,
        isolation=isolation_service,
        locks=lock_service,
        launch=launch_service,
    )


def _cli() -> Typer:
    cli = Typer(name="unlit")

    root.register(cli)
    cli.add_typer(profile_commands.app, name="profile")
    prompt_commands.register(cli)
    projects_commands.register(cli)
    board_commands.register(cli)
    snapshot_commands.register(cli)
    cli.add_typer(issues_commands.app, name="issue")
    cli.add_typer(comments_commands.app, name="comment")
    cli.add_typer(documents_commands.app, name="doc")
    cli.add_typer(tags_commands.app, name="tag")
    cli.add_typer(refs_commands.app, name="ref")
    status_commands.register(cli)
    runs_commands.register(cli)
    events_commands.register(cli)
    logs_commands.register(cli)
    watch_commands.register(cli)
    backup_commands.register(cli)

    return cli
