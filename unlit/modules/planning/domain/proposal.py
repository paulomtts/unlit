from dataclasses import dataclass

KINDS = ("behavior", "docs", "config", "refactor")
"""The kinds a subtask may have, in the order a message lists them."""


@dataclass(frozen=True)
class CardDraft:
    """One card of a proposal file, as written; it validates nothing.

    `index` is the card's place in the file's `cards` list. `parent` is `None` for the milestone and names the key of
    another card otherwise. `files`, `est_lines`, `kind` and `spec_refs` belong to a subtask; a milestone or a story
    keeps their defaults.
    """

    index: int
    key: str
    title: str
    description: str
    parent: str | None
    blocked_by: tuple[str, ...]
    files: tuple[str, ...] = ()
    est_lines: int | None = None
    kind: str | None = None
    spec_refs: tuple[str, ...] = ()

    @property
    def path(self) -> str:
        """`cards[<index>]`: the card's place in the file, the prefix of a path to one of its fields."""
        return f"cards[{self.index}]"


@dataclass(frozen=True)
class Proposal:
    """A milestone proposal as the file holds it: its slug, its spec, the requirement ids it serves and its cards.

    It validates nothing: duplicate keys, a second milestone or an unknown parent are allowed, and every method answers
    for such a proposal without raising.
    """

    slug: str
    spec: str
    requirements: tuple[str, ...]
    cards: tuple[CardDraft, ...]

    def card(self, key: str) -> CardDraft | None:
        """The first card whose key is `key`, or `None` when no card has it."""
        return next((each for each in self.cards if each.key == key), None)

    def children(self, key: str) -> tuple[CardDraft, ...]:
        """Every card whose parent is `key`, in the order of `cards`; `()` when none."""
        return tuple(each for each in self.cards if each.parent == key)

    def level(self, card: CardDraft) -> str | None:
        """`"milestone"` for a card with no parent, `"story"` for a card under a milestone, `"subtask"` for a card
        under a story, and `None` otherwise: a parent that names no card, a card under a subtask, or a loop of parents.
        """
        if card.parent is None:
            return "milestone"
        parent = self.card(card.parent)
        if parent is None:
            return None
        if parent.parent is None:
            return "story"
        grandparent = self.card(parent.parent)
        if grandparent is not None and grandparent.parent is None:
            return "subtask"
        return None

    @property
    def stories(self) -> tuple[CardDraft, ...]:
        """The cards whose level is `"story"`, in the order of `cards`."""
        return tuple(each for each in self.cards if self.level(each) == "story")

    @property
    def subtasks(self) -> tuple[CardDraft, ...]:
        """The cards whose level is `"subtask"`, in the order of `cards`."""
        return tuple(each for each in self.cards if self.level(each) == "subtask")
