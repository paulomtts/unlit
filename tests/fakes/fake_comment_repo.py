from collections.abc import Iterable

from unlit.modules.board.domain.published import Comment


class FakeCommentRepo:
    def __init__(self, comments: Iterable[Comment] = ()) -> None:
        self._comments: list[Comment] = list(comments)

    def add(self, comment: Comment) -> None:
        self._comments.append(comment)

    def on(self, entity_id: str) -> tuple[Comment, ...]:
        return tuple(sorted((comment for comment in self._comments if comment.entity_id == entity_id),
                            key=lambda comment: comment.created_at))
