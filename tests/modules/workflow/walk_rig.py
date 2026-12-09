"""The workflow controller built over the real walk, engine and declared workflows, with a fake for every port, so a
card can be walked through `task` or `integrate` again and again in one world: what one walk leaves in its attempt
folders, in git, on the board and in the run's records is what the next walk finds. Each walk's journal writes are kept
in a `Walked`."""

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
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
from tests.fakes.fake_scratch import FakeScratch
from tests.fakes.fake_sleeper import FakeSleeper
from tests.fakes.fake_suite_logs import FakeSuiteLogs
from tests.modules.workflow.application.helpers import Subtask
from tests.modules.workflow.application.services import docs_commit_answers
from tests.modules.workflow.application.services.declared_workflows import role_files
from tests.modules.workflow.application.services.integrate_answers import finished
from tests.modules.workflow.application.services.worktree_answers import (
    BASE,
    BRANCH,
    LIST,
    NO_ORIGIN,
    PROBE,
    REFS,
    REPO,
    VERIFY_LOCAL,
    WT,
    add,
    porcelain,
    refs,
    rev_list,
)
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.adapters.pygents_engine import PygentsEngine
from unlit.modules.workflow.adapters.thread_bridge import ThreadBridge
from unlit.modules.workflow.application.controller import WorkflowController
from unlit.modules.workflow.application.logic.docs_commit import SUBJECT_TEMPLATE, TRAILER_PREFIX, plan_hash
from unlit.modules.workflow.application.logic.document_paths import document_paths
from unlit.modules.workflow.application.ports.checkpoint_journal import CheckpointJournal
from unlit.modules.workflow.application.ports.phase_journal import PhaseJournal
from unlit.modules.workflow.application.ports.step_journal import StepJournal
from unlit.modules.workflow.application.services.agent_runner import AgentRunnerService
from unlit.modules.workflow.application.services.attempt_service import AttemptService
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
    SubtaskWalked,
    WalkSubtask,
    WalkSubtaskResult,
)
from unlit.modules.workflow.domain.command_result import CommandResult
from unlit.modules.workflow.domain.dispatch import Dispatch, HarnessNames, ProcessEnd, RunnerSettings
from unlit.modules.workflow.domain.errors import GitError
from unlit.modules.workflow.domain.journal import AttemptRecord, PhaseRecord, RecordedPhase, RecordedRun, RecordedSubtask
from unlit.modules.workflow.domain.results import (
    CriticResult,
    ExploreResult,
    FixResult,
    ImplementResult,
    PlanResult,
    ResolveResult,
    ReviewResult,
    SpecResult,
    Verification,
)
from unlit.modules.workflow.domain.step_run import StepSettings

NOW = datetime(2026, 12, 3, 2, 7, tzinfo=UTC)
STORY = "b4c2c86a"
CARD = Card(id="6215a331-2bbe-4093-b12c-242769c5049a", title="The engine's loop", status="in_progress")
CARD_ID = CARD.id
RUN = RunPlace("run-1", Path("/d/unlit/runs/run-1"))
OTHER_RUN = RunPlace("run-2", Path("/d/unlit/runs/run-2"))
COMMANDS = ("uv run pytest -q",)
SUBTASK = Subtask(card_id=CARD_ID)
TASK_AGENT_ROLES = ("explorer", "spec_author", "spec_critic", "planner", "plan_critic", "coder", "reviewer")
TASK_AGENT_PHASES = ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review")
TASK_STEPS = ("worktree", "mark_in_progress", "plan_check", "mark_validated", "docs_commit", "verify", "mark_done")
HARNESSES = HarnessNames(frozenset({"claude"}), "claude")
CLEAN_END = ProcessEnd(0, False, 1.0, None)
SUMMARY = "the walk binds every gate by name from the table the engine builds, so each gate names keys it holds"
INTEGRATE_CONTEXT: Mapping[str, object] = {"merge_tip": "m5/story-a", "conflict_files": ["a.js"]}
GATE_CONTEXT: Mapping[str, object] = {
    "suite_cmds": list(COMMANDS),
    "allow_no_verification": False,
    "caller_provided": False,
    "provided_verification": None,
}
SPEC_BODY = docs_commit_answers.SPEC_BODY
PLAN_BODY = docs_commit_answers.PLAN_BODY
PLAN_HASH = plan_hash(PLAN_BODY.encode("utf-8"))
GREEN = CommandResult(0, "1 passed\n", "")
CHECKER = ("chk --format findings",)
"""The checker commands of a checked walk; their argv shares no token with `COMMANDS`."""
CHECKER_TOKEN = "chk"
"""The token by which the rig's runner tells a checker command from any other."""
ATTEMPT_PHASES = ("verify", "check", "recheck")
"""The steps that write logs into attempt folders `<phase>.1` to `<phase>.9` of the card in `RUN` and `OTHER_RUN`."""


def clean_check() -> str:
    """A findings document holding no finding, as a checker prints it."""
    return json.dumps({"findings": []}) + "\n"


def found(message: str) -> str:
    """A findings document holding one finding whose message is `message`, as a checker prints it."""
    return json.dumps({"findings": [{"message": message}]}) + "\n"


class Crash(BaseException):
    """A process death; nothing may catch it."""


def declared_over(
    git: FakeGitPort, files: FakeFiles, board: FakeBoardPort, runner: FakeCommandRunner, logs: FakeSuiteLogs
) -> DeclaredWorkflowsService:
    """The declared workflows, their steps bound to services over the given fakes."""
    lock = FakeRepositoryLock()
    return DeclaredWorkflowsService(
        WorktreeService(git, files, lock, StaleBaseService(git, lock)),
        PlanCheckService(files),
        DocsCommitService(git, files, DocsBackfillService(git, FakeScratch(), FakeClock(NOW))),
        RollupService(board),
        VerifyService(runner, logs),
        MergeGateService(git, files),
        CheckService(runner, logs, files, git),
        role_files(),
    )


DOCUMENTS = document_paths(
    declared_over(FakeGitPort(), FakeFiles(), FakeBoardPort(), FakeCommandRunner(), FakeSuiteLogs()).task(), CARD
)
SPEC_PATH = DOCUMENTS["spec_path"]
PLAN_PATH = DOCUMENTS["plan_path"]


def explored(full_suite: Sequence[str] = COMMANDS) -> str:
    """An explore result naming `full_suite` as the verification commands."""
    verification = Verification(full_suite=list(full_suite), typecheck="", lint=[])
    return ExploreResult(refused=False, reason=None, summary=SUMMARY, verification=verification).model_dump_json()


def criticised(blockers: bool = False) -> str:
    """A critic's result, with blockers or none."""
    reason = "the spec skips the read shim" if blockers else None
    return CriticResult(blockers=blockers, reason=reason, summary=SUMMARY).model_dump_json()


def implemented(blocked: bool = False) -> str:
    """A coder's result, blocked or not, reporting `PLAN_HASH`."""
    reason = "the baseline suite was already red" if blocked else None
    return ImplementResult(blocked=blocked, blocked_reason=reason, resumed=False, plan_hash=PLAN_HASH,
                           report=SUMMARY).model_dump_json()


def reviewed(blockers: Sequence[str] = ()) -> str:
    """A reviewer's result leaving `blockers` open, on a branch of one tagged commit, reporting `PLAN_HASH`."""
    return ReviewResult(findings=[], unresolved_blockers=list(blockers), fix_summary="nothing needed fixing",
                        porcelain="", commit_count=1, tagged_count=1, plan_hash=PLAN_HASH).model_dump_json()


def resolved(merged: bool = True) -> str:
    """A resolver's result claiming the merge `merged` or not."""
    return ResolveResult(resolved=merged, summary=SUMMARY).model_dump_json()


CLEAN: Mapping[str, str] = {
    "explorer": explored(),
    "spec_author": SpecResult(path=SPEC_PATH, note=None).model_dump_json(),
    "spec_critic": criticised(),
    "planner": PlanResult(path=PLAN_PATH, self_reviewed=True, note=None).model_dump_json(),
    "plan_critic": criticised(),
    "coder": implemented(),
    "reviewer": reviewed(),
    "resolver": resolved(),
    "fixer": FixResult(fixed=True, summary=SUMMARY).model_dump_json(),
}
"""Per role, a result text that validates against its phase's result model and passes its phase's gates."""


PROTECTED_LISTED = (
    "-C", WT, "--no-replace-objects", "--literal-pathspecs", "ls-files", "-z", "--cached", "--others",
    "--exclude-per-directory=.gitignore", "--", "unlit.toml", ".gitignore",
)
"""The listing a check's fingerprint asks git for in `WT`, with no protected entry but `unlit.toml`."""

PROTECTED_IGNORED = (
    "-C", WT, "--no-replace-objects", "--literal-pathspecs", "ls-files", "-z", "--others", "--ignored",
    "--exclude-per-directory=.gitignore", "--", "unlit.toml", ".gitignore",
)
"""The untracked, ignored files a check's fingerprint asks git for in `WT`, with no protected entry but `unlit.toml`."""

PROTECTED_COMMITTED = (
    "-C", WT, "--no-replace-objects", "--literal-pathspecs", "ls-tree", "-r", "-z", "HEAD", "--", "unlit.toml", ".gitignore",
)
"""The tree entries a check's fingerprint asks git for in `WT`, with no protected entry but `unlit.toml`."""

HIDDEN_FLAGS = ("-C", WT, "--no-replace-objects", "ls-files", "-v", "-z")
"""The index listing with its flags that the fixer's commit gate asks git for in `WT`."""

FIX_STATUS = ("-C", WT, "--no-replace-objects", "status", "--porcelain", "--untracked-files=all")
"""The status the fixer's commit gate asks git for in `WT`."""


def clean_git() -> dict[tuple[str, ...], object]:
    """What git answers a `task` walk that adds `WT` on the existing branch and commits the spec and the plan, and an
    `integrate` walk whose merge in `WT` is committed and clean; a check's fingerprint finds `unlit.toml` listed but not
    committed, and the index hides nothing."""
    return {
        PROTECTED_LISTED: "unlit.toml\0",
        PROTECTED_IGNORED: "",
        PROTECTED_COMMITTED: "",
        HIDDEN_FLAGS: "",
        FIX_STATUS: "",
        REFS: refs(BASE, BRANCH),
        LIST: porcelain((REPO, BASE)),
        PROBE: NO_ORIGIN,
        VERIFY_LOCAL: GitError("no output", argv=list(VERIFY_LOCAL), exit_code=1),
        add(WT, BRANCH): "",
        rev_list(): "1\n",
        docs_commit_answers.ignore(SPEC_PATH): docs_commit_answers.not_ignored(SPEC_PATH),
        docs_commit_answers.ignore(PLAN_PATH): docs_commit_answers.not_ignored(PLAN_PATH),
        **docs_commit_answers.on_main("1" * 40),
        ("-C", WT, "add", "--", SPEC_PATH, PLAN_PATH): "",
        ("-C", WT, "diff", "--cached", "--name-only", "--", SPEC_PATH, PLAN_PATH): f"{SPEC_PATH}\n{PLAN_PATH}\n",
        ("-C", WT, "commit", "-m", SUBJECT_TEMPLATE.format(title=CARD.title), "-m", f"{TRAILER_PREFIX}{PLAN_HASH}",
         "--", SPEC_PATH, PLAN_PATH): "",
        **finished(),
    }


class CheckingRunner(FakeCommandRunner):
    """A `FakeCommandRunner` answering every argv that holds `CHECKER_TOKEN` with the next of `checker` (the last
    repeats), recorded in `calls` as the fake records it; any other argv is answered as the fake answers it."""

    def __init__(
        self,
        checker: Sequence[CommandResult],
        answers: Sequence[tuple[Sequence[str], CommandResult | BaseException]],
        *,
        directories: Sequence[str],
    ) -> None:
        super().__init__(answers, directories=directories)
        self.checker = list(checker)
        self.checked = 0

    def run(self, argv: list[str], cwd: str, env: Mapping[str, str] | None) -> CommandResult:
        if CHECKER_TOKEN not in argv:
            return super().run(argv, cwd, env)
        self.calls.append((list(argv), cwd, None if env is None else dict(env)))
        answer = self.checker[min(self.checked, len(self.checker) - 1)]
        self.checked += 1
        return answer


class ScriptedLauncher(FakeAgentLauncher):
    """A `FakeAgentLauncher` of the `claude` harness answering by the dispatch's role.

    Each launch of role `r` is recorded as the fake records it, then `on_launch[r]()` is called when set; the next text
    of `results[r]` lands at the result path (the last repeats; a role absent from `results` lands `CLEAN[r]`; `None`
    lands nothing); the next end of `ends[r]` is answered (the last repeats; absent, a clean exit), raised when it is a
    `BaseException`."""

    def __init__(
        self,
        files: FakeDispatchFiles,
        results: Mapping[str, Sequence[str | None]] | None = None,
        ends: Mapping[str, Sequence[ProcessEnd | BaseException]] | None = None,
        on_launch: Mapping[str, Callable[[], None]] | None = None,
        authoring: Mapping[str, Callable[[], None]] | None = None,
    ) -> None:
        super().__init__(files, [], [], HARNESSES)
        self.authoring = dict(authoring or {})
        self.texts = dict(results or {})
        self.role_ends = dict(ends or {})
        self.on_launch = dict(on_launch or {})
        self.roles: list[str] = []

    def launch(self, dispatch: Dispatch, *, mode: str, stdout_path: Path) -> ProcessEnd:
        role = dispatch.role
        index = self.count(role)
        self.roles.append(role)
        texts = self.texts.get(role, [CLEAN.get(role)])
        ends = self.role_ends.get(role, [CLEAN_END])
        self.results = [*([None] * len(self.calls)), texts[min(index, len(texts) - 1)]]
        self.ends = [*([CLEAN_END] * len(self.calls)), ends[min(index, len(ends) - 1)]]
        authored = self.authoring.get(role)
        if authored is not None:
            authored()
        hook = self.on_launch.get(role)
        if hook is not None:
            hook()
        return super().launch(dispatch, mode=mode, stdout_path=stdout_path)

    def launched(self) -> list[str]:
        """The role of every launch, in order."""
        return list(self.roles)

    def count(self, role: str) -> int:
        """How many times `role` was launched."""
        return self.roles.count(role)


@dataclass(frozen=True)
class Faults:
    """What one walk's journal writes raise, each once, at the first write it matches, instead of the write:
    `checkpoint` the n-th `save_checkpoint` of the walk (from 1); `checkpoint_reason` the first save with that reason;
    `step` the step `record_phase` of `(phase, status)`; `agent` the agent `record_phase` of `(phase, status)`;
    `subtask` the `record_subtask` with that status. `after_agent` is raised after the agent `record_phase` of
    `(phase, status)` was recorded."""

    checkpoint: Mapping[int, BaseException] = field(default_factory=dict)
    checkpoint_reason: Mapping[str, BaseException] = field(default_factory=dict)
    step: Mapping[tuple[str, str], BaseException] = field(default_factory=dict)
    agent: Mapping[tuple[str, str], BaseException] = field(default_factory=dict)
    subtask: Mapping[str, BaseException] = field(default_factory=dict)
    after_agent: Mapping[tuple[str, str], BaseException] = field(default_factory=dict)


@dataclass
class Walked:
    """What one walk in `run` wrote, in order: its checkpoints; its step rows as `(phase, status)` and as records; its
    agent phase rows likewise; its attempts as `(phase, attempt)`; its subtask statuses. `result` is `None` when the
    walk crashed."""

    run: RunPlace
    result: WalkSubtaskResult | None = None
    checkpoints: list[CheckpointRecord] = field(default_factory=list)
    steps: list[tuple[str, str]] = field(default_factory=list)
    step_records: list[PhaseRecord] = field(default_factory=list)
    agent_phases: list[tuple[str, str]] = field(default_factory=list)
    agent_records: list[PhaseRecord] = field(default_factory=list)
    attempts: list[tuple[str, AttemptRecord]] = field(default_factory=list)
    statuses: list[str] = field(default_factory=list)

    @property
    def summary(self) -> SubtaskSummary:
        """The summary of a `SubtaskWalked` result; `AssertionError` naming the result otherwise."""
        if not isinstance(self.result, SubtaskWalked):
            raise AssertionError(f"the walk did not end SubtaskWalked: {self.result!r}")
        return self.result.summary

    def latest(self) -> SavedCheckpoint:
        """The last checkpoint saved, as the run's store holds it, numbered from 0 in the walk."""
        return SavedCheckpoint(self.run.run_id, CARD_ID, len(self.checkpoints) - 1, self.checkpoints[-1])

    def reasons(self) -> list[str]:
        """The reason of every checkpoint saved, in order."""
        return [record.reason for record in self.checkpoints]

    def step_names(self) -> list[str]:
        """The steps recorded `started`, in order."""
        return [name for name, status in self.steps if status == "started"]


class Journals:
    """The three fire-only journals of one walk, each a `Mock(spec=<Port>)` writing into `walked` and raising
    `faults`."""

    def __init__(self, walked: Walked, faults: Faults) -> None:
        self.walked = walked
        self.faults = faults
        self.fired: set[tuple[str, object]] = set()
        self.saves = 0
        self.phase = Mock(spec=PhaseJournal)
        self.phase.record_phase.side_effect = self.record_agent_phase
        self.phase.record_attempt.side_effect = self.record_attempt
        self.step = Mock(spec=StepJournal)
        self.step.record_phase.side_effect = self.record_step
        self.step.record_subtask.side_effect = self.record_subtask
        self.checkpoint = Mock(spec=CheckpointJournal)
        self.checkpoint.save_checkpoint.side_effect = self.save_checkpoint

    def fault(self, kind: str, faults: Mapping[Any, BaseException], key: object) -> BaseException | None:
        if key not in faults or (kind, key) in self.fired:
            return None
        self.fired.add((kind, key))
        return faults[key]

    def save_checkpoint(self, card_id: str, record: CheckpointRecord) -> None:
        self.saves += 1
        error = self.fault("checkpoint", self.faults.checkpoint, self.saves)
        error = error or self.fault("reason", self.faults.checkpoint_reason, record.reason)
        if error is not None:
            raise error
        stored = json.loads(json.dumps(record.agent, sort_keys=True))
        self.walked.checkpoints.append(replace(record, agent=stored))

    def record_step(self, story_id: str, card_id: str, phase: PhaseRecord) -> None:
        key = (phase.name, phase.status)
        error = self.fault("step", self.faults.step, key)
        if error is not None:
            raise error
        self.walked.steps.append(key)
        self.walked.step_records.append(phase)

    def record_subtask(self, story_id: str, subtask: object, status: str) -> None:
        error = self.fault("subtask", self.faults.subtask, status)
        if error is not None:
            raise error
        self.walked.statuses.append(status)

    def record_agent_phase(self, story_id: str, card_id: str, phase: PhaseRecord) -> None:
        key = (phase.name, phase.status)
        error = self.fault("agent", self.faults.agent, key)
        if error is not None:
            raise error
        self.walked.agent_phases.append(key)
        self.walked.agent_records.append(phase)
        after = self.fault("after_agent", self.faults.after_agent, key)
        if after is not None:
            raise after

    def record_attempt(self, story_id: str, card_id: str, phase_name: str, attempt: AttemptRecord) -> None:
        self.walked.attempts.append((phase_name, attempt))


class Rig:
    """One world in which `CARD`'s subtask is walked again and again, each walk by a newly built controller.

    By default every phase of `task` and `integrate` passes: git adds `WT` on the existing branch, commits the spec and
    the plan and finds the merge finished; the files hold `WT`, and the spec author's and the planner's launches write the
    spec and the validated plan; the board holds `CARD`; every command answers `suite`, but a command matched by
    `answers` (each `(when, answer)` as `FakeCommandRunner` takes it, tried first) and a checker command, which answers
    the next of `checker` (the last repeats; by default one clean findings document); every role answers `CLEAN`. The
    attempt folders of `ATTEMPT_PHASES` and of `step_phases` exist for the suite logs and the files.
    `results`, `ends` and `on_launch` script the launcher by role (see `ScriptedLauncher`);
    `git` overrides git's answers by argv; `worktree_files` adds files under `WT` by relative name;
    `board` and `sleeper` replace those fakes.
    Every walk, crashed or not, is folded into `recorded` under its run, as the run's events would hold it.
    """

    def __init__(
        self,
        *,
        results: Mapping[str, Sequence[str | None]] | None = None,
        ends: Mapping[str, Sequence[ProcessEnd | BaseException]] | None = None,
        on_launch: Mapping[str, Callable[[], None]] | None = None,
        git: Mapping[tuple[str, ...], object] | None = None,
        board: FakeBoardPort | None = None,
        sleeper: FakeSleeper | None = None,
        suite: CommandResult = GREEN,
        worktree_files: Mapping[str, str] | None = None,
        checker: Sequence[CommandResult] = (CommandResult(0, clean_check(), ""),),
        answers: Sequence[tuple[Sequence[str], CommandResult | BaseException]] = (),
        step_phases: Sequence[str] = (),
    ) -> None:
        attempt_folders = [run.folder / CARD_ID / f"{phase}.{n}" for run in (RUN, OTHER_RUN)
                           for phase in (*ATTEMPT_PHASES, *step_phases) for n in range(1, 10)]
        self.clock = FakeClock(NOW)
        self.git = FakeGitPort({**clean_git(), **(git or {})})
        self.files = FakeFiles(files={Path(WT) / name: body for name, body in (worktree_files or {}).items()},
                               folders=[Path(WT), *attempt_folders])
        self.board = FakeBoardPort() if board is None else board
        self.board.add_card(CARD.title, card_id=CARD_ID, status="in_progress")
        self.runner = CheckingRunner(checker, [*answers, (["uv"], suite)], directories=[WT])
        self.logs = FakeSuiteLogs(attempt_folders)
        self.sleeper = FakeSleeper() if sleeper is None else sleeper
        self.dispatch_files = FakeDispatchFiles()
        self.launcher = ScriptedLauncher(self.dispatch_files, results, ends, on_launch, self.authoring())
        self.recorded = FakeRecordedRuns({})
        self.last = Walked(RUN)

    def authoring(self) -> dict[str, Callable[[], None]]:
        """What the spec author's launch and the planner's launch write under `WT`: the spec and the plan."""
        written = {"spec_author": (SPEC_PATH, SPEC_BODY), "planner": (PLAN_PATH, PLAN_BODY)}

        def author(path: str, body: str) -> Callable[[], None]:
            return lambda: self.files.write(Path(WT) / path, body)

        return {role: author(path, body) for role, (path, body) in written.items()}

    def walk(self, *, run: RunPlace = RUN, faults: Faults = Faults(), **changes: Any) -> Walked:
        """Walk `CARD`'s subtask once in `run` with a newly built controller and return what it wrote; `changes`
        override any field of the default command (a `task` walk with `COMMANDS`, `CARD`, `GATE_CONTEXT` and the
        `direct` launcher). A `BaseException` that is not an `Exception` propagates, `last` set and the walk recorded
        first."""
        walked = Walked(run)
        self.last = walked
        journals = Journals(walked, faults)
        try:
            walked.result = self.controller(journals).walk_subtask(self.command(run, **changes))
        finally:
            self.record(walked)
        return walked

    def command(self, run: RunPlace, **changes: Any) -> WalkSubtask:
        """The default command in `run`, `changes` applied."""
        fields: dict[str, Any] = {
            "workflow": "task", "story_id": STORY, "subtask": SUBTASK, "repo_dir": Path(REPO), "run": run,
            "agents": AgentSettings("direct"), "commands": COMMANDS, "card": CARD, "extra_context": GATE_CONTEXT,
        }
        return WalkSubtask(**(fields | changes))

    def controller(self, journals: Journals) -> WorkflowController:
        """A new controller over new services, the rig's fakes and `journals`."""
        attempts = AttemptService(self.dispatch_files)
        gates = GateEvaluationService()
        lock = FakeRepositoryLock()

        def agent_runner(settings: RunnerSettings, stop: StopSignal) -> AgentRunnerService:
            return AgentRunnerService(
                roles=role_files(), launcher=self.launcher, journal=journals.phase, attempts=attempts, gates=gates,
                clock=self.clock, settings=settings, sleeper=self.sleeper, stop=stop, recorded=self.recorded,
                cancelled=ThreadBridge.cancelled,
            )

        def checkpoints(run: RunPlace) -> CheckpointService:
            return CheckpointService(journal=journals.checkpoint, attempts=attempts, wall_clock=self.clock, run=run,
                                     recorded=self.recorded)

        def steps(settings: StepSettings) -> StepRunnerService:
            return StepRunnerService(journal=journals.step, attempts=attempts, gates=gates, clock=self.clock,
                                     settings=settings, cancelled=ThreadBridge.cancelled)

        worktree = WorktreeService(self.git, self.files, lock, StaleBaseService(self.git, lock))
        workflows = declared_over(self.git, self.files, self.board, self.runner, self.logs)
        service = WalkService(
            engine=PygentsEngine(),
            workflows=workflows,
            worktree=worktree,
            files=self.files,
            repo_docs=FakeRepoDocReader({Path(REPO): {}}),
            agent_runner=agent_runner,
            checkpoints=checkpoints,
            steps=steps,
            clock=self.clock,
        )
        return WorkflowController(
            service,
            worktree=worktree,
            integrate=IntegrateService(self.git, worktree),
            merge_gate=MergeGateService(self.git, self.files),
            repository=RepositoryGitService(self.git, lock),
            suite=SuiteVerdictService(VerifyService(self.runner, self.logs)),
            checks=CheckService(self.runner, self.logs, self.files, self.git),
            rollup=RollupService(self.board),
            workflows=workflows,
        )

    def record(self, walked: Walked) -> None:
        """Fold `walked`'s agent phase rows and attempts into the recorded run of `walked.run`: a phase replaced by name,
        an attempt by its number within the phase, what was there before kept."""
        phases: dict[str, PhaseRecord] = {}
        attempts: dict[str, dict[int, AttemptRecord]] = {}
        held = self.recorded.runs.get(walked.run.run_id)
        known = () if not isinstance(held, RecordedRun) else held.subtasks[0].phases
        for recorded in known:
            phases[recorded.phase.name] = recorded.phase
            attempts[recorded.phase.name] = {attempt.n: attempt for attempt in recorded.attempts}
        for record in walked.agent_records:
            phases[record.name] = record
        for name, attempt in walked.attempts:
            attempts.setdefault(name, {})[attempt.n] = attempt
        folded = tuple(RecordedPhase(record, tuple(attempts.get(name, {}).values())) for name, record in phases.items())
        self.recorded.runs[walked.run.run_id] = RecordedRun(walked.run.run_id, (RecordedSubtask(STORY, CARD_ID, folded),))
