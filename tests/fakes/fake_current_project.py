from pathlib import Path

from unlit.modules.board.domain.published import Owner


class FakeCurrentProject:
    def __init__(self, owner: Owner | None) -> None:
        self._owner = owner

    def at(self, cwd: Path) -> Owner | None:
        return self._owner
