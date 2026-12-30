from typing import Protocol

from unlit.modules.workflow.domain.slots import SlotAnswer


class StepSlots(Protocol):
    """Where a step claims a governor slot before it starts and gives it back when it ends, gives up its place in the
    line of a slot class, and where it learns the machine's niceness for verification commands."""

    def claim(self, kind: str, ceiling: int | None, place: int | None = None) -> SlotAnswer:
        """Ask for one slot of the class `kind` (`"agent"` or `"gate"`); `ceiling` is the most slots of that class this
        process may hold, `None` for no ceiling. `place` is the claim's place in the line of its class: `None` for no
        place (the claim is decided without the line), `NEW_PLACE` for a first ask that wants a place if it is refused,
        or the `place` an earlier answer gave; the answer's `place` is the one to name at the next ask. Never waits for
        a slot: a withheld claim answers at once with `granted` `False`. Raises `SlotsRefused` when the claim cannot be
        decided, and `ValueError` for any other `kind`."""
        ...

    def leave(self, place: int) -> None:
        """Give up `place` in the line; nothing happens and nothing is raised for a place that is unknown or already
        left."""
        ...

    def release(self, hold: int) -> None:
        """Give back the slot of a granted answer's `hold`; nothing happens and nothing is raised for a hold that is
        `0`, unknown or already released."""
        ...

    def gate_nice(self) -> int | None:
        """The niceness the machine sets for verification commands, `None` when it sets none or cannot say (the
        governor off, a machine file that cannot be read). Never raises for either."""
        ...
