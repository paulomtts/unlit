import sqlite3
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from contextlib import ExitStack, closing, contextmanager
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from functools import partial
from pathlib import Path
from typing import Any
from unittest.mock import Mock, call

import pytest

from tests.fakes.edges import DATA
from tests.fakes.fake_agent_launcher import FakeAgentLauncher
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_dispatch_files import FakeDispatchFiles
from tests.fakes.fake_recorded_runs import FakeRecordedRuns
from tests.fakes.fake_role_files import FakeRoleFiles
from tests.fakes.fake_sleeper import FakeSleeper
from tests.fakes.fake_stop_check import FakeStopCheck
from tests.fakes.scripted_agent import Acts, Exits, Garbles, Play, TimesOut
from tests.modules.workflow.application.wired import BASE, BRANCH, REPO, WT, Wired, running, wired
from unlit.bootstrap import app as bootstrap
from unlit.bootstrap.runstore_run_records import Run, StoryRun, SubtaskRun
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.application.logic.adoption import declined_warning, reused_warning
from unlit.modules.workflow.application.logic.brief import (
    FEEDBACK_HEADING,
    INSTRUCTIONS_HEADING,
    METHODOLOGY_HEADING_PREFIX,
    RESULT_HEADING,
    compose_brief,
)
from unlit.modules.workflow.application.logic.dispatch import append_feedback, build_dispatch
from unlit.modules.workflow.application.logic.engine_notes import engine_notes
from unlit.modules.workflow.application.logic.limit_wait import INTERRUPTED_DETAIL, waited_warning, waiting_detail
from unlit.modules.workflow.application.ports.dispatch_files import DispatchFiles
from unlit.modules.workflow.application.ports.phase_journal import PhaseJournal
from unlit.modules.workflow.application.services.agent_runner import AgentRunnerService
from unlit.modules.workflow.application.services.attempt_service import AttemptService
from unlit.modules.workflow.application.services.gate_evaluation import GateEvaluationService
from unlit.modules.workflow.domain.dispatch import (
    LIMIT_POLL,
    STDOUT_NAME,
    Adopted,
    Dispatch,
    HarnessAssignment,
    ProcessEnd,
    RunnerSettings,
    Target,
    Verdict,
)
from unlit.modules.workflow.domain.errors import (
    AgentPhaseFailed,
    EngineError,
    JournalBusy,
    LaunchFailed,
    LimitWaitInterrupted,
    RecordedRunUnreadable,
    RoleBundleError,
    WalkCancelled,
)
from unlit.modules.workflow.domain.journal import (
    AttemptRecord,
    AttemptStatus,
    PhaseRecord,
    RecordedPhase,
    RecordedRun,
    RecordedSubtask,
)
from unlit.modules.workflow.domain.phases import AgentPhase, Retry
from unlit.modules.workflow.domain.prompt import RenderedPrompt
from unlit.modules.workflow.domain.results import CriticResult, ExploreResult, SpecResult
from unlit.modules.workflow.domain.roles import Policy, RoleBundle

NOW = datetime(2026, 12, 3, 2, 7, tzinfo=UTC)
STORY = "2143808b"
CARD_ID = "bf8e415b"
RUN = Path("/data/unlit/runs/r1")
CARD = RUN / CARD_ID
WORKTREE = Path("/work/tree")
CONTEXT = {"card": CARD_ID, "worktree": WORKTREE, "repo_dir": Path("/work")}
RENDERED = RenderedPrompt(phase="explore", text="# phase: explore\n# role: explorer\n", sections=(("card", "{}"),))
METHODOLOGY = "# Test-driven development\n\n## the loop\n\nRed, green, refactor.\n"
POLICY = Policy(allowed_tools=["Read"], default_model={"fake": "fake-model", "codex": "codex-model"}, max_attempts=2)
EXPLORER = RoleBundle(name="explorer", system="Standing instructions for explorer.\n", policy=POLICY,
                      methodology={"test-driven-development.md": METHODOLOGY})
BARE = RoleBundle(name="explorer", system="Standing instructions for explorer.\n", policy=POLICY)
BROKEN_ROLE = RoleBundleError("system.md is empty", role="explorer", path=Path("/roles/explorer/system.md"))
SETTINGS = RunnerSettings(story_id=STORY, card_id=CARD_ID, run_folder=RUN, launcher_mode="direct", harness_timeout=45.0)
RETRY = Retry(2, ("schema_invalid", "gate_failed"))

VALID = '{"blockers": false, "reason": null, "summary": "explored the tree"}'
PRODUCED = {"blockers": False, "reason": None, "summary": "explored the tree"}
TODO = '{"blockers": false, "reason": null, "summary": "todo"}'
INVALID = '{"blockers": false, "reason": null}'
NOT_JSON = "I could not produce JSON, sorry."
SPEC_VALID = '{"path": "docs/superpowers/specs/task-x.md", "note": null}'
SPEC_WITHOUT_PATH = '{"note": null}'
EXPLORE_VALID = ('{"refused": false, "reason": null, "summary": "explored the tree", '
                 '"verification": {"full_suite": ["uv run pytest -q"], "typecheck": "", "lint": []}}')
EXPLORED = {"refused": False, "reason": None, "summary": "explored the tree",
            "verification": {"full_suite": ["uv run pytest -q"], "typecheck": "", "lint": []}}

CLEAN = ProcessEnd(0, False, 1.25, None)
EXIT_2 = ProcessEnd(2, False, 1.25, None)
EXIT_3 = ProcessEnd(3, False, 1.25, None)
TIMED_OUT = "the harness timed out and was killed after 1.2s"
LAUNCH_FAILED = LaunchFailed("FileNotFoundError", "[Errno 2] No such file or directory: 'claude'")
BUSY = JournalBusy("the journal gave up after 5 attempt(s)")
WORKTREE_REASON = ("cannot dispatch: the context has no worktree to run the harness in (the worktree phase runs before"
                   " any agent phase that writes)")


def attempt_folder(n: int, phase: str = "explore") -> Path:
    return CARD / f"{phase}.{n}"


def result_path(n: int, phase: str = "explore") -> Path:
    return attempt_folder(n, phase) / "result.json"


def not_json(n: int) -> str:
    return Verdict.of_result_text(result_path(n), NOT_JSON, CriticResult).detail


def redispatched(n: int, detail: str, phase: str = "explore") -> str:
    return f"phase {phase!r}: attempt {n} ended harness_error ({detail}); dispatching once more"


def brief(n: int, role: RoleBundle = EXPLORER) -> str:
    return compose_brief(role, RENDERED, result_path=result_path(n), result_model=CriticResult)


INVALID_DETAIL = Verdict.of_result_text(result_path(1), INVALID, CriticResult).detail
PROMPT_1 = attempt_folder(1) / "prompt.txt"


def passing(result):
    return None


def placeholder_summary(result):
    if result["summary"] == "todo":
        return {"blocked": "exploration", "detail": "summary is a placeholder"}
    return None


def blocked(result):
    return {"blocked": "x"}


def blocked_with_detail(result):
    return {"blocked": "x", "detail": "d"}


def warning(result):
    return {"warn": "coverage dipped"}


def raising(result):
    raise RuntimeError("the gate itself is broken")


def chatty(result):
    return "looks fine to me"


def empty_list(result):
    return []


def expects_nothing(result):
    if result is None:
        return None
    return {"blocked": "a result"}


def output_gate(result, provided_verification):
    return None


class ControlSignal(BaseException):
    """A control-flow signal: a `BaseException` that is not an `Exception`."""


def signalling(result):
    raise ControlSignal()


def busy_on_done(story_id, card_id, phase):
    if phase.status == "done":
        raise BUSY


PLACEHOLDER = "phase 'explore' gate 'placeholder_summary' failed: blocked=exploration, detail=summary is a placeholder"
BLOCKED = "phase 'explore' gate 'blocked' failed: blocked=x"
BLOCKED_DETAIL = "phase 'explore' gate 'blocked_with_detail' failed: blocked=x, detail=d"
WARNED = "phase 'explore' gate 'warning' warned: coverage dipped"
RAISED = ("phase 'explore' gate 'raising' raised RuntimeError: the gate itself is broken; a gate returns None to pass or"
          " a mapping verdict to fail, so this is a broken gate rather than a failed attempt")


def returned(gate: str, type_name: str) -> str:
    return (f"phase 'explore' gate {gate!r} returned {type_name}; a gate returns None to pass or a mapping verdict to"
            " fail, and anything else would be read as a pass by accident")


def explore(*gates, **fields) -> AgentPhase:
    return AgentPhase(**{"name": "explore", "role": "explorer", "inputs": (), "result": CriticResult, "gates": gates,
                         "retry": RETRY, **fields})


def spec_phase(*gates, result=None) -> AgentPhase:
    return explore(*gates, name="spec", result=result, retry=None, writes="docs/superpowers/specs/{stem}.md")


@dataclass
class Rig:
    agent: AgentRunnerService
    launcher: FakeAgentLauncher
    journal: Mock
    disk: FakeDispatchFiles
    clock: FakeClock
    sleeper: FakeSleeper
    stop: FakeStopCheck
    recorded: FakeRecordedRuns


def a_rig(results=(VALID,), ends=(CLEAN,), *, role=EXPLORER, folders=(), files=None, names=None, settings=SETTINGS,
          phase_error=None, attempt_error=None, clock=None, sleeper=None, stop=None, recorded=None,
          cancelled=None, roles=None) -> Rig:
    disk = FakeDispatchFiles(folders, files)
    launcher = FakeAgentLauncher(disk, results, ends, names)
    journal = Mock(spec=PhaseJournal)
    journal.record_phase.side_effect = phase_error
    journal.record_attempt.side_effect = attempt_error
    clock = FakeClock(NOW) if clock is None else clock
    sleeper = FakeSleeper(clock) if sleeper is None else sleeper
    stop = FakeStopCheck() if stop is None else stop
    recorded = FakeRecordedRuns({}) if recorded is None else recorded
    agent = AgentRunnerService(roles=FakeRoleFiles({"explorer": role} if roles is None else roles), launcher=launcher, journal=journal,
                               attempts=AttemptService(disk), gates=GateEvaluationService(), clock=clock,
                               settings=settings, sleeper=sleeper, stop=stop, recorded=recorded, cancelled=cancelled)
    return Rig(agent, launcher, journal, disk, clock, sleeper, stop, recorded)


def ran(rig: Rig, phase: AgentPhase, context=CONTEXT):
    try:
        return ("returned", rig.agent.run(phase, context, RENDERED))
    except AgentPhaseFailed as failure:
        return (failure.outcome, failure.detail)


def phases_of(journal: Mock) -> list[tuple[str, str]]:
    return [(c.args[2].name, c.args[2].status) for c in journal.record_phase.call_args_list]


def attempts_of(journal: Mock) -> list[tuple[int, str]]:
    return [(c.args[3].n, c.args[3].status) for c in journal.record_attempt.call_args_list]


def last_detail(journal: Mock) -> str | None:
    return journal.record_phase.call_args_list[-1].args[2].detail


def reads_of(disk: FakeDispatchFiles) -> list[Path]:
    return [path for name, path in disk.calls if name == "read_text"]


S, OK, SI, GF, HE = "started", "ok", "schema_invalid", "gate_failed", "harness_error"

RUN_ID = "run-1"
RUN_AT = DATA / "unlit" / "runs" / RUN_ID
CARD_AT = RUN_AT / CARD_ID
SOURCE_RUN = "r0"
SOURCE_AT = DATA / "unlit" / "runs" / SOURCE_RUN / CARD_ID
RECORDED_START = NOW - timedelta(days=1)
RUNS_DB = DATA / "unlit" / "runs.db"
CONTEXT_AT = {"card": CARD_ID, "worktree": WT, "repo_dir": REPO}
SETTINGS_AT = RunnerSettings(story_id=STORY, card_id=CARD_ID, run_folder=RUN_AT, launcher_mode="direct",
                             harness_timeout=45.0)
EXITS_0 = Exits(0, "")
EXITS_2 = Exits(2, "")
EXITS_3 = Exits(3, "")
TIMES_OUT = TimesOut(1.25)
LIMIT_HIT = Exits(1, "You've hit your session limit\n")


def attempt_at(n: int, phase: str = "explore") -> Path:
    return CARD_AT / f"{phase}.{n}"


def result_at(n: int, phase: str = "explore") -> Path:
    return attempt_at(n, phase) / "result.json"


def exits_3_with_a_result(n: int) -> Acts:
    """Attempt `n` of `explore` writes the valid result, then exits 3."""

    def write() -> None:
        result_at(n).write_text(VALID, encoding="utf-8")

    return Acts(write, EXITS_3)


def no_result_at(n: int, phase: str = "explore") -> str:
    return f"the harness wrote no result file at {result_at(n, phase)}"


def not_json_at(n: int) -> str:
    return Verdict.of_result_text(result_at(n), NOT_JSON, CriticResult).detail


INVALID_AT = Verdict.of_result_text(result_at(1), INVALID, CriticResult).detail
SPEC_WITHOUT_PATH_AT = Verdict.of_result_text(result_at(1, "spec"), SPEC_WITHOUT_PATH, SpecResult).detail
PROMPT_AT_1 = attempt_at(1) / "prompt.txt"
LOG_AT_1 = attempt_at(1) / STDOUT_NAME


class Touched:
    """The real dispatch files of the wired program as the runner sees them: `calls` holds `(name, path)` of each call,
    in order, noted before the real call. It answers what the real dispatch files answer. `made`, when set, is called with
    each folder once the real call made it."""

    def __init__(self, files: DispatchFiles) -> None:
        self.files = files
        self.made: Callable[[Path], None] | None = None
        self.calls: list[tuple[str, Path]] = []

    def is_folder(self, path: Path) -> bool:
        self.calls.append(("is_folder", path))
        return self.files.is_folder(path)

    def is_file(self, path: Path) -> bool:
        self.calls.append(("is_file", path))
        return self.files.is_file(path)

    def read_text(self, path: Path) -> str:
        self.calls.append(("read_text", path))
        return self.files.read_text(path)

    def write_text(self, path: Path, text: str) -> None:
        self.calls.append(("write_text", path))
        self.files.write_text(path, text)

    def make_folder(self, path: Path) -> None:
        self.calls.append(("make_folder", path))
        self.files.make_folder(path)
        if self.made is not None:
            self.made(path)


@pytest.fixture
def stack() -> Iterator[ExitStack]:
    with ExitStack() as held:
        yield held


@pytest.fixture
def one_try(monkeypatch: pytest.MonkeyPatch) -> None:
    """The run store of every program built in the test gives up a busy write after one try."""
    monkeypatch.setattr(bootstrap, "BusyRetry", partial(bootstrap.BusyRetry, attempts=1))


@contextmanager
def store_held_elsewhere() -> Iterator[None]:
    """For the block, a second connection holds the write lock of the run database, as another process holds it."""
    with closing(sqlite3.connect(RUNS_DB, isolation_level=None)) as connection:
        connection.execute("BEGIN IMMEDIATE")
        yield


@dataclass(frozen=True)
class Source:
    """What the run `SOURCE_RUN` has on record: the phase `phase` of the card `card` of the story `story`, done, with
    `attempts` as `(number, status)`; without `headed`, no run, story or subtask is on record above it."""

    attempts: tuple[tuple[int, AttemptStatus], ...] = ((1, "ok"),)
    story: str = STORY
    card: str = CARD_ID
    phase: str = "explore"
    headed: bool = True


@dataclass
class WiredRig:
    agent: AgentRunnerService
    w: Wired
    touched: Touched
    role: RoleBundle
    clock: FakeClock


def a_wired_rig(stack: ExitStack, plays: Sequence[Play] = (Garbles(VALID),), *, folders: Iterable[Path] = (),
                files: Mapping[Path, str] | None = None, settings: RunnerSettings = SETTINGS_AT, role: str = "explorer",
                clock: FakeClock | None = None, sleeper: FakeSleeper | None = None, stop: StopSignal | None = None,
                cancelled: Callable[[], bool] | None = None, source: Source | None = None) -> WiredRig:
    w = wired(now=NOW, plays={"explore": plays}, sleeper=sleeper)
    ports = w.app.ports.workflow
    if source is not None:
        _recorded(w, source)
    place = stack.enter_context(running(w, RUN_ID))
    assert place.folder == RUN_AT
    for folder in folders:
        folder.mkdir(parents=True)
    for path, text in (files or {}).items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    clock = w.fakes.clock if clock is None else clock
    w.fakes.sleeper.clock = clock
    touched = Touched(ports.dispatch_files)
    agent = AgentRunnerService(roles=ports.roles, launcher=ports.launcher, journal=ports.journal,
                               attempts=AttemptService(touched), gates=GateEvaluationService(), clock=clock,
                               settings=settings, sleeper=w.fakes.sleeper, stop=StopSignal() if stop is None else stop,
                               recorded=ports.recorded, cancelled=cancelled)
    return WiredRig(agent, w, touched, ports.roles.load(role), clock)


def _recorded(w: Wired, source: Source) -> None:
    """Record `source` as the run `SOURCE_RUN`, through the real run records and the real journal, in a hold of it."""
    records, ports = w.app.ports.runs.records, w.app.ports.workflow
    role = ports.roles.load("explorer")
    with running(w, SOURCE_RUN):
        if source.headed:
            records.record_run(Run(id=SOURCE_RUN, workflow="task", repo_dir=REPO, base_branch=BASE, branch_prefix="m1"))
            records.record_story(StoryRun(card_id=source.story, title="A story", level=0))
            records.record_subtask(source.story, SubtaskRun(card_id=source.card, branch=BRANCH, base_branch=BASE,
                                                            worktree_path=WT))
        ports.journal.record_phase(source.story, source.card, PhaseRecord(source.phase, "agent", "done", RECORDED_START,
                                                                          RECORDED_START, None))
        for n, status in source.attempts:
            folder = SOURCE_AT / f"explore.{n}"
            dispatch = build_dispatch(target=Target("claude", role.policy.default_model["claude"]), role=role, cwd=WT,
                                      prompt_path=folder / "prompt.txt", attempt_dir=folder, timeout=45.0)
            ended = status != S
            ports.journal.record_attempt(source.story, source.card, source.phase, AttemptRecord(
                n, dispatch, status, 0 if ended else None, 1.25 if ended else None, folder / "prompt.txt",
                dispatch.result_path, folder / STDOUT_NAME))


def ran_in(rig: WiredRig, phase: AgentPhase, context=CONTEXT_AT):
    try:
        return ("returned", rig.agent.run(phase, context, RENDERED))
    except AgentPhaseFailed as failure:
        return (failure.outcome, failure.detail)


def _events(rig: WiredRig, kind: str) -> list[Any]:
    rows = rig.w.app.ports.runstore.events_reader.read_run(RUN_ID, None, None, None, None).rows
    picked = [row for row in rows if row.kind == kind]
    assert all((row.story_id, row.card_id) == (STORY, CARD_ID) for row in picked)
    return picked


def _time(text: str | None) -> datetime | None:
    return None if text is None else datetime.fromisoformat(text)


def phase_records_in(rig: WiredRig) -> list[PhaseRecord]:
    return [PhaseRecord(p["name"], p["kind"], p["status"], _time(p["started_at"]), _time(p["ended_at"]), p["detail"])
            for p in (row.payload for row in _events(rig, "phase_upsert"))]


def attempt_records_in(rig: WiredRig) -> list[tuple[str, AttemptRecord]]:
    return [(row.phase, AttemptRecord(row.payload["n"], Dispatch.model_validate(row.payload["dispatch"]),
                                      row.payload["status"], row.payload["exit_code"], row.payload["duration"],
                                      Path(row.payload["prompt_path"]), Path(row.payload["result_path"]),
                                      Path(row.payload["stdout_path"])))
            for row in _events(rig, "attempt_upsert")]


def phases_in(rig: WiredRig) -> list[tuple[str, str]]:
    return [(record.name, record.status) for record in phase_records_in(rig)]


def attempts_in(rig: WiredRig) -> list[tuple[int, str]]:
    return [(attempt.n, attempt.status) for _phase, attempt in attempt_records_in(rig)]


def last_detail_in(rig: WiredRig) -> str | None:
    return phase_records_in(rig)[-1].detail


def folders_launched(rig: WiredRig) -> list[Path]:
    return [log.parent for _mode, _argv, _cwd, _timeout, log, _handle in rig.w.fakes.launcher.calls]


def reads_in(rig: WiredRig) -> list[Path]:
    return [path for name, path in rig.touched.calls if name == "read_text"]


def launches_in(rig: WiredRig) -> int:
    return len(rig.w.fakes.launcher.calls)


def briefs_in(rig: WiredRig) -> list[str]:
    return [launch.brief.read_text(encoding="utf-8") for launch in rig.w.agent.launches]


def brief_at(rig: WiredRig, n: int) -> str:
    return compose_brief(rig.role, RENDERED, result_path=result_at(n), result_model=CriticResult)


def dispatch_at_1(rig: WiredRig) -> Dispatch:
    return build_dispatch(target=Target("claude", rig.role.policy.default_model["claude"]), role=rig.role, cwd=WT,
                          prompt_path=PROMPT_AT_1, attempt_dir=attempt_at(1), timeout=45.0)


@pytest.mark.parametrize("phase, plays, then, attempts, folders, reads", [
    pytest.param(explore(passing), (Garbles(VALID),), PRODUCED, [(1, S), (1, OK)], [attempt_at(1)], [result_at(1)],
                 id="a valid result with passing gates is the phase result"),
    pytest.param(spec_phase(result=SpecResult), (Garbles(SPEC_VALID),),
                 {"path": "docs/superpowers/specs/task-x.md", "note": None}, [(1, S), (1, OK)],
                 [attempt_at(1, "spec")], [result_at(1, "spec")], id="a spec phase returns its json dump"),
    pytest.param(spec_phase(), (EXITS_0,), None, [(1, S), (1, OK)], [attempt_at(1, "spec")], [],
                 id="a result-less phase returns None"),
    pytest.param(explore(passing, result=ExploreResult), (Garbles(EXPLORE_VALID),), EXPLORED, [(1, S), (1, OK)],
                 [attempt_at(1)], [result_at(1)], id="a result class is used directly"),
    pytest.param(explore(passing, retry=Retry(2, ("schema_invalid",))), (Garbles(INVALID), Garbles(VALID)), PRODUCED,
                 [(1, S), (1, SI), (2, S), (2, OK)], [attempt_at(1), attempt_at(2)], [result_at(1), result_at(2)],
                 id="a schema retry then ok"),
    pytest.param(explore(passing), (Garbles(NOT_JSON), Garbles(VALID)), PRODUCED, [(1, S), (1, SI), (2, S), (2, OK)],
                 [attempt_at(1), attempt_at(2)], [result_at(1), result_at(2)],
                 id="a non-json result is schema invalid and retried"),
])
def test_run_returns(stack, phase, plays, then, attempts, folders, reads):
    rig = a_wired_rig(stack, plays)

    result = rig.agent.run(phase, CONTEXT_AT, RENDERED)

    assert (result, phases_in(rig), attempts_in(rig), folders_launched(rig), reads_in(rig)) == (
        then, [(phase.name, S), (phase.name, "done")], attempts, folders, reads)


@pytest.mark.parametrize("phase, plays, then", [
    pytest.param(explore(passing), (Garbles(VALID),),
                 [PhaseRecord("explore", "agent", "started", NOW, None, None),
                  PhaseRecord("explore", "agent", "done", NOW, NOW, None)], id="a done phase is started then done"),
    pytest.param(explore(passing, retry=None), (Garbles(INVALID),),
                 [PhaseRecord("explore", "agent", "started", NOW, None, None),
                  PhaseRecord("explore", "agent", "failed", NOW, NOW, INVALID_AT)],
                 id="a failed phase is started then failed with its detail"),
])
def test_the_phase_records(stack, phase, plays, then):
    rig = a_wired_rig(stack, plays)

    ran_in(rig, phase)

    assert phase_records_in(rig) == then


@pytest.mark.parametrize("phase, plays, then, attempts", [
    pytest.param(explore(passing), (Garbles(INVALID),), (SI, INVALID_AT), [(1, S), (1, SI), (2, S), (2, SI)],
                 id="a persistently invalid result retries to max attempts then fails"),
    pytest.param(spec_phase(result=SpecResult), (Garbles(SPEC_WITHOUT_PATH),), (SI, SPEC_WITHOUT_PATH_AT),
                 [(1, S), (1, SI)], id="a spec result missing path is schema invalid"),
    pytest.param(spec_phase(result=SpecResult), (EXITS_0,), (HE, no_result_at(2, "spec")),
                 [(1, S), (1, HE), (2, S), (2, HE)], id="a spec attempt with no result file is a harness error"),
    pytest.param(explore(blocked, retry=Retry(2, ("schema_invalid",))), (Garbles(VALID),), (GF, BLOCKED),
                 [(1, S), (1, GF)], id="a gate failure outside retry on is dispatched once"),
    pytest.param(explore(passing, retry=None), (Garbles(INVALID),), (SI, INVALID_AT), [(1, S), (1, SI)],
                 id="a phase with no retry block dispatches exactly once"),
    pytest.param(explore(blocked, retry=Retry(3, ("schema_invalid",))), (Garbles(VALID),), (GF, BLOCKED),
                 [(1, S), (1, GF)], id="a gate failure not in on with attempts left is dispatched once"),
    pytest.param(explore(passing), (exits_3_with_a_result(1), exits_3_with_a_result(2)), (HE, "the harness exited 3"),
                 [(1, S), (1, HE), (2, S), (2, HE)], id="a non-zero exit is a harness error"),
    pytest.param(explore(passing), (TIMES_OUT,), (HE, TIMED_OUT), [(1, S), (1, HE)],
                 id="a timeout is a harness error"),
])
def test_run_fails(stack, phase, plays, then, attempts):
    rig = a_wired_rig(stack, plays)

    outcome = ran_in(rig, phase)

    assert (outcome, attempts_in(rig), phases_in(rig), last_detail_in(rig)) == (
        then, attempts, [(phase.name, S), (phase.name, "failed")], then[1])


@pytest.mark.parametrize("phase, plays, then", [
    pytest.param(explore(passing, retry=None), (Garbles(VALID),), ("returned", OK), id="ok"),
    pytest.param(explore(passing, retry=None), (Garbles(INVALID),), (SI, SI), id="schema_invalid"),
    pytest.param(explore(blocked, retry=None), (Garbles(VALID),), (GF, GF), id="gate_failed"),
    pytest.param(explore(passing, retry=None), (EXITS_0,), (HE, HE), id="harness_error"),
])
def test_the_four_outcomes_are_recorded_as_themselves(stack, phase, plays, then):
    rig = a_wired_rig(stack, plays)

    outcome = ran_in(rig, phase)

    assert (outcome[0], attempts_in(rig)[-1][1]) == then


def test_the_launcher_gets_the_attempts_dispatch(stack):
    rig = a_wired_rig(stack)

    rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    launched = [(mode, argv[:3], cwd, timeout, log)
                for mode, argv, cwd, timeout, log, _handle in rig.w.fakes.launcher.calls]
    assert ([attempt.dispatch for _phase, attempt in attempt_records_in(rig)], launched,
            [launch.brief for launch in rig.w.agent.launches]) == (
        [dispatch_at_1(rig), dispatch_at_1(rig)],
        [("direct", ["claude", "--model", rig.role.policy.default_model["claude"]], WT, 45.0, LOG_AT_1)], [PROMPT_AT_1])


@pytest.mark.parametrize("plays, then", [
    pytest.param((Garbles(VALID),), (OK, 0, 0.0), id="a clean exit"),
    pytest.param((TIMES_OUT,), (HE, None, 1.25), id="a timeout"),
])
def test_the_terminal_attempt_record(stack, plays, then):
    rig = a_wired_rig(stack, plays)
    status, exit_code, duration = then

    ran_in(rig, explore(passing))

    assert attempt_records_in(rig) == [
        ("explore", AttemptRecord(1, dispatch_at_1(rig), S, None, None, PROMPT_AT_1, result_at(1), LOG_AT_1)),
        ("explore",
         AttemptRecord(1, dispatch_at_1(rig), status, exit_code, duration, PROMPT_AT_1, result_at(1), LOG_AT_1)),
    ]


@pytest.mark.parametrize("plays", [
    pytest.param((Garbles(VALID),), id="after a clean exit"),
    pytest.param((exits_3_with_a_result(1), exits_3_with_a_result(2)), id="after a non-zero exit"),
    pytest.param((TIMES_OUT,), id="after a timeout"),
])
def test_the_runner_never_opens_the_log(stack, plays):
    rig = a_wired_rig(stack, plays)

    ran_in(rig, explore(passing))

    assert ([c for c in rig.touched.calls if c[1].name == STDOUT_NAME], LOG_AT_1.is_file()) == ([], True)


@pytest.mark.parametrize("phase, given, then", [
    pytest.param(explore(passing), {"plays": (EXITS_0, Garbles(VALID))},
                 (("returned", PRODUCED), [(1, S), (1, HE), (2, S), (2, OK)], [redispatched(1, no_result_at(1))]),
                 id="a harness error is redispatched once and the second attempt can succeed"),
    pytest.param(explore(passing), {"plays": (Garbles(VALID),)}, (("returned", PRODUCED), [(1, S), (1, OK)], []),
                 id="an ok first attempt dispatches once"),
    pytest.param(explore(passing), {"plays": (EXITS_0, Garbles(VALID)), "folders": (attempt_at(1), attempt_at(2))},
                 (("returned", PRODUCED), [(3, S), (3, HE), (4, S), (4, OK)], [redispatched(3, no_result_at(3))]),
                 id="the warning names the recorded attempt number"),
    pytest.param(explore(passing), {"plays": (EXITS_0, Garbles(NOT_JSON), Garbles(VALID))},
                 (("returned", PRODUCED), [(1, S), (1, HE), (2, S), (2, SI), (3, S), (3, OK)],
                  [redispatched(1, no_result_at(1))]),
                 id="a redispatch does not spend the budget"),
    pytest.param(explore(passing), {"plays": (EXITS_0, Garbles(NOT_JSON))},
                 ((SI, not_json_at(3)), [(1, S), (1, HE), (2, S), (2, SI), (3, S), (3, SI)],
                  [redispatched(1, no_result_at(1))]),
                 id="a redispatch plus a spent budget stops at budget plus one"),
    pytest.param(explore(passing, retry=Retry(2, ("schema_invalid",))),
                 {"plays": (Garbles(NOT_JSON), EXITS_0, Garbles(VALID))},
                 (("returned", PRODUCED), [(1, S), (1, SI), (2, S), (2, HE), (3, S), (3, OK)],
                  [redispatched(2, no_result_at(2))]),
                 id="a harness error after a schema retry is still redispatched"),
    pytest.param(explore(passing, retry=Retry(2, ("schema_invalid",))), {"plays": (Garbles(NOT_JSON), EXITS_0)},
                 ((HE, no_result_at(3)), [(1, S), (1, SI), (2, S), (2, HE), (3, S), (3, HE)],
                  [redispatched(2, no_result_at(2))]),
                 id="a second harness error after a schema retry fails the phase"),
    pytest.param(explore(passing), {"plays": (EXITS_0,)},
                 ((HE, no_result_at(2)), [(1, S), (1, HE), (2, S), (2, HE)], [redispatched(1, no_result_at(1))]),
                 id="two harness errors fail the phase"),
    pytest.param(explore(passing, retry=None), {"plays": (EXITS_0, Garbles(VALID))},
                 (("returned", PRODUCED), [(1, S), (1, HE), (2, S), (2, OK)], [redispatched(1, no_result_at(1))]),
                 id="a phase with no retry block still gets the redispatch"),
    pytest.param(explore(passing), {"plays": (exits_3_with_a_result(1), Garbles(VALID))},
                 (("returned", PRODUCED), [(1, S), (1, HE), (2, S), (2, OK)],
                  [redispatched(1, "the harness exited 3")]),
                 id="a non-zero exit is redispatched"),
    pytest.param(spec_phase(), {"plays": (EXITS_2, EXITS_0)},
                 (("returned", None), [(1, S), (1, HE), (2, S), (2, OK)],
                  [redispatched(1, "the harness exited 2", "spec")]),
                 id="a result-less phase redispatches a bad exit"),
    pytest.param(explore(raising), {"plays": (EXITS_0, Garbles(VALID))},
                 ((GF, RAISED), [(1, S), (1, HE), (2, S), (2, GF)], [redispatched(1, no_result_at(1))]),
                 id="a broken gate on the redispatch fails at once"),
    pytest.param(explore(passing), {"plays": (TIMES_OUT,)}, ((HE, TIMED_OUT), [(1, S), (1, HE)], []),
                 id="a timeout is never redispatched"),
    pytest.param(explore(passing), {"plays": (LIMIT_HIT,)},
                 ((HE, "usage limit hit (session, reset time unknown): You've hit your session limit; waiting is disabled"
                       " (--max-limit-wait 0)"), [(1, S), (1, HE)], []),
                 id="a usage-limit hit is never redispatched"),
])
def test_the_redispatch(stack, phase, given, then):
    rig = a_wired_rig(stack, **given)

    outcome = ran_in(rig, phase)

    assert (outcome, attempts_in(rig), rig.agent.warnings) == then


def test_the_redispatch_brief_carries_no_feedback(stack):
    rig = a_wired_rig(stack, (EXITS_0, Garbles(VALID)))

    rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)
    first, second = briefs_in(rig)

    assert (FEEDBACK_HEADING in second, second) == (
        False, first.replace(str(attempt_at(1)), str(attempt_at(2))))


def test_each_call_gets_its_own_redispatch(stack):
    rig = a_wired_rig(stack, (EXITS_0, Garbles(VALID), EXITS_0, Garbles(VALID)))

    first = rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)
    second = rig.agent.run(explore(passing, name="spec"), CONTEXT_AT, RENDERED)

    assert (first, second, rig.agent.warnings) == (
        PRODUCED, PRODUCED, [redispatched(1, no_result_at(1)), redispatched(1, no_result_at(1, "spec"), "spec")])


@pytest.mark.parametrize("phases, plays, run_default, then", [
    pytest.param((explore(passing), explore(passing, name="spec")), (Garbles(VALID),), 600.0,
                 ([("returned", PRODUCED), ("returned", PRODUCED)],
                  [("explore", 1, S, 120.0), ("explore", 1, OK, 120.0), ("spec", 1, S, 600.0), ("spec", 1, OK, 600.0)],
                  [120.0, 600.0]),
                 id="each attempt records the timeout resolved for its phase"),
    pytest.param((explore(passing),), (exits_3_with_a_result(1), Garbles(VALID)), 45.0,
                 ([("returned", PRODUCED)],
                  [("explore", 1, S, 120.0), ("explore", 1, HE, 120.0), ("explore", 2, S, 120.0), ("explore", 2, OK, 120.0)],
                  [120.0, 120.0]),
                 id="a redispatch keeps the phase timeout"),
    pytest.param((explore(passing),), (TIMES_OUT,), 45.0,
                 ([(HE, TIMED_OUT)], [("explore", 1, S, 120.0), ("explore", 1, HE, 120.0)], [120.0]),
                 id="a timed-out attempt under an override is dispatched once with it"),
])
def test_timeouts(stack, phases, plays, run_default, then):
    rig = a_wired_rig(stack, plays,
                      settings=replace(SETTINGS_AT, harness_timeouts={"explore": 120.0}, harness_timeout=run_default))

    outcomes = [ran_in(rig, phase) for phase in phases]

    recorded = [(name, attempt.n, attempt.status, attempt.dispatch.timeout) for name, attempt in attempt_records_in(rig)]
    launched = [timeout for _mode, _argv, _cwd, timeout, _log, _handle in rig.w.fakes.launcher.calls]
    assert (outcomes, recorded, launched) == then


@pytest.mark.parametrize("phase, plays, then", [
    pytest.param(explore(placeholder_summary), (Garbles(TODO), Garbles(VALID)),
                 (("returned", PRODUCED), [(1, S), (1, GF), (2, S), (2, OK)], [], None),
                 id="a retryable gate failure is retried"),
    pytest.param(explore(raising, retry=Retry(3, RETRY.on)), (Garbles(VALID),),
                 ((GF, RAISED), [(1, S), (1, GF)], [], RAISED), id="a raising gate stops after one dispatch"),
    pytest.param(explore(chatty, retry=Retry(3, RETRY.on)), (Garbles(VALID),),
                 ((GF, returned("chatty", "str")), [(1, S), (1, GF)], [], returned("chatty", "str")),
                 id="a str gate stops after one dispatch"),
    pytest.param(explore(empty_list, retry=Retry(3, RETRY.on)), (Garbles(VALID),),
                 ((GF, returned("empty_list", "list")), [(1, S), (1, GF)], [], returned("empty_list", "list")),
                 id="an empty-list gate stops after one dispatch"),
    pytest.param(explore(warning), (Garbles(VALID),), (("returned", PRODUCED), [(1, S), (1, OK)], [WARNED], None),
                 id="a warning gate passes and warns once"),
    pytest.param(explore(warning, blocked, retry=None), (Garbles(VALID),),
                 ((GF, BLOCKED), [(1, S), (1, GF)], [WARNED], BLOCKED), id="a warning before a failing gate is kept once"),
    pytest.param(explore(blocked_with_detail), (Garbles(VALID),),
                 ((GF, BLOCKED_DETAIL), [(1, S), (1, GF), (2, S), (2, GF)], [], BLOCKED_DETAIL),
                 id="a failing gate records the rendered message as the phase detail"),
    pytest.param(spec_phase(expects_nothing), (EXITS_0,), (("returned", None), [(1, S), (1, OK)], [], None),
                 id="a result-less phase runs its gates against None"),
])
def test_gates_through_the_runner(stack, phase, plays, then):
    rig = a_wired_rig(stack, plays)

    outcome = ran_in(rig, phase)

    assert (outcome, attempts_in(rig), rig.agent.warnings, last_detail_in(rig)) == then


def test_a_retryable_gate_failure_feeds_its_message_back(stack):
    rig = a_wired_rig(stack, (Garbles(TODO), Garbles(VALID)))

    rig.agent.run(explore(placeholder_summary), CONTEXT_AT, RENDERED)

    assert briefs_in(rig)[1] == append_feedback(brief_at(rig, 2), (PLACEHOLDER,))


def test_a_gate_failure_keeps_the_dispatchs_own_result(stack):
    rig = a_wired_rig(stack)

    with pytest.raises(AgentPhaseFailed) as caught:
        rig.agent.run(explore(blocked, retry=None), CONTEXT_AT, RENDERED)

    assert (caught.value.outcome, caught.value.result) == (GF, PRODUCED)


def test_an_unbindable_gate_propagates_and_fails_the_phase(stack):
    rig = a_wired_rig(stack)

    with pytest.raises(EngineError) as caught:
        rig.agent.run(explore(output_gate), CONTEXT_AT, RENDERED)

    assert ((caught.value.phase, caught.value.function, caught.value.parameter), launches_in(rig), attempts_in(rig),
            phases_in(rig), last_detail_in(rig)) == (
        ("explore", "output_gate", "provided_verification"), 1, [(1, S)], [("explore", S), ("explore", "failed")],
        "EngineError: phase 'explore', function 'output_gate', parameter 'provided_verification': no value for a"
        " required parameter (available: card, explore, repo_dir, result, worktree)")


def test_a_control_flow_signal_from_a_gate_propagates_unrecorded(stack):
    rig = a_wired_rig(stack)

    with pytest.raises(ControlSignal):
        rig.agent.run(explore(signalling), CONTEXT_AT, RENDERED)

    assert (launches_in(rig), phases_in(rig)) == (1, [("explore", S)])


def cannot_start(error: OSError) -> Acts:
    """A launch whose process does not start: the launcher raises `error`."""

    def refuse() -> None:
        raise error

    return Acts(refuse)


def a_folder_at_the_prompt(rig: WiredRig) -> None:
    """Each attempt folder the runner makes holds a folder where its prompt file goes."""
    rig.touched.made = lambda folder: (folder / "prompt.txt").mkdir()


def a_file_at_the_attempt(rig: WiredRig) -> None:
    attempt_at(1).parent.mkdir(parents=True)
    attempt_at(1).write_text("in the way", encoding="utf-8")


def a_store_that_refuses_attempts(rig: WiredRig) -> None:
    """The run database aborts every insert of an attempt, as a failing constraint of it does."""
    with closing(sqlite3.connect(RUNS_DB)) as connection:
        connection.execute("CREATE TRIGGER on_fire BEFORE INSERT ON attempts"
                           " BEGIN SELECT RAISE(ABORT, 'the projection is on fire'); END")


def nothing_more(rig: WiredRig) -> None:
    return None


@pytest.mark.parametrize("plays, arrange, raised, then", [
    pytest.param((cannot_start(FileNotFoundError(2, "No such file or directory", "claude")),), nothing_more, LaunchFailed,
                 (1, [(1, S)], "LaunchFailed: FileNotFoundError: [Errno 2] No such file or directory: 'claude'"),
                 id="a launcher raising LaunchFailed"),
    pytest.param((cannot_start(OSError("the run directory went away")),), nothing_more, LaunchFailed,
                 (1, [(1, S)], "LaunchFailed: OSError: the run directory went away"), id="a launcher raising OSError"),
    pytest.param((Garbles(VALID),), a_folder_at_the_prompt, EngineError,
                 (0, [], f"EngineError: phase 'explore': cannot write the prompt to {PROMPT_AT_1}: IsADirectoryError:"
                         f" [Errno 21] Is a directory: '{PROMPT_AT_1}'"),
                 id="a prompt that cannot be written"),
    pytest.param((Garbles(VALID),), a_file_at_the_attempt, EngineError,
                 (0, [], f"EngineError: phase 'explore': cannot make the attempt folder {attempt_at(1)}: FileExistsError:"
                         f" [Errno 17] File exists: '{attempt_at(1)}'"),
                 id="an attempt folder that cannot be made"),
    pytest.param((Garbles(VALID),), a_store_that_refuses_attempts, sqlite3.IntegrityError,
                 (0, [], "IntegrityError: the projection is on fire"), id="a failing record_attempt"),
])
def test_run_raises(stack, plays, arrange, raised, then):
    rig = a_wired_rig(stack, plays)
    arrange(rig)

    with pytest.raises(raised):
        rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    assert (launches_in(rig), attempts_in(rig), last_detail_in(rig)) == then
    assert (phases_in(rig), rig.agent.warnings) == ([("explore", S), ("explore", "failed")], [])


@pytest.mark.parametrize("context, settings, reason", [
    pytest.param({"card": CARD_ID}, SETTINGS_AT, WORKTREE_REASON, id="no worktree"),
    pytest.param({"card": CARD_ID, "worktree": None}, SETTINGS_AT, WORKTREE_REASON, id="a worktree of None"),
    pytest.param(CONTEXT_AT, replace(SETTINGS_AT, harness_map={"explorer": HarnessAssignment(harness="codex", model="o")}),
                 "role 'explorer' is routed to harness 'codex', which has no adapter (adapters: claude)",
                 id="an unknown harness from the map"),
])
def test_run_refuses_before_recording(stack, context, settings, reason):
    rig = a_wired_rig(stack, settings=settings)

    with pytest.raises(EngineError) as caught:
        rig.agent.run(explore(passing), context, RENDERED)

    assert (caught.value.phase, caught.value.reason, phases_in(rig), attempts_in(rig), launches_in(rig),
            rig.touched.calls) == ("explore", reason, [], [], 0, [])


def test_a_role_that_does_not_load_records_nothing(stack):
    rig = a_wired_rig(stack)

    with pytest.raises(RoleBundleError) as caught:
        rig.agent.run(explore(passing, role="nobody"), CONTEXT_AT, RENDERED)

    assert (caught.value.role, "no such role bundle" in str(caught.value), phases_in(rig), attempts_in(rig),
            launches_in(rig)) == ("nobody", True, [], [], 0)


@pytest.mark.parametrize("recorded", [
    pytest.param([(1, S), (1, OK)], id="from record_phase done"),
    pytest.param([(1, S)], id="from record_attempt"),
])
def test_a_busy_journal_propagates_without_a_failed_record(stack, one_try, recorded):
    held = ExitStack()
    locked = []

    def cancelled() -> bool:
        if locked:
            held.close()
        elif attempts_in(rig) == recorded:
            locked.append(True)
            held.enter_context(store_held_elsewhere())
        return False

    rig = a_wired_rig(stack, cancelled=cancelled)

    with held, pytest.raises(JournalBusy):
        rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    assert (phases_in(rig), attempts_in(rig), launches_in(rig)) == ([("explore", S)], recorded, 1)


@pytest.mark.parametrize("role, phase, plays, contract", [
    pytest.param("coder", explore(passing, role="coder"), (Garbles(VALID),),
                 {"result_path": result_at(1), "result_model": CriticResult},
                 id="the prompt is the whole brief with its result contract"),
    pytest.param("coder", explore(role="coder", name="spec", result=None, retry=None), (EXITS_0,), {},
                 id="a result-less phase gets no result contract"),
    pytest.param("explorer", explore(passing), (Garbles(VALID),),
                 {"result_path": result_at(1), "result_model": CriticResult},
                 id="a role with no methodology still composes"),
])
def test_the_brief(stack, role, phase, plays, contract):
    rig = a_wired_rig(stack, plays, role=role)

    rig.agent.run(phase, CONTEXT_AT, RENDERED)

    assert (bool(rig.role.methodology), briefs_in(rig)) == (
        role == "coder", [append_feedback(compose_brief(rig.role, RENDERED, **contract), ())])


def test_the_brief_holds_its_parts_in_order(stack):
    rig = a_wired_rig(stack, role="coder")

    rig.agent.run(explore(passing, role="coder"), CONTEXT_AT, RENDERED)
    [prompt] = briefs_in(rig)
    marks = ["# Coder\n", f"\n{METHODOLOGY_HEADING_PREFIX}test-driven-development.md\n", "\n## The Iron Law\n",
             "\n## Red-Green-Refactor\n", "\n# phase: explore\n", f"\n{RESULT_HEADING}\n", f"\n{result_at(1)}\n"]

    assert [prompt.index(mark) for mark in marks] == sorted(prompt.index(mark) for mark in marks)


@pytest.mark.parametrize("phase, plays, keys", [
    pytest.param(explore(passing), (Garbles(VALID),),
                 ('"summary"', '"blockers"', '"required"', '"additionalProperties": false'),
                 id="an explore phase's CriticResult"),
    pytest.param(spec_phase(result=SpecResult), (Garbles(SPEC_VALID),), ('"path"', '"note"', '"additionalProperties": false'),
                 id="a spec phase's SpecResult"),
])
def test_the_result_contract_embeds_the_result_schema(stack, phase, plays, keys):
    rig = a_wired_rig(stack, plays)

    rig.agent.run(phase, CONTEXT_AT, RENDERED)
    contract = briefs_in(rig)[0].split(RESULT_HEADING, 1)[1]

    assert [key for key in keys if key not in contract] == []


def test_the_recorded_prompt_path_is_the_launchers(stack):
    rig = a_wired_rig(stack)

    rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)
    _phase, recorded = attempt_records_in(rig)[-1]
    [launch] = rig.w.agent.launches

    assert (recorded.prompt_path, launch.brief, launch.brief.read_text(encoding="utf-8")) == (
        PROMPT_AT_1, PROMPT_AT_1, append_feedback(brief_at(rig, 1), ()))


@pytest.mark.parametrize("phase, plays, index, feedback", [
    pytest.param(explore(passing), (Garbles(INVALID),), 0, (),
                 id="the first prompt carries no feedback and its own result path"),
    pytest.param(explore(passing), (Garbles(INVALID),), 1, (INVALID_AT,),
                 id="a retry carries the feedback after exactly one contract"),
    pytest.param(explore(passing, retry=Retry(3, RETRY.on)), (Garbles(NOT_JSON), Garbles(INVALID)), 2,
                 (not_json_at(1), Verdict.of_result_text(result_at(2), INVALID, CriticResult).detail),
                 id="a third attempt carries both blocks oldest first with one contract"),
    pytest.param(explore(passing, retry=Retry(2, ("schema_invalid",))), (Garbles(NOT_JSON), EXITS_0, Garbles(VALID)), 2,
                 (not_json_at(1),), id="a redispatch after a schema retry keeps the one feedback block"),
])
def test_feedback_through_the_runner(stack, phase, plays, index, feedback):
    rig = a_wired_rig(stack, plays)

    ran_in(rig, phase)

    assert briefs_in(rig)[index] == append_feedback(brief_at(rig, index + 1), feedback)


def test_the_harness_names_come_from_the_launcher(stack):
    rig = a_wired_rig(stack)
    default = rig.w.app.ports.workflow.launcher.harnesses().default

    rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)
    _phase, recorded = attempt_records_in(rig)[0]
    [(_mode, argv, *_rest)] = rig.w.fakes.launcher.calls

    assert (recorded.dispatch.harness, recorded.dispatch.model, argv[0]) == (
        default, rig.role.policy.default_model[default], default)


WAITING = replace(SETTINGS_AT, max_limit_wait_hours=8)
SESSION_RESET = NOW + timedelta(hours=1, minutes=30)
LATER_RESET = NOW + timedelta(hours=4)
WEEKLY_RESET = NOW + timedelta(days=2)
UNTIL = SESSION_RESET + timedelta(seconds=60)
SESSION_LINE = "You've hit your session limit · resets 3:37am (UTC)"
LATER_LINE = "You've hit your session limit · resets 6:07am (UTC)"
WEEKLY_LINE = "You've hit your weekly limit · resets Dec 5 at 2:07am (UTC)"
UNKNOWN_LINE = "You've hit your session limit"


def limited(line: str) -> Exits:
    """A launch the usage limit ends: the agent prints `line` and exits 1."""
    return Exits(1, f"{line}\n")


def past_the_reset() -> FakeClock:
    """The runner's clock two hours on, past `SESSION_RESET`, while the limit was read at `NOW`: the machine slept between
    the two."""
    return FakeClock(NOW + timedelta(hours=2))


class StoppingSleeper(FakeSleeper):
    """A sleeper that triggers `stop` for the story on its `at`-th sleep."""

    def __init__(self, stop: StopSignal, at: int) -> None:
        super().__init__()
        self.stop = stop
        self.at = at

    def sleep(self, seconds: float) -> None:
        super().sleep(seconds)
        if len(self.sleeps) == self.at:
            self.stop.trigger(STORY)


def test_a_limit_hit_waits_for_the_reset_then_dispatches_again(stack):
    rig = a_wired_rig(stack, (limited(SESSION_LINE), Garbles(VALID)), settings=WAITING)

    result = rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    sleeps = rig.w.fakes.sleeper.sleeps
    assert (result, launches_in(rig), rig.clock.now(), max(sleeps) <= LIMIT_POLL, sum(sleeps), attempts_in(rig),
            rig.agent.warnings) == (
        PRODUCED, 2, UNTIL, True, 5460.0, [(1, S), (1, HE), (2, S), (2, OK)],
        [waited_warning("explore", 1, "session", UNTIL)])


def test_the_limit_wait_is_recorded_on_the_phase(stack):
    rig = a_wired_rig(stack, (limited(SESSION_LINE), Garbles(VALID)), settings=WAITING)

    rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    assert phase_records_in(rig) == [
        PhaseRecord("explore", "agent", "started", NOW, None, None),
        PhaseRecord("explore", "agent", "started", NOW, None, waiting_detail(UNTIL, "session")),
        PhaseRecord("explore", "agent", "started", NOW, None, None),
        PhaseRecord("explore", "agent", "done", NOW, UNTIL, None),
    ]


@pytest.mark.parametrize("phase, plays, given, then", [
    pytest.param(explore(passing, retry=None),
                 (limited(SESSION_LINE), EXITS_3, limited(LATER_LINE), Garbles(VALID)), {"settings": WAITING},
                 (PRODUCED, 4, 14460.0, LATER_RESET + timedelta(seconds=60)),
                 id="a limit hit spends neither the retry budget nor the free redispatch"),
    pytest.param(explore(passing), (limited(SESSION_LINE), Garbles(VALID)),
                 {"settings": replace(SETTINGS_AT, max_limit_wait_hours=1.6)},
                 (PRODUCED, 2, 5460.0, UNTIL), id="a cap above the wait still waits"),
    pytest.param(explore(passing), (limited(UNKNOWN_LINE), Garbles(VALID)), {"settings": WAITING},
                 (PRODUCED, 2, 900.0, NOW + timedelta(seconds=900)), id="an unknown reset backs off a fixed time"),
    pytest.param(explore(passing), (limited(SESSION_LINE), Garbles(VALID)), {"settings": WAITING, "late": True},
                 (PRODUCED, 2, 0, NOW + timedelta(hours=2)),
                 id="a reset already past dispatches again without sleeping"),
])
def test_limit_waits(stack, phase, plays, given, then):
    rig = a_wired_rig(stack, plays, settings=given["settings"], clock=past_the_reset() if given.get("late") else None)

    result = rig.agent.run(phase, CONTEXT_AT, RENDERED)

    assert (result, launches_in(rig), sum(rig.w.fakes.sleeper.sleeps), rig.clock.now()) == then


@pytest.mark.parametrize("plays, given, then", [
    pytest.param((limited(WEEKLY_LINE),), {"settings": WAITING},
                 (f"usage limit hit (weekly, resets at {WEEKLY_RESET.isoformat()}): {WEEKLY_LINE}; that is 48.0h away, over"
                  " --max-limit-wait 8h", 1, 0),
                 id="a reset beyond the cap escalates naming the reset time"),
    pytest.param((limited(WEEKLY_LINE), Garbles(VALID)), {"settings": replace(WAITING, max_limit_wait_hours=0)},
                 (f"usage limit hit (weekly, resets at {WEEKLY_RESET.isoformat()}): {WEEKLY_LINE}; waiting is disabled"
                  " (--max-limit-wait 0)", 1, 0),
                 id="a cap of zero never waits"),
    pytest.param((limited(SESSION_LINE), Garbles(VALID)), {"settings": SETTINGS_AT},
                 (f"usage limit hit (session, resets at {SESSION_RESET.isoformat()}): {SESSION_LINE}; waiting is disabled"
                  " (--max-limit-wait 0)", 1, 0),
                 id="by default a limit hit escalates at once"),
    pytest.param((limited(UNKNOWN_LINE),), {"settings": WAITING},
                 (f"usage limit hit (session, reset time unknown): {UNKNOWN_LINE}; the limit was still hit after 4 waits",
                  5, 3600.0),
                 id="an unknown reset that keeps coming back escalates"),
    pytest.param((limited(SESSION_LINE),), {"settings": WAITING, "late": True},
                 (f"usage limit hit (session, resets at {SESSION_RESET.isoformat()}): {SESSION_LINE}; the limit was still"
                  " hit after 6 waits", 7, 0),
                 id="a limit hit after six waits escalates"),
])
def test_a_limit_hit_escalates(stack, plays, given, then):
    rig = a_wired_rig(stack, plays, settings=given["settings"], clock=past_the_reset() if given.get("late") else None)

    with pytest.raises(AgentPhaseFailed) as caught:
        rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    detail, launches, slept = then
    last = phase_records_in(rig)[-1]
    assert (caught.value.outcome, caught.value.detail, caught.value.result, launches_in(rig),
            sum(rig.w.fakes.sleeper.sleeps), last.status, last.detail) == (
        HE, detail, None, launches, slept, "failed", detail)


def test_a_harness_without_limit_reporting_keeps_the_ordinary_harness_error_path(stack):
    rig = a_wired_rig(stack, (Exits(3, "the harness crashed\n"), Garbles(VALID)), settings=WAITING)

    result = rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    assert (result, rig.agent.warnings, rig.w.fakes.sleeper.sleeps) == (
        PRODUCED, [redispatched(1, "the harness exited 3")], [])


@pytest.mark.parametrize("stopped_at", [
    pytest.param(3, id="a stop during the wait interrupts it without failing the phase"),
    pytest.param(0, id="a stop already requested interrupts before any sleep"),
])
def test_a_stop_interrupts_the_wait(stack, stopped_at):
    stop = StopSignal()
    if stopped_at == 0:
        stop.trigger(STORY)
    rig = a_wired_rig(stack, (limited(SESSION_LINE), Garbles(VALID)), settings=WAITING, stop=stop,
                      sleeper=StoppingSleeper(stop, stopped_at))

    with pytest.raises(LimitWaitInterrupted) as caught:
        rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    last = phase_records_in(rig)[-1]
    assert (caught.value.phase, launches_in(rig), len(rig.w.fakes.sleeper.sleeps), (last.status, last.detail),
            [status for _name, status in phases_in(rig) if status == "failed"], attempts_in(rig)) == (
        "explore", 1, stopped_at, (S, INTERRUPTED_DETAIL), [], [(1, S), (1, HE)])


SOURCE_RUN = "r0"
SOURCE = Path("/data/unlit/runs/r0") / CARD_ID
RECORDED_START = NOW - timedelta(days=1)
OTHER_STORY = "5e6f7a8b"
OTHER_CARD = "0c1d2e3f"
UNREADABLE = RecordedRunUnreadable("JournalError: the events of run 'r0' cannot be decoded")


def source_result(n: int) -> Path:
    return SOURCE / f"explore.{n}" / "result.json"


def recorded_attempt(n: int, status: str = OK) -> AttemptRecord:
    folder = SOURCE / f"explore.{n}"
    dispatch = build_dispatch(target=Target("fake", "fake-model"), role=EXPLORER, cwd=WORKTREE,
                              prompt_path=folder / "prompt.txt", attempt_dir=folder, timeout=45.0)
    ended = status != S
    return AttemptRecord(n, dispatch, status, 0 if ended else None, 1.25 if ended else None, folder / "prompt.txt",
                         dispatch.result_path, folder / STDOUT_NAME)


def source_run(*attempts: AttemptRecord, story: str = STORY, card: str = CARD_ID, phase: str = "explore") -> RecordedRun:
    recorded = RecordedPhase(PhaseRecord(phase, "agent", "done", RECORDED_START, RECORDED_START, None), attempts)
    return RecordedRun(SOURCE_RUN, (RecordedSubtask(story, card, (recorded,)),))


def on_disk(*numbers: int, text: str = VALID) -> dict[Path, bytes]:
    return {source_result(n): text.encode("utf-8") for n in numbers}


def adopted_record(name: str = "explore"):
    return call(STORY, CARD_ID, PhaseRecord(name, "agent", "done", RECORDED_START, NOW, None))


def reused(n: int, phase: str = "explore") -> str:
    return reused_warning(phase, n, SOURCE_RUN)


def declined(n: int | None, why: str) -> str:
    return declined_warning("explore", n, SOURCE_RUN, why)


OK_OK_HE = source_run(recorded_attempt(1), recorded_attempt(2), recorded_attempt(3, HE))
NOTHING = (None, [], [], [])


@pytest.mark.parametrize("phase, run, files, floor, then", [
    pytest.param(explore(passing), source_run(recorded_attempt(1)), on_disk(1), 0,
                 (Adopted(PRODUCED, 1, SOURCE_RUN), [adopted_record()], [reused(1)], [source_result(1)]),
                 id="the recorded result is returned without dispatching"),
    pytest.param(explore(passing), OK_OK_HE, on_disk(1, 2, 3), 0,
                 (Adopted(PRODUCED, 2, SOURCE_RUN), [adopted_record()], [reused(2)], [source_result(2)]),
                 id="the highest ok attempt above floor 0"),
    pytest.param(explore(passing), OK_OK_HE, on_disk(1, 2, 3), 1,
                 (Adopted(PRODUCED, 2, SOURCE_RUN), [adopted_record()], [reused(2)], [source_result(2)]),
                 id="the highest ok attempt above floor 1"),
    pytest.param(explore(passing), OK_OK_HE, on_disk(1, 2, 3), 2, NOTHING, id="nothing above floor 2"),
    pytest.param(explore(passing), source_run(recorded_attempt(1)), on_disk(1), 1, NOTHING,
                 id="an attempt at or below the floor is not adopted"),
    pytest.param(explore(passing), source_run(recorded_attempt(1, S)), on_disk(1), 0, NOTHING,
                 id="an orphaned started attempt is never adopted"),
    pytest.param(explore(passing), source_run(recorded_attempt(1, HE)), on_disk(1), 0, NOTHING,
                 id="a harness_error attempt is never adopted"),
    pytest.param(explore(passing), source_run(recorded_attempt(1), phase="spec"), on_disk(1), 0, NOTHING,
                 id="a phase the source run never recorded adopts nothing"),
    pytest.param(explore(passing), source_run(recorded_attempt(1), card=OTHER_CARD), on_disk(1), 0, NOTHING,
                 id="a card the source run never recorded adopts nothing"),
    pytest.param(explore(passing), source_run(recorded_attempt(1), story=OTHER_STORY), on_disk(1), 0,
                 (Adopted(PRODUCED, 1, SOURCE_RUN), [adopted_record()], [reused(1)], [source_result(1)]),
                 id="the card under another story is adopted"),
    pytest.param(spec_phase(), source_run(recorded_attempt(1), phase="spec"), {}, 0,
                 (Adopted(None, 1, SOURCE_RUN), [adopted_record("spec")], [reused(1, "spec")], []),
                 id="a phase without a result model adopts None"),
    pytest.param(explore(warning), source_run(recorded_attempt(1)), on_disk(1), 0,
                 (Adopted(PRODUCED, 1, SOURCE_RUN), [adopted_record()], [WARNED, reused(1)], [source_result(1)]),
                 id="a gate warning does not stop the adoption"),
])
def test_adopt(phase, run, files, floor, then):
    rig = a_rig(files=files, recorded=FakeRecordedRuns({SOURCE_RUN: run}))

    adopted = rig.agent.adopt(phase, CONTEXT, source_run=SOURCE_RUN, floor=floor)

    assert (adopted, rig.journal.record_phase.call_args_list, rig.agent.warnings, reads_of(rig.disk),
            rig.journal.record_attempt.call_args_list, rig.launcher.calls, rig.recorded.calls) == (
        *then, [], [], [SOURCE_RUN])


@pytest.mark.parametrize("phase, runs, files, then", [
    pytest.param(explore(passing), {SOURCE_RUN: source_run(recorded_attempt(1))}, {},
                 declined(1, f"the harness wrote no result file at {source_result(1)}"), id="a deleted result declines"),
    pytest.param(explore(passing), {SOURCE_RUN: source_run(recorded_attempt(1))}, on_disk(1, text=NOT_JSON),
                 declined(1, Verdict.of_result_text(source_result(1), NOT_JSON, CriticResult).detail),
                 id="a result that is not JSON declines"),
    pytest.param(explore(passing), {SOURCE_RUN: source_run(recorded_attempt(1))}, on_disk(1, text=INVALID),
                 declined(1, Verdict.of_result_text(source_result(1), INVALID, CriticResult).detail),
                 id="a result the model refuses declines"),
    pytest.param(explore(blocked), {SOURCE_RUN: source_run(recorded_attempt(1))}, on_disk(1), declined(1, BLOCKED),
                 id="a gate that fails now declines"),
    pytest.param(explore(raising), {SOURCE_RUN: source_run(recorded_attempt(1))}, on_disk(1), declined(1, RAISED),
                 id="a gate that raises now declines"),
    pytest.param(explore(passing), {SOURCE_RUN: UNREADABLE}, {},
                 declined(None, "its events cannot be read: JournalError: the events of run 'r0' cannot be decoded"),
                 id="an unreadable source run declines"),
    pytest.param(explore(passing), {}, {}, declined(None, "its events cannot be read: LookupError: run 'r0' has no events"),
                 id="a source run with no events declines"),
])
def test_adopt_declines(phase, runs, files, then):
    rig = a_rig(files=files, recorded=FakeRecordedRuns(runs))

    adopted = rig.agent.adopt(phase, CONTEXT, source_run=SOURCE_RUN, floor=0)

    assert (adopted, rig.agent.warnings, rig.journal.mock_calls, rig.launcher.calls) == (None, [then], [], [])


@pytest.mark.parametrize("phase, given, raised, then", [
    pytest.param(explore(output_gate), {}, EngineError, [], id="an unbindable gate raises and records nothing"),
    pytest.param(explore(passing), {"phase_error": busy_on_done}, JournalBusy, ["done"],
                 id="a busy journal on the done record propagates and warns nothing"),
])
def test_adopt_propagates(phase, given, raised, then):
    rig = a_rig(files=on_disk(1), recorded=FakeRecordedRuns({SOURCE_RUN: source_run(recorded_attempt(1))}), **given)

    with pytest.raises(raised):
        rig.agent.adopt(phase, CONTEXT, source_run=SOURCE_RUN, floor=0)

    assert ([c.args[2].status for c in rig.journal.record_phase.call_args_list],
            rig.journal.record_attempt.call_args_list, rig.agent.warnings, rig.launcher.calls) == (then, [], [], [])


@pytest.mark.parametrize("cancel_at, phases, attempts, launches", [
    pytest.param("launch", [(("explore"), S)], [(1, S)], 1,
                 id="a launch that ends after the call was cancelled records nothing and is not redispatched"),
    pytest.param("start", [], [], 0, id="a call cancelled before it started records and launches nothing"),
])
def test_a_cancelled_call_stops_the_runner(cancel_at, phases, attempts, launches):
    cancelled = {"now": cancel_at == "start"}
    rig = a_rig((None,), (EXIT_2,), cancelled=lambda: cancelled["now"])
    launch = rig.launcher.launch

    def cancelling_launch(*args, **kwargs):
        end = launch(*args, **kwargs)
        cancelled["now"] = True
        return end

    rig.launcher.launch = cancelling_launch

    with pytest.raises(WalkCancelled):
        rig.agent.run(explore(passing, retry=None), CONTEXT, RENDERED)

    assert (phases_of(rig.journal), attempts_of(rig.journal), len(rig.launcher.calls), rig.agent.warnings) == (
        phases, attempts, launches, [])


OWN_PROMPT = "# Security\n\nLook for secrets in the diff.\n"
INSTRUCTIONS = "Report every finding, however small."
REVIEWER = RoleBundle(name="reviewer", system="Standing instructions for reviewer.\n",
                      policy=Policy(allowed_tools=["Read"], default_model={"fake": "reviewer-model"}, max_attempts=1),
                      methodology={"reviewing.md": "# Reviewing\n"})
WITH_REVIEWER = {"explorer": EXPLORER, "reviewer": REVIEWER}


def security(**fields) -> AgentPhase:
    return AgentPhase(**{"name": "security", "role": "security", "inputs": (), "result": CriticResult,
                         "prompt": OWN_PROMPT, **fields})


def test_an_own_prompt_is_the_briefs_first_part_and_its_notes_follow():
    rig = a_rig(roles=WITH_REVIEWER)
    notes = engine_notes(("one_shot", "trailer"))

    rig.agent.run(security(instructions=INSTRUCTIONS, notes=("one_shot", "trailer")), CONTEXT, RENDERED)

    own = RoleBundle(name="security", system=OWN_PROMPT, policy=REVIEWER.policy)
    prompt = rig.launcher.prompts[0]
    assert prompt == append_feedback(compose_brief(own, RENDERED, result_path=result_path(1, "security"),
                                                   result_model=CriticResult, instructions=INSTRUCTIONS, notes=notes), ())
    assert (prompt.startswith(OWN_PROMPT), METHODOLOGY_HEADING_PREFIX in prompt,
            INSTRUCTIONS_HEADING + "\n" + INSTRUCTIONS in prompt) == (True, False, True)
    assert prompt.index(RENDERED.text.strip("\n")) < prompt.index(notes) < prompt.index(RESULT_HEADING)
    dispatch = rig.launcher.calls[0][0]
    assert (dispatch.role, dispatch.model) == ("security", "reviewer-model")


@pytest.mark.parametrize("settings, model", [
    pytest.param(SETTINGS, "claude-opus-5-5", id="the step's model on the default harness"),
    pytest.param(replace(SETTINGS, harness_map={"security": HarnessAssignment(harness="fake", model="mapped-model")}),
                 "mapped-model", id="a harness_map entry for the role still wins"),
])
def test_an_own_step_with_a_model_is_dispatched_on_it(settings, model):
    rig = a_rig(roles=WITH_REVIEWER, settings=settings)

    rig.agent.run(security(model="claude-opus-5-5"), CONTEXT, RENDERED)

    assert rig.launcher.calls[0][0].model == model


@pytest.mark.parametrize("limit, overrides, timeout", [
    pytest.param(timedelta(minutes=90), {}, 5400.0, id="the step's limit is its launcher timeout"),
    pytest.param(timedelta(minutes=90), {"explore": 300.0}, 300.0, id="the run's entry for the phase wins"),
    pytest.param(None, {}, 45.0, id="with neither, the run default"),
])
def test_a_steps_limit_is_its_launcher_timeout_unless_the_run_names_the_phase(limit, overrides, timeout):
    rig = a_rig(settings=replace(SETTINGS, harness_timeouts=overrides))

    rig.agent.run(explore(passing, limit=limit), CONTEXT, RENDERED)

    assert [dispatch.timeout for dispatch, _mode, _log in rig.launcher.calls] == [timeout]


def test_an_unknown_note_fails_the_phase():
    rig = a_rig()

    with pytest.raises(EngineError) as caught:
        rig.agent.run(explore(passing, notes=("nonsense",)), CONTEXT, RENDERED)

    assert caught.value.reason.startswith("names no engine note: 'nonsense'; the notes are: one_shot, ")
    assert (phases_of(rig.journal), last_detail(rig.journal), rig.launcher.calls) == (
        [("explore", S), ("explore", "failed")], f"EngineError: {caught.value}", [])


def test_an_own_step_without_a_reviewer_bundle_records_nothing():
    rig = a_rig()

    with pytest.raises(RoleBundleError) as caught:
        rig.agent.run(security(), CONTEXT, RENDERED)

    assert (caught.value.role, rig.journal.mock_calls, rig.launcher.calls) == ("reviewer", [], [])
