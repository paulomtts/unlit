"""The real workflow controller, built by `bootstrap/` over the edge fakes, from a starting state given as keywords."""
import fcntl
import json
import os
from collections.abc import Iterable, Iterator, Mapping, Sequence
from contextlib import chdir, contextmanager
from dataclasses import dataclass
from datetime import datetime
from itertools import count
from pathlib import Path
from typing import Any, ClassVar
from uuid import UUID

from typer.testing import CliRunner

from tests.fakes.edges import DATA, NOW, REPO, SANDBOX, FakeEdges, fake_edges, wired_app
from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_git import Answer, FakeGitPort
from tests.fakes.fake_id_source import FakeIdSource
from tests.fakes.fake_process_launcher import FakeProcessLauncher
from tests.fakes.fake_sleeper import FakeSleeper
from tests.fakes.scripted_agent import Play, ScriptedAgent
from tests.modules.workflow.application.services.governed_host import write_machine
from unlit.bootstrap.app import App, HarnessRepositoryLock
from unlit.kernel.logic.project_digest import project_digest
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.application.controller import WorkflowController
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.application.ports.repository_lock import RepositoryLock
from unlit.modules.workflow.application.services.agent_runner import AgentRunnerService
from unlit.modules.workflow.application.services.attempt_service import AttemptService
from unlit.modules.workflow.application.services.board_service import BoardService
from unlit.modules.workflow.application.services.check_service import CheckService
from unlit.modules.workflow.application.services.checkpoint_service import CheckpointService
from unlit.modules.workflow.application.services.declared_workflows_service import DeclaredWorkflowsService
from unlit.modules.workflow.application.services.docs_backfill_service import DocsBackfillService
from unlit.modules.workflow.application.services.docs_commit_service import DocsCommitService
from unlit.modules.workflow.application.services.gate_evaluation import GateEvaluationService
from unlit.modules.workflow.application.services.integrate_service import IntegrateService
from unlit.modules.workflow.application.services.merge_gate_service import MergeGateService
from unlit.modules.workflow.application.services.plan_check_service import PlanCheckService
from unlit.modules.workflow.application.services.repository_git_service import RepositoryGitService
from unlit.modules.workflow.application.services.rollup import RollupService
from unlit.modules.workflow.application.services.slot_wait import SlotWaitService
from unlit.modules.workflow.application.services.stale_base_service import StaleBaseService
from unlit.modules.workflow.application.services.step_runner import StepRunnerService
from unlit.modules.workflow.application.services.suite_verdict_service import SuiteVerdictService
from unlit.modules.workflow.application.services.verify import VerifyService
from unlit.modules.workflow.application.services.walk_service import WalkService
from unlit.modules.workflow.application.services.worktree_service import WorktreeService
from unlit.modules.workflow.contract import RunPlace
from unlit.modules.workflow.domain.board import Card
from unlit.modules.workflow.domain.command_result import CommandResult
from unlit.modules.workflow.domain.dispatch import RunnerSettings
from unlit.modules.workflow.domain.step_run import StepSettings

WT: Path = REPO / ".claude/worktrees/m1/task-9"
"""A card's worktree path inside `REPO`; nothing makes it."""

BRANCH = "m1/task-9"
"""The card branch the worktree `WT` checks out."""

BASE = "main"
"""The base branch of `REPO`."""

__all__ = [
    "BASE", "BRANCH", "REPO", "WT", "Declared", "Wired", "controller", "declared_parts", "declared_workflows",
    "held_elsewhere", "lock_free", "lock_path", "no_wait_controller", "no_wait_lock", "relocated", "released", "running",
    "walk_service", "wired",
]

_BUSY: list[int] = []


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
    unresolvable: Iterable[str] = (),
    plays: Mapping[str, Sequence[Play]] | None = None,
    cards: Iterable[Card] = (),
    now: datetime = NOW,
    sleeper: FakeSleeper | None = None,
    busy: Iterable[Path | str] = (),
    governed: str | None = None,
) -> Wired:
    """The program as `wired_app` builds it over new edge fakes, with `REPO` made and this state:

    `git` scripts `FakeGitPort`; `files` are written (a `str` as UTF-8, `bytes` as they are), `folders` made and `links`
    made as symlinks to their values, parents made; `folders` are the directories `FakeCommandRunner` knows,
    `commands` its answers and `unresolvable` the programs it does not resolve; `plays` script the `ScriptedAgent` the
    launcher plays; the clock reads `now`; `sleeper`, when given, is the edges' `FakeSleeper` as it is (not bound to
    the clock), otherwise `fake_edges`' own. The real git lock of each repository in `busy` is held, for the test, by a
    second holder that is not this process's lock (as another process holds it), until `released()`. With `governed`,
    the host files of a calm machine and `governed` as its machine file are written by `write_machine` and the resource
    governor is on; without it the governor is off. Given `cards`
    are put, in order, with their ids, on the board of a project registered at `REPO`, through the real `init`
    and `add` and `workflow_board.set_status`; ids drawn later are fresh and never equal a given one. With no cards no
    project is registered.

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
        commands=FakeCommandRunner(
            commands, directories=[str(folder) for folder in folders], unresolvable=unresolvable
        ),
        launcher=FakeProcessLauncher(agent=agent),
        **({} if sleeper is None else {"sleeper": sleeper}),
    )
    REPO.mkdir(parents=True, exist_ok=True)
    if governed is not None:
        write_machine(governed)
    app = wired_app(fakes, governed=governed is not None)
    _boarded(app, cards)
    _written(files, folders, links)
    for repo in busy:
        held = _lock_file(Path(repo))
        if not _taken(held):
            os.close(held)
            raise AssertionError(f"the git lock of {repo} is already held")
        _BUSY.append(held)
    return Wired(app.workflow, app, fakes, agent)


def released() -> None:
    """Let go of every hold `wired(busy=...)` took."""
    while _BUSY:
        os.close(_BUSY.pop())


@contextmanager
def held_elsewhere(repo: Path | str, name: str = "git") -> Iterator[None]:
    """For the block, the real project lock `name` (the git lock by default) of the repository at `repo` is held by a
    second holder that is not this process's lock, as another process holds it. A lock already held raises
    `AssertionError` and the block does not run."""
    held = _lock_file(Path(repo), name)
    try:
        if not _taken(held):
            raise AssertionError(f"the {name} lock of {repo} is already held")
        yield
    finally:
        os.close(held)


def lock_free(repo: Path | str, name: str = "git") -> bool:
    """Whether the real project lock `name` (the git lock by default) of the repository at `repo` could be taken now by
    a holder that is not this process's lock, as another process would ask it; the lock is left as it was."""
    held = _lock_file(Path(repo), name)
    try:
        return _taken(held)
    finally:
        os.close(held)


def no_wait_lock(w: Wired) -> RepositoryLock:
    """The real repository lock of `w`, over its real harness, that waits for nothing: a lock already held elsewhere
    raises `RepositoryLockTimeoutError` at once."""
    return HarnessRepositoryLock(w.app.harness, 0)


def lock_path(repo: Path | str, name: str = "git") -> Path:
    """The file of the real project lock `name` (the git lock by default) of the repository at `repo`, as the lock
    names it in its timeout message."""
    return DATA / "unlit" / "locks" / f"{project_digest(Path(os.path.realpath(repo)))}.{name}.lock"


def _lock_file(repo: Path, name: str = "git") -> int:
    path = lock_path(repo, name)
    path.parent.mkdir(parents=True, exist_ok=True)
    return os.open(path, os.O_RDWR | os.O_CREAT, 0o644)


def _taken(fd: int) -> bool:
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return False
    return True


def controller(**given: Any) -> WorkflowController:
    """`wired(**given).workflow`."""
    return wired(**given).workflow


@dataclass(frozen=True)
class Declared:
    """The declared workflows `service`, and the very service instances whose bound methods its workflows hold."""

    service: DeclaredWorkflowsService
    worktree: WorktreeService
    plan_check: PlanCheckService
    docs_commit: DocsCommitService
    rollup: RollupService
    verify: VerifyService
    merge_gate: MergeGateService
    checks: CheckService


def declared_parts(w: Wired, git: GitPort | None = None, lock: RepositoryLock | None = None) -> Declared:
    """The declared workflows as `bootstrap/` builds them, over `w`'s workflow ports and its git, command runner and
    clock fakes, with the services their steps and gates are bound to: each workflow the service gives digests as the
    one `w.workflow` describes and explains for the same arguments. `git` and `lock`, when given, stand in for `w`'s git
    fake and its repository lock."""
    ports, runner = w.app.ports.workflow, w.fakes.commands
    git = w.fakes.git if git is None else git
    lock = ports.lock if lock is None else lock
    worktree = WorktreeService(git, ports.files, lock, StaleBaseService(git, lock))
    plan_check = PlanCheckService(ports.files, git)
    docs_commit = DocsCommitService(git, ports.files, DocsBackfillService(git, ports.scratch, w.fakes.clock))
    rollup = RollupService(ports.board)
    verify = VerifyService(runner, ports.logs, ports.journal)
    merge_gate = MergeGateService(git, ports.files)
    checks = CheckService(runner, ports.logs, ports.files, git)
    service = DeclaredWorkflowsService(
        worktree, plan_check, docs_commit, rollup, verify, merge_gate, checks, ports.roles
    )
    return Declared(service, worktree, plan_check, docs_commit, rollup, verify, merge_gate, checks)


def declared_workflows(w: Wired) -> DeclaredWorkflowsService:
    """`declared_parts(w).service`."""
    return declared_parts(w).service


def walk_service(w: Wired) -> WalkService:
    """The walk service as `bootstrap/` builds it, over `w`'s workflow ports, its edge fakes and `declared_parts(w)`:
    it walks a subtask in a run held by `running(w)` as `w.workflow` does, but raises what the controller turns into
    results. Its agent and step runners are given no cancellation check, so a walk it runs is never cancelled;
    its agent runners and its step runners hold their slots through one `SlotWaitService` over `w`'s slots port,
    journal and sleeper, and its step runners are given the walk's stop. It reads the project ceilings through `w`'s own caps port,
    the instance `w.workflow` reads them through."""
    ports, fakes = w.app.ports.workflow, w.fakes
    parts = declared_parts(w)
    attempts = AttemptService(ports.dispatch_files)
    gates = GateEvaluationService()
    slot_wait = SlotWaitService(ports.slots, ports.journal, fakes.sleeper)

    def agent_runner(settings: RunnerSettings, stop: StopSignal) -> AgentRunnerService:
        return AgentRunnerService(
            roles=ports.roles, launcher=ports.launcher, journal=ports.journal, attempts=attempts, gates=gates,
            clock=fakes.clock, settings=settings, sleeper=fakes.sleeper, stop=stop, recorded=ports.recorded,
            notices=ports.journal, slots=slot_wait, files=ports.files, git=fakes.git,
        )

    def checkpoints(run: RunPlace) -> CheckpointService:
        return CheckpointService(
            journal=ports.journal, attempts=attempts, wall_clock=fakes.clock, run=run, recorded=ports.recorded
        )

    def steps(settings: StepSettings, stop: StopSignal | None) -> StepRunnerService:
        return StepRunnerService(
            journal=ports.journal, attempts=attempts, gates=gates, clock=fakes.clock, settings=settings, slots=slot_wait,
            stop=stop,
        )

    return WalkService(
        engine=ports.engine, workflows=parts.service, worktree=parts.worktree, files=ports.files,
        repo_docs=ports.repo_docs, agent_runner=agent_runner, checkpoints=checkpoints, steps=steps, clock=fakes.clock,
        project_caps=ports.caps,
    )


def no_wait_controller(w: Wired, git: GitPort | None = None) -> WorkflowController:
    """The workflow controller as `bootstrap/` builds it, over `w`'s workflow ports and edge fakes, but with
    `no_wait_lock(w)` as its repository lock: a git lock held elsewhere is reported busy at once. `git`, when given,
    stands in for `w`'s git fake. Its walk is `walk_service(w)`, which waits for the lock as `w.workflow` does."""
    git, lock = w.fakes.git if git is None else git, no_wait_lock(w)
    parts = declared_parts(w, git, lock)
    return WorkflowController(
        walk_service(w), worktree=parts.worktree, integrate=IntegrateService(git, parts.worktree),
        merge_gate=parts.merge_gate, repository=RepositoryGitService(git, lock),
        suite=SuiteVerdictService(
            parts.verify, SlotWaitService(w.app.ports.workflow.slots, w.app.ports.workflow.journal, w.fakes.sleeper),
            w.app.ports.workflow.caps,
        ),
        checks=parts.checks, rollup=parts.rollup, workflows=parts.service,
        board=BoardService(w.app.ports.workflow.board),
    )


@contextmanager
def running(w: Wired, run_id: str = "run-1") -> Iterator[RunPlace]:
    """The run `run_id` of `REPO` held through `w`'s run records over the real run store, for the block: yields
    `RunPlace(run_id, <the run's folder>)`, the folder made by the run store, and releases the hold when the block
    ends, by an exception too. A hold the records refuse raises their error (a lease another live hold has raises
    `LeaseHeldError` naming its holder) and the block does not run."""
    records = w.app.ports.runs.records
    records.locate(REPO)
    with records.hold(run_id, ()):
        yield RunPlace(run_id, w.app.ports.harness.run_folders.run_folder(run_id))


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
