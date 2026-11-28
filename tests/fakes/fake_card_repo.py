from collections.abc import Iterable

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
