import asyncio
import threading

import pytest

from unlit.modules.harness.contract import LaunchHandle
from unlit.modules.workflow.adapters.thread_bridge import ThreadBridge
from unlit.modules.workflow.domain.errors import AgentPhaseFailed

HANG_GUARD = 30.0


class Process:
    def __init__(self) -> None:
        self.kills = 0
        self.killed = threading.Event()

    def kill(self) -> None:
        self.kills += 1
        self.killed.set()


def test_cancelling_a_call_kills_its_process():
    process, started, finished = Process(), threading.Event(), threading.Event()

    def runner(phase, context, rendered):
        ThreadBridge.current_handle().attach(process)
        started.set()
        process.killed.wait(HANG_GUARD)
        finished.set()

    async def scenario():
        task = asyncio.create_task(ThreadBridge.call_agent(runner, None, {}, None))
        assert await asyncio.to_thread(started.wait, HANG_GUARD)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert await asyncio.to_thread(finished.wait, HANG_GUARD)

    asyncio.run(scenario())

    assert process.kills == 1


def test_cancelling_one_call_leaves_another_calls_process_alone():
    processes = {"a": Process(), "b": Process()}
    started = {"a": threading.Event(), "b": threading.Event()}
    release = threading.Event()

    def make_runner(key):
        def runner(phase, context, rendered):
            ThreadBridge.current_handle().attach(processes[key])
            started[key].set()
            if key == "a":
                processes[key].killed.wait(HANG_GUARD)
                return "a-done"
            release.wait(HANG_GUARD)
            return "b-done"

        return runner

    async def scenario():
        a = asyncio.create_task(ThreadBridge.call_agent(make_runner("a"), None, {}, None))
        b = asyncio.create_task(ThreadBridge.call_agent(make_runner("b"), None, {}, None))
        assert await asyncio.to_thread(started["a"].wait, HANG_GUARD)
        assert await asyncio.to_thread(started["b"].wait, HANG_GUARD)
        a.cancel()
        with pytest.raises(asyncio.CancelledError):
            await a
        midway = (processes["a"].kills, processes["b"].kills, b.done())
        release.set()
        return midway, await b

    midway, b_result = asyncio.run(scenario())

    assert (midway, b_result, processes["b"].kills) == ((1, 0, False), "b-done", 0)


def test_a_process_attached_after_the_call_was_cancelled_is_killed_at_once():
    process, entered, go, finished = Process(), threading.Event(), threading.Event(), threading.Event()
    seen: list[int] = []

    def runner(phase, context, rendered):
        entered.set()
        go.wait(HANG_GUARD)
        ThreadBridge.current_handle().attach(process)
        seen.append(process.kills)
        finished.set()

    async def scenario():
        task = asyncio.create_task(ThreadBridge.call_agent(runner, None, {}, None))
        assert await asyncio.to_thread(entered.wait, HANG_GUARD)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        go.set()
        assert await asyncio.to_thread(finished.wait, HANG_GUARD)

    asyncio.run(scenario())

    assert seen == [1]


def test_a_call_returns_the_runners_result_and_binds_a_handle_only_inside_it():
    seen: list[LaunchHandle | None] = []

    def runner(phase, context, rendered):
        handle = ThreadBridge.current_handle()
        seen.append(handle)
        return {"phase": phase, "context": context, "rendered": rendered, "killed": handle.killed}

    async def scenario():
        first = await ThreadBridge.call_agent(runner, "explore", {"k": 1}, "brief")
        await ThreadBridge.call_agent(runner, "explore", {"k": 1}, "brief")
        return first, ThreadBridge.current_handle(), await asyncio.to_thread(ThreadBridge.current_handle)

    result, on_loop, on_worker = asyncio.run(scenario())
    first, second = seen

    assert result == {"phase": "explore", "context": {"k": 1}, "rendered": "brief", "killed": False}
    assert (isinstance(first, LaunchHandle), isinstance(second, LaunchHandle), first is second) == (True, True, False)
    assert (first.killed, second.killed, on_loop, on_worker) == (False, False, None, None)


def test_a_runner_exception_propagates_unchanged():
    failure = AgentPhaseFailed("review", outcome="gate_failed", detail="blocked")
    seen: list[LaunchHandle | None] = []

    def runner(phase, context, rendered):
        seen.append(ThreadBridge.current_handle())
        raise failure

    async def scenario():
        with pytest.raises(AgentPhaseFailed) as caught:
            await ThreadBridge.call_agent(runner, None, {}, None)
        return caught.value, await asyncio.to_thread(ThreadBridge.current_handle)

    raised, after = asyncio.run(scenario())

    assert (raised is failure, seen[0].killed, after) == (True, False, None)


def test_call_step_runs_the_function_off_the_event_loop():
    def fn(x):
        return x, threading.get_ident(), ThreadBridge.current_handle()

    async def scenario():
        return threading.get_ident(), await ThreadBridge.call_step(fn, {"x": 1})

    loop_thread, (value, thread, handle) = asyncio.run(scenario())

    assert (value, thread != loop_thread, isinstance(handle, LaunchHandle), handle.killed) == (1, True, True, False)


def test_a_call_step_exception_propagates_unchanged():
    failure = ValueError("no such branch")

    def fn():
        raise failure

    async def scenario():
        with pytest.raises(ValueError, match="no such branch") as caught:
            await ThreadBridge.call_step(fn, {})
        return caught.value

    assert asyncio.run(scenario()) is failure


def test_cancelling_a_step_call_kills_its_process_and_marks_the_worker_cancelled():
    process, started, finished = Process(), threading.Event(), threading.Event()
    seen: list[bool] = []

    def fn():
        ThreadBridge.current_handle().attach(process)
        seen.append(ThreadBridge.cancelled())
        started.set()
        process.killed.wait(HANG_GUARD)
        seen.append(ThreadBridge.cancelled())
        finished.set()

    async def scenario():
        task = asyncio.create_task(ThreadBridge.call_step(fn, {}))
        assert await asyncio.to_thread(started.wait, HANG_GUARD)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert await asyncio.to_thread(finished.wait, HANG_GUARD)

    asyncio.run(scenario())

    assert (process.kills, seen) == (1, [False, True])


def test_nothing_is_cancelled_outside_a_call():
    assert ThreadBridge.cancelled() is False
