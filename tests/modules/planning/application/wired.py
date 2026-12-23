"""The planning use cases over the real program, with the test's proposal files on disk in the sandbox."""
import os
from collections.abc import Mapping
from pathlib import Path

from tests.fakes.edges import REPO, SANDBOX, wired_app
from unlit.modules.planning.application.controller import PlanningController


def controller(files: Mapping[Path, str] | None = None) -> PlanningController:
    """The planning controller of `wired_app()`, after `REPO` is made and each text of `files` is written as its UTF-8
    bytes with its parent folders. A path not under `SANDBOX` raises `ValueError` before that path is written."""
    REPO.mkdir(parents=True, exist_ok=True)
    for path, text in (files or {}).items():
        _write(path, text)
    return wired_app().planning


def _write(path: Path, text: str) -> None:
    if not path.is_absolute() or not Path(os.path.normpath(path)).is_relative_to(SANDBOX):
        raise ValueError(f"controller() writes only under the sandbox, not {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))
