from dataclasses import dataclass


@dataclass(frozen=True)
class BoardCard:
    """One card as the board holds it, reduced to what an apply needs: its board id, its description (`None` when it
    has none) and the board ids of the cards that block it."""

    card_id: str
    description: str | None
    blocked_by: tuple[str, ...]
