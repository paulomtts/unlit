import os
from collections.abc import Iterable, Mapping
from pathlib import Path


class FakeFiles:
    """`Files` in memory. It has no symlinks: `same_place` compares the two paths with `os.path.normpath`, and
    `real_path` is `os.path.normpath` of the path. `asked` holds every `is_folder`, `is_file`, `real_path` and
    `same_place` question, in order; `read` every path `read_text` or `read_bytes` was given."""

    def __init__(
        self,
        files: Mapping[Path, bytes | str] | None = None,
        folders: Iterable[Path] = (),
        refused: Mapping[Path, OSError] | None = None,
    ) -> None:
        self.files: dict[Path, bytes] = {}
        self.folders: set[Path] = set()
        self.refused: dict[Path, OSError] = dict(refused or {})
        self.listed: list[Path] = []
        self.read: list[Path] = []
        self.asked: list[tuple[str, ...]] = []
        for folder in folders:
            self.mkdir(folder)
        for path, data in (files or {}).items():
            self.write(path, data)

    def write(self, path: Path, data: bytes | str) -> None:
        self.files[path] = data.encode("utf-8") if isinstance(data, str) else bytes(data)
        self.mkdir(path.parent)

    def mkdir(self, folder: Path) -> None:
        self.folders.update({folder, *folder.parents})

    def list_names(self, folder: Path) -> list[str]:
        self.listed.append(folder)
        if folder in self.refused:
            raise self.refused[folder]
        if folder in self.files:
            raise NotADirectoryError(20, "Not a directory", str(folder))
        if folder not in self.folders:
            raise FileNotFoundError(2, "No such file or directory", str(folder))
        return sorted(path.name for path in {*self.files, *self.folders} if path.parent == folder and path != folder)

    def read_text(self, path: Path) -> str:
        self.read.append(path)
        if path in self.refused:
            raise self.refused[path]
        if path in self.folders:
            raise IsADirectoryError(21, "Is a directory", str(path))
        if path not in self.files:
            raise FileNotFoundError(2, "No such file or directory", str(path))
        return self.files[path].decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")

    def append_text(self, path: Path, text: str) -> None:
        if path in self.refused:
            raise self.refused[path]
        if path in self.folders:
            raise IsADirectoryError(21, "Is a directory", str(path))
        if path.parent not in self.folders:
            raise FileNotFoundError(2, "No such file or directory", str(path))
        self.files[path] = self.files.get(path, b"") + text.encode("utf-8")

    def is_folder(self, path: Path) -> bool:
        self.asked.append(("is_folder", str(path)))
        return Path(os.path.normpath(path)) in self.folders

    def same_place(self, first: Path, second: Path) -> bool:
        self.asked.append(("same_place", str(first), str(second)))
        return os.path.normpath(first) == os.path.normpath(second)

    def real_path(self, path: Path) -> Path:
        self.asked.append(("real_path", str(path)))
        return Path(os.path.normpath(path))

    def is_file(self, path: Path) -> bool:
        self.asked.append(("is_file", str(path)))
        return Path(os.path.normpath(path)) in self.files

    def read_bytes(self, path: Path) -> bytes:
        self.read.append(path)
        if path in self.refused:
            raise self.refused[path]
        if path not in self.files:
            raise FileNotFoundError(2, "No such file or directory", str(path))
        return self.files[path]
