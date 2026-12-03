from typing import Protocol


class ProbeRunner(Protocol):
    def run(self, argv: list[str]) -> int:
        """The exit code of `argv`, negative when a signal ended it. Raises `OSError` when it cannot start and
        `ProbeTimedOutError` when it does not end in time."""
        ...
