from pathlib import Path

import pytest

from unlit.modules.workflow.domain.declaration import DeclarationProblem
from unlit.modules.workflow.domain.errors import (
    AgentPhaseFailed,
    BoardError,
    BoardLockError,
    CheckError,
    CheckpointMismatch,
    EngineError,
    Escalated,
    GitError,
    JournalBusy,
    LaunchFailed,
    LimitWaitInterrupted,
    MergeInProgressError,
    Parked,
    PartlyIgnoredDocumentsError,
    RecordedRunUnreadable,
    RepositoryLockTimeoutError,
    RoleBundleError,
    SlotsRefused,
    SlotWaitInterrupted,
    UntaggedDocumentsError,
    VerifyError,
    WorkflowDeclarationError,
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


def test_an_interrupted_slot_wait_is_an_interrupted_limit_wait_that_names_its_phase():
    error = SlotWaitInterrupted("implement")

    assert error.phase == "implement"
    assert str(error) == "phase 'implement': the slot wait was interrupted by a stop"
    assert isinstance(error, LimitWaitInterrupted)


@pytest.mark.parametrize("coordinates, message", [
    pytest.param({}, "x: y: z", id="the refusal alone"),
    pytest.param({"phase": "implement"}, "phase 'implement': x: y: z", id="with the phase"),
])
def test_refused_slots_are_an_engine_error_whose_text_is_the_refusal(coordinates, message):
    error = SlotsRefused("x: y: z", **coordinates)

    assert isinstance(error, EngineError)
    assert error.reason == "x: y: z"
    assert error.phase == coordinates.get("phase")
    assert str(error) == message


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


SPEC_DOC = "docs/superpowers/specs/task-a.md"
PLAN_DOC = "docs/superpowers/plans/task-a.md"


def test_untagged_documents_carry_the_hash_and_both_paths():
    error = UntaggedDocumentsError(plan_hash="28140e8b", spec_path=SPEC_DOC, plan_path=PLAN_DOC)

    assert (error.plan_hash, error.spec_path, error.plan_path) == ("28140e8b", SPEC_DOC, PLAN_DOC)
    assert str(error) == (
        "docs/superpowers/specs/task-a.md and docs/superpowers/plans/task-a.md have nothing to commit, but no commit on "
        "this branch carries the trailer Plan-Hash: 28140e8b. The documents are tracked and untagged, so a resumed run "
        "would read them as debris. Commit them with the trailer, or remove them, by hand."
    )
    assert isinstance(error, RuntimeError)
    with pytest.raises(TypeError):
        UntaggedDocumentsError("28140e8b", SPEC_DOC, PLAN_DOC)


@pytest.mark.parametrize("paths, document", [
    pytest.param(dict(spec_path=SPEC_DOC, plan_path=None), SPEC_DOC, id="the spec alone"),
    pytest.param(dict(spec_path=None, plan_path=PLAN_DOC), PLAN_DOC, id="the plan alone"),
])
def test_untagged_documents_names_the_one_document(paths, document):
    error = UntaggedDocumentsError(plan_hash="569a1c8b", **paths)

    assert (error.plan_hash, error.spec_path, error.plan_path) == ("569a1c8b", paths["spec_path"], paths["plan_path"])
    assert str(error) == (
        f"{document} has nothing to commit, but no commit on this branch carries the trailer Plan-Hash: 569a1c8b. The "
        "document is tracked and untagged, so a resumed run would read it as debris. Commit it with the trailer, or remove "
        "it, by hand."
    )
    assert isinstance(error, RuntimeError)


def test_untagged_documents_refuses_neither_document():
    with pytest.raises(ValueError, match="got neither") as raised:
        UntaggedDocumentsError(plan_hash="569a1c8b", spec_path=None, plan_path=None)

    assert str(raised.value) == "UntaggedDocumentsError needs a spec_path, a plan_path or both, got neither"


def test_partly_ignored_documents_name_both_paths():
    error = PartlyIgnoredDocumentsError(ignored=SPEC_DOC, tracked=PLAN_DOC)

    assert (error.ignored, error.tracked) == (SPEC_DOC, PLAN_DOC)
    assert str(error) == (
        "git ignores docs/superpowers/specs/task-a.md but not docs/superpowers/plans/task-a.md. The spec and the plan are "
        "committed together or not at all: ignore both paths, or neither."
    )
    assert isinstance(error, RuntimeError)
    with pytest.raises(TypeError):
        PartlyIgnoredDocumentsError(SPEC_DOC, PLAN_DOC)


def test_merge_in_progress_error_names_the_worktree_and_who_must_finish_it():
    error = MergeInProgressError("/abs/wt")

    assert error.worktree == "/abs/wt"
    assert str(error) == (
        "a merge is already in progress in /abs/wt: an earlier conflict was never resolved. A human must finish it -- "
        "resolve the conflict and commit in /abs/wt -- then relaunch."
    )
    assert isinstance(error, RuntimeError)


def test_a_verify_error_names_its_argv():
    argv = ["x", "-y"]
    error = VerifyError("could not run x", argv=argv)
    argv.append("-z")
    assert (error.message, error.argv) == ("could not run x", ["x", "-y"])
    assert str(error) == "could not run x (argv=['x', '-y'])"
    assert isinstance(error, RuntimeError)


def test_check_error_keeps_message_and_a_copy_of_argv():
    argv = ["lint", "--json"]
    error = CheckError("lint exited 2 but reported no finding", argv=argv)
    argv.append("--later")
    assert (error.message, error.argv) == ("lint exited 2 but reported no finding", ["lint", "--json"])
    assert str(error) == "lint exited 2 but reported no finding (argv=['lint', '--json'])"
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


def test_parked_names_the_phase_it_stopped_before():
    parked = Parked("b")

    assert (isinstance(parked, Exception), isinstance(parked, RuntimeError)) == (True, False)
    assert (parked.before_phase, str(parked)) == ("b", "stopped before b")


def test_escalated_names_the_phase_and_the_detail():
    payload = {"unresolved_blockers": ["the thing is broken"]}
    error = Escalated("review", "blocked by critic", result=payload)

    assert (error.phase, error.detail, error.result, str(error)) == (
        "review", "blocked by critic", payload, "review: blocked by critic")
    assert (isinstance(error, Exception), isinstance(error, RuntimeError)) == (True, False)
    bare = Escalated("a", None)
    assert (bare.phase, bare.detail, bare.result, str(bare)) == ("a", None, None, "a: None")


def test_checkpoint_mismatch_carries_its_message():
    message = "checkpoint card-1#3 was saved under digest aa, but workflow 'task' has digest bb"

    error = CheckpointMismatch(message)

    assert (str(error), isinstance(error, Exception), isinstance(error, RuntimeError)) == (message, True, False)


def test_a_declaration_error_holds_its_problems_and_joins_them():
    given = [DeclarationProblem("gates[1]", "a"), DeclarationProblem("", "b")]

    error = WorkflowDeclarationError(given)

    assert (error.problems, str(error), isinstance(error, ValueError)) == (tuple(given), "gates[1]: a; b", True)
    assert (WorkflowDeclarationError([]).problems, str(WorkflowDeclarationError([]))) == ((), "")
