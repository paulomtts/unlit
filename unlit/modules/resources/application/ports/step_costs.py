from typing import Protocol

from unlit.modules.resources.domain.limits import SlotKind, StepUse


class StepCosts(Protocol):
    """The measured steps of this machine, of every run and project."""

    def recent(self, kind: SlotKind) -> tuple[StepUse, ...]:
        """The newest `COST_WINDOW` measured steps of the class `kind`, newest first; `()` when none is recorded or the
        store refuses."""
        ...

    def settled(self, kind: SlotKind) -> tuple[StepUse, ...]:
        """The newest `COST_LONG_WINDOW` measured steps of the class `kind`, newest first; all of them when fewer are
        recorded; `()` when none is recorded or the store refuses."""
        ...
