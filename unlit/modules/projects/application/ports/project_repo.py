from typing import Protocol

from unlit.modules.projects.domain.published import Project


class ProjectRepo(Protocol):
    def register(self, project: Project) -> Project:
        """Store `project`, or, when its `root_path` is stored already, give that one `project.name` and keep its id
        and `created_at`; answer the project as stored. One atomic step."""
        ...

    def all(self) -> list[Project]:
        """Every stored project, ordered by `created_at`."""
        ...

    def relink(self, ref: str, old_root: str | None, root_path: str, name: str | None) -> Project:
        """Give the project whose id is `ref`, else (when `old_root` is not `None`) the one whose `root_path` is
        `old_root`, the root `root_path` and, when `name` is not `None`, the name `name`, keeping its id and
        `created_at`; answer it as stored. Raise `ProjectNotFound(ref)` when there is no such project and
        `ProjectRootTaken(root_path, other)` when another project has `root_path`; either way nothing changes. One
        atomic step."""
        ...
