from pathlib import Path

from unlit.platform.files import LocalFiles


class LocalSourceFiles:
    def __init__(self, files: LocalFiles) -> None:
        self._files = files

    def real(self, base: Path, path: Path) -> Path:
        return self._files.real_path(base / path)

    def read(self, base: Path, path: Path) -> bytes | None:
        return self._files.read_bytes(base / path)

    def write(self, base: Path, path: Path, data: bytes) -> None:
        self._files.write_bytes(base / path, data)

    def folder(self, path: str) -> bool:
        return self._files.is_folder(Path(path))
