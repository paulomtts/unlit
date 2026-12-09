import os
from collections.abc import Iterable, Mapping
from pathlib import Path

_LINK_HOPS = 40


class FakeFiles:
    """`Files` in memory. `links` maps a symlink's path to its target. `real_path` is `os.path.normpath` of the path with
    the longest link that is the path or one of its parents replaced by its target, repeated until no link applies or
    40 times; with no `links` it is `os.path.normpath` of the path. A link's name is listed by its parent folder. With
    `links`, `is_folder`, `is_file`, `list_names` and `read_bytes` answer for that resolved path; `read_text`,
    `append_text` and `same_place` never follow a link, and `same_place` compares the two paths with
    `os.path.normpath`. `link_target` answers the target `links` holds for exactly that path, else `None`. `asked` holds
    every `is_folder`, `is_file`, `real_path`, `same_place` and `link_target` question, in order;
    `read` every path `read_text` or `read_bytes` was given, and `listed` every folder `list_names` was given, each as
    given, as do the paths the errors name."""

    def __init__(
        self,
        files: Mapping[Path, bytes | str] | None = None,
        folders: Iterable[Path] = (),
        refused: Mapping[Path, OSError] | None = None,
        links: Mapping[Path, Path] | None = None,
    ) -> None:
        self.files: dict[Path, bytes] = {}
        self.folders: set[Path] = set()
        self.refused: dict[Path, OSError] = dict(refused or {})
        self.links: dict[Path, Path] = dict(links or {})
        self.listed: list[Path] = []
        self.read: list[Path] = []
        self.asked: list[tuple[str, ...]] = []
        for folder in folders:
            self.mkdir(folder)
        for path, data in (files or {}).items():
            self.write(path, data)
        for link in self.links:
            self.mkdir(link.parent)

    def write(self, path: Path, data: bytes | str) -> None:
        self.files[path] = data.encode("utf-8") if isinstance(data, str) else bytes(data)
        self.mkdir(path.parent)

    def mkdir(self, folder: Path) -> None:
        self.folders.update({folder, *folder.parents})

    def _resolved(self, path: Path) -> Path:
        current = Path(os.path.normpath(path))
        for _ in range(_LINK_HOPS):
            link = next((place for place in (current, *current.parents) if place in self.links), None)
            if link is None:
                break
            current = Path(os.path.normpath(self.links[link] / current.relative_to(link)))
        return current

    def _place(self, path: Path) -> Path:
        return self._resolved(path) if self.links else path

    def list_names(self, folder: Path) -> list[str]:
        self.listed.append(folder)
        if folder in self.refused:
            raise self.refused[folder]
        place = self._place(folder)
        if place in self.files:
            raise NotADirectoryError(20, "Not a directory", str(folder))
        if place not in self.folders:
            raise FileNotFoundError(2, "No such file or directory", str(folder))
        entries = {*self.files, *self.folders, *self.links}
        return sorted(path.name for path in entries if path.parent == place and path != place)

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
        return self._resolved(path) in self.folders

    def same_place(self, first: Path, second: Path) -> bool:
        self.asked.append(("same_place", str(first), str(second)))
        return os.path.normpath(first) == os.path.normpath(second)

    def real_path(self, path: Path) -> Path:
        self.asked.append(("real_path", str(path)))
        return self._resolved(path)

    def is_file(self, path: Path) -> bool:
        self.asked.append(("is_file", str(path)))
        return self._resolved(path) in self.files

    def read_bytes(self, path: Path) -> bytes:
        self.read.append(path)
        if path in self.refused:
            raise self.refused[path]
        place = self._place(path)
        if place not in self.files:
            raise FileNotFoundError(2, "No such file or directory", str(path))
        return self.files[place]

    def link_target(self, path: Path) -> str | None:
        self.asked.append(("link_target", str(path)))
        target = self.links.get(path)
        return None if target is None else str(target)
