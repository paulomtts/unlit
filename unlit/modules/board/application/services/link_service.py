from collections.abc import Iterable, Mapping, Sequence

from unlit.modules.board.application.logic.document_content import decoded
from unlit.modules.board.application.logic.links import entity_target, parse_links, render_links, stem_of
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.comment_repo import CommentRepo
from unlit.modules.board.application.ports.document_backups import DocumentBackups
from unlit.modules.board.application.ports.document_repo import DocumentRepo
from unlit.modules.board.application.ports.issue_repo import IssueRepo
from unlit.modules.board.application.ports.ref_repo import RefRepo
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Comment, Owner, Rendered


class LinkService:
    def __init__(self, cards: CardRepo, issues: IssueRepo, comments: CommentRepo, documents: DocumentRepo,
                 backups: DocumentBackups, refs: RefRepo) -> None:
        self._cards = cards
        self._issues = issues
        self._comments = comments
        self._documents = documents
        self._backups = backups
        self._refs = refs

    def reindex(self, entity_id: str) -> None:
        """Rebuild the `link` references of the entity whose id is `entity_id` from its own text (a card's description,
        an issue's body, a document's backup) and the body of each of its comments, in one atomic step: one per
        distinct entity they link to, an id naming an entity of any project and a stem a document of the project owning
        the entity, the entity itself and every link resolving to nothing left out; its `explicit` references are
        untouched."""
        self._relink(entity_id, self._cards.graph())

    def reindex_all(self, entity_ids: Iterable[str]) -> Mapping[str, Node]:
        """Reindex, in the order given, each entity whose id is in `entity_ids` exactly as `reindex` does, against one
        load of the store's graph taken when the call starts, and answer that load. Reindexing stores only references,
        so the load holds every entity id the store holds when the call ends."""
        graph = self._cards.graph()
        for entity_id in entity_ids:
            self._relink(entity_id, graph)
        return graph

    def _relink(self, entity_id: str, graph: Mapping[str, Node]) -> None:
        owner = self._cards.owner(entity_id)
        texts = (self._own_text(entity_id), *(comment.body for comment in self._comments.on(entity_id)))
        targets = {self._resolved(token.target, owner, graph) for text in texts for token in parse_links(text)}
        self._refs.relink(entity_id, tuple(sorted(target for target in targets if target is not None and target != entity_id)))

    def reindex_mentions(self, project_id: str, stem: str) -> None:
        """Reindex, each once and in ascending id order, the entities of the project whose id is `project_id` whose text
        mentions `stem`: a card's description, an issue's body or a comment's body holding it without regard to ASCII
        case, or a document's backup holding it once both are lower-cased; any other entity, of that project or another,
        keeps its references as they are."""
        needle = stem.lower()
        documents = (document.id for document in self._documents.in_project(project_id)
                     if needle in self._document_text(document.id).lower())
        for entity_id in sorted({*self._refs.mentioning(project_id, stem), *documents}):
            self.reindex(entity_id)

    def rendered(self, entity_id: str, text: str | None, comments: Sequence[Comment]) -> Rendered:
        """`text` and the body of each of `comments` with their links rendered against the project owning the entity
        whose id is `entity_id`: an id names an entity of any project and a stem a document of that project, each read
        by its title; a link to nothing is marked unresolved."""
        owner, graph = self._cards.owner(entity_id), self._cards.graph()
        bodies = (text, *(comment.body for comment in comments))
        resolved = {token.target: self._resolved(token.target, owner, graph) for body in bodies for token in parse_links(body)}
        titles = {target: graph[found].title for target, found in resolved.items() if found is not None}
        return Rendered(render_links(text, titles), tuple(render_links(comment.body, titles) for comment in comments))

    def _own_text(self, entity_id: str) -> str | None:
        card = self._cards.get(entity_id)
        if card is not None:
            return card.description
        issue = self._issues.get(entity_id)
        if issue is not None:
            return issue.body
        return self._document_text(entity_id)

    def _document_text(self, document_id: str) -> str:
        backup = self._backups.read(document_id)
        return "" if backup is None else decoded(backup)

    def _resolved(self, target: str, owner: Owner | None, graph: Mapping[str, Node]) -> str | None:
        entity_id = entity_target(target)
        if entity_id is not None:
            return entity_id if entity_id in graph else None
        document = None if owner is None else self._documents.named(owner.id, stem_of(target))
        return None if document is None else document.id
