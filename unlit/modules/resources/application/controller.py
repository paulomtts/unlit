from unlit.modules.resources.application.services.machine_service import MachineService
from unlit.modules.resources.contract import ResourcesShown, ShowResources, ShowResourcesResult


class ResourcesController:
    def __init__(self, service: MachineService) -> None:
        self._service = service

    def show(self, cmd: ShowResources) -> ShowResourcesResult:
        return ResourcesShown(self._service.view())
