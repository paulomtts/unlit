from collections.abc import Iterable, Mapping
from pathlib import Path


class FakeSourceFiles:
    def __init__(self, files: Mapping[Path, bytes] = {}, links: Mapping[Path, Path] = {}, folders: Iterable[str] = ()) -> None:
        self.files = dict(files)
        self._links = dict(links)
        self._folders = set(folders)

    def folder(self, path: str) -> bool:
        return path in self._folders

    def real(self, base: Path, path: Path) -> Path:
        return self._followed(base / path)

    def read(self, base: Path, path: Path) -> bytes | None:
        return self.files.get(self.real(base, path))

    def write(self, base: Path, path: Path, data: bytes) -> None:
        self.files[self.real(base, path)] = data

    def _followed(self, path: Path) -> Path:
        real = Path(path.anchor)
        for part in path.parts[1:]:
            real = real.parent if part == ".." else real / part
            if real in self._links:
                real = self._followed(self._links[real])
        return real
