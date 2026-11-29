from collections.abc import Mapping
from pathlib import Path

from unlit.modules.board.domain.published import Owner


class FakeCurrentProject:
    def __init__(self, owner: Owner | None, roots: Mapping[str, Path] = {}) -> None:
        self._owner = owner
        self._roots = dict(roots)

    def at(self, cwd: Path) -> Owner | None:
        return self._owner

    def root(self, project_id: str) -> Path:
        return self._roots[project_id]
