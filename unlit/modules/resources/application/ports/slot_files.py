from collections.abc import Callable
from typing import Protocol

from unlit.modules.resources.domain.limits import SlotKind


class SlotFiles(Protocol):
    """The machine-wide count of running steps of each class: one slot held per running step, for as long as its
    holder keeps it and lives. The probe range of a class for a `span` is `1 .. max(span, highest slot)`."""

    def claim(self, kind: SlotKind, span: int, decide: Callable[[int], bool]) -> tuple[int | None, int | None]:
        """Under the class's gate lock, taken without waiting: count the slots others hold in the probe range, call
        `decide(running)` once, and answer `(hold, running)` with a new positive `hold` keeping the lowest free slot
        when it says yes, else `(None, running)` with no slot kept. `(None, None)`, with `decide` not called and
        nothing counted, when the gate lock is held elsewhere. What `decide` raises propagates and no slot is kept.
        Raises `SlotLocksUnavailable` when the slots cannot be locked, with no slot kept."""
        ...

    def release(self, hold: int) -> bool:
        """Give up the slot of `hold`: `True`; `False`, changing nothing, for a hold this instance did not give or has
        already released."""
        ...

    def running(self, kind: SlotKind, span: int) -> int:
        """The number of slots held in the probe range, counted without the gate lock: never lower than the slots held
        for the whole count, possibly one higher while a claim runs. Creates nothing and holds nothing afterwards.
        Raises `SlotLocksUnavailable` when the slots cannot be locked."""
        ...

    def held(self, kind: SlotKind) -> int:
        """The holds of the class `kind` this instance has given and not released."""
        ...
