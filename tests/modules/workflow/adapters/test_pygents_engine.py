"""Unit: one subtask walked on a real `pygents` agent, over stub step, agent and checkpoint runners."""

import asyncio
import contextlib
import itertools
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

import pytest
from pygents import Agent, AgentRegistry
from pygents.errors import UnregisteredAgentError

from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.adapters.current_run import current_run
from unlit.modules.workflow.adapters.pygents_engine import PygentsEngine
from unlit.modules.workflow.adapters.thread_bridge import ThreadBridge
from unlit.modules.workflow.adapters.workflow_compiler import Compiled, WorkflowCompiler
from unlit.modules.workflow.domain.checkpoint import NextTurn
from unlit.modules.workflow.domain.errors import AgentPhaseFailed, AnswerMissing, EngineError, JournalBusy
from unlit.modules.workflow.domain.phases import AgentPhase, Step, Workflow
from unlit.modules.workflow.domain.prompt import RenderedPrompt
from unlit.modules.workflow.domain.run_state import RunDeps
from unlit.modules.workflow.domain.step_run import StepOutcome
from unlit.modules.workflow.domain.subtask_summary import SubtaskSummary
from unlit.modules.workflow.domain.walk_plan import WalkPlan

NAMES = itertools.count()
HANG_GUARD = 30.0
STORY = "e12a99f9"
DECLARED = timedelta(seconds=2100)
BINDING = {"card": "card-1", "worktree": "/w", "commands": ["uv run pytest -q"]}


class Abort(BaseException):
    """A control-flow signal that is not an `Exception`."""


def noop() -> dict:
    return {}


def a_name() -> str:
    return f"engine-{next(NAMES)}"


def three_steps() -> Workflow:
    return Workflow(a_name(), (Step("a", noop), Step("b", noop), Step("c", noop)))


def step_then_agent() -> Workflow:
    return Workflow(a_name(), (Step("a", noop), AgentPhase("b", "explorer", (), None, timeout=DECLARED), Step("c", noop)))


def agent_first() -> Workflow:
    return Workflow(a_name(), (AgentPhase("a", "explorer", (), None, timeout=DECLARED), Step("b", noop)))


def done(name: str) -> StepOutcome:
    return StepOutcome(ok=True, result={"from": name})


@dataclass
class StubSteps:
    """A step runner. `run` records each phase name and a copy of its table, then answers from `answers` by phase name:
    an exception is raised, a callable is called with the table and its value returned, anything else is returned; a
    phase with no answer gets `done(<phase>)`. `escalate` and `stop` mark the summary as `StepRunnerService` does;
    they and `record_status` each append one entry to `calls`, then raise `fail[<method name>]` when it is set, as a
    journal that gave up on the status write would; `escalate` and `stop` raise it through `record_status`."""

    answers: dict[str, Any] = field(default_factory=dict)
    ran: list[str] = field(default_factory=list)
    tables: list[dict] = field(default_factory=list)
    calls: list[tuple] = field(default_factory=list)
    fail: dict[str, Exception] = field(default_factory=dict)

    def run(self, phase, table):
        self.ran.append(phase.name)
        self.tables.append(dict(table))
        answer = self.answers.get(phase.name, done(phase.name))
        if isinstance(answer, BaseException):
            raise answer
        if callable(answer):
            return answer(table)
        return answer

    def record_status(self, status):
        self.calls.append(("record_status", status))
        self.raise_scripted("record_status")

    def escalate(self, summary, phase_name, detail):
        summary.status, summary.failed_phase, summary.detail = "escalated", phase_name, detail
        self.calls.append(("escalate", phase_name, detail))
        self.raise_scripted("escalate")
        return summary

    def stop(self, summary, phase_name):
        summary.status, summary.before_phase, summary.detail = "stopped", phase_name, f"stopped before {phase_name}"
        self.calls.append(("stop", phase_name))
        self.raise_scripted("stop")
        return summary

    def raise_scripted(self, method: str) -> None:
        error = self.fail.get(method)
        if error is not None:
            raise error


@dataclass
class StubRunner:
    """An agent runner: records a copy of each context; answers `answers[phase]`, raising an exception, else
    `{"ok": <phase>}`."""

    answers: dict[str, Any] = field(default_factory=dict)
    contexts: list[dict] = field(default_factory=list)

    def run(self, phase, context, rendered):
        self.contexts.append(dict(context))
        answer = self.answers.get(phase.name, {"ok": phase.name})
        if isinstance(answer, BaseException):
            raise answer
        return answer


@dataclass
class StubCheckpoints:
    """A checkpoint writer: keeps every save as `(reason, state)`, and raises `fail[n]` on its n-th save (from 1), that
    save kept too."""

    saved: list[tuple[str, dict]] = field(default_factory=list)
    fail: dict[int, Exception] = field(default_factory=dict)

    def save(self, deps, state, reason):
        self.saved.append((reason, dict(state)))
        if len(self.saved) in self.fail:
            raise self.fail[len(self.saved)]

    @property
    def reasons(self) -> list[str]:
        return [reason for reason, _ in self.saved]

    def last(self, reason: str) -> dict:
        return [state for saved_reason, state in self.saved if saved_reason == reason][-1]

    def turn_phases(self) -> list[str]:
        return [NextTurn.of(state).phase for reason, state in self.saved if reason == "turn"]


def render(phase, table) -> RenderedPrompt:
    return RenderedPrompt(phase=phase.name, text=f"# phase: {phase.name}", sections=())


def render_from_table(phase, table) -> RenderedPrompt:
    """`render`, refusing each input of `phase` that is not a key of `table` as the prompt renderer refuses a step's
    answer it is not given."""
    for name in phase.inputs:
        if name not in table:
            raise AnswerMissing(f"{name!r} is not an input this engine knows how to resolve", phase=phase.name,
                                parameter=name)
    return render(phase, table)


def stopping(stop: StopSignal, story: str = STORY) -> Callable[[dict], StepOutcome]:
    """A step answer that triggers `stop` for `story`, then succeeds."""

    def answer(table: dict) -> StepOutcome:
        stop.trigger(story)
        return done("stopped")

    return answer


def saved_turn(state: dict) -> dict:
    return state.get("current_turn") or state["queue"][0]


@dataclass
class Scene:
    plan: WalkPlan
    steps: StubSteps
    runner: StubRunner | None
    checkpoints: StubCheckpoints


def a_scene(workflow: Workflow, **given: Any) -> Scene:
    """A plan to walk `workflow` with fresh stubs, seeded with `BINDING`. `given` may name `steps`, `runner` (`None`
    leaves the run with no agent runner), `render`, `checkpoints`, `stop`, `turn_allowance`, `agent_name`, `saved_agent`,
    `stale_name` and `launcher_timeout`."""
    steps = given.get("steps", StubSteps())
    runner = given.get("runner", StubRunner())
    checkpoints = given.get("checkpoints", StubCheckpoints())
    deps = RunDeps(workflow, None, STORY, None, runner, lambda: None, stop=given.get("stop"), checkpoints=checkpoints,
                   steps=steps, render=given.get("render", render), turn_allowance=given.get("turn_allowance", 0.0))
    plan = WalkPlan(deps, BINDING, given.get("agent_name", f"run-1:card-{next(NAMES)}"), given.get("saved_agent"),
                    given.get("stale_name"), given.get("launcher_timeout"))
    return Scene(plan, steps, runner, checkpoints)


def walk(scene: Scene) -> SubtaskSummary:
    return PygentsEngine().walk(scene.plan)


def is_free(name: str) -> bool:
    try:
        AgentRegistry.get(name)
    except UnregisteredAgentError:
        return True
    return False


def register(name: str, workflow: Workflow) -> Agent:
    compiled = WorkflowCompiler.compile_workflow(workflow)
    return Agent(name, "registered by the test", [compiled.agent_phase, compiled.step_phase])


def test_a_clean_walk_ends_done_with_every_result():
    scene = a_scene(step_then_agent())

    summary = walk(scene)

    assert summary == SubtaskSummary(status="done", results={"a": {"from": "a"}, "b": {"ok": "b"}, "c": {"from": "c"}})
    assert (scene.steps.ran, len(scene.runner.contexts)) == (["a", "c"], 1)
    assert scene.steps.calls == [("record_status", "done")]
    assert (scene.checkpoints.reasons, scene.checkpoints.turn_phases()) == (["turn", "turn", "turn", "done"], ["a", "b", "c"])


def test_the_seed_is_the_binding_and_the_first_turn_carries_the_allowance():
    scene = a_scene(agent_first(), turn_allowance=100.0)

    walk(scene)

    reason, state = scene.checkpoints.saved[0]
    assert (reason, saved_turn(state)["timeout"]) == ("turn", 2200.0)
    assert BINDING.items() <= scene.runner.contexts[0].items()
    assert BINDING.items() <= scene.steps.tables[0].items()


def test_the_run_compilation_is_set_on_deps():
    def a_minute(name: str) -> float:
        return 60.0

    scene = a_scene(agent_first(), launcher_timeout=a_minute)

    walk(scene)

    compiled = scene.plan.deps.compiled
    assert isinstance(compiled, Compiled)
    assert (compiled.workflow, compiled.launcher_timeout) == (scene.plan.deps.workflow, a_minute)
    assert current_run.get(None) is None


def test_a_failed_step_escalates_keeping_earlier_results_and_warnings():
    steps = StubSteps(answers={"a": StepOutcome(ok=True, result={"from": "a"}, warnings=["w1"]),
                               "b": StepOutcome(ok=False, detail="red")})
    scene = a_scene(three_steps(), steps=steps)

    summary = walk(scene)

    assert summary == SubtaskSummary(status="escalated", results={"a": {"from": "a"}}, warnings=["w1"],
                                     failed_phase="b", detail="red")
    assert (scene.steps.ran, scene.steps.calls) == (["a", "b"], [("escalate", "b", "red")])
    assert scene.checkpoints.reasons == ["turn", "turn", "escalated"]


def test_an_agent_failures_own_result_reaches_summary_results():
    failure = AgentPhaseFailed("b", outcome="gate_failed", detail="blocked", result={"why": "blocked"})
    scene = a_scene(step_then_agent(), runner=StubRunner(answers={"b": failure}))

    summary = walk(scene)

    assert (summary.status, summary.failed_phase, summary.detail) == ("escalated", "b", "blocked")
    assert summary.results == {"a": {"from": "a"}, "b": {"why": "blocked"}}
    assert scene.steps.ran == ["a"]


def test_an_error_outside_any_phase_escalates_at_question_mark():
    scene = a_scene(three_steps(), checkpoints=StubCheckpoints(fail={1: RuntimeError("x")}))

    summary = walk(scene)

    assert (summary.status, summary.failed_phase, summary.detail) == ("escalated", "?", "RuntimeError: x")
    assert (scene.steps.ran, scene.steps.calls) == ([], [("escalate", "?", "RuntimeError: x")])
    assert scene.checkpoints.reasons == ["turn", "escalated"]


def test_an_error_after_a_phase_ran_escalates_at_the_running_phase():
    scene = a_scene(three_steps(), checkpoints=StubCheckpoints(fail={2: RuntimeError("x")}))

    summary = walk(scene)

    assert (summary.status, summary.failed_phase, summary.detail) == ("escalated", "a", "RuntimeError: x")
    assert (summary.results, scene.steps.ran) == ({"a": {"from": "a"}}, ["a"])
    assert scene.checkpoints.reasons == ["turn", "turn", "escalated"]


def test_reading_the_answer_of_a_step_that_left_none_escalates_with_a_checkpoint():
    reads_lint = Workflow(a_name(), (Step("lint", noop, best_effort=True),
                                     AgentPhase("b", "explorer", ("lint",), None, timeout=DECLARED)))
    steps = StubSteps(answers={"lint": StepOutcome(ok=False, detail="red")})
    scene = a_scene(reads_lint, steps=steps, render=render_from_table)

    summary = walk(scene)

    assert (summary.status, summary.failed_phase) == ("escalated", "b")
    assert "'lint' is not an input this engine knows how to resolve" in summary.detail
    assert (scene.runner.contexts, scene.steps.calls) == ([], [("escalate", "b", summary.detail)])
    assert (scene.checkpoints.reasons, scene.checkpoints.turn_phases()) == (["turn", "turn", "escalated"], ["lint", "b"])


def test_a_repair_fix_reading_a_step_the_repair_walk_never_ran_escalates_with_a_checkpoint():
    repair = Workflow(a_name(), (AgentPhase("fix", "fixer", ("card", "lint"), None, timeout=DECLARED),
                                 Step("recheck", noop)))
    scene = a_scene(repair, render=render_from_table)

    summary = walk(scene)

    assert (summary.status, summary.failed_phase, scene.runner.contexts) == ("escalated", "fix", [])
    assert "parameter 'lint'" in summary.detail
    assert (scene.checkpoints.reasons, scene.steps.calls) == (["turn", "escalated"], [("escalate", "fix", summary.detail)])


def test_an_engine_error_propagates_and_writes_no_after_run_row():
    scene = a_scene(step_then_agent(), runner=None)

    with pytest.raises(EngineError, match="no agent runner was injected") as raised:
        walk(scene)

    assert raised.value.phase == "b"
    assert (scene.checkpoints.reasons, scene.steps.calls) == (["turn", "turn"], [])


def test_a_busy_journal_triggers_the_stop_and_propagates():
    stop = StopSignal()
    scene = a_scene(three_steps(), steps=StubSteps(answers={"b": JournalBusy("busy")}), stop=stop)

    with pytest.raises(JournalBusy, match="busy"):
        walk(scene)

    assert (stop.stop_requested(), stop.primary) == (True, STORY)
    assert (scene.checkpoints.reasons, scene.steps.calls) == (["turn", "turn"], [])


def test_a_busy_journal_with_no_stop_propagates():
    scene = a_scene(three_steps(), steps=StubSteps(answers={"b": JournalBusy("busy")}))

    with pytest.raises(JournalBusy, match="busy"):
        walk(scene)

    assert (scene.checkpoints.reasons, scene.steps.calls) == (["turn", "turn"], [])


def test_a_stop_from_inside_a_step_stops_before_the_next_phase():
    stop = StopSignal()
    scene = a_scene(three_steps(), steps=StubSteps(answers={"b": stopping(stop)}), stop=stop)

    summary = walk(scene)

    assert summary == SubtaskSummary(status="stopped", results={"a": {"from": "a"}, "b": {"from": "stopped"}},
                                     detail="stopped before c", before_phase="c")
    assert (scene.steps.ran, scene.steps.calls) == (["a", "b"], [("stop", "c")])
    assert scene.checkpoints.reasons == ["turn", "turn", "parked"]
    assert NextTurn.of(scene.checkpoints.last("parked")).phase == "c"


def test_a_base_exception_propagates_and_writes_nothing_after():
    name = f"run-1:abort-{next(NAMES)}"
    scene = a_scene(three_steps(), steps=StubSteps(answers={"a": Abort()}), agent_name=name)

    with pytest.raises(Abort):
        walk(scene)

    assert (scene.checkpoints.reasons, scene.steps.calls, is_free(name)) == (["turn"], [], True)


def test_a_finished_run_frees_its_agent_name():
    name = f"run-1:done-{next(NAMES)}"

    summary = walk(a_scene(three_steps(), agent_name=name))

    assert (summary.status, is_free(name)) == ("done", True)


def test_an_escalated_run_frees_its_agent_name():
    name = f"run-1:escalated-{next(NAMES)}"
    scene = a_scene(three_steps(), steps=StubSteps(answers={"a": StepOutcome(ok=False, detail="red")}), agent_name=name)

    summary = walk(scene)

    assert (summary.status, is_free(name)) == ("escalated", True)


def test_forget_of_a_name_never_registered_does_not_raise():
    PygentsEngine.forget(f"never-registered-{next(NAMES)}")


def test_forget_frees_a_registered_name():
    name = f"run-1:registered-{next(NAMES)}"
    register(name, three_steps())

    PygentsEngine.forget(name)

    assert is_free(name)


def test_forget_lets_other_errors_through(monkeypatch):
    def broken(name: str) -> None:
        raise RuntimeError("registry broken")

    monkeypatch.setattr(AgentRegistry, "unregister", broken)

    with pytest.raises(RuntimeError, match="registry broken"):
        PygentsEngine.forget("any")


def test_a_saved_agent_continues_where_it_was_saved():
    first = a_scene(three_steps())
    walk(first)
    state = next(state for reason, state in first.checkpoints.saved
                 if reason == "turn" and NextTurn.of(state).phase == "b")
    second = a_scene(first.plan.deps.workflow, saved_agent=state, stale_name=state["name"])

    summary = walk(second)

    assert summary == SubtaskSummary(status="done", results={"a": {"from": "a"}, "b": {"from": "b"}, "c": {"from": "c"}})
    assert second.steps.ran == ["b", "c"]
    assert [item["id"] for item in second.checkpoints.last("done")["context_pool"]["items"]].count("subtask") == 1


def test_a_parked_agent_is_resumed_not_parked_again():
    stop = StopSignal()
    first = a_scene(three_steps(), steps=StubSteps(answers={"b": stopping(stop)}), stop=stop)
    walk(first)
    parked = first.checkpoints.last("parked")
    second = a_scene(first.plan.deps.workflow, saved_agent=parked, stale_name=parked["name"])

    summary = walk(second)

    assert (summary.status, second.steps.ran, second.checkpoints.reasons) == ("done", ["c"], ["turn", "done"])


def test_a_parked_agent_resumed_under_a_fired_stop_parks_again_at_the_same_phase():
    stop = StopSignal()
    first = a_scene(three_steps(), steps=StubSteps(answers={"b": stopping(stop)}), stop=stop)
    walk(first)
    parked = first.checkpoints.last("parked")
    fired = StopSignal()
    fired.trigger(STORY)
    second = a_scene(first.plan.deps.workflow, saved_agent=parked, stale_name=parked["name"], stop=fired)

    summary = walk(second)

    assert (summary.status, summary.before_phase, second.steps.ran) == ("stopped", "c", [])
    assert (second.checkpoints.reasons, second.steps.calls) == (["parked"], [("stop", "c")])


def test_a_saved_agent_with_no_turn_ends_done_at_once():
    first = a_scene(three_steps())
    walk(first)
    finished = first.checkpoints.last("done")
    second = a_scene(first.plan.deps.workflow, saved_agent=finished, stale_name=finished["name"])

    summary = walk(second)

    assert summary == SubtaskSummary(status="done", results={"a": {"from": "a"}, "b": {"from": "b"}, "c": {"from": "c"}})
    assert (second.steps.ran, second.checkpoints.reasons, second.steps.calls) == ([], ["done"], [("record_status", "done")])


def test_a_resumed_agent_keeps_its_saved_name_and_frees_it():
    old = f"run-0:card-{next(NAMES)}"
    first = a_scene(three_steps(), agent_name=old)
    walk(first)
    state = next(state for reason, state in first.checkpoints.saved if reason == "turn")
    second = a_scene(first.plan.deps.workflow, agent_name=f"run-1:card-{next(NAMES)}", saved_agent=state, stale_name=old)

    walk(second)

    assert ({state["name"] for _, state in second.checkpoints.saved}, is_free(old)) == ({old}, True)


def test_a_stale_registration_of_the_saved_name_is_freed():
    workflow = three_steps()
    name = f"run-1:stale-{next(NAMES)}"
    register(name, workflow)

    summary = walk(a_scene(workflow, agent_name=name, stale_name=name))

    assert (summary.status, is_free(name)) == ("done", True)


def test_the_turn_checkpoint_records_the_derived_timeout():
    def an_hour(name: str) -> float:
        return 3600.0

    scene = a_scene(agent_first(), launcher_timeout=an_hour)

    walk(scene)

    assert saved_turn(scene.checkpoints.saved[0][1])["timeout"] == 3900.0


def test_without_a_launcher_timeout_the_declared_timeout_is_saved():
    scene = a_scene(agent_first())

    walk(scene)

    assert saved_turn(scene.checkpoints.saved[0][1])["timeout"] == 2100.0


def test_a_busy_done_checkpoint_triggers_the_stop_and_records_no_status():
    stop = StopSignal()
    name = f"run-1:busy-done-{next(NAMES)}"
    scene = a_scene(three_steps(), checkpoints=StubCheckpoints(fail={4: JournalBusy("busy")}), stop=stop,
                    agent_name=name)

    with pytest.raises(JournalBusy, match="busy"):
        walk(scene)

    assert (stop.primary, scene.steps.calls, scene.checkpoints.reasons[-1], is_free(name)) == (STORY, [], "done", True)


def test_a_busy_escalated_checkpoint_triggers_the_stop_and_records_no_escalation():
    stop = StopSignal()
    steps = StubSteps(answers={"b": StepOutcome(ok=False, detail="red")})
    scene = a_scene(three_steps(), steps=steps, checkpoints=StubCheckpoints(fail={3: JournalBusy("busy")}), stop=stop)

    with pytest.raises(JournalBusy, match="busy"):
        walk(scene)

    assert (stop.primary, scene.steps.calls, scene.checkpoints.reasons) == (STORY, [], ["turn", "turn", "escalated"])


def test_a_busy_status_record_triggers_the_stop():
    stop = StopSignal()
    name = f"run-1:busy-status-{next(NAMES)}"
    scene = a_scene(three_steps(), steps=StubSteps(fail={"record_status": JournalBusy("busy")}), stop=stop,
                    agent_name=name)
    unstopped = a_scene(three_steps(), steps=StubSteps(fail={"record_status": JournalBusy("busy")}))

    with pytest.raises(JournalBusy, match="busy"):
        walk(scene)
    with pytest.raises(JournalBusy, match="busy"):
        walk(unstopped)

    assert (stop.primary, scene.steps.calls, is_free(name)) == (STORY, [("record_status", "done")], True)
    assert unstopped.steps.calls == [("record_status", "done")]


def test_a_busy_stopped_status_propagates_and_keeps_the_first_primary():
    stop = StopSignal()
    steps = StubSteps(answers={"b": stopping(stop, "another-story")}, fail={"stop": JournalBusy("busy")})
    scene = a_scene(three_steps(), steps=steps, stop=stop)

    with pytest.raises(JournalBusy, match="busy"):
        walk(scene)

    assert (stop.primary, scene.steps.calls) == ("another-story", [("stop", "c")])


class SpyStop(StopSignal):
    """A `StopSignal` recording `("register" | "unregister", agent name)` in `calls`, and the agents it still holds in
    `held`."""

    def __init__(self) -> None:
        super().__init__()
        self.calls: list[tuple[str, str]] = []
        self.held: list[str] = []

    def register(self, agent) -> None:
        self.calls.append(("register", agent.name))
        self.held.append(agent.name)
        super().register(agent)

    def unregister(self, agent) -> None:
        self.calls.append(("unregister", agent.name))
        self.held.remove(agent.name)
        super().unregister(agent)


def failing_after_a_stop(stop: StopSignal) -> Callable[[dict], StepOutcome]:
    """A step answer that triggers `stop` for the story, then fails."""

    def answer(table: dict) -> StepOutcome:
        stop.trigger(STORY)
        return StepOutcome(ok=False, detail="red")

    return answer


def held_until(entered: threading.Event, release: threading.Event) -> Callable[[dict], StepOutcome]:
    """A step answer that sets `entered`, waits for `release`, then succeeds."""

    def answer(table: dict) -> StepOutcome:
        entered.set()
        assert release.wait(5)
        return done("held")

    return answer


def stopping_then_releasing(stop: StopSignal, release: threading.Event) -> Callable[[dict], StepOutcome]:
    """A step answer that triggers `stop` for the story, sets `release`, then succeeds."""

    def answer(table: dict) -> StepOutcome:
        stop.trigger(STORY)
        release.set()
        return done("stopped")

    return answer


def reading_hooks(name: str, seen: list) -> Callable[[dict], StepOutcome]:
    """A step answer that appends the registered agent `name`'s instance hooks to `seen`, then succeeds."""

    def answer(table: dict) -> StepOutcome:
        seen.append(list(AgentRegistry.get(name).hooks))
        return done("read")

    return answer


def walk_in_thread(scene: Scene, into: dict) -> threading.Thread:
    """A started thread walking `scene`, its summary or `BaseException` kept in `into["summary"]`."""

    def run() -> None:
        try:
            into["summary"] = walk(scene)
        except BaseException as error:
            into["summary"] = error

    thread = threading.Thread(target=run)
    thread.start()
    return thread


def test_a_stop_already_requested_runs_no_phase():
    stop = StopSignal()
    stop.trigger(STORY)
    scene = a_scene(agent_first(), stop=stop)

    summary = walk(scene)

    assert (summary.status, summary.before_phase) == ("stopped", "a")
    assert (scene.steps.ran, scene.runner.contexts, scene.steps.calls) == ([], [], [("stop", "a")])
    assert scene.checkpoints.reasons == ["parked"]


def test_a_stop_before_an_agent_phase_leaves_the_runner_uncalled():
    stop = StopSignal()
    scene = a_scene(step_then_agent(), steps=StubSteps(answers={"a": stopping(stop)}), stop=stop)

    summary = walk(scene)

    assert (summary.status, summary.before_phase, scene.runner.contexts) == ("stopped", "b", [])
    assert scene.checkpoints.reasons == ["turn", "parked"]


def test_a_stop_before_an_agent_phase_wins_over_a_missing_runner():
    stop = StopSignal()
    scene = a_scene(step_then_agent(), steps=StubSteps(answers={"a": stopping(stop)}), stop=stop, runner=None)

    summary = walk(scene)

    assert (summary.status, summary.before_phase, scene.steps.calls) == ("stopped", "b", [("stop", "b")])


def test_a_stop_that_never_fires_changes_nothing():
    workflow = step_then_agent()
    with_stop = a_scene(workflow, stop=StopSignal())
    without = a_scene(workflow)

    assert walk(with_stop) == walk(without)
    assert (with_stop.checkpoints.reasons, with_stop.steps.calls) == (without.checkpoints.reasons, without.steps.calls)


def test_an_escalation_while_a_stop_is_requested_wins_over_the_stop():
    stop = StopSignal()
    scene = a_scene(three_steps(), steps=StubSteps(answers={"b": failing_after_a_stop(stop)}), stop=stop)

    summary = walk(scene)

    assert (summary.status, summary.failed_phase, scene.steps.calls) == ("escalated", "b", [("escalate", "b", "red")])
    assert scene.checkpoints.reasons[-1] == "escalated"


def test_a_stop_in_the_last_phase_still_ends_done():
    stop = StopSignal()
    scene = a_scene(three_steps(), steps=StubSteps(answers={"c": stopping(stop)}), stop=stop)

    summary = walk(scene)

    assert (summary.status, scene.steps.calls, scene.checkpoints.reasons[-1]) == ("done", [("record_status", "done")], "done")


def ending(status: str) -> Callable[[], contextlib.AbstractContextManager]:
    """A context that holds a walk's summary and asserts it ended with `status`."""

    @contextlib.contextmanager
    def check():
        held: dict = {}
        yield held
        assert held["summary"].status == status

    return check


def raising(error: type[BaseException]) -> Callable[[], contextlib.AbstractContextManager]:
    """A context that asserts the walk raised `error`."""
    return lambda: pytest.raises(error)


@pytest.mark.parametrize("workflow, given, ends", [
    pytest.param(three_steps, {}, ending("done"), id="a done walk unregisters its agent"),
    pytest.param(three_steps, {"steps": StubSteps(answers={"a": StepOutcome(ok=False, detail="red")})},
                 ending("escalated"), id="an escalated walk unregisters its agent"),
    pytest.param(step_then_agent, {"runner": None}, raising(EngineError), id="an engine error unregisters the agent"),
    pytest.param(three_steps, {"steps": StubSteps(answers={"a": Abort()})}, raising(Abort),
                 id="a base exception unregisters the agent"),
])
def test_every_exit_unregisters_the_agent_from_the_stop(workflow, given, ends):
    stop = SpyStop()
    name = f"run-1:spy-{next(NAMES)}"
    scene = a_scene(workflow(), stop=stop, agent_name=name, **given)

    with ends() as held:
        held["summary"] = walk(scene)

    assert (stop.calls, stop.held) == ([("register", name), ("unregister", name)], [])


def test_a_trigger_from_one_walk_parks_another_mid_phase():
    stop = StopSignal()
    entered, release = threading.Event(), threading.Event()
    held = a_scene(three_steps(), steps=StubSteps(answers={"b": held_until(entered, release)}), stop=stop)
    trigger = a_scene(three_steps(), steps=StubSteps(answers={"a": stopping_then_releasing(stop, release)}), stop=stop)
    out: dict = {}

    thread = walk_in_thread(held, out)
    assert entered.wait(5)
    triggered = walk(trigger)
    thread.join(5)

    assert not thread.is_alive()
    assert (out["summary"].status, out["summary"].before_phase) == ("stopped", "c")
    assert (triggered.status, triggered.before_phase) == ("stopped", "b")


def test_a_crashed_walk_leaves_a_concurrent_one_running():
    entered, release = threading.Event(), threading.Event()
    survivor_name, crashed_name = f"run-1:survivor-{next(NAMES)}", f"run-1:crashed-{next(NAMES)}"
    survivor = a_scene(three_steps(), steps=StubSteps(answers={"b": held_until(entered, release)}),
                       agent_name=survivor_name)
    crashed = a_scene(three_steps(), steps=StubSteps(answers={"a": Abort()}), agent_name=crashed_name)
    out: dict = {}

    thread = walk_in_thread(survivor, out)
    assert entered.wait(5)
    with pytest.raises(Abort):
        walk(crashed)
    release.set()
    thread.join(5)

    assert not thread.is_alive()
    assert (out["summary"].status, is_free(survivor_name), is_free(crashed_name)) == ("done", True, True)


def test_an_agent_the_engine_builds_has_no_instance_hooks():
    name = f"run-1:hooks-{next(NAMES)}"
    seen: list = []

    walk(a_scene(three_steps(), steps=StubSteps(answers={"a": reading_hooks(name, seen)}), agent_name=name))

    assert seen == [[]]


def test_an_agent_rebuilt_from_a_saved_state_has_no_instance_hooks():
    first = a_scene(three_steps())
    walk(first)
    state = next(state for reason, state in first.checkpoints.saved if reason == "turn" and NextTurn.of(state).phase == "b")
    seen: list = []
    second = a_scene(first.plan.deps.workflow, steps=StubSteps(answers={"b": reading_hooks(state["name"], seen)}),
                     saved_agent=state, stale_name=state["name"])

    walk(second)

    assert seen == [[]]


def test_a_parked_state_saved_without_a_pause_still_resumes():
    stop = StopSignal()
    first = a_scene(three_steps(), steps=StubSteps(answers={"b": stopping(stop)}), stop=stop)
    walk(first)
    parked = first.checkpoints.last("parked") | {"is_paused": False}
    second = a_scene(first.plan.deps.workflow, saved_agent=parked, stale_name=parked["name"])

    summary = walk(second)

    assert (summary.status, second.steps.ran) == ("done", ["c"])


class Process:
    def __init__(self) -> None:
        self.killed = threading.Event()

    def kill(self) -> None:
        self.killed.set()


@dataclass
class BlockingRunner:
    """An agent runner that attaches `process` to the bridge call's handle, signals `started` and waits until the
    process is killed."""

    process: Process = field(default_factory=Process)
    started: threading.Event = field(default_factory=threading.Event)
    returned: threading.Event = field(default_factory=threading.Event)

    def run(self, phase, context, rendered):
        ThreadBridge.current_handle().attach(self.process)
        self.started.set()
        assert self.process.killed.wait(HANG_GUARD)
        self.returned.set()
        return {"ok": phase.name}


def test_an_abort_kills_the_running_turns_process_and_writes_nothing_more():
    stop, runner = StopSignal(), BlockingRunner()
    scene = a_scene(agent_first(), stop=stop, runner=runner)
    aborting = threading.Thread(target=lambda: (runner.started.wait(HANG_GUARD), stop.abort()))
    aborting.start()

    with pytest.raises(asyncio.CancelledError):
        walk(scene)
    aborting.join(HANG_GUARD)

    assert (runner.process.killed.is_set(), runner.returned.is_set()) == (True, True)
    assert (scene.steps.ran, scene.steps.calls, scene.checkpoints.reasons) == ([], [], ["turn"])


def test_a_walk_begun_after_an_abort_launches_nothing():
    stop = StopSignal()
    stop.abort()
    scene = a_scene(agent_first(), stop=stop)

    with contextlib.suppress(asyncio.CancelledError):
        walk(scene)

    assert (scene.runner.contexts, scene.steps.ran) == ([], [])


def test_a_finished_walk_leaves_nothing_for_a_later_abort():
    stop = StopSignal()
    summary = walk(a_scene(three_steps(), stop=stop))

    stop.abort()

    assert summary.status == "done"

