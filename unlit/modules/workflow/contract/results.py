from collections.abc import Mapping
from contextlib import AbstractContextManager
from dataclasses import dataclass

from unlit.modules.workflow.domain.published import BoardComment, Card, CardNode, DeclarationProblem, FlowLine, LeftOut, SubtaskSummary


@dataclass(frozen=True)
class SubtaskWalked:
    """The walk ended `done`, `escalated` or `stopped`, as `summary` says."""

    summary: SubtaskSummary


@dataclass(frozen=True)
class WalkRefused:
    """The walk was refused for a wiring or workflow fault, nothing more recorded: `phase` names the phase at fault, or
    is `None`; `message` says why."""

    phase: str | None
    message: str


@dataclass(frozen=True)
class CheckpointMismatched:
    """The checkpoint to resume was saved under another digest of the workflow; nothing was run or recorded."""

    message: str


@dataclass(frozen=True)
class WalkBusy:
    """A journal write gave up; the walk's stop was triggered when it has one, and nothing more was written."""

    message: str


WalkSubtaskResult = SubtaskWalked | WalkRefused | CheckpointMismatched | WalkBusy
"""What walking one subtask answers."""


@dataclass(frozen=True)
class StepRefused:
    """An input was refused before git ran; `message` names the input and why."""

    message: str


@dataclass(frozen=True)
class GitFailed:
    """A git command exited non-zero or could not start, and nothing after it ran. `message` holds git's message, the
    arguments and the exit code; `exit_code` is git's exit code, `None` when git could not start."""

    message: str
    exit_code: int | None


@dataclass(frozen=True)
class RepositoryBusy:
    """The repository's git lock was not obtained within its wait, and nothing that needed it ran. `repo` is the
    repository as the lock was asked for it; `message` says why."""

    repo: str
    message: str


@dataclass(frozen=True)
class MergeInProgress:
    """A merge is already in progress in `worktree`, so no new merge started; `message` tells a human to finish it,
    commit, and relaunch."""

    worktree: str
    message: str


@dataclass(frozen=True)
class GitRan:
    """Git exited 0; `stdout` is its whole output, untouched, its trailing newline kept."""

    stdout: str


RunGitResult = GitRan | GitFailed | StepRefused
"""What running one git command answers."""


@dataclass(frozen=True)
class RefChecked:
    """Whether the ref resolves: `exists` true on git's exit 0, false on its exit 1."""

    exists: bool


CheckRefResult = RefChecked | GitFailed | StepRefused
"""What checking a ref answers."""


@dataclass(frozen=True)
class RepositoryRefreshed:
    """Every refresh command ran; `fetched` says whether `origin` was fetched."""

    fetched: bool


RefreshRepositoryResult = RepositoryRefreshed | GitFailed | RepositoryBusy | StepRefused
"""What refreshing a repository answers."""


@dataclass(frozen=True)
class WorktreeEnsured:
    """The worktree exists: `branch` and `worktree` as used (the path's text stripped), whether the branch and the
    worktree existed before, whether it was `created` now, `commit_count` the commits on its `HEAD` not on the base, and
    whether the base was fast-forwarded."""

    branch: str
    worktree: str
    branch_existed: bool
    worktree_existed: bool
    created: bool
    commit_count: int
    base_fast_forwarded: bool


EnsureWorktreeResult = WorktreeEnsured | StepRefused | GitFailed | RepositoryBusy
"""What ensuring a worktree answers."""


@dataclass(frozen=True)
class TipMerged:
    """The merge ran or was a no-op: `created` whether the integration worktree was made now; `conflict` whether git
    stopped on a conflict, left in progress, with the unmerged `files` in git's order and `detail` the first line of git's
    message; `merged` the tip as given, `None` on a conflict; `already_merged` whether the tip was already merged."""

    created: bool
    conflict: bool
    files: tuple[str, ...]
    merged: str | None
    already_merged: bool
    detail: str


MergeTipResult = TipMerged | MergeInProgress | StepRefused | GitFailed | RepositoryBusy
"""What merging a tip answers."""


@dataclass(frozen=True)
class MergeMeasured:
    """What git says about the merge: whether one is in progress, the porcelain `status` untouched, and the touched files
    that still hold both conflict-marker lines, in git's order."""

    merge_in_progress: bool
    status: str
    marked_files: tuple[str, ...]


MeasureMergeResult = MergeMeasured | GitFailed
"""What measuring a merge answers."""


@dataclass(frozen=True)
class SuiteVerified:
    """Every command of the suite passed, or the suite was empty and allowed to be skipped."""


@dataclass(frozen=True)
class SuiteMissing:
    """The suite was empty and not allowed to be skipped, so nothing ran; `detail` says what to do about it."""

    detail: str


@dataclass(frozen=True)
class SuiteFailed:
    """A command of the suite failed and no later one ran; `detail` names it and why."""

    detail: str


@dataclass(frozen=True)
class SuiteUnrunnable:
    """A command of the suite could not be started; `message` names it and its arguments."""

    message: str


@dataclass(frozen=True)
class SuiteStopped:
    """A stop was asked while the suite waited for a governor slot, so no command ran and no slot is held; `detail`
    says so."""

    detail: str


@dataclass(frozen=True)
class CardStatusSet:
    """The card's status was written and rolled up: `card_id` and `status` are the card and the status the board
    answered with."""

    card_id: str
    status: str


@dataclass(frozen=True)
class BoardFailed:
    """A board call failed; `message` is the board's. Writes made before it stay."""

    message: str


@dataclass(frozen=True)
class CardRead:
    """The card as the board shows it: its status as the board resolves it, `blocked` derived."""

    card: Card


@dataclass(frozen=True)
class CardTreeRead:
    """The card as the board shows it in its tree: every descendant nested under `children` at its depth, in the
    board's order, each status as the board resolves it, `blocked` derived."""

    node: CardNode


@dataclass(frozen=True)
class BoardRootsRead:
    """Every top-level card of the board in the board's order, each nested as in `CardTreeRead`; `()` for a board with
    no cards."""

    nodes: tuple[CardNode, ...]


@dataclass(frozen=True)
class CardCommentAdded:
    """The board added the comment; `comment_id` is the id it gave it."""

    comment_id: str


@dataclass(frozen=True)
class CardCommentsListed:
    """Every comment of the card as the board lists it, oldest first, each with its id, its body exactly as written and
    its author; `()` for a card with no comment."""

    comments: tuple[BoardComment, ...]


@dataclass(frozen=True)
class BoardLockHeld:
    """The board's write lock is held by the calling thread. `with lock:` runs its block still holding it, and leaving
    the block releases it, by an exception too, which goes on. Leaving it is the caller's duty."""

    lock: AbstractContextManager[None]


@dataclass(frozen=True)
class BoardLockRefused:
    """The board's write lock was not taken and nothing is held; `kind` names the lock's failure (`LockTimeoutError` when
    the wait ran out, otherwise the refusing error's class name), `message` says why."""

    kind: str
    message: str


@dataclass(frozen=True)
class BoardRefused:
    """The board refused the call and nothing was written; `message` is the board's, `error_type` names the board's kind
    of failure, `None` when the board gave none."""

    message: str
    error_type: str | None


VerifySuiteResult = SuiteVerified | SuiteMissing | SuiteFailed | SuiteStopped | SuiteUnrunnable | StepRefused
"""What judging a verification suite answers."""


@dataclass(frozen=True)
class WorktreeChecked:
    """Every checker command ran; `report` is the check's report (`clean`, `count`, `findings`, `detail`, `protected`),
    clean or not. Findings are not a failure: `report["clean"]` says whether there were any."""

    report: Mapping[str, object]


@dataclass(frozen=True)
class CheckUnrunnable:
    """A checker command could not be started, printed no findings document, or exited non-zero with no finding, and no
    later command ran; `message` names it and its arguments."""

    message: str


CheckWorktreeResult = WorktreeChecked | CheckUnrunnable | StepRefused
"""What checking a worktree answers."""


SetCardStatusResult = CardStatusSet | BoardFailed | StepRefused
"""What setting a card's status answers."""


ReadCardResult = CardRead | BoardRefused | StepRefused
"""What reading a card answers."""


ReadCardTreeResult = CardTreeRead | BoardRefused | StepRefused
"""What reading a card with its descendants answers."""


ReadBoardRootsResult = BoardRootsRead | BoardRefused | StepRefused
"""What reading the top-level cards of a board answers."""


AddCardCommentResult = CardCommentAdded | BoardRefused | StepRefused
"""What adding a comment to a card answers."""


ListCardCommentsResult = CardCommentsListed | BoardRefused | StepRefused
"""What listing a card's comments answers."""


HoldBoardLockResult = BoardLockHeld | BoardLockRefused | StepRefused
"""What holding the board's write lock answers."""


@dataclass(frozen=True)
class WorkflowDescription:
    """One declared workflow: its name, its current digest, and its agent phase names in declared order."""

    name: str
    digest: str
    agent_phases: tuple[str, ...]


@dataclass(frozen=True)
class WorkflowsDescribed:
    """Every declared workflow, in the order the command describes."""

    workflows: tuple[WorkflowDescription, ...]


@dataclass(frozen=True)
class TaskEditsRefused:
    """The run's flow does not resolve: `problems` holds every problem of the first stage that found any, in order."""

    problems: tuple[DeclarationProblem, ...]


DescribeWorkflowsResult = WorkflowsDescribed | TaskEditsRefused
"""What describing the declared workflows answers."""


@dataclass(frozen=True)
class TaskExplained:
    """The run's `task`: one line per phase, in order; the built-in steps the flow leaves out; the flow's warnings; the
    workflow's digest."""

    flow: tuple[FlowLine, ...]
    left_out: tuple[LeftOut, ...]
    warnings: tuple[str, ...]
    digest: str


ExplainTaskResult = TaskExplained | TaskEditsRefused
"""What explaining the run's `task` answers."""


@dataclass(frozen=True)
class FlowsChecked:
    """Every flow of the profile resolves."""


@dataclass(frozen=True)
class FlowsRefused:
    """A flow of the profile does not resolve: `problems` holds, flow by flow in the profile's order, every problem of
    each refused flow's first failing stage, each keyed as the profile names it: `workflow.<flow>.<key>`, or
    `workflow.<flow>` for a problem of the whole flow."""

    problems: tuple[DeclarationProblem, ...]


CheckFlowsResult = FlowsChecked | FlowsRefused
"""What judging a profile's flows answers."""


@dataclass(frozen=True)
class UnknownFlow:
    """The flow asked for is not a flow of the profile: `name` as asked, `known` the profile's flows by name, sorted."""

    name: str
    known: tuple[str, ...]


ExplainFlowResult = TaskExplained | UnknownFlow | FlowsRefused
"""What explaining a flow of a profile answers."""
