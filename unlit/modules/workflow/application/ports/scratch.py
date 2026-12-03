from contextlib import AbstractContextManager
from pathlib import Path
from typing import Protocol


class Scratch(Protocol):
    """Where the workflow writes a file it hands to a program and then forgets."""

    def holding(self, content: bytes) -> AbstractContextManager[Path]:
        """A context manager whose value is the absolute path of a file holding exactly `content`, alone in a new folder
        outside every repository. Leaving it removes the file and its folder whatever the block raised; the block's
        exception propagates as it is."""
        ...
