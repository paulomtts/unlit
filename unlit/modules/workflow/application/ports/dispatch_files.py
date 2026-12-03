from pathlib import Path
from typing import Protocol


class DispatchFiles(Protocol):
    """Where an attempt's folders, prompt and result file are looked up, read and written."""

    def is_folder(self, path: Path) -> bool:
        """Whether a folder exists at `path`, symlinks followed; `False` for a missing path or a file. Never raises."""
        ...

    def is_file(self, path: Path) -> bool:
        """Whether a regular file exists at `path`, symlinks followed; `False` for a missing path or a folder. Never
        raises."""
        ...

    def read_text(self, path: Path) -> str:
        """The whole file at `path` decoded as strict UTF-8; `UnicodeDecodeError` for bytes that are not UTF-8, and the
        file system's `OSError` for anything else (missing, a folder, refused)."""
        ...

    def write_text(self, path: Path, text: str) -> None:
        """Replace the file at `path` with `text` encoded as UTF-8. A missing folder is not created: it raises
        `FileNotFoundError`; any other failure raises its `OSError`."""
        ...

    def make_folder(self, path: Path) -> None:
        """Make the folder at `path` with every missing parent; an existing folder is kept with what it holds. The file
        system's `OSError` otherwise (a file in the way is `FileExistsError`)."""
        ...
