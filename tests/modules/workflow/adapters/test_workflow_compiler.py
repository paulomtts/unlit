"""Unit: a declared workflow compiled into two `pygents` tools, driven by a real `pygents` agent over stub runners."""

import asyncio
import contextvars
import dataclasses
import itertools
import threading
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any, NamedTuple

import pytest
from pygents import Agent, ContextPool, ContextQueue, ToolRegistry

from unlit.modules.workflow.adapters.current_run import current_run
from unlit.modules.workflow.adapters.pool_codec import PoolCodec
from unlit.modules.workflow.adapters.subprocess_command_runner import VERIFY_TIMEOUT
from unlit.modules.workflow.adapters.workflow_compiler import STEP_COMMANDS, STEP_MARGIN, STEP_TIMEOUT, Compiled, WorkflowCompiler
from unlit.modules.workflow.domain.adoption import Adoption
from unlit.modules.workflow.domain.dispatch import Adopted
from unlit.modules.workflow.domain.errors import (
    AgentPhaseFailed,
    EngineError,
    Escalated,
    JournalBusy,
    LimitWaitInterrupted,
    SlotWaitInterrupted,
    WorkflowError,
)
from unlit.modules.workflow.domain.phases import AgentPhase, Goto, Step, Workflow
from unlit.modules.workflow.domain.prompt import RenderedPrompt
from unlit.modules.workflow.domain.run_state import RunDeps
from unlit.modules.workflow.domain.step_run import StepOutcome

NAMES = itertools.count()
AGENTS = itertools.count()
DECLARED = timedelta(seconds=2100)
RUN_VALUES = [60.0, 1800.0, 3600.0, 86400.0]


def a_name() -> str:
    return f"compile-{next(NAMES)}"


def noop() -> dict:
    return {}


def always(result) -> bool:
    return True


def current_turn(agent) -> dict | None:
    return None if agent is None else agent.to_dict()["current_turn"]


class Call(NamedTuple):
    """One call a stub runner received: the phase object, a copy of its table, the agent's running turn, the prompt."""

    phase: Any
    context: dict
    turn: dict | None
    rendered: Any = None


@dataclass
class StubSteps:
    """A step runner: records each call and answers from `answers` by phase name, raising an answer that is an
    exception; an answer that is a list is answered in turn, one item per call. A phase with no answer, or whose list
    is spent, gets `StepOutcome(ok=True, result={})`."""

    answers: dict[str, Any] = field(default_factory=dict)
    calls: list[Call] = field(default_factory=list)
    agent: Any = None

    def run(self, phase, table):
        self.calls.append(Call(phase, dict(table), current_turn(self.agent)))
        answer = self.answers.get(phase.name, StepOutcome(ok=True, result={}))
        if isinstance(answer, list):
            answer = answer.pop(0) if answer else StepOutcome(ok=True, result={})
        if isinstance(answer, BaseException):
            raise answer
        return answer

    @property
    def names(self) -> list[str]:
        return [call.phase.name for call in self.calls]


@dataclass
class StubRunner:
    """An agent runner: records each call and answers from `answers[phase name]` in turn, raising an answer that is an
    exception; a phase with no answer left gets `{"ok": True}`."""

    answers: dict[str, list[Any]] = field(default_factory=dict)
    calls: list[Call] = field(default_factory=list)
    agent: Any = None

    def run(self, phase, context, rendered):
        self.calls.append(Call(phase, dict(context), current_turn(self.agent), rendered))
        queued = self.answers.get(phase.name)
        answer = queued.pop(0) if queued else {"ok": True}
        if isinstance(answer, BaseException):
            raise answer
        return answer

    @property
    def names(self) -> list[str]:
        return [call.phase.name for call in self.calls]


@dataclass
class StubRender:
    """A prompt renderer: records `(phase name, feedback)` and renders `# phase: <name>`; raises `fail` when set."""

    seen: list[tuple[str, list]] = field(default_factory=list)
    fail: Exception | None = None

    def __call__(self, phase, table):
        self.seen.append((phase.name, list(table["feedback"])))
        if self.fail is not None:
            raise self.fail
        return RenderedPrompt(phase=phase.name, text=f"# phase: {phase.name}", sections=())


def a_run(workflow, **fields) -> RunDeps:
    """A `RunDeps` for `workflow` with a fresh `StubRunner`, `StubSteps` and `StubRender` unless `fields` names them."""
    fields.setdefault("agent_runner", StubRunner())
    fields.setdefault("steps", StubSteps())
    fields.setdefault("render", StubRender())
    return RunDeps(workflow=workflow, store=None, story_id="5334e07d", subtask=None, clock=lambda: None, **fields)


def walk(deps: RunDeps, compiled: Compiled | None = None) -> Agent:
    """Drive a new agent over `compiled` (default: `deps.workflow`'s shared compilation) to the end, with
    `current_run` set to `deps`, seeded with `{"worktree": "/w"}` and started at `first_turn(deps.turn_allowance)`."""
    if compiled is None:
        compiled = WorkflowCompiler.compile_workflow(deps.workflow)

    async def main() -> Agent:
        current_run.set(deps)
        agent = Agent(f"compile-run-{next(AGENTS)}", "compile test run", [compiled.agent_phase, compiled.step_phase],
                      context_pool=ContextPool(), context_queue=ContextQueue(limit=10), tags=["compile-unit"])
        for stub in (deps.agent_runner, deps.steps):
            if stub is not None:
                stub.agent = agent
        await agent.context_pool.add(PoolCodec.seed_item({"worktree": "/w"}))
        await agent.put(compiled.first_turn(deps.turn_allowance))
        async for _ in agent.run():
            pass
        return agent

    return contextvars.Context().run(asyncio.run, main())


def pool_ids(agent: Agent) -> list[str]:
    return [item.id for item in agent.context_pool.items]


def step_and_agents() -> Workflow:
    return Workflow(a_name(), (
        Step("a", noop),
        AgentPhase("b", "explorer", (), None, timeout=DECLARED),
        AgentPhase("c", "critic", (), None, timeout=DECLARED),
    ))


def task_shaped() -> Workflow:
    """A workflow of the `task` workflow's shape: its fourteen phases in order, steps over a no-op, agent phases with its
    declared timeouts and no inputs."""
    return Workflow(a_name(), (
        Step("worktree", noop),
        AgentPhase("explore", "explorer", (), None, timeout=DECLARED),
        Step("mark_in_progress", noop, best_effort=True),
        Step("plan_check", noop, when=always, skip_to="docs_commit"),
        AgentPhase("spec", "spec_author", (), None, timeout=DECLARED),
        AgentPhase("validate_spec", "spec_critic", (), None, timeout=DECLARED, on_fail=Goto("spec")),
        AgentPhase("plan", "planner", (), None, timeout=DECLARED),
        AgentPhase("validate_plan", "plan_critic", (), None, timeout=DECLARED, on_fail=Goto("plan")),
        Step("mark_validated", noop),
        Step("docs_commit", noop),
        AgentPhase("implement", "coder", (), None, timeout=timedelta(seconds=5400)),
        AgentPhase("review", "reviewer", (), None, timeout=timedelta(seconds=2700)),
        Step("verify", noop),
        Step("mark_done", noop, best_effort=True),
    ))


def test_turns_carry_the_phase_the_loop_and_a_timeout():
    workflow = Workflow(a_name(), (
        Step("a", noop),
        AgentPhase("b", "explorer", (), None, timeout=timedelta(minutes=40)),
    ))
    compiled = WorkflowCompiler.compile_workflow(workflow)

    first, nxt = compiled.first_turn(), compiled.after("a", 2)

    assert (first.tool is compiled.step_phase, first.kwargs, first.timeout) == (True, {"phase": "a", "loop": 0}, STEP_TIMEOUT)
    assert (nxt.tool is compiled.agent_phase, nxt.kwargs, nxt.timeout) == (True, {"phase": "b", "loop": 2}, 2400)
    assert compiled.after("b", 0) is None


def test_a_step_turn_outlasts_the_commands_it_may_run():
    assert STEP_TIMEOUT >= VERIFY_TIMEOUT * STEP_COMMANDS + STEP_MARGIN > VERIFY_TIMEOUT


def test_a_turn_for_an_unknown_phase_is_a_workflow_error():
    compiled = WorkflowCompiler.compile_workflow(Workflow(a_name(), (Step("a", noop),)))

    with pytest.raises(WorkflowError, match="no phase named 'z'"):
        compiled.turn_for("z", 0)


@pytest.mark.parametrize("launcher, expected", [(60.0, 2100), (1800.0, 2100), (3600.0, 3900), (86400.0, 86700)])
def test_launcher_timeout_derives_the_agent_turn_timeout(launcher, expected):
    asked: list[str] = []

    def launcher_timeout(name: str) -> float:
        asked.append(name)
        return launcher

    compiled = WorkflowCompiler.compile_workflow(step_and_agents(), launcher_timeout=launcher_timeout)

    assert compiled.turn_for("b", 0).timeout == expected
    assert compiled.turn_for("a", 0).timeout == STEP_TIMEOUT
    assert compiled.first_turn().timeout == STEP_TIMEOUT
    assert asked == ["b"]


def test_launcher_timeout_is_resolved_per_phase():
    compiled = WorkflowCompiler.compile_workflow(
        step_and_agents(), launcher_timeout=lambda name: {"b": 7200.0}.get(name, 1800.0))

    assert (compiled.turn_for("b", 0).timeout, compiled.turn_for("c", 0).timeout) == (7500, 2100)
    assert (compiled.after("a", 0).timeout, compiled.after("b", 0).timeout) == (7500, 2100)


def test_launcher_timeout_and_limit_wait_allowance_combine_in_the_turn_timeout():
    compiled = WorkflowCompiler.compile_workflow(
        step_and_agents(), launcher_timeout=lambda name: {"b": 7200.0}.get(name, 60.0))

    assert compiled.turn_for("b", 0, 3600.0).timeout == 7500 + 3600
    assert compiled.turn_for("c", 0, 3600.0).timeout == 2100 + 3600
    assert compiled.after("a", 0, 3600.0).timeout == 7500 + 3600
    assert compiled.after("b", 0, 3600.0).timeout == 2100 + 3600
    assert compiled.turn_for("b", 0).timeout == 7500
    assert compiled.turn_for("a", 0, 3600.0).timeout == STEP_TIMEOUT
    assert compiled.first_turn(3600.0).timeout == STEP_TIMEOUT


def test_without_a_launcher_timeout_the_declared_timeout_is_kept_as_is():
    workflow = Workflow(a_name(), (AgentPhase("b", "explorer", (), None, timeout=timedelta(seconds=60)),))

    compiled = WorkflowCompiler.compile_workflow(workflow)

    assert (compiled.launcher_timeout, compiled.turn_for("b", 0).timeout) == (None, 60)


@pytest.mark.parametrize("value", RUN_VALUES)
def test_derived_turns_keep_g2_for_every_task_phase(value):
    workflow = task_shaped()
    compiled = WorkflowCompiler.compile_workflow(workflow, launcher_timeout=lambda _name: value)

    derived = {p.name: compiled.turn_for(p.name, 0).timeout for p in workflow.phases if isinstance(p, AgentPhase)}

    assert all(timeout > value for timeout in derived.values()), derived
    as_turns = dataclasses.replace(workflow, phases=tuple(
        dataclasses.replace(p, timeout=timedelta(seconds=derived[p.name])) if isinstance(p, AgentPhase) else p
        for p in workflow.phases
    ))
    as_turns.validate(launcher_timeout=timedelta(seconds=value), input_names=frozenset(), role_errors={})


def test_the_declared_timeouts_alone_do_not_carry_g2_for_a_raised_launcher():
    workflow = task_shaped()
    workflow.validate(launcher_timeout=timedelta(seconds=1800), input_names=frozenset(), role_errors={})

    with pytest.raises(WorkflowError) as caught:
        workflow.validate(launcher_timeout=timedelta(seconds=3600), input_names=frozenset(), role_errors={})

    assert caught.value.phase == "explore"
    assert "must exceed the launcher timeout" in str(caught.value)


@pytest.mark.parametrize("value", RUN_VALUES)
def test_a_launcher_timeout_leaves_the_digest_and_tool_names_alone(value):
    workflow = task_shaped()
    before = workflow.digest()
    cached = WorkflowCompiler.compile_workflow(workflow)

    compiled = WorkflowCompiler.compile_workflow(workflow, launcher_timeout=lambda _name: value)

    assert compiled is not cached
    assert (compiled.workflow is workflow, workflow.digest()) == (True, before)
    assert (compiled.agent_phase is cached.agent_phase, compiled.step_phase is cached.step_phase) == (True, True)
    assert compiled.agent_phase.__name__.endswith(before[:8])
    assert compiled.step_phase.__name__.endswith(before[:8])
    assert WorkflowCompiler.compile_workflow(workflow) is cached
    assert cached.launcher_timeout is None


def test_two_launcher_timeouts_never_leak_into_each_other():
    workflow = step_and_agents()

    first = WorkflowCompiler.compile_workflow(workflow, launcher_timeout=lambda _name: 3600.0)
    second = WorkflowCompiler.compile_workflow(workflow, launcher_timeout=lambda _name: 60.0)

    assert second.turn_for("b", 0).timeout == 2100
    assert first.turn_for("b", 0).timeout == 3900
    assert second.turn_for("b", 0).timeout == 2100
    assert first is not second
    plain = WorkflowCompiler.compile_workflow(workflow)
    assert plain is not first and plain is not second
    assert (plain.launcher_timeout, plain.turn_for("b", 0).timeout) == (None, 2100)


def test_the_tools_are_registered_under_digest_suffixed_names():
    name = a_name()
    workflow = Workflow(name, (Step("a", noop),))

    compiled = WorkflowCompiler.compile_workflow(workflow)

    suffix = workflow.digest()[:8]
    assert compiled.agent_phase.__name__ == f"agent_phase_{name}_{suffix}"
    assert compiled.step_phase.__name__ == f"step_phase_{name}_{suffix}"
    assert ToolRegistry.get(f"agent_phase_{name}_{suffix}") is compiled.agent_phase
    assert ToolRegistry.get(f"step_phase_{name}_{suffix}") is compiled.step_phase
    assert WorkflowCompiler.compile_workflow(workflow) is compiled


def test_two_versions_of_one_workflow_compile_side_by_side():
    name = a_name()
    first = WorkflowCompiler.compile_workflow(Workflow(name, (Step("a", noop),)))
    second = WorkflowCompiler.compile_workflow(Workflow(name, (Step("a", noop), Step("b", noop))))

    assert first is not second
    assert first.step_phase.__name__ != second.step_phase.__name__
    assert first.agent_phase.__name__ != second.agent_phase.__name__


def test_two_threads_compiling_at_once_share_one_compilation():
    workflow = Workflow(a_name(), (Step("a", noop),))
    barrier = threading.Barrier(8)
    out: list[Compiled] = []
    errors: list[BaseException] = []

    def work():
        barrier.wait()
        try:
            out.append(WorkflowCompiler.compile_workflow(workflow))
        except BaseException as error:
            errors.append(error)

    threads = [threading.Thread(target=work) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert errors == []
    assert (len(out), len({id(compiled) for compiled in out})) == (8, 1)


def test_the_running_phase_is_recorded():
    workflow = Workflow(a_name(), (Step("a", noop), AgentPhase("b", "explorer", (), None), Step("c", noop)))
    deps = a_run(workflow)

    walk(deps)

    assert deps.running == "c"


def test_linear_flow_stores_every_result():
    workflow = Workflow(a_name(), (Step("a", noop), Step("b", noop)))
    deps = a_run(workflow, steps=StubSteps(answers={
        "a": StepOutcome(ok=True, result={"a": 1}),
        "b": StepOutcome(ok=True, result={"b": 2}),
    }))

    agent = walk(deps)

    assert deps.steps.names == ["a", "b"]
    assert deps.steps.calls[0].context == {"worktree": "/w", "feedback": []}
    assert deps.steps.calls[1].context == {"worktree": "/w", "a": {"a": 1}, "feedback": []}
    assert (agent.context_pool.get("a").content, agent.context_pool.get("b").content) == ({"a": 1}, {"b": 2})
    assert (deps.warnings, deps.skipped) == ([], [])


def test_skip_to_records_skipped_phases():
    workflow = Workflow(a_name(), (
        Step("a", noop, when=always, skip_to="d"),
        Step("b", noop),
        Step("c", noop),
        Step("d", noop),
    ))
    deps = a_run(workflow, steps=StubSteps(answers={"a": StepOutcome(ok=True, result={"done": True}, skip_to="d")}))

    agent = walk(deps)

    assert deps.steps.names == ["a", "d"]
    assert deps.skipped == ["b", "c"]
    assert pool_ids(agent) == ["subtask", "a", "d"]


def test_best_effort_failure_is_a_warning():
    workflow = Workflow(a_name(), (Step("move", noop, best_effort=True), Step("b", noop)))
    deps = a_run(workflow, steps=StubSteps(answers={"move": StepOutcome(ok=False, detail="RuntimeError: board down")}))

    agent = walk(deps)

    assert deps.steps.names == ["move", "b"]
    assert deps.warnings == ["best-effort phase 'move' failed: RuntimeError: board down"]
    assert "move" not in pool_ids(agent)


def test_a_failed_best_effort_steps_gate_warnings_come_first():
    workflow = Workflow(a_name(), (Step("move", noop, best_effort=True), Step("b", noop)))
    outcome = StepOutcome(ok=False, detail="RuntimeError: board down", warnings=["phase 'move' gate 'slow' warned: slow"])
    deps = a_run(workflow, steps=StubSteps(answers={"move": outcome}))

    walk(deps)

    assert deps.warnings == [
        "phase 'move' gate 'slow' warned: slow",
        "best-effort phase 'move' failed: RuntimeError: board down",
    ]


def test_a_gate_warning_lands_in_the_run_warnings():
    workflow = Workflow(a_name(), (Step("a", noop),))
    outcome = StepOutcome(ok=True, result={}, warnings=["phase 'a' gate 'slow_gate' warned: slow"])
    deps = a_run(workflow, steps=StubSteps(answers={"a": outcome}))

    walk(deps)

    assert deps.warnings == ["phase 'a' gate 'slow_gate' warned: slow"]


def test_step_gate_verdict_escalates():
    workflow = Workflow(a_name(), (Step("a", noop), Step("b", noop)))
    detail = "phase 'a' gate 'blocked' blocked: d"
    deps = a_run(workflow, steps=StubSteps(answers={"a": StepOutcome(ok=False, detail=detail)}))

    with pytest.raises(Escalated) as caught:
        walk(deps)

    assert (caught.value.phase, caught.value.detail, caught.value.result) == ("a", detail, None)
    assert deps.steps.names == ["a"]


def test_a_failed_step_escalates_with_its_detail():
    workflow = Workflow(a_name(), (Step("a", noop), Step("b", noop)))
    deps = a_run(workflow, steps=StubSteps(answers={"a": StepOutcome(ok=False, detail="ValueError: bad input")}))

    with pytest.raises(Escalated) as caught:
        walk(deps)

    assert (caught.value.phase, caught.value.detail, str(caught.value)) == (
        "a", "ValueError: bad input", "a: ValueError: bad input")


def test_a_run_calls_its_own_workflows_phases_when_the_compilation_is_shared():
    def make(tag):
        def step():
            return {"tag": tag}

        return step

    name = a_name()
    first = Workflow(name, (Step("a", make(1)),))
    second = Workflow(name, (Step("a", make(2)),))
    assert first.digest() == second.digest()
    first_run, second_run = a_run(first), a_run(second)

    walk(first_run)
    walk(second_run)

    assert WorkflowCompiler.compile_workflow(first) is WorkflowCompiler.compile_workflow(second)
    assert first_run.steps.calls[0].phase is first.phases[0]
    assert second_run.steps.calls[0].phase is second.phases[0]


def test_a_step_phase_with_no_step_runner_raises_an_engine_error():
    workflow = Workflow(a_name(), (Step("a", noop),))
    carried = Adoption("a", 0, "run-earlier", 1)
    deps = a_run(workflow, steps=None, adopt=carried)

    with pytest.raises(EngineError) as caught:
        walk(deps)

    assert str(caught.value) == "phase 'a': is a deterministic phase, but no step runner was injected"
    assert not isinstance(caught.value, Escalated)
    assert deps.adopt is carried


def test_a_journal_busy_from_the_step_runner_propagates():
    busy = JournalBusy("the journal gave up after 5 attempt(s)")
    workflow = Workflow(a_name(), (Step("a", noop), Step("b", noop)))
    deps = a_run(workflow, steps=StubSteps(answers={"a": busy}))

    with pytest.raises(JournalBusy) as caught:
        walk(deps)

    assert caught.value is busy
    assert deps.steps.names == ["a"]


@dataclass
class StubAdoptingRunner(StubRunner):
    """An agent runner that can adopt: records each adoption it is asked for as `(phase name, worktree, source_run,
    floor)` and answers `adopted`, or raises `adopt_error` when set."""

    adopted: Any = None
    adopt_error: Exception | None = None
    adoptions: list[tuple[str, str, str, int]] = field(default_factory=list)

    def adopt(self, phase, context, *, source_run, floor):
        self.adoptions.append((phase.name, context["worktree"], source_run, floor))
        if self.adopt_error is not None:
            raise self.adopt_error
        return self.adopted


FEEDBACK_ITEM = {"for": "spec", "from": "validate_spec", "detail": "no error path"}
LOOP_ORDER = ["spec", "validate_spec", "spec", "validate_spec", "plan"]
ADOPTED = Adopted(result={"summary": "adopted"}, attempt=2, source_run="run-earlier")


def failed(phase: str, detail: str, result: Any = None) -> AgentPhaseFailed:
    return AgentPhaseFailed(phase, outcome="gate_failed", detail=detail, result=result)


def critic_fails(phase: str, *details: str) -> StubRunner:
    """A runner whose `phase` fails with each detail in turn, then passes."""
    return StubRunner(answers={phase: [failed(phase, detail) for detail in details]})


def critics_fail(**budget: int) -> StubRunner:
    """A runner whose phases fail `budget[phase]` times with `"<phase> blocks"`, then pass."""
    return StubRunner(answers={
        name: [failed(name, f"{name} blocks") for _ in range(count)] for name, count in budget.items()})


def loops(stub) -> list[tuple[str, int]]:
    return [(call.phase.name, call.turn["kwargs"]["loop"]) for call in stub.calls]


def timeouts(stub) -> list[tuple[str, float]]:
    return [(call.phase.name, call.turn["timeout"]) for call in stub.calls]


def loop_workflow() -> Workflow:
    return Workflow(a_name(), (
        AgentPhase("spec", "spec_author", ("feedback",), None),
        AgentPhase("validate_spec", "spec_critic", (), None, on_fail=Goto("spec", 1)),
        AgentPhase("plan", "planner", (), None),
    ))


def two_critics() -> Workflow:
    return Workflow(a_name(), (
        AgentPhase("spec", "spec_author", ("feedback",), None),
        AgentPhase("validate_spec", "spec_critic", (), None, on_fail=Goto("spec", 1)),
        AgentPhase("plan", "planner", ("feedback",), None),
        AgentPhase("validate_plan", "plan_critic", (), None, on_fail=Goto("plan", 1)),
        AgentPhase("review", "reviewer", (), None),
    ))


def step_then_critic_loop() -> Workflow:
    return Workflow(a_name(), (
        Step("a", noop),
        AgentPhase("spec", "spec_author", ("feedback",), None, timeout=DECLARED),
        AgentPhase("validate_spec", "spec_critic", (), None, timeout=DECLARED, on_fail=Goto("spec", 1)),
    ))


def explore_then_use() -> Workflow:
    return Workflow(a_name(), (AgentPhase("explore", "explorer", (), None), Step("use", noop)))


def test_an_agent_result_is_pooled_and_bound_into_the_next_step():
    workflow = explore_then_use()
    deps = a_run(workflow, agent_runner=StubRunner(answers={"explore": [{"summary": "explored"}]}))

    agent = walk(deps)

    call = deps.agent_runner.calls[0]
    assert (call.phase is workflow.phases[0], call.context["worktree"]) == (True, "/w")
    assert call.rendered == RenderedPrompt(phase="explore", text="# phase: explore")
    assert deps.steps.calls[0].context["explore"] == {"summary": "explored"}
    assert agent.context_pool.get("explore").content == {"summary": "explored"}


def test_agent_phase_failure_escalates():
    workflow = Workflow(a_name(), (AgentPhase("review", "critic", (), None), Step("b", noop)))
    deps = a_run(workflow, agent_runner=critic_fails("review", "blocked by critic"))

    with pytest.raises(Escalated) as caught:
        walk(deps)

    assert (caught.value.phase, caught.value.detail, caught.value.result) == ("review", "blocked by critic", None)
    assert isinstance(caught.value.__cause__, AgentPhaseFailed)
    assert deps.steps.calls == []


def test_agent_phase_failure_s_result_reaches_escalated():
    payload = {"unresolved_blockers": ["the thing is broken"]}
    workflow = Workflow(a_name(), (AgentPhase("review", "critic", (), None), Step("b", noop)))
    deps = a_run(workflow, agent_runner=StubRunner(answers={"review": [failed("review", "blocked", result=payload)]}))

    with pytest.raises(Escalated) as caught:
        walk(deps)

    assert caught.value.result == payload


def test_an_unexpected_runner_error_escalates_with_the_rendered_error():
    error = EngineError("no worktree", phase="review")
    workflow = Workflow(a_name(), (AgentPhase("review", "critic", (), None),))
    deps = a_run(workflow, agent_runner=StubRunner(answers={"review": [error]}))

    with pytest.raises(Escalated) as caught:
        walk(deps)

    assert (caught.value.phase, caught.value.detail) == ("review", "EngineError: phase 'review': no worktree")
    assert caught.value.__cause__ is error


def test_on_fail_loops_back_with_feedback_then_escalates_when_loops_run_out():
    workflow = Workflow(a_name(), (
        AgentPhase("spec", "writer", (), None),
        AgentPhase("review", "critic", (), None, on_fail=Goto("spec", 1)),
    ))
    deps = a_run(workflow, agent_runner=critic_fails("review", "blocker 2", "blocker 4"))

    with pytest.raises(Escalated) as caught:
        walk(deps)

    calls = deps.agent_runner.calls
    assert [(call.phase.name, [item["detail"] for item in call.context["feedback"]]) for call in calls] == [
        ("spec", []), ("review", []), ("spec", ["blocker 2"]), ("review", []),
    ]
    assert (caught.value.phase, caught.value.detail) == ("review", "blocker 4")


def test_an_agent_phase_with_no_runner_injected_raises_an_engine_error():
    carried = Adoption("review", 0, "run-earlier", 1)
    workflow = Workflow(a_name(), (AgentPhase("review", "critic", (), None),))
    deps = a_run(workflow, agent_runner=None, adopt=carried)

    with pytest.raises(EngineError) as caught:
        walk(deps)

    assert str(caught.value) == "phase 'review': is an agent phase, but no agent runner was injected"
    assert not isinstance(caught.value, Escalated)
    assert (deps.render.seen, deps.adopt) == ([], carried)


def test_blockers_loop_back_once_then_pass():
    deps = a_run(loop_workflow(), agent_runner=critic_fails("validate_spec", "no error path"))

    agent = walk(deps)

    assert deps.agent_runner.names == LOOP_ORDER
    assert deps.render.seen == [
        ("spec", []), ("validate_spec", []), ("spec", [FEEDBACK_ITEM]), ("validate_spec", []), ("plan", []),
    ]
    assert [call.context["feedback"] for call in deps.agent_runner.calls] == [[], [], [FEEDBACK_ITEM], [], []]
    assert agent.context_pool.get("plan").content == {"ok": True}


def test_second_failure_escalates_validation():
    deps = a_run(loop_workflow(), agent_runner=critic_fails("validate_spec", "no error path", "still no error path"))

    with pytest.raises(Escalated) as caught:
        walk(deps)

    assert (caught.value.phase, caught.value.detail) == ("validate_spec", "still no error path")
    assert deps.agent_runner.names == LOOP_ORDER[:4]


def test_a_looped_turn_carries_its_loop_count():
    workflow = loop_workflow()
    compiled = WorkflowCompiler.compile_workflow(workflow)
    deps = a_run(workflow, agent_runner=critic_fails("validate_spec", "no error path"))

    walk(deps)

    turn = deps.agent_runner.calls[2].turn
    assert (turn["kwargs"], turn["tool_name"]) == ({"phase": "spec", "loop": 1}, compiled.agent_phase.__name__)
    assert loops(deps.agent_runner) == [
        ("spec", 0), ("validate_spec", 0), ("spec", 1), ("validate_spec", 1), ("plan", 0),
    ]


def test_each_critic_gets_its_own_loop():
    deps = a_run(two_critics(), agent_runner=critics_fail(validate_spec=1, validate_plan=1))

    walk(deps)

    assert deps.agent_runner.names == [
        "spec", "validate_spec", "spec", "validate_spec",
        "plan", "validate_plan", "plan", "validate_plan", "review",
    ]


def test_a_later_critic_still_escalates_on_its_second_failure():
    deps = a_run(two_critics(), agent_runner=critics_fail(validate_spec=1, validate_plan=2))

    with pytest.raises(Escalated) as caught:
        walk(deps)

    assert (caught.value.phase, caught.value.detail) == ("validate_plan", "validate_plan blocks")
    assert deps.agent_runner.names == [
        "spec", "validate_spec", "spec", "validate_spec",
        "plan", "validate_plan", "plan", "validate_plan",
    ]


def test_a_critic_looping_back_past_an_earlier_critic_shares_its_loop():
    workflow = Workflow(a_name(), (
        AgentPhase("spec", "spec_author", ("feedback",), None),
        AgentPhase("validate_spec", "spec_critic", (), None, on_fail=Goto("spec", 1)),
        AgentPhase("plan", "planner", (), None),
        AgentPhase("validate_plan", "plan_critic", (), None, on_fail=Goto("spec", 1)),
    ))
    deps = a_run(workflow, agent_runner=critics_fail(validate_plan=5))

    with pytest.raises(Escalated) as caught:
        walk(deps)

    assert caught.value.phase == "validate_plan"
    assert deps.agent_runner.names == [
        "spec", "validate_spec", "plan", "validate_plan",
        "spec", "validate_spec", "plan", "validate_plan",
    ]


def test_after_and_goto_turns_carry_the_derived_timeout():
    workflow = step_then_critic_loop()
    compiled = WorkflowCompiler.compile_workflow(workflow, launcher_timeout=lambda _name: 3600.0)
    deps = a_run(workflow, agent_runner=critic_fails("validate_spec", "validate_spec blocks"), compiled=compiled)

    walk(deps, compiled)

    assert timeouts(deps.agent_runner) == [
        ("spec", 3900), ("validate_spec", 3900), ("spec", 3900), ("validate_spec", 3900),
    ]


def test_a_skip_to_turn_carries_the_derived_timeout():
    workflow = Workflow(a_name(), (
        Step("a", noop, when=always, skip_to="c"),
        Step("b", noop),
        AgentPhase("c", "explorer", (), None, timeout=DECLARED),
    ))
    compiled = WorkflowCompiler.compile_workflow(workflow, launcher_timeout=lambda _name: 3600.0)
    deps = a_run(workflow, steps=StubSteps(answers={"a": StepOutcome(ok=True, result={}, skip_to="c")}),
                 compiled=compiled)

    walk(deps, compiled)

    assert deps.skipped == ["b"]
    assert deps.steps.names == ["a"]
    assert timeouts(deps.agent_runner) == [("c", 3900)]


def test_tools_without_a_run_compilation_keep_the_declared_timeout():
    workflow = step_then_critic_loop()
    compiled = WorkflowCompiler.compile_workflow(workflow, launcher_timeout=lambda _name: 3600.0)
    deps = a_run(workflow, agent_runner=critic_fails("validate_spec", "validate_spec blocks"))

    walk(deps, compiled)

    assert deps.compiled is None
    assert timeouts(deps.agent_runner) == [
        ("spec", 2100), ("validate_spec", 2100), ("spec", 2100), ("validate_spec", 2100),
    ]


def test_an_agent_phase_with_no_renderer_raises_an_engine_error():
    carried = Adoption("spec", 0, "run-earlier", 1)
    workflow = Workflow(a_name(), (AgentPhase("spec", "spec_author", (), None),))
    deps = a_run(workflow, render=None, adopt=carried)

    with pytest.raises(EngineError) as caught:
        walk(deps)

    assert str(caught.value) == "phase 'spec': is an agent phase, but no prompt renderer was injected"
    assert not isinstance(caught.value, Escalated)
    assert (deps.agent_runner.calls, deps.adopt) == ([], carried)


def test_a_render_error_propagates_and_nothing_is_dispatched():
    error = EngineError("input 'card' has no value", phase="spec")
    carried = Adoption("spec", 0, "run-earlier", 1)
    workflow = Workflow(a_name(), (AgentPhase("spec", "spec_author", (), None),))
    deps = a_run(workflow, render=StubRender(fail=error), adopt=carried)

    with pytest.raises(EngineError) as caught:
        walk(deps)

    assert caught.value is error
    assert (deps.agent_runner.calls, deps.adopt) == ([], carried)


def test_a_journal_busy_from_the_runner_propagates():
    busy = JournalBusy("the journal gave up after 5 attempt(s)")
    workflow = Workflow(a_name(), (
        AgentPhase("spec", "writer", (), None),
        AgentPhase("review", "critic", (), None, on_fail=Goto("spec", 1)),
    ))
    deps = a_run(workflow, agent_runner=StubRunner(answers={"review": [busy]}))

    with pytest.raises(JournalBusy) as caught:
        walk(deps)

    assert caught.value is busy
    assert deps.agent_runner.names == ["spec", "review"]


def test_an_interrupted_limit_wait_runs_the_same_turn_again():
    runner = StubRunner(answers={
        "spec": [{"draft": 1}, LimitWaitInterrupted("spec"), {"draft": 2}],
        "validate_spec": [failed("validate_spec", "no error path")],
    })
    deps = a_run(loop_workflow(), agent_runner=runner)

    agent = walk(deps)

    assert loops(runner) == [
        ("spec", 0), ("validate_spec", 0), ("spec", 1), ("spec", 1), ("validate_spec", 1), ("plan", 0),
    ]
    assert agent.context_pool.get("spec").content == {"draft": 2}


def test_a_step_whose_slot_wait_was_interrupted_is_queued_again():
    workflow = Workflow(a_name(), (Step("a", noop, heavy=True), Step("b", noop)))
    steps = StubSteps(answers={"a": [SlotWaitInterrupted("a"), StepOutcome(ok=True, result={"a": 1})]})
    deps = a_run(workflow, steps=steps)

    agent = walk(deps)

    assert loops(steps) == [("a", 0), ("a", 0), ("b", 0)]
    assert (agent.context_pool.get("a").content, deps.warnings) == ({"a": 1}, [])


def test_an_adopted_result_is_pooled_without_dispatching():
    runner = StubAdoptingRunner(adopted=ADOPTED)
    deps = a_run(explore_then_use(), agent_runner=runner, adopt=Adoption("explore", 0, "run-earlier", 3))

    agent = walk(deps)

    assert (runner.calls, runner.adoptions) == ([], [("explore", "/w", "run-earlier", 3)])
    assert agent.context_pool.get("explore").content == {"summary": "adopted"}
    assert (deps.steps.calls[0].context["explore"], deps.adopt) == ({"summary": "adopted"}, None)


def test_an_adoption_the_runner_declines_dispatches():
    runner = StubAdoptingRunner(adopted=None)
    deps = a_run(explore_then_use(), agent_runner=runner, adopt=Adoption("explore", 0, "run-earlier", 3))

    walk(deps)

    assert (runner.names, runner.adoptions) == (["explore"], [("explore", "/w", "run-earlier", 3)])


def test_an_adopt_error_escalates():
    runner = StubAdoptingRunner(adopt_error=RuntimeError("x"))
    deps = a_run(explore_then_use(), agent_runner=runner, adopt=Adoption("explore", 0, "run-earlier", 3))

    with pytest.raises(Escalated) as caught:
        walk(deps)

    assert (caught.value.phase, caught.value.detail) == ("explore", "RuntimeError: x")
    assert runner.calls == []


def test_a_runner_without_adopt_dispatches_and_drops_the_adoption():
    deps = a_run(explore_then_use(), adopt=Adoption("explore", 0, "run-earlier", 3))

    walk(deps)

    assert (deps.agent_runner.names, deps.adopt) == (["explore"], None)


def test_a_step_turn_drops_the_carried_adoption():
    workflow = Workflow(a_name(), (Step("a", noop), AgentPhase("explore", "explorer", (), None)))
    runner = StubAdoptingRunner(adopted=ADOPTED)
    deps = a_run(workflow, agent_runner=runner, adopt=Adoption("explore", 0, "run-earlier", 3))

    walk(deps)

    assert (runner.adoptions, runner.names, deps.adopt) == ([], ["explore"], None)


def test_an_adoption_for_another_loop_is_dropped():
    runner = StubAdoptingRunner(adopted=ADOPTED)
    deps = a_run(explore_then_use(), agent_runner=runner, adopt=Adoption("explore", 1, "run-earlier", 3))

    walk(deps)

    assert (runner.adoptions, runner.names, deps.adopt) == ([], ["explore"], None)


def test_the_turn_allowance_grows_every_agent_turn():
    workflow = Workflow(a_name(), (
        AgentPhase("spec", "spec_author", ("feedback",), None, timeout=DECLARED),
        AgentPhase("validate_spec", "spec_critic", (), None, timeout=DECLARED, on_fail=Goto("spec", 1)),
        Step("a", noop),
        AgentPhase("review", "reviewer", (), None, timeout=timedelta(seconds=2700)),
    ))
    deps = a_run(workflow, agent_runner=critic_fails("validate_spec", "validate_spec blocks"), turn_allowance=600.0)

    walk(deps)

    assert timeouts(deps.agent_runner) == [
        ("spec", 2700), ("validate_spec", 2700), ("spec", 2700), ("validate_spec", 2700), ("review", 3300),
    ]
    assert timeouts(deps.steps) == [("a", STEP_TIMEOUT)]


@pytest.mark.parametrize("plan_found, step_loops, agent_loops, skipped, pooled", [
    pytest.param(
        True,
        [("worktree", 0), ("mark_in_progress", 0), ("plan_check", 0), ("docs_commit", 0), ("verify", 0),
         ("mark_done", 0)],
        [("explore", 0), ("implement", 0), ("review", 0)],
        ["spec", "validate_spec", "plan", "validate_plan", "mark_validated"],
        ["subtask", "worktree", "explore", "mark_in_progress", "plan_check", "docs_commit", "implement", "review",
         "verify", "mark_done"],
        id="plan found",
    ),
    pytest.param(
        False,
        [("worktree", 0), ("mark_in_progress", 0), ("plan_check", 0), ("mark_validated", 0), ("docs_commit", 0),
         ("verify", 0), ("mark_done", 0)],
        [("explore", 0), ("spec", 0), ("validate_spec", 0), ("spec", 1), ("validate_spec", 1), ("plan", 0),
         ("validate_plan", 0), ("implement", 0), ("review", 0)],
        [],
        ["subtask", "worktree", "explore", "mark_in_progress", "plan_check", "spec", "validate_spec", "plan",
         "validate_plan", "mark_validated", "docs_commit", "implement", "review", "verify", "mark_done"],
        id="no plan",
    ),
])
def test_a_task_shaped_workflow_walks_as_before(plan_found, step_loops, agent_loops, skipped, pooled):
    steps = StubSteps(answers={"plan_check": StepOutcome(ok=True, result={}, skip_to="docs_commit")} if plan_found else {})
    runner = StubRunner(answers={} if plan_found else {"validate_spec": [failed("validate_spec", "validate_spec blocks")]})
    deps = a_run(task_shaped(), steps=steps, agent_runner=runner)

    agent = walk(deps)

    assert loops(deps.steps) == step_loops
    assert loops(deps.agent_runner) == agent_loops
    assert deps.skipped == skipped
    assert pool_ids(agent) == pooled


def gate_fails(detail: str) -> StepOutcome:
    return StepOutcome(ok=False, detail=detail, gate_failed=True)


def fix_loop(max_loops: int) -> Workflow:
    return Workflow(a_name(), (
        AgentPhase("fix", "fixer", ("feedback",), None, timeout=DECLARED),
        Step("recheck", noop, on_fail=Goto("fix", max_loops)),
        AgentPhase("after", "reviewer", (), None, timeout=DECLARED),
    ))


def test_a_steps_gate_failure_loops_back_with_feedback():
    deps = a_run(fix_loop(2), steps=StubSteps(answers={"recheck": [gate_fails("found 1")]}))

    agent = walk(deps)

    assert loops(deps.agent_runner) == [("fix", 0), ("fix", 1), ("after", 0)]
    assert loops(deps.steps) == [("recheck", 0), ("recheck", 1)]
    assert deps.render.seen == [
        ("fix", []), ("fix", [{"for": "fix", "from": "recheck", "detail": "found 1"}]), ("after", []),
    ]
    assert pool_ids(agent) == ["subtask", "fix", "recheck", "after"]


def test_a_steps_gate_failure_escalates_at_the_cap():
    failures = [gate_fails("found 1"), gate_fails("found 2"), gate_fails("found 3")]
    deps = a_run(fix_loop(2), steps=StubSteps(answers={"recheck": failures}))

    with pytest.raises(Escalated) as caught:
        walk(deps)

    assert (caught.value.phase, caught.value.detail, caught.value.result) == ("recheck", "found 3", None)
    assert loops(deps.agent_runner) == [("fix", 0), ("fix", 1), ("fix", 2)]
    assert loops(deps.steps) == [("recheck", 0), ("recheck", 1), ("recheck", 2)]


def test_a_step_that_raises_escalates_though_it_has_on_fail():
    deps = a_run(fix_loop(2), steps=StubSteps(answers={"recheck": StepOutcome(ok=False, detail="CheckError: broken")}))

    with pytest.raises(Escalated) as caught:
        walk(deps)

    assert (caught.value.phase, caught.value.detail) == ("recheck", "CheckError: broken")
    assert deps.agent_runner.names == ["fix"]


def test_the_phase_after_a_passing_looping_step_starts_at_loop_0():
    workflow = Workflow(a_name(), (
        AgentPhase("fix", "fixer", ("feedback",), None, timeout=DECLARED),
        Step("recheck", noop, on_fail=Goto("fix", 2), when=always, skip_to="last"),
        AgentPhase("between", "reviewer", (), None, timeout=DECLARED),
        AgentPhase("last", "reviewer", (), None, timeout=DECLARED),
    ))
    answers = [gate_fails("found 1"), StepOutcome(ok=True, result={}, skip_to="last")]
    deps = a_run(workflow, steps=StubSteps(answers={"recheck": answers}))

    walk(deps)

    assert loops(deps.agent_runner) == [("fix", 0), ("fix", 1), ("last", 0)]
    assert loops(deps.steps) == [("recheck", 0), ("recheck", 1)]
    assert deps.skipped == ["between"]


def advisory_then_step(blocks: bool = False) -> Workflow:
    return Workflow(a_name(), (AgentPhase("security", "security", (), None, blocks=blocks), Step("b", noop)))


@pytest.mark.parametrize("given, warning", [
    pytest.param(lambda: {"agent_runner": StubRunner(answers={"security": [failed("security", "bad answer")]})},
                 "advisory step 'security' failed: bad answer", id="a bad answer"),
    pytest.param(lambda: {"agent_runner": StubRunner(answers={"security": [RuntimeError("boom")]})},
                 "advisory step 'security' failed: RuntimeError: boom", id="a runner error"),
    pytest.param(lambda: {"render": StubRender(fail=RuntimeError("boom"))},
                 "advisory step 'security' failed: RuntimeError: boom", id="a render that raises"),
])
def test_an_advisory_agent_phase_that_fails_queues_the_next_turn(given, warning):
    deps = a_run(advisory_then_step(), **given())

    agent = walk(deps)

    assert (deps.steps.names, deps.warnings, "security" in pool_ids(agent)) == (["b"], [warning], False)


def test_a_blocking_agent_phase_that_fails_still_escalates():
    deps = a_run(advisory_then_step(blocks=True),
                 agent_runner=StubRunner(answers={"security": [failed("security", "bad answer")]}))

    with pytest.raises(Escalated) as caught:
        walk(deps)

    assert (caught.value.phase, caught.value.detail, deps.steps.names, deps.warnings) == ("security", "bad answer", [], [])


def test_an_advisory_agent_phase_that_passes_is_pooled():
    deps = a_run(advisory_then_step(), agent_runner=StubRunner(answers={"security": [{"findings": []}]}))

    agent = walk(deps)

    assert (agent.context_pool.get("security").content, deps.steps.names, deps.warnings) == ({"findings": []}, ["b"], [])


def test_an_advisory_agent_phase_lets_a_busy_journal_through():
    busy = JournalBusy("the journal gave up after 5 attempt(s)")
    deps = a_run(advisory_then_step(), agent_runner=StubRunner(answers={"security": [busy]}))

    with pytest.raises(JournalBusy) as caught:
        walk(deps)

    assert (caught.value is busy, deps.warnings, deps.steps.names) == (True, [], [])


def test_an_advisory_agent_phase_runs_again_after_an_interrupted_limit_wait():
    runner = StubRunner(answers={"security": [LimitWaitInterrupted("security"), {"findings": []}]})
    deps = a_run(advisory_then_step(), agent_runner=runner)

    agent = walk(deps)

    assert (runner.names, deps.warnings, agent.context_pool.get("security").content) == (
        ["security", "security"], [], {"findings": []})
