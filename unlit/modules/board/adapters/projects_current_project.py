from pathlib import Path
from typing import Protocol

from unlit.modules.board.domain.published import Owner, ProjectRecord
from unlit.modules.projects.contract import (
    FindCurrentProject,
    FindCurrentProjectResult,
    Found,
    ListProjects,
    ListProjectsResult,
    NothingAbove,
)
from unlit.modules.projects.contract import Listed as ListedProjects


class _Projects(Protocol):
    def find_current(self, cmd: FindCurrentProject) -> FindCurrentProjectResult: ...

    def list_projects(self, cmd: ListProjects) -> ListProjectsResult: ...


class ProjectsCurrentProject:
    def __init__(self, projects: _Projects) -> None:
        self._projects = projects

    def at(self, cwd: Path) -> Owner | None:
        match self._projects.find_current(FindCurrentProject(cwd)):
            case Found(project):
                return Owner(id=project.id, name=project.name)
            case NothingAbove():
                return None

    def root(self, project_id: str) -> Path:
        match self._projects.list_projects(ListProjects()):
            case ListedProjects(projects):
                for project in projects:
                    if project.id == project_id:
                        return Path(project.root_path)
        raise LookupError(project_id)

    def registered(self) -> tuple[ProjectRecord, ...]:
        match self._projects.list_projects(ListProjects()):
            case ListedProjects(projects):
                return tuple(ProjectRecord(id=project.id, name=project.name, root_path=project.root_path,
                                           created_at=project.created_at) for project in projects)
