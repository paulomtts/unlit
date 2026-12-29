import asyncio
from collections.abc import Callable, Sequence
from contextvars import copy_context
from functools import partial
from pathlib import Path

from unlit.kernel.logic.short_id import short_id
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.collect_outcomes import collect_outcomes
from unlit.modules.runs.application.logic.lane_slot import takes_a_slot
from unlit.modules.runs.application.ports.graph_runner import GraphNode, GraphRunner, NodeWork
from unlit.modules.runs.application.services.lane_service import LaneService
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
from unlit.modules.runs.domain.lane import LaneEscalated, LaneOutcome
from unlit.modules.runs.domain.supervisor_plan import SupervisorPlan


class SuperviseService:
    """Runs a milestone's lanes as a graph through `graph`, each story's lane being `lane`'s, and folds what the lanes
    did into one outcome per lane.

    A lane that drives subtasks or builds a merged base alone holds a concurrency slot for its whole run and runs on a
    worker thread, so every other lane keeps moving; it waits for its slot only once every blocker answered, so a chain
    never holds a slot while it waits. On slots handed in, which another run may hold for hours, a stop that fires ends
    the wait: the lane then runs without a slot, on the loop, only to record that it stopped. A story with nothing left
    answers its tip without a slot. A worker thread cannot be stopped, so when the graph is killed or cancelled the
    run's stop is aborted, which kills what the lanes' agents started, and `supervise` ends only once every lane's
    thread has returned, a further cancellation not shortening the wait. A lane's slot is released when its thread
    returns. A watch handed to `supervise` reaches every lane, and the first lane that escalates settles it on its own
    thread before its exception reaches the graph. Construction does nothing.
    """

    def __init__(self, graph: GraphRunner, lane: LaneService) -> None:
        self._graph = graph
        self._lane = lane

    async def supervise(
        self,
        plan: SupervisorPlan,
        *,
        repo_dir: Path,
        commands: Sequence[str],
        allow_no_verification: bool,
        task_digest: str,
        max_concurrent: int,
        stop: StopSignal,
        slots: asyncio.Semaphore | None = None,
        watch: PlanWatchService | None = None,
    ) -> list[LaneOutcome]:
        """Run every story of `plan` as one graph node and answer the lanes' outcomes.

        The slots are `slots` when given, used as is, so calls handed the same one share one budget and `max_concurrent`
        sizes nothing; else a new semaphore of `max_concurrent` for this call. Each story of `plan.stories`, in census
        order, is a node: its blockers are `plan.roots[story.id].blockers` in their order, and its answer, the branch
        its lane answers, is forwarded to its dependents as `tip_<short id>`. A story missing from `plan.roots` raises
        `KeyError` before the graph runs and before any lane. A story that takes a slot (`takes_a_slot`) runs its lane
        under a slot on a worker thread; any other runs it on the loop with no slot. A lane's exceptions pass to the
        graph unchanged: an escalated or stopped lane keeps only the stories that depend on it, directly or not, from
        starting, and every other story still starts and runs. A pause, a cancel or an unexpected lane error fires the
        run's stop, which ends the lanes that have not finished as `stopped`. A lane's `BaseException` that is not an
        `Exception`, or a cancellation, propagates from here with nothing collected, after `stop.abort()` and the
        return of every lane's thread.

        `watch`, when given, is handed to every lane of the call, the same one whether the lane runs under a slot, on
        the loop, or on the loop after a stop ended its wait for a slot. A lane that raises `LaneEscalated`, a base-only
        lane included, calls `watch.settle()` on its own thread before the exception goes on to the graph unchanged, so
        no lane yields for drift afterwards; no other ending settles it, and `supervise` itself never picks, replans or
        settles. A lane that yields ends as any stopped lane: it keeps only its dependents from starting and does not
        fire the run's stop. Every card in hand ends before `supervise` returns. The wait for a slot does not ask the
        watch. Without a watch every lane is called with `watch=None` and nothing is settled.

        Every lane of one call shares one `finished` mapping, never shared with another call. The answer is
        `collect_outcomes` over the stories whose node answered, the graph's errors in the order raised, and `finished`.
        """
        budget = asyncio.Semaphore(max_concurrent) if slots is None else slots
        finished: dict[str, LaneOutcome] = {}
        threads: list[asyncio.Future[str]] = []
        shared_stop = None if slots is None else stop
        nodes: list[GraphNode] = []
        for story in plan.stories:
            blockers = plan.roots[story.id].blockers
            lane: Callable[[], str] = partial(
                self._lane.run, story, plan=plan, repo_dir=repo_dir, commands=commands,
                allow_no_verification=allow_no_verification, task_digest=task_digest, stop=stop, finished=finished,
                watch=watch,
            )
            if watch is not None:
                lane = _settling(lane, watch)
            work = _slotted(lane, budget, threads, shared_stop) if takes_a_slot(story, plan) else _on_the_loop(lane)
            nodes.append(GraphNode(id=story.id, blockers=blockers, work=work, forward_as=f"tip_{short_id(story.id)}"))
        try:
            run = await self._graph.run(nodes)
        except BaseException:
            stop.abort()
            await _returned(threads)
            raise
        return collect_outcomes(plan, run.succeeded, run.errors, finished)


def _on_the_loop(lane: Callable[[], str]) -> NodeWork:
    async def work(**tips: str) -> str:
        return lane()

    return work


def _settling(lane: Callable[[], str], watch: PlanWatchService) -> Callable[[], str]:
    def settling() -> str:
        try:
            return lane()
        except LaneEscalated:
            watch.settle()
            raise

    return settling


class _SlotWait:
    """Registered with a stop while a lane waits for its slot: the stop's pause ends the wait."""

    def __init__(self, waiting: asyncio.Task[object]) -> None:
        self._waiting = waiting

    def pause(self) -> None:
        self._waiting.get_loop().call_soon_threadsafe(self._waiting.cancel)


def _slotted(
    lane: Callable[[], str], slots: asyncio.Semaphore, threads: list[asyncio.Future[str]], stop: StopSignal | None,
) -> NodeWork:
    async def work(**tips: str) -> str:
        if stop is None:
            await slots.acquire()
        elif not await _slot_unless_stopped(slots, stop):
            return lane()
        thread = asyncio.get_running_loop().run_in_executor(None, copy_context().run, lane)
        thread.add_done_callback(lambda _: slots.release())
        threads.append(thread)
        return await asyncio.shield(thread)

    return work


async def _slot_unless_stopped(slots: asyncio.Semaphore, stop: StopSignal) -> bool:
    acquiring = asyncio.ensure_future(slots.acquire())
    waiter = _SlotWait(acquiring)
    stop.register(waiter)
    try:
        await asyncio.wait({acquiring})
    except asyncio.CancelledError:
        if not acquiring.cancel() and not acquiring.cancelled():
            slots.release()
        raise
    finally:
        stop.unregister(waiter)
    return not acquiring.cancelled()


async def _returned(threads: Sequence[asyncio.Future[str]]) -> None:
    while pending := [thread for thread in threads if not thread.done()]:
        try:
            await asyncio.wait(pending)
        except asyncio.CancelledError:
            continue
    for thread in threads:
        if not thread.cancelled():
            thread.exception()
