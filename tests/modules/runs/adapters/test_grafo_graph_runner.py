import asyncio
import logging

import grafo
import pytest

from tests.modules.runs.graph_works import Killed, a_node, blocked, calls, events, setting, starts, working, yielding
from unlit.modules.runs.adapters.grafo_graph_runner import GrafoGraphRunner
from unlit.modules.runs.application.ports.graph_runner import GraphNode, GraphRun


class Captured(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.records: list[logging.LogRecord] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)


def test_a_blocker_forwards_its_answer_to_its_dependent():
    timeline: list[tuple] = []
    nodes = [a_node("a", working(timeline, "a")), a_node("b", working(timeline, "b"), "a")]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    assert calls(timeline) == {"a": {}, "b": {"from_a": "out-a"}}
    assert run == GraphRun(frozenset({"a", "b"}), ())


def test_a_join_runs_once_after_every_blocker_with_each_answer():
    timeline: list[tuple] = []
    nodes = [
        a_node("a", working(timeline, "a")),
        a_node("b", working(timeline, "b")),
        a_node("c", working(timeline, "c"), "a", "b"),
        a_node("d", working(timeline, "d"), "c"),
    ]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    assert starts(timeline) == ["a", "b", "c", "d"]
    assert calls(timeline) == {"a": {}, "b": {}, "c": {"from_a": "out-a", "from_b": "out-b"}, "d": {"from_c": "out-c"}}
    assert run == GraphRun(frozenset({"a", "b", "c", "d"}), ())


def test_a_blocker_with_no_forward_name_forwards_nothing():
    timeline: list[tuple] = []
    nodes = [
        GraphNode(id="a", blockers=(), work=working(timeline, "a"), forward_as=None),
        a_node("b", working(timeline, "b"), "a"),
        a_node("c", working(timeline, "c")),
        a_node("d", working(timeline, "d"), "c"),
    ]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    assert calls(timeline) == {"a": {}, "c": {}, "b": {}, "d": {"from_c": "out-c"}}
    assert run == GraphRun(frozenset({"a", "b", "c", "d"}), ())


def test_every_root_starts_at_once_in_nodes_order():
    timeline: list[tuple] = []
    roots = asyncio.Barrier(3)
    nodes = [
        a_node("a", working(timeline, "a", roots.wait)),
        a_node("c", working(timeline, "c"), "a", "b"),
        a_node("b", working(timeline, "b", roots.wait)),
        a_node("e", working(timeline, "e", roots.wait)),
    ]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    order = events(timeline)
    assert starts(timeline) == ["a", "b", "e", "c"]
    assert order.index(("start", "c")) > max(order.index(("answer", "a")), order.index(("answer", "b")))
    assert calls(timeline)["c"] == {"from_a": "out-a", "from_b": "out-b"}
    assert run.succeeded == {"a", "b", "c", "e"}


def test_a_dependent_starts_when_its_blocker_answers_while_another_root_still_runs():
    timeline: list[tuple] = []
    c_started = asyncio.Event()
    nodes = [
        a_node("a", working(timeline, "a")),
        a_node("b", working(timeline, "b", c_started.wait)),
        a_node("c", working(timeline, "c", setting(c_started)), "a"),
    ]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    order = events(timeline)
    assert order.index(("start", "c")) < order.index(("answer", "b"))
    assert run == GraphRun(frozenset({"a", "b", "c"}), ())


def test_every_ready_node_starts_at_once_however_many_roots_the_graph_has():
    timeline: list[tuple] = []
    nodes = [
        a_node("a", working(timeline, "a", yielding(5))),
        a_node("d", working(timeline, "d", yielding(200))),
        a_node("b", working(timeline, "b", yielding(200)), "a"),
        a_node("c", working(timeline, "c"), "a"),
    ]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    order = events(timeline)
    assert max(order.index(("start", node)) for node in "bc") < min(order.index(("answer", node)) for node in "bd")
    assert run == GraphRun(frozenset("abcd"), ())


def test_a_cycle_no_root_reaches_the_end_of_never_runs_and_the_run_returns():
    timeline: list[tuple] = []
    nodes = [
        a_node("a", working(timeline, "a")),
        a_node("b", working(timeline, "b"), "a", "c"),
        a_node("c", working(timeline, "c"), "b"),
    ]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    assert (starts(timeline), run) == (["a"], GraphRun(frozenset({"a"}), ()))


def test_a_node_whose_blocker_raised_never_runs():
    timeline: list[tuple] = []
    error = RuntimeError("lane bug")
    nodes = [
        a_node("a", working(timeline, "a", yielding(1), raises=error)),
        a_node("b", working(timeline, "b")),
        a_node("c", working(timeline, "c"), "a", "b"),
        a_node("e", working(timeline, "e"), "c"),
        a_node("f", working(timeline, "f"), "e"),
    ]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    assert starts(timeline) == ["a", "b"]
    assert run == GraphRun(frozenset({"b"}), (error,))
    assert run.errors[0] is error


def test_after_an_error_a_node_that_does_not_depend_on_it_still_starts():
    timeline: list[tuple] = []
    b_started, a_raising = asyncio.Event(), asyncio.Event()
    error = RuntimeError("lane bug")
    nodes = [
        a_node("a", working(timeline, "a", b_started.wait, setting(a_raising), raises=error)),
        a_node("b", working(timeline, "b", setting(b_started), a_raising.wait)),
        a_node("d", working(timeline, "d"), "b"),
    ]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    assert starts(timeline) == ["a", "b", "d"]
    assert run == GraphRun(frozenset({"b", "d"}), (error,))


def answered_first(timeline: list[tuple], error: Exception) -> tuple:
    b_answering = asyncio.Event()
    return (
        working(timeline, "a", b_answering.wait, raises=error),
        working(timeline, "b", setting(b_answering)),
    )


def raised_first(timeline: list[tuple], error: Exception) -> tuple:
    a_raising = asyncio.Event()
    return (
        working(timeline, "a", setting(a_raising), raises=error),
        working(timeline, "b", a_raising.wait),
    )


@pytest.mark.parametrize("works", [
    pytest.param(answered_first, id="answered_first"),
    pytest.param(raised_first, id="raised_first"),
])
def test_a_node_with_one_failed_and_one_answered_blocker_never_runs(works):
    timeline: list[tuple] = []
    error = RuntimeError("lane bug")
    a_work, b_work = works(timeline, error)
    nodes = [a_node("a", a_work), a_node("b", b_work), a_node("c", working(timeline, "c"), "a", "b")]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    assert starts(timeline) == ["a", "b"]
    assert run == GraphRun(frozenset({"b"}), (error,))


def test_a_node_behind_a_failed_node_by_two_paths_never_runs():
    timeline: list[tuple] = []
    error = RuntimeError("lane bug")
    nodes = [
        a_node("a", working(timeline, "a", yielding(1), raises=error)),
        a_node("b", working(timeline, "b"), "a"),
        a_node("c", working(timeline, "c"), "a"),
        a_node("d", working(timeline, "d"), "b", "c"),
        a_node("r", working(timeline, "r")),
    ]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    assert starts(timeline) == ["a", "r"]
    assert run == GraphRun(frozenset({"r"}), (error,))


def test_two_failures_each_withhold_only_their_own_dependents():
    timeline: list[tuple] = []
    a_raising, b_raising = asyncio.Event(), asyncio.Event()
    first, second = RuntimeError("a failed first"), RuntimeError("b failed second")
    nodes = [
        a_node("a", working(timeline, "a", setting(a_raising), raises=first)),
        a_node("b", working(timeline, "b", a_raising.wait, setting(b_raising), raises=second)),
        a_node("c", working(timeline, "c", b_raising.wait)),
        a_node("x", working(timeline, "x"), "a"),
        a_node("y", working(timeline, "y"), "b"),
        a_node("d", working(timeline, "d"), "c"),
    ]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    assert starts(timeline) == ["a", "b", "c", "d"]
    assert run == GraphRun(frozenset({"c", "d"}), (first, second))


def test_errors_keep_the_order_they_were_raised_in():
    timeline: list[tuple] = []
    b_raised = asyncio.Event()
    first, second = RuntimeError("b failed first"), RuntimeError("a failed second")
    nodes = [
        a_node("a", working(timeline, "a", b_raised.wait, raises=second)),
        a_node("b", working(timeline, "b", setting(b_raised), raises=first)),
    ]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    assert run == GraphRun(frozenset(), (first, second))


def test_a_node_answering_none_is_not_succeeded():
    timeline: list[tuple] = []
    nodes = [a_node("a", working(timeline, "a", answers=False)), a_node("b", working(timeline, "b"), "a")]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    assert calls(timeline) == {"a": {}, "b": {"from_a": None}}
    assert run == GraphRun(frozenset({"b"}), ())


def test_the_four_node_shape_completes():
    timeline: list[tuple] = []
    b_answering = asyncio.Event()
    nodes = [
        a_node("a", working(timeline, "a", b_answering.wait, yielding(10))),
        a_node("b", working(timeline, "b", setting(b_answering))),
        a_node("d", working(timeline, "d"), "a"),
        a_node("c", working(timeline, "c"), "b", "d"),
    ]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    assert run == GraphRun(frozenset({"a", "b", "c", "d"}), ())
    assert calls(timeline)["c"] == {"from_b": "out-b", "from_d": "out-d"}


def test_every_node_is_built_with_no_time_limit_and_its_id(monkeypatch):
    built: list[tuple[object, object]] = []

    class Recording(grafo.Node):
        def __init__(self, *args, **kwargs):
            built.append((kwargs.get("uuid"), kwargs.get("timeout", "not given")))
            super().__init__(*args, **kwargs)

    monkeypatch.setattr(grafo, "Node", Recording)
    timeline: list[tuple] = []
    nodes = [a_node("a", working(timeline, "a")), a_node("b", working(timeline, "b"), "a")]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    assert built == [("a", None), ("b", None)]
    assert run.succeeded == {"a", "b"}


def test_an_empty_graph_builds_no_executor(monkeypatch):
    built: list[object] = []

    class Recording(grafo.TreeExecutor):
        def __init__(self, *args, **kwargs):
            built.append(kwargs.get("roots"))
            super().__init__(*args, **kwargs)

    monkeypatch.setattr(grafo, "TreeExecutor", Recording)

    empty = asyncio.run(GrafoGraphRunner().run([]))
    built_for_empty = list(built)
    one = asyncio.run(GrafoGraphRunner().run([a_node("a", working([], "a"))]))

    assert (empty, built_for_empty) == (GraphRun(frozenset(), ()), [])
    assert (one.succeeded, len(built)) == ({"a"}, 1)


@pytest.mark.parametrize("raised", [
    pytest.param(KeyboardInterrupt(), id="a KeyboardInterrupt"),
    pytest.param(Killed(), id="a plain BaseException"),
])
def test_a_base_exception_ends_the_run_at_once_and_cancels_the_other_nodes(raised):
    timeline: list[tuple] = []
    cancelled: list[str] = []
    b_running = asyncio.Event()
    nodes = [
        a_node("a", working(timeline, "a", b_running.wait, raises=raised)),
        a_node("b", working(timeline, "b", setting(b_running), blocked(cancelled, "b"))),
        a_node("c", working(timeline, "c"), "b"),
    ]

    with pytest.raises(type(raised)) as caught:
        asyncio.run(GrafoGraphRunner().run(nodes))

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
            await GrafoGraphRunner().run(nodes)
        assert caught.value is killed
        return list(cancelled)

    assert asyncio.run(main()) == ["b"]


def test_cancelling_the_run_cancels_every_running_node():
    timeline: list[tuple] = []
    cancelled: list[str] = []
    a_running = asyncio.Event()
    nodes = [
        a_node("a", working(timeline, "a", setting(a_running), blocked(cancelled, "a"))),
        a_node("b", working(timeline, "b"), "a"),
    ]

    async def main() -> list[str]:
        task = asyncio.ensure_future(GrafoGraphRunner().run(nodes))
        await a_running.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        return list(cancelled)

    assert asyncio.run(main()) == ["a"]
    assert starts(timeline) == ["a"]


def test_a_blocker_that_names_no_node_raises_key_error_before_any_work():
    timeline: list[tuple] = []

    with pytest.raises(KeyError):
        asyncio.run(GrafoGraphRunner().run([a_node("b", working(timeline, "b"), "x")]))

    assert timeline == []


async def a_node_raises(runner: GrafoGraphRunner) -> None:
    run = await runner.run([a_node("a", working([], "a", raises=RuntimeError("lane bug")))])
    assert len(run.errors) == 1


async def a_node_is_killed(runner: GrafoGraphRunner) -> None:
    with pytest.raises(Killed):
        await runner.run([a_node("a", working([], "a", raises=Killed()))])


async def the_run_is_cancelled(runner: GrafoGraphRunner) -> None:
    a_running = asyncio.Event()
    task = asyncio.ensure_future(runner.run([a_node("a", working([], "a", setting(a_running), blocked([], "a")))]))
    await a_running.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task


async def a_blocker_names_no_node(runner: GrafoGraphRunner) -> None:
    with pytest.raises(KeyError):
        await runner.run([a_node("b", working([], "b"), "x")])


@pytest.mark.parametrize("scenario", [
    pytest.param(a_node_raises, id="a node raises"),
    pytest.param(a_node_is_killed, id="a node is killed"),
    pytest.param(the_run_is_cancelled, id="the run is cancelled"),
    pytest.param(a_blocker_names_no_node, id="a blocker names no node"),
])
def test_the_run_logs_nothing_and_restores_the_grafo_logger_level(scenario):
    logger = logging.getLogger("grafo")
    level, captured = logger.level, Captured()
    logger.setLevel(logging.DEBUG)
    logger.addHandler(captured)
    try:
        asyncio.run(scenario(GrafoGraphRunner()))
        after = logger.level
    finally:
        logger.removeHandler(captured)
        logger.setLevel(level)

    assert (captured.records, after) == ([], logging.DEBUG)
