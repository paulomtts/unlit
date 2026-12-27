import sqlite3
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from contextlib import ExitStack, closing, contextmanager
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.edges import DATA, SANDBOX, wired_app
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_sleeper import FakeSleeper
from tests.fakes.scripted_agent import Acts, Ends, Exits, Garbles, Outcome, Play, TimesOut
from tests.modules.workflow.application.services.governed_host import BROKEN, adaptive, fixed
from tests.modules.workflow.application.wired import BASE, BRANCH, REPO, WT, Wired, running, wired
from unlit.bootstrap.app import App
from unlit.bootstrap.ports import Run
from unlit.kernel.stop import StopSignal
from unlit.kernel.usage import ResourceUse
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
from unlit.modules.workflow.application.logic.slot_wait import SLOT_INTERRUPTED_DETAIL
from unlit.modules.workflow.application.ports.dispatch_files import DispatchFiles
from unlit.modules.workflow.application.ports.notices import Notices
from unlit.modules.workflow.application.services.agent_runner import AgentRunnerService
from unlit.modules.workflow.application.services.attempt_service import AttemptService
from unlit.modules.workflow.application.services.gate_evaluation import GateEvaluationService
from unlit.modules.workflow.application.services.slot_wait import SlotWaitService
from unlit.modules.workflow.domain.dispatch import (
    LIMIT_POLL,
    STDOUT_NAME,
    Adopted,
    Dispatch,
    HarnessAssignment,
    RunnerSettings,
    Target,
    Verdict,
)
from unlit.modules.workflow.domain.errors import (
    AgentPhaseFailed,
    EngineError,
    GitError,
    JournalBusy,
    LaunchFailed,
    LimitWaitInterrupted,
    RoleBundleError,
    SlotsRefused,
    SlotWaitInterrupted,
    WalkCancelled,
)
from unlit.modules.workflow.domain.journal import AttemptRecord, AttemptStatus, PhaseRecord
from unlit.modules.workflow.domain.phases import AgentPhase, Retry
from unlit.modules.workflow.domain.prompt import RenderedPrompt
from unlit.modules.workflow.domain.results import CriticResult, ExploreResult, SpecResult
from unlit.modules.workflow.domain.roles import RoleBundle

NOW = datetime(2026, 12, 3, 2, 7, tzinfo=UTC)
STORY = "2143808b"
CARD_ID = "bf8e415b"
RENDERED = RenderedPrompt(phase="explore", text="# phase: explore\n# role: explorer\n", sections=(("card", "{}"),))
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

TIMED_OUT = "the harness timed out and was killed after 1.2s"
WORKTREE_REASON = ("cannot dispatch: the context has no worktree to run the harness in (the worktree phase runs before"
                   " any agent phase that writes)")


def redispatched(n: int, detail: str, phase: str = "explore") -> str:
    return f"phase {phase!r}: attempt {n} ended harness_error ({detail}); dispatching once more"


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
LONG_SETTINGS = replace(SETTINGS_AT, harness_timeout=1800.0)
NEAR_LIMIT_1 = "phase 'explore': attempt 1 ran 25.0 of 30.0 min (83% of its limit)"
NEAR_LIMIT_2 = "phase 'explore': attempt 2 ran 25.0 of 30.0 min (83% of its limit)"


def attempt_at(n: int, phase: str = "explore") -> Path:
    return CARD_AT / f"{phase}.{n}"


def result_at(n: int, phase: str = "explore") -> Path:
    return attempt_at(n, phase) / "result.json"


def exits_3_with_a_result(n: int) -> Acts:
    """Attempt `n` of `explore` writes the valid result, then exits 3."""

    def write() -> None:
        result_at(n).write_text(VALID, encoding="utf-8")

    return Acts(write, EXITS_3)


def runs_long(n: int, text: str = VALID) -> Acts:
    """Attempt `n` of `explore` writes `text` as its result, then exits 0 after 1500 seconds."""

    def write() -> None:
        result_at(n).write_text(text, encoding="utf-8")

    return Acts(write, Exits(0, "", 1500.0))


def near_limit(text: str, n: int, timeout: float = 1800.0) -> tuple[str, int, dict[str, object]]:
    return ("explore", n, {"code": "step_near_limit", "text": text, "duration": 1500.0, "timeout": timeout})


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
                cancelled: Callable[[], bool] | None = None, source: Source | None = None,
                notices: Notices | None = None, governed: str | None = None,
                git: Mapping[tuple[str, ...], str | GitError] | None = None) -> WiredRig:
    w = wired(now=NOW, plays={"explore": plays}, sleeper=sleeper, governed=governed, git=git)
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
                               recorded=ports.recorded, cancelled=cancelled,
                               notices=ports.journal if notices is None else notices,
                               slots=SlotWaitService(ports.slots, ports.journal, w.fakes.sleeper),
                               files=ports.files, git=w.fakes.git)
    return WiredRig(agent, w, touched, ports.roles.load(role), clock)


def _recorded(w: Wired, source: Source) -> None:
    """Record `source` as the run `SOURCE_RUN`, through the real run records and the real journal, in a hold of it."""
    records, ports = w.app.ports.runs.records, w.app.ports.workflow
    role = ports.roles.load("explorer")
    with running(w, SOURCE_RUN):
        if source.headed:
            run = Run.model_validate({
                "id": SOURCE_RUN, "workflow": "task", "repo_dir": REPO, "base_branch": BASE, "branch_prefix": "m1",
                "stories": [{
                    "card_id": source.story, "title": "A story", "level": 0,
                    "subtasks": [{"card_id": source.card, "branch": BRANCH, "base_branch": BASE, "worktree_path": WT}],
                }],
            })
            story = run.stories[0]
            records.record_run(run)
            records.record_story(story)
            records.record_subtask(source.story, story.subtasks[0])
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


def notices_in(rig: WiredRig) -> list[tuple[str, int, dict[str, object]]]:
    return [(row.phase, row.attempt, row.payload) for row in _events(rig, "warning")]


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
def test_a_busy_journal_propagates_without_a_failed_record(stack, recorded):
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
                 (PRODUCED, 2, 3600.0, NOW + timedelta(seconds=3600)), id="an unknown reset backs off a fixed time"),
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
                 (f"usage limit hit (session, reset time unknown): {UNKNOWN_LINE}; the limit was still hit after 5 waits",
                  6, 18000.0),
                 id="an unknown reset that keeps coming back escalates"),
    pytest.param((limited(SESSION_LINE),), {"settings": WAITING, "late": True},
                 (f"usage limit hit (session, resets at {SESSION_RESET.isoformat()}): {SESSION_LINE}; the limit was still"
                  " hit after 5 waits", 6, 0),
                 id="a limit hit after five waits escalates"),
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


OTHER_STORY = "5e6f7a8b"
OTHER_CARD = "0c1d2e3f"


def source_result(n: int) -> Path:
    return SOURCE_AT / f"explore.{n}" / "result.json"


def on_disk(*numbers: int, text: str = VALID) -> dict[Path, str]:
    return {source_result(n): text for n in numbers}


def adopted_record(name: str = "explore") -> PhaseRecord:
    return PhaseRecord(name, "agent", "done", RECORDED_START, NOW, None)


def reused(n: int, phase: str = "explore") -> str:
    return reused_warning(phase, n, SOURCE_RUN)


def declined(n: int | None, why: str) -> str:
    return declined_warning("explore", n, SOURCE_RUN, why)


OK_OK_HE = Source(((1, OK), (2, OK), (3, HE)))
NOTHING = (None, [], [], [])


@pytest.mark.parametrize("phase, source, files, floor, then", [
    pytest.param(explore(passing), Source(), on_disk(1), 0,
                 (Adopted(PRODUCED, 1, SOURCE_RUN), [adopted_record()], [reused(1)], [source_result(1)]),
                 id="the recorded result is returned without dispatching"),
    pytest.param(explore(passing), OK_OK_HE, on_disk(1, 2, 3), 0,
                 (Adopted(PRODUCED, 2, SOURCE_RUN), [adopted_record()], [reused(2)], [source_result(2)]),
                 id="the highest ok attempt above floor 0"),
    pytest.param(explore(passing), OK_OK_HE, on_disk(1, 2, 3), 1,
                 (Adopted(PRODUCED, 2, SOURCE_RUN), [adopted_record()], [reused(2)], [source_result(2)]),
                 id="the highest ok attempt above floor 1"),
    pytest.param(explore(passing), OK_OK_HE, on_disk(1, 2, 3), 2, NOTHING, id="nothing above floor 2"),
    pytest.param(explore(passing), Source(), on_disk(1), 1, NOTHING,
                 id="an attempt at or below the floor is not adopted"),
    pytest.param(explore(passing), Source(((1, S),)), on_disk(1), 0, NOTHING,
                 id="an orphaned started attempt is never adopted"),
    pytest.param(explore(passing), Source(((1, HE),)), on_disk(1), 0, NOTHING,
                 id="a harness_error attempt is never adopted"),
    pytest.param(explore(passing), Source(phase="spec"), on_disk(1), 0, NOTHING,
                 id="a phase the source run never recorded adopts nothing"),
    pytest.param(explore(passing), Source(card=OTHER_CARD), on_disk(1), 0, NOTHING,
                 id="a card the source run never recorded adopts nothing"),
    pytest.param(explore(passing), Source(story=OTHER_STORY), on_disk(1), 0,
                 (Adopted(PRODUCED, 1, SOURCE_RUN), [adopted_record()], [reused(1)], [source_result(1)]),
                 id="the card under another story is adopted"),
    pytest.param(spec_phase(), Source(phase="spec"), {}, 0,
                 (Adopted(None, 1, SOURCE_RUN), [adopted_record("spec")], [reused(1, "spec")], []),
                 id="a phase without a result model adopts None"),
    pytest.param(explore(warning), Source(), on_disk(1), 0,
                 (Adopted(PRODUCED, 1, SOURCE_RUN), [adopted_record()], [WARNED, reused(1)], [source_result(1)]),
                 id="a gate warning does not stop the adoption"),
])
def test_adopt(stack, phase, source, files, floor, then):
    rig = a_wired_rig(stack, files=files, source=source)

    adopted = rig.agent.adopt(phase, CONTEXT_AT, source_run=SOURCE_RUN, floor=floor)

    assert (adopted, phase_records_in(rig), rig.agent.warnings, reads_in(rig), attempts_in(rig), launches_in(rig)) == (
        *then, [], 0)


@pytest.mark.parametrize("phase, source, files, then", [
    pytest.param(explore(passing), Source(), {},
                 declined(1, f"the harness wrote no result file at {source_result(1)}"), id="a deleted result declines"),
    pytest.param(explore(passing), Source(), on_disk(1, text=NOT_JSON),
                 declined(1, Verdict.of_result_text(source_result(1), NOT_JSON, CriticResult).detail),
                 id="a result that is not JSON declines"),
    pytest.param(explore(passing), Source(), on_disk(1, text=INVALID),
                 declined(1, Verdict.of_result_text(source_result(1), INVALID, CriticResult).detail),
                 id="a result the model refuses declines"),
    pytest.param(explore(blocked), Source(), on_disk(1), declined(1, BLOCKED), id="a gate that fails now declines"),
    pytest.param(explore(raising), Source(), on_disk(1), declined(1, RAISED), id="a gate that raises now declines"),
    pytest.param(explore(passing), Source(headed=False), on_disk(1),
                 declined(None, "its events cannot be read: JournalError: journal line 2 is a phase_upsert but no run_upsert"
                                " preceded it: the head of the journal is missing"),
                 id="an unreadable source run declines"),
    pytest.param(explore(passing), None, {}, declined(None, "its events cannot be read: JournalError: run 'r0' has no events"),
                 id="a source run with no events declines"),
])
def test_adopt_declines(stack, phase, source, files, then):
    rig = a_wired_rig(stack, files=files, source=source)

    adopted = rig.agent.adopt(phase, CONTEXT_AT, source_run=SOURCE_RUN, floor=0)

    assert (adopted, rig.agent.warnings, phases_in(rig), attempts_in(rig), launches_in(rig)) == (None, [then], [], [], 0)


@pytest.mark.parametrize("phase, busy, raised", [
    pytest.param(explore(output_gate), False, EngineError, id="an unbindable gate raises and records nothing"),
    pytest.param(explore(passing), True, JournalBusy, id="a busy journal on the done record propagates and warns nothing"),
])
def test_adopt_propagates(stack, phase, busy, raised):
    rig = a_wired_rig(stack, files=on_disk(1), source=Source())
    if busy:
        stack.enter_context(store_held_elsewhere())

    with pytest.raises(raised):
        rig.agent.adopt(phase, CONTEXT_AT, source_run=SOURCE_RUN, floor=0)

    assert (phases_in(rig), attempts_in(rig), rig.agent.warnings, launches_in(rig), reads_in(rig)) == (
        [], [], [], 0, [source_result(1)])


@pytest.mark.parametrize("cancel_at, phases, attempts, launches", [
    pytest.param("launch", [("explore", S)], [(1, S)], 1,
                 id="a launch that ends after the call was cancelled records nothing and is not redispatched"),
    pytest.param("start", [], [], 0, id="a call cancelled before it started records and launches nothing"),
])
def test_a_cancelled_call_stops_the_runner(stack, cancel_at, phases, attempts, launches):
    cancelled = {"now": cancel_at == "start"}
    rig = a_wired_rig(stack, (Acts(lambda: cancelled.update(now=True), EXITS_2),), cancelled=lambda: cancelled["now"])

    with pytest.raises(WalkCancelled):
        rig.agent.run(explore(passing, retry=None), CONTEXT_AT, RENDERED)

    assert (phases_in(rig), attempts_in(rig), launches_in(rig), rig.agent.warnings) == (phases, attempts, launches, [])


OWN_PROMPT = "# Security\n\nLook for secrets in the diff.\n"
INSTRUCTIONS = "Report every finding, however small."


def security(**fields) -> AgentPhase:
    return AgentPhase(**{"name": "security", "role": "security", "inputs": (), "result": CriticResult,
                         "prompt": OWN_PROMPT, **fields})


def test_an_own_prompt_is_the_briefs_first_part_and_its_notes_follow(stack):
    rig = a_wired_rig(stack, role="reviewer")
    notes = engine_notes(("one_shot", "trailer"))

    rig.agent.run(security(instructions=INSTRUCTIONS, notes=("one_shot", "trailer")), CONTEXT_AT, RENDERED)

    own = RoleBundle(name="security", system=OWN_PROMPT, policy=rig.role.policy)
    [prompt] = briefs_in(rig)
    assert prompt == append_feedback(compose_brief(own, RENDERED, result_path=result_at(1, "security"),
                                                   result_model=CriticResult, instructions=INSTRUCTIONS, notes=notes), ())
    assert (prompt.startswith(OWN_PROMPT), INSTRUCTIONS_HEADING + "\n" + INSTRUCTIONS in prompt) == (True, True)
    assert prompt.index(RENDERED.text.strip("\n")) < prompt.index(notes) < prompt.index(RESULT_HEADING)
    _phase, recorded = attempt_records_in(rig)[0]
    assert (recorded.dispatch.role, recorded.dispatch.model) == ("security", rig.role.policy.default_model["claude"])


def test_an_own_prompt_leaves_out_the_bundles_methodology(stack):
    rig = a_wired_rig(stack, role="coder")

    rig.agent.run(security(role="coder"), CONTEXT_AT, RENDERED)

    [prompt] = briefs_in(rig)
    assert (bool(rig.role.methodology), prompt.startswith(OWN_PROMPT), METHODOLOGY_HEADING_PREFIX in prompt) == (
        True, True, False)


@pytest.mark.parametrize("settings, model", [
    pytest.param(SETTINGS_AT, "claude-opus-5-5", id="the step's model on the default harness"),
    pytest.param(replace(SETTINGS_AT, harness_map={"security": HarnessAssignment(harness="claude", model="mapped-model")}),
                 "mapped-model", id="a harness_map entry for the role still wins"),
])
def test_an_own_step_with_a_model_is_dispatched_on_it(stack, settings, model):
    rig = a_wired_rig(stack, settings=settings)

    rig.agent.run(security(model="claude-opus-5-5"), CONTEXT_AT, RENDERED)

    [(_mode, argv, *_rest)] = rig.w.fakes.launcher.calls
    assert argv[:3] == ["claude", "--model", model]


@pytest.mark.parametrize("limit, overrides, timeout", [
    pytest.param(timedelta(minutes=90), {}, 5400.0, id="the step's limit is its launcher timeout"),
    pytest.param(timedelta(minutes=90), {"explore": 300.0}, 300.0, id="the run's entry for the phase wins"),
    pytest.param(None, {}, 45.0, id="with neither, the run default"),
])
def test_a_steps_limit_is_its_launcher_timeout_unless_the_run_names_the_phase(stack, limit, overrides, timeout):
    rig = a_wired_rig(stack, settings=replace(SETTINGS_AT, harness_timeouts=overrides))

    rig.agent.run(explore(passing, limit=limit), CONTEXT_AT, RENDERED)

    assert [launched for _mode, _argv, _cwd, launched, _log, _handle in rig.w.fakes.launcher.calls] == [timeout]


def test_an_unknown_note_fails_the_phase(stack):
    rig = a_wired_rig(stack)

    with pytest.raises(EngineError) as caught:
        rig.agent.run(explore(passing, notes=("nonsense",)), CONTEXT_AT, RENDERED)

    assert caught.value.reason.startswith("names no engine note: 'nonsense'; the notes are: one_shot, ")
    assert (phases_in(rig), last_detail_in(rig), launches_in(rig)) == (
        [("explore", S), ("explore", "failed")], f"EngineError: {caught.value}", 0)


def test_an_attempt_that_used_most_of_its_limit_is_flagged_and_recorded(stack):
    rig = a_wired_rig(stack, (runs_long(1),), settings=LONG_SETTINGS)

    result = rig.agent.run(explore(passing, retry=None), CONTEXT_AT, RENDERED)

    assert (result, rig.agent.warnings, notices_in(rig)) == (PRODUCED, [NEAR_LIMIT_1], [near_limit(NEAR_LIMIT_1, 1)])


def test_a_timed_out_attempt_is_not_flagged(stack):
    rig = a_wired_rig(stack, (TimesOut(1800.0),), settings=LONG_SETTINGS)

    outcome = ran_in(rig, explore(passing, retry=None))

    assert (outcome[0], [w for w in rig.agent.warnings if "of its limit" in w], notices_in(rig)) == (HE, [], [])


def test_a_refused_notice_does_not_fail_the_phase(stack):
    holding_no_run = wired(now=NOW).app.ports.workflow.journal
    rig = a_wired_rig(stack, (runs_long(1),), settings=LONG_SETTINGS, notices=holding_no_run)

    result = rig.agent.run(explore(passing, retry=None), CONTEXT_AT, RENDERED)

    assert (result, rig.agent.warnings, phases_in(rig), notices_in(rig)) == (
        PRODUCED, [NEAR_LIMIT_1], [("explore", S), ("explore", "done")], [])


def test_each_long_attempt_is_flagged_by_itself(stack):
    rig = a_wired_rig(stack, (runs_long(1, INVALID), runs_long(2)), settings=LONG_SETTINGS)

    result = rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    assert (result, attempts_in(rig), rig.agent.warnings, notices_in(rig)) == (
        PRODUCED, [(1, S), (1, SI), (2, S), (2, OK)], [NEAR_LIMIT_1, NEAR_LIMIT_2],
        [near_limit(NEAR_LIMIT_1, 1), near_limit(NEAR_LIMIT_2, 2)])


def test_the_share_is_of_the_attempts_effective_timeout(stack):
    settings = replace(LONG_SETTINGS, harness_timeouts={"explore": 1600.0})
    rig = a_wired_rig(stack, (runs_long(1),), settings=settings)
    text = "phase 'explore': attempt 1 ran 25.0 of 26.7 min (94% of its limit)"

    rig.agent.run(explore(passing, retry=None), CONTEXT_AT, RENDERED)

    assert (rig.agent.warnings, notices_in(rig)) == ([text], [near_limit(text, 1, 1600.0)])


def test_a_short_attempt_is_not_flagged(stack):
    rig = a_wired_rig(stack, settings=LONG_SETTINGS)

    rig.agent.run(explore(passing, retry=None), CONTEXT_AT, RENDERED)

    assert (rig.agent.warnings, notices_in(rig)) == ([], [])


SLOT_WITHHELD = "waiting for a agent slot: 1 running, limit 1 (limit)"
ONE_AGENT = replace(SETTINGS_AT, agents_max=1)


def busy_agent(rig: WiredRig) -> tuple[App, int]:
    """A second governed app over the rig's fakes (another controller on the same machine) holding one agent slot, with
    the hold it was granted."""
    other = wired_app(rig.w.fakes, governed=True)
    answer = other.ports.workflow.slots.claim("agent", None)
    assert answer.hold is not None
    return other, answer.hold


def agents_running(app: App) -> int:
    """The agent slots running as a claim through `app` counts them under an agent limit of 1: the withheld claim's
    count, or 0 when the claim is granted, whose slot is given back at once."""
    answer = app.ports.workflow.slots.claim("agent", None)
    if answer.hold is not None:
        app.ports.workflow.slots.release(answer.hold)
        return 0
    return answer.running


def asked() -> StopSignal:
    """A stop already asked."""
    stop = StopSignal()
    stop.trigger(STORY)
    return stop


@pytest.mark.parametrize("stop", [pytest.param(None, id="no stop"), pytest.param(asked(), id="a stop already asked")])
def test_a_launch_holds_an_agent_slot_and_gives_it_back(stack, stop):
    during: list[int] = []
    rig = a_wired_rig(stack, (Acts(lambda: during.append(agents_running(probe)), Garbles(VALID)),),
                      governed=fixed(1, 1), stop=stop)
    probe = wired_app(rig.w.fakes, governed=True)

    result = rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    assert (result, during, agents_running(probe), rig.w.fakes.sleeper.sleeps, phases_in(rig)) == (
        PRODUCED, [1], 0, [], [("explore", S), ("explore", "done")])


def test_a_withheld_launch_waits_and_the_phase_says_so(stack):
    slept_at_launch: list[int] = []
    rig = a_wired_rig(stack, (Acts(lambda: slept_at_launch.append(len(rig.w.fakes.sleeper.sleeps)), Garbles(VALID)),),
                      governed=adaptive())
    other, hold = busy_agent(rig)

    result = rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    other.ports.workflow.slots.release(hold)
    assert phase_records_in(rig) == [
        PhaseRecord("explore", "agent", "started", NOW, None, None),
        PhaseRecord("explore", "agent", "started", NOW, None, SLOT_WITHHELD),
        PhaseRecord("explore", "agent", "started", NOW, None, None),
        PhaseRecord("explore", "agent", "done", NOW, NOW + timedelta(seconds=45), None),
    ]
    assert (result, rig.w.fakes.sleeper.sleeps, slept_at_launch, attempts_in(rig)) == (
        PRODUCED, [5.0] * 9, [9], [(1, S), (1, OK)])


def test_a_stop_during_the_slot_wait_parks_the_phase(stack):
    rig = a_wired_rig(stack, governed=fixed(1, 1), stop=asked())
    other, hold = busy_agent(rig)

    with pytest.raises(LimitWaitInterrupted) as caught:
        rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    other.ports.workflow.slots.release(hold)
    assert (type(caught.value), caught.value.phase, launches_in(rig), rig.w.fakes.sleeper.sleeps) == (
        SlotWaitInterrupted, "explore", 0, [])
    assert ([(record.status, record.detail) for record in phase_records_in(rig)], attempts_in(rig)) == (
        [(S, None), (S, SLOT_WITHHELD), (S, SLOT_INTERRUPTED_DETAIL)], [(1, S)])


def test_a_usage_limit_wait_holds_no_slot(stack):
    rig = a_wired_rig(stack, (limited(SESSION_LINE), Garbles(VALID)), settings=replace(WAITING, agents_max=1),
                      governed=fixed(1, 1))

    result = rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    assert (result, launches_in(rig), agents_running(wired_app(rig.w.fakes, governed=True))) == (PRODUCED, 2, 0)
    assert phase_records_in(rig) == [
        PhaseRecord("explore", "agent", "started", NOW, None, None),
        PhaseRecord("explore", "agent", "started", NOW, None, waiting_detail(UNTIL, "session")),
        PhaseRecord("explore", "agent", "started", NOW, None, None),
        PhaseRecord("explore", "agent", "done", NOW, UNTIL, None),
    ]


def test_a_failed_launch_gives_the_slot_back(stack):
    rig = a_wired_rig(stack, (cannot_start(OSError("the run directory went away")),), settings=ONE_AGENT,
                      governed=fixed(1, 1))

    with pytest.raises(LaunchFailed):
        rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    assert (phases_in(rig), last_detail_in(rig), agents_running(wired_app(rig.w.fakes, governed=True))) == (
        [("explore", S), ("explore", "failed")], "LaunchFailed: OSError: the run directory went away", 0)


@pytest.mark.parametrize("plays", [
    pytest.param((Garbles(INVALID), Garbles(VALID)), id="a schema retry"),
    pytest.param((EXITS_3, Garbles(VALID)), id="the free redispatch of a harness error"),
])
def test_each_attempt_claims_its_own_slot(stack, plays):
    rig = a_wired_rig(stack, plays, settings=ONE_AGENT, governed=fixed(1, 1))

    result = rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    assert (result, launches_in(rig), rig.w.fakes.sleeper.sleeps, [r.detail for r in phase_records_in(rig)]) == (
        PRODUCED, 2, [], [None, None])


def test_a_call_cancelled_during_the_slot_wait_holds_nothing(stack):
    rig = a_wired_rig(stack, governed=fixed(1, 1), cancelled=lambda: bool(attempts_in(rig)))
    other, hold = busy_agent(rig)

    with pytest.raises(WalkCancelled):
        rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    other.ports.workflow.slots.release(hold)
    assert (phases_in(rig), attempts_in(rig), launches_in(rig), rig.w.fakes.sleeper.sleeps, agents_running(other)) == (
        [("explore", S)], [(1, S)], 0, [], 0)


def test_a_claim_the_governor_cannot_decide_fails_the_phase(stack):
    rig = a_wired_rig(stack, governed=BROKEN)

    with pytest.raises(SlotsRefused) as caught:
        rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    assert (phases_in(rig), attempts_in(rig), launches_in(rig), last_detail_in(rig)) == (
        [("explore", S), ("explore", "failed")], [(1, S)], 0, f"SlotsRefused: {caught.value}")
    assert "gates_max" in str(caught.value)


def test_the_runner_s_agent_ceiling_withholds_a_launch_the_machine_would_grant(stack):
    rig = a_wired_rig(stack, settings=ONE_AGENT, governed=fixed(4, 1), stop=asked())
    slots = rig.w.app.ports.workflow.slots
    answer = slots.claim("agent", None)
    assert answer.hold is not None

    with pytest.raises(SlotWaitInterrupted):
        rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    slots.release(answer.hold)
    assert (launches_in(rig), [record.detail for record in phase_records_in(rig)]) == (
        0, [None, "waiting for a agent slot: 1 running, limit 4 (project ceiling)", SLOT_INTERRUPTED_DETAIL])


USAGE = ResourceUse(120.0, 800_000, 600.0)
AGENT_COST = {"class": "agent", "wall_seconds": 600.0, "cpu_seconds": 120.0, "peak_rss_kb": 800_000}


def measured_end(n: int, usage: ResourceUse | None, *, timed_out: bool = False) -> Ends:
    """Attempt `n` of `explore` ends after 600 seconds as exit 0, or timed out with no exit code, having used `usage`."""
    return Ends(Outcome(["claude"], None if timed_out else 0, timed_out, 600.0, attempt_at(n) / STDOUT_NAME, usage))


def measured(n: int, usage: ResourceUse | None, text: str = VALID) -> Acts:
    """Attempt `n` of `explore` writes `text` as its result, then ends as `measured_end(n, usage)`."""

    def write() -> None:
        result_at(n).write_text(text, encoding="utf-8")

    return Acts(write, measured_end(n, usage))


def costs_in(rig: WiredRig) -> list[tuple[str, int, dict[str, object]]]:
    return [(row.phase, row.attempt, row.payload) for row in _events(rig, "step_cost")]


@pytest.mark.parametrize("play, status", [
    pytest.param(measured(1, USAGE), "returned", id="an ok attempt"),
    pytest.param(measured_end(1, USAGE, timed_out=True), HE, id="a timed-out attempt"),
])
def test_an_attempt_with_a_usage_records_its_cost(stack, play, status):
    rig = a_wired_rig(stack, (play,), settings=LONG_SETTINGS)

    outcome = ran_in(rig, explore(passing, retry=None))

    assert (outcome[0], costs_in(rig)) == (status, [("explore", 1, AGENT_COST)])


def test_an_attempt_with_no_usage_records_none(stack):
    rig = a_wired_rig(stack, settings=LONG_SETTINGS)

    result = rig.agent.run(explore(passing, retry=None), CONTEXT_AT, RENDERED)

    assert (result, costs_in(rig)) == (PRODUCED, [])


def test_each_retried_attempt_records_its_own_cost(stack):
    second = ResourceUse(30.0, 400_000, 600.0)
    rig = a_wired_rig(stack, (measured(1, USAGE, INVALID), measured(2, second)), settings=LONG_SETTINGS)

    result = rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    assert (result, attempts_in(rig), costs_in(rig)) == (
        PRODUCED, [(1, S), (1, SI), (2, S), (2, OK)],
        [("explore", 1, AGENT_COST),
         ("explore", 2, {"class": "agent", "wall_seconds": 600.0, "cpu_seconds": 30.0, "peak_rss_kb": 400_000})])


NOTE = "notes/e2.md"
NOTE_AT = WT / NOTE
NOTE_TEXT = "findings\n"
OUTSIDE = SANDBOX / "outside"
LINKED_WT = SANDBOX / "linked-worktree"
DECLARED = {**CONTEXT_AT, "card_details": {"description": f"Output: note {NOTE}"}}
PRESENT = {"path": str(NOTE_AT), "size": len(NOTE_TEXT), "tracked": False}
ABSENT = {"path": str(NOTE_AT), "size": None, "tracked": None}


def asks_tracked(worktree: Path) -> tuple[str, ...]:
    return ("-C", str(worktree), "ls-files", "--error-unmatch", "--", NOTE)


def untracked(worktree: Path) -> GitError:
    return GitError(f"error: pathspec '{NOTE}' did not match", argv=list(asks_tracked(worktree)), exit_code=1)


UNTRACKED = {asks_tracked(WT): untracked(WT), asks_tracked(LINKED_WT): untracked(LINKED_WT)}


def sees(note_file: object = "unbound") -> dict[str, str]:
    return {"warn": f"note_file={note_file!r}"}


def review_phase() -> AgentPhase:
    return explore(sees, name="review", role="reviewer", result=None, retry=None)


def saw(value: object, phase: str = "review") -> str:
    return f"phase {phase!r} gate 'sees' warned: note_file={value!r}"


def write(path: Path, text: str = NOTE_TEXT) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def a_note() -> None:
    write(NOTE_AT)


def an_empty_note() -> None:
    write(NOTE_AT, "")


def no_note() -> None:
    WT.mkdir(parents=True)


def a_folder_at_the_note() -> None:
    NOTE_AT.mkdir(parents=True)


def a_link_inside() -> None:
    write(WT / "real.md")
    NOTE_AT.parent.mkdir(parents=True)
    NOTE_AT.symlink_to(WT / "real.md")


def a_link_out() -> None:
    write(OUTSIDE / "e2.md")
    NOTE_AT.parent.mkdir(parents=True)
    NOTE_AT.symlink_to(OUTSIDE / "e2.md")


def a_linked_folder_out() -> None:
    write(OUTSIDE / "e2.md")
    WT.mkdir(parents=True)
    (WT / "notes").symlink_to(OUTSIDE)


def a_linked_worktree() -> None:
    write(NOTE_AT)
    LINKED_WT.symlink_to(WT)


@pytest.mark.parametrize("arrange, phase, context, then", [
    pytest.param(a_note, review_phase(), DECLARED, saw(PRESENT), id="present"),
    pytest.param(an_empty_note, review_phase(), DECLARED, saw({"path": str(NOTE_AT), "size": 0, "tracked": None}),
                 id="empty"),
    pytest.param(no_note, review_phase(), DECLARED, saw(ABSENT), id="missing"),
    pytest.param(a_folder_at_the_note, review_phase(), DECLARED, saw(ABSENT), id="a_folder"),
    pytest.param(a_link_inside, review_phase(), DECLARED, saw(PRESENT), id="link_inside"),
    pytest.param(a_link_out, review_phase(), DECLARED, saw(ABSENT), id="link_out_of_the_worktree"),
    pytest.param(a_linked_folder_out, review_phase(), DECLARED, saw(ABSENT), id="under_a_linked_folder_out"),
    pytest.param(a_linked_worktree, review_phase(), {**DECLARED, "worktree": LINKED_WT},
                 saw({"path": str(LINKED_WT / NOTE), "size": len(NOTE_TEXT), "tracked": False}), id="a_linked_worktree"),
    pytest.param(no_note, review_phase(), {**DECLARED, "note_file": {"path": "elsewhere", "size": 99}}, saw(ABSENT),
                 id="the_read_wins_over_the_context"),
    pytest.param(a_note, review_phase(), CONTEXT_AT, saw("unbound"), id="plain_card"),
    pytest.param(a_note, explore(sees, result=None, retry=None), DECLARED, saw("unbound", "explore"),
                 id="not_the_review_phase"),
])
def test_the_review_gates_get_the_note_read_in_the_worktree(stack, arrange, phase, context, then):
    rig = a_wired_rig(stack, (EXITS_0,), git=UNTRACKED)
    arrange()

    rig.agent.run(phase, context, RENDERED)

    assert rig.agent.warnings == [then]


@pytest.mark.parametrize("answer, tracked", [
    pytest.param("", True, id="tracked"),
    pytest.param(GitError("fatal: not a git repository", argv=list(asks_tracked(WT)), exit_code=128), None,
                 id="git_could_not_tell"),
])
def test_the_note_file_says_whether_git_tracks_the_note(stack, answer, tracked):
    rig = a_wired_rig(stack, (EXITS_0,), git={asks_tracked(WT): answer})
    a_note()

    rig.agent.run(review_phase(), DECLARED, RENDERED)

    assert (rig.agent.warnings, rig.w.fakes.git.calls) == ([saw({**PRESENT, "tracked": tracked})], [list(asks_tracked(WT))])


def test_an_unreadable_note_reads_as_missing_and_nothing_raises(stack):
    rig = a_wired_rig(stack, (EXITS_0,))
    a_note()
    NOTE_AT.chmod(0)

    rig.agent.run(review_phase(), DECLARED, RENDERED)

    assert rig.agent.warnings == [saw(ABSENT)]


def test_adopting_a_recorded_review_reads_the_note_again(stack):
    rig = a_wired_rig(stack, source=Source(phase="review"), git=UNTRACKED)
    a_note()

    adopted = rig.agent.adopt(review_phase(), DECLARED, source_run=SOURCE_RUN, floor=0)

    assert (adopted, rig.agent.warnings) == (Adopted(None, 1, SOURCE_RUN), [saw(PRESENT), reused(1, "review")])
