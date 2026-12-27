"""Unit: `WorkflowControllerSteps` sends one `workflow` command per git call, every field as given, and translates the
`Result`: `run_git` answers git's output untouched, `None` when git failed; `ref_exists` whether the ref resolves;
`resolve_ref` the stripped commit, `None` on git's exit 1; `ensure_worktree` nothing; `merge_tip` the conflict, whether
the tip was already merged and the unmerged files. A refusal raises `ValueError`, any other failed git exactly
`WorkflowStepError`, a lock wait that ran out `RepositoryBusyError` with the repository, and a merge in progress
`UnfinishedMergeError` with the worktree, each with the workflow's message."""
from pathlib import Path

import pytest

from unlit.modules.runs.adapters.workflow_controller_steps import WorkflowControllerSteps
from unlit.modules.runs.domain.errors import RepositoryBusyError, UnfinishedMergeError, WorkflowStepError
from unlit.modules.runs.domain.steps import TipMerge
from unlit.modules.workflow.contract import (
    CheckRef,
    EnsureWorktree,
    GitFailed,
    GitRan,
    MergeInProgress,
    MergeTip,
    RefChecked,
    RepositoryBusy,
    RunGit,
    StepRefused,
    TipMerged,
    WorktreeEnsured,
)

_Result = GitRan | GitFailed | StepRefused | RefChecked | WorktreeEnsured | RepositoryBusy | TipMerged | MergeInProgress

REPO = Path("/repo")
WORKTREE = Path("/wt/x")
INTEGRATION = Path("/wt/int")

REFUSED = StepRefused("repo is not absolute")
FAILED = GitFailed("fatal: bad", 128)
BUSY = RepositoryBusy("/repo", "lock wait ran out")

AS_REFUSED = (ValueError, "repo is not absolute", {})
AS_FAILED = (WorkflowStepError, "fatal: bad", {})
AS_BUSY = (RepositoryBusyError, "lock wait ran out", {"repo": "/repo"})

LOG = RunGit(REPO, ("log", "-1"))
CHECK = CheckRef(REPO, "main")
REV_PARSE = RunGit(REPO, ("rev-parse", "--verify", "--quiet", "main"))
ENSURE = EnsureWorktree("ub/x", "dev", WORKTREE, REPO)
MERGE = MergeTip(REPO, INTEGRATION, "integrate", "dev", "ub/x")


class _Answering:
    def __init__(self, result: _Result) -> None:
        self.result = result
        self.asked: list[RunGit | CheckRef | EnsureWorktree | MergeTip] = []

    def run_git(self, cmd: RunGit) -> _Result:
        self.asked.append(cmd)
        return self.result

    def check_ref(self, cmd: CheckRef) -> _Result:
        self.asked.append(cmd)
        return self.result

    def ensure_worktree(self, cmd: EnsureWorktree) -> _Result:
        self.asked.append(cmd)
        return self.result

    def merge_tip(self, cmd: MergeTip) -> _Result:
        self.asked.append(cmd)
        return self.result


def _raised(excinfo: pytest.ExceptionInfo[Exception]) -> tuple[type, str, dict[str, object]]:
    return type(excinfo.value), str(excinfo.value), vars(excinfo.value)


@pytest.mark.parametrize("result, expected", [
    (GitRan("abc\n"), "abc\n"),
    (FAILED, None),
])
def test_run_git_answers_the_output_untouched_or_none_when_git_failed(result, expected):
    workflow = _Answering(result)

    answer = WorkflowControllerSteps(workflow).run_git(REPO, ("log", "-1"))

    assert (answer, workflow.asked) == (expected, [LOG])


def test_a_refused_run_git_raises_value_error():
    workflow = _Answering(REFUSED)

    with pytest.raises(AS_REFUSED[0]) as excinfo:
        WorkflowControllerSteps(workflow).run_git(REPO, ("log", "-1"))

    assert (_raised(excinfo), workflow.asked) == (AS_REFUSED, [LOG])


@pytest.mark.parametrize("result, expected", [
    (RefChecked(True), True),
    (RefChecked(False), False),
])
def test_ref_exists_answers_whether_the_ref_resolves(result, expected):
    workflow = _Answering(result)

    answer = WorkflowControllerSteps(workflow).ref_exists(REPO, "main")

    assert (answer, type(answer), workflow.asked) == (expected, bool, [CHECK])


@pytest.mark.parametrize("result, error", [
    (FAILED, AS_FAILED),
    (REFUSED, AS_REFUSED),
])
def test_ref_exists_raises_on_a_failed_git_or_a_refusal(result, error):
    workflow = _Answering(result)

    with pytest.raises(error[0]) as excinfo:
        WorkflowControllerSteps(workflow).ref_exists(REPO, "main")

    assert (_raised(excinfo), workflow.asked) == (error, [CHECK])


@pytest.mark.parametrize("result, expected", [
    (GitRan("0123abc\n"), "0123abc"),
    (GitFailed("exit 1", 1), None),
])
def test_resolve_ref_answers_the_stripped_commit_or_none_on_exit_1(result, expected):
    workflow = _Answering(result)

    answer = WorkflowControllerSteps(workflow).resolve_ref(REPO, "main")

    assert (answer, workflow.asked) == (expected, [REV_PARSE])


@pytest.mark.parametrize("result, error", [
    (FAILED, AS_FAILED),
    (GitFailed("git not found", None), (WorkflowStepError, "git not found", {})),
    (REFUSED, AS_REFUSED),
])
def test_resolve_ref_raises_on_any_other_failed_git_or_a_refusal(result, error):
    workflow = _Answering(result)

    with pytest.raises(error[0]) as excinfo:
        WorkflowControllerSteps(workflow).resolve_ref(REPO, "main")

    assert (_raised(excinfo), workflow.asked) == (error, [REV_PARSE])


def test_an_ensured_worktree_answers_nothing():
    workflow = _Answering(WorktreeEnsured("ub/x", "/wt/x", False, False, True, 0, False))

    answer = WorkflowControllerSteps(workflow).ensure_worktree("ub/x", "dev", WORKTREE, REPO)

    assert (answer, workflow.asked) == (None, [ENSURE])


@pytest.mark.parametrize("result, error", [
    (REFUSED, AS_REFUSED),
    (FAILED, AS_FAILED),
    (BUSY, AS_BUSY),
])
def test_ensure_worktree_raises_on_a_refusal_a_failed_git_or_a_busy_repository(result, error):
    workflow = _Answering(result)

    with pytest.raises(error[0]) as excinfo:
        WorkflowControllerSteps(workflow).ensure_worktree("ub/x", "dev", WORKTREE, REPO)

    assert (_raised(excinfo), workflow.asked) == (error, [ENSURE])


def test_a_merged_tip_answers_the_conflict_the_already_merged_flag_and_the_files():
    workflow = _Answering(
        TipMerged(created=True, conflict=True, files=("a.py", "b.py"), merged=None, already_merged=True, detail="CONFLICT"),
    )

    answer = WorkflowControllerSteps(workflow).merge_tip(REPO, INTEGRATION, "integrate", "dev", "ub/x")

    assert (answer, workflow.asked) == (TipMerge(conflict=True, already_merged=True, files=("a.py", "b.py")), [MERGE])


@pytest.mark.parametrize("result, error", [
    (MergeInProgress("/wt/int", "finish the merge"), (UnfinishedMergeError, "finish the merge", {"worktree": "/wt/int"})),
    (REFUSED, AS_REFUSED),
    (FAILED, AS_FAILED),
    (BUSY, AS_BUSY),
])
def test_merge_tip_raises_on_a_merge_in_progress_a_refusal_a_failed_git_or_a_busy_repository(result, error):
    workflow = _Answering(result)

    with pytest.raises(error[0]) as excinfo:
        WorkflowControllerSteps(workflow).merge_tip(REPO, INTEGRATION, "integrate", "dev", "ub/x")

    assert (_raised(excinfo), workflow.asked) == (error, [MERGE])
