from unlit.modules.projects.application.services.project_service import ProjectService
from unlit.modules.projects.contract import (
    InitProject,
    InitProjectResult,
    Listed,
    ListProjects,
    ListProjectsResult,
    NotFound,
    Registered,
    Relinked,
    RelinkProject,
    RelinkProjectResult,
    RootTaken,
)
from unlit.modules.projects.domain.errors import ProjectNotFound, ProjectRootTaken


class ProjectsController:
    def __init__(self, service: ProjectService) -> None:
        self._service = service

    def init(self, cmd: InitProject) -> InitProjectResult:
        return Registered(self._service.init(cmd.root, cmd.name))

    def list_projects(self, cmd: ListProjects) -> ListProjectsResult:
        return Listed(self._service.projects())

    def relink(self, cmd: RelinkProject) -> RelinkProjectResult:
        try:
            project = self._service.relink(cmd.root, cmd.ref, cmd.name)
        except ProjectNotFound as error:
            return NotFound(error.ref)
        except ProjectRootTaken as error:
            return RootTaken(error.root_path, error.other)
        return Relinked(project)
