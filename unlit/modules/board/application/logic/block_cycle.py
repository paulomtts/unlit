from collections.abc import Mapping

from unlit.modules.board.domain.graph import Node


def closes_a_block_cycle(card_id: str, blocker_id: str, graph: Mapping[str, Node]) -> bool:
    """Whether blocking the card `card_id` on `blocker_id` closes a loop: walking `blocked_by` edges only, never a
    parent, across every project, from `blocker_id`, true on reaching `card_id`. An id that is not in `graph` or has no
    edges ends its path, and an id met twice is not walked again."""
    stack = [blocker_id]
    visited: set[str] = set()
    while stack:
        current = stack.pop()
        if current == card_id:
            return True
        if current in visited:
            continue
        visited.add(current)
        node = graph.get(current)
        if node is not None:
            stack.extend(node.blocked_by)
    return False
