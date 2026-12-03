import pytest

from unlit.modules.workflow.application.services.gate_evaluation import GateEvaluationService
from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.phases import AgentPhase

VALUES = {"result": {"summary": "explored the tree"}}
WARNED = "phase 'explore' gate 'warning' warned: coverage dipped"
MIXED = "phase 'explore' gate 'mixed' warned: soft"
CAUTIOUS = "phase 'explore' gate 'cautious' warned: coverage dipped"
NOT_A_MAPPING = (
    "; a gate returns None to pass or a mapping verdict to fail, and anything else would be read as a pass by accident"
)


def passing(result):
    return None


def warning(result):
    return {"warn": "coverage dipped"}


def blocked(result):
    return {"blocked": "x"}


def empty(result):
    return {}


def mixed(result):
    return {"warn": "soft", "blocked": "x"}


def blocked_with_detail(result):
    return {"detail": "d", "blocked": "x"}


def raising(result):
    raise RuntimeError("the gate itself is broken")


def chatty(result):
    return "looks fine to me"


def empty_list(result):
    return []


def needs_more(result, provided_verification):
    return None


class Unnamed:
    def __call__(self, result):
        return {"blocked": "x"}

    def __repr__(self):
        return "Unnamed()"


class ControlSignal(BaseException):
    """A control-flow signal: a `BaseException` that is not an `Exception`."""


def signalling(result):
    raise ControlSignal()


def explore(*gates) -> AgentPhase:
    return AgentPhase(name="explore", role="explorer", inputs=(), result=None, gates=gates)


def shown(detail):
    if detail is None:
        return None
    return {key: f"{type(value).__name__}: {value}" if isinstance(value, BaseException) else value
            for key, value in detail.items()}


BLOCKED = {"gate": "blocked", "verdict": {"blocked": "x"}, "message": "phase 'explore' gate 'blocked' failed: blocked=x"}


@pytest.mark.parametrize("gates, then", [
    pytest.param((), ("pass", None, []), id="no gates pass"),
    pytest.param((passing,), ("pass", None, []), id="a gate returning None passes"),
    pytest.param((warning,), ("warn", {"warnings": [WARNED]}, [WARNED]), id="a warning is appended once and warns"),
    pytest.param((blocked_with_detail,),
                 ("fail", {"gate": "blocked_with_detail", "verdict": {"detail": "d", "blocked": "x"},
                           "message": "phase 'explore' gate 'blocked_with_detail' failed: blocked=x, detail=d"}, []),
                 id="a failing mapping fails with its sorted message"),
    pytest.param((raising,),
                 ("broken", {"gate": "raising", "reason": "raised", "error": "RuntimeError: the gate itself is broken"},
                  []),
                 id="a raising gate is broken"),
    pytest.param((chatty,),
                 ("broken", {"gate": "chatty", "reason": "not_a_mapping",
                             "error": "EngineError: phase 'explore', function 'chatty': gate returned str" + NOT_A_MAPPING,
                             "returned_type": "str"}, []),
                 id="a str is broken as not a mapping"),
    pytest.param((empty_list,),
                 ("broken", {"gate": "empty_list", "reason": "not_a_mapping",
                             "error": "EngineError: phase 'explore', function 'empty_list': gate returned list"
                                      + NOT_A_MAPPING,
                             "returned_type": "list"}, []),
                 id="an empty list is broken as not a mapping"),
    pytest.param((warning, blocked), ("fail", BLOCKED, [WARNED]), id="a warning before a failure is kept"),
    pytest.param((blocked, raising), ("fail", BLOCKED, []), id="a failure stops the later gates"),
    pytest.param((Unnamed(),),
                 ("fail", {"gate": "Unnamed()", "verdict": {"blocked": "x"},
                           "message": "phase 'explore' gate 'Unnamed()' failed: blocked=x"}, []),
                 id="a gate with no name is named by its repr"),
    pytest.param((empty,),
                 ("fail", {"gate": "empty", "verdict": {}, "message": "phase 'explore' gate 'empty' failed: "}, []),
                 id="an empty mapping fails with an empty message"),
    pytest.param((mixed,), ("warn", {"warnings": [MIXED]}, [MIXED]), id="a warn key wins over the other keys"),
])
def test_evaluate_gates(gates, then):
    warnings: list[str] = []

    verdict = GateEvaluationService().evaluate(explore(*gates), VALUES, warnings)

    assert (verdict.kind, shown(verdict.detail), warnings) == then


def test_an_unbindable_gate_propagates():
    with pytest.raises(EngineError) as caught:
        GateEvaluationService().evaluate(explore(needs_more), VALUES, [])

    assert (caught.value.phase, caught.value.function, caught.value.parameter, caught.value.reason) == (
        "explore", "needs_more", "provided_verification", "no value for a required parameter (available: result)")


def test_a_control_flow_signal_is_not_caught():
    with pytest.raises(ControlSignal):
        GateEvaluationService().evaluate(explore(signalling), VALUES, [])


def test_every_gate_runs_in_order_and_earlier_warnings_stay():
    calls: list[str] = []

    def first(result):
        calls.append("first")
        return None

    def cautious(result):
        calls.append("cautious")
        return {"warn": "coverage dipped"}

    def second(card):
        calls.append("second")
        return None

    warnings = ["earlier"]

    verdict = GateEvaluationService().evaluate(explore(first, cautious, second), {"result": {}, "card": "c1"}, warnings)

    assert calls == ["first", "cautious", "second"]
    assert (verdict.kind, verdict.detail) == ("warn", {"warnings": [CAUTIOUS]})
    assert warnings == ["earlier", CAUTIOUS]


def test_a_broken_verdict_carries_the_gates_own_exception():
    boom = ValueError("boom")

    def exploding(result):
        raise boom

    verdict = GateEvaluationService().evaluate(explore(exploding), VALUES, [])

    assert verdict.kind == "broken"
    assert verdict.detail is not None
    assert verdict.detail["error"] is boom
