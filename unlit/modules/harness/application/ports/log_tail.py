from pathlib import Path
from typing import Protocol


class LogTail(Protocol):
    def tail(self, path: Path) -> str | None:
        """The end of the log at `path` as text, with bytes that are not UTF-8 replaced; `None` when it cannot be read.
        Writes nothing."""
        ...
