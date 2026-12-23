"""The planning use cases over the real program, with the test's proposal files on disk in the sandbox."""
import contextlib
import json
import os
from collections.abc import Mapping, Sequence
from pathlib import Path

from typer.testing import CliRunner

from tests.fakes.edges import REPO, SANDBOX, wired_app
from unlit.bootstrap.app import App
from unlit.modules.planning.application.controller import PlanningController


def controller(files: Mapping[Path, str] | None = None) -> PlanningController:
    """The planning controller of `wired_app()`, after `REPO` is made and each text of `files` is written as its UTF-8
    bytes with its parent folders. A path not under `SANDBOX` raises `ValueError` before that path is written."""
    REPO.mkdir(parents=True, exist_ok=True)
    for path, text in (files or {}).items():
        _write(path, text)
    return wired_app().planning


def board(*commands: Sequence[str]) -> None:
    """`REPO` made and registered with `unlit init`, then each of `commands` run there in order, all on one
    `wired_app()`; a command that exits non-zero raises `AssertionError` naming it and its output."""
    REPO.mkdir(parents=True, exist_ok=True)
    app = wired_app()
    with contextlib.chdir(REPO):
        for command in (("init",), *commands):
            _invoked(app, command)


def tree() -> list:
    """The `data` of `unlit tree` run in `REPO` on a new `wired_app()`."""
    with contextlib.chdir(REPO):
        return json.loads(_invoked(wired_app(), ("tree",)))["data"]


def _invoked(app: App, command: Sequence[str]) -> str:
    result = CliRunner().invoke(app.cli, list(command), obj=app)
    if result.exit_code != 0:
        raise AssertionError(f"unlit {' '.join(command)} exited {result.exit_code}: {result.output}")
    return result.stdout


def _write(path: Path, text: str) -> None:
    if not path.is_absolute() or not Path(os.path.normpath(path)).is_relative_to(SANDBOX):
        raise ValueError(f"controller() writes only under the sandbox, not {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))
