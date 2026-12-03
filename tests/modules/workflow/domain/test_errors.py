from pathlib import Path

import pytest

from unlit.modules.workflow.domain.errors import (
    AgentPhaseFailed,
    BoardError,
    BoardLockError,
    EngineError,
    LimitWaitInterrupted,
    RoleBundleError,
    VerifyError,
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


def test_a_verify_error_names_its_argv():
    argv = ["x", "-y"]
    error = VerifyError("could not run x", argv=argv)
    argv.append("-z")
    assert (error.message, error.argv) == ("could not run x", ["x", "-y"])
    assert str(error) == "could not run x (argv=['x', '-y'])"
    assert isinstance(error, RuntimeError)


def test_a_board_error_carries_its_message_and_error_type_and_no_command_line():
    error = BoardError("m", error_type="T")
    assert (error.message, error.error_type, str(error)) == ("m", "T", "m")
    assert isinstance(error, RuntimeError)
    assert not hasattr(error, "argv")
    assert not hasattr(error, "exit_code")
    assert BoardError("m").error_type is None


def test_a_board_lock_error_carries_its_message_and_kind_and_is_no_board_error():
    error = BoardLockError("m", kind="LockTimeoutError")
    assert (str(error), error.message, error.kind) == ("m", "m", "LockTimeoutError")
    assert (isinstance(error, RuntimeError), isinstance(error, BoardError)) == (True, False)
