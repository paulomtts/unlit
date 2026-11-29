from collections.abc import Iterable, Mapping, Sequence
from dataclasses import replace

from tests.fakes.fake_card_repo import FakeCardRepo
from unlit.modules.board.domain.published import BlockedCard, Issue


class FakeIssueRepo:
    def __init__(self, cards: FakeCardRepo, issues: Iterable[tuple[str, Issue]] = ()) -> None:
        self._cards = cards
        self._issues: dict[str, tuple[str, Issue]] = {}
        for project_id, issue in issues:
            self.open(project_id, issue)

    def open(self, project_id: str, issue: Issue, blocks: Sequence[str] = (), refs: Sequence[str] = ()) -> None:
        if len(set(blocks)) < len(blocks):
            raise ValueError(f"a card is given twice for issue {issue.id}")
        if len(set(refs)) < len(refs):
            raise ValueError(f"a reference is given twice for issue {issue.id}")
        self._issues[issue.id] = (project_id, issue)
        self._cards.hold(project_id, issue.id, "issue", issue.title, issue.status)
        self._cards.refs |= {(issue.id, ref_id, "explicit") for ref_id in refs}
        for card_id in blocks:
            self._cards.block(card_id, issue.id)

    def get(self, issue_id: str) -> Issue | None:
        stored = self._issues.get(issue_id)
        return None if stored is None else stored[1]

    def in_project(self, project_id: str, status: str | None) -> tuple[Issue, ...]:
        mine = sorted((issue for owner_id, issue in self._issues.values() if owner_id == project_id), key=lambda issue: issue.created_at)
        return tuple(issue for issue in mine if status is None or issue.status == status)

    def update(self, issue_id: str, changes: Mapping[str, str | None]) -> None:
        project_id, issue = self._issues[issue_id]
        changed = replace(issue, **changes)
        self._issues[issue_id] = (project_id, changed)
        self._cards.hold(project_id, issue_id, "issue", changed.title, changed.status)

    def blocks(self, issue_id: str) -> tuple[BlockedCard, ...]:
        return tuple(BlockedCard(id=entity_id, title=node.title) for entity_id, node in sorted(self._cards.graph().items())
                     if node.kind == "card" and issue_id in node.blocked_by)

    def delete(self, issue_id: str) -> None:
        if self._issues.pop(issue_id, None) is not None:
            self._cards.drop(issue_id)

    def wipe(self, project_id: str) -> None:
        """Forget every issue of `project_id` here only; the card repo's view of them is the caller's to clear."""
        self._issues = {issue_id: held for issue_id, held in self._issues.items() if held[0] != project_id}
