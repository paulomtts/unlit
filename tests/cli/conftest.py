from functools import partial

import pytest
from typer import Typer
from typer.testing import CliRunner

from unlit.cli import root
from unlit.cli.commands import profile as profile_commands
from unlit.modules.profile.application.controller import ProfileController


class _Obj:
    def __init__(self, version: str, profile: ProfileController | None) -> None:
        self.version = version
        self.profile = profile


@pytest.fixture
def client():
    def build(profile: ProfileController | None = None, version: str = "0.0.0"):
        cli = Typer()
        cli.callback()(root.root)
        cli.add_typer(profile_commands.app, name="profile")
        return partial(CliRunner().invoke, cli, obj=_Obj(version, profile))
    return build
