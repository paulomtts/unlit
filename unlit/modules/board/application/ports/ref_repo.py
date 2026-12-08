from collections.abc import Mapping, Sequence
from typing import Protocol

from unlit.modules.board.domain.published import Reference, StoredRef


class RefRepo(Protocol):
    def add(self, src_id: str, dst_id: str) -> None:
        """Store the `explicit` reference from the entity whose id is `src_id` to `dst_id`, an id of any project or of
        none, in one atomic step; a pair already held `explicit` is kept once, and a `link` one for the same pair is
        kept beside it. A `src_id` that is no entity stores nothing and raises."""
        ...

    def remove(self, src_id: str, dst_id: str) -> None:
        """Delete the `explicit` reference from `src_id` to `dst_id` when it is stored, in one atomic step; a `link`
        one is never deleted, and nothing happens otherwise."""
        ...

    def relink(self, src_id: str, dst_ids: Sequence[str]) -> None:
        """In one atomic step, delete every `link` reference from the entity whose id is `src_id` and store one `link`
        reference from it to each id of `dst_ids`; its `explicit` references are untouched. A refused row (an id given
        twice, a `src_id` that is no entity while an id is to be stored) stores nothing, keeps the old rows and raises."""
        ...

    def mentioning(self, project_id: str, stem: str) -> tuple[str, ...]:
        """The ids of the entities of the project whose id is `project_id` whose text holds `stem` without regard to
        ASCII case (`Notes` is `notes`, `Ä` is not `ä`), `_`, `%` and `\\` read as themselves: each card whose
        description, each issue whose body and each entity with a comment whose body holds it; ascending, each once;
        `()` when there are none. Reads only."""
        ...

    def outgoing(self, entity_id: str) -> tuple[Reference, ...]:
        """The references the entity whose id is `entity_id` makes, every `explicit` one before every `link` one, then
        ascending by the target's id, each describing the target whichever project owns it, with `None` kind and title
        for an id that is no entity; `()` when there are none. Reads only."""
        ...

    def incoming(self, entity_id: str) -> tuple[Reference, ...]:
        """The references made to `entity_id` from any project, every `explicit` one before every `link` one, then
        ascending by the source's id, each describing the source; `()` when there are none. Reads only."""
        ...

    def outgoing_in(self, project_id: str) -> Mapping[str, tuple[Reference, ...]]:
        """Each entity of the project whose id is `project_id` that makes a reference, by id, with the references it
        makes exactly as `outgoing` answers them; an entity that makes none is no key, and a project whose entities make
        none answers `{}`. Reads only."""
        ...

    def incoming_in(self, project_id: str) -> Mapping[str, tuple[Reference, ...]]:
        """Each entity of the project whose id is `project_id` that a reference is made to, from any project, by id, with
        those references exactly as `incoming` answers them; an entity no reference is made to is no key, and a project
        none is made to answers `{}`. Reads only."""
        ...

    def explicit_from(self, project_id: str) -> tuple[StoredRef, ...]:
        """Every `explicit` reference whose source is an entity the project whose id is `project_id` owns, its target
        kept whichever project owns it or when it is no entity, ascending by source id, then by target id; a `link` one
        is never among them; `()` when there are none. Reads only."""
        ...
