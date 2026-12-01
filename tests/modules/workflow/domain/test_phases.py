import dataclasses
from datetime import timedelta

import pytest
from pydantic import BaseModel

from unlit.modules.workflow.domain.errors import WorkflowError
from unlit.modules.workflow.domain.phases import LAUNCHER_MARGIN, AgentPhase, Goto, Retry, Step, Workflow

LAUNCHER = timedelta(minutes=10)
INPUTS = frozenset({"card", "explore", "branch"})


def step_fn(worktree): return {"ok": True}
def gate_ok(result): return None
def other_gate(result): return None
def other_step_fn(worktree): return {"ok": True}
def other_when(state): return True


def wf(*phases): return Workflow("t", tuple(phases))


def agent(name, **kw):
    kw.setdefault("role", "explorer")
    kw.setdefault("inputs", ("card",))
    kw.setdefault("result", None)
    return AgentPhase(name, **kw)


def check(workflow, *, role_errors=None):
    workflow.validate(launcher_timeout=LAUNCHER, input_names=INPUTS, role_errors=role_errors or {})


class ResultA(BaseModel):
    ok: bool


class ResultB(BaseModel):
    ok: bool


def test_the_launcher_margin_is_five_minutes():
    assert LAUNCHER_MARGIN == timedelta(minutes=5)


def test_defaults_match_the_declared_shape():
    step = Step("a", step_fn)
    assert (step.args, step.gates, step.best_effort, step.when, step.skip_to) == ({}, (), False, None, None)
    assert Step("a", step_fn).args is not Step("b", step_fn).args
    phase = agent("b")
    assert phase.gates == () and phase.retry is None and phase.writes is None
    assert phase.timeout == timedelta(minutes=30) and phase.on_fail is None
    assert Goto("b").max_loops == 1
    assert Retry(2, ("gate_failed",)).on == ("gate_failed",)


@pytest.mark.parametrize("record, name, value", [
    pytest.param(Step("a", step_fn), "name", "b", id="step"),
    pytest.param(agent("a"), "timeout", timedelta(0), id="agent phase"),
    pytest.param(wf(Step("a", step_fn)), "name", "u", id="workflow"),
    pytest.param(Goto("a"), "max_loops", 2, id="goto"),
    pytest.param(Retry(2, ("gate_failed",)), "max_attempts", 3, id="retry"),
])
def test_each_record_is_frozen(record, name, value):
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(record, name, value)


def test_phase_names_and_lookup():
    a, b = Step("a", step_fn), agent("b")
    workflow = wf(a, b)
    assert workflow.phase_names == ("a", "b")
    assert workflow.phase("b") is b


def test_unknown_phase_lookup_lists_known_names():
    with pytest.raises(WorkflowError, match=r"no phase named 'zz'.*a, b") as info:
        wf(Step("a", step_fn), agent("b")).phase("zz")
    assert info.value.phase is None
