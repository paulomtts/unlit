from unlit.modules.resources.application.logic.ceilings import ceilings
from unlit.modules.resources.application.ports.slot_files import SlotFiles
from unlit.modules.resources.application.services.machine_service import MachineService
from unlit.modules.resources.contract import ClaimSlot, ReleaseSlot, SlotGranted, SlotReleased, SlotUnknown, SlotWithheld

NO_SLOT = 0
"""The hold of a claim granted while the governor is off: no slot was taken."""

UNCOUNTED = -1
"""The `running` of a claim withheld because another claim of the class holds its gate lock."""


class GovernorService:
    def __init__(self, machine: MachineService, slots: SlotFiles, governed: bool) -> None:
        self._machine = machine
        self._slots = slots
        self._governed = governed

    def claim(self, cmd: ClaimSlot) -> SlotGranted | SlotWithheld:
        """`SlotGranted(0)` when the governor is off, reading and locking nothing. Otherwise the limit is the class's
        ceiling under `machine.config()` on `machine.facts()`, and a slot is kept when the slots held machine-wide in
        the class are fewer than the limit and this process holds fewer than `cmd.ceiling` of them (any number when it
        is `None`): `SlotGranted(hold)`. Else `SlotWithheld(limit, running, reason)` with `reason` `"busy"` and
        `running` -1 when another claim holds the class's gate lock, `"limit"` when the class is at its limit,
        `"project ceiling"` when only the project ceiling forbids it. Raises the `MachineConfigError` of
        `machine.config()` before any slot file is touched, and `SlotLocksUnavailable` when the slots cannot be
        locked."""
        if not self._governed:
            return SlotGranted(NO_SLOT)
        limit = ceilings(self._machine.config(), self._machine.facts()).of(cmd.kind)
        ceiling = cmd.ceiling

        def decide(running: int) -> bool:
            return running < limit and (ceiling is None or self._slots.held(cmd.kind) < ceiling)

        hold, running = self._slots.claim(cmd.kind, limit, decide)
        if hold is not None:
            return SlotGranted(hold)
        if running is None:
            return SlotWithheld(limit, UNCOUNTED, "busy")
        return SlotWithheld(limit, running, "limit" if running >= limit else "project ceiling")

    def release(self, cmd: ReleaseSlot) -> SlotReleased | SlotUnknown:
        """`SlotReleased()` when the slot of `cmd.hold` is given up, and `SlotUnknown(cmd.hold)`, changing nothing, for
        a hold this process did not give or has already released. Reads no config."""
        if self._slots.release(cmd.hold):
            return SlotReleased()
        return SlotUnknown(cmd.hold)
