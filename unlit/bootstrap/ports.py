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
from unlit.modules.profile.application.ports.profile_file import ProfileFile
from unlit.modules.projects.application.ports.data_folder import DataFolder
from unlit.modules.projects.application.ports.document_backups import DocumentBackups
from unlit.modules.projects.application.ports.project_repo import ProjectRepo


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
class Ports:
    """The adapters `build_app` built, by module; what a reader gets here is what the program runs on."""

    profile: ProfilePorts
    projects: ProjectsPorts
    board: BoardPorts
