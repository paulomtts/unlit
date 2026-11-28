from dataclasses import dataclass

from unlit.modules.board.domain.errors import StatusIsDerived, UnknownStatus

STORED_STATUSES = ("todo", "in_progress", "done", "merged", "canceled", "archived")


@dataclass(frozen=True)
class StoredStatus:
    """A status a card may be written with: one of `STORED_STATUSES`, matched exactly. `blocked` raises
    `StatusIsDerived`, since it is derived and never stored; any other value raises `UnknownStatus`."""

    value: str

    def __post_init__(self) -> None:
        if self.value == "blocked":
            raise StatusIsDerived()
        if self.value not in STORED_STATUSES:
            raise UnknownStatus(self.value)
