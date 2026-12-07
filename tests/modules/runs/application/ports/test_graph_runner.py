import asyncio

import pytest

from tests.fakes.fake_graph_runner import FakeGraphRunner
from tests.modules.runs.graph_works import Killed, a_node, blocked, calls, setting, starts, working
from unlit.modules.runs.application.ports.graph_runner import GraphNode, GraphRun, GraphRunner


def test_the_graph_forwards_answers_and_joins():
    timeline: list[tuple] = []
    nodes = [
        a_node("a", working(timeline, "a")),
        GraphNode(id="b", blockers=(), work=working(timeline, "b"), forward_as=None),
        a_node("c", working(timeline, "c"), "a", "b"),
        a_node("d", working(timeline, "d"), "c"),
    ]
    fake = FakeGraphRunner()
    port: GraphRunner = fake

    run = asyncio.run(port.run(nodes))

    assert fake.calls == {"a": {}, "b": {}, "c": {"from_a": "out-a"}, "d": {"from_c": "out-c"}}
    assert calls(timeline) == fake.calls
    assert starts(timeline) == ["a", "b", "c", "d"]
    assert run == GraphRun(frozenset({"a", "b", "c", "d"}), ())
    assert fake.graphs == [tuple(nodes)]


def test_an_error_stops_new_starts_and_gates_dependents():
    timeline: list[tuple] = []
    b_started, a_raising = asyncio.Event(), asyncio.Event()
    error = RuntimeError("lane bug")
    nodes = [
        a_node("a", working(timeline, "a", b_started.wait, setting(a_raising), raises=error)),
        a_node("b", working(timeline, "b", setting(b_started), a_raising.wait)),
        a_node("c", working(timeline, "c"), "a", "b"),
        a_node("d", working(timeline, "d"), "b"),
        a_node("e", working(timeline, "e"), "c"),
    ]

    run = asyncio.run(FakeGraphRunner().run(nodes))

    assert starts(timeline) == ["a", "b"]
    assert run == GraphRun(frozenset({"b"}), (error,))
    assert run.errors[0] is error


@pytest.mark.parametrize("raised", [
    pytest.param(KeyboardInterrupt(), id="a KeyboardInterrupt"),
    pytest.param(Killed(), id="a plain BaseException"),
])
def test_a_base_exception_ends_the_run_at_once(raised):
    timeline: list[tuple] = []
    cancelled: list[str] = []
    b_running = asyncio.Event()
    nodes = [
        a_node("a", working(timeline, "a", b_running.wait, raises=raised)),
        a_node("b", working(timeline, "b", setting(b_running), blocked(cancelled, "b"))),
        a_node("c", working(timeline, "c"), "b"),
    ]

    with pytest.raises(type(raised)) as caught:
        asyncio.run(FakeGraphRunner().run(nodes))

    assert caught.value is raised
    assert cancelled == ["b"]
    assert starts(timeline) == ["a", "b"]


def test_a_killed_run_has_cancelled_every_other_running_node_when_it_raises():
    timeline: list[tuple] = []
    cancelled: list[str] = []
    b_running = asyncio.Event()
    killed = Killed()
    nodes = [
        a_node("a", working(timeline, "a", b_running.wait, raises=killed)),
        a_node("b", working(timeline, "b", setting(b_running), blocked(cancelled, "b"))),
    ]

    async def main() -> list[str]:
        with pytest.raises(Killed) as caught:
            await FakeGraphRunner().run(nodes)
        assert caught.value is killed
        return list(cancelled)

    assert asyncio.run(main()) == ["b"]


def test_an_empty_graph_and_a_bad_blocker():
    timeline: list[tuple] = []
    fake = FakeGraphRunner()
    bad = [a_node("b", working(timeline, "b"), "x")]

    empty = asyncio.run(fake.run([]))
    with pytest.raises(KeyError):
        asyncio.run(fake.run(bad))

    assert empty == GraphRun(frozenset(), ())
    assert timeline == []
    assert fake.graphs == [(), tuple(bad)]
    assert fake.calls == {}


def test_errors_keep_the_order_they_were_raised_in():
    timeline: list[tuple] = []
    b_raised = asyncio.Event()
    first, second = RuntimeError("b failed first"), RuntimeError("a failed second")
    nodes = [
        a_node("a", working(timeline, "a", b_raised.wait, raises=second)),
        a_node("b", working(timeline, "b", setting(b_raised), raises=first)),
    ]

    run = asyncio.run(FakeGraphRunner().run(nodes))

    assert run == GraphRun(frozenset(), (first, second))
