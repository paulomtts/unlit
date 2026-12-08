from collections.abc import Mapping, Sequence
from typing import Protocol

from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Card, Owner


class CardRepo(Protocol):
    def add(self, project_id: str, card: Card, blocked_by: Sequence[str] = ()) -> None:
        """Store `card` as an entity of the project whose id is `project_id`, with an edge from it to each id of
        `blocked_by`, in order, all in one atomic step: both its rows and every edge, or nothing, a refused edge (an id
        given twice) raising."""
        ...

    def get(self, card_id: str) -> Card | None:
        """The card whose id is exactly `card_id`, of any project; `None` when there is none, the id of an issue or a
        document included. Reads only."""
        ...

    def owner(self, entity_id: str) -> Owner | None:
        """The project owning the entity whose id is `entity_id`, of any kind; `None` for an unknown id. Reads only."""
        ...

    def children(self, card_id: str) -> tuple[str, ...]:
        """The ids of the cards whose parent is `card_id`, oldest `created_at` first, then ascending by id; `()` when there
        are none. Reads only."""
        ...

    def children_in(self, project_id: str) -> Mapping[str, tuple[str, ...]]:
        """Each card of the project whose id is `project_id` that has children, by id, with the ids of its children in
        the order `children` answers them; a card without children is no key, and a project without any answers `{}`.
        Reads only."""
        ...

    def in_project(self, project_id: str, status: str | None, parent_id: str | None) -> tuple[Card, ...]:
        """The cards of the project whose id is `project_id`, oldest `created_at` first; a `status` or a `parent_id`
        that is not `None` keeps only the cards whose stored value equals it exactly. Reads only."""
        ...

    def parents(self, project_id: str) -> Mapping[str, str | None]:
        """Every card id of the project whose id is `project_id`, each with its `parent_id` (`None` for no parent).
        Reads only."""
        ...

    def update(self, card_id: str, changes: Mapping[str, str | None]) -> None:
        """Write exactly the columns `changes` names, with its values, to the card whose id is `card_id`, in one
        statement; its keys are among `title`, `description`, `status`, `parent_id` and `updated_at`. A refused write
        changes nothing and raises."""
        ...

    def delete(self, card_ids: Sequence[str]) -> None:
        """Delete, in the given order, each card whose id is in `card_ids`, with every `blocked_by` and `refs` row
        pointing at it from any project and every row of its own, all in one atomic step: every one of them, or none,
        the refusal raising. An id that is not a card is skipped."""
        ...

    def graph(self) -> Mapping[str, Node]:
        """Every entity of every project, by id, as a `Node`: its kind, title, owner and status; a card's `parent_id` and
        the ids it is blocked by, ascending, an id that is no entity kept among them. Reads only."""
        ...

    def block(self, card_id: str, blocker_id: str) -> None:
        """Store the edge saying the card `card_id` is blocked by `blocker_id`. A pair already stored is refused:
        nothing is stored and it raises."""
        ...

    def unblock(self, card_id: str, blocker_id: str) -> None:
        """Delete the edge saying the card `card_id` is blocked by `blocker_id` when it is stored; nothing otherwise."""
        ...
