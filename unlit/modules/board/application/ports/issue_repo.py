from collections.abc import Sequence
from typing import Protocol

from unlit.modules.board.domain.published import BlockedCard, Issue


class IssueRepo(Protocol):
    def open(self, project_id: str, issue: Issue, blocks: Sequence[str] = ()) -> None:
        """Store `issue` as an entity of the project whose id is `project_id`, with an edge saying each card of `blocks`
        is blocked by it, all in one atomic step: the entity, the issue and every edge, or nothing, a refused edge (a
        card given twice, an id that is no entity) raising."""
        ...

    def in_project(self, project_id: str, status: str | None) -> tuple[Issue, ...]:
        """The issues of the project whose id is `project_id`, oldest `created_at` first, then in the order they were
        stored; a `status` that is not `None` keeps only the issues whose stored status equals it exactly. Reads only."""
        ...

    def blocks(self, issue_id: str) -> tuple[BlockedCard, ...]:
        """The cards, of any project, that the issue whose id is `issue_id` blocks, ascending by card id; `()` when
        there are none. Reads only."""
        ...
