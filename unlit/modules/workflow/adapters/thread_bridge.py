"""The one door between the event loop and blocking engine code.

A worker thread cannot be stopped: cancelling the task that awaits it abandons the thread. So a cancelled `call_agent`
kills, through the call's `LaunchHandle`, every process its runner's launches attached, and any it attaches later; a
cancelled `call_step` does the same, and the abandoned worker reads `ThreadBridge.cancelled()` to stop.
"""

import asyncio
import threading
from collections.abc import Callable, Mapping
from typing import Any

from unlit.modules.harness.contract import LaunchHandle


class ThreadBridge:
    """Runs blocking engine code on a worker thread and binds each agent call's `LaunchHandle` for its runner."""

    _bound = threading.local()

    @staticmethod
    def current_handle() -> LaunchHandle | None:
        """The `LaunchHandle` of the `call_agent` whose runner is running on this thread, else `None`."""
        return getattr(ThreadBridge._bound, "handle", None)

    @staticmethod
    def cancelled() -> bool:
        """Whether the call whose code is running on this thread was cancelled; `False` outside a call."""
        handle = ThreadBridge.current_handle()
        return handle is not None and handle.killed

    @staticmethod
    async def call_agent(runner: Callable[[Any, Any, Any], Any], phase: Any, context: Any, rendered: Any) -> Any:
        """`runner(phase, context, rendered)` on a worker thread, with a new `LaunchHandle` bound for its whole run.

        Returns the runner's value as it is; an exception the runner raises propagates unchanged and kills nothing.
        When the awaiting task is cancelled, the handle is killed (every process attached so far is asked to die, and
        one attached later is asked at once) and the `CancelledError` propagates; the worker is not waited for.
        """
        handle = LaunchHandle()

        def work() -> Any:
            ThreadBridge._bound.handle = handle
            try:
                return runner(phase, context, rendered)
            finally:
                ThreadBridge._bound.handle = None

        try:
            return await asyncio.to_thread(work)
        except asyncio.CancelledError:
            handle.kill()
            raise

    @staticmethod
    async def call_step(fn: Callable[..., Any], kwargs: Mapping[str, Any]) -> Any:
        """`fn(**kwargs)` on a worker thread, with a new `LaunchHandle` bound for its whole run.

        Returns the value as it is; an exception propagates unchanged and kills nothing. When the awaiting task is
        cancelled, the handle is killed as `call_agent`'s is and the `CancelledError` propagates; the worker is not
        waited for.
        """
        handle = LaunchHandle()

        def work() -> Any:
            ThreadBridge._bound.handle = handle
            try:
                return fn(**kwargs)
            finally:
                ThreadBridge._bound.handle = None

        try:
            return await asyncio.to_thread(work)
        except asyncio.CancelledError:
            handle.kill()
            raise
