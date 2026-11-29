from collections.abc import Mapping

from unlit.modules.board.application.logic.derived_status import is_released, resolve_status
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Blocker


def blocker_entries(card_id: str, graph: Mapping[str, Node]) -> tuple[Blocker, ...]:
    """One entry per id of the `blocked_by` of the card `card_id`, a card of `graph`, in that order: an id not in
    `graph` reads `not-found`, with no kind, project or title, and is not released; a card shows its derived status
    and whether it is released; an issue shows its `open` or `closed` and is released once closed; a document shows
    no status and is released. Each entry is worked out on its own."""
    return tuple(_entry(blocker_id, graph) for blocker_id in graph[card_id].blocked_by)


def _entry(blocker_id: str, graph: Mapping[str, Node]) -> Blocker:
    node = graph.get(blocker_id)
    if node is None:
        return Blocker(id=blocker_id, kind=None, project=None, title=None, status="not-found", released=False)
    if node.kind == "card":
        status, released = resolve_status(blocker_id, graph), is_released(blocker_id, graph)
    elif node.kind == "issue":
        status, released = node.status, node.status != "open"
    else:
        status, released = None, True
    return Blocker(id=blocker_id, kind=node.kind, project=node.owner, title=node.title, status=status, released=released)
