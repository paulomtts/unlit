from typing import Protocol

from unlit.modules.resources.domain.limits import SlotKind


class SlotLine(Protocol):
    """The waiting steps of each class in the order they came, one numbered ticket per waiting step, alive while its
    holder keeps it and lives; each class has its own line and its own numbering. The one rule of the folder: a ticket
    is created, probed and removed only while the class's gate lock is held; so `take` and `ahead` are called only
    under that lock, and `drop` at any time."""

    def take(self, kind: SlotKind) -> int:
        """Make the class's folder when missing, create and lock the ticket whose number is one above the highest
        ticket file of the class's folder and the highest ticket of the class this instance holds, and answer that
        number. Raises `SlotLineUnavailable` for any `OSError`, with nothing held."""
        ...

    def ahead(self, kind: SlotKind, ticket: int | None) -> int:
        """How many tickets of the class with a number below `ticket` (every ticket for `None`) are alive. A ticket this
        instance holds is alive without a probe; any other is probed without waiting, and one whose lock the probe
        obtains is dead: not counted, and its file removed when it can be. Tickets at or above `ticket` are not looked
        at. 0, creating nothing, for a missing folder. Raises `SlotLineUnavailable` when the folder cannot be listed or
        a ticket cannot be opened or probed."""
        ...

    def drop(self, kind: SlotKind, ticket: int) -> bool:
        """Close the ticket's descriptor and forget it: `True`; `False`, changing nothing, for a ticket this instance
        does not hold. Never raises. The ticket's file stays."""
        ...
