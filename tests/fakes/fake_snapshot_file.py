from collections.abc import Mapping
from pathlib import Path

from unlit.modules.board.domain.errors import SnapshotUnreadable


class FakeSnapshotFile:
    def __init__(self, files: Mapping[Path, object] = {}) -> None:
        self._files = dict(files)

    def read(self, path: Path) -> object:
        if path not in self._files:
            raise SnapshotUnreadable(str(path), f"[Errno 2] No such file or directory: '{path}'")
        return self._files[path]
