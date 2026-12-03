from pathlib import Path

import pytest

from unlit.modules.workflow.domain.errors import (
    AgentPhaseFailed,
    EngineError,
    JournalBusy,
    LaunchFailed,
    LimitWaitInterrupted,
    RecordedRunUnreadable,
    RoleBundleError,
    WorkflowError,
)


def test_an_agent_phase_failure_carries_its_coordinates():
    error = AgentPhaseFailed("review", outcome="gate_failed", detail="2 blockers")
    assert (error.phase, error.outcome, error.detail, error.result) == ("review", "gate_failed", "2 blockers", None)
    assert str(error) == "phase 'review' ended gate_failed: 2 blockers"
    assert isinstance(error, RuntimeError)
    payload = {"unresolved_blockers": ["b1", "b2"]}
    assert AgentPhaseFailed("review", outcome="gate_failed", detail="2 blockers", result=payload).result == payload


def test_an_interrupted_limit_wait_names_its_phase():
    error = LimitWaitInterrupted("build")
    assert error.phase == "build"
    assert str(error) == "phase 'build': the usage-limit wait was interrupted by a stop"
    assert isinstance(error, RuntimeError)


@pytest.mark.parametrize("coordinates, message", [
    pytest.param({}, "bad", id="reason only"),
    pytest.param({"phase": "p"}, "phase 'p': bad", id="phase only"),
    pytest.param({"function": "f"}, "function 'f': bad", id="function only"),
    pytest.param({"parameter": "x"}, "parameter 'x': bad", id="parameter only"),
    pytest.param({"phase": "p", "parameter": "x"}, "phase 'p', parameter 'x': bad", id="phase and parameter"),
    pytest.param({"phase": "p", "function": "f", "parameter": "x"}, "phase 'p', function 'f', parameter 'x': bad",
                 id="all three"),
])
def test_an_engine_error_message_names_the_coordinates_it_has(coordinates, message):
    assert str(EngineError("bad", **coordinates)) == message


def test_an_engine_error_keeps_its_reason_and_coordinates():
    error = EngineError("bad", phase="p", function="f", parameter="x")
    assert (error.reason, error.phase, error.function, error.parameter) == ("bad", "p", "f", "x")
    assert isinstance(error, RuntimeError)
    bare = EngineError("bad")
    assert (bare.reason, bare.phase, bare.function, bare.parameter) == ("bad", None, None, None)


def test_a_workflow_error_names_the_phase():
    error = WorkflowError("boom", phase="spec")
    assert isinstance(error, ValueError)
    assert error.phase == "spec"
    assert str(error) == "phase 'spec': boom"
    bare = WorkflowError("boom")
    assert bare.phase is None
    assert str(bare) == "boom"


def test_a_role_bundle_error_names_the_role_the_reason_and_the_path():
    error = RoleBundleError("no such role bundle", role="coder", path=Path("/x/coder"))
    assert (error.reason, error.role, error.path) == ("no such role bundle", "coder", Path("/x/coder"))
    assert str(error) == "role 'coder': no such role bundle (/x/coder)"
    assert isinstance(error, RuntimeError)


def test_a_launch_failure_carries_its_kind_and_message():
    error = LaunchFailed("IsolationUnavailable", "bwrap: bwrap --bind / / true exited 1")
    assert (error.kind, error.message, str(error)) == (
        "IsolationUnavailable", "bwrap: bwrap --bind / / true exited 1",
        "IsolationUnavailable: bwrap: bwrap --bind / / true exited 1")
    assert isinstance(error, RuntimeError)


def test_a_busy_journal_is_a_runtime_error():
    error = JournalBusy("the journal gave up after 5 attempt(s)")
    assert (str(error), isinstance(error, RuntimeError)) == ("the journal gave up after 5 attempt(s)", True)


def test_an_unreadable_recorded_run_carries_its_reason():
    error = RecordedRunUnreadable("LookupError: run 'r0' has no events")

    assert (error.reason, str(error), isinstance(error, RuntimeError)) == (
        "LookupError: run 'r0' has no events", "LookupError: run 'r0' has no events", True)
