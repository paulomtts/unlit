from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from typing import Protocol

NodeWork = Callable[..., Awaitable[str | None]]
"""A node's work: awaited at most once, with one keyword argument per forwarding blocker, answering a value or `None`."""


@dataclass(frozen=True)
class GraphNode:
    """One node of a graph.

    `blockers` are the ids of the nodes whose work must return before this one starts, in the order their answers are
    forwarded. `forward_as` names the keyword argument this node's answer is handed to each of its dependents under;
    `None` forwards nothing.
    """

    id: str
    blockers: tuple[str, ...]
    work: NodeWork
    forward_as: str | None = None


@dataclass(frozen=True)
class GraphRun:
    """What a graph's run did: `succeeded` holds the ids of the nodes whose work returned a value that is not `None`;
    `errors` holds every `Exception` a node's work raised, each the very object raised, in the order raised."""

    succeeded: frozenset[str]
    errors: tuple[BaseException, ...]


class GraphRunner(Protocol):
    """Runs a graph of nodes, every ready node at once, with no bound on how many run together and no time limit."""

    async def run(self, nodes: Sequence[GraphNode]) -> GraphRun:
        """Await each node's work at most once and say what the run did.

        A node with no blockers is ready at once, a node with blockers once every blocker's work returned; every ready
        node starts at once, roots in `nodes` order. A node is awaited with one keyword argument per blocker whose
        `forward_as` is not `None`, named `forward_as` and valued that blocker's answer; a node with several blockers
        runs once, after all of them.

        A work that raises an `Exception` adds it to `errors`. A node never starts when one of its blockers, direct or
        not, raised or never started, even when its other blockers answered; every other node starts when its blockers
        answered, and nodes already running run to their own end. The run returns once no node is running and no node
        can start. A work that raises a `BaseException` that is neither an
        `Exception` nor an `asyncio.CancelledError` ends the run at once: every other running node is cancelled, and
        that exception (the first, when several) propagates as the very object raised once each cancelled node has
        unwound, never waiting for a node to finish its work. Cancelling the caller cancels every running node the same
        way and the `CancelledError` propagates. No node is cancelled for running long. An empty `nodes` runs nothing.
        A blocker id that names no node raises `KeyError` before any work is awaited; duplicate ids and cycles are the
        caller's to avoid. Nothing is written to any log.
        """
        ...
