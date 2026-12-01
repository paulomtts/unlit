FINISHED_STATUSES = frozenset({"done", "merged"})
"""Board statuses meaning the card's work is finished (`merged` is a human's follow-up to `done`)."""

OUT_OF_PLAY_STATUSES = frozenset({"canceled", "archived"})
"""Board statuses meaning the card is not part of the plan at all; `archived` is treated exactly like `canceled`."""

LANDED_STATUSES = frozenset({"merged"}) | OUT_OF_PLAY_STATUSES
"""Board statuses whose work a human has landed (`merged`) or dropped (`canceled`, `archived`). Plain `done` is not
landed."""


def is_finished(status: str | None) -> bool:
    """True for `done` or `merged`, in any case."""
    return (status or "").lower() in FINISHED_STATUSES


def is_out_of_play(status: str | None) -> bool:
    """True for `canceled` or `archived`, in any case."""
    return (status or "").lower() in OUT_OF_PLAY_STATUSES


def is_landed(status: str | None) -> bool:
    """True for `merged`, `canceled` or `archived`, in any case."""
    return (status or "").lower() in LANDED_STATUSES
