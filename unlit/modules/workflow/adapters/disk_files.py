from pathlib import Path

from unlit.infra.files import LocalFiles
from unlit.modules.workflow.application.ports.files import Files


class DiskFiles(Files):
    """The workflow's files on the local file system."""

    def __init__(self, files: LocalFiles) -> None:
        self._files = files

    def list_names(self, folder: Path) -> list[str]:
        """The name of each entry of `folder`; the `OSError` listing it raised, as it is."""
        return [entry.name for entry in self._files.folder_entries(folder)]

    def read_text(self, path: Path) -> str:
        """The file's text as strict UTF-8; `FileNotFoundError(2, "No such file or directory", str(path))` when it is
        missing, and any other `OSError` or `UnicodeDecodeError` reading it as it is."""
        text = self._files.read_text(path)
        if text is None:
            raise FileNotFoundError(2, "No such file or directory", str(path))
        return text

    def append_text(self, path: Path, text: str) -> None:
        """`text`'s UTF-8 bytes appended to the file; the `OSError` appending raised, as it is."""
        self._files.append_bytes(path, text.encode("utf-8"))

    def is_folder(self, path: Path) -> bool:
        """Whether `path` is a folder, symlinks followed; `False` for a file or a missing path."""
        return path.is_dir()

    def same_place(self, first: Path, second: Path) -> bool:
        """Whether the two paths are one place once `LocalFiles.real_path` has made each absolute and followed its
        symlinks."""
        return self._files.real_path(first) == self._files.real_path(second)

    def real_path(self, path: Path) -> Path:
        """`path` made absolute against the current folder, then its symlinks followed and its `..` undone; a missing
        tail is kept."""
        return self._files.real_path(self._files.absolute(path))

    def is_file(self, path: Path) -> bool:
        """Whether `path` is a regular file, symlinks followed; `False` for a folder, a missing path or a dangling link."""
        return path.is_file()

    def read_bytes(self, path: Path) -> bytes:
        """The file's bytes; `FileNotFoundError(2, "No such file or directory", str(path))` when no regular file is
        there, and any other `OSError` reading it as it is."""
        data = self._files.read_bytes(path)
        if data is None:
            raise FileNotFoundError(2, "No such file or directory", str(path))
        return data

    def link_target(self, path: Path) -> str | None:
        """The text of the link at `path` when it is a symbolic link, dangling or not; `None` for anything else or a
        missing path."""
        if not path.is_symlink():
            return None
        return str(path.readlink())

    def remove(self, path: Path) -> None:
        """The file at `path` deleted; `FileNotFoundError` when it is missing, and any other `OSError` as it is."""
        path.unlink()
