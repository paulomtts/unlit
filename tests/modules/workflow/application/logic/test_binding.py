import pytest

from unlit.modules.workflow.application.logic.binding import bind_arguments, gate_values
from unlit.modules.workflow.domain.errors import EngineError

RESULT = {"summary": "explored the tree"}


def two(result, worktree):
    return None


def defaulted(result, mode="fast"):
    return None


def variadic(result, *args, **kwargs):
    return None


def positional(result, /):
    return None


@pytest.mark.parametrize("fn, values, args, then", [
    pytest.param(two, {"result": 1, "worktree": "/w", "card": "c"}, None, {"result": 1, "worktree": "/w"},
                 id="only declared parameters are bound"),
    pytest.param(two, {"result": 1, "worktree": "/w"}, {"worktree": "/x"}, {"result": 1, "worktree": "/x"},
                 id="args overlay values"),
    pytest.param(variadic, {"result": 1, "card": "c"}, None, {"result": 1}, id="variadic parameters get nothing"),
    pytest.param(defaulted, {"result": 1}, None, {"result": 1}, id="a default fills a missing value"),
    pytest.param(defaulted, {"result": 1, "mode": "slow"}, None, {"result": 1, "mode": "slow"},
                 id="a value replaces a default"),
])
def test_bind_arguments(fn, values, args, then):
    assert bind_arguments(fn, values, args, phase="explore", function="g") == then


@pytest.mark.parametrize("fn, values, args, parameter, reason", [
    pytest.param(two, {"result": 1, "worktree": "/w"}, {"branch": "b"}, "branch",
                 "the document declares args key 'branch', which this function does not take (it takes: result, "
                 "worktree)", id="an args key the function does not take"),
    pytest.param(two, {"result": 1}, None, "worktree", "no value for a required parameter (available: result)",
                 id="a required parameter with no value"),
    pytest.param(two, {}, None, "result", "no value for a required parameter (available: nothing)",
                 id="no value at all names nothing available"),
    pytest.param(positional, {"result": 1}, None, "result",
                 "is positional-only, and the engine binds every argument by name", id="a positional-only parameter"),
])
def test_bind_arguments_refuses(fn, values, args, parameter, reason):
    with pytest.raises(EngineError) as caught:
        bind_arguments(fn, values, args, phase="explore", function="g")

    assert (caught.value.phase, caught.value.function, caught.value.parameter, caught.value.reason) == (
        "explore", "g", parameter, reason)


@pytest.mark.parametrize("context, phase, result, then", [
    pytest.param({"card": "c"}, "explore", RESULT, {"card": "c", "result": RESULT, "explore": RESULT},
                 id="the result is under result and the phase name"),
    pytest.param({"worktree": "/w"}, "worktree", RESULT, {"worktree": "/w", "result": RESULT},
                 id="a reserved phase name keeps the context's value"),
    pytest.param({}, "spec", None, {"result": None, "spec": None}, id="a result of None is bound too"),
])
def test_gate_values(context, phase, result, then):
    assert gate_values(context, phase, result) == then
