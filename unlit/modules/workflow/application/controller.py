from pathlib import Path

from unlit.modules.workflow.application.logic.profile_flows import profile_problems, unknown_flow
from unlit.modules.workflow.application.logic.repository_git import required_repo
from unlit.modules.workflow.application.logic.slot_wait import SLOT_INTERRUPTED_DETAIL
from unlit.modules.workflow.application.services.board_service import BoardService
from unlit.modules.workflow.application.services.check_service import CheckService
from unlit.modules.workflow.application.services.declared_workflows_service import DeclaredWorkflowsService
from unlit.modules.workflow.application.services.integrate_service import IntegrateService
from unlit.modules.workflow.application.services.merge_gate_service import MergeGateService
from unlit.modules.workflow.application.services.repository_git_service import RepositoryGitService
from unlit.modules.workflow.application.services.rollup import RollupService
from unlit.modules.workflow.application.services.suite_verdict_service import SuiteVerdictService
from unlit.modules.workflow.application.services.walk_service import WalkService
from unlit.modules.workflow.application.services.worktree_service import WorktreeService
from unlit.modules.workflow.contract import (
    AddCardComment,
    AddCardCommentResult,
    BoardFailed,
    BoardLockHeld,
    BoardLockRefused,
    BoardRefused,
    BoardRootsRead,
    CardCommentAdded,
    CardCommentsListed,
    CardRead,
    CardStatusSet,
    CardTreeRead,
    CheckFlows,
    CheckFlowsResult,
    CheckpointMismatched,
    CheckRef,
    CheckRefResult,
    CheckUnrunnable,
    CheckWorktree,
    CheckWorktreeResult,
    DeclarationProblem,
    DescribeWorkflows,
    DescribeWorkflowsResult,
    EnsureWorktree,
    EnsureWorktreeResult,
    ExplainFlow,
    ExplainFlowResult,
    ExplainTask,
    ExplainTaskResult,
    FlowsChecked,
    FlowsRefused,
    GitFailed,
    GitRan,
    HoldBoardLock,
    HoldBoardLockResult,
    ListCardComments,
    ListCardCommentsResult,
    MeasureMerge,
    MeasureMergeResult,
    MergeInProgress,
    MergeMeasured,
    MergeTip,
    MergeTipResult,
    ReadBoardRoots,
    ReadBoardRootsResult,
    ReadCard,
    ReadCardResult,
    ReadCardTree,
    ReadCardTreeResult,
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
    SubtaskWalked,
    SuiteStopped,
    SuiteUnrunnable,
    TaskEditsRefused,
    TipMerged,
    UnknownFlow,
    VerifySuite,
    VerifySuiteResult,
    WalkBusy,
    WalkRefused,
    WalkSubtask,
    WalkSubtaskResult,
    WorkflowsDescribed,
    WorktreeChecked,
    WorktreeEnsured,
)
from unlit.modules.workflow.domain.errors import (
    BoardError,
    BoardLockError,
    CheckError,
    CheckpointMismatch,
    EngineError,
    GitError,
    JournalBusy,
    MergeInProgressError,
    RepositoryLockTimeoutError,
    SlotWaitInterrupted,
    UncommittedError,
    VerifyError,
    WorkflowDeclarationError,
)

FLOW_REFUSED = "the run's recorded flow no longer resolves: {error}"
"""The message of a walk refused because the run's flow no longer resolves."""


class WorkflowController:
    """The workflow module's use cases."""

    def __init__(
        self,
        walk: WalkService,
        *,
        worktree: WorktreeService,
        integrate: IntegrateService,
        merge_gate: MergeGateService,
        repository: RepositoryGitService,
        suite: SuiteVerdictService,
        checks: CheckService,
        rollup: RollupService,
        workflows: DeclaredWorkflowsService,
        board: BoardService,
    ) -> None:
        self._walk = walk
        self._worktree = worktree
        self._integrate = integrate
        self._merge_gate = merge_gate
        self._repository = repository
        self._suite = suite
        self._checks = checks
        self._rollup = rollup
        self._workflows = workflows
        self._board = board

    def describe_workflows(self, cmd: DescribeWorkflows) -> DescribeWorkflowsResult:
        """Every declared workflow with its name, current digest and agent phase names: with no `cmd.max_fixes`, `task`
        then `integrate`; with a `cmd.max_fixes` of at least 1, the checked `task` for that cap, `integrate`, then
        `repair` for that cap. With `cmd.task_edits`, `task` and `repair` are those the flow composes into. Compiles
        nothing.

        `WorkflowsDescribed` with the workflows; with no `cmd.task_edits`, the same for equal `max_fixes`.
        `TaskEditsRefused` with every problem of the flow's first failing stage when it does not resolve. Any other
        exception propagates."""
        try:
            return WorkflowsDescribed(self._workflows.describe(cmd.max_fixes, cmd.task_edits))
        except WorkflowDeclarationError as error:
            return TaskEditsRefused(error.problems)

    def explain_task(self, cmd: ExplainTask) -> ExplainTaskResult:
        """The run's `task` phase by phase: the checked `task` for `cmd.max_fixes` when given, composed from
        `cmd.task_edits` when given.

        `TaskExplained` with one line per phase, what the flow leaves out, its warnings and the workflow's digest; with
        no `cmd.task_edits`, the bundled `task`, nothing left out and no warning. `TaskEditsRefused` with every problem
        of the flow's first failing stage when it does not resolve. A role bundle that does not load, and any other
        exception, propagates."""
        try:
            return self._workflows.explain_task(cmd.max_fixes, cmd.task_edits)
        except WorkflowDeclarationError as error:
            return TaskEditsRefused(error.problems)

    def check_flows(self, cmd: CheckFlows) -> CheckFlowsResult:
        """Every flow of `cmd.flows`, in order, described as `describe_workflows` describes it with `cmd.max_fixes`.

        `FlowsChecked` when each resolves. `FlowsRefused` with the problems of every refused flow, flow by flow in the
        order of `cmd.flows`, each keyed `workflow.<flow>.<key>`, or `workflow.<flow>` for a problem of the whole flow.
        Any other exception propagates."""
        problems: list[DeclarationProblem] = []
        for name, document in cmd.flows.items():
            try:
                self._workflows.describe(cmd.max_fixes, document)
            except WorkflowDeclarationError as error:
                problems.extend(profile_problems(name, error.problems))
        return FlowsRefused(tuple(problems)) if problems else FlowsChecked()

    def explain_flow(self, cmd: ExplainFlow) -> ExplainFlowResult:
        """The flow `cmd.name` of `cmd.flows` phase by phase, as `explain_task` explains it with `cmd.max_fixes`: `task`
        not in `cmd.flows` is the bundled `task`.

        `UnknownFlow` with `cmd.name` and the names of `cmd.flows`, sorted, when `cmd.name` is neither one of them nor
        `task`; nothing is composed. `TaskExplained` as `explain_task` gives it. `FlowsRefused` with the flow's problems
        keyed as `check_flows` keys them when it does not resolve. A role bundle that does not load, and any other
        exception, propagates."""
        known = unknown_flow(cmd.name, cmd.flows)
        if known is not None:
            return UnknownFlow(cmd.name, known)
        try:
            return self._workflows.explain_task(cmd.max_fixes, cmd.flows.get(cmd.name))
        except WorkflowDeclarationError as error:
            return FlowsRefused(profile_problems(cmd.name, error.problems))

    def walk_subtask(self, cmd: WalkSubtask) -> WalkSubtaskResult:
        """Walk one subtask through its workflow to an end.

        `SubtaskWalked` with the summary when the walk ended `done`, `escalated` or `stopped`. `WalkRefused` with the
        phase at fault (or `None`) and the message for a wiring or workflow fault (an extra key the engine owns, a
        document path that cannot be resolved, a missing runner, an unresolvable input, a `repair` walk with no
        checker): nothing more recorded. `WalkRefused` with no phase and `the run's recorded flow no longer resolves:
        <problems>` when `cmd.task_edits` does not resolve: nothing recorded, run or asked of git.
        `CheckpointMismatched` when `cmd.resume_from` was saved under another digest of the workflow: nothing run or
        recorded. `WalkBusy` when a journal write gave up: the walk's stop triggered when it has one, nothing more
        written. A `BaseException` that is not an `Exception` propagates.
        """
        try:
            return SubtaskWalked(self._walk.walk(cmd))
        except WorkflowDeclarationError as error:
            return WalkRefused(None, FLOW_REFUSED.format(error=error))
        except EngineError as error:
            return WalkRefused(error.phase, str(error))
        except CheckpointMismatch as error:
            return CheckpointMismatched(str(error))
        except JournalBusy as error:
            return WalkBusy(str(error))

    def run_git(self, cmd: RunGit) -> RunGitResult:
        """Run `git -C <repo> <argv...>` once, with no lock and no shell.

        `GitRan` with git's whole stdout, untouched, when git exited 0. `GitFailed` with the error's text and git's exit
        code (`None` when git could not start) when git exited non-zero or could not start. `StepRefused` when `repo` is
        not an absolute path or `argv` is empty: git does not run. Any other exception propagates."""
        try:
            return GitRan(self._repository.run(cmd.repo, cmd.argv))
        except ValueError as error:
            return StepRefused(str(error))
        except GitError as error:
            return GitFailed(str(error), error.exit_code)

    def check_ref(self, cmd: CheckRef) -> CheckRefResult:
        """Ask whether `ref` resolves, by `git -C <repo> rev-parse --verify --quiet <ref>`, with no lock.

        `RefChecked(True)` on git's exit 0, `RefChecked(False)` on its exit 1. `GitFailed` for any other git failure
        (a broken repository, git not startable), never read as absent. `StepRefused` when `repo` is not an absolute path
        or `ref` is blank: git does not run. Any other exception propagates."""
        try:
            return RefChecked(self._repository.ref_exists(cmd.repo, cmd.ref))
        except ValueError as error:
            return StepRefused(str(error))
        except GitError as error:
            return GitFailed(str(error), error.exit_code)

    def refresh_repository(self, cmd: RefreshRepository) -> RefreshRepositoryResult:
        """Under one hold of the repository's git lock: list its remotes, fetch `origin` when it is exactly one of them,
        then prune its worktree records.

        `RepositoryRefreshed` saying whether the fetch ran, when every command ran. `RepositoryBusy` when the lock's wait
        ran out: no git command ran. `GitFailed` when a command failed: no later command ran, the lock released.
        `StepRefused` when `repo` is not an absolute path: no lock taken, no git run. Any other exception propagates."""
        try:
            return RepositoryRefreshed(self._repository.refresh(cmd.repo))
        except ValueError as error:
            return StepRefused(str(error))
        except GitError as error:
            return GitFailed(str(error), error.exit_code)
        except RepositoryLockTimeoutError as error:
            return RepositoryBusy(error.repo, str(error))

    def ensure_worktree(self, cmd: EnsureWorktree) -> EnsureWorktreeResult:
        """Make sure `branch` is checked out in a worktree at `worktree` of the repository at `repo_dir`, as
        `WorktreeService.ensure` does, with `fast_forward` as given.

        `WorktreeEnsured` with what the worktree step reported; `base_fast_forwarded` false unless the base moved.
        `StepRefused` with the step's message for a blank `branch` or `base`, or a `worktree` or `repo_dir` that is not
        an absolute path: git does not run. `GitFailed` when a git command failed. `RepositoryBusy` when the
        repository's lock wait ran out. Any other exception propagates."""
        try:
            report = self._worktree.ensure(cmd.branch, cmd.base, cmd.worktree, cmd.repo_dir, cmd.fast_forward)
        except ValueError as error:
            return StepRefused(str(error))
        except GitError as error:
            return GitFailed(str(error), error.exit_code)
        except RepositoryLockTimeoutError as error:
            return RepositoryBusy(error.repo, str(error))
        return WorktreeEnsured(
            branch=report["branch"],
            worktree=report["worktree"],
            branch_existed=report["branch_existed"],
            worktree_existed=report["worktree_existed"],
            created=report["created"],
            commit_count=report["commit_count"],
            base_fast_forwarded=report.get("base_fast_forwarded", False),
        )

    def merge_tip(self, cmd: MergeTip) -> MergeTipResult:
        """Merge `tip` into `integration_branch` at `worktree`, as `IntegrateService.merge_tip` does.

        `TipMerged` with what the merge step reported, `files` as a tuple in git's order; a conflict is a `TipMerged`
        with `conflict` true, the merge left in progress for a resolver. `MergeInProgress` with the worktree and the
        message telling a human to finish it, when a merge was already in progress: nothing ran. `StepRefused` with the
        step's message for a blank name or a path that is not absolute: git does not run. `GitFailed` for any other git
        failure. `RepositoryBusy` when the lock wait of the worktree step ran out. Any other exception propagates."""
        try:
            report = self._integrate.merge_tip(cmd.repo_dir, cmd.worktree, cmd.integration_branch, cmd.base_branch, cmd.tip)
        except MergeInProgressError as error:
            return MergeInProgress(error.worktree, str(error))
        except ValueError as error:
            return StepRefused(str(error))
        except GitError as error:
            return GitFailed(str(error), error.exit_code)
        except RepositoryLockTimeoutError as error:
            return RepositoryBusy(error.repo, str(error))
        return TipMerged(
            created=report["created"],
            conflict=report["conflict"],
            files=tuple(report["files"]),
            merged=report["merged"],
            already_merged=report["already_merged"],
            detail=report["detail"],
        )

    def measure_merge(self, cmd: MeasureMerge) -> MeasureMergeResult:
        """Read what git says about the merge in `worktree`, as `MergeGateService.measure_merge` does, changing nothing.

        `MergeMeasured` with whether a merge is in progress, the porcelain status untouched and the marked files as a
        tuple in git's order. `GitFailed` when a git command failed. An `OSError` reading a touched file, and any other
        exception, propagates."""
        try:
            report = self._merge_gate.measure_merge(cmd.worktree)
        except GitError as error:
            return GitFailed(str(error), error.exit_code)
        return MergeMeasured(
            merge_in_progress=report["merge_in_progress"],
            status=report["status"],
            marked_files=tuple(report["marked_files"]),
        )

    def verify_suite(self, cmd: VerifySuite) -> VerifySuiteResult:
        """Judge the verification suite `commands` in `worktree`, as `SuiteVerdictService.judge` does.

        `SuiteVerified` when every command passed, or the suite was empty and `allow_no_verification` is true: nothing
        ran for an empty suite. `SuiteMissing` with the verification gate's detail when the suite was empty and not
        allowed to be skipped: nothing ran. `SuiteFailed` with the suite's detail when a command failed: no later
        command ran. `SuiteStopped` with `SLOT_INTERRUPTED_DETAIL` when `stop` was asked while the suite waited for a
        slot: nothing ran. `SuiteUnrunnable` naming the command when one could not start. `StepRefused` with the message when
        `worktree` is not an existing absolute folder or the commands are malformed: nothing ran. Any other exception
        propagates."""
        try:
            return self._suite.judge(cmd.worktree, cmd.commands, cmd.allow_no_verification, cmd.stop)
        except SlotWaitInterrupted:
            return SuiteStopped(SLOT_INTERRUPTED_DETAIL)
        except ValueError as error:
            return StepRefused(str(error))
        except VerifyError as error:
            return SuiteUnrunnable(str(error))

    def check_worktree(self, cmd: CheckWorktree) -> CheckWorktreeResult:
        """Run the checker `commands` once, in order, in `worktree`, as `CheckService.run` does with `protected`,
        `committed` and no attempt folder, run id or card id: nothing is written.

        `WorktreeChecked` with the check's report when every command ran, clean or with findings; its `protected` holds
        the fingerprint of `unlit.toml` and of each path at or under an entry of `protected`. `CheckUnrunnable` with
        the message naming the command and its arguments when one could not start, printed no findings document, or
        exited non-zero with no finding: no later command ran. `CheckUnrunnable` with the uncommitted work's detail
        when the worktree holds work no commit holds or hides some from `git status`, and with git's error when git
        fails: no command ran, or none after the failure. `StepRefused` with the message when `worktree` is not an
        existing absolute folder, no command is left once blank ones are dropped, or the commands or `protected`
        are malformed: nothing ran. Any other exception propagates."""
        try:
            return WorktreeChecked(self._checks.run(cmd.commands, cmd.worktree, cmd.protected, committed=True))
        except ValueError as error:
            return StepRefused(str(error))
        except (CheckError, UncommittedError, GitError) as error:
            return CheckUnrunnable(str(error))

    def set_card_status(self, cmd: SetCardStatus) -> SetCardStatusResult:
        """Write `status` on the card `card_id`, then roll it up the card's ancestors, as `RollupService.set_status`
        does, under the board's write lock for the repository at `repo`.

        `CardStatusSet` with the card and the status the board answered with. `BoardFailed` with the board's message
        when a board call failed: writes made before it stay. `StepRefused` when `repo` is not an absolute path: no
        board call made. Any other exception, the write lock's `BoardLockError` among them, propagates."""
        try:
            repo = Path(required_repo(cmd.repo, "set_card_status"))
        except ValueError as error:
            return StepRefused(str(error))
        try:
            answer = self._rollup.set_status(cmd.card_id, cmd.status, repo_dir=repo)
        except BoardError as error:
            return BoardFailed(str(error))
        return CardStatusSet(str(answer["card"]), str(answer["status"]))

    def read_card(self, cmd: ReadCard) -> ReadCardResult:
        """The card `card_id` of the board of the repository at `repo`, read with no lock; nothing is written.

        `CardRead` with the card as the board shows it, its status as the board resolves it. `BoardRefused` with the
        board's message and its kind of failure (`None` when it gave none) when the board refused, an unknown card
        among them. `StepRefused` when `repo` is not an absolute path: the board is not asked. Any other exception
        propagates."""
        try:
            repo = Path(required_repo(cmd.repo, "read_card"))
        except ValueError as error:
            return StepRefused(str(error))
        try:
            return CardRead(self._board.show(repo, cmd.card_id))
        except BoardError as error:
            return BoardRefused(error.message, error.error_type)

    def read_card_tree(self, cmd: ReadCardTree) -> ReadCardTreeResult:
        """The card `card_id` of the board of the repository at `repo` with its descendants nested, read with no lock;
        nothing is written.

        `CardTreeRead` with the node as the board shows it: every descendant under `children` at its depth, in the
        board's order, each status as the board resolves it. `BoardRefused` with the board's message and its kind of
        failure (`None` when it gave none) when the board refused, an unknown card among them. `StepRefused` when
        `repo` is not an absolute path: the board is not asked. Any other exception propagates."""
        try:
            repo = Path(required_repo(cmd.repo, "read_card_tree"))
        except ValueError as error:
            return StepRefused(str(error))
        try:
            return CardTreeRead(self._board.tree(repo, cmd.card_id))
        except BoardError as error:
            return BoardRefused(error.message, error.error_type)

    def read_board_roots(self, cmd: ReadBoardRoots) -> ReadBoardRootsResult:
        """Every top-level card of the board of the repository at `repo`, each with its descendants nested, read with
        no lock; nothing is written.

        `BoardRootsRead` with the nodes in the board's order, each as `read_card_tree` gives it; `()` for a registered
        project with no cards. `BoardRefused` with the board's message and its kind of failure (`None` when it gave
        none) when the board refused, a folder with no registered project among them. `StepRefused` when `repo` is
        not an absolute path: the board is not asked. Any other exception propagates."""
        try:
            repo = Path(required_repo(cmd.repo, "read_board_roots"))
        except ValueError as error:
            return StepRefused(str(error))
        try:
            return BoardRootsRead(tuple(self._board.roots(repo)))
        except BoardError as error:
            return BoardRefused(error.message, error.error_type)

    def add_card_comment(self, cmd: AddCardComment) -> AddCardCommentResult:
        """Adds one comment with `body` exactly as given, by `author`, to the card `card_id` of the board of the
        repository at `repo`, with no lock. Not safe to repeat: a second call adds a second comment with a new id.

        `CardCommentAdded` with the id the board gave the comment. `BoardRefused` with the board's message and its kind
        of failure (`None` when it gave none) when the board refused and nothing was written: an unknown card, a blank
        body and a folder with no registered project among them. `StepRefused` when `repo` is not an absolute path:
        the board is not asked. Any other exception propagates."""
        try:
            repo = Path(required_repo(cmd.repo, "add_card_comment"))
        except ValueError as error:
            return StepRefused(str(error))
        try:
            return CardCommentAdded(self._board.comment_add(repo, cmd.card_id, cmd.body, cmd.author))
        except BoardError as error:
            return BoardRefused(error.message, error.error_type)

    def list_card_comments(self, cmd: ListCardComments) -> ListCardCommentsResult:
        """Every comment of the card `card_id` of the board of the repository at `repo`, read with no lock; nothing is
        written.

        `CardCommentsListed` with the card's comments only, oldest first, each with its id, its body exactly as written
        and its author; `()` for a card with no comment. `BoardRefused` with the board's message and its kind of
        failure (`None` when it gave none) when the board refused, an unknown card among them. `StepRefused` when
        `repo` is not an absolute path: the board is not asked. Any other exception propagates."""
        try:
            repo = Path(required_repo(cmd.repo, "list_card_comments"))
        except ValueError as error:
            return StepRefused(str(error))
        try:
            return CardCommentsListed(tuple(self._board.comment_list(repo, cmd.card_id)))
        except BoardError as error:
            return BoardRefused(error.message, error.error_type)

    def hold_board_lock(self, cmd: HoldBoardLock) -> HoldBoardLockResult:
        """The board's write lock for the repository at `repo`, taken by the calling thread before the answer comes
        back, waiting as the board's lock waits. The answer is entered and left on the thread that asked.

        `BoardLockHeld` with the lock already held: `with lock:` runs its block holding it, and leaving the block
        releases it, by an exception too, which goes on. On a thread that already holds it, a second hold answers
        `BoardLockHeld` too, and leaving it keeps the outer hold. `BoardLockRefused` with the lock's kind of failure and
        its message when the lock was not taken, the wait running out or this thread holding another lock of the
        repository among them; nothing is held. `StepRefused` when `repo` is not an absolute path: no lock is asked
        for. Any other exception propagates."""
        try:
            repo = Path(required_repo(cmd.repo, "hold_board_lock"))
        except ValueError as error:
            return StepRefused(str(error))
        try:
            return BoardLockHeld(self._board.held_lock(repo))
        except BoardLockError as error:
            return BoardLockRefused(error.kind, error.message)
