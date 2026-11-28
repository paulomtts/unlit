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
