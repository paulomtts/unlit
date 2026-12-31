import asyncio
import importlib.metadata
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from typer import Typer

from unlit.bootstrap.edges import Edges, real_edges
from unlit.bootstrap.migrations import MIGRATIONS
from unlit.bootstrap.ports import (
    BoardPorts,
    HarnessPorts,
    PlanningPorts,
    Ports,
    ProfilePorts,
    ProjectsPorts,
    ResourcesPorts,
    RunsPorts,
    RunstorePorts,
    WorkflowPorts,
)
from unlit.bootstrap.settings import Settings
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
from unlit.cli.commands import plan as plan_commands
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
from unlit.cli.commands import workflow as workflow_commands
from unlit.infra.file_lock import FlockFiles
from unlit.infra.files import LocalFiles
from unlit.infra.sql.client import SqliteClient
from unlit.kernel.identifiers import IdSource
from unlit.kernel.stop import StopSignal
from unlit.kernel.time import Clock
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
from unlit.modules.harness.adapters.local_detach_files import LocalDetachFiles
from unlit.modules.harness.adapters.local_log_tail import LocalLogTail
from unlit.modules.harness.adapters.process_lock import ProcessLocks
from unlit.modules.harness.adapters.process_project_locks import ProcessProjectLocks
from unlit.modules.harness.adapters.runstore_run_folders import RunstoreRunFolders
from unlit.modules.harness.application.controller import HarnessController
from unlit.modules.harness.application.services.detach_service import DetachService
from unlit.modules.harness.application.services.isolation_service import IsolationService
from unlit.modules.harness.application.services.launch_service import LaunchService
from unlit.modules.harness.application.services.limit_service import LimitService
from unlit.modules.harness.application.services.lock_service import LockService
from unlit.modules.harness.application.services.reexec_neutral_service import ReexecNeutralService
from unlit.modules.planning.adapters.board_plan_board import BoardPlanBoard
from unlit.modules.planning.adapters.local_proposal_files import LocalProposalFiles
from unlit.modules.planning.application.controller import PlanningController
from unlit.modules.planning.application.services.apply_service import ApplyService
from unlit.modules.planning.application.services.check_service import CheckService as PlanningCheckService
from unlit.modules.profile.adapters.toml_profile_file import TomlProfileFile
from unlit.modules.profile.application.controller import ProfileController
from unlit.modules.profile.application.services.profile_service import ProfileService
from unlit.modules.projects.adapters.db_project_repo import DbProjectRepo
from unlit.modules.projects.adapters.local_data_folder import LocalDataFolder
from unlit.modules.projects.adapters.local_document_backups import LocalDocumentBackups
from unlit.modules.projects.application.controller import ProjectsController
from unlit.modules.projects.application.services.project_service import ProjectService
from unlit.modules.resources.adapters.flock_sample_ring import FlockSampleRing
from unlit.modules.resources.adapters.flock_slot_files import FlockSlotFiles
from unlit.modules.resources.adapters.flock_slot_line import FlockSlotLine
from unlit.modules.resources.adapters.folder_host_reader import FolderHostReader
from unlit.modules.resources.adapters.runstore_step_costs import RunstoreStepCosts
from unlit.modules.resources.adapters.toml_machine_file import TomlMachineFile
from unlit.modules.resources.application.controller import ResourcesController
from unlit.modules.resources.application.logic.ring_codec import RECORD, RING_RECORDS
from unlit.modules.resources.application.services.governor_service import GovernorService
from unlit.modules.resources.application.services.line_service import LineService
from unlit.modules.resources.application.services.machine_service import MachineService
from unlit.modules.resources.application.services.sampler_service import SamplerService
from unlit.modules.runs.adapters.board_runstore_milestone_statuses import BoardRunstoreMilestoneStatuses
from unlit.modules.runs.adapters.grafo_graph_runner import GrafoGraphRunner
from unlit.modules.runs.adapters.harness_isolation_probe import HarnessIsolationProbe
from unlit.modules.runs.adapters.harness_run_detacher import HarnessRunDetacher
from unlit.modules.runs.adapters.profile_run_settings import ProfileRunSettings
from unlit.modules.runs.adapters.runstore_outbox_records import RunstoreOutboxRecords
from unlit.modules.runs.adapters.runstore_run_records import RunstoreRunRecords
from unlit.modules.runs.adapters.workflow_controller_steps import WorkflowControllerSteps
from unlit.modules.runs.adapters.workflow_runs_board import WorkflowRunsBoard
from unlit.modules.runs.adapters.workflow_subtask_walker import WorkflowSubtaskWalker
from unlit.modules.runs.application.controller import RunsController
from unlit.modules.runs.application.services.base_branch_service import BaseBranchService
from unlit.modules.runs.application.services.base_only_lane_service import BaseOnlyLaneService
from unlit.modules.runs.application.services.bases_service import BasesService
from unlit.modules.runs.application.services.blocker_base_service import BlockerBaseService
from unlit.modules.runs.application.services.board_milestone_service import BoardMilestoneService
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
from unlit.modules.runs.application.services.left_out_service import LeftOutService
from unlit.modules.runs.application.services.live_board_service import LiveBoardService
from unlit.modules.runs.application.services.lost_branch_service import LostBranchService
from unlit.modules.runs.application.services.mark_repair_service import MarkRepairService
from unlit.modules.runs.application.services.milestone_engine_service import MilestoneEngineService
from unlit.modules.runs.application.services.milestone_preflight_service import MilestonePreflightService
from unlit.modules.runs.application.services.milestone_resume_service import MilestoneResumeService
from unlit.modules.runs.application.services.milestone_run_service import MilestoneRunService
from unlit.modules.runs.application.services.plan_record_service import PlanRecordService
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
from unlit.modules.runs.application.services.replan_service import ReplanService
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
from unlit.modules.runstore.adapters.db_step_costs_reader import DbStepCostsReader
from unlit.modules.runstore.adapters.db_watch_reader import DbWatchReader
from unlit.modules.runstore.adapters.live_control import Lease, LiveControl
from unlit.modules.runstore.adapters.local_attempt_files import LocalAttemptFiles
from unlit.modules.runstore.adapters.local_repo_folders import LocalRepoFolders
from unlit.modules.runstore.adapters.local_run_tree import LocalRunTree
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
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
from unlit.modules.runstore.application.services.step_costs_service import StepCostsService
from unlit.modules.runstore.application.services.store_folders_service import StoreFoldersService
from unlit.modules.runstore.application.services.watch_service import WatchService
from unlit.modules.runstore.domain.run_replay import RunReplay
from unlit.modules.runstore.domain.store_layout import StoreLayout
from unlit.modules.workflow.adapters.board_module_board import BoardModuleBoard
from unlit.modules.workflow.adapters.disk_files import DiskFiles
from unlit.modules.workflow.adapters.harness_launcher import HarnessLauncher
from unlit.modules.workflow.adapters.harness_repository_lock import HarnessRepositoryLock
from unlit.modules.workflow.adapters.local_dispatch_files import LocalDispatchFiles
from unlit.modules.workflow.adapters.local_repo_doc_reader import LocalRepoDocReader
from unlit.modules.workflow.adapters.local_suite_logs import LocalSuiteLogs
from unlit.modules.workflow.adapters.packaged_role_files import PackagedRoleFiles
from unlit.modules.workflow.adapters.profile_project_caps import ProfileProjectCaps
from unlit.modules.workflow.adapters.pygents_engine import PygentsEngine
from unlit.modules.workflow.adapters.resources_step_slots import ResourcesStepSlots
from unlit.modules.workflow.adapters.runstore_journal import RunstoreJournal
from unlit.modules.workflow.adapters.runstore_recorded_runs import RunstoreRecordedRuns
from unlit.modules.workflow.adapters.temp_scratch import TempScratch
from unlit.modules.workflow.adapters.thread_bridge import ThreadBridge
from unlit.modules.workflow.application.controller import WorkflowController
from unlit.modules.workflow.application.services.agent_runner import AgentRunnerService
from unlit.modules.workflow.application.services.attempt_service import AttemptService
from unlit.modules.workflow.application.services.board_service import BoardService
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
from unlit.modules.workflow.application.services.slot_wait import SlotWaitService
from unlit.modules.workflow.application.services.stale_base_service import StaleBaseService
from unlit.modules.workflow.application.services.step_runner import StepRunnerService
from unlit.modules.workflow.application.services.suite_verdict_service import SuiteVerdictService
from unlit.modules.workflow.application.services.verify import VerifyService
from unlit.modules.workflow.application.services.walk_service import WalkService
from unlit.modules.workflow.application.services.worktree_service import WorktreeService
from unlit.modules.workflow.domain.dispatch import RunnerSettings
from unlit.modules.workflow.domain.step_run import RunPlace, StepSettings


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
    resources: ResourcesController
    planning: PlanningController
    ports: Ports
    argv_warnings: tuple[str, ...] = ()

    @property
    def verify_json(self) -> str | None:
        """`UNLIT_VERIFY_JSON` as the program found it at start; `None` when it was unset."""
        return self.settings.verify_json


def build_app(settings: Settings, edges: Edges | None = None) -> App:
    """The app over `edges`, or over `real_edges(settings)` when none is given; it builds none of the edges itself."""
    if edges is None:
        edges = real_edges(settings)
    version = importlib.metadata.version("unlit")
    files = LocalFiles()
    clock = edges.clock
    ids = edges.ids
    store = SqliteClient(settings.data_dir / "unlit.db", MIGRATIONS)

    profile_ports, profile = _profile(files=files)
    projects_ports, projects = _projects(settings=settings, files=files, clock=clock, ids=ids, store=store)
    board_ports, board = _board(settings=settings, files=files, clock=clock, ids=ids, store=store, projects=projects)
    planning_ports, planning = _planning(files=files, board=board)
    runstore_ports, runstore, run_store = _runstore(settings=settings, files=files, edges=edges, version=version)
    harness_ports, harness = _harness(files=files, edges=edges, runstore=runstore, data_dir=settings.data_dir)
    workflow_board = BoardModuleBoard(board, harness, files)
    resources_ports, resources = _resources(settings=settings, files=files, runstore=runstore, clock=clock)
    workflow_ports, workflow = _workflow(
        files=files, edges=edges, harness=harness, runstore=runstore, board=workflow_board, resources=resources,
        profile=profile,
    )
    runs_ports, runs = _runs(
        settings=settings, clock=clock, runstore=runstore, harness=harness, workflow=workflow, profile=profile,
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
        resources=resources,
        planning=planning,
        ports=Ports(
            profile=profile_ports,
            projects=projects_ports,
            board=board_ports,
            runstore=runstore_ports,
            harness=harness_ports,
            workflow=workflow_ports,
            runs=runs_ports,
            resources=resources_ports,
            planning=planning_ports,
        ),
    )


def _profile(*, files: LocalFiles) -> tuple[ProfilePorts, ProfileController]:
    ports = ProfilePorts(file=TomlProfileFile(files))

    profile_service = ProfileService(ports.file)

    return ports, ProfileController(profile_service)


def _projects(
    *, settings: Settings, files: LocalFiles, clock: Clock, ids: IdSource, store: SqliteClient
) -> tuple[ProjectsPorts, ProjectsController]:
    ports = ProjectsPorts(
        repo=DbProjectRepo(store),
        backups=LocalDocumentBackups(files, settings.data_dir / "docs"),
        folder=LocalDataFolder(store, files, settings.data_dir),
    )

    project_service = ProjectService(
        repo=ports.repo,
        clock=clock,
        ids=ids,
        backups=ports.backups,
        folder=ports.folder,
    )

    return ports, ProjectsController(project_service)


def _resources(
    *, settings: Settings, files: LocalFiles, runstore: RunstoreController, clock: Clock
) -> tuple[ResourcesPorts, ResourcesController]:
    ports = ResourcesPorts(
        reader=FolderHostReader(files, settings.host_root),
        machine_file=TomlMachineFile(files, settings.config_dir),
        step_costs=RunstoreStepCosts(runstore),
        slots=FlockSlotFiles(settings.data_dir / "governor" / "slots", FlockFiles()),
        line=FlockSlotLine(settings.data_dir / "governor" / "line", FlockFiles()),
    )

    machine_service = MachineService(
        ports.reader, ports.machine_file, settings.resources, str(settings.temp_dir), ports.step_costs
    )
    ring = partial(FlockSampleRing, settings.data_dir / "governor" / "samples.ring", FlockFiles(), RING_RECORDS * RECORD.size)
    sampler = SamplerService(ring, machine_service, ports.slots, clock)
    line_service = LineService(ports.line)
    governor_service = GovernorService(
        machine_service, ports.slots, sampler, clock, governed=settings.resources, line=line_service
    )

    return ports, ResourcesController(machine_service, governor_service, line_service)


def _board(
    *, settings: Settings, files: LocalFiles, clock: Clock, ids: IdSource, store: SqliteClient, projects: ProjectsController
) -> tuple[BoardPorts, BoardController]:
    ports = BoardPorts(
        cards=DbCardRepo(store),
        comments=DbCommentRepo(store),
        refs=DbRefRepo(store),
        issues=DbIssueRepo(store),
        documents=DbDocumentRepo(store),
        tags=DbTagRepo(store),
        loader=DbBoardLoader(store),
        current=ProjectsCurrentProject(projects),
        backups=BoardDocumentBackups(files, settings.data_dir / "docs"),
        sources=LocalSourceFiles(files),
        snapshots=LocalSnapshotFile(files),
    )

    link_service = LinkService(
        cards=ports.cards,
        issues=ports.issues,
        comments=ports.comments,
        documents=ports.documents,
        backups=ports.backups,
        refs=ports.refs,
    )
    issue_service = IssueService(
        issues=ports.issues,
        cards=ports.cards,
        current=ports.current,
        clock=clock,
        ids=ids,
        comments=ports.comments,
        refs=ports.refs,
        links=link_service,
    )
    comment_service = CommentService(
        comments=ports.comments,
        cards=ports.cards,
        current=ports.current,
        clock=clock,
        ids=ids,
        author=settings.author,
        links=link_service,
    )
    document_service = DocumentService(
        documents=ports.documents,
        sources=ports.sources,
        backups=ports.backups,
        current=ports.current,
        clock=clock,
        ids=ids,
        cards=ports.cards,
        tags=ports.tags,
        refs=ports.refs,
        links=link_service,
    )
    card_service = CardService(
        repo=ports.cards,
        current=ports.current,
        clock=clock,
        ids=ids,
        issues=issue_service,
        comments=ports.comments,
        documents=document_service,
        refs=ports.refs,
        links=link_service,
    )
    snapshot_service = SnapshotService(
        current=ports.current,
        cards=ports.cards,
        issues=ports.issues,
        comments=ports.comments,
        tags=ports.tags,
        refs=ports.refs,
        documents=document_service,
    )
    import_service = ImportService(
        files=ports.snapshots,
        current=ports.current,
        cards=ports.cards,
        issues=ports.issues,
        documents=ports.documents,
        comments=ports.comments,
        backups=ports.backups,
        loader=ports.loader,
        ids=ids,
        clock=clock,
        sources=ports.sources,
        links=link_service,
    )
    tag_service = TagService(tags=ports.tags, cards=ports.cards, current=ports.current)
    ref_service = RefService(refs=ports.refs, cards=ports.cards, current=ports.current)

    return ports, BoardController(
        service=card_service,
        issues=issue_service,
        comments=comment_service,
        documents=document_service,
        tags=tag_service,
        refs=ref_service,
        snapshots=snapshot_service,
        imports=import_service,
    )


def _planning(*, files: LocalFiles, board: BoardController) -> tuple[PlanningPorts, PlanningController]:
    ports = PlanningPorts(files=LocalProposalFiles(files), board=BoardPlanBoard(board))

    checks = PlanningCheckService(ports.files)
    applies = ApplyService(checks, ports.board)

    return ports, PlanningController(checks, applies)


def _runstore(
    *, settings: Settings, files: LocalFiles, edges: Edges, version: str
) -> tuple[RunstorePorts, RunstoreController, SqliteClient]:
    clock = edges.clock
    ids = edges.ids
    layout = StoreLayout(settings.data_dir)
    db_path = layout.db_path
    run_store = SqliteClient(db_path, ())
    database = RunsDatabase(db_path, ids)
    queries = RunQueries(run_store)
    events = DbEvents(run_store)
    leases = DbLeases(run_store)
    projects = DbProjects(run_store, files)
    processes = edges.processes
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
        retry=BusyRetry(sleep=edges.sleeper.sleep),
        lease=Lease,
        control=LiveControl,
        journal=StoreRunJournal,
    )
    ports = RunstorePorts(
        status_reader=DbStatusReader(
            database=database,
            queries=queries,
            events=events,
            leases=leases,
            projects=projects,
            replay=RunReplay(),
        ),
        runs_reader=DbRunsReader(
            database=database,
            queries=queries,
            events=events,
            leases=leases,
            projects=projects,
        ),
        events_reader=DbEventsReader(
            database=database,
            queries=queries,
            events=events,
            projects=projects,
        ),
        logs_reader=DbLogsReader(
            database=database,
            queries=queries,
            projects=projects,
        ),
        watch_reader=DbWatchReader(
            database=database,
            queries=queries,
            events=events,
            projects=projects,
        ),
        attempt_files=LocalAttemptFiles(tree=LocalRunTree(layout, files), layout=layout),
        folders=LocalRepoFolders(files),
        holds=holds,
        reads=DbRunReads(
            database=database,
            projects=projects,
            leases=leases,
            events=events,
            checkpoints=DbCheckpoints(run_store),
            outbox=DbOutbox(run_store),
            queries=queries,
            replay=RunReplay(),
        ),
        backups=SqliteBackups(database=database, layout=layout, tree=LocalRunTree(layout, files), files=files),
        control_requests=DbControlRequests(
            client=run_store, database=database, projects=projects, queries=queries, leases=leases, events=events
        ),
        store_folders=LocalRunTree(layout, files),
        journal=holds,
        step_costs_reader=DbStepCostsReader(database=database),
    )

    status_service = StatusService(
        reader=ports.status_reader,
        folders=ports.folders,
        clock=clock,
        processes=processes,
    )
    runs_service = RunsService(
        reader=ports.runs_reader,
        folders=ports.folders,
        clock=clock,
        processes=processes,
    )
    events_service = EventsService(
        reader=ports.events_reader,
        folders=ports.folders,
    )

    logs_service = LogsService(
        reader=ports.logs_reader,
        files=ports.attempt_files,
        folders=ports.folders,
        polls=edges.logs_polls,
    )
    watch_service = WatchService(
        reader=ports.watch_reader,
        folders=ports.folders,
        polls=edges.watch_polls,
        version=version,
        runs_dir=layout.runs_path,
    )
    backup_service = BackupService(
        backups=ports.backups,
        clock=clock,
    )
    store_folders_service = StoreFoldersService(layout, ports.store_folders)
    control_service = ControlService(
        reader=ports.control_requests,
        folders=ports.folders,
        clock=clock,
        processes=processes,
    )

    return (
        ports,
        RunstoreController(
            status=status_service,
            runs=runs_service,
            events=events_service,
            logs=logs_service,
            watch=watch_service,
            backup=backup_service,
            folders=store_folders_service,
            journal=JournalService(ports.journal),
            control=control_service,
            holds=HoldService(ports.holds, ports.folders),
            reads=RecordReadService(reader=ports.reads, folders=ports.folders, clock=clock, processes=processes),
            step_costs=StepCostsService(ports.step_costs_reader),
        ),
        run_store,
    )


def _harness(
    *, files: LocalFiles, edges: Edges, runstore: RunstoreController, data_dir: Path
) -> tuple[HarnessPorts, HarnessController]:
    clock = edges.clock
    ports = HarnessPorts(
        log_tail=LocalLogTail(files),
        run_folders=RunstoreRunFolders(runstore),
        detach_files=LocalDetachFiles(),
        project_locks=ProcessProjectLocks(ProcessLocks(data_dir)),
    )

    limit_service = LimitService(ports.log_tail, clock)
    reexec_neutral_service = ReexecNeutralService(edges.reexec)
    detach_service = DetachService(folders=ports.run_folders, files=ports.detach_files, detacher=edges.detacher)
    isolation_service = IsolationService(edges.probes)
    lock_service = LockService(ports.project_locks)
    launch_service = LaunchService(edges.launcher, isolation_service, limit_service)

    return ports, HarnessController(
        limits=limit_service,
        reexec_neutral=reexec_neutral_service,
        detach=detach_service,
        isolation=isolation_service,
        locks=lock_service,
        launch=launch_service,
    )


def _workflow(
    *,
    files: LocalFiles,
    edges: Edges,
    harness: HarnessController,
    runstore: RunstoreController,
    board: BoardModuleBoard,
    resources: ResourcesController,
    profile: ProfileController,
) -> tuple[WorkflowPorts, WorkflowController]:
    clock = edges.clock
    git = edges.git
    ports = WorkflowPorts(
        files=DiskFiles(files),
        lock=HarnessRepositoryLock(harness),
        journal=RunstoreJournal(runstore),
        recorded=RunstoreRecordedRuns(runstore),
        roles=PackagedRoleFiles(files),
        dispatch_files=LocalDispatchFiles(files),
        launcher=HarnessLauncher(harness),
        logs=LocalSuiteLogs(files),
        board=board,
        repo_docs=LocalRepoDocReader(files),
        scratch=TempScratch(),
        engine=PygentsEngine(),
        slots=ResourcesStepSlots(resources),
        caps=ProfileProjectCaps(profile),
    )

    attempts = AttemptService(ports.dispatch_files)
    gates = GateEvaluationService()
    sleeper = edges.sleeper
    slot_wait = SlotWaitService(ports.slots, ports.journal, sleeper)
    runner = edges.commands
    verify = VerifyService(runner, ports.logs, ports.journal)
    checks = CheckService(runner, ports.logs, ports.files, git)
    worktree = WorktreeService(git, ports.files, ports.lock, StaleBaseService(git, ports.lock))
    merge_gate = MergeGateService(git, ports.files)
    rollup = RollupService(ports.board)
    declared = DeclaredWorkflowsService(
        worktree,
        PlanCheckService(ports.files, git),
        DocsCommitService(git, ports.files, DocsBackfillService(git, ports.scratch, clock)),
        rollup,
        verify,
        merge_gate,
        checks,
        ports.roles,
    )

    def agent_runner(settings: RunnerSettings, stop: StopSignal) -> AgentRunnerService:
        return AgentRunnerService(
            roles=ports.roles, launcher=ports.launcher, journal=ports.journal, attempts=attempts, gates=gates, clock=clock,
            settings=settings, sleeper=sleeper, stop=stop, recorded=ports.recorded, notices=ports.journal,
            slots=slot_wait, files=ports.files, git=git, cancelled=ThreadBridge.cancelled,
        )

    def checkpoints(run: RunPlace) -> CheckpointService:
        return CheckpointService(journal=ports.journal, attempts=attempts, wall_clock=clock, run=run, recorded=ports.recorded)

    def steps(settings: StepSettings, stop: StopSignal | None) -> StepRunnerService:
        return StepRunnerService(
            journal=ports.journal, attempts=attempts, gates=gates, clock=clock, settings=settings,
            slots=slot_wait, cancelled=ThreadBridge.cancelled, stop=stop,
        )

    walk = WalkService(
        engine=ports.engine,
        workflows=declared,
        worktree=worktree,
        files=ports.files,
        repo_docs=ports.repo_docs,
        agent_runner=agent_runner,
        checkpoints=checkpoints,
        steps=steps,
        clock=clock,
        project_caps=ports.caps,
    )
    return ports, WorkflowController(
        walk,
        worktree=worktree,
        integrate=IntegrateService(git, worktree),
        merge_gate=merge_gate,
        repository=RepositoryGitService(git, ports.lock),
        suite=SuiteVerdictService(verify, slot_wait, ports.caps),
        checks=checks,
        rollup=rollup,
        workflows=declared,
        board=BoardService(ports.board),
    )


def _runs(
    *,
    settings: Settings,
    clock: Clock,
    runstore: RunstoreController,
    harness: HarnessController,
    workflow: WorkflowController,
    profile: ProfileController,
) -> tuple[RunsPorts, RunsController]:
    layout = StoreLayout(settings.data_dir)

    def walker(run: Run) -> WorkflowSubtaskWalker:
        return WorkflowSubtaskWalker(workflow, run, layout.run_path(run.id))

    ports = RunsPorts(
        records=RunstoreRunRecords(runstore),
        outbox=RunstoreOutboxRecords(runstore),
        board=WorkflowRunsBoard(workflow),
        steps=WorkflowControllerSteps(workflow),
        detacher=HarnessRunDetacher(harness),
        isolation=HarnessIsolationProbe(harness),
        graph=GrafoGraphRunner(),
        settings=ProfileRunSettings(profile),
        walker=walker,
        statuses=BoardRunstoreMilestoneStatuses(workflow, runstore),
    )

    def drivers(run: Run) -> SubtaskDriveService:
        return SubtaskDriveService(ports.walker(run))

    comments = CommentOutboxService(ports.outbox, ports.board, clock)
    posters = partial(RunCommentService, comments, clock)

    def left_out(run: Run) -> LeftOutService:
        return LeftOutService(ports.steps, ports.records, ports.board, run.id, run.milestone_id, ports.statuses)

    def supervisors(run: Run, poster: RunCommentService) -> SuperviseService:
        bases = BasesService(ports.steps, ports.walker(run), ports.records, left_out(run))
        lane = LaneService(
            ports.records, ports.board, bases, BaseOnlyLaneService(bases, ports.records, poster), drivers(run),
            StoryRecorderService, poster, MarkRepairService(ports.records, ports.board, ports.steps),
            LostBranchService(ports.steps, ports.board, run.id, run.milestone_id),
        )
        return SuperviseService(ports.graph, lane)

    def integrations(run: Run) -> IntegrationService:
        return IntegrationService(
            ports.steps, ports.walker(run), ports.records, left_out(run),
            LostBranchService(ports.steps, ports.board, run.id, run.milestone_id),
        )

    upkeep = RepositoryUpkeepService(ports.steps)
    census = StoryCensusService(ports.steps)
    milestone_resume = MilestoneResumeService(ports.records)
    milestone_preflights = MilestonePreflightService(ports.records, ports.board, clock, milestone_resume, upkeep, census)
    engine = MilestoneEngineService(
        ports.records, PlanRecordService(ports.records), upkeep,
        MarkRepairService(ports.records, ports.board, ports.steps), milestone_resume, comments, posters, supervisors,
        integrations, clock, ports.steps.workflow_digests,
        ReplanService(milestone_preflights, ports.board, ports.records, asyncio.sleep, PlanWatchService, clock),
    )
    story_preflights = StoryPreflightService(ports.records, ports.board, clock, upkeep, census)
    board_preflights = BoardPreflightService(
        ports.records, ports.board, ports.steps, clock, ports.statuses,
        BlockerBaseService(ports.steps, ports.records, ports.statuses),
    )
    card_preflights = CardPreflightService(ports.records, ports.board, clock, CardBranchService(ports.steps))
    milestones = MilestoneRunService(milestone_preflights, engine)
    cards = CardRunService(card_preflights, ports.records, drivers, comments, clock)
    board_milestones = BoardMilestoneService(milestones.run_async, ports.statuses, asyncio.sleep)
    board_runs = BoardRunService(
        board_preflights, board_milestones, ports.graph, asyncio.sleep,
        LiveBoardService(board_preflights, board_milestones, ports.board, asyncio.sleep),
    )
    task_resumes = TaskResumeService(ports.records, ports.board, drivers, comments, clock, ports.steps.workflow_digests)
    detached = DetachRunService(
        cards, card_preflights, story_preflights, milestone_preflights, engine, ports.records, ports.detacher,
        HandOffService(ports.records, ports.detacher), task_resumes,
    )

    return ports, RunsController(
        cards,
        StoryRunService(story_preflights, engine),
        milestones,
        board_runs,
        detached,
        DetachBoardService(board_preflights, board_runs, ports.detacher, clock),
        DryRunService(ports.board, census, board_preflights),
        control=RunsControlService(ports.records),
        reset=ResetService(ports.records, clock),
        resume=ResumeService(
            ports.records, clock, ports.isolation, task_resumes, milestones, steps=ports.steps, detached=detached,
        ),
        flags=RunFlagsService(
            ports.records, RunSettingsService(ports.settings), isolation=ports.isolation,
            base=BaseBranchService(ports.steps), workflows=ports.steps,
        ),
        check=ShapeCheckService(ports.records, ports.board),
    )


def _cli() -> Typer:
    cli = Typer(name="unlit")

    root.register(cli)
    cli.add_typer(profile_commands.app, name="profile")
    cli.add_typer(workflow_commands.app, name="workflow")
    cli.add_typer(plan_commands.app, name="plan")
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
