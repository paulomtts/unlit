from collections.abc import Mapping
from dataclasses import dataclass

NEW_PLACE = 0
"""The place an ask names when it has none yet and wants one if it is refused."""


@dataclass(frozen=True, kw_only=True)
class Seat:
    """Where a step sits in a run: its `attempt`, `None` unless given, and its phase, card and story, each `None` when
    it has none. Built by keyword only; equal by value and immutable."""

    attempt: int | None = None
    phase: str | None
    card_id: str | None
    story_id: str | None


@dataclass(frozen=True, kw_only=True)
class SlotAnswer:
    """A step's view of one claim for a slot. Built by keyword only; equal by value and immutable.

    `hold` is what a granted claim gives back on release, `0` meaning granted with no slot taken, and `None` when the
    claim was withheld. `limit`, `running` (`-1` when the slots could not be counted) and `reason` say why a claim was
    withheld; a granted answer holds `0`, `0` and `""` there, which mean nothing. `changes` are the limit changes the
    claim saw, oldest first, each a mapping of `class`, `old` (`None` for a first limit), `new`, `reason` and `inputs`.
    `place` is the place in the line to name at the next ask, `None` for a grant and for a withheld claim that holds
    no place.
    """

    hold: int | None
    changes: tuple[Mapping[str, object], ...]
    limit: int
    running: int
    reason: str
    place: int | None = None

    @property
    def granted(self) -> bool:
        """`True` exactly when the claim has a hold, a hold of `0` included: the step may start."""
        return self.hold is not None


@dataclass(frozen=True)
class StepCaps:
    """A project's ceilings and nice for its steps: the most agent steps and gate steps it may run at once, and the
    nice of a gate command; each is `None` when not set. Equal by value and immutable."""

    agents_max: int | None = None
    gates_max: int | None = None
    gate_nice: int | None = None
