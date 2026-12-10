"""The runs module's rig: the program as `bootstrap/` wires it, over the edge fakes, with real `git` in a sandbox
repository copied from one template per test process, and its starting state written through the real CLI and the
real run store."""
import contextlib
import json
import shutil
import subprocess
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from itertools import count
from pathlib import Path
from typing import Any

from typer.testing import CliRunner

from tests.fakes.edges import NOW, REPO, SANDBOX, FakeEdges, fake_edges, wired_app
from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_probe_runner import FakeProbeRunner
from tests.fakes.fake_process_launcher import FakeProcessLauncher
from tests.fakes.scripted_agent import Play, ScriptedAgent
from unlit.bootstrap.app import App
from unlit.modules.runs.application.controller import RunsController
from unlit.modules.runs.domain.models import Run

SILENT_PROFILE = ""
"""An `unlit.toml` that sets nothing."""

VERIFIED_PROFILE = '[verify]\ncommands = ["true"]\n'
"""An `unlit.toml` whose one verify command is `true`."""

TEMPLATE: Path = SANDBOX.parent / "template"
"""The repository every `a_repository` copies, built once per test process beside `SANDBOX`."""

_FILES = count(1)


def git(repository: Path, *args: str) -> str:
    """Run `git -C <repository> <args>` as a child process and answer its stdout; a non-zero exit raises
    `subprocess.CalledProcessError`."""
    return subprocess.run(["git", "-C", str(repository), *args], check=True, capture_output=True, text=True).stdout


def a_repository(
    branches: Mapping[str, Sequence[str]] | None = None,
    profile: str | None = SILENT_PROFILE,
    *,
    cut_from: Mapping[str, str] | None = None,
) -> Path:
    """`REPO`, copied from `TEMPLATE` (`main` with one commit `first` and a `.gitignore` holding `.claude/`), left clean
    on `main`.

    `profile`, when not `None`, is committed on `main` as `unlit.toml`. Each branch of `branches`, in order, is cut from
    `cut_from.get(name, "main")` and gets one commit per message: `<path>=<text>` writes `text` as the whole of `path`,
    any other message adds a file no other commit adds. A name `origin/<rest>` is made as `refs/remotes/origin/<rest>`.
    `REPO` already existing raises `FileExistsError`; a `git` failure, a `cut_from` that resolves to nothing among them,
    raises `subprocess.CalledProcessError`.
    """
    shutil.copytree(_template(), REPO)
    if profile is not None:
        (REPO / "unlit.toml").write_text(profile, encoding="utf-8")
        git(REPO, "add", "unlit.toml")
        git(REPO, "commit", "-q", "-m", "profile")
    for name, messages in (branches or {}).items():
        _branch(name, (cut_from or {}).get(name, "main"), messages)
    git(REPO, "checkout", "-q", "main")
    return REPO


def _template() -> Path:
    if not TEMPLATE.exists():
        building = TEMPLATE.with_name(f"{TEMPLATE.name}-building")
        shutil.rmtree(building, ignore_errors=True)
        building.mkdir()
        git(building, "init", "-q", "-b", "main")
        git(building, "config", "user.email", "tester@example.invalid")
        git(building, "config", "user.name", "Tester")
        (building / ".gitignore").write_text(".claude/\n", encoding="utf-8")
        git(building, "add", "--all")
        git(building, "commit", "-q", "-m", "first")
        building.rename(TEMPLATE)
    return TEMPLATE


def _branch(name: str, base: str, messages: Sequence[str]) -> None:
    remote = name.startswith("origin/")
    if remote:
        git(REPO, "checkout", "-q", "--detach", base)
    else:
        git(REPO, "checkout", "-q", "-b", name, base)
    for message in messages:
        path, written, text = message.partition("=")
        target = REPO / path if written else REPO / f"commit-{next(_FILES)}.txt"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text if written else f"{message}\n", encoding="utf-8")
        git(REPO, "add", "--all")
        git(REPO, "commit", "-q", "-m", message)
    if remote:
        git(REPO, "update-ref", f"refs/remotes/{name}", "HEAD")


@dataclass(frozen=True)
class CardSeed:
    """A card `wired` adds to the board: `parent` and `blocked_by` name the titles of earlier seeds of the same call;
    `status`, when given, is set after the card is added."""

    title: str
    parent: str | None = None
    blocked_by: Sequence[str] = ()
    status: str | None = None


@dataclass(frozen=True)
class RunSeed:
    """A run `wired` records in the real store, with its stories and their subtasks."""

    run: Run


@dataclass(frozen=True)
class Wired:
    """The wired program of one test: `runs` is `app.runs`, `agent` the very agent the launcher plays, `ids` each
    seeded title's card id. The reads go through the real board and store; each builder makes new service objects
    over `app.ports.runs` and `fakes.clock`, as `bootstrap/` builds them."""

    runs: RunsController
    app: App
    fakes: FakeEdges
    agent: ScriptedAgent
    repository: Path
    ids: Mapping[str, str]

    def statuses(self) -> dict[str, str]:
        """Each seeded title with its card's status as the board shows it now."""
        board = self.app.ports.runs.board
        return {title: board.show(card, repo_dir=self.repository).status for title, card in self.ids.items()}

    def posts(self) -> dict[str, list[str]]:
        """Each seeded title with the bodies of its card's comments, oldest first."""
        board = self.app.ports.runs.board
        return {
            title: [comment.body for comment in board.comment_list(card, repo_dir=self.repository)]
            for title, card in self.ids.items()
        }

    def run(self, run_id: str) -> Run | None:
        """The run `run_id` as the store recorded it for this repository, or `None`."""
        records = self.app.ports.runs.records
        records.locate(self.repository)
        return records.load_run(run_id)


def wired(
    cards: Sequence[CardSeed] = (),
    plays: Mapping[str, Sequence[Play]] | None = None,
    commands: Iterable[tuple[Sequence[str], object]] = (),
    now: datetime = NOW,
    probes: Mapping[str, int | BaseException] | None = None,
    recorded: Sequence[RunSeed] = (),
    repository: Path | None = None,
    directories: Iterable[str] = (),
) -> Wired:
    """The program over new edge fakes and real `git` in `repository` (`REPO`, made by `a_repository()` when missing,
    when none is given), with `cards` added to the board and `recorded` in the store.

    The agent plays `plays`; the command runner answers `commands`, then passes `["true"]`, and holds `directories`;
    the probe runner answers `probes`; the clock reads `now`. A seed naming no earlier seed, or a title used twice,
    raises `ValueError` before its CLI call; a CLI call that fails raises `AssertionError` with its output; a store
    refusal propagates.
    """
    root = repository if repository is not None else REPO if REPO.exists() else a_repository()
    agent = ScriptedAgent(plays)
    fakes = fake_edges(
        now=now,
        real_git=True,
        launcher=FakeProcessLauncher(agent=agent),
        commands=FakeCommandRunner(commands, passing=[["true"]], directories=directories),
        probes=FakeProbeRunner(dict(probes or {})),
    )
    app = wired_app(fakes)
    ids = _seeded(app, root, cards)
    _recorded(app, root, recorded)
    return Wired(app.runs, app, fakes, agent, root, ids)


def controller(**given: Any) -> RunsController:
    """The runs controller of `wired(**given)`."""
    return wired(**given).runs


def _seeded(app: App, root: Path, cards: Sequence[CardSeed]) -> dict[str, str]:
    ids: dict[str, str] = {}
    if not cards:
        return ids
    with contextlib.chdir(root):
        _invoked(app, "init")
        for seed in cards:
            _check(seed, ids)
            args = ["add", "--title", seed.title]
            if seed.parent is not None:
                args += ["--parent", ids[seed.parent]]
            for blocker in seed.blocked_by:
                args += ["--blocked-by", ids[blocker]]
            ids[seed.title] = json.loads(_invoked(app, *args))["data"]["id"]
            if seed.status is not None:
                _invoked(app, "update", ids[seed.title], "--status", seed.status)
    return ids


def _check(seed: CardSeed, ids: Mapping[str, str]) -> None:
    if seed.title in ids:
        raise ValueError(f"card seed title {seed.title!r} is used twice")
    named = [*([seed.parent] if seed.parent is not None else []), *seed.blocked_by]
    for title in named:
        if title not in ids:
            raise ValueError(f"card seed {seed.title!r} names {title!r}, which no earlier seed has")


def _invoked(app: App, *args: str) -> str:
    result = CliRunner().invoke(app.cli, list(args), obj=app)
    if result.exit_code != 0:
        raise AssertionError(f"unlit {' '.join(args)} exited {result.exit_code}: {result.output}")
    return result.stdout


def _recorded(app: App, root: Path, recorded: Sequence[RunSeed]) -> None:
    if not recorded:
        return
    records = app.ports.runs.records
    records.locate(root)
    for seed in recorded:
        with records.hold(seed.run.id, ()):
            records.record_run(seed.run)
            for story in seed.run.stories:
                records.record_story(story)
                for subtask in story.subtasks:
                    records.record_subtask(story.card_id, subtask)
