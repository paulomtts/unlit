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

from unlit.modules.workflow.adapters.pool_codec import PoolCodec
from unlit.modules.workflow.adapters.workflow_compiler import STEP_TIMEOUT, Compiled, WorkflowCompiler
from unlit.modules.workflow.domain.adoption import Adoption
from unlit.modules.workflow.domain.errors import EngineError, Escalated, JournalBusy, WorkflowError
from unlit.modules.workflow.domain.phases import AgentPhase, Goto, Step, Workflow
from unlit.modules.workflow.domain.prompt import RenderedPrompt
from unlit.modules.workflow.domain.run_state import RunDeps, current_run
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
    exception; a phase with no answer gets `StepOutcome(ok=True, result={})`."""

    answers: dict[str, Any] = field(default_factory=dict)
    calls: list[Call] = field(default_factory=list)
    agent: Any = None

    def run(self, phase, table):
        self.calls.append(Call(phase, dict(table), current_turn(self.agent)))
        answer = self.answers.get(phase.name, StepOutcome(ok=True, result={}))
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

    assert (first.tool is compiled.step_phase, first.kwargs, first.timeout) == (True, {"phase": "a", "loop": 0}, 3600)
    assert STEP_TIMEOUT == 3600
    assert (nxt.tool is compiled.agent_phase, nxt.kwargs, nxt.timeout) == (True, {"phase": "b", "loop": 2}, 2400)
    assert compiled.after("b", 0) is None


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
