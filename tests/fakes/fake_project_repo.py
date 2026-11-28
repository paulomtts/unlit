from collections.abc import Iterable, Mapping, Sequence
from dataclasses import replace

from unlit.modules.projects.domain.errors import ProjectNotFound, ProjectRootTaken
from unlit.modules.projects.domain.published import Project


class FakeProjectRepo:
    def __init__(self, projects: Iterable[Project] = (), documents: Mapping[str, Sequence[str]] | None = None) -> None:
        self._by_root = {project.root_path: project for project in projects}
        self._documents = dict(documents or {})

    def register(self, project: Project) -> Project:
        known = self._by_root.get(project.root_path)
        stored = project if known is None else replace(known, name=project.name)
        self._by_root[project.root_path] = stored
        return stored

    def all(self) -> list[Project]:
        return sorted(self._by_root.values(), key=lambda project: project.created_at)

    def relink(self, ref: str, old_root: str | None, root_path: str, name: str | None) -> Project:
        target = self.by_id(ref)
        if target is None and old_root is not None:
            target = self._by_root.get(old_root)
        if target is None:
            raise ProjectNotFound(ref)
        other = self._by_root.get(root_path)
        if other is not None and other.id != target.id:
            raise ProjectRootTaken(root_path, other)
        moved = replace(target, root_path=root_path, name=target.name if name is None else name)
        del self._by_root[target.root_path]
        self._by_root[root_path] = moved
        return moved

    def by_id(self, project_id: str) -> Project | None:
        return next((project for project in self._by_root.values() if project.id == project_id), None)

    def deepest(self, root_paths: Sequence[str]) -> Project | None:
        found = [self._by_root[root] for root in root_paths if root in self._by_root]
        return max(found, key=lambda project: len(project.root_path), default=None)

    def forget(self, project_id: str) -> tuple[str, ...]:
        target = self.by_id(project_id)
        if target is None:
            return ()
        del self._by_root[target.root_path]
        return tuple(self._documents.get(project_id, ()))
