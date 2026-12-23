"""The planning use cases over the real program, with the test's proposal files on disk in the sandbox."""
import contextlib
import json
import os
from collections.abc import Mapping, Sequence
from pathlib import Path

from typer.testing import CliRunner

from tests.fakes.edges import REPO, SANDBOX, fake_edges, wired_app
from tests.fakes.fake_id_source import FakeIdSource
from unlit.bootstrap.app import App
from unlit.modules.planning.application.controller import PlanningController
from unlit.modules.planning.application.logic.card_text import card_text
from unlit.modules.planning.domain.proposal import Proposal


def controller(files: Mapping[Path, str] | None = None) -> PlanningController:
    """The planning controller of `wired_app()`, after `REPO` is made and each text of `files` is written as its UTF-8
    bytes with its parent folders. A path not under `SANDBOX` raises `ValueError` before that path is written."""
    REPO.mkdir(parents=True, exist_ok=True)
    for path, text in (files or {}).items():
        _write(path, text)
    return wired_app().planning


def board(*commands: Sequence[str], at: Path = REPO, ids: FakeIdSource | None = None) -> tuple[object, ...]:
    """`at` made and registered with `unlit init`, then each of `commands` run there in order, all on one
    `wired_app()` whose random ids come from `ids` (a new counting `FakeIdSource()` when none is given); answers the
    `data` of each command's answer, in order. A command that exits non-zero raises `AssertionError` naming it and
    its output."""
    at.mkdir(parents=True, exist_ok=True)
    app = wired_app(fake_edges(ids=ids or FakeIdSource()))
    with contextlib.chdir(at):
        _invoked(app, ("init",))
        return tuple(json.loads(_invoked(app, command))["data"] for command in commands)


def planted(plan: Proposal) -> dict[str, str]:
    """`REPO` made and registered with `unlit init`, then each card of `plan` added there in file order, all on one
    `wired_app()`: its title, its `card_text` as description, below the card its parent names and blocked by none;
    answers the board id of each card by its key. A command that exits non-zero raises `AssertionError`."""
    board()
    app = wired_app()
    ids: dict[str, str] = {}
    with contextlib.chdir(REPO):
        for card in plan.cards:
            parent = () if card.parent is None else ("--parent", ids[card.parent])
            added = _invoked(app, ("add", "--title", card.title, "--description", card_text(plan, card), *parent))
            ids[card.key] = json.loads(added)["data"]["id"]
    return ids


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
