from pathlib import Path

from unlit.infra.files import LocalFiles
from unlit.modules.workflow.application.ports.dispatch_files import DispatchFiles


class LocalDispatchFiles(DispatchFiles):
    """An attempt's folders and files on the local disk."""

    def __init__(self, files: LocalFiles) -> None:
        self._files = files

    def is_folder(self, path: Path) -> bool:
        """Whether a folder exists at `path`, symlinks followed; `False` for a missing path, a file, or a path the
        process may not look at. Never raises."""
        try:
            return self._files.is_folder(path)
        except (OSError, ValueError):
            return False

    def is_file(self, path: Path) -> bool:
        """Whether a regular file exists at `path`, symlinks followed; `False` for a missing path, a folder, or a path
        the process may not look at. Never raises."""
        try:
            return path.is_file()
        except (OSError, ValueError):
            return False

    def read_text(self, path: Path) -> str:
        """The whole file at `path` decoded as strict UTF-8; `UnicodeDecodeError` or the file system's `OSError`
        otherwise."""
        return path.read_bytes().decode("utf-8")

    def write_text(self, path: Path, text: str) -> None:
        """Replace the file at `path` with the UTF-8 bytes of `text`; a missing folder raises `FileNotFoundError` and is
        not created."""
        path.write_bytes(text.encode("utf-8"))

    def make_folder(self, path: Path) -> None:
        """Make the folder at `path` with every missing parent; an existing folder is kept. The file system's `OSError`
        otherwise (a file in the way is `FileExistsError`)."""
        path.mkdir(parents=True, exist_ok=True)
