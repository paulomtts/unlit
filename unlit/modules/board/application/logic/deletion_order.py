from collections.abc import Iterator, Sequence

from unlit.modules.board.domain.published import Card


def deletion_order(card_id: str, cards: Sequence[Card]) -> tuple[str, ...]:
    """The ids to delete for the card `card_id`, `cards` being a project's cards oldest first: for each child of the
    card, in the order of `cards`, that child's own ids by the same rule, then `card_id` last. An id met a second time
    is not listed again; a `card_id` that is not among `cards` answers `(card_id,)`."""
    children: dict[str, list[str]] = {}
    for card in cards:
        if card.parent_id is not None:
            children.setdefault(card.parent_id, []).append(card.id)
    order: list[str] = []
    seen = {card_id}
    stack: list[tuple[str, Iterator[str]]] = [(card_id, iter(children.get(card_id, ())))]
    while stack:
        current, pending = stack[-1]
        child = next((candidate for candidate in pending if candidate not in seen), None)
        if child is None:
            stack.pop()
            order.append(current)
        else:
            seen.add(child)
            stack.append((child, iter(children.get(child, ()))))
    return tuple(order)
