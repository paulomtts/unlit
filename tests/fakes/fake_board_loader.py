from collections.abc import Collection, Sequence

from tests.fakes.fake_card_repo import FakeCardRepo
from tests.fakes.fake_comment_repo import FakeCommentRepo
from tests.fakes.fake_current_project import FakeCurrentProject
from tests.fakes.fake_document_repo import FakeDocumentRepo
from tests.fakes.fake_issue_repo import FakeIssueRepo
from tests.fakes.fake_ref_repo import FakeRefRepo
from tests.fakes.fake_tag_repo import FakeTagRepo
from unlit.modules.board.domain.errors import SnapshotInconsistent
from unlit.modules.board.domain.incoming import IncomingEntry, PlacedEntry
from unlit.modules.board.domain.published import Owner, ProjectRecord


class FakeBoardLoader:
    def __init__(self, cards: FakeCardRepo, issues: FakeIssueRepo, documents: FakeDocumentRepo, comments: FakeCommentRepo,
                 tags: FakeTagRepo, refs: FakeRefRepo, current: FakeCurrentProject, refusal: str | None = None) -> None:
        self._cards = cards
        self._issues = issues
        self._documents = documents
        self._comments = comments
        self._tags = tags
        self._refs = refs
        self._current = current
        self._refusal = refusal

    def load(self, placed: Sequence[PlacedEntry], replaced: Collection[str]) -> None:
        if self._refusal is not None:
            raise SnapshotInconsistent(self._refusal)
        for item in placed:
            if item.registered:
                self._current.register(item.target)
        for project_id in replaced:
            self._wipe(project_id)
        for item in placed:
            self._entities(item.target, item.entry)
        for item in placed:
            self._links(item.entry)

    def _wipe(self, project_id: str) -> None:
        held = {*(card.id for card in self._cards.in_project(project_id, None, None)),
                *(issue.id for issue in self._issues.in_project(project_id, None)),
                *(document.id for document in self._documents.in_project(project_id))}
        for comment in self._comments.in_project(project_id):
            self._comments.delete(comment.id)
        for tag in self._tags.in_project(project_id):
            self._tags.remove(tag.entity_id, (tag.tag,))
        self._issues.wipe(project_id)
        self._documents.wipe(project_id)
        self._cards.wipe(held)

    def _entities(self, project: ProjectRecord, entry: IncomingEntry) -> None:
        self._cards.own(Owner(id=project.id, name=project.name))
        for item in entry.cards:
            self._cards.add(project.id, item.card)
        for issue in entry.issues:
            self._issues.open(project.id, issue)
        for item in entry.documents:
            self._documents.add(project.id, item.document)

    def _links(self, entry: IncomingEntry) -> None:
        for item in entry.cards:
            for blocker_id in item.blocked_by:
                self._cards.block(item.card.id, blocker_id)
        for comment in entry.comments:
            self._comments.add(comment)
        for tag in entry.tags:
            self._tags.add(tag.entity_id, (tag.tag,))
        for ref in entry.refs:
            self._refs.add(ref.src_id, ref.dst_id)
