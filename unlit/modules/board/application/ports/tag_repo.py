from collections.abc import Sequence
from typing import Protocol

from unlit.modules.board.domain.published import EntityTag, TagCount


class TagRepo(Protocol):
    def on(self, entity_id: str) -> tuple[str, ...]:
        """The tags of the entity whose id is exactly `entity_id`, ascending; `()` when it has none or the id is unknown.
        Reads only."""
        ...

    def add(self, entity_id: str, tags: Sequence[str]) -> None:
        """Store each tag of `tags` for the entity whose id is `entity_id`, all in one atomic step; a pair already stored,
        or given twice, is stored once. An `entity_id` that is no entity, or any refused row, stores none of them and
        raises."""
        ...

    def remove(self, entity_id: str, tags: Sequence[str]) -> None:
        """Delete each tag of `tags` from the entity whose id is `entity_id`, all in one atomic step; a tag it does not
        hold is skipped. A refused row deletes none of them and raises."""
        ...

    def counts(self, project_id: str) -> tuple[TagCount, ...]:
        """For each tag held by at least one entity the project whose id is `project_id` owns, how many of its entities
        hold it, ascending by tag; another project's entities never count; `()` when there are none. Reads only."""
        ...

    def in_project(self, project_id: str) -> tuple[EntityTag, ...]:
        """Every stored tag of an entity the project whose id is `project_id` owns, ascending by entity id, then by tag;
        `()` when there are none or the id is unknown. Reads only."""
        ...
