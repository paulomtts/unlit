from typing import Protocol


class Polls(Protocol):
    def wait(self) -> bool:
        """Pause before a stream's next poll and return `True`; `False`, without pausing, once the stream must stop
        polling."""
        ...
