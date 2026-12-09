import importlib.metadata
import os
import sys
import time
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from typer import Typer

from unlit.bootstrap.board_module_runs_board import BoardModuleRunsBoard
from unlit.bootstrap.harness_isolation_probe import HarnessIsolationProbe
from unlit.bootstrap.harness_run_detacher import HarnessRunDetacher
from unlit.bootstrap.migrations import MIGRATIONS
from unlit.bootstrap.runstore_outbox_records import RunstoreOutboxRecords
from unlit.bootstrap.runstore_run_records import RunstoreRunRecords
from unlit.bootstrap.settings import Settings
from unlit.bootstrap.workflow_controller_steps import WorkflowControllerSteps
from unlit.bootstrap.workflow_subtask_walker import WorkflowSubtaskWalker
from unlit.cli import root
from unlit.cli.commands import backup as backup_commands
from unlit.cli.commands import board as board_commands
from unlit.cli.commands import cancel as cancel_commands
from unlit.cli.commands import check as check_commands
from unlit.cli.commands import comments as comments_commands
from unlit.cli.commands import documents as documents_commands
from unlit.cli.commands import events as events_commands
from unlit.cli.commands import issues as issues_commands
from unlit.cli.commands import logs as logs_commands
from unlit.cli.commands import pause as pause_commands
from unlit.cli.commands import profile as profile_commands
from unlit.cli.commands import projects as projects_commands
from unlit.cli.commands import prompt as prompt_commands
from unlit.cli.commands import refs as refs_commands
from unlit.cli.commands import reset as reset_commands
from unlit.cli.commands import resume as resume_commands
from unlit.cli.commands import run as run_commands
from unlit.cli.commands import runs as runs_commands
from unlit.cli.commands import snapshot as snapshot_commands
from unlit.cli.commands import status as status_commands
from unlit.cli.commands import tags as tags_commands
from unlit.cli.commands import watch as watch_commands
from unlit.infra.child_processes import ChildProcesses
from unlit.infra.clock import SystemClock
from unlit.infra.file_lock import FlockFiles
from unlit.infra.files import LocalFiles
from unlit.infra.held_folders import HeldFolders
from unlit.infra.ids import RandomIds
from unlit.infra.processes import LocalProcesses
from unlit.infra.sql.client import SqliteClient
from unlit.kernel.stop import StopSignal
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
from unlit.modules.runs.adapters.grafo_graph_runner import GrafoGraphRunner
from unlit.modules.runs.adapters.profile_run_settings import ProfileRunSettings
from unlit.modules.runs.application.controller import RunsController
from unlit.modules.runs.application.services.base_branch_service import BaseBranchService
from unlit.modules.runs.application.services.base_only_lane_service import BaseOnlyLaneService
from unlit.modules.runs.application.services.bases_service import BasesService
from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService
from unlit.modules.runs.application.services.board_run_service import BoardRunService
from unlit.modules.runs.application.services.card_branch_service import CardBranchService
from unlit.modules.runs.application.services.card_preflight_service import CardPreflightService
from unlit.modules.runs.application.services.card_run_service import CardRunService
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.application.services.control_service import ControlService as RunsControlService
from unlit.modules.runs.application.services.detach_board_service import DetachBoardService
from unlit.modules.runs.application.services.detach_run_service import DetachRunService
from unlit.modules.runs.application.services.dry_run_service import DryRunService
from unlit.modules.runs.application.services.hand_off_service import HandOffService
from unlit.modules.runs.application.services.integration_service import IntegrationService
from unlit.modules.runs.application.services.lane_service import LaneService
from unlit.modules.runs.application.services.milestone_engine_service import MilestoneEngineService
from unlit.modules.runs.application.services.milestone_preflight_service import MilestonePreflightService
from unlit.modules.runs.application.services.milestone_resume_service import MilestoneResumeService
from unlit.modules.runs.application.services.milestone_run_service import MilestoneRunService
from unlit.modules.runs.application.services.plan_record_service import PlanRecordService
from unlit.modules.runs.application.services.repository_upkeep_service import RepositoryUpkeepService
from unlit.modules.runs.application.services.reset_service import ResetService
from unlit.modules.runs.application.services.resume_service import ResumeService
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.application.services.run_flags_service import RunFlagsService
from unlit.modules.runs.application.services.run_settings_service import RunSettingsService
from unlit.modules.runs.application.services.shape_check_service import ShapeCheckService
from unlit.modules.runs.application.services.story_census_service import StoryCensusService
from unlit.modules.runs.application.services.story_preflight_service import StoryPreflightService
from unlit.modules.runs.application.services.story_recorder_service import StoryRecorderService
from unlit.modules.runs.application.services.story_run_service import StoryRunService
from unlit.modules.runs.application.services.subtask_drive_service import SubtaskDriveService
from unlit.modules.runs.application.services.supervise_service import SuperviseService
from unlit.modules.runs.application.services.task_resume_service import TaskResumeService
from unlit.modules.runs.contract import Run
from unlit.modules.runs.domain.settings import AgentPhases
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
from unlit.modules.workflow.adapters.disk_files import DiskFiles
from unlit.modules.workflow.adapters.git_cli import GitCli
from unlit.modules.workflow.adapters.harness_launcher import HarnessLauncher
from unlit.modules.workflow.adapters.harness_repository_lock import HarnessRepositoryLock
from unlit.modules.workflow.adapters.local_dispatch_files import LocalDispatchFiles
from unlit.modules.workflow.adapters.local_repo_doc_reader import LocalRepoDocReader
from unlit.modules.workflow.adapters.local_suite_logs import LocalSuiteLogs
from unlit.modules.workflow.adapters.packaged_role_files import PackagedRoleFiles
from unlit.modules.workflow.adapters.pygents_engine import PygentsEngine
from unlit.modules.workflow.adapters.runstore_journal import RunstoreJournal
from unlit.modules.workflow.adapters.runstore_recorded_runs import RunstoreRecordedRuns
from unlit.modules.workflow.adapters.subprocess_command_runner import SubprocessCommandRunner
from unlit.modules.workflow.adapters.system_sleeper import SystemSleeper
from unlit.modules.workflow.adapters.temp_scratch import TempScratch
from unlit.modules.workflow.adapters.thread_bridge import ThreadBridge
from unlit.modules.workflow.application.controller import WorkflowController
from unlit.modules.workflow.application.services.agent_runner import AgentRunnerService
from unlit.modules.workflow.application.services.attempt_service import AttemptService
from unlit.modules.workflow.application.services.check_service import CheckService
from unlit.modules.workflow.application.services.checkpoint_service import CheckpointService
from unlit.modules.workflow.application.services.declared_workflows_service import DeclaredWorkflowsService
from unlit.modules.workflow.application.services.docs_backfill_service import DocsBackfillService
from unlit.modules.workflow.application.services.docs_commit_service import DocsCommitService
from unlit.modules.workflow.application.services.gate_evaluation import GateEvaluationService
from unlit.modules.workflow.application.services.integrate_service import IntegrateService
from unlit.modules.workflow.application.services.merge_gate_service import MergeGateService
from unlit.modules.workflow.application.services.plan_check_service import PlanCheckService
from unlit.modules.workflow.application.services.repository_git_service import RepositoryGitService
from unlit.modules.workflow.application.services.rollup import RollupService
from unlit.modules.workflow.application.services.stale_base_service import StaleBaseService
from unlit.modules.workflow.application.services.step_runner import StepRunnerService
from unlit.modules.workflow.application.services.suite_verdict_service import SuiteVerdictService
from unlit.modules.workflow.application.services.verify import VerifyService
from unlit.modules.workflow.application.services.walk_service import WalkService
from unlit.modules.workflow.application.services.worktree_service import WorktreeService
from unlit.modules.workflow.contract import DescribeWorkflows
from unlit.modules.workflow.domain.dispatch import RunnerSettings
from unlit.modules.workflow.domain.step_run import RunPlace, StepSettings

STDOUT = 1
"""The descriptor a followed stream is printed to."""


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
    workflow: WorkflowController
    runs: RunsController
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
    workflow = _workflow(files=files, clock=clock, harness=harness, runstore=runstore, board=workflow_board)
    runs = _runs(
        settings=settings, clock=clock, runstore=runstore, harness=harness, workflow=workflow, board=workflow_board,
        profile=profile,
    )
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
        workflow=workflow,
        runs=runs,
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
        polls=SleepingPolls(output=STDOUT),
    )
    watch_service = WatchService(
        reader=watch_reader,
        folders=folders,
        polls=SleepingPolls(output=STDOUT),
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
    temps = HeldFolders(data_dir / "tmp", FlockFiles())
    process_launcher = LocalProcessLauncher(launchers, child_processes, temps, os.environ)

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


def _workflow(
    *, files: LocalFiles, clock: SystemClock, harness: HarnessController, runstore: RunstoreController, board: BoardModuleBoard
) -> WorkflowController:
    git = GitCli()
    disk = DiskFiles(files)
    lock = HarnessRepositoryLock(harness)
    journal = RunstoreJournal(runstore)
    recorded = RunstoreRecordedRuns(runstore)
    roles = PackagedRoleFiles(files)
    attempts = AttemptService(LocalDispatchFiles(files))
    gates = GateEvaluationService()
    launcher = HarnessLauncher(harness)
    sleeper = SystemSleeper()
    runner = SubprocessCommandRunner(ChildProcesses(), dict(os.environ), files)
    logs = LocalSuiteLogs(files)
    verify = VerifyService(runner, logs)
    checks = CheckService(runner, logs, disk, git)
    worktree = WorktreeService(git, disk, lock, StaleBaseService(git, lock))
    merge_gate = MergeGateService(git, disk)
    rollup = RollupService(board)
    declared = DeclaredWorkflowsService(
        worktree,
        PlanCheckService(disk),
        DocsCommitService(git, disk, DocsBackfillService(git, TempScratch(), clock)),
        rollup,
        verify,
        merge_gate,
        checks,
        roles,
    )

    def agent_runner(settings: RunnerSettings, stop: StopSignal) -> AgentRunnerService:
        return AgentRunnerService(
            roles=roles, launcher=launcher, journal=journal, attempts=attempts, gates=gates, clock=clock,
            settings=settings, sleeper=sleeper, stop=stop, recorded=recorded, cancelled=ThreadBridge.cancelled,
        )

    def checkpoints(run: RunPlace) -> CheckpointService:
        return CheckpointService(journal=journal, attempts=attempts, wall_clock=clock, run=run, recorded=recorded)

    def steps(settings: StepSettings) -> StepRunnerService:
        return StepRunnerService(
            journal=journal, attempts=attempts, gates=gates, clock=clock, settings=settings, cancelled=ThreadBridge.cancelled,
        )

    walk = WalkService(
        engine=PygentsEngine(),
        workflows=declared,
        worktree=worktree,
        files=disk,
        repo_docs=LocalRepoDocReader(files),
        agent_runner=agent_runner,
        checkpoints=checkpoints,
        steps=steps,
        clock=clock,
    )
    return WorkflowController(
        walk,
        worktree=worktree,
        integrate=IntegrateService(git, worktree),
        merge_gate=merge_gate,
        repository=RepositoryGitService(git, lock),
        suite=SuiteVerdictService(verify),
        checks=checks,
        rollup=rollup,
        workflows=declared,
    )


def _runs(
    *,
    settings: Settings,
    clock: SystemClock,
    runstore: RunstoreController,
    harness: HarnessController,
    workflow: WorkflowController,
    board: BoardModuleBoard,
    profile: ProfileController,
) -> RunsController:
    layout = StoreLayout(settings.data_dir)
    records = RunstoreRunRecords(runstore)
    outbox = RunstoreOutboxRecords(runstore)
    board_port = BoardModuleRunsBoard(board)
    steps = WorkflowControllerSteps(workflow)
    detacher = HarnessRunDetacher(harness)
    isolation = HarnessIsolationProbe(harness)
    graph = GrafoGraphRunner()
    described = {each.name: each for each in workflow.describe_workflows(DescribeWorkflows()).workflows}
    phases = AgentPhases(
        task=described["task"].agent_phases,
        milestone=tuple(dict.fromkeys((*described["task"].agent_phases, *described["integrate"].agent_phases))),
    )

    def digests(cap: int | None) -> dict[str, str]:
        return {each.name: each.digest for each in workflow.describe_workflows(DescribeWorkflows(cap)).workflows}

    def task_digest(cap: int | None) -> str:
        return digests(cap)["task"]

    def walker(run: Run) -> WorkflowSubtaskWalker:
        return WorkflowSubtaskWalker(workflow, run, layout.run_path(run.id))

    def drivers(run: Run) -> SubtaskDriveService:
        return SubtaskDriveService(walker(run))

    comments = CommentOutboxService(outbox, board_port, clock)
    posters = partial(RunCommentService, comments, clock)

    def supervisors(run: Run, poster: RunCommentService) -> SuperviseService:
        bases = BasesService(steps, walker(run), records)
        lane = LaneService(
            records, board_port, bases, BaseOnlyLaneService(bases, records, poster), drivers(run), StoryRecorderService,
            poster,
        )
        return SuperviseService(graph, lane)

    def integrations(run: Run) -> IntegrationService:
        return IntegrationService(steps, walker(run), records)

    upkeep = RepositoryUpkeepService(steps)
    census = StoryCensusService(steps)
    milestone_resume = MilestoneResumeService(records)
    engine = MilestoneEngineService(
        records, PlanRecordService(records), upkeep, milestone_resume, comments, posters, supervisors, integrations,
        clock, steps.workflow_digests,
    )
    story_preflights = StoryPreflightService(records, board_port, clock, upkeep, census)
    milestone_preflights = MilestonePreflightService(records, board_port, clock, milestone_resume, upkeep, census)
    board_preflights = BoardPreflightService(records, board_port, steps, clock)
    card_preflights = CardPreflightService(records, board_port, clock, CardBranchService(steps))
    milestones = MilestoneRunService(milestone_preflights, engine)
    cards = CardRunService(card_preflights, records, drivers, comments, clock)
    board_runs = BoardRunService(board_preflights, milestones.run_async, graph)
    task_resumes = TaskResumeService(records, board_port, drivers, comments, clock, task_digest)

    return RunsController(
        cards,
        StoryRunService(story_preflights, engine),
        milestones,
        board_runs,
        DetachRunService(
            cards, card_preflights, story_preflights, milestone_preflights, engine, records, detacher,
            HandOffService(records, detacher),
        ),
        DetachBoardService(board_preflights, board_runs, detacher, clock),
        DryRunService(board_port, census, board_preflights),
        control=RunsControlService(records),
        reset=ResetService(records, clock),
        resume=ResumeService(records, clock, isolation, task_resumes, milestones, phases=phases),
        flags=RunFlagsService(
            records, RunSettingsService(ProfileRunSettings(profile)), phases, isolation=isolation,
            base=BaseBranchService(steps), workflows=steps,
        ),
        check=ShapeCheckService(records, board_port),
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
    run_commands.register(cli)
    resume_commands.register(cli)
    pause_commands.register(cli)
    cancel_commands.register(cli)
    reset_commands.register(cli)
    check_commands.register(cli)
    events_commands.register(cli)
    logs_commands.register(cli)
    watch_commands.register(cli)
    backup_commands.register(cli)

    return cli
