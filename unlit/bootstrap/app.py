import importlib.metadata
from dataclasses import dataclass

from typer import Typer

from unlit.cli import root


@dataclass
class App:
    cli: Typer
    version: str


def build_app() -> App:
    return App(cli=root.app, version=importlib.metadata.version("unlit"))
