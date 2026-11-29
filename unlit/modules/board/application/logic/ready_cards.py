from collections.abc import Mapping, Sequence

from unlit.modules.board.application.logic.derived_status import child_index, resolve_status
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Card


def ready_cards(parent_id: str | None, cards: Sequence[Card], graph: Mapping[str, Node]) -> tuple[Card, ...]:
    """The cards of `cards` ready to work on, `cards` being one project's cards oldest first and `graph` the store's,
    which holds each of them: with no `parent_id`, the cards that read `todo` and that no card of `cards` names as its
    parent; otherwise the cards whose parent is `parent_id` and that read `todo`, a card with children included. Both
    keep the order of `cards`."""
    if parent_id is None:
        parents = {card.parent_id for card in cards}
        candidates = [card for card in cards if card.id not in parents]
    else:
        candidates = [card for card in cards if card.parent_id == parent_id]
    index = child_index(graph)
    return tuple(card for card in candidates if resolve_status(card.id, graph, index) == "todo")
