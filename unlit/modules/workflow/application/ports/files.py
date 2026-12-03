from pathlib import Path
from typing import Protocol


class Files(Protocol):
    """Where the workflow's steps list folders and read and append files."""

    def list_names(self, folder: Path) -> list[str]:
        """The names of the entries, files and folders, in `folder`, in no promised order. An `OSError` when they cannot
        be listed: `FileNotFoundError` for a missing folder, `NotADirectoryError` for a file, `PermissionError` for a
        refused one."""
        ...

    def read_text(self, path: Path) -> str:
        """The whole text of the file at `path`, decoded as strict UTF-8. Raises `FileNotFoundError` for a missing path,
        `IsADirectoryError` for a folder, any other `OSError` reading it and `UnicodeDecodeError` for bytes that are not
        UTF-8, each with the message the file system gives, such as `[Errno 2] No such file or directory: '<path>'`."""
        ...

    def append_text(self, path: Path, text: str) -> None:
        """Append `text` to the file at `path`, encoded as UTF-8 byte for byte, keeping every byte already there. A
        missing file is created; a missing folder is not (`FileNotFoundError`), and a folder at `path` raises
        `IsADirectoryError`."""
        ...
