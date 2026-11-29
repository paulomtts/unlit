from collections.abc import Mapping, Sequence

from unlit.modules.board.application.logic.blocker_entries import blocker_entries
from unlit.modules.board.application.logic.derived_status import child_index, resolve_status
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Card, CardTree


def card_trees(root_id: str | None, cards: Sequence[Card], graph: Mapping[str, Node]) -> tuple[CardTree, ...]:
    """The board's trees, `cards` being one project's cards oldest first and `graph` the store's, which holds each of
    them: with no `root_id`, one tree per card of `cards` with no parent, in the order of `cards`; otherwise the one
    tree of the card `root_id`, or none when it is not among `cards`. A tree's children are the trees of the cards whose
    parent it is, in the order of `cards`; each tree carries its card's derived status and blocker entries. A card is
    placed once: met again, as in a stored loop of parents, it is left out with its subtree."""
    children: dict[str | None, list[Card]] = {}
    for card in cards:
        children.setdefault(card.parent_id, []).append(card)
    tops = children.get(None, []) if root_id is None else [card for card in cards if card.id == root_id]
    return _grow(tops, children, graph, child_index(graph), set())


def _grow(cards: Sequence[Card], children: Mapping[str | None, list[Card]], graph: Mapping[str, Node],
          index: Mapping[str, list[str]], placed: set[str]) -> tuple[CardTree, ...]:
    trees: list[CardTree] = []
    for card in cards:
        if card.id in placed:
            continue
        placed.add(card.id)
        grown = _grow(children.get(card.id, []), children, graph, index, placed)
        trees.append(CardTree(card=card, status=resolve_status(card.id, graph, index),
                              blockers=blocker_entries(card.id, graph, index),
                              children=grown))
    return tuple(trees)
