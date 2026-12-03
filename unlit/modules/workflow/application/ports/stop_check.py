from typing import Protocol


class StopCheck(Protocol):
    """Where the runner asks whether a stop was requested for the work it is doing."""

    def stop_requested(self) -> bool:
        """Whether a stop was asked for the work the runner is doing; asking twice may answer differently."""
        ...
