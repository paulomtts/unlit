import asyncio
from collections.abc import Sequence

from unlit.modules.runs.application.ports.graph_runner import GraphNode, GraphRun


class FakeGraphRunner:
    """`GraphRunner` in plain `asyncio`, keeping the port's contract.

    Each `run` first appends its nodes, as a tuple, to `graphs`, then refuses a blocker that names no node with
    `KeyError`. Each node's work runs as its own task, created in `nodes` order once its last blocker answered and
    while no node has raised an `Exception`; its keyword arguments are recorded in `calls[node.id]` as it starts.
    A kill or a cancellation of the caller cancels every running node task, and waits for each to unwind, before it
    propagates.
    """

    def __init__(self) -> None:
        self.graphs: list[tuple[GraphNode, ...]] = []
        self.calls: dict[str, dict[str, object]] = {}

    async def run(self, nodes: Sequence[GraphNode]) -> GraphRun:
        given = tuple(nodes)
        self.graphs.append(given)
        by_id = {node.id: node for node in given}
        for node in given:
            for blocker in node.blockers:
                if blocker not in by_id:
                    raise KeyError(blocker)
        answers: dict[str, object] = {}
        errors: list[BaseException] = []
        started: set[str] = set()
        running: set[asyncio.Task[None]] = set()
        ended: asyncio.Queue[tuple[str, object, BaseException | None]] = asyncio.Queue()

        async def attend(node: GraphNode, forwarded: dict[str, object]) -> None:
            try:
                answer = await node.work(**forwarded)
            except asyncio.CancelledError:
                raise
            except BaseException as error:
                ended.put_nowait((node.id, None, error))
            else:
                ended.put_nowait((node.id, answer, None))

        def start_ready() -> None:
            if errors:
                return
            for node in given:
                if node.id in started or not all(blocker in answers for blocker in node.blockers):
                    continue
                forwarded = {
                    by_id[blocker].forward_as: answers[blocker]
                    for blocker in node.blockers
                    if by_id[blocker].forward_as is not None
                }
                self.calls[node.id] = forwarded
                started.add(node.id)
                task = asyncio.ensure_future(attend(node, dict(forwarded)))
                running.add(task)
                task.add_done_callback(running.discard)

        start_ready()
        settled = 0
        try:
            while settled < len(started):
                node_id, answer, error = await ended.get()
                settled += 1
                if error is None:
                    answers[node_id] = answer
                elif isinstance(error, Exception):
                    errors.append(error)
                else:
                    raise error
                start_ready()
        except BaseException:
            cancelled = list(running)
            for task in cancelled:
                task.cancel()
            if cancelled:
                await asyncio.wait(cancelled)
            raise
        return GraphRun(frozenset(node_id for node_id, answer in answers.items() if answer is not None), tuple(errors))
