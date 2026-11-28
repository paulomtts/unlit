from pathlib import Path

from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.projects.application.logic.old_root import old_root
from unlit.modules.projects.application.ports.project_repo import ProjectRepo
from unlit.modules.projects.domain.published import Project


class ProjectService:
    def __init__(self, repo: ProjectRepo, clock: Clock, ids: IdSource) -> None:
        self._repo = repo
        self._clock = clock
        self._ids = ids

    def init(self, root: Path, name: str | None) -> Project:
        project = Project(
            id=str(self._ids.new()),
            name=name or root.name,
            root_path=str(root),
            created_at=self._clock.now().isoformat(),
        )
        return self._repo.register(project)

    def projects(self) -> tuple[Project, ...]:
        return tuple(self._repo.all())

    def relink(self, root: Path, ref: str, name: str | None) -> Project:
        return self._repo.relink(ref, old_root(str(root), ref), str(root), name or None)
