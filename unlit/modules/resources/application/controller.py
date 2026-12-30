from unlit.modules.resources.application.services.governor_service import NO_SLOT, GovernorService
from unlit.modules.resources.application.services.line_service import LineService
from unlit.modules.resources.application.services.machine_service import MachineService
from unlit.modules.resources.contract import (
    ClaimSlot,
    ClaimSlotResult,
    LeaveLine,
    LeaveLineResult,
    LineLeft,
    ReleaseSlot,
    ReleaseSlotResult,
    ResourcesRefused,
    ResourcesShown,
    ShowResources,
    ShowResourcesResult,
    SlotRefused,
    SlotReleased,
)
from unlit.modules.resources.domain.errors import MachineConfigError, SlotLocksUnavailable


class ResourcesController:
    def __init__(self, service: MachineService, governor: GovernorService, line: LineService) -> None:
        self._service = service
        self._governor = governor
        self._line = line

    def show(self, cmd: ShowResources) -> ShowResourcesResult:
        try:
            return ResourcesShown(self._governor.view())
        except MachineConfigError as error:
            return ResourcesRefused("MachineConfigError", error.at(self._service.config_path))
        except SlotLocksUnavailable as error:
            return ResourcesRefused("SlotLocksUnavailable", error.text)

    def claim(self, cmd: ClaimSlot) -> ClaimSlotResult:
        try:
            return self._governor.claim(cmd)
        except MachineConfigError as error:
            return SlotRefused("MachineConfigError", error.at(self._service.config_path))

    def release(self, cmd: ReleaseSlot) -> ReleaseSlotResult:
        if cmd.hold == NO_SLOT:
            return SlotReleased()
        return self._governor.release(cmd)

    def leave(self, cmd: LeaveLine) -> LeaveLineResult:
        self._line.leave(cmd.place)
        return LineLeft()
