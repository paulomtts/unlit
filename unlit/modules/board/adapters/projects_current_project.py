from pathlib import Path
from typing import Protocol

from unlit.modules.board.domain.published import Owner
from unlit.modules.projects.contract import FindCurrentProject, FindCurrentProjectResult, Found, NothingAbove


class _Projects(Protocol):
    def find_current(self, cmd: FindCurrentProject) -> FindCurrentProjectResult: ...


class ProjectsCurrentProject:
    def __init__(self, projects: _Projects) -> None:
        self._projects = projects

    def at(self, cwd: Path) -> Owner | None:
        match self._projects.find_current(FindCurrentProject(cwd)):
            case Found(project):
                return Owner(id=project.id, name=project.name)
            case NothingAbove():
                return None
