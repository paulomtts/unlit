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

    def get(self, comment_id: str) -> Comment | None:
        """The comment whose id is exactly `comment_id`; `None` when there is none, the id of a card, an issue or a
        document included. Reads only."""
        ...

    def delete(self, comment_id: str) -> None:
        """Delete the comment whose id is `comment_id`, in one statement; nothing when there is none."""
        ...

    def in_project(self, project_id: str) -> tuple[Comment, ...]:
        """The comments on every entity the project whose id is `project_id` owns, `created_at` ascending, then in the
        order they were stored; `()` when there are none or the id is unknown. Reads only."""
        ...
