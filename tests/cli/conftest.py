from functools import partial

import pytest
from typer import Typer
from typer.testing import CliRunner

from unlit.cli import root


class _Obj:
    def __init__(self, version: str) -> None:
        self.version = version


@pytest.fixture
def client():
    def build(version: str = "0.0.0"):
        cli = Typer()
        cli.callback()(root.root)
        return partial(CliRunner().invoke, cli, obj=_Obj(version))
    return build
