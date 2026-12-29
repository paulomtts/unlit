"""Unit: `WorkflowControllerSteps` sends one `workflow` command per call, every field as given, and translates the
`Result`: `run_git` answers git's output untouched, `None` when git failed; `ref_exists` whether the ref resolves;
`resolve_ref` the stripped commit, `None` on git's exit 1; `ensure_worktree` nothing; `merge_tip` the conflict,
whether the tip was already merged and the unmerged files; `verify_suite` the suite's verdict with its detail, the
caller's stop sent along; `check` `clean` or `findings` by the report's `clean`, with the report, and `broken` with
the message when a checker could not run, its commands and protected paths sent as tuples in the order given;
`refresh_repository` whether `origin` was fetched; `set_card_status` nothing; `workflow_digests` each workflow's
digest by its name; `agent_phases` the agent phases of the workflows named `task` and `integrate`, by
`AgentPhases.of`. A refusal raises `ValueError`, any other failed git or a suite that could not start exactly
`WorkflowStepError`, a lock wait that ran out `RepositoryBusyError` with the repository, a merge in progress
`UnfinishedMergeError` with the worktree and a failed board `CardStatusError`, each with the workflow's message; a
refused flow raises `InvalidWorkflowError` with its problems in the order given."""
from pathlib import Path

import pytest

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.adapters.workflow_controller_steps import WorkflowControllerSteps
from unlit.modules.runs.contract import CheckConfig
from unlit.modules.runs.domain.errors import (
    CardStatusError,
    InvalidWorkflowError,
    RepositoryBusyError,
    UnfinishedMergeError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.settings import AgentPhases
from unlit.modules.runs.domain.steps import CheckVerdict, SuiteVerdict, TipMerge
from unlit.modules.workflow.contract import (
    BoardFailed,
    CardStatusSet,
    CheckRef,
    CheckUnrunnable,
    CheckWorktree,
    DeclarationProblem,
    DescribeWorkflows,
    EnsureWorktree,
    GitFailed,
    GitRan,
    MergeInProgress,
    MergeTip,
    RefChecked,
    RefreshRepository,
    RepositoryBusy,
    RepositoryRefreshed,
    RunGit,
    SetCardStatus,
    StepRefused,
    SuiteFailed,
    SuiteMissing,
    SuiteStopped,
    SuiteUnrunnable,
    SuiteVerified,
    TaskEditsRefused,
    TipMerged,
    VerifySuite,
    WorkflowDescription,
    WorkflowsDescribed,
    WorktreeChecked,
    WorktreeEnsured,
)

_Result = (
    GitRan | GitFailed | StepRefused | RefChecked | WorktreeEnsured | RepositoryBusy | TipMerged | MergeInProgress
    | SuiteVerified | SuiteMissing | SuiteFailed | SuiteStopped | SuiteUnrunnable | WorktreeChecked | CheckUnrunnable
    | RepositoryRefreshed | CardStatusSet | BoardFailed | WorkflowsDescribed | TaskEditsRefused
)
_Command = (
    RunGit | CheckRef | EnsureWorktree | MergeTip | VerifySuite | CheckWorktree | RefreshRepository | SetCardStatus
    | DescribeWorkflows
)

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

STOP = StopSignal()
VERIFY = VerifySuite(WORKTREE, ("pytest -q",), True, STOP)
CHECKS = CheckConfig(commands=["pytest", "ruff"], protected=["docs"])
CHECK_WORKTREE = CheckWorktree(WORKTREE, ("pytest", "ruff"), ("docs",))
CLEAN_REPORT = {"clean": True, "count": 0, "findings": [], "detail": "", "protected": {}}
FINDINGS_REPORT = {"clean": False, "count": 1, "findings": [{"rule": "E501"}], "detail": "1 finding", "protected": {}}

REFRESH = RefreshRepository(REPO)
SET_STATUS = SetCardStatus(REPO, "card-1", "done")
DESCRIBE = DescribeWorkflows(2, {"steps": {}})


class _Answering:
    def __init__(self, result: _Result) -> None:
        self.result = result
        self.asked: list[_Command] = []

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

    def verify_suite(self, cmd: VerifySuite) -> _Result:
        self.asked.append(cmd)
        return self.result

    def check_worktree(self, cmd: CheckWorktree) -> _Result:
        self.asked.append(cmd)
        return self.result

    def refresh_repository(self, cmd: RefreshRepository) -> _Result:
        self.asked.append(cmd)
        return self.result

    def set_card_status(self, cmd: SetCardStatus) -> _Result:
        self.asked.append(cmd)
        return self.result

    def describe_workflows(self, cmd: DescribeWorkflows) -> _Result:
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


@pytest.mark.parametrize("result, expected", [
    (SuiteVerified(), SuiteVerdict("verified")),
    (SuiteMissing("no suite: pass --verify"), SuiteVerdict("missing", "no suite: pass --verify")),
    (SuiteFailed("pytest -q exited 1"), SuiteVerdict("failed", "pytest -q exited 1")),
    (SuiteStopped("stop asked while waiting"), SuiteVerdict("stopped", "stop asked while waiting")),
])
def test_verify_suite_answers_the_verdict_and_sends_the_stop(result, expected):
    workflow = _Answering(result)

    answer = WorkflowControllerSteps(workflow).verify_suite(WORKTREE, ("pytest -q",), True, STOP)

    assert (answer, workflow.asked) == (expected, [VERIFY])


@pytest.mark.parametrize("result, error", [
    (SuiteUnrunnable("pytest: not found"), (WorkflowStepError, "pytest: not found", {})),
    (REFUSED, AS_REFUSED),
])
def test_verify_suite_raises_on_an_unrunnable_suite_or_a_refusal(result, error):
    workflow = _Answering(result)

    with pytest.raises(error[0]) as excinfo:
        WorkflowControllerSteps(workflow).verify_suite(WORKTREE, ("pytest -q",), True, STOP)

    assert (_raised(excinfo), workflow.asked) == (error, [VERIFY])


def test_verify_suite_without_a_stop_sends_none_and_the_empty_suite_as_given():
    workflow = _Answering(SuiteMissing("no suite: pass --verify"))

    answer = WorkflowControllerSteps(workflow).verify_suite(WORKTREE, (), False)

    assert (answer, workflow.asked) == (
        SuiteVerdict("missing", "no suite: pass --verify"),
        [VerifySuite(WORKTREE, (), False, None)],
    )


@pytest.mark.parametrize("report, kind", [
    (CLEAN_REPORT, "clean"),
    (FINDINGS_REPORT, "findings"),
])
def test_check_answers_clean_or_findings_with_the_workflows_report(report, kind):
    workflow = _Answering(WorktreeChecked(report))

    answer = WorkflowControllerSteps(workflow).check(WORKTREE, CHECKS)

    sent_types = [(type(sent.commands), type(sent.protected)) for sent in workflow.asked]
    assert (answer, workflow.asked, sent_types) == (CheckVerdict(kind, report), [CHECK_WORKTREE], [(tuple, tuple)])


def test_check_sends_the_commands_in_order_and_no_protected_paths_as_an_empty_tuple():
    workflow = _Answering(WorktreeChecked(CLEAN_REPORT))

    answer = WorkflowControllerSteps(workflow).check(WORKTREE, CheckConfig(commands=["ruff", "pytest", "ruff"]))

    assert (answer, workflow.asked) == (
        CheckVerdict("clean", CLEAN_REPORT),
        [CheckWorktree(WORKTREE, ("ruff", "pytest", "ruff"), ())],
    )


def test_an_unrunnable_checker_is_the_verdict_broken_never_an_error():
    workflow = _Answering(CheckUnrunnable("ruff: not found"))

    answer = WorkflowControllerSteps(workflow).check(WORKTREE, CHECKS)

    assert (answer, workflow.asked) == (CheckVerdict("broken", None, "ruff: not found"), [CHECK_WORKTREE])


def test_a_refused_check_raises_value_error():
    workflow = _Answering(REFUSED)

    with pytest.raises(AS_REFUSED[0]) as excinfo:
        WorkflowControllerSteps(workflow).check(WORKTREE, CHECKS)

    assert (_raised(excinfo), workflow.asked) == (AS_REFUSED, [CHECK_WORKTREE])


@pytest.mark.parametrize("result, expected", [
    (RepositoryRefreshed(True), True),
    (RepositoryRefreshed(False), False),
])
def test_refresh_repository_answers_whether_origin_was_fetched(result, expected):
    workflow = _Answering(result)

    answer = WorkflowControllerSteps(workflow).refresh_repository(REPO)

    assert (answer, type(answer), workflow.asked) == (expected, bool, [REFRESH])


@pytest.mark.parametrize("result, error", [
    (BUSY, AS_BUSY),
    (FAILED, AS_FAILED),
    (GitFailed("git not found", None), (WorkflowStepError, "git not found", {})),
    (REFUSED, AS_REFUSED),
])
def test_refresh_repository_raises_on_a_busy_repository_a_failed_git_or_a_refusal(result, error):
    workflow = _Answering(result)

    with pytest.raises(error[0]) as excinfo:
        WorkflowControllerSteps(workflow).refresh_repository(REPO)

    assert (_raised(excinfo), workflow.asked) == (error, [REFRESH])


def test_a_set_card_status_answers_nothing():
    workflow = _Answering(CardStatusSet("card-1", "done"))

    answer = WorkflowControllerSteps(workflow).set_card_status(REPO, "card-1", "done")

    assert (answer, workflow.asked) == (None, [SET_STATUS])


@pytest.mark.parametrize("result, error", [
    (BoardFailed("board is locked"), (CardStatusError, "board is locked", {})),
    (REFUSED, AS_REFUSED),
])
def test_set_card_status_raises_on_a_failed_board_or_a_refusal(result, error):
    workflow = _Answering(result)

    with pytest.raises(error[0]) as excinfo:
        WorkflowControllerSteps(workflow).set_card_status(REPO, "card-1", "done")

    assert (_raised(excinfo), workflow.asked) == (error, [SET_STATUS])


def test_workflow_digests_answers_each_digest_by_workflow_name():
    workflow = _Answering(WorkflowsDescribed((
        WorkflowDescription("task", "digest-task", ("plan", "implement")),
        WorkflowDescription("integrate", "digest-integrate", ()),
    )))

    answer = WorkflowControllerSteps(workflow).workflow_digests(2, {"steps": {}})

    assert (answer, workflow.asked) == ({"task": "digest-task", "integrate": "digest-integrate"}, [DESCRIBE])


def test_workflow_digests_with_no_cap_no_edits_and_no_workflows_answers_an_empty_mapping():
    workflow = _Answering(WorkflowsDescribed(()))

    answer = WorkflowControllerSteps(workflow).workflow_digests(None, None)

    assert (answer, workflow.asked) == ({}, [DescribeWorkflows(None, None)])


def test_a_refused_flow_raises_invalid_workflow_error_with_the_problems_in_order():
    workflow = _Answering(TaskEditsRefused((
        DeclarationProblem("gates[1]", "is empty"),
        DeclarationProblem("", "the flow has no task"),
    )))

    with pytest.raises(InvalidWorkflowError) as excinfo:
        WorkflowControllerSteps(workflow).workflow_digests(2, {"steps": {}})

    problems = (("gates[1]", "is empty"), ("", "the flow has no task"))
    expected = (InvalidWorkflowError, "gates[1]: is empty; the flow has no task", {"problems": problems})
    assert (_raised(excinfo), workflow.asked) == (expected, [DESCRIBE])


def test_agent_phases_answers_the_task_and_integrate_phases_and_asks_one_bare_description():
    workflow = _Answering(WorkflowsDescribed((
        WorkflowDescription("task", "digest-task", ("plan", "implement")),
        WorkflowDescription("integrate", "digest-integrate", ("resolve",)),
    )))

    answer = WorkflowControllerSteps(workflow).agent_phases()

    assert (answer, workflow.asked) == (
        AgentPhases(("plan", "implement"), ("plan", "implement", "resolve")), [DescribeWorkflows()],
    )


def test_agent_phases_finds_the_workflows_by_name_and_ignores_any_other():
    workflow = _Answering(WorkflowsDescribed((
        WorkflowDescription("integrate", "digest-integrate", ("review", "resolve")),
        WorkflowDescription("task", "digest-task", ("plan", "review")),
        WorkflowDescription("repair", "digest-repair", ("fix",)),
    )))

    answer = WorkflowControllerSteps(workflow).agent_phases()

    assert (answer, workflow.asked) == (
        AgentPhases(("plan", "review"), ("plan", "review", "resolve")), [DescribeWorkflows()],
    )


def test_a_refused_description_of_the_agent_phases_raises_invalid_workflow_error_with_the_problems_in_order():
    workflow = _Answering(TaskEditsRefused((
        DeclarationProblem("gates[1]", "is empty"),
        DeclarationProblem("", "the flow has no task"),
    )))

    with pytest.raises(InvalidWorkflowError) as excinfo:
        WorkflowControllerSteps(workflow).agent_phases()

    problems = (("gates[1]", "is empty"), ("", "the flow has no task"))
    expected = (InvalidWorkflowError, "gates[1]: is empty; the flow has no task", {"problems": problems})
    assert (_raised(excinfo), workflow.asked) == (expected, [DescribeWorkflows()])
