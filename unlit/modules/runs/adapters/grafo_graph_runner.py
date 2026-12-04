import asyncio
import logging
from collections.abc import Awaitable, Sequence

import grafo

from unlit.modules.runs.application.ports.graph_runner import GraphNode, GraphRun, NodeWork

GRAFO_LOGGER = "grafo"
"""The logger `grafo` writes to; silenced for exactly the length of a run."""


class GrafoGraphRunner:
    """`GraphRunner` over `grafo`: one `grafo.Node` per node, with no time limit, one edge per blocker, and the nodes
    with no blockers as the executor's roots. Construction does nothing."""

    async def run(self, nodes: Sequence[GraphNode]) -> GraphRun:
        """Run `nodes` as the `GraphRunner` contract says.

        The `grafo` logger is set to `CRITICAL` before any node is built and its previous level is restored on every
        exit (a return, an exception, a kill, a cancellation). No executor is built when no node is a root. A node's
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
            built = {
                node.id: grafo.Node(coroutine=_attended(node.work, fatal, killed, running), uuid=node.id, timeout=None)
                for node in nodes
            }
            forwards = {node.id: node.forward_as for node in nodes}
            roots = []
            for node in nodes:
                if not node.blockers:
                    roots.append(built[node.id])
                for blocker in node.blockers:
                    await built[blocker].connect(built[node.id], forward=forwards[blocker])
            if not roots:
                return GraphRun(frozenset(), ())
            executor = grafo.TreeExecutor(roots=roots)
            await _until_killed(executor.run(), killed, fatal, running)
            succeeded = frozenset(node_id for node_id, node in built.items() if node.output is not None)
            return GraphRun(succeeded, tuple(executor.errors))
        finally:
            logger.setLevel(level)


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
