from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from unlit.modules.runs.application.logic.card_status import is_landed

_UNDER_WAY = frozenset({"started", "escalated", "stopped"})


@dataclass(frozen=True)
class Mark:
    """A status the board should carry for `card_id`, and `was`, the status the board carries now, as it gave it."""

    card_id: str
    status: str
    was: str


def missing_marks(rows: Sequence[tuple[str, str]], board: Mapping[str, str]) -> list[Mark]:
    """The marks the board missed, one per `(card id, run status)` row of `rows` that needs one, in the order of `rows`.

    `board` maps a card id to its board status. A row run `done` whose board status is neither `done` nor one only a
    person sets (`merged`, `canceled`, `archived`) gets `done`; a row run `started`, `escalated` or `stopped` whose
    board status is `todo` gets `in_progress`; any other row, and a row whose card `board` lacks, gets none. Statuses
    compare in lower case; `was` is the board status exactly as given. `[]` when nothing is missing.
    """
    marks: list[Mark] = []
    for card_id, run_status in rows:
        if card_id not in board:
            continue
        was = board[card_id]
        ran, shown = run_status.lower(), was.lower()
        if ran == "done" and shown != "done" and not is_landed(shown):
            marks.append(Mark(card_id, "done", was))
        elif ran in _UNDER_WAY and shown == "todo":
            marks.append(Mark(card_id, "in_progress", was))
    return marks


def unfinished_marks(rows: Sequence[tuple[str, str]], board: Mapping[str, str]) -> list[Mark]:
    """The marks `done` a finished run may write, one per `(card id, run status)` row of `rows` that needs one, in the
    order of `rows`.

    `board` maps a card id to its board status. A row run `done` whose board status is `in_progress` gets `done`; any
    other row, a row whose board status is anything else (`todo`, `blocked`, `done`, `merged`, `canceled`,
    `archived`, ...), and a row whose card `board` lacks, gets none. Statuses compare in lower case; `was` is the board
    status exactly as given. `[]` when no row needs a mark. Reads and writes nothing.
    """
    return [
        Mark(card_id, "done", board[card_id])
        for card_id, run_status in rows
        if run_status.lower() == "done" and board.get(card_id, "").lower() == "in_progress"
    ]
