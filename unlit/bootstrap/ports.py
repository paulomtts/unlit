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
from unlit.modules.profile.application.ports.profile_file import ProfileFile
from unlit.modules.projects.application.ports.data_folder import DataFolder
from unlit.modules.projects.application.ports.document_backups import DocumentBackups
from unlit.modules.projects.application.ports.project_repo import ProjectRepo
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
from unlit.modules.runstore.application.ports.store_folders import StoreFolders
from unlit.modules.runstore.application.ports.watch_reader import WatchReader


@dataclass(frozen=True)
class ProfilePorts:
    """The adapter the profile module's services run on: the very object they hold."""

    file: ProfileFile


@dataclass(frozen=True)
class ProjectsPorts:
    """The adapters the projects module's services run on, one object each: the very objects they hold."""

    repo: ProjectRepo
    backups: DocumentBackups
    folder: DataFolder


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


@dataclass(frozen=True)
class HarnessPorts:
    """The adapters the harness module's services run on, one object each: the very objects they hold."""

    log_tail: LogTail
    run_folders: RunFolders
    detach_files: DetachFiles
    project_locks: ProjectLocks


@dataclass(frozen=True)
class Ports:
    """The adapters `build_app` built, by module; what a reader gets here is what the program runs on."""

    profile: ProfilePorts
    projects: ProjectsPorts
    board: BoardPorts
    runstore: RunstorePorts
    harness: HarnessPorts
