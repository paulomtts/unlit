from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from unlit.modules.workflow.domain.declaration import DeclarationProblem


class AgentPhaseFailed(RuntimeError):
    """An agent phase ended on a terminal failure.

    `outcome` names how it ended; `detail` says why. `result` is the agent's own decoded payload when a
    dispatch succeeded but a gate then failed it, and `None` when nothing was produced.
    """

    def __init__(self, phase: str, *, outcome: str, detail: str, result: Any = None) -> None:
        self.phase = phase
        self.outcome = outcome
        self.detail = detail
        self.result = result
        super().__init__(f"phase {phase!r} ended {outcome}: {detail}")


class LimitWaitInterrupted(RuntimeError):
    """A stop was requested while an agent phase waited out a usage limit: the phase is neither failed nor done."""

    def __init__(self, phase: str) -> None:
        self.phase = phase
        super().__init__(f"phase {phase!r}: the usage-limit wait was interrupted by a stop")


class EngineError(RuntimeError):
    """The engine refused to run, or could not make sense of, a phase.

    `phase`, `function` and `parameter` locate the offending line of the workflow document; each is
    `None` when it does not apply. The message is the reason, prefixed by the coordinates that are set.
    """

    def __init__(
        self,
        reason: str,
        *,
        phase: str | None = None,
        function: str | None = None,
        parameter: str | None = None,
    ) -> None:
        self.reason = reason
        self.phase = phase
        self.function = function
        self.parameter = parameter
        parts = []
        if phase is not None:
            parts.append(f"phase {phase!r}")
        if function is not None:
            parts.append(f"function {function!r}")
        if parameter is not None:
            parts.append(f"parameter {parameter!r}")
        prefix = ", ".join(parts)
        super().__init__(f"{prefix}: {reason}" if prefix else reason)


class SlotWaitInterrupted(LimitWaitInterrupted):
    """A stop was requested while a step waited for a governor slot: the phase `phase` is neither failed nor done. The
    text is `phase '<phase>': the slot wait was interrupted by a stop`."""

    def __init__(self, phase: str) -> None:
        self.phase = phase
        RuntimeError.__init__(self, f"phase {phase!r}: the slot wait was interrupted by a stop")


class SlotsRefused(EngineError):
    """The governor could not decide a step's claim for a slot, so the step must fail rather than run ungoverned.
    `reason` is the governor's message, which names the machine file and the key at fault; `phase`, `function`,
    `parameter` and the text are an `EngineError`'s, so with no coordinate the text is exactly `reason`."""


class AnswerMissing(EngineError):
    """An input of a phase reads the answer of a step that the walk has not pooled: a step it skipped, one that failed
    without blocking, or one that only another walk runs. `phase`, `parameter` and the message are an `EngineError`'s."""


class WorkflowError(ValueError):
    """A declared workflow that must not run; `phase` names the phase at fault, or is `None`."""

    def __init__(self, message: str, *, phase: str | None = None) -> None:
        self.phase = phase
        super().__init__(f"phase {phase!r}: {message}" if phase else message)


class RoleBundleError(RuntimeError):
    """A role bundle that could not be loaded: `role` names it, `path` is the offending file or folder, `reason` says why."""

    def __init__(self, reason: str, *, role: str, path: Path) -> None:
        self.reason = reason
        self.role = role
        self.path = path
        super().__init__(f"role {role!r}: {reason} ({path})")


class GitError(RuntimeError):
    """A git command that could not run or exited non-zero.

    `message` is what went wrong, `argv` a copy of the arguments git was given (after the executable), and
    `exit_code` git's exit code, or `None` when git never ran. `str()` is `<message> (argv=<argv!r>, exit_code=<code!r>)`.
    """

    def __init__(self, message: str, *, argv: Sequence[str], exit_code: int | None = None) -> None:
        self.message = message
        self.argv = list(argv)
        self.exit_code = exit_code
        super().__init__(f"{message} (argv={self.argv!r}, exit_code={exit_code!r})")


class RepositoryLockTimeoutError(RuntimeError):
    """A repository's git lock was not obtained within the wait.

    `repo` names the repository as the caller spelled it; `reason` says why, and is the whole `str()`.
    """

    def __init__(self, reason: str, *, repo: str) -> None:
        self.reason = reason
        self.repo = repo
        super().__init__(reason)


class UntaggedDocumentsError(RuntimeError):
    """The documents are committed, but no commit on the branch carries their hash.

    `plan_hash`, `spec_path` and `plan_path` are as given; at least one path is a `str`, and both `None` is a
    `ValueError`. `str()` names the hash and the one or two documents, and says they must be committed with the trailer,
    or removed, by hand.
    """

    def __init__(self, *, plan_hash: str, spec_path: str | None, plan_path: str | None) -> None:
        if spec_path is None and plan_path is None:
            raise ValueError("UntaggedDocumentsError needs a spec_path, a plan_path or both, got neither")
        self.plan_hash = plan_hash
        self.spec_path = spec_path
        self.plan_path = plan_path
        if spec_path is not None and plan_path is not None:
            message = (
                f"{spec_path} and {plan_path} have nothing to commit, but no commit on this branch carries the trailer "
                f"Plan-Hash: {plan_hash}. The documents are tracked and untagged, so a resumed run would read them as debris. "
                "Commit them with the trailer, or remove them, by hand."
            )
        else:
            document = plan_path if spec_path is None else spec_path
            message = (
                f"{document} has nothing to commit, but no commit on this branch carries the trailer "
                f"Plan-Hash: {plan_hash}. The document is tracked and untagged, so a resumed run would read it as debris. "
                "Commit it with the trailer, or remove it, by hand."
            )
        super().__init__(message)


class SharedStaleBranchError(RuntimeError):
    """A branch to be recreated at its base holds the commits of other branches, so nothing was reset.

    `branch`, `base_branch` and `others` (a tuple) are as given; `str()` names them all and says what to run instead.
    """

    def __init__(self, *, branch: str, base_branch: str, others: Sequence[str]) -> None:
        self.branch = branch
        self.base_branch = base_branch
        self.others = tuple(others)
        named = ", ".join(self.others)
        super().__init__(
            f"{branch} holds only commits of other plans, and among them those of {named}, which are not on "
            f"{base_branch}. They are not this card's alone, so nothing was reset. Run the card on the branch it is "
            f"stacked on (`--base-branch <one of: {named}>`), or set {branch} aside, then relaunch."
        )


class PartlyIgnoredDocumentsError(RuntimeError):
    """Git ignores one of the two documents and not the other.

    `ignored` is the path git ignores, `tracked` the other; `str()` names both.
    """

    def __init__(self, *, ignored: str, tracked: str) -> None:
        self.ignored = ignored
        self.tracked = tracked
        super().__init__(
            f"git ignores {ignored} but not {tracked}. The spec and the plan are committed together or not at all: "
            "ignore both paths, or neither."
        )


class MergeInProgressError(RuntimeError):
    """A merge is already under way in the integration worktree, so no new merge starts on top of it.

    `worktree` is the path as given; `str()` names it twice and says a human must resolve the conflict and commit there,
    then relaunch."""

    def __init__(self, worktree: str) -> None:
        self.worktree = worktree
        super().__init__(
            f"a merge is already in progress in {worktree}: an earlier conflict was never resolved. A human must finish it "
            f"-- resolve the conflict and commit in {worktree} -- then relaunch."
        )


class VerifyError(RuntimeError):
    """A verification command that could not be launched at all, distinct from a command that ran and failed.

    `message` says why; `argv` is a copy of the argument list that could not be launched. The text is
    `"<message> (argv=<argv repr>)"`.
    """

    def __init__(self, message: str, *, argv: list[str]) -> None:
        self.message = message
        self.argv = list(argv)
        super().__init__(f"{message} (argv={self.argv!r})")


class CheckError(RuntimeError):
    """A checker command that could not be run, or that did not print a findings document a check can trust.

    `message` says why; `argv` is a copy of the command's argument list. The text is `"<message> (argv=<argv repr>)"`.
    """

    def __init__(self, message: str, *, argv: list[str]) -> None:
        self.message = message
        self.argv = list(argv)
        super().__init__(f"{message} (argv={self.argv!r})")


class UncommittedError(RuntimeError):
    """A worktree holds work that no commit holds, or hides some from `git status`, so a check of it would not judge what
    its branch holds. `str(error)` is the detail that names that work."""


class BoardError(RuntimeError):
    """A board operation failed.

    `message` is the board's own message, or the engine's when it refused on its own; `str(error)` is exactly
    `message`. `error_type` names the board's kind of failure, and is `None` when the board gave none.
    """

    def __init__(self, message: str, *, error_type: str | None = None) -> None:
        self.message = message
        self.error_type = error_type
        super().__init__(message)


class BoardLockError(RuntimeError):
    """The board's write lock was not taken, and nothing is held: `kind` names the lock's failure (`LockTimeoutError`
    when the wait ran out, or the class name of the error that refused it), `message` says why; `str(error)` is exactly
    `message`."""

    def __init__(self, message: str, *, kind: str) -> None:
        self.message = message
        self.kind = kind
        super().__init__(message)


class LaunchFailed(RuntimeError):
    """The harness could not be started for an attempt, and no process is running.

    `kind` names the refusal (the refusing error's class name, `LauncherUnsupported` or `IsolationUnavailable`);
    `message` says why. The text is `"<kind>: <message>"`.
    """

    def __init__(self, kind: str, message: str) -> None:
        self.kind = kind
        self.message = message
        super().__init__(f"{kind}: {message}")


class JournalBusy(RuntimeError):
    """The journal gave up on a write after its own retries; the write did not happen."""


class RecordedRunUnreadable(RuntimeError):
    """A recorded run whose records cannot be read; `reason` names the failure as `"<class>: <text>"` and is the text."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


class WalkCancelled(BaseException):
    """The call that ran this code was cancelled and abandoned: nothing more may be launched or recorded. A
    `BaseException`, so that no runner records it as a failure or retries it."""


class Parked(Exception):
    """The run's stop parked the subtask before the phase `before_phase`; nothing of that phase ran. The text is
    `"stopped before <before_phase>"`."""

    def __init__(self, before_phase: str) -> None:
        self.before_phase = before_phase
        super().__init__(f"stopped before {before_phase}")


class Escalated(Exception):
    """A phase ended the subtask: `phase` names it and `detail` says why, or is `None`.

    `result` is the agent's own decoded payload when a gate failed the phase after the agent produced one, else `None`.
    The text is `"<phase>: <detail>"`.
    """

    def __init__(self, phase: str, detail: str | None, result: Any = None) -> None:
        self.phase = phase
        self.detail = detail
        self.result = result
        super().__init__(f"{phase}: {detail}")


class CheckpointMismatch(Exception):
    """A checkpoint saved under another digest of the workflow was asked to resume it; nothing was run or recorded. The
    text is the message it was given."""


class WorkflowDeclarationError(ValueError):
    """A workflow declaration with problems: `problems` holds every one, as a tuple in the order given. The text is each
    problem as `<key>: <message>`, the message alone when the key is empty, joined by `"; "`."""

    def __init__(self, problems: Sequence["DeclarationProblem"]) -> None:
        self.problems = tuple(problems)
        super().__init__("; ".join(
            f"{problem.key}: {problem.message}" if problem.key else problem.message for problem in self.problems
        ))
