from collections.abc import Iterable, Mapping
from pathlib import Path


class FakeFiles:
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
