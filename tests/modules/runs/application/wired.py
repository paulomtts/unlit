"""The runs module's rig: the program as `bootstrap/` wires it, over the edge fakes, with real `git` in a sandbox
repository copied from one template per test process, and its starting state written through the real CLI and the
real run store."""
import asyncio
import contextlib
import json
import os
import shutil
import subprocess
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from contextvars import copy_context
from dataclasses import dataclass, replace
from datetime import datetime
from functools import partial
from itertools import count
from pathlib import Path
from typing import Any, Literal
from uuid import UUID

from typer.testing import CliRunner

from tests.fakes.edges import HERE, NOW, REPO, SANDBOX, FakeEdges, fake_edges, wired_app
from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_id_source import FakeIdSource
from tests.fakes.fake_probe_runner import FakeProbeRunner
from tests.fakes.fake_process_launcher import FakeProcessLauncher
from tests.fakes.fake_processes import FakeProcesses
from tests.fakes.scripted_agent import Play, ScriptedAgent
from unlit.bootstrap.app import App
from unlit.modules.runs.application.controller import RunsController
from unlit.modules.runs.application.ports.milestone_statuses import MilestoneStatuses
from unlit.modules.runs.application.services.base_branch_service import BaseBranchService
from unlit.modules.runs.application.services.base_only_lane_service import BaseOnlyLaneService
from unlit.modules.runs.application.services.bases_service import BasesService
from unlit.modules.runs.application.services.board_milestone_service import BoardMilestoneService
from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService
from unlit.modules.runs.application.services.board_run_service import BoardRunService, Pause
from unlit.modules.runs.application.services.card_branch_service import CardBranchService
from unlit.modules.runs.application.services.card_preflight_service import CardPreflightService
from unlit.modules.runs.application.services.card_run_service import CardRunService, DriverFactory
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.application.services.detach_board_service import DetachBoardService
from unlit.modules.runs.application.services.detach_run_service import DetachRunService
from unlit.modules.runs.application.services.dry_run_service import DryRunService
from unlit.modules.runs.application.services.hand_off_service import HandOffService
from unlit.modules.runs.application.services.integration_service import IntegrationService
from unlit.modules.runs.application.services.lane_service import LaneService
from unlit.modules.runs.application.services.left_out_service import LeftOutService
from unlit.modules.runs.application.services.live_board_service import LiveBoardService
from unlit.modules.runs.application.services.mark_repair_service import MarkRepairService
from unlit.modules.runs.application.services.milestone_engine_service import (
    IntegrationFactory,
    MilestoneEngineService,
    SuperviseFactory,
)
from unlit.modules.runs.application.services.milestone_preflight_service import MilestonePreflightService
from unlit.modules.runs.application.services.milestone_resume_service import MilestoneResumeService
from unlit.modules.runs.application.services.milestone_run_service import MilestoneRunService
from unlit.modules.runs.application.services.plan_record_service import PlanRecordService
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
from unlit.modules.runs.application.services.replan_service import ReplanService
from unlit.modules.runs.application.services.repository_upkeep_service import RepositoryUpkeepService
from unlit.modules.runs.application.services.resume_service import ResumeService
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.application.services.run_flags_service import RunFlagsService
from unlit.modules.runs.application.services.run_settings_service import RunSettingsService
from unlit.modules.runs.application.services.shape_check_service import ShapeCheckService
from unlit.modules.runs.application.services.story_census_service import StoryCensusService
from unlit.modules.runs.application.services.story_preflight_service import StoryPreflightService
from unlit.modules.runs.application.services.story_recorder_service import StoryRecorderService
from unlit.modules.runs.application.services.story_run_service import StoryRunService
from unlit.modules.runs.application.services.subtask_drive_service import SubtaskDriveService
from unlit.modules.runs.application.services.supervise_service import SuperviseService
from unlit.modules.runs.application.services.task_resume_service import TaskResumeService
from unlit.modules.runs.domain.claims import LeaseHolder
from unlit.modules.runs.domain.models import Run
from unlit.modules.runs.domain.resume import RunCheckpoint

SILENT_PROFILE = ""
"""An `unlit.toml` that sets nothing."""

VERIFIED_PROFILE = '[verify]\ncommands = ["true"]\n'
"""An `unlit.toml` whose one verify command is `true`."""

SPREAD_UUIDS: tuple[UUID, ...] = tuple(UUID(int=(n << 96) | n) for n in range(1, 1001))
"""A thousand ids whose first eight hex digits differ from one another, the `n`th `UUID(int=(n << 96) | n)`: handed to
`wired(uuids=...)`, every card it mints has its own short id."""

TASK_PHASES = ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review")
"""The agent phases of the built-in `task` workflow, in order."""

TEMPLATE: Path = SANDBOX.parent / "template"
"""The repository every `a_repository` copies, built once per test process beside `SANDBOX`."""

WorkflowDigests = Callable[[int | None, Mapping[str, object] | None], Mapping[str, str]]
"""Answers each workflow's digest by name, for a run's cap and its task edits."""

_FILES = count(1)


async def endless(_seconds: float) -> None:
    """A board run's pause that never ends on its own: a waiting milestone re-reads only when a milestone run ends."""
    await asyncio.Event().wait()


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


def a_tip(name: str) -> str:
    """The branch `name`, cut in `REPO` from `main` with one commit `main` does not hold, `REPO` left on `main`."""
    _branch(name, "main", [f"tip {name}"])
    git(REPO, "checkout", "-q", "main")
    return name


def origin_probe(base: str = "main") -> list[str]:
    """The arguments of the `git` that asks whether `origin/<base>` resolves."""
    return ["-C", str(REPO), "rev-parse", "--verify", "--quiet", f"origin/{base}"]


def ancestry(tip: str, base: str = "main") -> list[str]:
    """The arguments of the `git` that asks whether the local branch `tip` is an ancestor of `base`."""
    return ["-C", str(REPO), "merge-base", "--is-ancestor", f"refs/heads/{tip}", base]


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

    def drivers(self, run: Run) -> SubtaskDriveService:
        return SubtaskDriveService(self.app.ports.runs.walker(run))

    def lanes(self, run: Run, poster: RunCommentService) -> LaneService:
        ports = self.app.ports.runs
        bases = BasesService(ports.steps, ports.walker(run), ports.records)
        return LaneService(
            ports.records, ports.board, bases, BaseOnlyLaneService(bases, ports.records, poster), self.drivers(run),
            StoryRecorderService, poster, MarkRepairService(ports.records, ports.board, ports.steps),
        )

    def supervisors(self, run: Run, poster: RunCommentService) -> SuperviseService:
        return SuperviseService(self.app.ports.runs.graph, self.lanes(run, poster))

    def integrations(self, run: Run) -> IntegrationService:
        ports = self.app.ports.runs
        return IntegrationService(
            ports.steps, ports.walker(run), ports.records,
            LeftOutService(ports.steps, ports.records, ports.board, run.id, run.milestone_id),
        )

    def preflights(self) -> StoryPreflightService:
        ports = self.app.ports.runs
        return StoryPreflightService(
            ports.records, ports.board, self.fakes.clock, RepositoryUpkeepService(ports.steps),
            StoryCensusService(ports.steps),
        )

    def milestone_preflights(self) -> MilestonePreflightService:
        ports = self.app.ports.runs
        return MilestonePreflightService(
            ports.records, ports.board, self.fakes.clock, MilestoneResumeService(ports.records),
            RepositoryUpkeepService(ports.steps), StoryCensusService(ports.steps),
        )

    def replans(self, pause: Pause | None = None) -> ReplanService:
        """A replan over `milestone_preflights()`, the program's board, the program's records, `pause`, the real watch
        and the fake clock, as `bootstrap/` builds it. With no `pause` it pauses with `unscripted(self)`, so a replan
        that waits for its board in a test that scripted no wait fails that test instead of hanging the suite."""
        ports = self.app.ports.runs
        return ReplanService(
            self.milestone_preflights(), ports.board, ports.records, unscripted(self) if pause is None else pause,
            PlanWatchService, self.fakes.clock,
        )

    def board_preflights(self) -> BoardPreflightService:
        ports = self.app.ports.runs
        return BoardPreflightService(ports.records, ports.board, ports.steps, self.fakes.clock, ports.statuses)

    def dry_runs(self) -> DryRunService:
        ports = self.app.ports.runs
        return DryRunService(ports.board, StoryCensusService(ports.steps), self.board_preflights())

    def shape_checks(self) -> ShapeCheckService:
        ports = self.app.ports.runs
        return ShapeCheckService(ports.records, ports.board)

    def card_preflights(self) -> CardPreflightService:
        ports = self.app.ports.runs
        return CardPreflightService(ports.records, ports.board, self.fakes.clock, CardBranchService(ports.steps))

    def engine(
        self, supervisors: SuperviseFactory | None = None, workflow_digests: WorkflowDigests | None = None,
        integrations: IntegrationFactory | None = None, replans: ReplanService | None | Literal["wired"] = "wired",
    ) -> MilestoneEngineService:
        """An engine as `bootstrap/` builds it, its lanes' supervisor made by `supervisors` (`self.supervisors` when none is
        given), its workflows' digests answered by `workflow_digests` (the workflow steps' when none is given), its
        integration made by `integrations` (`self.integrations` when none is given) and its replan `replans`:
        `self.replans()`, the replan `bootstrap/` builds, for `"wired"`, the default; the given replan; or, for `None`,
        no replan, so a milestone run plans once."""
        ports = self.app.ports.runs
        comments = self._comments()
        return MilestoneEngineService(
            ports.records, PlanRecordService(ports.records), RepositoryUpkeepService(ports.steps),
            MarkRepairService(ports.records, ports.board, ports.steps), MilestoneResumeService(ports.records), comments,
            partial(RunCommentService, comments, self.fakes.clock),
            self.supervisors if supervisors is None else supervisors,
            self.integrations if integrations is None else integrations, self.fakes.clock,
            ports.steps.workflow_digests if workflow_digests is None else workflow_digests,
            self.replans() if replans == "wired" else replans,
        )

    def story_runs(self) -> StoryRunService:
        """A story run over `preflights()` and `engine()`, as `bootstrap/` builds it."""
        return StoryRunService(self.preflights(), self.engine())

    def milestone_runs(
        self, supervisors: SuperviseFactory | None = None, replans: ReplanService | None | Literal["wired"] = "wired",
    ) -> MilestoneRunService:
        """A milestone run over `milestone_preflights()` and `engine(supervisors, replans=replans)`: with the replan
        `bootstrap/` builds by default, with the given replan, or with no replan for `None`."""
        return MilestoneRunService(self.milestone_preflights(), self.engine(supervisors, replans=replans))

    def board_runs(
        self, statuses: MilestoneStatuses | None = None, pause: Pause | None = None,
        replans: ReplanService | None | Literal["wired"] = "wired",
    ) -> BoardRunService:
        """A board run over `board_preflights()` and `milestone_runs(replans=replans)` (each milestone with the replan
        `bootstrap/` builds by default, with the given replan, or with no replan for `None`), re-reading blockers
        through `statuses` (the program's own when `None`) and pausing with `pause` (`endless` when `None`); its live
        engine is a `LiveBoardService` over `board_preflights()`, that same milestone run, the program's board and that
        pause."""
        milestones = BoardMilestoneService(
            self.milestone_runs(replans=replans).run_async, statuses or self.app.ports.runs.statuses, pause or endless,
        )
        return BoardRunService(
            self.board_preflights(),
            milestones,
            self.app.ports.runs.graph,
            pause or endless,
            LiveBoardService(self.board_preflights(), milestones, self.app.ports.runs.board, pause or endless),
        )

    def card_runs(self) -> CardRunService:
        ports = self.app.ports.runs
        return CardRunService(self.card_preflights(), ports.records, self.drivers, self._comments(), self.fakes.clock)

    def task_resumes(self, drivers: DriverFactory | None = None) -> TaskResumeService:
        """A task resume as `bootstrap/` builds it, its driver made by `drivers` (`self.drivers` when none is given)."""
        ports = self.app.ports.runs
        return TaskResumeService(
            ports.records, ports.board, self.drivers if drivers is None else drivers, self._comments(),
            self.fakes.clock, ports.steps.workflow_digests,
        )

    def resumes(self) -> ResumeService:
        """A resume over `task_resumes()` and `milestone_runs()`, as `bootstrap/` builds it."""
        ports = self.app.ports.runs
        return ResumeService(
            ports.records, self.fakes.clock, ports.isolation, self.task_resumes(), self.milestone_runs(),
            steps=ports.steps, detached=self.detach_runs(),
        )

    def flags(self) -> RunFlagsService:
        """A flags service over `app.ports.runs`, as `bootstrap/` builds it."""
        ports = self.app.ports.runs
        return RunFlagsService(
            ports.records, RunSettingsService(ports.settings), isolation=ports.isolation,
            base=BaseBranchService(ports.steps), workflows=ports.steps,
        )

    def detach_boards(self) -> DetachBoardService:
        return DetachBoardService(
            self.board_preflights(), self.board_runs(), self.app.ports.runs.detacher, self.fakes.clock,
        )

    def hand_offs(self) -> HandOffService:
        ports = self.app.ports.runs
        return HandOffService(ports.records, ports.detacher)

    def detach_runs(self) -> DetachRunService:
        ports = self.app.ports.runs
        return DetachRunService(
            self.card_runs(), self.card_preflights(), self.preflights(), self.milestone_preflights(), self.engine(),
            ports.records, ports.detacher, self.hand_offs(), self.task_resumes(),
        )

    def _comments(self) -> CommentOutboxService:
        ports = self.app.ports.runs
        return CommentOutboxService(ports.outbox, ports.board, self.fakes.clock)


def wired(
    cards: Sequence[CardSeed] = (),
    plays: Mapping[str, Sequence[Play]] | None = None,
    commands: Iterable[tuple[Sequence[str], object]] = (),
    now: datetime = NOW,
    probes: Mapping[str, int | BaseException] | None = None,
    recorded: Sequence[RunSeed] = (),
    repository: Path | None = None,
    directories: Iterable[str] = (),
    uuids: Sequence[UUID] = (),
    alive: Mapping[int, bool] | None = None,
    checkpoints: Sequence[RunCheckpoint] = (),
    initialized: bool = False,
    governed: str | None = None,
) -> Wired:
    """The program over new edge fakes and real `git` in `repository` (`REPO`, made by `a_repository()` when missing,
    when none is given), with `cards` added to the board and `recorded` in the store.

    The agent plays `plays`; the command runner answers `commands`, then passes `["true"]`, and holds `directories`;
    the probe runner answers `probes`; the clock reads `now`; the id source answers `uuids` in order, then raises
    `StopIteration`, or counts from `UUID(int=1)` when none are given; the processes of this host are this process's,
    alive, and the pids of `alive`. Each of `checkpoints`, after `recorded`, is one committed checkpoint of `repository`'s
    project, with its `run_id`, `card_id`, `seq`, `workflow`, `digest`, `reason` and `agent`, saved at its `saved_at` or,
    when that is `None`, at `now`, and with no turn floor; one hold of the first one's run is opened and released before
    they are written. The board is made in `repository` (`unlit init`) when `cards` has a seed or `initialized` is true,
    and left unmade otherwise. A seed naming no earlier seed, or a title used
    twice, raises `ValueError` before its CLI call; a CLI call that fails raises `AssertionError` with its output; a
    store refusal propagates. With `governed`, the resource governor is on, `governed` its machine file and its host
    root an empty folder; it is off otherwise.
    """
    root = repository if repository is not None else REPO if REPO.exists() else a_repository()
    agent = ScriptedAgent(plays)
    fakes = fake_edges(
        now=now,
        real_git=True,
        launcher=FakeProcessLauncher(agent=agent),
        commands=FakeCommandRunner(commands, passing=[["true"]], directories=directories),
        probes=FakeProbeRunner(dict(probes or {})),
        ids=FakeIdSource(*uuids),
        processes=FakeProcesses(HERE, {os.getpid(): True, **(alive or {})}),
    )
    if governed is not None:
        (SANDBOX / "host").mkdir(parents=True, exist_ok=True)
        (SANDBOX / "config").mkdir(parents=True, exist_ok=True)
        (SANDBOX / "config" / "config.toml").write_text(governed, encoding="utf-8")
    app = wired_app(fakes, governed=governed is not None)
    ids = _seeded(app, root, cards, initialized)
    _recorded(app, root, recorded)
    _checkpointed(app, root, checkpoints, now)
    return Wired(app.runs, app, fakes, agent, root, ids)


def controller(**given: Any) -> RunsController:
    """The runs controller of `wired(**given)`."""
    return wired(**given).runs


def added(w: Wired, cards: Sequence[CardSeed]) -> dict[str, str]:
    """Each title of `cards` with the id of its card, added to `w`'s board as `wired` adds its seeds; a seed may name
    the titles of `w.ids` and of earlier seeds of `cards`. Raises as `wired` does for a seed."""
    ids = dict(w.ids)
    with contextlib.chdir(w.repository):
        _added(w.app, cards, ids)
    return {seed.title: ids[seed.title] for seed in cards}


def marked(w: Wired, title: str, status: str) -> None:
    """Set the status of the card `title` of `w`'s board through the program's own `update`."""
    with contextlib.chdir(w.repository):
        _invoked(w.app, "update", w.ids[title], "--status", status)


def retitled(w: Wired, title: str, new: str) -> None:
    """Give the card `title` of `w`'s board the title `new` through the program's own `update`; `w.ids` keeps `title`."""
    with contextlib.chdir(w.repository):
        _invoked(w.app, "update", w.ids[title], "--title", new)


def moved(w: Wired, title: str, parent: str) -> None:
    """Put the card `title` of `w`'s board under the card `parent` through the program's own `update`."""
    with contextlib.chdir(w.repository):
        _invoked(w.app, "update", w.ids[title], "--parent", w.ids[parent])


def deleted(w: Wired, title: str) -> None:
    """Delete the card `title`, and the cards under it, from `w`'s board through the program's own `delete`."""
    with contextlib.chdir(w.repository):
        _invoked(w.app, "delete", w.ids[title], "--cascade")


def rechained(w: Wired, title: str, *blockers: str) -> None:
    """Make the cards `blockers` the only ones the card `title` of `w`'s board is blocked by, through the program's own
    `unblock` and `block`."""
    held = w.app.ports.runs.board.show(w.ids[title], repo_dir=w.repository).blocked_by
    with contextlib.chdir(w.repository):
        for blocker in held:
            _invoked(w.app, "unblock", w.ids[title], "--by", blocker)
        for blocker in blockers:
            _invoked(w.app, "block", w.ids[title], "--by", w.ids[blocker])


def a_lease_row(w: Wired, holder: LeaseHolder) -> None:
    """The `run_leases` row of `holder`'s run in `w`'s repository's project, open and beating at
    `holder.heartbeat_at`, written straight into the store."""
    w.app.ports.runs.records.locate(w.repository)
    with w.app.run_store.connect() as connection:
        project = connection.execute(
            "SELECT id FROM projects WHERE repo_dir = ?", (str(w.repository),),
        ).fetchone()["id"]
        connection.execute(
            "INSERT OR REPLACE INTO run_leases (project_id, run_id, token, pid, host, acquired_at, heartbeat_at,"
            " accepting) VALUES (?, ?, ?, ?, ?, ?, ?, 1)",
            (
                project, holder.run_id, "their-token", holder.pid, holder.host, holder.heartbeat_at.isoformat(),
                holder.heartbeat_at.isoformat(),
            ),
        )
        connection.commit()


def saved(w: Wired, *checkpoints: RunCheckpoint) -> None:
    """Each of `checkpoints` committed in `w`'s store as `wired(checkpoints=...)` commits it, at the time `w`'s clock
    reads."""
    _checkpointed(w.app, w.repository, checkpoints, w.fakes.clock.now())


async def to_completion[T](work: Callable[[], T]) -> T:
    """The result of `work`, a call with no arguments, run on a worker thread with the caller's context copied; an
    exception of `work` propagates. It is awaited to its end even when the awaiting task is cancelled; once `work` has
    ended, the cancellation propagates."""
    future = asyncio.get_running_loop().run_in_executor(None, copy_context().run, work)
    try:
        return await asyncio.shield(future)
    except asyncio.CancelledError:
        while not future.done():
            try:
                await asyncio.wait({future})
            except asyncio.CancelledError:
                continue
        if not future.cancelled():
            future.exception()
        raise


def events(w: Wired) -> list[tuple[str, str]]:
    """Each event `w`'s store holds, of every run, oldest first, as `(run_id, kind)`; none while the store has no
    `events` table."""
    with w.app.run_store.connect() as connection:
        if connection.execute("SELECT 1 FROM sqlite_master WHERE name = 'events'").fetchone() is None:
            return []
        rows = connection.execute("SELECT run_id, kind FROM events ORDER BY seq").fetchall()
    return [(row["run_id"], row["kind"]) for row in rows]


def unscripted(w: Wired) -> Pause:
    """A replan's pause for a test that scripted none: awaited, it raises `AssertionError` whose message names the
    `text` of the last event of `w`'s store, of any run and any kind, whose payload has `code` `board_change_refused`,
    or says that there is no `board_change_refused` notice yet."""

    async def pause(_seconds: float) -> None:
        texts = [payload.get("text") for payload in _payloads(w) if payload.get("code") == "board_change_refused"]
        seen = (
            f"the last board_change_refused notice says {texts[-1]!r}" if texts
            else "there is no board_change_refused notice yet"
        )
        raise AssertionError(f"a replan waited for its board and the test scripted no pause: {seen}")

    return pause


def _payloads(w: Wired) -> list[dict[str, Any]]:
    with w.app.run_store.connect() as connection:
        if connection.execute("SELECT 1 FROM sqlite_master WHERE name = 'events'").fetchone() is None:
            return []
        rows = connection.execute("SELECT payload FROM events ORDER BY seq").fetchall()
    return [payload for payload in (json.loads(row["payload"]) for row in rows) if isinstance(payload, dict)]


def blocked_into_a_cycle(w: Wired, title: str, blocker: str) -> None:
    """Make the card `title` blocked by the card `blocker` too, through `unlit export` and `unlit import --yes` of the
    whole board, since `unlit add` and `unlit update` refuse an edge that closes a cycle."""
    with _reimported(w) as cards:
        for card in _cards(cards):
            if card["id"] == w.ids[title]:
                card["blocked_by"].append(w.ids[blocker])


def under_id(w: Wired, title: str, card_id: str) -> Wired:
    """`w` with `card_id` as the id of its root card `title`, which blocks no card, through `unlit export` and
    `unlit import --yes` of the whole board, since `unlit add` mints only UUIDs."""
    with _reimported(w) as cards:
        for card in cards:
            if card["id"] == w.ids[title]:
                card["id"] = card_id
    return replace(w, ids={**w.ids, title: card_id})


@contextlib.contextmanager
def _reimported(w: Wired) -> Iterator[list[dict]]:
    snapshot = SANDBOX / "snapshot.json"
    with contextlib.chdir(w.repository):
        data = json.loads(_invoked(w.app, "export"))["data"]
        yield data["projects"][0]["cards"]
        snapshot.write_text(json.dumps(data), encoding="utf-8")
        _invoked(w.app, "import", "--yes", str(snapshot))


def _cards(cards: list[dict]) -> Iterator[dict]:
    for card in cards:
        yield card
        yield from _cards(card["children"])


def _seeded(app: App, root: Path, cards: Sequence[CardSeed], initialized: bool) -> dict[str, str]:
    ids: dict[str, str] = {}
    if not cards and not initialized:
        return ids
    with contextlib.chdir(root):
        _invoked(app, "init")
        _added(app, cards, ids)
    return ids


def _added(app: App, cards: Sequence[CardSeed], ids: dict[str, str]) -> None:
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


def _checkpointed(app: App, root: Path, checkpoints: Sequence[RunCheckpoint], now: datetime) -> None:
    if not checkpoints:
        return
    records = app.ports.runs.records
    records.locate(root)
    with records.hold(checkpoints[0].run_id, ()):
        pass
    with app.run_store.connect() as connection:
        project = connection.execute("SELECT id FROM projects WHERE repo_dir = ?", (str(root),)).fetchone()["id"]
        for seed in checkpoints:
            saved_at = seed.saved_at if seed.saved_at is not None else now
            connection.execute(
                "INSERT INTO checkpoints (project_id, run_id, card_id, seq, workflow, digest, reason, agent, saved_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    project, seed.run_id, seed.card_id, seed.seq, seed.workflow, seed.digest, seed.reason,
                    json.dumps(dict(seed.agent)), saved_at.isoformat(),
                ),
            )
        connection.commit()
