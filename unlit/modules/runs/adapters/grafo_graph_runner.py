import asyncio
import logging
from collections.abc import Awaitable, Sequence

import grafo

from unlit.modules.runs.application.ports.graph_runner import GraphNode, GraphRun, NodeWork

GRAFO_LOGGER = "grafo"
"""The logger `grafo` writes to; silenced for exactly the length of a run."""


class GrafoGraphRunner:
    """`GraphRunner` over `grafo`: one `grafo.Node` per node, with no time limit, every one a root of the executor and
    holding itself back until its blockers returned, so that no ready node waits for one of the executor's workers.
    Construction does nothing."""

    async def run(self, nodes: Sequence[GraphNode]) -> GraphRun:
        """Run `nodes` as the `GraphRunner` contract says.

        The `grafo` logger is set to `CRITICAL` before any node is built and its previous level is restored on every
        exit (a return, an exception, a kill, a cancellation). No executor is built when no node has no blockers, and a
        node of a cycle, or behind one, is left out. A node's
        `BaseException` that is neither an `Exception` nor a cancellation is re-raised at once, every other running
        node cancelled first; cancelling the caller cancels every running node. Either way the run returns once every
        cancelled node has unwound, never waiting for a node to finish its work.
        """
        logger = logging.getLogger(GRAFO_LOGGER)
        level = logger.level
        logger.setLevel(logging.CRITICAL)
        try:
            fatal: list[BaseException] = []
            killed = asyncio.Event()
            running: set[asyncio.Task[object]] = set()
            gates = _Gates(nodes)
            built = {
                node.id: grafo.Node(
                    coroutine=_attended(gates.gated(node), fatal, killed, running), uuid=node.id, timeout=None,
                )
                for node in nodes
            }
            reachable = gates.reachable()
            if not reachable:
                return GraphRun(frozenset(), ())
            executor = grafo.TreeExecutor(roots=[built[node.id] for node in nodes if node.id in reachable])
            await _until_killed(executor.run(), killed, fatal, running)
            succeeded = frozenset(node_id for node_id, node in built.items() if node.output is not None)
            return GraphRun(succeeded, tuple(gates.errors))
        finally:
            logger.setLevel(level)


class _Gates:
    """Holds each node's work back until every blocker returned. A work's `Exception` is caught and appended to
    `errors`, in the order raised, and that node answers `None`; the node and every node behind it, directly or not,
    are kept as failed or withheld. A withheld node answers `None` without running; other nodes keep waiting for their
    blockers. A blocker that names no node raises `KeyError`."""

    def __init__(self, nodes: Sequence[GraphNode]) -> None:
        self._nodes = {node.id: node for node in nodes}
        self._dependents: dict[str, list[str]] = {node.id: [] for node in nodes}
        for node in nodes:
            for blocker in node.blockers:
                self._dependents[blocker].append(node.id)
        self._turns = {node.id: asyncio.Event() for node in nodes}
        self._answers: dict[str, str | None] = {}
        self._withheld: set[str] = set()
        self.errors: list[Exception] = []

    def reachable(self) -> set[str]:
        """The ids of the nodes whose every blocker can return: none of a cycle, none behind one."""
        reached: set[str] = set()
        pending = [node_id for node_id, node in self._nodes.items() if not node.blockers]
        while pending:
            node_id = pending.pop()
            reached.add(node_id)
            pending.extend(
                each for each in self._dependents[node_id]
                if each not in reached and reached.issuperset(self._nodes[each].blockers)
            )
        return reached

    def gated(self, node: GraphNode) -> NodeWork:
        async def work(**_: object) -> str | None:
            if node.blockers:
                await self._turns[node.id].wait()
                if node.id in self._withheld:
                    return None
            forwarded = {
                name: self._answers[blocker]
                for blocker in node.blockers
                if (name := self._nodes[blocker].forward_as) is not None
            }
            try:
                answer = await node.work(**forwarded)
            except Exception as error:
                self.errors.append(error)
                self._withhold(node.id)
                return None
            self._answers[node.id] = answer
            for dependent in self._dependents[node.id]:
                if all(blocker in self._answers for blocker in self._nodes[dependent].blockers):
                    self._turns[dependent].set()
            return answer

        return work

    def _withhold(self, failed: str) -> None:
        pending = [failed]
        while pending:
            node_id = pending.pop()
            if node_id in self._withheld:
                continue
            self._withheld.add(node_id)
            self._turns[node_id].set()
            pending.extend(self._dependents[node_id])


def _attended(
    work: NodeWork, fatal: list[BaseException], killed: asyncio.Event, running: set[asyncio.Task[object]],
) -> NodeWork:
    async def attend(**forwarded: object) -> str | None:
        task = asyncio.current_task()
        if task is not None:
            running.add(task)
        try:
            return await work(**forwarded)
        except BaseException as error:
            if not isinstance(error, (Exception, asyncio.CancelledError)):
                fatal.append(error)
                killed.set()
            raise
        finally:
            running.discard(task)

    return attend


async def _until_killed(
    work: Awaitable[object], killed: asyncio.Event, fatal: list[BaseException], running: set[asyncio.Task[object]],
) -> None:
    executing = asyncio.ensure_future(work)
    watcher = asyncio.ensure_future(killed.wait())
    try:
        await asyncio.wait({executing, watcher}, return_when=asyncio.FIRST_COMPLETED)
    except BaseException:
        await _cancelled(executing, running)
        raise
    finally:
        watcher.cancel()
    if fatal:
        await _cancelled(executing, running)
        raise fatal[0]
    await executing


async def _cancelled(executing: asyncio.Future[object], running: set[asyncio.Task[object]]) -> None:
    cancelled = [executing, *running]
    for task in cancelled:
        task.cancel()
    await asyncio.wait(cancelled)
