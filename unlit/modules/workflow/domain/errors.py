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


class VerifyError(RuntimeError):
    """A verification command that could not be launched at all, distinct from a command that ran and failed.

    `message` says why; `argv` is a copy of the argument list that could not be launched. The text is
    `"<message> (argv=<argv repr>)"`.
    """

    def __init__(self, message: str, *, argv: list[str]) -> None:
        self.message = message
        self.argv = list(argv)
        super().__init__(f"{message} (argv={self.argv!r})")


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
