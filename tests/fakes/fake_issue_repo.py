from collections.abc import Iterable, Sequence

from tests.fakes.fake_card_repo import FakeCardRepo
from unlit.modules.board.domain.published import BlockedCard, Issue


class FakeIssueRepo:
    def __init__(self, cards: FakeCardRepo, issues: Iterable[tuple[str, Issue]] = ()) -> None:
        self._cards = cards
        self._issues: dict[str, tuple[str, Issue]] = {}
        for project_id, issue in issues:
            self.open(project_id, issue)

    def open(self, project_id: str, issue: Issue, blocks: Sequence[str] = ()) -> None:
        if len(set(blocks)) < len(blocks):
            raise ValueError(f"a card is given twice for issue {issue.id}")
        self._issues[issue.id] = (project_id, issue)
        self._cards.hold(project_id, issue.id, "issue", issue.title, issue.status)
        for card_id in blocks:
            self._cards.block(card_id, issue.id)

    def blocks(self, issue_id: str) -> tuple[BlockedCard, ...]:
        return tuple(BlockedCard(id=entity_id, title=node.title) for entity_id, node in sorted(self._cards.graph().items())
                     if node.kind == "card" and issue_id in node.blocked_by)
