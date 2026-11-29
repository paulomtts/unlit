from collections.abc import Iterable, Mapping, Sequence

from tests.fakes.fake_card_repo import FakeCardRepo
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Reference


class FakeRefRepo:
    def __init__(self, cards: FakeCardRepo, refs: Iterable[tuple[str, str, str]] = ()) -> None:
        self._cards = cards
        cards.refs |= set(refs)

    @property
    def stored(self) -> set[tuple[str, str, str]]:
        """Every `(src_id, dst_id, origin)` row held, as the `refs` table holds them."""
        return self._cards.refs

    def add(self, src_id: str, dst_id: str) -> None:
        self._cards.refs.add((src_id, dst_id, "explicit"))

    def remove(self, src_id: str, dst_id: str) -> None:
        self._cards.refs.discard((src_id, dst_id, "explicit"))

    def relink(self, src_id: str, dst_ids: Sequence[str]) -> None:
        if len(set(dst_ids)) < len(dst_ids):
            raise ValueError(f"a link target is given twice for {src_id}")
        kept = {row for row in self._cards.refs if row[0] != src_id or row[2] != "link"}
        self._cards.refs = kept | {(src_id, dst_id, "link") for dst_id in dst_ids}

    def outgoing(self, entity_id: str) -> tuple[Reference, ...]:
        ends = sorted((origin, dst_id) for src_id, dst_id, origin in self._cards.refs if src_id == entity_id)
        graph = self._cards.graph()
        return tuple(_reference(graph, other_id, origin) for origin, other_id in ends)

    def incoming(self, entity_id: str) -> tuple[Reference, ...]:
        ends = sorted((origin, src_id) for src_id, dst_id, origin in self._cards.refs if dst_id == entity_id)
        graph = self._cards.graph()
        return tuple(_reference(graph, other_id, origin) for origin, other_id in ends)


def _reference(graph: Mapping[str, Node], entity_id: str, origin: str) -> Reference:
    node = graph.get(entity_id)
    return Reference(entity_id, None, None, origin) if node is None else Reference(entity_id, node.kind, node.title, origin)
