from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import replace

from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Card, Owner


class FakeCardRepo:
    def __init__(
        self,
        owners: Iterable[Owner] = (),
        cards: Iterable[tuple[str, Card]] = (),
        edges: Iterable[tuple[str, str]] = (),
        others: Iterable[tuple[str, str, str, str, str | None]] = (),
    ) -> None:
        self._owners = {owner.id: owner for owner in owners}
        self._cards: dict[str, tuple[str, Card]] = {}
        self._edges = list(edges)
        self._others = {entity_id: (project_id, kind, title, status) for project_id, entity_id, kind, title, status in others}
        self.refs: set[tuple[str, str, str]] = set()
        for project_id, card in cards:
            self.add(project_id, card)

    def add(self, project_id: str, card: Card, blocked_by: Sequence[str] = ()) -> None:
        edges = [(card.id, blocker_id) for blocker_id in blocked_by]
        if len(set(edges)) < len(edges):
            raise ValueError(f"a blocker is given twice for card {card.id}")
        self._cards[card.id] = (project_id, card)
        self._edges.extend(edges)

    def get(self, card_id: str) -> Card | None:
        stored = self._cards.get(card_id)
        return None if stored is None else stored[1]

    def owner(self, entity_id: str) -> Owner | None:
        if entity_id in self._cards:
            return self._owners.get(self._cards[entity_id][0])
        if entity_id in self._others:
            return self._owners.get(self._others[entity_id][0])
        return None

    def children(self, card_id: str) -> tuple[str, ...]:
        stored = sorted((card for _, card in self._cards.values()), key=lambda card: (card.created_at, card.id))
        return tuple(card.id for card in stored if card.parent_id == card_id)

    def children_in(self, project_id: str) -> Mapping[str, tuple[str, ...]]:
        stored = sorted((card for owner_id, card in self._cards.values() if owner_id == project_id and card.parent_id is not None),
                        key=lambda card: (card.created_at, card.id))
        grouped: dict[str, list[str]] = {}
        for card in stored:
            grouped.setdefault(card.parent_id, []).append(card.id)
        return {parent_id: tuple(child_ids) for parent_id, child_ids in grouped.items()}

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
            if self._cards.pop(card_id, None) is not None:
                self._edges = [edge for edge in self._edges if card_id not in edge]
                self.refs = {row for row in self.refs if card_id not in row[:2]}

    def graph(self) -> Mapping[str, Node]:
        others = {entity_id: Node(kind=kind, title=title, owner=self._owners[project_id], status=status)
                  for entity_id, (project_id, kind, title, status) in self._others.items()}
        cards = {card.id: Node(kind="card", title=card.title, owner=self._owners[project_id], status=card.status,
                               parent_id=card.parent_id, blocked_by=self._blockers_of(card.id))
                 for project_id, card in self._cards.values()}
        return {**others, **cards}

    def block(self, card_id: str, blocker_id: str) -> None:
        if (card_id, blocker_id) in self._edges:
            raise ValueError(f"card {card_id} is already blocked by {blocker_id}")
        self._edges.append((card_id, blocker_id))

    def unblock(self, card_id: str, blocker_id: str) -> None:
        self._edges = [edge for edge in self._edges if edge != (card_id, blocker_id)]

    def hold(self, project_id: str, entity_id: str, kind: str, title: str, status: str | None) -> None:
        self._others[entity_id] = (project_id, kind, title, status)

    def drop(self, entity_id: str) -> None:
        self._others.pop(entity_id, None)
        self._edges = [edge for edge in self._edges if entity_id not in edge]
        self.refs = {row for row in self.refs if entity_id not in row[:2]}

    def wipe(self, entity_ids: Collection[str]) -> None:
        """Remove the cards and held entities of `entity_ids` with their own blocker edges and references, as the store's
        cascades do: edges and references of other entities that point at them stay."""
        self._cards = {card_id: held for card_id, held in self._cards.items() if card_id not in entity_ids}
        self._others = {entity_id: held for entity_id, held in self._others.items() if entity_id not in entity_ids}
        self._edges = [edge for edge in self._edges if edge[0] not in entity_ids]
        self.refs = {row for row in self.refs if row[0] not in entity_ids}

    def own(self, owner: Owner) -> None:
        self._owners[owner.id] = owner

    def _blockers_of(self, card_id: str) -> tuple[str, ...]:
        return tuple(sorted(blocker_id for blocked_id, blocker_id in self._edges if blocked_id == card_id))
