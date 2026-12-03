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
