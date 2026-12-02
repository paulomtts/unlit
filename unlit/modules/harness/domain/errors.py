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
