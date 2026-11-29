from dataclasses import dataclass

from unlit.modules.board.domain.published import Owner


@dataclass(frozen=True)
class Node:
    """One entity of the store as the status rule reads it; a graph is a mapping of entity id to node. `kind` is `card`,
    `issue` or `document`; `status` is a card's stored status, an issue's `open` or `closed`, `None` for a document;
    `parent_id` and `blocked_by` (ascending) are a card's, `None` and `()` for any other kind."""

    kind: str
    title: str
    owner: Owner
    status: str | None
    parent_id: str | None = None
    blocked_by: tuple[str, ...] = ()
