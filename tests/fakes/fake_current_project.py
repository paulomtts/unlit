from collections.abc import Mapping, Sequence
from pathlib import Path

from unlit.modules.board.domain.published import Owner, ProjectRecord


class FakeCurrentProject:
    def __init__(self, owner: Owner | None, roots: Mapping[str, Path] = {}, registered: Sequence[ProjectRecord] = ()) -> None:
        self._owner = owner
        self._roots = dict(roots)
        self._registered = tuple(registered)

    def at(self, cwd: Path) -> Owner | None:
        return self._owner

    def root(self, project_id: str) -> Path:
        return self._roots[project_id]

    def registered(self) -> tuple[ProjectRecord, ...]:
        return self._registered

    def register(self, record: ProjectRecord) -> None:
        self._registered = (*self._registered, record)
