from unlit.modules.resources.application.services.machine_service import MachineService
from unlit.modules.resources.contract import ResourcesRefused, ResourcesShown, ShowResources, ShowResourcesResult
from unlit.modules.resources.domain.errors import MachineConfigError


class ResourcesController:
    def __init__(self, service: MachineService) -> None:
        self._service = service

    def show(self, cmd: ShowResources) -> ShowResourcesResult:
        try:
            return ResourcesShown(self._service.view())
        except MachineConfigError as error:
            return ResourcesRefused("MachineConfigError", error.at(self._service.config_path))
