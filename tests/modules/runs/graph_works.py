import asyncio
from collections.abc import Awaitable, Callable

from unlit.modules.runs.application.ports.graph_runner import GraphNode, NodeWork

Step = Callable[[], Awaitable[object]]


class Killed(BaseException):
    """A `BaseException` that is neither an `Exception`, a `KeyboardInterrupt` nor a cancellation."""


def a_node(node_id: str, work: NodeWork, *blockers: str) -> GraphNode:
    return GraphNode(id=node_id, blockers=blockers, work=work, forward_as=f"from_{node_id}")


def working(
    timeline: list[tuple],
    node_id: str,
    *steps: Step,
    answers: bool = True,
    raises: BaseException | None = None,
) -> NodeWork:
    async def work(**forwarded: object) -> str | None:
        timeline.append(("start", node_id, forwarded))
        for step in steps:
            await step()
        if raises is not None:
            raise raises
        timeline.append(("answer", node_id))
        return f"out-{node_id}" if answers else None

    return work


def setting(event: asyncio.Event) -> Step:
    async def step() -> None:
        event.set()

    return step


def yielding(turns: int) -> Step:
    async def step() -> None:
        for _ in range(turns):
            await asyncio.sleep(0)

    return step


def blocked(cancelled: list[str], node_id: str) -> Step:
    async def step() -> None:
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            cancelled.append(node_id)
            raise

    return step


def starts(timeline: list[tuple]) -> list[str]:
    return [entry[1] for entry in timeline if entry[0] == "start"]


def calls(timeline: list[tuple]) -> dict[str, dict[str, object]]:
    return {entry[1]: entry[2] for entry in timeline if entry[0] == "start"}


def events(timeline: list[tuple]) -> list[tuple[str, str]]:
    return [(entry[0], entry[1]) for entry in timeline]
