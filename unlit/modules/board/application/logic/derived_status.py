from collections.abc import Mapping

from unlit.modules.board.domain.graph import Node

_RELEASING = frozenset({"done", "merged", "canceled", "archived"})


def resolve_status(card_id: str, graph: Mapping[str, Node], children: Mapping[str, list[str]]) -> str:
    """The status the card `card_id`, a card of `graph`, reads: its stored status unless that is `todo`; a `todo` card
    reads `blocked` when one of its blockers is not in `graph`, is an `open` issue, or is a card that is not released,
    or when its parent, a card, reads `blocked`; otherwise `todo`. A parent that is no card is ignored, a document never
    blocks, and a card met again on the same path reads `todo` and releases nothing, so a stored loop ends.
    `children` is `child_index(graph)`."""
    return _resolve(card_id, graph, children, frozenset())


def is_released(card_id: str, graph: Mapping[str, Node], children: Mapping[str, list[str]]) -> bool:
    """Whether the card `card_id`, a card of `graph`, no longer holds back the cards it blocks: it reads `done`,
    `merged`, `canceled` or `archived`, or it has at least one child card and every child is released. A card met again
    on the same path is not released, so a stored loop ends. `children` is `child_index(graph)`."""
    return _released(card_id, graph, children, frozenset())


def child_index(graph: Mapping[str, Node]) -> dict[str, list[str]]:
    """The ids of the cards of `graph` that name each card as their parent, keyed by that parent id, in the order of
    `graph`; a card with no children has no key."""
    children: dict[str, list[str]] = {}
    for entity_id, node in graph.items():
        if node.kind == "card" and node.parent_id is not None:
            children.setdefault(node.parent_id, []).append(entity_id)
    return children


def _resolve(card_id: str, graph: Mapping[str, Node], children: Mapping[str, list[str]], seen: frozenset[str]) -> str:
    node = graph[card_id]
    if node.status is not None and node.status != "todo":
        return node.status
    if card_id in seen:
        return "todo"
    path = seen | {card_id}
    if any(_holds_back(blocker_id, graph, children, path) for blocker_id in node.blocked_by):
        return "blocked"
    parent = None if node.parent_id is None else graph.get(node.parent_id)
    if parent is not None and parent.kind == "card" and _resolve(node.parent_id, graph, children, path) == "blocked":
        return "blocked"
    return "todo"


def _holds_back(blocker_id: str, graph: Mapping[str, Node], children: Mapping[str, list[str]], seen: frozenset[str]) -> bool:
    blocker = graph.get(blocker_id)
    if blocker is None:
        return True
    if blocker.kind == "issue":
        return blocker.status == "open"
    if blocker.kind == "card":
        return not _released(blocker_id, graph, children, seen)
    return False


def _released(card_id: str, graph: Mapping[str, Node], children: Mapping[str, list[str]], seen: frozenset[str]) -> bool:
    if _resolve(card_id, graph, children, seen) in _RELEASING:
        return True
    if card_id in seen:
        return False
    path = seen | {card_id}
    kids = children.get(card_id, [])
    return bool(kids) and all(_released(child, graph, children, path) for child in kids)
