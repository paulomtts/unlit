from collections.abc import Iterable, Mapping, Sequence

from tests.fakes.fake_card_repo import FakeCardRepo
from tests.fakes.fake_comment_repo import FakeCommentRepo
from tests.fakes.fake_issue_repo import FakeIssueRepo
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Reference, StoredRef


class FakeRefRepo:
    def __init__(self, cards: FakeCardRepo, issues: FakeIssueRepo, comments: FakeCommentRepo,
                 refs: Iterable[tuple[str, str, str]] = ()) -> None:
        self._cards = cards
        self._issues = issues
        self._comments = comments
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

    def mentioning(self, project_id: str, stem: str) -> tuple[str, ...]:
        needle = _folded(stem)
        cards = {card.id for card in self._cards.in_project(project_id, None, None) if needle in _folded(card.description or "")}
        issues = {issue.id for issue in self._issues.in_project(project_id, None) if needle in _folded(issue.body or "")}
        parents = {comment.entity_id for comment in self._comments.stored
                   if needle in _folded(comment.body) and self._owned_by(comment.entity_id, project_id)}
        return tuple(sorted(cards | issues | parents))

    def outgoing(self, entity_id: str) -> tuple[Reference, ...]:
        ends = sorted((origin, dst_id) for src_id, dst_id, origin in self._cards.refs if src_id == entity_id)
        graph = self._cards.graph()
        return tuple(_reference(graph, other_id, origin) for origin, other_id in ends)

    def incoming(self, entity_id: str) -> tuple[Reference, ...]:
        ends = sorted((origin, src_id) for src_id, dst_id, origin in self._cards.refs if dst_id == entity_id)
        graph = self._cards.graph()
        return tuple(_reference(graph, other_id, origin) for origin, other_id in ends)

    def outgoing_in(self, project_id: str) -> Mapping[str, tuple[Reference, ...]]:
        return self._grouped(project_id, 0)

    def incoming_in(self, project_id: str) -> Mapping[str, tuple[Reference, ...]]:
        return self._grouped(project_id, 1)

    def explicit_from(self, project_id: str) -> tuple[StoredRef, ...]:
        return tuple(StoredRef(src_id, dst_id, origin) for src_id, dst_id, origin in sorted(self._cards.refs)
                     if origin == "explicit" and self._owned_by(src_id, project_id))

    def _owned_by(self, entity_id: str, project_id: str) -> bool:
        owner = self._cards.owner(entity_id)
        return owner is not None and owner.id == project_id

    def _grouped(self, project_id: str, listed: int) -> Mapping[str, tuple[Reference, ...]]:
        other = 1 - listed
        graph = self._cards.graph()
        grouped: dict[str, list[Reference]] = {}
        for row in sorted(self._cards.refs, key=lambda row: (row[listed], row[2], row[other])):
            if self._owned_by(row[listed], project_id):
                grouped.setdefault(row[listed], []).append(_reference(graph, row[other], row[2]))
        return {entity_id: tuple(references) for entity_id, references in grouped.items()}


def _reference(graph: Mapping[str, Node], entity_id: str, origin: str) -> Reference:
    node = graph.get(entity_id)
    return Reference(entity_id, None, None, origin) if node is None else Reference(entity_id, node.kind, node.title, origin)


def _folded(text: str) -> str:
    return "".join(chr(ord(letter) + 32) if "A" <= letter <= "Z" else letter for letter in text)
