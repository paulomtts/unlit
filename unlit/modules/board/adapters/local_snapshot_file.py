import json
from pathlib import Path

from unlit.infra.files import LocalFiles
from unlit.modules.board.domain.errors import SnapshotUnreadable


class LocalSnapshotFile:
    def __init__(self, files: LocalFiles) -> None:
        self._files = files

    def read(self, path: Path) -> object:
        try:
            return self._files.read_json(path)
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
            raise SnapshotUnreadable(str(path), str(error)) from error
