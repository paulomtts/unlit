"""One subtask walked on `pygents`: one agent, the workflow compiled into its two tools, its run consumed to the end."""

import asyncio
import contextlib
from collections.abc import Callable
from functools import partial

from pygents import Agent, AgentRegistry, ContextPool, ContextQueue
from pygents.errors import UnregisteredAgentError

from unlit.modules.workflow.adapters.checkpoint_hooks import CheckpointHooks
from unlit.modules.workflow.adapters.current_run import current_run
from unlit.modules.workflow.adapters.pool_codec import PoolCodec
from unlit.modules.workflow.adapters.workflow_compiler import WorkflowCompiler
from unlit.modules.workflow.application.ports.subtask_engine import SubtaskEngine
from unlit.modules.workflow.domain.context_codec import SKIPPED, SUBTASK, ContextCodec
from unlit.modules.workflow.domain.errors import EngineError, Escalated, JournalBusy, Parked
from unlit.modules.workflow.domain.run_state import RunDeps
from unlit.modules.workflow.domain.subtask_summary import SubtaskSummary
from unlit.modules.workflow.domain.walk_plan import WalkPlan


class PygentsEngine(SubtaskEngine):
    """Walks one subtask on a `pygents` agent tagged `subtask`, so the checkpoint hooks save it before every turn and
    park it at a stop."""

    def walk(self, plan: WalkPlan) -> SubtaskSummary:
        """Walk the subtask as `SubtaskEngine.walk` states, under its own `asyncio.run` on the calling thread: a caller
        that runs an event loop calls it from a worker thread.

        The workflow is compiled with `plan.launcher_timeout` and the compilation set on `plan.deps.compiled`. A fresh
        agent is named `plan.agent_name`, seeded with `plan.binding` and handed the first turn, grown by
        `plan.deps.turn_allowance`; a saved agent is rebuilt from `plan.saved_agent` and resumed, so a pause it was
        saved with does not hold. The run's stop, when set, is registered with the agent for the run's life. The walk's
        results are every pooled phase result, decoded; its skipped phases and warnings are `plan.deps`'. A parked agent
        ends `stopped` before its next phase with no further checkpoint; an escalation ends `escalated`, carrying the
        failed phase's own result when it has one, after an `escalated` checkpoint; any other `Exception` ends
        `escalated` at the running phase (`"?"` before any) with `"<class>: <text>"`, after an `escalated`
        checkpoint; a clean run saves a `done` checkpoint, then records the status `done`. A `JournalBusy` from any
        write of the walk, inside the run or after it, triggers the run's stop when it has one and propagates with
        nothing more written. An abort of the run's stop cancels the walk where it waits, killing what its turn started
        as a cancelled bridge call does: `asyncio.CancelledError` is raised once the turn's thread has returned, with
        nothing more written.
        """
        return asyncio.run(self._walk(plan))

    @staticmethod
    def forget(name: str) -> None:
        """Free `name` in `pygents`' process-wide agent registry so it can be used again. A name that is not registered
        is no error; any other error propagates."""
        with contextlib.suppress(UnregisteredAgentError):
            AgentRegistry.unregister(name)

    async def _walk(self, plan: WalkPlan) -> SubtaskSummary:
        deps = plan.deps
        compiled = WorkflowCompiler.compile_workflow(deps.workflow, launcher_timeout=plan.launcher_timeout)
        deps.compiled = compiled
        if plan.stale_name is not None:
            PygentsEngine.forget(plan.stale_name)
        if plan.saved_agent is None:
            agent = Agent(
                plan.agent_name,
                deps.workflow.name,
                [compiled.agent_phase, compiled.step_phase],
                context_pool=ContextPool(),
                context_queue=ContextQueue(limit=10),
                tags=["subtask"],
            )
        else:
            agent = Agent.from_dict(dict(plan.saved_agent))
            agent.resume()
        try:
            if plan.saved_agent is None:
                await agent.context_pool.add(PoolCodec.seed_item(plan.binding))
                await agent.put(compiled.first_turn(deps.turn_allowance))
            return await PygentsEngine._run(agent, deps)
        finally:
            PygentsEngine.forget(agent.name)

    @staticmethod
    async def _run(agent: Agent, deps: RunDeps) -> SubtaskSummary:
        summary = SubtaskSummary()
        token = current_run.set(deps)
        withdraw: Callable[[], None] | None = None
        try:
            try:
                if deps.stop is not None:
                    deps.stop.register(agent)
                    walking = asyncio.current_task()
                    if walking is not None:
                        withdraw = deps.stop.on_abort(partial(walking.get_loop().call_soon_threadsafe, walking.cancel))
                async for _ in agent.run():
                    pass
            except Parked as parked:
                PygentsEngine._collect(agent, deps, summary)
                return deps.steps.stop(summary, parked.before_phase)
            except Escalated as escalated:
                PygentsEngine._collect(agent, deps, summary)
                if escalated.result is not None:
                    summary.results[escalated.phase] = escalated.result
                CheckpointHooks.save(agent, "escalated")
                return deps.steps.escalate(summary, escalated.phase, escalated.detail)
            except (EngineError, JournalBusy):
                raise
            except Exception as error:
                PygentsEngine._collect(agent, deps, summary)
                CheckpointHooks.save(agent, "escalated")
                return deps.steps.escalate(summary, deps.running or "?", f"{type(error).__name__}: {error}")
            else:
                PygentsEngine._collect(agent, deps, summary)
                CheckpointHooks.save(agent, "done")
                deps.steps.record_status(summary.status)
                return summary
            finally:
                if withdraw is not None:
                    withdraw()
                if deps.stop is not None:
                    deps.stop.unregister(agent)
                current_run.reset(token)
        except JournalBusy:
            if deps.stop is not None:
                deps.stop.trigger(deps.story_id)
            raise

    @staticmethod
    def _collect(agent: Agent, deps: RunDeps, summary: SubtaskSummary) -> None:
        summary.results = {
            item.id: ContextCodec.decode(item.content)
            for item in agent.context_pool.items
            if item.id not in (SUBTASK, SKIPPED)
        }
        summary.skipped = list(deps.skipped)
        summary.warnings = list(deps.warnings)
