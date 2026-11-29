from pathlib import Path
from typing import Protocol


class SnapshotFile(Protocol):
    def read(self, path: Path) -> object:
        """The JSON value held by the file at `path`, as given, read as UTF-8; `SnapshotUnreadable` naming `str(path)` and
        the failure's text when it cannot be read, is not UTF-8 or is not JSON. Reads only."""
        ...
