import contextlib

from unlit.kernel.time import Clock
from unlit.modules.resources.application.logic.ceilings import ceilings
from unlit.modules.resources.application.ports.slot_files import SlotFiles
from unlit.modules.resources.application.services.machine_service import MachineService
from unlit.modules.resources.application.services.sampler_service import SamplerService
from unlit.modules.resources.contract import ClaimSlot, LimitChanged, ReleaseSlot, SlotGranted, SlotReleased, SlotUnknown, SlotWithheld
from unlit.modules.resources.domain.errors import MachineConfigError, SlotLocksUnavailable

NO_SLOT = 0
"""The hold of a claim granted while the governor is off: no slot was taken."""

UNCOUNTED = -1
"""The `running` of a claim withheld because another claim of the class holds its gate lock."""


class GovernorService:
    def __init__(self, machine: MachineService, slots: SlotFiles, sampler: SamplerService, clock: Clock, governed: bool) -> None:
        self._machine = machine
        self._slots = slots
        self._sampler = sampler
        self._clock = clock
        self._governed = governed

    def claim(self, cmd: ClaimSlot) -> SlotGranted | SlotWithheld:
        """`SlotGranted(0)` when the governor is off, reading and locking nothing. Otherwise the limit is the class's
        ceiling under `machine.config()` on `machine.facts()`, and in `adaptive` mode the machine is first sampled
        (`SamplerService.refresh`). A slot is kept when the slots held machine-wide in the class are fewer than the
        limit and this process holds fewer than `cmd.ceiling` of them (any number when it is `None`):
        `SlotGranted(hold)`. Else `SlotWithheld(limit, running, reason)` with `reason` `"busy"` and `running` -1 when
        another claim holds the class's gate lock, `"limit"` when the class is at its limit, `"project ceiling"` when
        only the project ceiling forbids it. Raises the `MachineConfigError` of `machine.config()` before any file is
        touched, and `SlotLocksUnavailable` when the slots or the ring cannot be locked."""
        if not self._governed:
            return SlotGranted(NO_SLOT)
        config = self._machine.config()
        limit = ceilings(config, self._machine.facts()).of(cmd.kind)
        if config.mode == "adaptive":
            self._sampler.refresh()
        return self._take(cmd, limit, False, ())

    def release(self, cmd: ReleaseSlot) -> SlotReleased | SlotUnknown:
        """`SlotReleased()` when the slot of `cmd.hold` is given up, and `SlotUnknown(cmd.hold)`, changing nothing, for
        a hold this process did not give or has already released. In `adaptive` mode the machine is then sampled as
        `SamplerService.refresh` does; a broken machine file, `fixed` mode or a lock that cannot be taken skip it, and
        sampling never changes the answer or raises."""
        released = self._slots.release(cmd.hold)
        self._sample_quietly()
        return SlotReleased() if released else SlotUnknown(cmd.hold)

    def _take(self, cmd: ClaimSlot, limit: int, short: bool, changes: tuple[LimitChanged, ...]) -> SlotGranted | SlotWithheld:
        ceiling = cmd.ceiling

        def decide(running: int) -> bool:
            return running < limit and not (short and running >= 1) and (ceiling is None or self._slots.held(cmd.kind) < ceiling)

        hold, running = self._slots.claim(cmd.kind, limit, decide)
        if hold is not None:
            return SlotGranted(hold, changes)
        if running is None:
            return SlotWithheld(limit, UNCOUNTED, "busy", changes)
        reason = "limit" if running >= limit else "memory" if short and running >= 1 else "project ceiling"
        return SlotWithheld(limit, running, reason, changes)

    def _sample_quietly(self) -> None:
        if not self._governed:
            return
        with contextlib.suppress(MachineConfigError, SlotLocksUnavailable):
            if self._machine.config().mode == "adaptive":
                self._sampler.refresh()
