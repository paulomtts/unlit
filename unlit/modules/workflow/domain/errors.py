from collections.abc import Sequence
from pathlib import Path
from typing import Any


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
