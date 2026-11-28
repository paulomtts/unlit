from pathlib import Path

from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.projects.application.logic.candidate_roots import candidate_roots
from unlit.modules.projects.application.logic.old_root import old_root
from unlit.modules.projects.application.ports.data_folder import DataFolder
from unlit.modules.projects.application.ports.document_backups import DocumentBackups
from unlit.modules.projects.application.ports.project_repo import ProjectRepo
from unlit.modules.projects.domain.errors import NoProjectAbove, ProjectNotFound, ProjectNotRegisteredAt
from unlit.modules.projects.domain.published import Project


class ProjectService:
    def __init__(self, repo: ProjectRepo, clock: Clock, ids: IdSource, backups: DocumentBackups, folder: DataFolder) -> None:
        self._repo = repo
        self._clock = clock
        self._ids = ids
        self._backups = backups
        self._folder = folder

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

    def current(self, start: Path) -> Project:
        project = self._repo.deepest(candidate_roots(str(start)))
        if project is None:
            raise NoProjectAbove(str(start))
        return project

    def forget(self, cwd: Path, path: Path | None, project_id: str | None) -> Project:
        project = self._target(cwd, path, project_id)
        self._backups.discard(self._repo.forget(project.id))
        return project

    def registered_count(self) -> int:
        return self._folder.registered() or 0

    def purge(self) -> int:
        count = self.registered_count()
        self._folder.erase()
        return count

    def _target(self, cwd: Path, path: Path | None, project_id: str | None) -> Project:
        if project_id is not None:
            project = self._repo.by_id(project_id)
            if project is None:
                raise ProjectNotFound(project_id)
            return project
        if path is not None:
            project = self._repo.deepest((str(path),))
            if project is None:
                raise ProjectNotRegisteredAt(str(path))
            return project
        return self.current(cwd)
