from collections.abc import Mapping
from pathlib import Path
from typing import Protocol

from unlit.kernel.stop import StopSignal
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
    CheckRefResult,
    CheckUnrunnable,
    CheckWorktree,
    CheckWorktreeResult,
    DescribeWorkflows,
    DescribeWorkflowsResult,
    EnsureWorktree,
    EnsureWorktreeResult,
    GitFailed,
    GitRan,
    MergeInProgress,
    MergeTip,
    MergeTipResult,
    RefChecked,
    RefreshRepository,
    RefreshRepositoryResult,
    RepositoryBusy,
    RepositoryRefreshed,
    RunGit,
    RunGitResult,
    SetCardStatus,
    SetCardStatusResult,
    StepRefused,
    SuiteFailed,
    SuiteMissing,
    SuiteStopped,
    SuiteUnrunnable,
    SuiteVerified,
    TaskEditsRefused,
    TipMerged,
    VerifySuite,
    VerifySuiteResult,
    WorkflowsDescribed,
    WorktreeChecked,
    WorktreeEnsured,
)


class _Workflow(Protocol):
    def run_git(self, cmd: RunGit) -> RunGitResult: ...

    def check_ref(self, cmd: CheckRef) -> CheckRefResult: ...

    def ensure_worktree(self, cmd: EnsureWorktree) -> EnsureWorktreeResult: ...

    def merge_tip(self, cmd: MergeTip) -> MergeTipResult: ...

    def verify_suite(self, cmd: VerifySuite) -> VerifySuiteResult: ...

    def check_worktree(self, cmd: CheckWorktree) -> CheckWorktreeResult: ...

    def refresh_repository(self, cmd: RefreshRepository) -> RefreshRepositoryResult: ...

    def set_card_status(self, cmd: SetCardStatus) -> SetCardStatusResult: ...

    def describe_workflows(self, cmd: DescribeWorkflows) -> DescribeWorkflowsResult: ...


class WorkflowControllerSteps:
    """`WorkflowSteps` over the `workflow` module's controller, called in-process: a refusal before anything runs is a
    `ValueError`, a failed step a `WorkflowStepError` (`RepositoryBusyError` for a lock wait that ran out), each with
    the workflow's message; a checker that could not run is the verdict `broken`, never an error."""

    def __init__(self, workflow: _Workflow) -> None:
        self._workflow = workflow

    def run_git(self, repo: Path, argv: tuple[str, ...]) -> str | None:
        match self._workflow.run_git(RunGit(repo, argv)):
            case GitRan(stdout):
                return stdout
            case GitFailed():
                return None
            case StepRefused(message):
                raise ValueError(message)

    def ref_exists(self, repo: Path, ref: str) -> bool:
        match self._workflow.check_ref(CheckRef(repo, ref)):
            case RefChecked(exists):
                return exists
            case GitFailed(message, _code):
                raise WorkflowStepError(message)
            case StepRefused(message):
                raise ValueError(message)

    def resolve_ref(self, repo: Path, ref: str) -> str | None:
        match self._workflow.run_git(RunGit(repo, ("rev-parse", "--verify", "--quiet", ref))):
            case GitRan(stdout):
                return stdout.strip()
            case GitFailed(_message, 1):
                return None
            case GitFailed(message, _code):
                raise WorkflowStepError(message)
            case StepRefused(message):
                raise ValueError(message)

    def ensure_worktree(self, branch: str, base: str, worktree: Path, repo_dir: Path) -> None:
        match self._workflow.ensure_worktree(EnsureWorktree(branch, base, worktree, repo_dir)):
            case WorktreeEnsured():
                return
            case StepRefused(message):
                raise ValueError(message)
            case GitFailed(message, _code):
                raise WorkflowStepError(message)
            case RepositoryBusy(repo, message):
                raise RepositoryBusyError(repo, message)

    def merge_tip(self, repo_dir: Path, worktree: Path, integration_branch: str, base_branch: str, tip: str) -> TipMerge:
        match self._workflow.merge_tip(MergeTip(repo_dir, worktree, integration_branch, base_branch, tip)):
            case TipMerged() as merged:
                return TipMerge(conflict=merged.conflict, already_merged=merged.already_merged, files=merged.files)
            case MergeInProgress(where, message):
                raise UnfinishedMergeError(str(where), message)
            case StepRefused(message):
                raise ValueError(message)
            case GitFailed(message, _code):
                raise WorkflowStepError(message)
            case RepositoryBusy(repo, message):
                raise RepositoryBusyError(repo, message)

    def verify_suite(
        self, worktree: Path, commands: tuple[str, ...], allow_no_verification: bool, stop: StopSignal | None = None,
    ) -> SuiteVerdict:
        match self._workflow.verify_suite(VerifySuite(worktree, commands, allow_no_verification, stop)):
            case SuiteVerified():
                return SuiteVerdict("verified")
            case SuiteMissing(detail):
                return SuiteVerdict("missing", detail)
            case SuiteFailed(detail):
                return SuiteVerdict("failed", detail)
            case SuiteStopped(detail):
                return SuiteVerdict("stopped", detail)
            case SuiteUnrunnable(message):
                raise WorkflowStepError(message)
            case StepRefused(message):
                raise ValueError(message)

    def check(self, worktree: Path, checks: CheckConfig) -> CheckVerdict:
        match self._workflow.check_worktree(CheckWorktree(worktree, tuple(checks.commands), tuple(checks.protected))):
            case WorktreeChecked(report):
                return CheckVerdict("clean" if report["clean"] else "findings", report)
            case CheckUnrunnable(message):
                return CheckVerdict("broken", None, message)
            case StepRefused(message):
                raise ValueError(message)

    def refresh_repository(self, repo: Path) -> bool:
        match self._workflow.refresh_repository(RefreshRepository(repo)):
            case RepositoryRefreshed(fetched):
                return fetched
            case RepositoryBusy(where, message):
                raise RepositoryBusyError(where, message)
            case GitFailed(message, _code):
                raise WorkflowStepError(message)
            case StepRefused(message):
                raise ValueError(message)

    def set_card_status(self, repo: Path, card_id: str, status: str) -> None:
        match self._workflow.set_card_status(SetCardStatus(repo, card_id, status)):
            case CardStatusSet():
                return
            case BoardFailed(message):
                raise CardStatusError(message)
            case StepRefused(message):
                raise ValueError(message)

    def workflow_digests(self, max_fixes: int | None, task_edits: Mapping[str, object] | None) -> Mapping[str, str]:
        match self._workflow.describe_workflows(DescribeWorkflows(max_fixes, task_edits)):
            case WorkflowsDescribed(workflows):
                return {each.name: each.digest for each in workflows}
            case TaskEditsRefused(problems):
                raise InvalidWorkflowError([(each.key, each.message) for each in problems])

    def agent_phases(self) -> AgentPhases:
        match self._workflow.describe_workflows(DescribeWorkflows()):
            case WorkflowsDescribed(workflows):
                described = {each.name: each.agent_phases for each in workflows}
                return AgentPhases.of(described["task"], described["integrate"])
            case TaskEditsRefused(problems):
                raise InvalidWorkflowError([(each.key, each.message) for each in problems])
