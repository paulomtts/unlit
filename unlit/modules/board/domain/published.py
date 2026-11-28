from dataclasses import dataclass


@dataclass(frozen=True)
class Card:
    """A card: its fields, in this order, open the card detail the commands show."""

    id: str
    title: str
    description: str | None
    status: str
    parent_id: str | None
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class Owner:
    """The project that owns a card, as `show` names it."""

    id: str
    name: str


@dataclass(frozen=True)
class CardDetail:
    """What `show` answers: the card, the ids of its children oldest first, and the project that owns it."""

    card: Card
    children: tuple[str, ...]
    owner: Owner
