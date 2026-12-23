"""A declared workflow as two `pygents` tools, `agent_phase` and `step_phase`, and the turns that drive them.

A turn names one of the two tools and carries only `{"phase": <name>, "loop": <count>}`; the tools read everything else
from the running subtask's `RunDeps` (`current_run`).
"""

import dataclasses
import threading
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, ClassVar

from pygents import ContextItem, ContextPool, ContextQueue, Turn, tool

from unlit.modules.workflow.adapters.current_run import current_run
from unlit.modules.workflow.adapters.pool_codec import PoolCodec
from unlit.modules.workflow.adapters.subprocess_command_runner import VERIFY_TIMEOUT
from unlit.modules.workflow.adapters.thread_bridge import ThreadBridge
from unlit.modules.workflow.domain.context_codec import ContextCodec
from unlit.modules.workflow.domain.errors import (
    AgentPhaseFailed,
    AnswerMissing,
    EngineError,
    Escalated,
    JournalBusy,
    LimitWaitInterrupted,
)
from unlit.modules.workflow.domain.phases import AgentPhase, Workflow
from unlit.modules.workflow.domain.run_state import RunDeps

STEP_COMMANDS = 8
"""How many verification commands, each running to `VERIFY_TIMEOUT`, a step turn outlasts."""
STEP_MARGIN = 600.0
"""Seconds a step turn gets beyond its commands' timeouts, for the work around them."""
STEP_TIMEOUT = VERIFY_TIMEOUT * STEP_COMMANDS + STEP_MARGIN
"""A step turn's timeout, in seconds: more than `STEP_COMMANDS` commands can take, so a command's own timeout fires
first and reads as a red result."""


@dataclass(frozen=True)
class Compiled:
    """One workflow's two registered tools, and the turns that drive them.

    `launcher_timeout` gives the run's launcher seconds for an agent phase, by name; `None` keeps the declared timeouts.
    """

    workflow: Workflow
    agent_phase: Any
    step_phase: Any
    launcher_timeout: Callable[[str], float] | None = None

    def turn_for(self, name: str, loop: int, allowance: float = 0.0) -> Turn:
        """The turn of phase `name` at `loop`, its kwargs `{"phase": name, "loop": loop}`.

        An agent phase's turn runs `agent_phase` with the phase's `turn_timeout` of `launcher_timeout(name)` (none when
        `launcher_timeout` is not set) and `allowance`; `launcher_timeout` is asked for agent phases only. A step's turn
        runs `step_phase` with `STEP_TIMEOUT`, whatever `allowance` is. A name not in the workflow raises
        `WorkflowError`.
        """
        p = self.workflow.phase(name)
        kwargs = {"phase": name, "loop": loop}
        if not isinstance(p, AgentPhase):
            return Turn(self.step_phase, timeout=STEP_TIMEOUT, kwargs=kwargs)
        launcher = self.launcher_timeout(name) if self.launcher_timeout is not None else None
        return Turn(self.agent_phase, timeout=p.turn_timeout(launcher, allowance), kwargs=kwargs)

    def first_turn(self, allowance: float = 0.0) -> Turn:
        """The turn of the first declared phase, at loop 0."""
        return self.turn_for(self.workflow.phases[0].name, 0, allowance)

    def after(self, name: str, loop: int, allowance: float = 0.0) -> Turn | None:
        """The turn of the phase declared after `name`, at `loop`; `None` after the last phase."""
        names = self.workflow.phase_names
        index = names.index(name)
        return self.turn_for(names[index + 1], loop, allowance) if index + 1 < len(names) else None


class WorkflowCompiler:
    """Compiles a declared workflow into its two registered tools, once per `(name, digest)` in the process."""

    _compiled: ClassVar[dict[tuple[str, str], Compiled]] = {}
    _lock = threading.Lock()

    @staticmethod
    def compile_workflow(workflow: Workflow, *, launcher_timeout: Callable[[str], float] | None = None) -> Compiled:
        """`workflow`'s compilation.

        It is built at most once per `(workflow.name, workflow.digest())` in the process, under a lock, so callers
        compiling one workflow at once get the same object; its tools are registered with `pygents` as
        `agent_phase_<name>_<digest[:8]>` and `step_phase_<name>_<digest[:8]>`. With `launcher_timeout`, the result is a
        new `Compiled` over the same workflow and tools carrying it; the cached compilation never does.
        """
        key = (workflow.name, workflow.digest())
        with WorkflowCompiler._lock:
            compiled = WorkflowCompiler._compiled.get(key)
            if compiled is None:
                compiled = WorkflowCompiler._compiled[key] = WorkflowCompiler._build(workflow, key[1][:8])
        if launcher_timeout is None:
            return compiled
        return dataclasses.replace(compiled, launcher_timeout=launcher_timeout)

    @staticmethod
    def _enter(phase: str) -> RunDeps:
        """The running subtask's `RunDeps`, its `running` set to `phase`."""
        deps = current_run.get()
        deps.running = phase
        return deps

    @staticmethod
    async def _against_cut_ref(deps: RunDeps, phase: Any, table: dict[str, Any]) -> dict[str, Any]:
        """`table` as the prompt of `phase` reads it: when the phase takes `base_branch` and the run has a `cut_ref`, a
        copy whose `base` is the ref the subtask's branch is cut from."""
        if deps.cut_ref is None or "base_branch" not in phase.inputs:
            return table
        return {**table, "base": await ThreadBridge.call_step(deps.cut_ref, {"base": table["base"]})}

    @staticmethod
    async def _rendered(deps: RunDeps, phase: Any, table: dict[str, Any]) -> Any:
        """The prompt of the agent phase `phase`, rendered by the run's renderer from `table` as `phase` reads it."""
        return deps.render(phase, await WorkflowCompiler._against_cut_ref(deps, phase, table))

    @staticmethod
    async def _rendered_or_escalated(deps: RunDeps, phase: Any, table: dict[str, Any]) -> Any:
        """The prompt of the agent phase `phase`, as `_rendered` gives it; an `AnswerMissing`, an input reading a step's
        answer the walk has not pooled, raises `Escalated` at `phase` with the detail `AnswerMissing: <message>`
        instead. Any other error propagates."""
        try:
            return await WorkflowCompiler._rendered(deps, phase, table)
        except AnswerMissing as error:
            raise Escalated(phase.name, f"{type(error).__name__}: {error}") from error

    @staticmethod
    async def _result(deps: RunDeps, runner: Any, phase: Any, loop: int, table: dict[str, Any], rendered: Any) -> Any:
        """The result of the agent phase `phase` at `loop`: the adopted result when the run carries an adoption of it and
        `runner` adopts it, else what `runner` runs from `table` and `rendered`."""
        adoption = deps.take_adoption(phase.name, loop)
        adopt = getattr(runner, "adopt", None)
        adopted = None
        if adoption is not None and adopt is not None:
            adopted = await ThreadBridge.call_step(
                adopt, {"phase": phase, "context": table, "source_run": adoption.source_run, "floor": adoption.floor})
        if adopted is not None:
            return adopted.result
        return await ThreadBridge.call_agent(runner.run, phase, table, rendered)

    @staticmethod
    def _rename(fn: Any, name: str) -> None:
        """Name `fn` `name`, as both `__name__` and `__qualname__`."""
        fn.__name__ = name
        fn.__qualname__ = name

    @staticmethod
    def _build(workflow: Workflow, suffix: str) -> Compiled:
        """`workflow`'s two tools, registered under names ending in `suffix`."""
        own: dict[str, Compiled] = {}
        fresh_loop_after = workflow.fresh_loop_after()

        async def agent_phase(phase: str, loop: int, pool: ContextPool, memory: ContextQueue):
            """Run the agent phase `phase` through the run's agent runner, or adopt its recorded result; pool the result
            and queue the next turn, a loop back with feedback, or the same turn again.

            A phase that does not block never stops the walk: when its render, run or adoption fails, the warning
            `advisory step '<phase>' failed: <detail>` (an `AgentPhaseFailed`'s detail, else `<class>: <text>`) is
            appended to the run's warnings, nothing is pooled, no loop back is taken and the next turn is queued. For
            every phase a busy journal propagates, an interrupted limit wait queues the same turn again and a
            `BaseException` that is not an `Exception` propagates. A phase that blocks escalates when its render raises
            `AnswerMissing`: it reads the answer of a step the walk has not pooled (one skipped, one that does not block
            and failed, or one only another walk runs); any other error of its render propagates.
            """
            deps = WorkflowCompiler._enter(phase)
            compiled = deps.compiled or own["compiled"]
            p = deps.workflow.phase(phase)
            runner = deps.agent_runner
            if runner is None:
                raise EngineError("is an agent phase, but no agent runner was injected", phase=phase)
            if deps.render is None:
                raise EngineError("is an agent phase, but no prompt renderer was injected", phase=phase)
            table = PoolCodec.binding_table(pool, memory, phase)
            if not p.blocks:
                warning: str | None = None
                result: Any = None
                try:
                    rendered = await WorkflowCompiler._rendered(deps, p, table)
                    result = await WorkflowCompiler._result(deps, runner, p, loop, table, rendered)
                except JournalBusy:
                    raise
                except LimitWaitInterrupted:
                    yield compiled.turn_for(phase, loop, deps.turn_allowance)
                    return
                except AgentPhaseFailed as failed:
                    warning = failed.detail
                except Exception as error:
                    warning = f"{type(error).__name__}: {error}"
                if warning is None:
                    yield ContextItem(id=phase, description=f"{phase} result", content=ContextCodec.encode(result))
                else:
                    deps.warnings.append(f"advisory step '{phase}' failed: {warning}")
                nxt = compiled.after(phase, 0 if phase in fresh_loop_after else loop, deps.turn_allowance)
                if nxt is not None:
                    yield nxt
                return
            rendered = await WorkflowCompiler._rendered_or_escalated(deps, p, table)
            try:
                result = await WorkflowCompiler._result(deps, runner, p, loop, table, rendered)
            except JournalBusy:
                raise
            except AgentPhaseFailed as failure:
                goto = p.loop_back(loop)
                if goto is not None:
                    yield ContextItem(content={"for": goto.phase, "from": phase, "detail": failure.detail})
                    yield compiled.turn_for(goto.phase, loop + 1, deps.turn_allowance)
                    return
                raise Escalated(phase, failure.detail, result=failure.result) from failure
            except LimitWaitInterrupted:
                yield compiled.turn_for(phase, loop, deps.turn_allowance)
                return
            except Exception as error:
                raise Escalated(phase, f"{type(error).__name__}: {error}") from error
            yield ContextItem(id=phase, description=f"{phase} result", content=ContextCodec.encode(result))
            nxt = compiled.after(phase, 0 if phase in fresh_loop_after else loop, deps.turn_allowance)
            if nxt is not None:
                yield nxt

        async def step_phase(phase: str, loop: int, pool: ContextPool):
            """Run the step `phase` through the run's step runner; pool its result and queue the next turn.

            A gate failure with a loop left goes back to the step's `on_fail` with feedback; any other failure escalates,
            or warns when the step is best effort. The turn after a passing step that is in `fresh_loop_after` starts at
            loop 0. A step whose slot wait a stop interrupted (`LimitWaitInterrupted`) queues the same turn again, with
            the same loop, adding no warning and no context, so a stopped walk parks before it and a resume runs it.
            """
            deps = WorkflowCompiler._enter(phase)
            compiled = deps.compiled or own["compiled"]
            if deps.steps is None:
                raise EngineError("is a deterministic phase, but no step runner was injected", phase=phase)
            deps.take_adoption(phase, loop)
            p = deps.workflow.phase(phase)
            table = PoolCodec.binding_table(pool, ContextQueue(limit=1), phase)
            try:
                outcome = await ThreadBridge.call_step(deps.steps.run, {"phase": p, "table": table})
            except LimitWaitInterrupted:
                yield compiled.turn_for(phase, loop, deps.turn_allowance)
                return
            deps.warnings.extend(outcome.warnings)
            next_loop = loop
            if not outcome.ok:
                goto = p.loop_back(loop) if outcome.gate_failed else None
                if goto is not None:
                    yield ContextItem(content={"for": goto.phase, "from": phase, "detail": outcome.detail})
                    yield compiled.turn_for(goto.phase, loop + 1, deps.turn_allowance)
                    return
                if not p.best_effort:
                    raise Escalated(phase, outcome.detail)
                deps.warnings.append(f"best-effort phase {phase!r} failed: {outcome.detail}")
            else:
                yield ContextItem(id=phase, description=f"{phase} result", content=ContextCodec.encode(outcome.result))
                next_loop = 0 if phase in fresh_loop_after else loop
                if outcome.skip_to is not None:
                    deps.skipped.extend(compiled.workflow.skipped_between(phase, outcome.skip_to))
                    yield compiled.turn_for(outcome.skip_to, next_loop, deps.turn_allowance)
                    return
            nxt = compiled.after(phase, next_loop, deps.turn_allowance)
            if nxt is not None:
                yield nxt

        WorkflowCompiler._rename(agent_phase, f"agent_phase_{workflow.name}_{suffix}")
        WorkflowCompiler._rename(step_phase, f"step_phase_{workflow.name}_{suffix}")
        compiled = own["compiled"] = Compiled(workflow, tool(agent_phase), tool(step_phase))
        return compiled
