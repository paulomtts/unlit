from pathlib import Path
from typing import Protocol


class Files(Protocol):
    """Where the workflow's steps list folders, read and append files, and ask whether a path is a folder, a file or a
    link, where it really is, and whether two paths name one place."""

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

    def is_folder(self, path: Path) -> bool:
        """Whether a folder exists at `path`, symlinks followed; a missing path or a file is `False`, and a missing path
        never raises."""
        ...

    def same_place(self, first: Path, second: Path) -> bool:
        """Whether `first` and `second` name the same place once each is made absolute, its symlinks followed and its `.`
        and `..` components and trailing separators undone; a tail that does not exist is kept as written once its `.`
        and `..` are undone."""
        ...

    def real_path(self, path: Path) -> Path:
        """`path` made absolute, its symlinks followed and its `.` and `..` undone; a tail that does not exist is kept as
        written once its `..` are undone. Never raises for a missing path."""
        ...

    def is_file(self, path: Path) -> bool:
        """Whether a regular file exists at `path`, symlinks followed; a folder or a missing path is `False`, and it never
        raises."""
        ...

    def read_bytes(self, path: Path) -> bytes:
        """The whole bytes of the regular file at `path`, symlinks followed, nothing decoded.
        `FileNotFoundError(2, "No such file or directory", str(path))` when no regular file is there, a folder included;
        any other `OSError` reading it as the file system gives it."""
        ...

    def link_target(self, path: Path) -> str | None:
        """The target the symbolic link at `path` holds, as the link holds it, not followed; `None` when `path` is not a
        link or is missing. Only the last part of `path` is asked about: the links of its folders are followed. Never
        raises for a missing path."""
        ...

    def remove(self, path: Path) -> None:
        """Delete the file at `path`. A missing path raises `FileNotFoundError` with the message the file system gives,
        `[Errno 2] No such file or directory: '<path>'`; any other `OSError` deleting it reaches the caller as it is."""
        ...
