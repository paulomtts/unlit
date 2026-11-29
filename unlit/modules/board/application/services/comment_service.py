from pathlib import Path

from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.board.application.logic.owned_node import owned_node
from unlit.modules.board.application.logic.required_project import required_project
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.comment_repo import CommentRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.application.services.link_service import LinkService
from unlit.modules.board.domain.errors import CommentInOtherProject, CommentNotFound, EmptyComment, NoAuthor, NotCommentable
from unlit.modules.board.domain.published import Comment, Owner

_COMMENTABLE = ("card", "issue")


class CommentService:
    def __init__(self, comments: CommentRepo, cards: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource,
                 author: str | None, links: LinkService) -> None:
        self._comments = comments
        self._cards = cards
        self._current = current
        self._clock = clock
        self._ids = ids
        self._author = author
        self._links = links

    def add(self, cwd: Path, entity_id: str, body: str, author: str | None) -> Comment:
        project = self._project(cwd)
        name = author or self._author
        if not name:
            raise NoAuthor()
        node = owned_node(entity_id, project, self._cards.graph())
        if node.kind not in _COMMENTABLE:
            raise NotCommentable(node.kind)
        if not body.strip():
            raise EmptyComment()
        comment = Comment(id=str(self._ids.new()), entity_id=entity_id, author=name, body=body,
                          created_at=self._clock.now().isoformat())
        self._comments.add(comment)
        self._links.reindex(entity_id)
        return comment

    def list_comments(self, cwd: Path, entity_id: str) -> tuple[tuple[Comment, ...], tuple[str, ...]]:
        owned_node(entity_id, self._project(cwd), self._cards.graph())
        comments = self._comments.on(entity_id)
        return comments, self._links.rendered(entity_id, None, comments).comments

    def delete(self, cwd: Path, comment_id: str) -> Comment:
        project = self._project(cwd)
        comment = self._comments.get(comment_id)
        if comment is None:
            raise CommentNotFound(comment_id)
        owner = self._cards.owner(comment.entity_id)
        if owner is not None and owner.id != project.id:
            raise CommentInOtherProject(comment_id, owner)
        self._comments.delete(comment_id)
        self._links.reindex(comment.entity_id)
        return comment

    def _project(self, cwd: Path) -> Owner:
        return required_project(str(cwd), self._current.at(cwd))
