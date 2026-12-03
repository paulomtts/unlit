from pathlib import Path

import pytest

from unlit.modules.workflow.domain.errors import (
    AgentPhaseFailed,
    EngineError,
    GitError,
    LimitWaitInterrupted,
    RepositoryLockTimeoutError,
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


@pytest.mark.parametrize("given, attributes, text", [
    pytest.param(dict(exit_code=128), ("fatal: no", ["-C", "/r", "status"], 128),
                 "fatal: no (argv=['-C', '/r', 'status'], exit_code=128)", id="an exit code given is kept"),
    pytest.param(dict(), ("fatal: no", ["-C", "/r", "status"], None),
                 "fatal: no (argv=['-C', '/r', 'status'], exit_code=None)", id="an exit code omitted is none"),
])
def test_a_git_error_carries_its_argv_and_exit_code(given, attributes, text):
    error = GitError("fatal: no", argv=["-C", "/r", "status"], **given)

    assert (error.message, error.argv, error.exit_code) == attributes
    assert str(error) == text
    assert isinstance(error, RuntimeError)


def test_a_git_errors_argv_is_a_copy():
    argv = ["-C", "/r", "status"]
    error = GitError("fatal: no", argv=argv, exit_code=1)

    argv.append("--short")

    assert error.argv == ["-C", "/r", "status"]
    assert str(error) == "fatal: no (argv=['-C', '/r', 'status'], exit_code=1)"


def test_a_repository_lock_timeout_carries_its_repository():
    error = RepositoryLockTimeoutError("the git lock of /abs/repo is held by another holder", repo="/abs/repo/")

    assert (error.reason, error.repo) == ("the git lock of /abs/repo is held by another holder", "/abs/repo/")
    assert str(error) == "the git lock of /abs/repo is held by another holder"
    assert isinstance(error, RuntimeError)
