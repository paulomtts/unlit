from pathlib import Path

from unlit.modules.board.application.logic.card_trees import card_trees
from unlit.modules.board.application.logic.required_project import required_project
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.comment_repo import CommentRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.application.ports.issue_repo import IssueRepo
from unlit.modules.board.application.ports.ref_repo import RefRepo
from unlit.modules.board.application.ports.tag_repo import TagRepo
from unlit.modules.board.application.services.document_service import DocumentService
from unlit.modules.board.domain.published import Owner, ProjectRecord, ProjectSnapshot


class SnapshotService:
    def __init__(self, current: CurrentProject, cards: CardRepo, issues: IssueRepo, comments: CommentRepo, tags: TagRepo,
                 refs: RefRepo, documents: DocumentService) -> None:
        self._current = current
        self._cards = cards
        self._issues = issues
        self._comments = comments
        self._tags = tags
        self._refs = refs
        self._documents = documents

    def export(self, cwd: Path, everything: bool) -> tuple[ProjectSnapshot, ...]:
        if everything:
            return tuple(self._snapshot(record) for record in self._current.registered())
        owner = required_project(str(cwd), self._current.at(cwd))
        return tuple(self._snapshot(record) for record in self._current.registered() if record.id == owner.id)

    def _snapshot(self, record: ProjectRecord) -> ProjectSnapshot:
        documents = self._documents.sync_all(Owner(id=record.id, name=record.name))
        trees = card_trees(None, self._cards.in_project(record.id, None, None), self._cards.graph())
        return ProjectSnapshot(project=record, cards=trees, issues=self._issues.in_project(record.id, None), documents=documents,
                               comments=self._comments.in_project(record.id), tags=self._tags.in_project(record.id),
                               refs=self._refs.explicit_from(record.id))
