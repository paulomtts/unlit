from pathlib import Path

from unlit.infra.files import LocalFiles


class FolderHostReader:
    def __init__(self, files: LocalFiles, root: Path) -> None:
        self._files = files
        self._root = root

    def read(self, path: str) -> str | None:
        """The text of `root / path`, read as UTF-8; `None` when it is missing, a folder, not readable or not UTF-8."""
        try:
            return self._files.read_text(self._at(path))
        except (OSError, UnicodeDecodeError):
            return None

    def names(self, folder: str) -> tuple[str, ...]:
        """The sorted names of the entries of `root / folder`; `()` when it is missing, a file or not readable."""
        try:
            return tuple(sorted(entry.name for entry in self._files.folder_entries(self._at(folder))))
        except OSError:
            return ()

    def _at(self, path: str) -> Path:
        return self._root / path.lstrip("/")
