from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.board.application.logic.required_project import required_project
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.comment_repo import CommentRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.application.ports.issue_repo import IssueRepo
from unlit.modules.board.application.ports.ref_repo import RefRepo
from unlit.modules.board.application.services.link_service import LinkService
from unlit.modules.board.contract import IssueDetail
from unlit.modules.board.domain.errors import CardNotFound, EntityNotFound, IssueInOtherProject, IssueNotFound
from unlit.modules.board.domain.published import Issue, Owner
from unlit.modules.board.domain.status import CloseReason, IssueStatus


class IssueService:
    def __init__(self, issues: IssueRepo, cards: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource,
                 comments: CommentRepo, refs: RefRepo, links: LinkService) -> None:
        self._issues = issues
        self._cards = cards
        self._current = current
        self._clock = clock
        self._ids = ids
        self._comments = comments
        self._refs = refs
        self._links = links

    def open(self, cwd: Path, title: str, body: str | None, blocks: Sequence[str], refs: Sequence[str] = ()) -> IssueDetail:
        project = self._project(cwd)
        ref_ids = tuple(dict.fromkeys(refs))
        graph = self._cards.graph()
        for ref_id in ref_ids:
            if ref_id not in graph:
                raise EntityNotFound(ref_id)
        card_ids = tuple(dict.fromkeys(blocks))
        for card_id in card_ids:
            if self._cards.get(card_id) is None:
                raise CardNotFound(card_id)
        now = self._clock.now().isoformat()
        issue = Issue(id=str(self._ids.new()), title=title, body=body, status="open", close_reason=None, created_at=now,
                      updated_at=now)
        self._issues.open(project.id, issue, card_ids, ref_ids)
        if body:
            self._links.reindex(issue.id)
        return self._detail(issue, project)

    def list_issues(self, cwd: Path, status: str | None) -> tuple[IssueDetail, ...]:
        project = self._project(cwd)
        if status is not None:
            IssueStatus(status)
        return tuple(self._detail(issue, project) for issue in self._issues.in_project(project.id, status))

    def update(self, cwd: Path, issue_id: str, title: str | None, body: str | None) -> IssueDetail:
        project = self._project(cwd)
        self._owned(project, issue_id)
        changes = {column: value for column, value in (("title", title), ("body", body)) if value is not None}
        if changes:
            self._issues.update(issue_id, {**changes, "updated_at": self._clock.now().isoformat()})
        if body is not None:
            self._links.reindex(issue_id)
        return self._detail(self._owned(project, issue_id), project)

    def close(self, cwd: Path, issue_id: str, reason: str) -> IssueDetail:
        project = self._project(cwd)
        CloseReason(reason)
        return self._set(project, issue_id, "closed", reason)

    def reopen(self, cwd: Path, issue_id: str) -> IssueDetail:
        return self._set(self._project(cwd), issue_id, "open", None)

    def show(self, cwd: Path, issue_id: str) -> IssueDetail:
        self._project(cwd)
        issue = self._issues.get(issue_id)
        owner = self._cards.owner(issue_id)
        if issue is None or owner is None:
            raise CardNotFound(issue_id)
        detail = self._detail(issue, owner)
        return replace(detail, rendered=self._links.rendered(issue_id, issue.body, detail.comments))

    def delete(self, cwd: Path, issue_id: str) -> tuple[str, ...]:
        project = self._project(cwd)
        if self._issues.get(issue_id) is None:
            raise CardNotFound(issue_id)
        self._owned(project, issue_id)
        self._issues.delete(issue_id)
        return (issue_id,)

    def _project(self, cwd: Path) -> Owner:
        return required_project(str(cwd), self._current.at(cwd))

    def _owned(self, project: Owner, issue_id: str) -> Issue:
        issue = self._issues.get(issue_id)
        owner = self._cards.owner(issue_id)
        if issue is None or owner is None:
            raise IssueNotFound(issue_id)
        if owner.id != project.id:
            raise IssueInOtherProject(issue_id, owner)
        return issue

    def _set(self, project: Owner, issue_id: str, status: str, close_reason: str | None) -> IssueDetail:
        self._owned(project, issue_id)
        self._issues.update(issue_id, {"status": status, "close_reason": close_reason, "updated_at": self._clock.now().isoformat()})
        return self._detail(self._owned(project, issue_id), project)

    def _detail(self, issue: Issue, owner: Owner) -> IssueDetail:
        return IssueDetail(issue=issue, owner=owner, blocks=self._issues.blocks(issue.id), comments=self._comments.on(issue.id),
                           refs=self._refs.outgoing(issue.id), referenced_by=self._refs.incoming(issue.id))
