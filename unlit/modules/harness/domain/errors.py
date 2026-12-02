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
