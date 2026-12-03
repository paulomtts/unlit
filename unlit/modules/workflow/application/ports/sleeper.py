from typing import Protocol


class Sleeper(Protocol):
    """Where the runner pauses while it waits out a usage limit."""

    def sleep(self, seconds: float) -> None:
        """Block the caller for `seconds`."""
        ...
