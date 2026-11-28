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


@dataclass(frozen=True)
class Relinked:
    project: Project


@dataclass(frozen=True)
class NotFound:
    ref: str


@dataclass(frozen=True)
class RootTaken:
    root_path: str
    other: Project


RelinkProjectResult = Relinked | NotFound | RootTaken
