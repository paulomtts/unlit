from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder


class StoryNotFoundError(ValueError):
    """No story card, or more than one, matches what the caller typed, or the card it names is not a story."""


class StoryBlockedError(ValueError):
    """A run, fresh or resumed, of a story or of a milestone or board holding it, refused because a direct blocker of
    the story is still open, or is not `done` on the board while its last subtask's branch is not a local branch.

    `blockers` are `(id, title)` pairs; only their ids are kept, as `blockers`, in the order given. The message names
    the story and every blocker, then ends with `advice`.
    """

    def __init__(
        self, story_id: str, story_title: str, blockers: Sequence[tuple[str, str]], *,
        advice: str = "run them first, or run the milestone",
    ) -> None:
        self.story_id = story_id
        self.blockers = tuple(blocker_id for blocker_id, _title in blockers)
        named = ", ".join(f'"{title}" ({blocker_id})' for blocker_id, title in blockers)
        super().__init__(f'story "{story_title}" ({story_id}) is blocked by {named} — {advice}')


class MilestoneNotFoundError(ValueError):
    """No root card, or more than one, matches the milestone the caller typed."""


class CensusOrderError(ValueError):
    """Some siblings could not be ordered: their `blocked_by` edges form a cycle."""


class DependencyCycleError(ValueError):
    """The `blocked_by` edges among stories, or among milestone roots, form a cycle, so no order exists."""


class CardShapeError(ValueError):
    """A milestone whose cards have a shape a run would plan wrongly: a story's subtasks are not one chain, or work sits
    at the wrong depth; or a card run asked for a card that is not a subtask: a story, or a card below a subtask. The
    message is the caller's and names every problem; `str(error)` is exactly that message."""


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
    """The run store refused a write or a read: `kind` is the refusal's name as the store reports it (`StoreBusyError`,
    `NoRunOpenError` or `RepoDirError`), `message` says why; `str(error)` is `f"{kind}: {message}"`."""

    def __init__(self, kind: str, message: str) -> None:
        self.kind = kind
        self.message = message
        super().__init__(f"{kind}: {message}")


class MilestoneBlockersError(ValueError):
    """A milestone would have to stack on two or more blockers at once: its base is one branch, so the blockers must be
    chained instead. The message is the caller's."""


class ControlRefusedError(RuntimeError):
    """The run store refused a pause or cancel request and recorded nothing: `kind` is the refusal's name as the store
    reports it (`UnknownRunError`, `NotRunningError`, `DeadRunError`, `NotAcceptingError`, `RepoDirError`, ...),
    `message` its text; `str(error)` is exactly `message`."""

    def __init__(self, kind: str, message: str) -> None:
        self.kind = kind
        self.message = message
        super().__init__(message)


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


class IsolationUnavailableError(ValueError):
    """An isolation mode a run records cannot start on this host; nothing was written.

    `mode` is the mode and `detail` the failed probe's reason, which starts with the probe's argv; both are kept as
    given. The message is `isolation <mode> is unavailable: <detail> — pass --isolation none to run without it`.
    """

    def __init__(self, mode: str, detail: str) -> None:
        self.mode = mode
        self.detail = detail
        super().__init__(f"isolation {mode} is unavailable: {detail} — pass --isolation none to run without it")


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


class InvalidWorkflowError(RuntimeError):
    """The workflow refuses a run's flow.

    `problems` are the workflow's `(key, message)` pairs, kept as a tuple in the order given; a key of `""` is a
    problem of the whole workflow. The message is each pair as `<key>: <message>`, or `<message>` alone when the key is
    `""`, joined by `; `.
    """

    def __init__(self, problems: Sequence[tuple[str, str]]) -> None:
        self.problems = tuple(problems)
        super().__init__("; ".join(f"{key}: {message}" if key else message for key, message in self.problems))


class UnknownFlowError(ValueError):
    """A run asked for a flow its profile does not hold; nothing was written.

    `name` is the flow asked for and `names` the flows the profile holds, kept as given (`names` as a tuple). The
    message is `<name!r> names no flow of the profile; it has: ` followed by `names` joined by `, `, or `none` when
    there are none.
    """

    def __init__(self, name: str, names: Sequence[str]) -> None:
        self.name = name
        self.names = tuple(names)
        super().__init__(f"{name!r} names no flow of the profile; it has: {', '.join(self.names) or 'none'}")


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


class UnknownRunError(RuntimeError):
    """No run `run_id` is recorded for the repository at `root`.

    `run_id` and `root` are kept as given. The message names both and points at `unlit runs`.
    """

    def __init__(self, run_id: str, root: Path) -> None:
        self.run_id = run_id
        self.root = root
        super().__init__(f"run {run_id!r} is not in the projection for {root} (`unlit runs` lists the ones that are)")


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
    """The workflow refused a walk. The message is the workflow's."""


class RepositoryBusyError(WorkflowStepError):
    """The repository's git lock was not obtained within its wait; nothing that needed it ran.

    `repo` is the repository as the lock was asked for it; the message is `message`, the workflow's.
    """

    def __init__(self, repo: str, message: str) -> None:
        self.repo = repo
        super().__init__(message)


class CardStatusError(RuntimeError):
    """The board failed a card's status write or its rollup; the message is the board's."""


class ClaimedError(RuntimeError):
    """A card or branch the run needs is claimed by another run's live lease; nothing was run or written.

    `key` is the claim key and `run_id` the run that holds it, kept so a script acts on the refusal without parsing the
    message. With `kind` and `name` the key split on its first `:` and `age` the whole seconds from the holder's
    heartbeat to `now`, truncated, the message is `<kind> <name> is being driven by run <run_id> (pid <pid> on <host>,
    heartbeat <age>s ago); wait for it, or `unlit pause <run_id>``.
    """

    def __init__(self, holder: ClaimHolder, now: datetime) -> None:
        self.key = holder.key
        self.run_id = holder.run_id
        kind, _, name = holder.key.partition(":")
        age = int((now - holder.heartbeat_at).total_seconds())
        super().__init__(
            f"{kind} {name} is being driven by run {holder.run_id} (pid {holder.pid} on {holder.host},"
            f" heartbeat {age}s ago); wait for it, or `unlit pause {holder.run_id}`"
        )


class LeaseHeldError(RuntimeError):
    """Another live process holds the lease of the run `holder.run_id`; nothing was taken or written.

    `holder` is that lease. The message names the run, the pid and the host.
    """

    def __init__(self, holder: LeaseHolder) -> None:
        self.holder = holder
        super().__init__(f"the lease of run {holder.run_id} is held by pid {holder.pid} on {holder.host}")


class ClaimHeldError(RuntimeError):
    """Another run's live lease holds the claim `holder.key`; nothing was taken or written.

    `holder` is that claim and its lease. The message names the key and the run.
    """

    def __init__(self, holder: ClaimHolder) -> None:
        self.holder = holder
        super().__init__(f"{holder.key} is held by the live lease of run {holder.run_id}")


class RunIsLiveError(RuntimeError):
    """The run is still driven by another live process; nothing was run or written.

    `run_id` is the run, kept so a script acts on the refusal without parsing the message. With `age` the whole seconds
    from the holder's heartbeat to `now`, truncated, the message is `run <run_id> is still running in pid <pid> on
    <host> (heartbeat <age>s ago); wait for it to exit, or `unlit status <run_id>``.
    """

    def __init__(self, holder: LeaseHolder, now: datetime) -> None:
        self.run_id = holder.run_id
        age = int((now - holder.heartbeat_at).total_seconds())
        super().__init__(
            f"run {holder.run_id} is still running in pid {holder.pid} on {holder.host} (heartbeat {age}s ago);"
            f" wait for it to exit, or `unlit status {holder.run_id}`"
        )


class ResetOfLiveRunError(RuntimeError):
    """A reset was asked of a run a live process still drives; nothing was held or written.

    `run_id` is the run, kept so a script acts on the refusal without parsing the message. With `age` the whole seconds
    from the holder's heartbeat to `now`, truncated, the message is `run <run_id> is still running in pid <pid> on
    <host> (heartbeat <age>s ago); `unlit cancel <run_id>` stops it, and `unlit reset` is for a run nobody is driving`.
    """

    def __init__(self, holder: LeaseHolder, now: datetime) -> None:
        self.run_id = holder.run_id
        age = int((now - holder.heartbeat_at).total_seconds())
        super().__init__(
            f"run {holder.run_id} is still running in pid {holder.pid} on {holder.host} (heartbeat {age}s ago);"
            f" `unlit cancel {holder.run_id}` stops it, and `unlit reset` is for a run nobody is driving"
        )


class NotResettableError(RuntimeError):
    """The run finished (`done`), so a reset has nothing to close; nothing was held or written.

    `run_id` is kept as given. The message is `run <run_id> finished (done), so there is nothing to close; start new
    work with `unlit run``.
    """

    def __init__(self, run_id: str) -> None:
        self.run_id = run_id
        super().__init__(f"run {run_id} finished (done), so there is nothing to close; start new work with `unlit run`")


class ParentlessCardError(RuntimeError):
    """A card run was asked for a card that has no parent card: every run record is keyed by the story the card sits
    under, so nothing was read further or written."""


class ClosedCardError(ValueError):
    """A card run was asked for a card the board shows `merged`, `canceled` or `archived`; nothing was run or written.
    The message names the card and its status and says how to run it again."""


class CardBranchError(ValueError):
    """A card run was asked for a card whose existing branch does not fit the base the run names; nothing was run or
    written. The message names both and says what to run instead."""


class BoardLogExistsError(ValueError):
    """The log of a detached board run already exists at `log`, left as it was: another board run of this repository
    was detached in the same second. The message names `log` and says to run the command again."""

    def __init__(self, log: Path) -> None:
        self.log = log
        super().__init__(
            f"board log {log} already exists: another board run on this repository was detached in the same second;"
            " run the command again"
        )


class DetachRefusedError(RuntimeError):
    """A detached run's files or child could not be had, and nothing was spawned: `kind` is the refusal's name as
    `harness` reports it, `message` says why; `str(error)` is `f"{kind}: {message}"`."""

    def __init__(self, kind: str, message: str) -> None:
        self.kind = kind
        self.message = message
        super().__init__(f"{kind}: {message}")


class RunFlagError(ValueError):
    """A flag of `run` or `resume` is malformed or does not fit the run; nothing was written, and nothing was read but,
    for a `--workflow` the profile does not hold, the profile.

    `option` is the option hint a usage error names (`'--harness-timeout'`, `--verify-from-env`, `'--card' /
    '--milestone'`, `'--workflow'`, ...) and `message` the text; both are kept as given, and `str(error)` is exactly
    `message`.
    """

    def __init__(self, option: str, message: str) -> None:
        self.option = option
        self.message = message
        super().__init__(message)
