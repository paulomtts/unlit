import importlib.metadata
from dataclasses import dataclass

from typer import Typer

from unlit.cli import root
from unlit.cli.commands import profile as profile_commands
from unlit.modules.profile.adapters.toml_profile_file import TomlProfileFile
from unlit.modules.profile.application.controller import ProfileController
from unlit.modules.profile.application.services.profile_service import ProfileService
from unlit.platform.files import LocalFiles


@dataclass
class App:
    cli: Typer
    version: str
    profile: ProfileController


def build_app() -> App:
    profile = ProfileController(ProfileService(TomlProfileFile(LocalFiles())))
    root.app.add_typer(profile_commands.app, name="profile")
    return App(cli=root.app, version=importlib.metadata.version("unlit"), profile=profile)
