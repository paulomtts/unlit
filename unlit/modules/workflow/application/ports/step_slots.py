from typing import Protocol

from unlit.modules.workflow.domain.slots import SlotAnswer


class StepSlots(Protocol):
    """Where a step claims a governor slot before it starts and gives it back when it ends."""

    def claim(self, kind: str, ceiling: int | None) -> SlotAnswer:
        """Ask for one slot of the class `kind` (`"agent"` or `"gate"`); `ceiling` is the most slots of that class this
        process may hold, `None` for no ceiling. Never waits for a slot: a withheld claim answers at once with
        `granted` `False`. Raises `SlotsRefused` when the claim cannot be decided, and `ValueError` for any other
        `kind`."""
        ...

    def release(self, hold: int) -> None:
        """Give back the slot of a granted answer's `hold`; nothing happens and nothing is raised for a hold that is
        `0`, unknown or already released."""
        ...
