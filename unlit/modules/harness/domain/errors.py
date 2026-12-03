from pathlib import Path


class IsolationUnavailableError(ValueError):
    """An explicitly requested isolation mode cannot start on this host.

    `mode` is the isolation mode; `detail` is the failed probe's reason, which starts with the probe's
    exact argv, so the operator can rerun it by hand.
    """

    def __init__(self, mode: str, detail: str) -> None:
        self.mode = mode
        self.detail = detail
        super().__init__(
            f"isolation {mode} is unavailable: {detail}"
            " — pass --isolation none to run without it"
        )


class RunFolderUnavailableError(Exception):
    """The run's folder or the boards folder cannot be had.

    `kind` is the class name of the error that refused it, `message` that error's text; `str` is `"<kind>: <message>"`.
    """

    def __init__(self, kind: str, message: str) -> None:
        self.kind = kind
        self.message = message
        super().__init__(f"{kind}: {message}")


class UnsafeNameError(ValueError):
    """A name that must be one path component is not: it is empty, `.`, `..`, or holds `/` or a NUL."""

    def __init__(self, name: str) -> None:
        self.name = name
        super().__init__(f"{name!r} is not a single path component")


class LockTimeoutError(RuntimeError):
    """A process lock was not obtained within the caller's wait.

    `path` is the lock file and `timeout` the wait the caller asked for, in seconds; `str` is
    `"timed out after <timeout>s waiting for the lock <path>"`.
    """

    def __init__(self, path: Path, timeout: float) -> None:
        super().__init__(f"timed out after {timeout}s waiting for the lock {path}")
        self.path = Path(path)
        self.timeout = timeout


class LockOrderError(RuntimeError):
    """A thread holding one process lock asked for a different one; the message names the requested lock's path and the
    sorted paths the thread holds."""


class UnsupportedLauncherError(RuntimeError):
    """A launcher mode that is named but cannot run; `kind` is the mode and `reason` says why."""

    def __init__(self, kind: str, *, reason: str) -> None:
        self.kind = kind
        self.reason = reason
        super().__init__(f"launcher {kind!r}: {reason}")


class ProbeTimedOutError(TimeoutError):
    """A probe did not end within `seconds`."""

    def __init__(self, seconds: float) -> None:
        self.seconds = seconds
        super().__init__(f"probe timed out after {seconds:g}s")
