from collections.abc import Sequence
from pathlib import Path

from unlit.modules.board.application.logic.owned_node import owned_node
from unlit.modules.board.application.logic.required_project import required_project
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.application.ports.tag_repo import TagRepo
from unlit.modules.board.domain.errors import NotTaggable
from unlit.modules.board.domain.published import Owner, TagCount
from unlit.modules.board.domain.tag import Tag

_TAGGABLE = ("document",)


class TagService:
    def __init__(self, tags: TagRepo, cards: CardRepo, current: CurrentProject) -> None:
        self._tags = tags
        self._cards = cards
        self._current = current

    def add(self, cwd: Path, entity_id: str, tags: Sequence[str]) -> tuple[str, ...]:
        self._tags.add(entity_id, self._taggable(cwd, entity_id, tags))
        return self._tags.on(entity_id)

    def remove(self, cwd: Path, entity_id: str, tags: Sequence[str]) -> tuple[str, ...]:
        self._tags.remove(entity_id, self._taggable(cwd, entity_id, tags))
        return self._tags.on(entity_id)

    def on(self, cwd: Path, entity_id: str) -> tuple[str, ...]:
        owned_node(entity_id, self._project(cwd), self._cards.graph())
        return self._tags.on(entity_id)

    def counts(self, cwd: Path) -> tuple[TagCount, ...]:
        return self._tags.counts(self._project(cwd).id)

    def _project(self, cwd: Path) -> Owner:
        return required_project(str(cwd), self._current.at(cwd))

    def _taggable(self, cwd: Path, entity_id: str, tags: Sequence[str]) -> tuple[str, ...]:
        node = owned_node(entity_id, self._project(cwd), self._cards.graph())
        if node.kind not in _TAGGABLE:
            raise NotTaggable(node.kind)
        return tuple(Tag(tag).value for tag in tags)
