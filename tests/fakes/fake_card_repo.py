from collections.abc import Iterable, Mapping, Sequence
from dataclasses import replace

from unlit.modules.board.domain.published import Card, Owner


class FakeCardRepo:
    def __init__(self, owners: Iterable[Owner] = (), cards: Iterable[tuple[str, Card]] = ()) -> None:
        self._owners = {owner.id: owner for owner in owners}
        self._cards: dict[str, tuple[str, Card]] = {}
        for project_id, card in cards:
            self.add(project_id, card)

    def add(self, project_id: str, card: Card) -> None:
        self._cards[card.id] = (project_id, card)

    def get(self, card_id: str) -> Card | None:
        stored = self._cards.get(card_id)
        return None if stored is None else stored[1]

    def owner(self, entity_id: str) -> Owner | None:
        stored = self._cards.get(entity_id)
        return None if stored is None else self._owners.get(stored[0])

    def children(self, card_id: str) -> tuple[str, ...]:
        stored = sorted((card for _, card in self._cards.values()), key=lambda card: card.created_at)
        return tuple(card.id for card in stored if card.parent_id == card_id)

    def in_project(self, project_id: str, status: str | None, parent_id: str | None) -> tuple[Card, ...]:
        mine = sorted((card for owner_id, card in self._cards.values() if owner_id == project_id), key=lambda card: card.created_at)
        return tuple(card for card in mine
                     if (status is None or card.status == status) and (parent_id is None or card.parent_id == parent_id))

    def parents(self, project_id: str) -> Mapping[str, str | None]:
        return {card.id: card.parent_id for owner_id, card in self._cards.values() if owner_id == project_id}

    def update(self, card_id: str, changes: Mapping[str, str | None]) -> None:
        project_id, card = self._cards[card_id]
        self._cards[card_id] = (project_id, replace(card, **changes))

    def delete(self, card_ids: Sequence[str]) -> None:
        for card_id in card_ids:
            self._cards.pop(card_id, None)
