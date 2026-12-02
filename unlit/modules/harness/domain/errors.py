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
