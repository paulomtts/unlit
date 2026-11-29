from typing import Protocol

from unlit.modules.board.domain.published import Comment


class CommentRepo(Protocol):
    def add(self, comment: Comment) -> None:
        """Store `comment`, in one atomic step; an `entity_id` that is no entity is refused: nothing is stored and it
        raises."""
        ...

    def on(self, entity_id: str) -> tuple[Comment, ...]:
        """The comments of the entity whose id is exactly `entity_id`, `created_at` ascending, then in the order they
        were stored; `()` when there are none or the id is unknown. Reads only."""
        ...
