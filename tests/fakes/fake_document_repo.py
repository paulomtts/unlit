from collections.abc import Iterable
from dataclasses import replace

from tests.fakes.fake_card_repo import FakeCardRepo
from unlit.modules.board.domain.published import Document


class FakeDocumentRepo:
    def __init__(self, cards: FakeCardRepo, documents: Iterable[tuple[str, Document]] = ()) -> None:
        self._cards = cards
        self._documents: dict[str, tuple[str, Document]] = {}
        for project_id, document in documents:
            self.add(project_id, document)

    def add(self, project_id: str, document: Document) -> None:
        if self.at_path(project_id, document.source_path) is not None or self.named(project_id, document.stem) is not None:
            raise ValueError(f"document {document.id} repeats a path or a stem of project {project_id}")
        self._documents[document.id] = (project_id, document)
        self._cards.hold(project_id, document.id, "document", document.title, None)

    def in_project(self, project_id: str) -> tuple[Document, ...]:
        mine = (document for owner_id, document in self._documents.values() if owner_id == project_id)
        return tuple(sorted(mine, key=lambda document: (document.created_at, document.source_path)))

    def at_path(self, project_id: str, source_path: str) -> Document | None:
        return next((document for document in self.in_project(project_id) if document.source_path == source_path), None)

    def named(self, project_id: str, stem: str) -> Document | None:
        return next((document for document in self.in_project(project_id) if _folded(document.stem) == _folded(stem)), None)

    def revise(self, document_id: str, content_hash: str, updated_at: str) -> None:
        project_id, document = self._documents[document_id]
        self._documents[document_id] = (project_id, replace(document, content_hash=content_hash, updated_at=updated_at))

    def amend(self, document: Document) -> None:
        project_id, _ = self._documents[document.id]
        others = [kept for kept in self.in_project(project_id) if kept.id != document.id]
        if any(kept.source_path == document.source_path or _folded(kept.stem) == _folded(document.stem) for kept in others):
            raise ValueError(f"document {document.id} repeats a path or a stem of project {project_id}")
        self._documents[document.id] = (project_id, document)
        self._cards.hold(project_id, document.id, "document", document.title, None)

    def get(self, document_id: str) -> Document | None:
        stored = self._documents.get(document_id)
        return None if stored is None else stored[1]

    def delete(self, document_id: str) -> None:
        if self._documents.pop(document_id, None) is not None:
            self._cards.drop(document_id)

    def wipe(self, project_id: str) -> None:
        """Forget every document of `project_id` here only; the card repo's view of them is the caller's to clear."""
        self._documents = {document_id: held for document_id, held in self._documents.items() if held[0] != project_id}


def _folded(text: str) -> str:
    return "".join(chr(ord(letter) + 32) if "A" <= letter <= "Z" else letter for letter in text)
