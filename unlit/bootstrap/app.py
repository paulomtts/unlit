import importlib.metadata
from dataclasses import dataclass

from typer import Typer

from unlit.bootstrap.migrations import MIGRATIONS
from unlit.bootstrap.settings import Settings
from unlit.cli import root
from unlit.cli.commands import profile as profile_commands
from unlit.cli.commands import projects as projects_commands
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
    settings: Settings


def build_app(settings: Settings) -> App:
    files = LocalFiles()
    profile = ProfileController(ProfileService(TomlProfileFile(files)))
    store = SqliteClient(settings.data_dir / "unlit.db", MIGRATIONS)
    backups = LocalDocumentBackups(files, settings.data_dir / "docs")
    folder = LocalDataFolder(store, files, settings.data_dir)
    projects = ProjectsController(ProjectService(DbProjectRepo(store), SystemClock(), RandomIds(), backups, folder))
    cli = Typer()
    cli.callback()(root.root)
    cli.add_typer(profile_commands.app, name="profile")
    projects_commands.register(cli)
    return App(cli=cli, version=importlib.metadata.version("unlit"), profile=profile, projects=projects, settings=settings)
