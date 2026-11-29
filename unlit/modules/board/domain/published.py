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
class Blocker:
    """One entry of a card's `blockers`: the blocker's id, its kind (`card`, `issue` or `document`), the project that
    owns it, its title, its status, and whether it has released the card. A card shows its derived status and is
    released by the derived rule; an issue shows `open` or `closed` and is released once closed; a document shows no
    status and is always released; an id that is not found has no kind, project or title, shows `not-found` and is
    never released."""

    id: str
    kind: str | None
    project: Owner | None
    title: str | None
    status: str | None
    released: bool


@dataclass(frozen=True)
class CardDetail:
    """What the card commands answer: the card as stored, the ids of its children oldest first, the project that owns
    it, its derived status (a stored `todo` reads `blocked` while held back) and its blockers, ascending by id."""

    card: Card
    children: tuple[str, ...]
    owner: Owner
    status: str
    blockers: tuple[Blocker, ...]




@dataclass(frozen=True)
class CardTree:
    """One node of the board's tree: the card as stored, its derived status, its blockers ascending by id, and the trees
    of its children oldest first."""

    card: Card
    status: str
    blockers: tuple[Blocker, ...]
    children: tuple["CardTree", ...]
