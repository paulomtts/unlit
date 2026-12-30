from typing import Protocol

from unlit.modules.resources.domain.limits import SlotKind


class SlotLine(Protocol):
    """The waiting steps of each class in the order they came, one numbered ticket per waiting step, alive while its
    holder keeps it and lives; each class has its own line and its own numbering. The one rule of the folder: a ticket
    is created, probed and removed only while the class's gate lock is held; so `take` is called only under that lock,
    and `drop` at any time."""

    def take(self, kind: SlotKind) -> int:
        """Make the class's folder when missing, create and lock the ticket whose number is one above the highest
        ticket file of the class's folder and the highest ticket of the class this instance holds, and answer that
        number. Raises `SlotLineUnavailable` for any `OSError`, with nothing held."""
        ...

    def drop(self, kind: SlotKind, ticket: int) -> bool:
        """Close the ticket's descriptor and forget it: `True`; `False`, changing nothing, for a ticket this instance
        does not hold. Never raises. The ticket's file stays."""
        ...
