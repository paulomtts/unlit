from pathlib import Path
from typing import Protocol


class StoreFolders(Protocol):
    def make(self, path: Path) -> None:
        """The folder at `path` and every missing parent exist afterwards; an existing folder and what is inside it are
        kept. Raises `OSError` (`FileExistsError`, `NotADirectoryError`) when a plain file is in the way."""
        ...
