from tests.fakes.fake_card_repo import FakeCardRepo
from tests.fakes.fake_comment_repo import FakeCommentRepo
from tests.fakes.fake_current_project import FakeCurrentProject
from tests.fakes.fake_document_repo import FakeDocumentRepo
from tests.fakes.fake_issue_repo import FakeIssueRepo
from tests.fakes.fake_ref_repo import FakeRefRepo
from tests.fakes.fake_tag_repo import FakeTagRepo
from unlit.modules.board.domain.errors import SnapshotInconsistent
from unlit.modules.board.domain.incoming import IncomingEntry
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

    def load(self, project: ProjectRecord, register: bool, entry: IncomingEntry) -> None:
        if self._refusal is not None:
            raise SnapshotInconsistent(self._refusal)
        if register:
            self._current.register(project)
        self._cards.own(Owner(id=project.id, name=project.name))
        for item in entry.cards:
            self._cards.add(project.id, item.card, item.blocked_by)
        for issue in entry.issues:
            self._issues.open(project.id, issue)
        for item in entry.documents:
            self._documents.add(project.id, item.document)
        for comment in entry.comments:
            self._comments.add(comment)
        for tag in entry.tags:
            self._tags.add(tag.entity_id, (tag.tag,))
        for ref in entry.refs:
            self._refs.add(ref.src_id, ref.dst_id)
