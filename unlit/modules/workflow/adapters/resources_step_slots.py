from collections.abc import Mapping
from typing import Protocol

from unlit.modules.resources.contract import (
    ClaimSlot,
    ClaimSlotResult,
    LeaveLine,
    LeaveLineResult,
    LimitChanged,
    ReleaseSlot,
    ReleaseSlotResult,
    ResourcesShown,
    ShowResources,
    ShowResourcesResult,
    SlotGranted,
    SlotKind,
    SlotRefused,
    SlotWithheld,
)
from unlit.modules.workflow.application.ports.step_slots import StepSlots
from unlit.modules.workflow.domain.errors import SlotsRefused
from unlit.modules.workflow.domain.slots import SlotAnswer

_KINDS: dict[str, SlotKind] = {"agent": "agent", "gate": "gate"}


class _Resources(Protocol):
    def claim(self, cmd: ClaimSlot) -> ClaimSlotResult: ...

    def release(self, cmd: ReleaseSlot) -> ReleaseSlotResult: ...

    def show(self, cmd: ShowResources) -> ShowResourcesResult: ...

    def leave(self, cmd: LeaveLine) -> LeaveLineResult: ...


def _payloads(changes: tuple[LimitChanged, ...]) -> tuple[Mapping[str, object], ...]:
    return tuple(
        {"class": change.kind, "old": change.old, "new": change.new, "reason": change.reason, "inputs": change.inputs}
        for change in changes
    )


class ResourcesStepSlots(StepSlots):
    """Claims and releases slots, gives up places in the line, and reads the machine's niceness for verification
    commands, through the resources module's controller, one command per call."""

    def __init__(self, resources: _Resources) -> None:
        self._resources = resources

    def claim(self, kind: str, ceiling: int | None, place: int | None = None) -> SlotAnswer:
        """Send one `ClaimSlot(kind, ceiling, place)`: a grant answers its hold with limit `0`, running `0`, reason
        `""` and no place; a withheld claim answers no hold with its limit, running count, reason and place verbatim;
        both with their limit changes as payloads in order. A refusal raises `SlotsRefused` with its message verbatim.
        A `kind` other than `"agent"` or `"gate"` raises `ValueError` naming it, and nothing is sent."""
        slot_kind = _KINDS.get(kind)
        if slot_kind is None:
            raise ValueError(f"no slot class {kind!r}: a step claims an 'agent' or a 'gate' slot")
        match self._resources.claim(ClaimSlot(kind=slot_kind, ceiling=ceiling, place=place)):
            case SlotGranted(hold=hold, changes=changes):
                return SlotAnswer(hold=hold, limit=0, running=0, reason="", changes=_payloads(changes))
            case SlotWithheld(limit=limit, running=running, reason=reason, changes=changes, place=answered):
                return SlotAnswer(
                    hold=None, limit=limit, running=running, reason=reason, changes=_payloads(changes), place=answered
                )
            case SlotRefused(message=message):
                raise SlotsRefused(message)

    def leave(self, place: int) -> None:
        """Send one `LeaveLine(place)`, whatever the place, and answer nothing whether it was given up or unknown."""
        self._resources.leave(LeaveLine(place=place))

    def release(self, hold: int) -> None:
        """Send one `ReleaseSlot(hold)`, whatever the hold, and answer nothing whether it was released or unknown."""
        self._resources.release(ReleaseSlot(hold=hold))

    def gate_nice(self) -> int | None:
        """Send one `ShowResources()`: a shown view's `"gate_nice"` when it is an `int` and not a `bool`; `None` for a
        view without it (the governor off), any other value, or a refused show."""
        match self._resources.show(ShowResources()):
            case ResourcesShown(view=view):
                value = view.get("gate_nice")
                if isinstance(value, int) and not isinstance(value, bool):
                    return value
        return None
