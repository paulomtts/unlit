from collections.abc import Iterable

from tests.fakes.fake_card_repo import FakeCardRepo
from unlit.modules.board.domain.published import Comment


class FakeCommentRepo:
    def __init__(self, cards: FakeCardRepo, comments: Iterable[Comment] = ()) -> None:
        self._cards = cards
        self._comments: list[Comment] = list(comments)

    @property
    def stored(self) -> tuple[Comment, ...]:
        """Every comment held, in the order stored."""
        return tuple(self._comments)

    def add(self, comment: Comment) -> None:
        self._comments.append(comment)

    def on(self, entity_id: str) -> tuple[Comment, ...]:
        return tuple(sorted((comment for comment in self._comments if comment.entity_id == entity_id),
                            key=lambda comment: comment.created_at))

    def in_project(self, project_id: str) -> tuple[Comment, ...]:
        return tuple(sorted((comment for comment in self._comments if self._owned_by(comment.entity_id, project_id)),
                            key=lambda comment: comment.created_at))

    def get(self, comment_id: str) -> Comment | None:
        return next((comment for comment in self._comments if comment.id == comment_id), None)

    def delete(self, comment_id: str) -> None:
        self._comments = [comment for comment in self._comments if comment.id != comment_id]

    def _owned_by(self, entity_id: str, project_id: str) -> bool:
        owner = self._cards.owner(entity_id)
        return owner is not None and owner.id == project_id
