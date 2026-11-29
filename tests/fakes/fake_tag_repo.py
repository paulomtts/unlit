from collections import Counter
from collections.abc import Iterable, Sequence

from tests.fakes.fake_card_repo import FakeCardRepo
from unlit.modules.board.domain.published import EntityTag, TagCount


class FakeTagRepo:
    def __init__(self, cards: FakeCardRepo, tags: Iterable[tuple[str, str]] = ()) -> None:
        self._cards = cards
        self.stored: set[tuple[str, str]] = set(tags)

    def on(self, entity_id: str) -> tuple[str, ...]:
        return tuple(sorted(tag for holder_id, tag in self.stored if holder_id == entity_id))

    def add(self, entity_id: str, tags: Sequence[str]) -> None:
        self.stored |= {(entity_id, tag) for tag in tags}

    def remove(self, entity_id: str, tags: Sequence[str]) -> None:
        self.stored -= {(entity_id, tag) for tag in tags}

    def counts(self, project_id: str) -> tuple[TagCount, ...]:
        held = Counter(tag for holder_id, tag in self.stored if self._owned_by(holder_id, project_id))
        return tuple(TagCount(tag, count) for tag, count in sorted(held.items()))

    def in_project(self, project_id: str) -> tuple[EntityTag, ...]:
        return tuple(EntityTag(entity_id, tag) for entity_id, tag in sorted(self.stored) if self._owned_by(entity_id, project_id))

    def _owned_by(self, entity_id: str, project_id: str) -> bool:
        owner = self._cards.owner(entity_id)
        return owner is not None and owner.id == project_id
