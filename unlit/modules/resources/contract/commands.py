from dataclasses import dataclass
from typing import Literal

SlotKind = Literal["agent", "gate"]
"""The two classes of slot: an agent step and a gate (verification) step."""

NEW_PLACE = 0
"""The place an ask names when it has none yet and wants one when it is refused."""


@dataclass(frozen=True)
class ShowResources:
    pass


@dataclass(frozen=True)
class ClaimSlot:
    """Ask for a slot of the class `kind` for one step; `ceiling` is the most slots of the class this process may hold
    at once, `None` for no such ceiling. `place` is the ask's place in the line of its class: `None` for none (the
    claim is decided without the line), `NEW_PLACE` for a place to be given when the claim is refused, or the place an
    earlier `SlotWithheld` of this process answered."""

    kind: SlotKind
    ceiling: int | None = None
    place: int | None = None


@dataclass(frozen=True)
class ReleaseSlot:
    """Give back the slot of `hold`, the hold a `SlotGranted` answered."""

    hold: int


@dataclass(frozen=True)
class LeaveLine:
    """Give up `place`, the place a `SlotWithheld` of this process answered, in the line of its class."""

    place: int
