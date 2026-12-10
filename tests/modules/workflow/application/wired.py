"""The real workflow controller, built by `bootstrap/` over the edge fakes, from a starting state given as keywords."""
import json
import os
from collections.abc import Iterable, Mapping, Sequence
from contextlib import chdir
from dataclasses import dataclass
from datetime import datetime
from itertools import count
from pathlib import Path
from typing import Any, ClassVar
from uuid import UUID

from typer.testing import CliRunner

from tests.fakes.edges import NOW, REPO, SANDBOX, FakeEdges, fake_edges, wired_app
from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_git import Answer, FakeGitPort
from tests.fakes.fake_id_source import FakeIdSource
from tests.fakes.fake_process_launcher import FakeProcessLauncher
from tests.fakes.scripted_agent import Play, ScriptedAgent
from unlit.bootstrap.app import App
from unlit.modules.workflow.application.controller import WorkflowController
from unlit.modules.workflow.domain.board import Card
from unlit.modules.workflow.domain.command_result import CommandResult

WT: Path = REPO / ".claude/worktrees/m1/task-9"
"""A card's worktree path inside `REPO`; nothing makes it."""

BRANCH = "m1/task-9"
"""The card branch the worktree `WT` checks out."""

BASE = "main"
"""The base branch of `REPO`."""

__all__ = ["BASE", "BRANCH", "REPO", "WT", "Wired", "controller", "relocated", "wired"]


@dataclass(frozen=True)
class Wired:
    """The wired program: its real `workflow` controller (`app.workflow`), the whole `app`, the edge `fakes` it runs
    over, and the scripted `agent` its launcher plays; `REPO`, `WT`, `BRANCH` and `BASE` read as the module's."""

    workflow: WorkflowController
    app: App
    fakes: FakeEdges
    agent: ScriptedAgent
    REPO: ClassVar[Path] = REPO
    WT: ClassVar[Path] = WT
    BRANCH: ClassVar[str] = BRANCH
    BASE: ClassVar[str] = BASE


def wired(
    git: Mapping[tuple[str, ...], Answer | Sequence[Answer]] | None = None,
    files: Mapping[Path, bytes | str] | None = None,
    folders: Iterable[Path] = (),
    links: Mapping[Path, Path] | None = None,
    commands: Iterable[tuple[Sequence[str], CommandResult | BaseException]] = (),
    plays: Mapping[str, Sequence[Play]] | None = None,
    cards: Iterable[Card] = (),
    now: datetime = NOW,
) -> Wired:
    """The program as `wired_app` builds it over new edge fakes, with `REPO` made and this state:

    `git` scripts `FakeGitPort`; `files` are written (a `str` as UTF-8, `bytes` as they are), `folders` made and `links`
    made as symlinks to their values, parents made; `folders` are the directories `FakeCommandRunner` knows, and
    `commands` its answers; `plays` script the `ScriptedAgent` the launcher plays; the clock reads `now`. Given `cards`
    are put, in order, with their ids, on the board of a project registered at `REPO`, through the real `init` and `add`
    and `workflow_board.set_status`; ids drawn later are fresh and never equal a given one. With no cards no project is
    registered.

    Raises `ValueError` naming the path or the card, before anything is written, for a path of `files`, `folders` or
    `links` (key) that is not absolute and under `SANDBOX`, and for a card whose id is not a canonical UUID text or is
    given twice, whose `parent_id` or a `blocked_by` id is not a card given before it, or whose status is `blocked`.
    """
    files, links, folders, cards = dict(files or {}), dict(links or {}), list(folders), list(cards)
    for path in [*files, *folders, *links]:
        _inside(path)
    _checked(cards)
    agent = ScriptedAgent(plays)
    fakes = fake_edges(
        now=now,
        ids=_ids(cards),
        git=FakeGitPort(git),
        commands=FakeCommandRunner(commands, directories=[str(folder) for folder in folders]),
        launcher=FakeProcessLauncher(agent=agent),
    )
    REPO.mkdir(parents=True, exist_ok=True)
    app = wired_app(fakes)
    _boarded(app, cards)
    _written(files, folders, links)
    return Wired(app.workflow, app, fakes, agent)


def controller(**given: Any) -> WorkflowController:
    """`wired(**given).workflow`."""
    return wired(**given).workflow


def relocated(recording: Any, prefix: str) -> Any:
    """A copy of the JSON-shaped `recording` (`dict`, `list`, `tuple`, `str`, other scalars) of the same shape, with every
    occurrence of `prefix` in every string, keys included, replaced by `str(REPO)`; `recording` is left as it was. An
    empty `prefix` raises `ValueError`."""
    if not prefix:
        raise ValueError("relocated() needs a non-empty prefix")
    if isinstance(recording, str):
        return recording.replace(prefix, str(REPO))
    if isinstance(recording, dict):
        return {relocated(key, prefix): relocated(value, prefix) for key, value in recording.items()}
    if isinstance(recording, list):
        return [relocated(item, prefix) for item in recording]
    if isinstance(recording, tuple):
        return tuple(relocated(item, prefix) for item in recording)
    return recording


def _inside(path: Path) -> None:
    if not (Path(path).is_absolute() and Path(os.path.abspath(path)).is_relative_to(SANDBOX)):
        raise ValueError(f"{path} is not under the sandbox {SANDBOX}")


def _checked(cards: Sequence[Card]) -> None:
    earlier: set[str] = set()
    for card in cards:
        if not _is_uuid_text(card.id):
            raise ValueError(f"card {card.id!r}: its id is not a canonical UUID text")
        if card.id in earlier:
            raise ValueError(f"card {card.id!r}: its id is given twice")
        unknown = [each for each in (card.parent_id, *card.blocked_by) if each is not None and each not in earlier]
        if unknown:
            raise ValueError(f"card {card.id!r}: {', '.join(unknown)} is not a card given before it")
        if card.status == "blocked":
            raise ValueError(f"card {card.id!r}: 'blocked' is derived by the board; give blocked_by instead")
        earlier.add(card.id)


def _is_uuid_text(text: str) -> bool:
    try:
        return str(UUID(text)) == text
    except ValueError:
        return False


def _ids(cards: Sequence[Card]) -> FakeIdSource:
    if not cards:
        return FakeIdSource()
    given = {card.id for card in cards}
    project = next(UUID(int=n) for n in count(1) if str(UUID(int=n)) not in given)
    return FakeIdSource(project, *(UUID(card.id) for card in cards), then_count=True)


def _boarded(app: App, cards: Sequence[Card]) -> None:
    if not cards:
        return
    with chdir(REPO):
        _invoked(app, ["init"])
        for card in cards:
            args = ["add", f"--title={card.title}"]
            if card.description is not None:
                args.append(f"--description={card.description}")
            if card.parent_id is not None:
                args.append(f"--parent={card.parent_id}")
            args.extend(f"--blocked-by={blocker}" for blocker in card.blocked_by)
            added = _invoked(app, args)["id"]
            if added != card.id:
                raise AssertionError(f"the board added {added}, not the given card {card.id}")
    for card in cards:
        if card.status != "todo":
            app.workflow_board.set_status(card.id, card.status, repo_dir=REPO)


def _invoked(app: App, args: list[str]) -> dict[str, Any]:
    result = CliRunner().invoke(app.cli, args, obj=app)
    if result.exit_code != 0:
        raise AssertionError(f"unlit {' '.join(args)} exited {result.exit_code}: {result.stdout}")
    return json.loads(result.stdout)["data"]


def _written(files: Mapping[Path, bytes | str], folders: Sequence[Path], links: Mapping[Path, Path]) -> None:
    for path, content in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")
    for folder in folders:
        folder.mkdir(parents=True, exist_ok=True)
    for link, target in links.items():
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to(target)
