from pathlib import Path

from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.board.application.logic.required_project import required_project
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.comment_repo import CommentRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.domain.errors import (
    CommentInOtherProject,
    CommentNotFound,
    EmptyComment,
    EntityInOtherProject,
    EntityNotFound,
    NoAuthor,
    NotCommentable,
)
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Comment, Owner

_COMMENTABLE = ("card", "issue")


class CommentService:
    def __init__(self, comments: CommentRepo, cards: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource,
                 author: str | None) -> None:
        self._comments = comments
        self._cards = cards
        self._current = current
        self._clock = clock
        self._ids = ids
        self._author = author

    def add(self, cwd: Path, entity_id: str, body: str, author: str | None) -> Comment:
        project = self._project(cwd)
        name = author or self._author
        if not name:
            raise NoAuthor()
        node = self._owned(project, entity_id)
        if node.kind not in _COMMENTABLE:
            raise NotCommentable(node.kind)
        if not body.strip():
            raise EmptyComment()
        comment = Comment(id=str(self._ids.new()), entity_id=entity_id, author=name, body=body,
                          created_at=self._clock.now().isoformat())
        self._comments.add(comment)
        return comment

    def list_comments(self, cwd: Path, entity_id: str) -> tuple[Comment, ...]:
        self._owned(self._project(cwd), entity_id)
        return self._comments.on(entity_id)

    def delete(self, cwd: Path, comment_id: str) -> Comment:
        project = self._project(cwd)
        comment = self._comments.get(comment_id)
        if comment is None:
            raise CommentNotFound(comment_id)
        owner = self._cards.owner(comment.entity_id)
        if owner is not None and owner.id != project.id:
            raise CommentInOtherProject(comment_id, owner)
        self._comments.delete(comment_id)
        return comment

    def _project(self, cwd: Path) -> Owner:
        return required_project(str(cwd), self._current.at(cwd))

    def _owned(self, project: Owner, entity_id: str) -> Node:
        node = self._cards.graph().get(entity_id)
        if node is None:
            raise EntityNotFound(entity_id)
        if node.owner.id != project.id:
            raise EntityInOtherProject(entity_id, node.kind, node.owner)
        return node
