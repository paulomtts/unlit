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


@dataclass(frozen=True)
class Forgotten:
    project: Project


@dataclass(frozen=True)
class NotRegisteredAt:
    root_path: str


@dataclass(frozen=True)
class NothingAbove:
    start: str


ForgetProjectResult = Forgotten | NotFound | NotRegisteredAt | NothingAbove


@dataclass(frozen=True)
class Counted:
    count: int


CountProjectsResult = Counted


@dataclass(frozen=True)
class Purged:
    projects_removed: int


PurgeDataResult = Purged


@dataclass(frozen=True)
class Found:
    project: Project


FindCurrentProjectResult = Found | NothingAbove
