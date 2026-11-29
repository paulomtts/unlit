from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.board.application.logic.document_content import content_hash, decoded
from unlit.modules.board.application.logic.document_path import document_path
from unlit.modules.board.application.logic.inside_root import require_inside
from unlit.modules.board.application.logic.required_project import required_project
from unlit.modules.board.application.logic.restore_step import restore_step
from unlit.modules.board.application.logic.sync_step import sync_step
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.application.ports.document_backups import DocumentBackups
from unlit.modules.board.application.ports.document_repo import DocumentRepo
from unlit.modules.board.application.ports.ref_repo import RefRepo
from unlit.modules.board.application.ports.source_files import SourceFiles
from unlit.modules.board.application.ports.tag_repo import TagRepo
from unlit.modules.board.application.services.link_service import LinkService
from unlit.modules.board.domain.errors import (
    CardNotFound,
    ContentLost,
    DocumentInOtherProject,
    DocumentNotFound,
    DuplicatePath,
    DuplicateStem,
    SourceNotFound,
)
from unlit.modules.board.domain.published import Document, DocumentDetail, Owner
from unlit.modules.board.domain.tag import Tag

_GONE = ("missing", "lost")


class DocumentService:
    def __init__(self, documents: DocumentRepo, sources: SourceFiles, backups: DocumentBackups, current: CurrentProject,
                 clock: Clock, ids: IdSource, cards: CardRepo, tags: TagRepo, refs: RefRepo, links: LinkService) -> None:
        self._documents = documents
        self._sources = sources
        self._backups = backups
        self._current = current
        self._clock = clock
        self._ids = ids
        self._cards = cards
        self._tags = tags
        self._refs = refs
        self._links = links

    def add(self, cwd: Path, path: Path, title: str | None, tags: Sequence[str] = ()) -> DocumentDetail:
        project = self._project(cwd)
        source_path, stem, data = self._placed(project, self._root(project), cwd, path, None)
        wanted = tuple(Tag(tag).value for tag in tags)
        now = self._clock.now().isoformat()
        document = Document(id=str(self._ids.new()), title=title or stem, source_path=source_path, stem=stem,
                            content_hash=content_hash(data), created_at=now, updated_at=now)
        self._backups.write(document.id, data)
        self._documents.add(project.id, document)
        if wanted:
            self._tags.add(document.id, wanted)
        self._links.reindex(document.id)
        self._links.reindex_mentions(project.id, stem)
        return self._detail(document, "ok", decoded(data), project)

    def list_documents(self, cwd: Path, missing: bool, tags: Sequence[str] = ()) -> tuple[DocumentDetail, ...]:
        project = self._project(cwd)
        wanted = {Tag(tag).value for tag in tags}
        synced = self.sync_all(project)
        kept = tuple(detail for detail in synced if detail.state in _GONE) if missing else synced
        return tuple(detail for detail in kept if wanted <= set(detail.tags))

    def sync_all(self, owner: Owner) -> tuple[DocumentDetail, ...]:
        root = self._root(owner)
        synced = [self._synced(document, root) for document in self._documents.in_project(owner.id)]
        return tuple(self._detail(document, state, content, owner) for document, state, content in synced)

    def update(self, cwd: Path, document_id: str, path: Path | None, title: str | None) -> DocumentDetail:
        project = self._project(cwd)
        document = self._require(project, document_id)
        old_stem = document.stem
        root = self._root(project)
        if path is not None:
            source_path, stem, _ = self._placed(project, root, cwd, path, document.id)
            document = replace(document, source_path=source_path, stem=stem)
        if title is not None:
            document = replace(document, title=title)
        if path is not None or title is not None:
            document = replace(document, updated_at=self._clock.now().isoformat())
            self._documents.amend(document)
        synced, state, content = self._synced(document, root)
        if synced.stem.lower() != old_stem.lower():
            self._links.reindex_mentions(project.id, old_stem)
            self._links.reindex_mentions(project.id, synced.stem)
        return self._detail(synced, state, content, project)

    def restore(self, cwd: Path, document_id: str, force: bool) -> DocumentDetail:
        project = self._project(cwd)
        document = self._require(project, document_id)
        backup = self._backups.read(document.id)
        if backup is None:
            raise ContentLost(document.id)
        root = self._root(project)
        source = Path(document.source_path)
        require_inside(document.source_path, self._sources.real(root, source), root)
        data = self._sources.read(root, source)
        if restore_step(document.source_path, None if data is None else content_hash(data), document.content_hash, force):
            self._sources.write(root, source, backup)
        return self._detail(document, "ok", decoded(backup), project)

    def delete(self, cwd: Path, document_id: str) -> tuple[str, ...]:
        project = self._project(cwd)
        if self._documents.get(document_id) is None:
            raise CardNotFound(document_id)
        owner = self._cards.owner(document_id)
        if owner is not None and owner.id != project.id:
            raise DocumentInOtherProject(document_id, owner)
        self._documents.delete(document_id)
        self._backups.discard(document_id)
        return (document_id,)

    def _project(self, cwd: Path) -> Owner:
        return required_project(str(cwd), self._current.at(cwd))

    def _root(self, owner: Owner) -> Path:
        return self._sources.real(self._current.root(owner.id), Path())

    def _require(self, project: Owner, document_id: str) -> Document:
        document = self._documents.get(document_id)
        if document is None:
            raise DocumentNotFound(document_id)
        owner = self._cards.owner(document_id)
        if owner is not None and owner.id != project.id:
            raise DocumentInOtherProject(document_id, owner)
        return document

    def _placed(self, project: Owner, root: Path, cwd: Path, path: Path, own_id: str | None) -> tuple[str, str, bytes]:
        source_path, stem = document_path(path, self._sources.real(cwd, path), root)
        data = self._sources.read(root, Path(source_path))
        if data is None:
            raise SourceNotFound(str(path))
        taken = self._documents.at_path(project.id, source_path)
        if taken is not None and taken.id != own_id:
            raise DuplicatePath(source_path, taken.id)
        namesake = self._documents.named(project.id, stem)
        if namesake is not None and namesake.id != own_id:
            raise DuplicateStem(stem, namesake.source_path)
        return source_path, stem, data

    def _synced(self, document: Document, root: Path) -> tuple[Document, str, str | None]:
        source = Path(document.source_path)
        require_inside(document.source_path, self._sources.real(root, source), root)
        data = self._sources.read(root, source)
        backup = self._backups.read(document.id)
        new_hash = None if data is None else content_hash(data)
        state, rewrite, store = sync_step(new_hash, backup is not None, document.content_hash)
        if rewrite:
            self._backups.write(document.id, data)
        if store:
            document = replace(document, content_hash=new_hash, updated_at=self._clock.now().isoformat())
            self._documents.revise(document.id, document.content_hash, document.updated_at)
            self._links.reindex(document.id)
        text = backup if data is None else data
        return document, state, None if text is None else decoded(text)

    def _detail(self, document: Document, state: str, content: str | None, owner: Owner) -> DocumentDetail:
        return DocumentDetail(document=document, state=state, content=content, owner=owner, tags=self._tags.on(document.id),
                              refs=self._refs.outgoing(document.id), referenced_by=self._refs.incoming(document.id))
