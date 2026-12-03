from collections.abc import Iterable, Mapping
from pathlib import Path


class FakeDispatchFiles:
    def __init__(self, folders: Iterable[Path] = (), files: Mapping[Path, bytes | OSError] | None = None) -> None:
        self.folders = set(folders)
        self.files: dict[Path, bytes | OSError] = dict(files or {})
        self.calls: list[tuple[str, Path]] = []
        self.writes: list[tuple[Path, str]] = []

    def is_folder(self, path: Path) -> bool:
        self.calls.append(("is_folder", path))
        return path in self.folders

    def is_file(self, path: Path) -> bool:
        self.calls.append(("is_file", path))
        return path in self.files

    def read_text(self, path: Path) -> str:
        self.calls.append(("read_text", path))
        if path in self.folders:
            raise IsADirectoryError(21, "Is a directory", str(path))
        if path not in self.files:
            raise FileNotFoundError(2, "No such file or directory", str(path))
        held = self.files[path]
        if isinstance(held, OSError):
            raise held
        return held.decode("utf-8")

    def write_text(self, path: Path, text: str) -> None:
        self.calls.append(("write_text", path))
        if path.parent not in self.folders:
            raise FileNotFoundError(2, "No such file or directory", str(path))
        held = self.files.get(path)
        if isinstance(held, OSError):
            raise held
        self.files[path] = text.encode("utf-8")
        self.writes.append((path, text))

    def make_folder(self, path: Path) -> None:
        self.calls.append(("make_folder", path))
        held = self.files.get(path)
        if isinstance(held, OSError):
            raise held
        if held is not None:
            raise FileExistsError(17, "File exists", str(path))
        self.folders.update({path, *path.parents})
