from collections.abc import Mapping, Sequence
from dataclasses import replace
from pathlib import Path

from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.board.application.logic.block_cycle import closes_a_block_cycle
from unlit.modules.board.application.logic.blocker_entries import blocker_entries
from unlit.modules.board.application.logic.card_trees import card_trees
from unlit.modules.board.application.logic.deletion_order import deletion_order
from unlit.modules.board.application.logic.derived_status import child_index, resolve_status
from unlit.modules.board.application.logic.parent_cycle import closes_a_cycle
from unlit.modules.board.application.logic.ready_cards import ready_cards
from unlit.modules.board.application.logic.required_project import required_project
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.comment_repo import CommentRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.application.ports.ref_repo import RefRepo
from unlit.modules.board.application.services.document_service import DocumentService
from unlit.modules.board.application.services.issue_service import IssueService
from unlit.modules.board.application.services.link_service import LinkService
from unlit.modules.board.domain.errors import (
    BlockCycle,
    CardHasChildren,
    CardInOtherProject,
    CardNotFound,
    ParentCycle,
    UnfitBlocker,
    UnknownBlocker,
)
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Card, CardDetail, CardTree, Comment, DocumentDetail, IssueDetail, Owner, Reference
from unlit.modules.board.domain.status import StoredStatus

_BLOCKER_KINDS = ("card", "issue")


class CardService:
    def __init__(self, repo: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource, issues: IssueService,
                 comments: CommentRepo, documents: DocumentService, refs: RefRepo, links: LinkService) -> None:
        self._repo = repo
        self._current = current
        self._clock = clock
        self._ids = ids
        self._issues = issues
        self._comments = comments
        self._documents = documents
        self._refs = refs
        self._links = links

    def add(self, cwd: Path, title: str, description: str | None, parent_id: str | None,
            blocked_by: Sequence[str]) -> CardDetail:
        project = self._project(cwd)
        if parent_id is not None:
            self._check_in_project(project, parent_id)
        graph = self._repo.graph()
        for blocker_id in blocked_by:
            _check_blocker(blocker_id, graph)
        now = self._clock.now().isoformat()
        card = Card(
            id=str(self._ids.new()),
            title=title,
            description=description,
            status="todo",
            parent_id=parent_id,
            created_at=now,
            updated_at=now,
        )
        self._repo.add(project.id, card, blocked_by)
        if description:
            self._links.reindex(card.id)
        return self._detail(card, project, self._repo.graph())

    def show(self, cwd: Path, card_id: str) -> CardDetail | IssueDetail | DocumentDetail:
        self._project(cwd)
        owner = self._repo.owner(card_id)
        if owner is None:
            raise CardNotFound(card_id)
        document = next((detail for detail in self._documents.sync_all(owner) if detail.document.id == card_id), None)
        if document is not None:
            return replace(document, rendered=self._links.rendered(card_id, document.content, ()))
        card = self._repo.get(card_id)
        if card is None:
            return self._issues.show(cwd, card_id)
        detail = self._detail(card, owner, self._repo.graph())
        return replace(detail, rendered=self._links.rendered(card_id, card.description, detail.comments))

    def list_cards(self, cwd: Path, status: str | None, parent_id: str | None) -> tuple[CardDetail, ...]:
        project = self._project(cwd)
        cards = self._repo.in_project(project.id, status, parent_id)
        return self._details(cards, project, self._repo.graph())

    def update(self, cwd: Path, card_id: str, title: str | None, description: str | None, status: str | None,
               parent_id: str | None, clear_parent: bool) -> CardDetail:
        project = self._project(cwd)
        self._check_in_project(project, card_id)
        changes: dict[str, str | None] = {}
        if status is not None:
            changes["status"] = StoredStatus(status).value
        if clear_parent:
            changes["parent_id"] = None
        elif parent_id is not None:
            self._check_in_project(project, parent_id)
            if closes_a_cycle(card_id, parent_id, self._repo.parents(project.id)):
                raise ParentCycle(card_id, parent_id)
            changes["parent_id"] = parent_id
        if title is not None:
            changes["title"] = title
        if description is not None:
            changes["description"] = description
        if changes:
            self._repo.update(card_id, {**changes, "updated_at": self._clock.now().isoformat()})
        if description is not None:
            self._links.reindex(card_id)
        return self._stored_detail(card_id, project)

    def delete(self, cwd: Path, card_id: str, cascade: bool) -> tuple[str, ...]:
        project = self._project(cwd)
        if self._repo.get(card_id) is None:
            node = self._repo.graph().get(card_id)
            if node is not None and node.kind == "document":
                return self._documents.delete(cwd, card_id)
            return self._issues.delete(cwd, card_id)
        self._check_in_project(project, card_id)
        order = deletion_order(card_id, self._repo.in_project(project.id, None, None))
        if len(order) > 1 and not cascade:
            raise CardHasChildren(card_id)
        self._repo.delete(order)
        return order

    def block(self, cwd: Path, card_id: str, blocker_id: str) -> CardDetail:
        project = self._project(cwd)
        self._check_in_project(project, card_id)
        graph = self._repo.graph()
        _check_blocker(blocker_id, graph)
        if closes_a_block_cycle(card_id, blocker_id, graph):
            raise BlockCycle(card_id, blocker_id)
        self._repo.block(card_id, blocker_id)
        return self._stored_detail(card_id, project)

    def unblock(self, cwd: Path, card_id: str, blocker_id: str) -> CardDetail:
        project = self._project(cwd)
        self._check_in_project(project, card_id)
        self._repo.unblock(card_id, blocker_id)
        return self._stored_detail(card_id, project)

    def tree(self, cwd: Path, card_id: str | None) -> tuple[CardTree, ...]:
        project = self._project(cwd)
        if card_id is not None:
            self._check_in_project(project, card_id)
        return card_trees(card_id, self._repo.in_project(project.id, None, None), self._repo.graph())

    def next_cards(self, cwd: Path, limit: int | None, parent_id: str | None) -> tuple[CardDetail, ...]:
        project = self._project(cwd)
        if parent_id is not None:
            self._check_in_project(project, parent_id)
        graph = self._repo.graph()
        ready = ready_cards(parent_id, self._repo.in_project(project.id, None, None), graph)
        return self._details(ready if limit is None else ready[:limit], project, graph)

    def _project(self, cwd: Path) -> Owner:
        return required_project(str(cwd), self._current.at(cwd))

    def _check_in_project(self, project: Owner, card_id: str) -> None:
        if self._repo.get(card_id) is None:
            raise CardNotFound(card_id)
        owner = self._repo.owner(card_id)
        if owner is not None and owner.id != project.id:
            raise CardInOtherProject(card_id, owner)

    def _stored_detail(self, card_id: str, owner: Owner) -> CardDetail:
        card = self._repo.get(card_id)
        if card is None:
            raise CardNotFound(card_id)
        return self._detail(card, owner, self._repo.graph())

    def _detail(self, card: Card, owner: Owner, graph: Mapping[str, Node]) -> CardDetail:
        return _assembled(card, owner, graph, child_index(graph), self._repo.children(card.id), self._comments.on(card.id),
                          self._refs.outgoing(card.id), self._refs.incoming(card.id))

    def _details(self, cards: Sequence[Card], owner: Owner, graph: Mapping[str, Node]) -> tuple[CardDetail, ...]:
        index = child_index(graph)
        children = self._repo.children_in(owner.id)
        comments: dict[str, list[Comment]] = {}
        for comment in self._comments.in_project(owner.id):
            comments.setdefault(comment.entity_id, []).append(comment)
        refs, referenced_by = self._refs.outgoing_in(owner.id), self._refs.incoming_in(owner.id)
        return tuple(_assembled(card, owner, graph, index, children.get(card.id, ()), tuple(comments.get(card.id, ())),
                                refs.get(card.id, ()), referenced_by.get(card.id, ())) for card in cards)


def _assembled(card: Card, owner: Owner, graph: Mapping[str, Node], index: Mapping[str, list[str]], children: tuple[str, ...],
               comments: tuple[Comment, ...], refs: tuple[Reference, ...], referenced_by: tuple[Reference, ...]) -> CardDetail:
    return CardDetail(card=card, children=children, owner=owner, status=resolve_status(card.id, graph, index),
                      blockers=blocker_entries(card.id, graph, index), comments=comments, refs=refs, referenced_by=referenced_by)


def _check_blocker(blocker_id: str, graph: Mapping[str, Node]) -> None:
    node = graph.get(blocker_id)
    if node is None:
        raise UnknownBlocker(blocker_id)
    if node.kind not in _BLOCKER_KINDS:
        raise UnfitBlocker(blocker_id, node.kind)
