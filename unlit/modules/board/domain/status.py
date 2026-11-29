from dataclasses import dataclass

from unlit.modules.board.domain.errors import StatusIsDerived, UnknownIssueStatus, UnknownStatus

STORED_STATUSES = ("todo", "in_progress", "done", "merged", "canceled", "archived")
ISSUE_STATUSES = ("open", "closed")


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


@dataclass(frozen=True)
class IssueStatus:
    """A status issues may be listed by: one of `ISSUE_STATUSES`, matched exactly; any other value raises
    `UnknownIssueStatus`."""

    value: str

    def __post_init__(self) -> None:
        if self.value not in ISSUE_STATUSES:
            raise UnknownIssueStatus(self.value)
