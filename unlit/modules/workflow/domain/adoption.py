"""The turn a resumed run carries from its checkpoint's floor."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Adoption:
    """A turn a resumed run carries from its checkpoint's floor: the `phase` and `loop` of the turn, the run
    `source_run` that recorded it, and the `floor` of that turn's count. Equal when all four values are equal.
    """

    phase: str
    loop: int
    source_run: str
    floor: int
