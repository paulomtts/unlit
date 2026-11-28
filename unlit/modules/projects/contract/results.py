from dataclasses import dataclass

from unlit.modules.projects.domain.published import Project


@dataclass(frozen=True)
class Registered:
    project: Project


InitProjectResult = Registered


@dataclass(frozen=True)
class Listed:
    projects: tuple[Project, ...]


ListProjectsResult = Listed
