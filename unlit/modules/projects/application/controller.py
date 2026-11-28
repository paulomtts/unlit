from unlit.modules.projects.application.services.project_service import ProjectService
from unlit.modules.projects.contract import InitProject, InitProjectResult, Listed, ListProjects, ListProjectsResult, Registered


class ProjectsController:
    def __init__(self, service: ProjectService) -> None:
        self._service = service

    def init(self, cmd: InitProject) -> InitProjectResult:
        return Registered(self._service.init(cmd.root, cmd.name))

    def list_projects(self, cmd: ListProjects) -> ListProjectsResult:
        return Listed(self._service.projects())
