from collections.abc import Collection, Sequence
from pathlib import Path

from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.board.application.logic.distinct_ids import require_distinct_ids
from unlit.modules.board.application.logic.import_report import import_report
from unlit.modules.board.application.logic.import_target import import_target
from unlit.modules.board.application.logic.incoming_entry import incoming_entry
from unlit.modules.board.application.logic.recorded_targets import recorded_targets
from unlit.modules.board.application.logic.replacements import replacements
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
from unlit.modules.board.application.ports.source_files import SourceFiles
from unlit.modules.board.application.services.link_service import LinkService
from unlit.modules.board.domain.errors import CommentTaken, EntityTaken, ProjectNotEmpty
from unlit.modules.board.domain.incoming import IncomingEntry, PlacedEntry
from unlit.modules.board.domain.published import ImportReport, Removed


class ImportService:
    def __init__(self, files: SnapshotFile, current: CurrentProject, cards: CardRepo, issues: IssueRepo, documents: DocumentRepo,
                 comments: CommentRepo, backups: DocumentBackups, loader: BoardLoader, ids: IdSource, clock: Clock,
                 sources: SourceFiles, links: LinkService) -> None:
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
        self._sources = sources
        self._links = links

    def load(self, cwd: Path, file: Path, replace: Collection[str]) -> ImportReport:
        entries = tuple(incoming_entry(raw) for raw in snapshot_entries(self._files.read(file)))
        placed = self._placed(cwd, entries)
        found = replacements(placed, {item.target.id: self._held(item.target.id) for item in placed if not item.registered})
        replaced = tuple(replacement.project.id for replacement in found)
        require_distinct_ids(entries)
        self._require_unowned(entries, replaced)
        for entry in entries:
            require_safe_documents(entry.documents)
        if any(project_id not in replace for project_id in replaced):
            raise ProjectNotEmpty(found)
        old = [document.id for project_id in replaced for document in self._documents.in_project(project_id)]
        written = self._write(placed, replaced)
        for document_id in old:
            if document_id not in written:
                self._backups.discard(document_id)
        for entry in entries:
            for entity_id in entry.entity_ids():
                self._links.reindex(entity_id)
        return import_report(placed, found, self._current.registered(), self._cards.graph().keys())

    def _placed(self, cwd: Path, entries: Sequence[IncomingEntry]) -> tuple[PlacedEntry, ...]:
        registered = self._current.registered()
        if len(entries) > 1:
            folders = {entry.project.root_path for entry in entries if self._sources.folder(entry.project.root_path)}
            return recorded_targets(registered, entries, folders)
        entry = entries[0]
        now = None if entry.project is not None else self._clock.now().isoformat()
        return (import_target(self._current.at(cwd), registered, entry, cwd, str(self._ids.new()), now),)

    def _held(self, project_id: str) -> Removed:
        return Removed(len(self._cards.in_project(project_id, None, None)), len(self._issues.in_project(project_id, None)),
                       len(self._documents.in_project(project_id)), len(self._comments.in_project(project_id)))

    def _require_unowned(self, entries: Sequence[IncomingEntry], replaced: Collection[str]) -> None:
        for entity_id in (entity_id for entry in entries for entity_id in entry.entity_ids()):
            owner = self._cards.owner(entity_id)
            if owner is not None and owner.id not in replaced:
                raise EntityTaken(entity_id, owner)
        for comment in (comment for entry in entries for comment in entry.comments):
            stored = self._comments.get(comment.id)
            owner = None if stored is None else self._cards.owner(stored.entity_id)
            if stored is not None and (owner is None or owner.id not in replaced):
                raise CommentTaken(comment.id, owner)

    def _write(self, placed: Sequence[PlacedEntry], replaced: Collection[str]) -> Collection[str]:
        contents = {item.document.id: item.content.encode("utf-8") for placement in placed for item in placement.entry.documents
                    if item.content is not None}
        kept = {document_id: self._backups.read(document_id) for document_id in contents}
        try:
            for document_id, data in contents.items():
                self._backups.write(document_id, data)
            self._loader.load(placed, replaced)
        except BaseException:
            for document_id, data in kept.items():
                self._put_back(document_id, data)
            raise
        return contents.keys()

    def _put_back(self, document_id: str, data: bytes | None) -> None:
        if data is None:
            self._backups.discard(document_id)
        else:
            self._backups.write(document_id, data)
