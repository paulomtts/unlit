"""The rollup rule: what a parent card's status becomes from its direct children's, and which statuses only a person
sets."""

from collections.abc import Iterable

MAX_ANCESTRY_DEPTH = 16
"""The most ancestors a rollup walks; a longer parent chain is refused."""

FINISHED_STATUSES = frozenset({"done", "merged"})
"""The statuses of a card whose work is finished."""

OUT_OF_PLAY_STATUSES = frozenset({"canceled", "archived"})
"""The statuses of a card that is not part of the plan: it neither holds its parent back nor pushes it forward."""

HUMAN_TERMINAL_STATUSES = (FINISHED_STATUSES | OUT_OF_PLAY_STATUSES) - {"done"}
"""The statuses only a person sets (`merged`, `canceled`, `archived`): a rollup never overwrites them."""


def is_human_terminal(status: str | None) -> bool:
    """Whether `status`, in any case, is one only a person sets; `None` is not."""
    return (status or "").lower() in HUMAN_TERMINAL_STATUSES


def stored_status(status: str) -> str:
    """`status` as the board stores it: exactly `blocked`, which the board derives, reads `todo`; any other value is
    returned as given."""
    return "todo" if status == "blocked" else status


def rollup_status(children_statuses: Iterable[str]) -> str | None:
    """A parent's status from its direct children's, by progress.

    Out-of-play children (any case) are ignored and the rest read as stored. `None` (the parent is not written) when
    none is left; `todo` when every one is exactly `todo`; `done` when every one is finished (any case; `merged` counts);
    otherwise `in_progress`. Never `merged`, `canceled` or `archived`. Any iterable is accepted, a generator included.
    """
    statuses = [stored_status(status) for status in children_statuses if status.lower() not in OUT_OF_PLAY_STATUSES]
    if not statuses:
        return None
    if all(status == "todo" for status in statuses):
        return "todo"
    if all(status.lower() in FINISHED_STATUSES for status in statuses):
        return "done"
    return "in_progress"
