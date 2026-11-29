from collections.abc import Sequence
from pathlib import Path

from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.board.application.logic.required_project import required_project
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.application.ports.issue_repo import IssueRepo
from unlit.modules.board.domain.errors import CardNotFound
from unlit.modules.board.domain.published import Issue, IssueDetail, Owner
from unlit.modules.board.domain.status import IssueStatus


class IssueService:
    def __init__(self, issues: IssueRepo, cards: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource) -> None:
        self._issues = issues
        self._cards = cards
        self._current = current
        self._clock = clock
        self._ids = ids

    def open(self, cwd: Path, title: str, body: str | None, blocks: Sequence[str]) -> IssueDetail:
        project = self._project(cwd)
        card_ids = tuple(dict.fromkeys(blocks))
        for card_id in card_ids:
            if self._cards.get(card_id) is None:
                raise CardNotFound(card_id)
        now = self._clock.now().isoformat()
        issue = Issue(id=str(self._ids.new()), title=title, body=body, status="open", close_reason=None, created_at=now,
                      updated_at=now)
        self._issues.open(project.id, issue, card_ids)
        return self._detail(issue, project)

    def list_issues(self, cwd: Path, status: str | None) -> tuple[IssueDetail, ...]:
        project = self._project(cwd)
        if status is not None:
            IssueStatus(status)
        return tuple(self._detail(issue, project) for issue in self._issues.in_project(project.id, status))

    def _project(self, cwd: Path) -> Owner:
        return required_project(str(cwd), self._current.at(cwd))

    def _detail(self, issue: Issue, owner: Owner) -> IssueDetail:
        return IssueDetail(issue=issue, owner=owner, blocks=self._issues.blocks(issue.id))
