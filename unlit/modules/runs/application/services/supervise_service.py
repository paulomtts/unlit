import asyncio
from collections.abc import Callable, Sequence
from functools import partial
from pathlib import Path

from unlit.kernel.logic.short_id import short_id
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.collect_outcomes import collect_outcomes
from unlit.modules.runs.application.logic.lane_slot import takes_a_slot
from unlit.modules.runs.application.ports.graph_runner import GraphNode, GraphRunner, NodeWork
from unlit.modules.runs.application.services.lane_service import LaneService
from unlit.modules.runs.domain.lane import LaneOutcome
from unlit.modules.runs.domain.supervisor_plan import SupervisorPlan


class SuperviseService:
    """Runs a milestone's lanes as a graph through `graph`, each story's lane being `lane`'s, and folds what the lanes
    did into one outcome per lane.

    A lane that drives subtasks or builds a merged base alone holds a concurrency slot for its whole run and runs on a
    worker thread, so every other lane keeps moving; it waits for its slot only once every blocker answered, so a chain
    never holds a slot while it waits. A story with nothing left answers its tip without a slot. A worker thread cannot
    be stopped: when the graph is killed or cancelled, `supervise` ends at once and does not wait for a lane's thread,
    which runs on to its next stop check or its end. Construction does nothing.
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
    ) -> list[LaneOutcome]:
        """Run every story of `plan` as one graph node and answer the lanes' outcomes.

        The slots are `slots` when given, used as is, so calls handed the same one share one budget and `max_concurrent`
        sizes nothing; else a new semaphore of `max_concurrent` for this call. Each story of `plan.stories`, in census
        order, is a node: its blockers are `plan.roots[story.id].blockers` in their order, and its answer, the branch
        its lane answers, is forwarded to its dependents as `tip_<short id>`. A story missing from `plan.roots` raises
        `KeyError` before the graph runs and before any lane. A story that takes a slot (`takes_a_slot`) runs its lane
        under a slot on a worker thread; any other runs it on the loop with no slot. A lane's exceptions pass to the
        graph unchanged: an escalation or a stop keeps every story behind it from starting, and a lane's
        `BaseException` that is not an `Exception`, or a cancellation, propagates from here with nothing collected.

        Every lane of one call shares one `finished` mapping, never shared with another call. The answer is
        `collect_outcomes` over the stories whose node answered, the graph's errors in the order raised, and `finished`.
        """
        budget = asyncio.Semaphore(max_concurrent) if slots is None else slots
        finished: dict[str, LaneOutcome] = {}
        nodes: list[GraphNode] = []
        for story in plan.stories:
            blockers = plan.roots[story.id].blockers
            lane = partial(
                self._lane.run, story, plan=plan, repo_dir=repo_dir, commands=commands,
                allow_no_verification=allow_no_verification, task_digest=task_digest, stop=stop, finished=finished,
            )
            work = _slotted(lane, budget) if takes_a_slot(story, plan) else _on_the_loop(lane)
            nodes.append(GraphNode(id=story.id, blockers=blockers, work=work, forward_as=f"tip_{short_id(story.id)}"))
        run = await self._graph.run(nodes)
        return collect_outcomes(plan, run.succeeded, run.errors, finished)


def _on_the_loop(lane: Callable[[], str]) -> NodeWork:
    async def work(**tips: str) -> str:
        return lane()

    return work


def _slotted(lane: Callable[[], str], slots: asyncio.Semaphore) -> NodeWork:
    async def work(**tips: str) -> str:
        async with slots:
            return await asyncio.to_thread(lane)

    return work
