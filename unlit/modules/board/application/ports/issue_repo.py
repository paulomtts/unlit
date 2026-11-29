from collections.abc import Mapping, Sequence
from typing import Protocol

from unlit.modules.board.domain.published import BlockedCard, Issue


class IssueRepo(Protocol):
    def open(self, project_id: str, issue: Issue, blocks: Sequence[str] = (), refs: Sequence[str] = ()) -> None:
        """Store `issue` as an entity of the project whose id is `project_id`, with an `explicit` reference from it to
        each id of `refs`, of any project or of none, and an edge saying each card of `blocks` is blocked by it, all in
        one atomic step: the entity, the issue, every reference and every edge, or nothing, a refused row (an id given
        twice, a blocked id that is no entity) raising."""
        ...

    def get(self, issue_id: str) -> Issue | None:
        """The issue whose id is exactly `issue_id`, of any project; `None` when there is none, the id of a card or a
        document included. Reads only."""
        ...

    def in_project(self, project_id: str, status: str | None) -> tuple[Issue, ...]:
        """The issues of the project whose id is `project_id`, oldest `created_at` first, then in the order they were
        stored; a `status` that is not `None` keeps only the issues whose stored status equals it exactly. Reads only."""
        ...

    def update(self, issue_id: str, changes: Mapping[str, str | None]) -> None:
        """Write exactly the columns `changes` names, with its values, to the issue whose id is `issue_id`, in one
        statement; its keys are among `title`, `body`, `status`, `close_reason` and `updated_at`, a `None` value writing
        no value. A refused write changes nothing and raises."""
        ...

    def blocks(self, issue_id: str) -> tuple[BlockedCard, ...]:
        """The cards, of any project, that the issue whose id is `issue_id` blocks, ascending by card id; `()` when
        there are none. Reads only."""
        ...

    def delete(self, issue_id: str) -> None:
        """Delete the issue whose id is `issue_id`, with every `blocked_by` and `refs` row pointing at it from any
        project and every row of its own, all in one atomic step: every one of them, or none, the refusal raising. An id
        that is not an issue deletes nothing."""
        ...
