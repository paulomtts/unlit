from collections.abc import Iterable
from dataclasses import replace

from unlit.modules.projects.domain.errors import ProjectNotFound, ProjectRootTaken
from unlit.modules.projects.domain.published import Project


class FakeProjectRepo:
    def __init__(self, projects: Iterable[Project] = ()) -> None:
        self._by_root = {project.root_path: project for project in projects}

    def register(self, project: Project) -> Project:
        known = self._by_root.get(project.root_path)
        stored = project if known is None else replace(known, name=project.name)
        self._by_root[project.root_path] = stored
        return stored

    def all(self) -> list[Project]:
        return sorted(self._by_root.values(), key=lambda project: project.created_at)

    def relink(self, ref: str, old_root: str | None, root_path: str, name: str | None) -> Project:
        target = next((project for project in self._by_root.values() if project.id == ref), None)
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
