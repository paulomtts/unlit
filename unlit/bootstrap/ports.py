from collections.abc import Callable
from dataclasses import dataclass

from unlit.modules.board.application.ports.board_loader import BoardLoader
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.comment_repo import CommentRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.application.ports.document_backups import DocumentBackups as BoardDocumentBackups
from unlit.modules.board.application.ports.document_repo import DocumentRepo
from unlit.modules.board.application.ports.issue_repo import IssueRepo
from unlit.modules.board.application.ports.ref_repo import RefRepo
from unlit.modules.board.application.ports.snapshot_file import SnapshotFile
from unlit.modules.board.application.ports.source_files import SourceFiles
from unlit.modules.board.application.ports.tag_repo import TagRepo
from unlit.modules.harness.application.ports.detach_files import DetachFiles
from unlit.modules.harness.application.ports.log_tail import LogTail
from unlit.modules.harness.application.ports.project_locks import ProjectLocks
from unlit.modules.harness.application.ports.run_folders import RunFolders
from unlit.modules.planning.application.ports.plan_board import PlanBoard
from unlit.modules.planning.application.ports.proposal_files import ProposalFiles
from unlit.modules.profile.application.ports.profile_file import ProfileFile
from unlit.modules.projects.application.ports.data_folder import DataFolder
from unlit.modules.projects.application.ports.document_backups import DocumentBackups
from unlit.modules.projects.application.ports.project_repo import ProjectRepo
from unlit.modules.resources.application.ports.host_reader import HostReader
from unlit.modules.resources.application.ports.machine_file import MachineFile
from unlit.modules.resources.application.ports.slot_files import SlotFiles
from unlit.modules.resources.application.ports.slot_line import SlotLine
from unlit.modules.resources.application.ports.step_costs import StepCosts
from unlit.modules.runs.application.ports.graph_runner import GraphRunner
from unlit.modules.runs.application.ports.isolation_probe import IsolationProbe
from unlit.modules.runs.application.ports.milestone_statuses import MilestoneStatuses
from unlit.modules.runs.application.ports.outbox_records import OutboxRecords
from unlit.modules.runs.application.ports.run_detacher import RunDetacher
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.run_settings import RunSettings
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.ports.subtask_walker import SubtaskWalker
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.contract import Run
from unlit.modules.runstore.application.ports.attempt_files import AttemptFiles
from unlit.modules.runstore.application.ports.backups import Backups
from unlit.modules.runstore.application.ports.control_requests import ControlRequests
from unlit.modules.runstore.application.ports.events_reader import EventsReader
from unlit.modules.runstore.application.ports.logs_reader import LogsReader
from unlit.modules.runstore.application.ports.repo_folders import RepoFolders
from unlit.modules.runstore.application.ports.run_holds import RunHolds
from unlit.modules.runstore.application.ports.run_journal import RunJournal
from unlit.modules.runstore.application.ports.run_reads import RunReads
from unlit.modules.runstore.application.ports.runs_reader import RunsReader
from unlit.modules.runstore.application.ports.status_reader import StatusReader
from unlit.modules.runstore.application.ports.step_costs_reader import StepCostsReader
from unlit.modules.runstore.application.ports.store_folders import StoreFolders
from unlit.modules.runstore.application.ports.watch_reader import WatchReader
from unlit.modules.workflow.adapters.runstore_journal import RunstoreJournal
from unlit.modules.workflow.application.ports.agent_launcher import AgentLauncher
from unlit.modules.workflow.application.ports.board import BoardPort
from unlit.modules.workflow.application.ports.dispatch_files import DispatchFiles
from unlit.modules.workflow.application.ports.files import Files
from unlit.modules.workflow.application.ports.project_caps import ProjectCaps
from unlit.modules.workflow.application.ports.recorded_runs import RecordedRuns
from unlit.modules.workflow.application.ports.repo_doc_reader import RepoDocReader
from unlit.modules.workflow.application.ports.repository_lock import RepositoryLock
from unlit.modules.workflow.application.ports.role_files import RoleFiles
from unlit.modules.workflow.application.ports.scratch import Scratch
from unlit.modules.workflow.application.ports.step_slots import StepSlots
from unlit.modules.workflow.application.ports.subtask_engine import SubtaskEngine
from unlit.modules.workflow.application.ports.suite_logs import SuiteLogs


@dataclass(frozen=True)
class ProfilePorts:
    """The adapter the profile module's services run on: the very object they hold."""

    file: ProfileFile


@dataclass(frozen=True)
class PlanningPorts:
    """The adapters the planning module's services run on, one object each: the very objects they hold."""

    files: ProposalFiles
    board: PlanBoard


@dataclass(frozen=True)
class ProjectsPorts:
    """The adapters the projects module's services run on, one object each: the very objects they hold."""

    repo: ProjectRepo
    backups: DocumentBackups
    folder: DataFolder


@dataclass(frozen=True)
class ResourcesPorts:
    """The adapters the resources module's services run on, one object each: the very objects they hold."""

    reader: HostReader
    machine_file: MachineFile
    step_costs: StepCosts
    slots: SlotFiles
    line: SlotLine


@dataclass(frozen=True)
class BoardPorts:
    """The adapters the board module's services run on, one object each: the very objects they hold."""

    cards: CardRepo
    comments: CommentRepo
    refs: RefRepo
    issues: IssueRepo
    documents: DocumentRepo
    tags: TagRepo
    loader: BoardLoader
    current: CurrentProject
    backups: BoardDocumentBackups
    sources: SourceFiles
    snapshots: SnapshotFile


@dataclass(frozen=True)
class RunstorePorts:
    """The adapters the runstore module's services run on, one object each: the very objects they hold. `journal` and
    `holds` are one object."""

    status_reader: StatusReader
    runs_reader: RunsReader
    events_reader: EventsReader
    logs_reader: LogsReader
    watch_reader: WatchReader
    attempt_files: AttemptFiles
    folders: RepoFolders
    holds: RunHolds
    reads: RunReads
    backups: Backups
    control_requests: ControlRequests
    store_folders: StoreFolders
    journal: RunJournal
    step_costs_reader: StepCostsReader


@dataclass(frozen=True)
class HarnessPorts:
    """The adapters the harness module's services run on, one object each: the very objects they hold."""

    log_tail: LogTail
    run_folders: RunFolders
    detach_files: DetachFiles
    project_locks: ProjectLocks


@dataclass(frozen=True)
class WorkflowPorts:
    """The adapters the workflow module's services run on, one object each: the very objects they hold. `journal` is
    the one object that serves as the phase, step and checkpoint journal and as `Notices`; `slots` claims and releases
    a step's governor slot through the app's resources controller; `caps` answers a folder's project ceilings from its
    profile, through the app's profile controller, each folder read once for the app."""

    files: Files
    lock: RepositoryLock
    journal: RunstoreJournal
    recorded: RecordedRuns
    roles: RoleFiles
    dispatch_files: DispatchFiles
    launcher: AgentLauncher
    logs: SuiteLogs
    board: BoardPort
    repo_docs: RepoDocReader
    scratch: Scratch
    engine: SubtaskEngine
    slots: StepSlots
    caps: ProjectCaps


@dataclass(frozen=True)
class RunsPorts:
    """The adapters the runs module's services run on, one object each: the very objects they hold. `walker` makes the
    subtask walker of a run; `statuses` re-reads a milestone's card and newest run."""

    records: RunRecords
    outbox: OutboxRecords
    board: RunsBoard
    steps: WorkflowSteps
    detacher: RunDetacher
    isolation: IsolationProbe
    graph: GraphRunner
    settings: RunSettings
    walker: Callable[[Run], SubtaskWalker]
    statuses: MilestoneStatuses


@dataclass(frozen=True)
class Ports:
    """The adapters `build_app` built, by module; what a reader gets here is what the program runs on."""

    profile: ProfilePorts
    projects: ProjectsPorts
    board: BoardPorts
    runstore: RunstorePorts
    harness: HarnessPorts
    workflow: WorkflowPorts
    runs: RunsPorts
    resources: ResourcesPorts
    planning: PlanningPorts
