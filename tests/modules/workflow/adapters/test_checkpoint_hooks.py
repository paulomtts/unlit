"""Unit: the checkpoint hooks, driven by real `pygents` agents, saving through a stub writer."""

import asyncio
import contextvars
import itertools
from dataclasses import dataclass, field
from typing import Any

import pytest
from pygents import Agent, Turn, tool

from unlit.modules.workflow.adapters import checkpoint_hooks
from unlit.modules.workflow.adapters.current_run import current_run
from unlit.modules.workflow.domain.checkpoint import NextTurn
from unlit.modules.workflow.domain.errors import EngineError, JournalBusy, Parked
from unlit.modules.workflow.domain.run_state import RunDeps

NAMES = itertools.count()


@dataclass
class Scene:
    """What the tools see: the phases that ran, in order, and the agent a pausing tool pauses."""

    ran: list[str] = field(default_factory=list)
    agent: Any = None


SCENE = Scene()


@pytest.fixture(autouse=True)
def fresh_scene():
    SCENE.ran.clear()
    SCENE.agent = None


async def checkpoint_hooks_test_step(phase: str, loop: int) -> str:
    SCENE.ran.append(phase)
    return phase


async def checkpoint_hooks_test_pausing_step(phase: str, loop: int) -> str:
    SCENE.ran.append(phase)
    SCENE.agent.pause()
    return phase


STEP = tool(checkpoint_hooks_test_step)
PAUSING_STEP = tool(checkpoint_hooks_test_pausing_step)


@dataclass
class StubWriter:
    """Keeps each save as `(reason, next turn, phases ran so far)`; raises `fail[reason]` when set."""

    saved: list[tuple[str, NextTurn | None, list[str]]] = field(default_factory=list)
    calls: list[tuple[Any, dict, str]] = field(default_factory=list)
    fail: dict[str, Exception] = field(default_factory=dict)

    def save(self, deps, state, reason):
        self.calls.append((deps, state, reason))
        if reason in self.fail:
            raise self.fail[reason]
        self.saved.append((reason, NextTurn.of(state), list(SCENE.ran)))


class Unreadable:
    def to_dict(self) -> dict:
        raise AssertionError("the agent was read")


def a_run(writer) -> RunDeps:
    return RunDeps(workflow=None, store=None, story_id="a6c7bff3", subtask=None, agent_runner=None, clock=lambda: None,
                   checkpoints=writer)


def a_name() -> str:
    return f"checkpoint-hooks-{next(NAMES)}"


async def queued(phases, *, pausing=(), tags=("subtask",)) -> Agent:
    agent = Agent(a_name(), "t", [STEP, PAUSING_STEP], tags=list(tags))
    for phase in phases:
        await agent.put(Turn(PAUSING_STEP if phase in pausing else STEP, kwargs={"phase": phase, "loop": 0}))
    SCENE.agent = agent
    return agent


async def drain(agent: Agent) -> None:
    async for _ in agent.run():
        pass


def under(deps, scenario):
    """Run the coroutine function `scenario` in a fresh context, with `current_run` set to `deps` unless it is `None`."""

    async def main():
        if deps is None:
            return await scenario()
        token = current_run.set(deps)
        try:
            return await scenario()
        finally:
            current_run.reset(token)

    return contextvars.Context().run(asyncio.run, main())


def with_run(deps, fn, *args):
    """Call `fn(*args)` in a fresh context, with `current_run` set to `deps` unless it is `None`."""

    def inside():
        if deps is not None:
            current_run.set(deps)
        return fn(*args)

    return contextvars.Context().run(inside)


def test_hook_without_a_run_does_nothing():
    async def scenario():
        await drain(await queued(["a"]))

    under(None, scenario)

    assert SCENE.ran == ["a"]


def test_save_without_a_run_does_nothing():
    assert with_run(None, checkpoint_hooks.CheckpointHooks.save, Unreadable(), "turn") is None
    assert with_run(a_run(None), checkpoint_hooks.CheckpointHooks.save, Unreadable(), "turn") is None


def test_save_hands_the_writer_the_agents_state():
    writer = StubWriter()
    deps = a_run(writer)
    agent = Agent(a_name(), "t", [STEP], tags=["subtask"])

    with_run(deps, checkpoint_hooks.CheckpointHooks.save, agent, "done")

    assert writer.calls == [(deps, agent.to_dict(), "done")]
    assert writer.calls[0][0] is deps


def test_every_turn_is_saved_before_it_runs():
    writer = StubWriter()

    async def scenario():
        await drain(await queued(["a", "b", "c"]))

    under(a_run(writer), scenario)

    assert SCENE.ran == ["a", "b", "c"]
    assert writer.saved == [
        ("turn", NextTurn("a", 0), []),
        ("turn", NextTurn("b", 0), ["a"]),
        ("turn", NextTurn("c", 0), ["a", "b"]),
    ]


def test_an_agent_not_tagged_subtask_is_not_saved():
    writer = StubWriter()

    async def scenario():
        await drain(await queued(["a"], tags=()))

    under(a_run(writer), scenario)

    assert (SCENE.ran, writer.calls) == (["a"], [])


def test_a_pause_saves_parked_and_raises_parked_before_the_next_turn():
    writer = StubWriter()

    async def scenario():
        await drain(await queued(["a", "b", "c"], pausing=("b",)))

    with pytest.raises(Parked) as caught:
        under(a_run(writer), scenario)

    assert (caught.value.before_phase, SCENE.ran) == ("c", ["a", "b"])
    assert writer.saved == [
        ("turn", NextTurn("a", 0), []),
        ("turn", NextTurn("b", 0), ["a"]),
        ("parked", NextTurn("c", 0), ["a", "b"]),
    ]


def test_a_pause_with_no_writer_still_parks():
    async def scenario():
        agent = await queued(["a"])
        agent.pause()
        await drain(agent)

    with pytest.raises(Parked) as caught:
        under(a_run(None), scenario)

    assert (caught.value.before_phase, SCENE.ran) == ("a", [])


def test_on_pause_without_a_run_does_nothing():
    assert contextvars.Context().run(asyncio.run, checkpoint_hooks.CheckpointHooks.on_pause(Unreadable())) is None


def test_a_pause_with_no_turn_to_run_is_an_engine_error():
    writer = StubWriter()

    async def scenario():
        await checkpoint_hooks.CheckpointHooks.on_pause(Agent(a_name(), "t", [STEP], tags=["subtask"]))

    with pytest.raises(EngineError) as caught:
        under(a_run(writer), scenario)

    assert str(caught.value) == "paused with no turn to run"
    assert writer.saved == [("parked", None, [])]


def test_a_restored_turn_in_flight_is_the_one_parked_before():
    writer = StubWriter()

    async def scenario():
        state = (await queued(["a", "b"])).to_dict()
        state["current_turn"] = state["queue"].pop(0)
        state["name"] = a_name()
        restored = Agent.from_dict(state)
        SCENE.agent = restored
        restored.pause()
        await drain(restored)

    with pytest.raises(Parked) as caught:
        under(a_run(writer), scenario)

    assert (caught.value.before_phase, SCENE.ran) == ("a", [])
    assert writer.saved == [("parked", NextTurn("a", 0), [])]


def test_a_hook_error_propagates_out_of_the_run():
    busy = JournalBusy("busy")
    writer = StubWriter(fail={"turn": busy})

    async def scenario():
        await drain(await queued(["a", "b"]))

    with pytest.raises(JournalBusy) as caught:
        under(a_run(writer), scenario)

    assert (caught.value is busy, SCENE.ran) == (True, [])


def test_a_failed_parked_save_propagates_instead_of_parked():
    busy = JournalBusy("busy")
    writer = StubWriter(fail={"parked": busy})

    async def scenario():
        await drain(await queued(["a", "b"], pausing=("a",)))

    with pytest.raises(JournalBusy) as caught:
        under(a_run(writer), scenario)

    assert (caught.value is busy, SCENE.ran) == (True, ["a"])
