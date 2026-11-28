from unlit.modules.projects.application.services.project_service import ProjectService
from unlit.modules.projects.contract import (
    Counted,
    CountProjects,
    CountProjectsResult,
    FindCurrentProject,
    FindCurrentProjectResult,
    ForgetProject,
    ForgetProjectResult,
    Forgotten,
    Found,
    InitProject,
    InitProjectResult,
    Listed,
    ListProjects,
    ListProjectsResult,
    NotFound,
    NothingAbove,
    NotRegisteredAt,
    Purged,
    PurgeData,
    PurgeDataResult,
    Registered,
    Relinked,
    RelinkProject,
    RelinkProjectResult,
    RootTaken,
)
from unlit.modules.projects.domain.errors import NoProjectAbove, ProjectNotFound, ProjectNotRegisteredAt, ProjectRootTaken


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

    def forget(self, cmd: ForgetProject) -> ForgetProjectResult:
        try:
            project = self._service.forget(cmd.cwd, cmd.path, cmd.project_id)
        except ProjectNotFound as error:
            return NotFound(error.ref)
        except ProjectNotRegisteredAt as error:
            return NotRegisteredAt(error.root_path)
        except NoProjectAbove as error:
            return NothingAbove(error.start)
        return Forgotten(project)

    def find_current(self, cmd: FindCurrentProject) -> FindCurrentProjectResult:
        try:
            project = self._service.current(cmd.cwd)
        except NoProjectAbove as error:
            return NothingAbove(error.start)
        return Found(project)

    def count_projects(self, cmd: CountProjects) -> CountProjectsResult:
        return Counted(self._service.registered_count())

    def purge(self, cmd: PurgeData) -> PurgeDataResult:
        return Purged(self._service.purge())
