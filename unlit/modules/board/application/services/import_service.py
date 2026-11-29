from pathlib import Path

from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.board.application.logic.distinct_ids import require_distinct_ids
from unlit.modules.board.application.logic.import_report import import_report
from unlit.modules.board.application.logic.import_target import import_target
from unlit.modules.board.application.logic.incoming_entry import incoming_entry
from unlit.modules.board.application.logic.safe_documents import require_safe_documents
from unlit.modules.board.application.logic.snapshot_entries import snapshot_entries
from unlit.modules.board.application.ports.board_loader import BoardLoader
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.comment_repo import CommentRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.application.ports.document_backups import DocumentBackups
from unlit.modules.board.application.ports.document_repo import DocumentRepo
from unlit.modules.board.application.ports.issue_repo import IssueRepo
from unlit.modules.board.application.ports.snapshot_file import SnapshotFile
from unlit.modules.board.application.services.link_service import LinkService
from unlit.modules.board.domain.errors import CommentTaken, EntityTaken, ProjectNotEmpty
from unlit.modules.board.domain.incoming import IncomingEntry
from unlit.modules.board.domain.published import ImportReport, ProjectRecord


class ImportService:
    def __init__(self, files: SnapshotFile, current: CurrentProject, cards: CardRepo, issues: IssueRepo, documents: DocumentRepo,
                 comments: CommentRepo, backups: DocumentBackups, loader: BoardLoader, ids: IdSource, clock: Clock,
                 links: LinkService) -> None:
        self._files = files
        self._current = current
        self._cards = cards
        self._issues = issues
        self._documents = documents
        self._comments = comments
        self._backups = backups
        self._loader = loader
        self._ids = ids
        self._clock = clock
        self._links = links

    def load(self, cwd: Path, file: Path) -> ImportReport:
        entry = incoming_entry(snapshot_entries(self._files.read(file))[0])
        now = None if entry.project is not None else self._clock.now().isoformat()
        placed = import_target(self._current.at(cwd), self._current.registered(), entry, cwd, str(self._ids.new()), now)
        target, registered = placed.target, placed.registered
        require_distinct_ids(entry)
        self._require_unowned(entry, target)
        require_safe_documents(entry.documents)
        if not registered:
            self._require_empty(target)
        self._write(target, registered, entry)
        for entity_id in entry.entity_ids():
            self._links.reindex(entity_id)
        stored = next(record for record in self._current.registered() if record.id == target.id)
        return import_report(entry, stored, registered, self._cards.graph().keys())

    def _require_unowned(self, entry: IncomingEntry, target: ProjectRecord) -> None:
        for entity_id in entry.entity_ids():
            owner = self._cards.owner(entity_id)
            if owner is not None and owner.id != target.id:
                raise EntityTaken(entity_id, owner)
        for comment in entry.comments:
            stored = self._comments.get(comment.id)
            owner = None if stored is None else self._cards.owner(stored.entity_id)
            if stored is not None and (owner is None or owner.id != target.id):
                raise CommentTaken(comment.id, owner)

    def _require_empty(self, target: ProjectRecord) -> None:
        cards = len(self._cards.in_project(target.id, None, None))
        issues = len(self._issues.in_project(target.id, None))
        documents = len(self._documents.in_project(target.id))
        if cards or issues or documents or self._comments.in_project(target.id):
            raise ProjectNotEmpty(target, cards, issues, documents)

    def _write(self, target: ProjectRecord, registered: bool, entry: IncomingEntry) -> None:
        contents = {item.document.id: item.content.encode("utf-8") for item in entry.documents if item.content is not None}
        kept = {document_id: self._backups.read(document_id) for document_id in contents}
        try:
            for document_id, data in contents.items():
                self._backups.write(document_id, data)
            self._loader.load(target, registered, entry)
        except BaseException:
            for document_id, data in kept.items():
                self._put_back(document_id, data)
            raise

    def _put_back(self, document_id: str, data: bytes | None) -> None:
        if data is None:
            self._backups.discard(document_id)
        else:
            self._backups.write(document_id, data)
