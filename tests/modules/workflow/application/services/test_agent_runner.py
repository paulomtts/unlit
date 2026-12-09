from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, call

import pytest

from tests.fakes.fake_agent_launcher import FakeAgentLauncher
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_dispatch_files import FakeDispatchFiles
from tests.fakes.fake_recorded_runs import FakeRecordedRuns
from tests.fakes.fake_role_files import FakeRoleFiles
from tests.fakes.fake_sleeper import FakeSleeper
from tests.fakes.fake_stop_check import FakeStopCheck
from unlit.kernel.limits import LimitHit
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
from unlit.modules.workflow.application.ports.phase_journal import PhaseJournal
from unlit.modules.workflow.application.services.agent_runner import AgentRunnerService
from unlit.modules.workflow.application.services.attempt_service import AttemptService
from unlit.modules.workflow.application.services.gate_evaluation import GateEvaluationService
from unlit.modules.workflow.domain.dispatch import (
    LIMIT_POLL,
    STDOUT_NAME,
    Adopted,
    HarnessAssignment,
    HarnessNames,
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
from unlit.modules.workflow.domain.journal import AttemptRecord, PhaseRecord, RecordedPhase, RecordedRun, RecordedSubtask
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
TIMEOUT = ProcessEnd(None, True, 1.25, None)
EXIT_2 = ProcessEnd(2, False, 1.25, None)
EXIT_3 = ProcessEnd(3, False, 1.25, None)
LIMITED = ProcessEnd(1, False, 1.25, LimitHit("session", None, "You've hit your session limit"))
TIMED_OUT = "the harness timed out and was killed after 1.2s"
LAUNCH_FAILED = LaunchFailed("FileNotFoundError", "[Errno 2] No such file or directory: 'claude'")
BUSY = JournalBusy("the journal gave up after 5 attempt(s)")
WORKTREE_REASON = ("cannot dispatch: the context has no worktree to run the harness in (the worktree phase runs before"
                   " any agent phase that writes)")


def attempt_folder(n: int, phase: str = "explore") -> Path:
    return CARD / f"{phase}.{n}"


def result_path(n: int, phase: str = "explore") -> Path:
    return attempt_folder(n, phase) / "result.json"


def no_file(n: int, phase: str = "explore") -> str:
    return f"the harness wrote no result file at {result_path(n, phase)}"


def not_json(n: int) -> str:
    return Verdict.of_result_text(result_path(n), NOT_JSON, CriticResult).detail


def redispatched(n: int, detail: str, phase: str = "explore") -> str:
    return f"phase {phase!r}: attempt {n} ended harness_error ({detail}); dispatching once more"


def brief(n: int, role: RoleBundle = EXPLORER) -> str:
    return compose_brief(role, RENDERED, result_path=result_path(n), result_model=CriticResult)


INVALID_DETAIL = Verdict.of_result_text(result_path(1), INVALID, CriticResult).detail
SPEC_WITHOUT_PATH_DETAIL = Verdict.of_result_text(result_path(1, "spec"), SPEC_WITHOUT_PATH, SpecResult).detail
PROMPT_1 = attempt_folder(1) / "prompt.txt"
LOG_1 = attempt_folder(1) / "stdout.log"
DISPATCH_1 = build_dispatch(target=Target("fake", "fake-model"), role=EXPLORER, cwd=WORKTREE, prompt_path=PROMPT_1,
                            attempt_dir=attempt_folder(1), timeout=45.0)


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


def folders_of(launcher: FakeAgentLauncher) -> list[Path]:
    return [dispatch.result_path.parent for dispatch, _mode, _log in launcher.calls]


def reads_of(disk: FakeDispatchFiles) -> list[Path]:
    return [path for name, path in disk.calls if name == "read_text"]


S, OK, SI, GF, HE = "started", "ok", "schema_invalid", "gate_failed", "harness_error"


@pytest.mark.parametrize("phase, results, then, attempts, folders, reads", [
    pytest.param(explore(passing), (VALID,), PRODUCED, [(1, S), (1, OK)], [attempt_folder(1)], [result_path(1)],
                 id="a valid result with passing gates is the phase result"),
    pytest.param(spec_phase(result=SpecResult), (SPEC_VALID,), {"path": "docs/superpowers/specs/task-x.md", "note": None},
                 [(1, S), (1, OK)], [attempt_folder(1, "spec")], [result_path(1, "spec")],
                 id="a spec phase returns its json dump"),
    pytest.param(spec_phase(), (None,), None, [(1, S), (1, OK)], [attempt_folder(1, "spec")], [],
                 id="a result-less phase returns None"),
    pytest.param(explore(passing, result=ExploreResult), (EXPLORE_VALID,), EXPLORED, [(1, S), (1, OK)],
                 [attempt_folder(1)], [result_path(1)], id="a result class is used directly"),
    pytest.param(explore(passing, retry=Retry(2, ("schema_invalid",))), (INVALID, VALID), PRODUCED,
                 [(1, S), (1, SI), (2, S), (2, OK)], [attempt_folder(1), attempt_folder(2)],
                 [result_path(1), result_path(2)], id="a schema retry then ok"),
    pytest.param(explore(passing), (NOT_JSON, VALID), PRODUCED, [(1, S), (1, SI), (2, S), (2, OK)],
                 [attempt_folder(1), attempt_folder(2)], [result_path(1), result_path(2)],
                 id="a non-json result is schema invalid and retried"),
])
def test_run_returns(phase, results, then, attempts, folders, reads):
    rig = a_rig(results)

    result = rig.agent.run(phase, CONTEXT, RENDERED)

    assert (result, phases_of(rig.journal), attempts_of(rig.journal), folders_of(rig.launcher), reads_of(rig.disk)) == (
        then, [(phase.name, S), (phase.name, "done")], attempts, folders, reads)


@pytest.mark.parametrize("phase, results, then", [
    pytest.param(explore(passing), (VALID,),
                 [PhaseRecord("explore", "agent", "started", NOW, None, None),
                  PhaseRecord("explore", "agent", "done", NOW, NOW, None)], id="a done phase is started then done"),
    pytest.param(explore(passing, retry=None), (INVALID,),
                 [PhaseRecord("explore", "agent", "started", NOW, None, None),
                  PhaseRecord("explore", "agent", "failed", NOW, NOW, INVALID_DETAIL)],
                 id="a failed phase is started then failed with its detail"),
])
def test_the_phase_records(phase, results, then):
    rig = a_rig(results)

    ran(rig, phase)

    assert rig.journal.record_phase.call_args_list == [call(STORY, CARD_ID, record) for record in then]


@pytest.mark.parametrize("phase, results, ends, then, attempts", [
    pytest.param(explore(passing), (INVALID,), (CLEAN,), (SI, INVALID_DETAIL), [(1, S), (1, SI), (2, S), (2, SI)],
                 id="a persistently invalid result retries to max attempts then fails"),
    pytest.param(spec_phase(result=SpecResult), (SPEC_WITHOUT_PATH,), (CLEAN,), (SI, SPEC_WITHOUT_PATH_DETAIL),
                 [(1, S), (1, SI)], id="a spec result missing path is schema invalid"),
    pytest.param(spec_phase(result=SpecResult), (None,), (CLEAN,), (HE, no_file(2, "spec")),
                 [(1, S), (1, HE), (2, S), (2, HE)], id="a spec attempt with no result file is a harness error"),
    pytest.param(explore(blocked, retry=Retry(2, ("schema_invalid",))), (VALID,), (CLEAN,), (GF, BLOCKED),
                 [(1, S), (1, GF)], id="a gate failure outside retry on is dispatched once"),
    pytest.param(explore(passing, retry=None), (INVALID,), (CLEAN,), (SI, INVALID_DETAIL), [(1, S), (1, SI)],
                 id="a phase with no retry block dispatches exactly once"),
    pytest.param(explore(blocked, retry=Retry(3, ("schema_invalid",))), (VALID,), (CLEAN,), (GF, BLOCKED),
                 [(1, S), (1, GF)], id="a gate failure not in on with attempts left is dispatched once"),
    pytest.param(explore(passing), (VALID,), (EXIT_3,), (HE, "the harness exited 3"), [(1, S), (1, HE), (2, S), (2, HE)],
                 id="a non-zero exit is a harness error"),
    pytest.param(explore(passing), (None,), (TIMEOUT,), (HE, TIMED_OUT), [(1, S), (1, HE)],
                 id="a timeout is a harness error"),
])
def test_run_fails(phase, results, ends, then, attempts):
    rig = a_rig(results, ends)

    outcome = ran(rig, phase)

    assert (outcome, attempts_of(rig.journal), phases_of(rig.journal), last_detail(rig.journal)) == (
        then, attempts, [(phase.name, S), (phase.name, "failed")], then[1])


@pytest.mark.parametrize("phase, results, then", [
    pytest.param(explore(passing, retry=None), (VALID,), ("returned", OK), id="ok"),
    pytest.param(explore(passing, retry=None), (INVALID,), (SI, SI), id="schema_invalid"),
    pytest.param(explore(blocked, retry=None), (VALID,), (GF, GF), id="gate_failed"),
    pytest.param(explore(passing, retry=None), (None,), (HE, HE), id="harness_error"),
])
def test_the_four_outcomes_are_recorded_as_themselves(phase, results, then):
    rig = a_rig(results)

    outcome = ran(rig, phase)

    assert (outcome[0], attempts_of(rig.journal)[-1][1]) == then


def test_the_launcher_gets_the_attempts_dispatch():
    rig = a_rig()

    rig.agent.run(explore(passing), CONTEXT, RENDERED)

    assert rig.launcher.calls == [(DISPATCH_1, "direct", LOG_1)]


@pytest.mark.parametrize("results, ends, then", [
    pytest.param((VALID,), (CLEAN,), (OK, 0, 1.25), id="a clean exit"),
    pytest.param((None,), (TIMEOUT,), (HE, None, 1.25), id="a timeout"),
])
def test_the_terminal_attempt_record(results, ends, then):
    rig = a_rig(results, ends)
    status, exit_code, duration = then

    ran(rig, explore(passing))

    assert rig.journal.record_attempt.call_args_list == [
        call(STORY, CARD_ID, "explore", AttemptRecord(1, DISPATCH_1, S, None, None, PROMPT_1, result_path(1), LOG_1)),
        call(STORY, CARD_ID, "explore",
             AttemptRecord(1, DISPATCH_1, status, exit_code, duration, PROMPT_1, result_path(1), LOG_1)),
    ]


@pytest.mark.parametrize("results, ends", [
    pytest.param((VALID,), (CLEAN,), id="after a clean exit"),
    pytest.param((VALID,), (EXIT_3,), id="after a non-zero exit"),
    pytest.param((None,), (TIMEOUT,), id="after a timeout"),
])
def test_the_runner_never_opens_the_log(results, ends):
    rig = a_rig(results, ends)

    ran(rig, explore(passing))

    assert ([c for c in rig.disk.calls if c[1].name == STDOUT_NAME], LOG_1 in rig.disk.files) == ([], True)


@pytest.mark.parametrize("phase, given, then", [
    pytest.param(explore(passing), {"results": (None, VALID)},
                 (("returned", PRODUCED), [(1, S), (1, HE), (2, S), (2, OK)], [redispatched(1, no_file(1))]),
                 id="a harness error is redispatched once and the second attempt can succeed"),
    pytest.param(explore(passing), {"results": (VALID,)}, (("returned", PRODUCED), [(1, S), (1, OK)], []),
                 id="an ok first attempt dispatches once"),
    pytest.param(explore(passing), {"results": (None, VALID), "folders": {attempt_folder(1), attempt_folder(2)}},
                 (("returned", PRODUCED), [(3, S), (3, HE), (4, S), (4, OK)], [redispatched(3, no_file(3))]),
                 id="the warning names the recorded attempt number"),
    pytest.param(explore(passing), {"results": (None, NOT_JSON, VALID)},
                 (("returned", PRODUCED), [(1, S), (1, HE), (2, S), (2, SI), (3, S), (3, OK)],
                  [redispatched(1, no_file(1))]),
                 id="a redispatch does not spend the budget"),
    pytest.param(explore(passing), {"results": (None, NOT_JSON)},
                 ((SI, not_json(3)), [(1, S), (1, HE), (2, S), (2, SI), (3, S), (3, SI)], [redispatched(1, no_file(1))]),
                 id="a redispatch plus a spent budget stops at budget plus one"),
    pytest.param(explore(passing, retry=Retry(2, ("schema_invalid",))), {"results": (NOT_JSON, None, VALID)},
                 (("returned", PRODUCED), [(1, S), (1, SI), (2, S), (2, HE), (3, S), (3, OK)],
                  [redispatched(2, no_file(2))]),
                 id="a harness error after a schema retry is still redispatched"),
    pytest.param(explore(passing, retry=Retry(2, ("schema_invalid",))), {"results": (NOT_JSON, None)},
                 ((HE, no_file(3)), [(1, S), (1, SI), (2, S), (2, HE), (3, S), (3, HE)], [redispatched(2, no_file(2))]),
                 id="a second harness error after a schema retry fails the phase"),
    pytest.param(explore(passing), {"results": (None,)},
                 ((HE, no_file(2)), [(1, S), (1, HE), (2, S), (2, HE)], [redispatched(1, no_file(1))]),
                 id="two harness errors fail the phase"),
    pytest.param(explore(passing, retry=None), {"results": (None, VALID)},
                 (("returned", PRODUCED), [(1, S), (1, HE), (2, S), (2, OK)], [redispatched(1, no_file(1))]),
                 id="a phase with no retry block still gets the redispatch"),
    pytest.param(explore(passing), {"results": (VALID,), "ends": (EXIT_3, CLEAN)},
                 (("returned", PRODUCED), [(1, S), (1, HE), (2, S), (2, OK)],
                  [redispatched(1, "the harness exited 3")]),
                 id="a non-zero exit is redispatched"),
    pytest.param(spec_phase(), {"results": (None,), "ends": (EXIT_2, CLEAN)},
                 (("returned", None), [(1, S), (1, HE), (2, S), (2, OK)],
                  [redispatched(1, "the harness exited 2", "spec")]),
                 id="a result-less phase redispatches a bad exit"),
    pytest.param(explore(raising), {"results": (None, VALID)},
                 ((GF, RAISED), [(1, S), (1, HE), (2, S), (2, GF)], [redispatched(1, no_file(1))]),
                 id="a broken gate on the redispatch fails at once"),
    pytest.param(explore(passing), {"results": (None,), "ends": (TIMEOUT,)}, ((HE, TIMED_OUT), [(1, S), (1, HE)], []),
                 id="a timeout is never redispatched"),
    pytest.param(explore(passing), {"results": (None,), "ends": (LIMITED,)},
                 ((HE, "usage limit hit (session, reset time unknown): You've hit your session limit; waiting is disabled"
                       " (--max-limit-wait 0)"), [(1, S), (1, HE)], []),
                 id="a usage-limit hit is never redispatched"),
])
def test_the_redispatch(phase, given, then):
    rig = a_rig(**given)

    outcome = ran(rig, phase)

    assert (outcome, attempts_of(rig.journal), rig.agent.warnings) == then


def test_the_redispatch_brief_carries_no_feedback():
    rig = a_rig((None, VALID))

    rig.agent.run(explore(passing), CONTEXT, RENDERED)
    first, second = rig.launcher.prompts

    assert (FEEDBACK_HEADING in second, second) == (
        False, first.replace(str(attempt_folder(1)), str(attempt_folder(2))))


def test_each_call_gets_its_own_redispatch():
    rig = a_rig((None, VALID, None, VALID))

    first = rig.agent.run(explore(passing), CONTEXT, RENDERED)
    second = rig.agent.run(explore(passing, name="spec"), CONTEXT, RENDERED)

    assert (first, second, rig.agent.warnings) == (
        PRODUCED, PRODUCED, [redispatched(1, no_file(1)), redispatched(1, no_file(1, "spec"), "spec")])


@pytest.mark.parametrize("phases, results, ends, run_default, then", [
    pytest.param((explore(passing), explore(passing, name="spec")), (VALID,), (CLEAN,), 600.0,
                 ([("returned", PRODUCED), ("returned", PRODUCED)],
                  [("explore", 1, S, 120.0), ("explore", 1, OK, 120.0), ("spec", 1, S, 600.0), ("spec", 1, OK, 600.0)],
                  [120.0, 600.0]),
                 id="each attempt records the timeout resolved for its phase"),
    pytest.param((explore(passing),), (VALID,), (EXIT_3, CLEAN), 45.0,
                 ([("returned", PRODUCED)],
                  [("explore", 1, S, 120.0), ("explore", 1, HE, 120.0), ("explore", 2, S, 120.0), ("explore", 2, OK, 120.0)],
                  [120.0, 120.0]),
                 id="a redispatch keeps the phase timeout"),
    pytest.param((explore(passing),), (None,), (TIMEOUT,), 45.0,
                 ([(HE, TIMED_OUT)], [("explore", 1, S, 120.0), ("explore", 1, HE, 120.0)], [120.0]),
                 id="a timed-out attempt under an override is dispatched once with it"),
])
def test_timeouts(phases, results, ends, run_default, then):
    rig = a_rig(results, ends, settings=replace(SETTINGS, harness_timeouts={"explore": 120.0}, harness_timeout=run_default))

    outcomes = [ran(rig, phase) for phase in phases]

    recorded = [(c.args[2], c.args[3].n, c.args[3].status, c.args[3].dispatch.timeout)
                for c in rig.journal.record_attempt.call_args_list]
    assert (outcomes, recorded, [dispatch.timeout for dispatch, _mode, _log in rig.launcher.calls]) == then


@pytest.mark.parametrize("phase, results, then", [
    pytest.param(explore(placeholder_summary), (TODO, VALID),
                 (("returned", PRODUCED), [(1, S), (1, GF), (2, S), (2, OK)], [], None),
                 id="a retryable gate failure is retried"),
    pytest.param(explore(raising, retry=Retry(3, RETRY.on)), (VALID,), ((GF, RAISED), [(1, S), (1, GF)], [], RAISED),
                 id="a raising gate stops after one dispatch"),
    pytest.param(explore(chatty, retry=Retry(3, RETRY.on)), (VALID,),
                 ((GF, returned("chatty", "str")), [(1, S), (1, GF)], [], returned("chatty", "str")),
                 id="a str gate stops after one dispatch"),
    pytest.param(explore(empty_list, retry=Retry(3, RETRY.on)), (VALID,),
                 ((GF, returned("empty_list", "list")), [(1, S), (1, GF)], [], returned("empty_list", "list")),
                 id="an empty-list gate stops after one dispatch"),
    pytest.param(explore(warning), (VALID,), (("returned", PRODUCED), [(1, S), (1, OK)], [WARNED], None),
                 id="a warning gate passes and warns once"),
    pytest.param(explore(warning, blocked, retry=None), (VALID,), ((GF, BLOCKED), [(1, S), (1, GF)], [WARNED], BLOCKED),
                 id="a warning before a failing gate is kept once"),
    pytest.param(explore(blocked_with_detail), (VALID,),
                 ((GF, BLOCKED_DETAIL), [(1, S), (1, GF), (2, S), (2, GF)], [], BLOCKED_DETAIL),
                 id="a failing gate records the rendered message as the phase detail"),
    pytest.param(spec_phase(expects_nothing), (None,), (("returned", None), [(1, S), (1, OK)], [], None),
                 id="a result-less phase runs its gates against None"),
])
def test_gates_through_the_runner(phase, results, then):
    rig = a_rig(results)

    outcome = ran(rig, phase)

    assert (outcome, attempts_of(rig.journal), rig.agent.warnings, last_detail(rig.journal)) == then


def test_a_retryable_gate_failure_feeds_its_message_back():
    rig = a_rig((TODO, VALID))

    rig.agent.run(explore(placeholder_summary), CONTEXT, RENDERED)

    assert rig.launcher.prompts[1] == append_feedback(brief(2), (PLACEHOLDER,))


def test_a_gate_failure_keeps_the_dispatchs_own_result():
    rig = a_rig()

    with pytest.raises(AgentPhaseFailed) as caught:
        rig.agent.run(explore(blocked, retry=None), CONTEXT, RENDERED)

    assert (caught.value.outcome, caught.value.result) == (GF, PRODUCED)


def test_an_unbindable_gate_propagates_and_fails_the_phase():
    rig = a_rig()

    with pytest.raises(EngineError) as caught:
        rig.agent.run(explore(output_gate), CONTEXT, RENDERED)

    assert ((caught.value.phase, caught.value.function, caught.value.parameter), len(rig.launcher.calls),
            attempts_of(rig.journal), phases_of(rig.journal), last_detail(rig.journal)) == (
        ("explore", "output_gate", "provided_verification"), 1, [(1, S)], [("explore", S), ("explore", "failed")],
        "EngineError: phase 'explore', function 'output_gate', parameter 'provided_verification': no value for a"
        " required parameter (available: card, explore, repo_dir, result, worktree)")


def test_a_control_flow_signal_from_a_gate_propagates_unrecorded():
    rig = a_rig()

    with pytest.raises(ControlSignal):
        rig.agent.run(explore(signalling), CONTEXT, RENDERED)

    assert (len(rig.launcher.calls), phases_of(rig.journal)) == (1, [("explore", S)])


@pytest.mark.parametrize("given, raised, then", [
    pytest.param({"ends": (LAUNCH_FAILED,)}, LaunchFailed,
                 (1, [(1, S)], "LaunchFailed: FileNotFoundError: [Errno 2] No such file or directory: 'claude'"),
                 id="a launcher raising LaunchFailed"),
    pytest.param({"ends": (OSError("the run directory went away"),)}, OSError,
                 (1, [(1, S)], "OSError: the run directory went away"), id="a launcher raising OSError"),
    pytest.param({"files": {PROMPT_1: OSError(28, "No space left on device")}}, EngineError,
                 (0, [], f"EngineError: phase 'explore': cannot write the prompt to {PROMPT_1}: OSError: [Errno 28] No"
                         " space left on device"),
                 id="a prompt that cannot be written"),
    pytest.param({"files": {attempt_folder(1): PermissionError(13, "Permission denied")}}, EngineError,
                 (0, [], f"EngineError: phase 'explore': cannot make the attempt folder {attempt_folder(1)}:"
                         " PermissionError: [Errno 13] Permission denied"),
                 id="an attempt folder that cannot be made"),
    pytest.param({"attempt_error": RuntimeError("the projection is on fire")}, RuntimeError,
                 (0, [(1, S)], "RuntimeError: the projection is on fire"), id="a failing record_attempt"),
])
def test_run_raises(given, raised, then):
    rig = a_rig(**given)

    with pytest.raises(raised):
        rig.agent.run(explore(passing), CONTEXT, RENDERED)

    assert (len(rig.launcher.calls), attempts_of(rig.journal), last_detail(rig.journal)) == then
    assert (phases_of(rig.journal), rig.agent.warnings) == ([("explore", S), ("explore", "failed")], [])


@pytest.mark.parametrize("context, settings, reason", [
    pytest.param({"card": CARD_ID}, SETTINGS, WORKTREE_REASON, id="no worktree"),
    pytest.param({"card": CARD_ID, "worktree": None}, SETTINGS, WORKTREE_REASON, id="a worktree of None"),
    pytest.param(CONTEXT, replace(SETTINGS, harness_map={"explorer": HarnessAssignment(harness="codex", model="o")}),
                 "role 'explorer' is routed to harness 'codex', which has no adapter (adapters: fake)",
                 id="an unknown harness from the map"),
])
def test_run_refuses_before_recording(context, settings, reason):
    rig = a_rig(settings=settings)

    with pytest.raises(EngineError) as caught:
        rig.agent.run(explore(passing), context, RENDERED)

    assert (caught.value.phase, caught.value.reason, rig.journal.mock_calls, rig.launcher.calls, rig.disk.calls) == (
        "explore", reason, [], [], [])


def test_a_role_that_does_not_load_records_nothing():
    rig = a_rig(role=BROKEN_ROLE)

    with pytest.raises(RoleBundleError) as caught:
        rig.agent.run(explore(passing), CONTEXT, RENDERED)

    assert (caught.value is BROKEN_ROLE, rig.journal.mock_calls, rig.launcher.calls) == (True, [], [])


@pytest.mark.parametrize("given, then", [
    pytest.param({"phase_error": busy_on_done}, [S, "done"], id="from record_phase done"),
    pytest.param({"attempt_error": BUSY}, [S], id="from record_attempt"),
])
def test_a_busy_journal_propagates_without_a_failed_record(given, then):
    rig = a_rig(**given)

    with pytest.raises(JournalBusy) as caught:
        rig.agent.run(explore(passing), CONTEXT, RENDERED)

    assert (caught.value is BUSY, [c.args[2].status for c in rig.journal.record_phase.call_args_list]) == (True, then)


@pytest.mark.parametrize("role, phase, results, then", [
    pytest.param(EXPLORER, explore(passing), (VALID,), append_feedback(brief(1), ()),
                 id="the prompt is the whole brief with its result contract"),
    pytest.param(EXPLORER, spec_phase(), (None,), append_feedback(compose_brief(EXPLORER, RENDERED), ()),
                 id="a result-less phase gets no result contract"),
    pytest.param(BARE, explore(passing), (VALID,), append_feedback(brief(1, BARE), ()),
                 id="a role with no methodology still composes"),
])
def test_the_brief(role, phase, results, then):
    rig = a_rig(results, role=role)

    rig.agent.run(phase, CONTEXT, RENDERED)

    assert rig.launcher.prompts == [then]


def test_the_brief_holds_its_parts_in_order():
    rig = a_rig()

    rig.agent.run(explore(passing), CONTEXT, RENDERED)
    prompt = rig.launcher.prompts[0]
    marks = ["Standing instructions for explorer.", f"{METHODOLOGY_HEADING_PREFIX}test-driven-development.md",
             "## the loop", "Red, green, refactor.", "# phase: explore", RESULT_HEADING, str(result_path(1))]

    assert [prompt.index(mark) for mark in marks] == sorted(prompt.index(mark) for mark in marks)


@pytest.mark.parametrize("phase, results, keys", [
    pytest.param(explore(passing), (VALID,), ('"summary"', '"blockers"', '"required"', '"additionalProperties": false'),
                 id="an explore phase's CriticResult"),
    pytest.param(spec_phase(result=SpecResult), (SPEC_VALID,), ('"path"', '"note"', '"additionalProperties": false'),
                 id="a spec phase's SpecResult"),
])
def test_the_result_contract_embeds_the_result_schema(phase, results, keys):
    rig = a_rig(results)

    rig.agent.run(phase, CONTEXT, RENDERED)
    contract = rig.launcher.prompts[0].split(RESULT_HEADING, 1)[1]

    assert [key for key in keys if key not in contract] == []


def test_the_recorded_prompt_path_is_the_launchers():
    rig = a_rig()

    rig.agent.run(explore(passing), CONTEXT, RENDERED)
    recorded = rig.journal.record_attempt.call_args_list[-1].args[3].prompt_path
    pointed = rig.launcher.calls[0][0].prompt_path

    assert (recorded, pointed, rig.disk.files[pointed].decode("utf-8")) == (PROMPT_1, PROMPT_1, rig.launcher.prompts[0])


@pytest.mark.parametrize("phase, results, index, then", [
    pytest.param(explore(passing), (INVALID,), 0, append_feedback(brief(1), ()),
                 id="the first prompt carries no feedback and its own result path"),
    pytest.param(explore(passing), (INVALID,), 1, append_feedback(brief(2), (INVALID_DETAIL,)),
                 id="a retry carries the feedback after exactly one contract"),
    pytest.param(explore(passing, retry=Retry(3, RETRY.on)), (NOT_JSON, INVALID), 2,
                 append_feedback(brief(3), (not_json(1), INVALID_DETAIL)),
                 id="a third attempt carries both blocks oldest first with one contract"),
    pytest.param(explore(passing, retry=Retry(2, ("schema_invalid",))), (NOT_JSON, None, VALID), 2,
                 append_feedback(brief(3), (not_json(1),)),
                 id="a redispatch after a schema retry keeps the one feedback block"),
])
def test_feedback_through_the_runner(phase, results, index, then):
    rig = a_rig(results)

    ran(rig, phase)

    assert rig.launcher.prompts[index] == then


def test_the_harness_names_come_from_the_launcher():
    rig = a_rig(names=HarnessNames(frozenset({"fake", "codex"}), "codex"))

    rig.agent.run(explore(passing), CONTEXT, RENDERED)
    dispatch = rig.launcher.calls[0][0]

    assert (dispatch.harness, dispatch.model) == ("codex", "codex-model")


WAITING = replace(SETTINGS, max_limit_wait_hours=8)
SESSION_RESET = NOW + timedelta(hours=1, minutes=30)
LATER_RESET = NOW + timedelta(hours=4)
WEEKLY_RESET = NOW + timedelta(days=2)
PAST_RESET = NOW - timedelta(hours=1)
UNTIL = SESSION_RESET + timedelta(seconds=60)


def limited(kind: str, resets_at: datetime | None) -> ProcessEnd:
    return ProcessEnd(1, False, 1.25, LimitHit(kind, resets_at, f"LIMIT {kind}"))


def test_a_limit_hit_waits_for_the_reset_then_dispatches_again():
    rig = a_rig((VALID,), (limited("session", SESSION_RESET), CLEAN), settings=WAITING)

    result = rig.agent.run(explore(passing), CONTEXT, RENDERED)

    assert (result, len(rig.launcher.calls), rig.clock.now(), max(rig.sleeper.sleeps) <= LIMIT_POLL,
            sum(rig.sleeper.sleeps), attempts_of(rig.journal), rig.agent.warnings) == (
        PRODUCED, 2, UNTIL, True, 5460.0, [(1, S), (1, HE), (2, S), (2, OK)],
        [waited_warning("explore", 1, "session", UNTIL)])


def test_the_limit_wait_is_recorded_on_the_phase():
    rig = a_rig((VALID,), (limited("session", SESSION_RESET), CLEAN), settings=WAITING)

    rig.agent.run(explore(passing), CONTEXT, RENDERED)

    assert rig.journal.record_phase.call_args_list == [call(STORY, CARD_ID, record) for record in [
        PhaseRecord("explore", "agent", "started", NOW, None, None),
        PhaseRecord("explore", "agent", "started", NOW, None, waiting_detail(UNTIL, "session")),
        PhaseRecord("explore", "agent", "started", NOW, None, None),
        PhaseRecord("explore", "agent", "done", NOW, UNTIL, None),
    ]]


@pytest.mark.parametrize("phase, ends, settings, then", [
    pytest.param(explore(passing, retry=None),
                 (limited("session", SESSION_RESET), EXIT_3, limited("session", LATER_RESET), CLEAN), WAITING,
                 (PRODUCED, 4, 14460.0, LATER_RESET + timedelta(seconds=60)),
                 id="a limit hit spends neither the retry budget nor the free redispatch"),
    pytest.param(explore(passing), (limited("session", SESSION_RESET), CLEAN), replace(SETTINGS, max_limit_wait_hours=1.6),
                 (PRODUCED, 2, 5460.0, UNTIL), id="a cap above the wait still waits"),
    pytest.param(explore(passing), (limited("session", None), CLEAN), WAITING,
                 (PRODUCED, 2, 900.0, NOW + timedelta(seconds=900)), id="an unknown reset backs off a fixed time"),
    pytest.param(explore(passing), (limited("session", PAST_RESET), CLEAN), WAITING, (PRODUCED, 2, 0, NOW),
                 id="a reset already past dispatches again without sleeping"),
])
def test_limit_waits(phase, ends, settings, then):
    rig = a_rig((VALID,), ends, settings=settings)

    result = rig.agent.run(phase, CONTEXT, RENDERED)

    assert (result, len(rig.launcher.calls), sum(rig.sleeper.sleeps), rig.clock.now()) == then


@pytest.mark.parametrize("ends, settings, then", [
    pytest.param((limited("weekly", WEEKLY_RESET),), WAITING,
                 (f"usage limit hit (weekly, resets at {WEEKLY_RESET.isoformat()}): LIMIT weekly; that is 48.0h away, over"
                  " --max-limit-wait 8h", 1, 0),
                 id="a reset beyond the cap escalates naming the reset time"),
    pytest.param((limited("weekly", WEEKLY_RESET), CLEAN), replace(WAITING, max_limit_wait_hours=0),
                 (f"usage limit hit (weekly, resets at {WEEKLY_RESET.isoformat()}): LIMIT weekly; waiting is disabled"
                  " (--max-limit-wait 0)", 1, 0),
                 id="a cap of zero never waits"),
    pytest.param((limited("session", SESSION_RESET), CLEAN), SETTINGS,
                 (f"usage limit hit (session, resets at {SESSION_RESET.isoformat()}): LIMIT session; waiting is disabled"
                  " (--max-limit-wait 0)", 1, 0),
                 id="by default a limit hit escalates at once"),
    pytest.param((limited("session", None),), WAITING,
                 ("usage limit hit (session, reset time unknown): LIMIT session; the limit was still hit after 4 waits",
                  5, 3600.0),
                 id="an unknown reset that keeps coming back escalates"),
    pytest.param((limited("session", PAST_RESET),), WAITING,
                 (f"usage limit hit (session, resets at {PAST_RESET.isoformat()}): LIMIT session; the limit was still hit"
                  " after 6 waits", 7, 0),
                 id="a limit hit after six waits escalates"),
])
def test_a_limit_hit_escalates(ends, settings, then):
    rig = a_rig((VALID,), ends, settings=settings)

    with pytest.raises(AgentPhaseFailed) as caught:
        rig.agent.run(explore(passing), CONTEXT, RENDERED)

    detail, launches, slept = then
    last = rig.journal.record_phase.call_args_list[-1].args[2]
    assert (caught.value.outcome, caught.value.detail, caught.value.result, len(rig.launcher.calls),
            sum(rig.sleeper.sleeps), last.status, last.detail) == (HE, detail, None, launches, slept, "failed", detail)


def test_a_harness_without_limit_reporting_keeps_the_ordinary_harness_error_path():
    rig = a_rig((VALID,), (EXIT_3, CLEAN), settings=WAITING)

    result = rig.agent.run(explore(passing), CONTEXT, RENDERED)

    assert (result, rig.agent.warnings, rig.sleeper.sleeps) == (PRODUCED, [redispatched(1, "the harness exited 3")], [])


@pytest.mark.parametrize("answers, then", [
    pytest.param((False, False, False, True), 3, id="a stop during the wait interrupts it without failing the phase"),
    pytest.param((True,), 0, id="a stop already requested interrupts before any sleep"),
])
def test_a_stop_interrupts_the_wait(answers, then):
    rig = a_rig((VALID,), (limited("session", SESSION_RESET), CLEAN), settings=WAITING, stop=FakeStopCheck(answers))

    with pytest.raises(LimitWaitInterrupted) as caught:
        rig.agent.run(explore(passing), CONTEXT, RENDERED)

    last = rig.journal.record_phase.call_args_list[-1].args[2]
    assert (caught.value.phase, len(rig.launcher.calls), len(rig.sleeper.sleeps), (last.status, last.detail),
            [status for _name, status in phases_of(rig.journal) if status == "failed"], attempts_of(rig.journal)) == (
        "explore", 1, then, (S, INTERRUPTED_DETAIL), [], [(1, S), (1, HE)])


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
