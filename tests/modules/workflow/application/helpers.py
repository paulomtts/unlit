"""The workflow controller built over fakes, for the walk-subtask use case and for the git and merge step use cases, and
the commands and checkpoints their tests send."""

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import Mock

from tests.fakes.fake_agent_launcher import FakeAgentLauncher
from tests.fakes.fake_board_port import FakeBoardPort
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_dispatch_files import FakeDispatchFiles
from tests.fakes.fake_files import FakeFiles
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.fake_recorded_runs import FakeRecordedRuns
from tests.fakes.fake_repo_doc_reader import FakeRepoDocReader
from tests.fakes.fake_repository_lock import FakeRepositoryLock
from tests.fakes.fake_sleeper import FakeSleeper
from tests.fakes.fake_subtask_engine import FakeSubtaskEngine
from tests.fakes.fake_suite_logs import FakeSuiteLogs
from tests.modules.workflow.application.services.declared_workflows import declared, role_files
from tests.modules.workflow.application.services.worktree_answers import BASE, BRANCH, REPO, WT
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.application.controller import WorkflowController
from unlit.modules.workflow.application.ports.checkpoint_journal import CheckpointJournal
from unlit.modules.workflow.application.ports.phase_journal import PhaseJournal
from unlit.modules.workflow.application.ports.step_journal import StepJournal
from unlit.modules.workflow.application.services.agent_runner import AgentRunnerService
from unlit.modules.workflow.application.services.attempt_service import AttemptService
from unlit.modules.workflow.application.services.check_service import CheckService
from unlit.modules.workflow.application.services.checkpoint_service import CheckpointService
from unlit.modules.workflow.application.services.declared_workflows_service import DeclaredWorkflowsService
from unlit.modules.workflow.application.services.gate_evaluation import GateEvaluationService
from unlit.modules.workflow.application.services.integrate_service import IntegrateService
from unlit.modules.workflow.application.services.merge_gate_service import MergeGateService
from unlit.modules.workflow.application.services.repository_git_service import RepositoryGitService
from unlit.modules.workflow.application.services.rollup import RollupService
from unlit.modules.workflow.application.services.stale_base_service import StaleBaseService
from unlit.modules.workflow.application.services.step_runner import StepRunnerService
from unlit.modules.workflow.application.services.suite_verdict_service import SuiteVerdictService
from unlit.modules.workflow.application.services.verify import VerifyService
from unlit.modules.workflow.application.services.walk_service import WalkService
from unlit.modules.workflow.application.services.worktree_service import WorktreeService
from unlit.modules.workflow.contract import (
    AgentSettings,
    Card,
    CheckpointRecord,
    RunPlace,
    SavedCheckpoint,
    SubtaskSummary,
    WalkSubtask,
)
from unlit.modules.workflow.domain.dispatch import RunnerSettings
from unlit.modules.workflow.domain.step_run import StepSettings
from unlit.modules.workflow.domain.walk_plan import WalkPlan

NOW = datetime(2026, 12, 3, 2, 7, tzinfo=UTC)
STORY = "b4c2c86a"
RUN = RunPlace("run-1", Path("/d/unlit/runs/run-1"))
CARD = Card(id="e12a99f9-c597-45ac-93f4-38769e84fb36", title="Walk one subtask", status="in_progress")
TASK_DIGEST = declared().service.task().digest()
SAVED_NAME = "run-0:card-1"
REPO_DOCS = {"CLAUDE.md": "the claude doc\n"}


@dataclass(frozen=True)
class Subtask:
    """The facts of one subtask, as a caller's record gives them."""

    card_id: str = "card-1"
    branch: str = BRANCH
    base_branch: str = BASE
    worktree_path: Path | None = Path(WT)


def a_command(**changes: object) -> WalkSubtask:
    """A `task` walk of `Subtask()` in `RUN` for `CARD`, with `changes` applied."""
    fields: dict[str, object] = {
        "workflow": "task", "story_id": STORY, "subtask": Subtask(), "repo_dir": Path(REPO), "run": RUN,
        "agents": AgentSettings("direct"), "card": CARD,
    }
    return WalkSubtask(**(fields | changes))


def a_saved(agent: dict | None = None, digest: str = TASK_DIGEST, floor=None) -> SavedCheckpoint:
    """Checkpoint #7 of run `run-0` for `card-1`, a `turn` row of the `task` workflow; its agent `agent`, by default one
    named `SAVED_NAME` whose next turn is `plan` at loop 0."""
    state = agent if agent is not None else {
        "name": SAVED_NAME, "current_turn": None, "queue": [{"kwargs": {"phase": "plan", "loop": 0}}],
    }
    return SavedCheckpoint("run-0", "card-1", 7, CheckpointRecord("task", digest, "turn", state, NOW, floor))


def echo_warnings(plan: WalkPlan) -> SubtaskSummary:
    """A clean summary carrying the warnings the service handed the engine."""
    return SubtaskSummary(warnings=list(plan.deps.warnings))


@dataclass
class Walk:
    service: WalkService
    controller: WorkflowController
    engine: FakeSubtaskEngine
    git: FakeGitPort
    files: FakeFiles
    built: list[tuple]


def walk_parts(
    engine: FakeSubtaskEngine | None = None,
    git: FakeGitPort | None = None,
    files: FakeFiles | None = None,
    lock: FakeRepositoryLock | None = None,
    runner: FakeCommandRunner | None = None,
    board: FakeBoardPort | None = None,
    workflows: DeclaredWorkflowsService | None = None,
) -> Walk:
    """The controller over fakes: `engine` by default answers `echo_warnings`; `git` by default answers nothing (any
    command is a test bug); `files` by default holds the folder `WT`, so a resume keeps its worktree; `lock` by default
    journals into a list of its own and is never busy. `runner` by default answers nothing (any command is a test bug)
    and knows no folder; the suite's logs are never written. The check service shares `runner`, `files` and `git`, and
    never writes its logs. `board` by default is an empty board. `workflows` by default is `declared().service`. `built`
    holds, in order, what each per-walk service was built for: `("agent_runner", settings, stop)`, `("checkpoints",
    run)` and `("steps", settings)`."""
    engine = FakeSubtaskEngine(echo_warnings) if engine is None else engine
    git = FakeGitPort() if git is None else git
    files = FakeFiles(folders=[Path(WT)]) if files is None else files
    lock = FakeRepositoryLock() if lock is None else lock
    runner = FakeCommandRunner() if runner is None else runner
    board = FakeBoardPort() if board is None else board
    dispatch_files = FakeDispatchFiles()
    attempts = AttemptService(dispatch_files)
    gates = GateEvaluationService()
    clock = FakeClock(NOW)
    roles = role_files()
    launcher = FakeAgentLauncher(dispatch_files, [], [])
    sleeper = FakeSleeper()
    recorded = FakeRecordedRuns({})
    built: list[tuple] = []

    def agent_runner(settings: RunnerSettings, stop: StopSignal) -> AgentRunnerService:
        built.append(("agent_runner", settings, stop))
        return AgentRunnerService(
            roles=roles, launcher=launcher, journal=Mock(spec=PhaseJournal), attempts=attempts, gates=gates,
            clock=clock, settings=settings, sleeper=sleeper, stop=stop, recorded=recorded,
        )

    def checkpoints(run: RunPlace) -> CheckpointService:
        built.append(("checkpoints", run))
        return CheckpointService(journal=Mock(spec=CheckpointJournal), attempts=attempts, wall_clock=clock, run=run)

    def steps(settings: StepSettings) -> StepRunnerService:
        built.append(("steps", settings))
        return StepRunnerService(
            journal=Mock(spec=StepJournal), attempts=attempts, gates=gates, clock=clock, settings=settings
        )

    worktree = WorktreeService(git, files, lock, StaleBaseService(git, lock))
    workflows = declared().service if workflows is None else workflows
    service = WalkService(
        engine=engine,
        workflows=workflows,
        worktree=worktree,
        files=files,
        repo_docs=FakeRepoDocReader({Path(REPO): REPO_DOCS}),
        agent_runner=agent_runner,
        checkpoints=checkpoints,
        steps=steps,
        clock=clock,
    )
    controller = WorkflowController(
        service,
        worktree=worktree,
        integrate=IntegrateService(git, worktree),
        merge_gate=MergeGateService(git, files),
        repository=RepositoryGitService(git, lock),
        suite=SuiteVerdictService(VerifyService(runner, FakeSuiteLogs())),
        checks=CheckService(runner, FakeSuiteLogs(), files, git),
        rollup=RollupService(board),
        workflows=workflows,
    )
    return Walk(service, controller, engine, git, files, built)


def step_parts(
    answers: dict[tuple[str, ...], object] | None = None,
    files: FakeFiles | None = None,
    busy: tuple[str, ...] = (),
    board: FakeBoardPort | None = None,
) -> Walk:
    """The controller over fakes for the git, merge and board step use cases: git answers `answers` (any other command
    is a test bug); the lock journals each hold into `git.calls`, interleaved with the git argvs, and holds each of
    `busy` as held by another holder; `files` by default holds nothing; `board` by default is an empty board."""
    git = FakeGitPort(answers or {})
    files = FakeFiles() if files is None else files
    return walk_parts(git=git, files=files, lock=FakeRepositoryLock(journal=git.calls, busy=busy), board=board)
