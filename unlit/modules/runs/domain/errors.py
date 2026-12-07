from collections.abc import Sequence
from pathlib import Path


class StoryNotFoundError(ValueError):
    """No story card, or more than one, matches what the caller typed, or the card it names is not a story."""


class StoryBlockedError(ValueError):
    """A story run refused because a direct blocker of the story is still open.

    `blockers` are `(id, title)` pairs; only their ids are kept, as `blockers`, in the order given.
    """

    def __init__(self, story_id: str, story_title: str, blockers: Sequence[tuple[str, str]]) -> None:
        self.story_id = story_id
        self.blockers = tuple(blocker_id for blocker_id, _title in blockers)
        named = ", ".join(f'"{title}" ({blocker_id})' for blocker_id, title in blockers)
        super().__init__(
            f'story "{story_title}" ({story_id}) is blocked by {named}'
            " — run them first, or run the milestone"
        )


class MilestoneNotFoundError(ValueError):
    """No root card, or more than one, matches the milestone the caller typed."""


class CensusOrderError(ValueError):
    """Some siblings could not be ordered: their `blocked_by` edges form a cycle."""


class DependencyCycleError(ValueError):
    """The `blocked_by` edges among stories, or among milestone roots, form a cycle, so no order exists."""


class BoardError(RuntimeError):
    """A board operation failed.

    `message` is the board's own message; `str(error)` is exactly `message`. `error_type` names the board's kind of
    failure, and is `None` when the board gave none.
    """

    def __init__(self, message: str, *, error_type: str | None = None) -> None:
        self.message = message
        self.error_type = error_type
        super().__init__(message)


class BoardLockError(RuntimeError):
    """The board's write lock was not taken, and nothing is held: `kind` names the lock's failure (`LockTimeoutError`
    when the wait ran out, or the class name of the error that refused it), `message` says why; `str(error)` is exactly
    `message`. Never a `BoardError`."""

    def __init__(self, message: str, *, kind: str) -> None:
        self.message = message
        self.kind = kind
        super().__init__(message)


class RecordsRefusedError(RuntimeError):
    """The run store refused a write or a read: `kind` is the refusal's name as the store reports it (`StoreBusyError`
    or `NoRunOpenError`), `message` says why; `str(error)` is `f"{kind}: {message}"`."""

    def __init__(self, kind: str, message: str) -> None:
        self.kind = kind
        self.message = message
        super().__init__(f"{kind}: {message}")


class BaseBranchError(RuntimeError):
    """The branch a run would start from is not a branch of the repository, or no default branch could be derived.

    `repo` is the repository as given, `requested` the branch asked for (`None` when none was), `branches` the
    repository's local branch names as given, in order. The message lists them joined by `, `, or `none` when there
    are none.
    """

    def __init__(self, repo: Path, requested: str | None, branches: Sequence[str]) -> None:
        self.repo = repo
        self.requested = requested
        self.branches = tuple(branches)
        listing = ", ".join(self.branches) if self.branches else "none"
        if requested is None:
            message = (
                f"no --base-branch given and {repo} has no default branch to derive (no origin/HEAD, no commits on the"
                f" checked-out branch, no `master`); pass --base-branch. Existing branches: {listing}"
            )
        else:
            message = f"--base-branch {requested!r} is not a branch of {repo}; existing branches: {listing}"
        super().__init__(message)


class NotResumableError(RuntimeError):
    """The run was found, and it holds nothing `resume` can pick up; the message names why."""


class CheckpointMismatchError(RuntimeError):
    """A checkpoint `resume` would continue was saved under another digest of the workflow; nothing was run or
    recorded."""


class InvalidProfileError(RuntimeError):
    """The repository's profile breaks the profile's rules.

    `path` is the profile file, `problems` its `(key, message)` pairs in the order given. The message is
    `<path> is not a valid profile: ` followed by each pair as `<key>: <message>`, joined by `; `.
    """

    def __init__(self, path: Path, problems: Sequence[tuple[str, str]]) -> None:
        self.path = path
        self.problems = tuple(problems)
        listing = "; ".join(f"{key}: {message}" for key, message in self.problems)
        super().__init__(f"{path} is not a valid profile: {listing}")


class UnreadableProfileError(RuntimeError):
    """The repository's profile file exists and cannot be read or parsed.

    `path` is the profile file, `reason` why it cannot be read. The message is `<path> cannot be read: <reason>`.
    """

    def __init__(self, path: Path, reason: str) -> None:
        self.path = path
        self.reason = reason
        super().__init__(f"{path} cannot be read: {reason}")


class BaseFailed(Exception):
    """The merged base could not be built; a person reads `detail`, which is also the message.

    `stopped` is true only when a stop parked the base's resolver; every other failure is a real failure.
    """

    def __init__(self, detail: str, *, stopped: bool = False) -> None:
        self.detail = detail
        self.stopped = stopped
        super().__init__(detail)


class WorkflowStepError(RuntimeError):
    """A workflow step failed: git failed, the repository's lock wait ran out, or a verification command could not
    start. The message is the workflow's."""


class UnfinishedMergeError(RuntimeError):
    """A merge was already in progress in `worktree`, so no new merge started; the message, the workflow's, tells a
    person to finish it."""

    def __init__(self, worktree: str, message: str) -> None:
        self.worktree = worktree
        super().__init__(message)


class SubtaskWalkError(RuntimeError):
    """The workflow refused a walk, or a journal write of the walk gave up. The message is the workflow's."""
