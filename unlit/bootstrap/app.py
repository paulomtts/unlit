import importlib.metadata
from dataclasses import dataclass

from typer import Typer

from unlit.bootstrap.migrations import MIGRATIONS
from unlit.bootstrap.settings import Settings
from unlit.cli import root
from unlit.cli.commands import board as board_commands
from unlit.cli.commands import comments as comments_commands
from unlit.cli.commands import documents as documents_commands
from unlit.cli.commands import issues as issues_commands
from unlit.cli.commands import profile as profile_commands
from unlit.cli.commands import projects as projects_commands
from unlit.cli.commands import prompt as prompt_commands
from unlit.cli.commands import refs as refs_commands
from unlit.cli.commands import snapshot as snapshot_commands
from unlit.cli.commands import tags as tags_commands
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
from unlit.modules.profile.adapters.toml_profile_file import TomlProfileFile
from unlit.modules.profile.application.controller import ProfileController
from unlit.modules.profile.application.services.profile_service import ProfileService
from unlit.modules.projects.adapters.db_project_repo import DbProjectRepo
from unlit.modules.projects.adapters.local_data_folder import LocalDataFolder
from unlit.modules.projects.adapters.local_document_backups import LocalDocumentBackups
from unlit.modules.projects.application.controller import ProjectsController
from unlit.modules.projects.application.services.project_service import ProjectService
from unlit.platform.clock import SystemClock
from unlit.platform.files import LocalFiles
from unlit.platform.ids import RandomIds
from unlit.platform.sql.client import SqliteClient


@dataclass
class App:
    cli: Typer
    version: str
    profile: ProfileController
    projects: ProjectsController
    board: BoardController
    settings: Settings
    store: SqliteClient


def build_app(settings: Settings) -> App:
    files = LocalFiles()
    profile = ProfileController(ProfileService(TomlProfileFile(files)))
    store = SqliteClient(settings.data_dir / "unlit.db", MIGRATIONS)
    backups = LocalDocumentBackups(files, settings.data_dir / "docs")
    folder = LocalDataFolder(store, files, settings.data_dir)
    projects = ProjectsController(ProjectService(DbProjectRepo(store), SystemClock(), RandomIds(), backups, folder))
    cards = DbCardRepo(store)
    current = ProjectsCurrentProject(projects)
    comments = DbCommentRepo(store)
    refs = DbRefRepo(store)
    filed, papers = DbIssueRepo(store), DbDocumentRepo(store)
    kept = BoardDocumentBackups(files, settings.data_dir / "docs")
    links = LinkService(cards, filed, comments, papers, kept, refs)
    issues = IssueService(filed, cards, current, SystemClock(), RandomIds(), comments, refs, links)
    notes = CommentService(comments, cards, current, SystemClock(), RandomIds(), settings.author, links)
    labels = DbTagRepo(store)
    documents = DocumentService(papers, LocalSourceFiles(files), kept, current, SystemClock(), RandomIds(), cards, labels, refs, links)
    service = CardService(cards, current, SystemClock(), RandomIds(), issues, comments, documents, refs, links)
    snapshots = SnapshotService(current, cards, filed, comments, labels, refs, documents)
    imports = ImportService(LocalSnapshotFile(files), current, cards, filed, papers, comments, kept, DbBoardLoader(store), RandomIds(),
                            SystemClock(), LocalSourceFiles(files), links)
    board = BoardController(service, issues, notes, documents, TagService(labels, cards, current), RefService(refs, cards, current),
                            snapshots, imports)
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
    return App(cli=cli, version=importlib.metadata.version("unlit"), profile=profile, projects=projects, board=board,
               settings=settings, store=store)
