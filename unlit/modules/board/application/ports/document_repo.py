from typing import Protocol

from unlit.modules.board.domain.published import Document


class DocumentRepo(Protocol):
    def add(self, project_id: str, document: Document) -> None:
        """Store `document` as an entity of the project whose id is `project_id`, the entity and the document in one
        atomic step; a second document of that project with the same `source_path`, or with a `stem` equal without
        regard to ASCII case, is refused: nothing is stored and it raises."""
        ...

    def in_project(self, project_id: str) -> tuple[Document, ...]:
        """The documents of the project whose id is `project_id`, by `created_at`, then by `source_path`; `()` when
        there are none. Reads only."""
        ...

    def at_path(self, project_id: str, source_path: str) -> Document | None:
        """The document of the project whose id is `project_id` whose `source_path` is exactly `source_path`; `None`
        when there is none. Reads only."""
        ...

    def named(self, project_id: str, stem: str) -> Document | None:
        """The document of the project whose id is `project_id` whose stem equals `stem` without regard to ASCII case
        (`Notes` is `notes`, `Ä` is not `ä`); `None` when there is none. Reads only."""
        ...

    def revise(self, document_id: str, content_hash: str, updated_at: str) -> None:
        """Store `content_hash` and `updated_at` for the document whose id is `document_id`, in one statement."""
        ...

    def amend(self, document: Document) -> None:
        """Store the `title`, `source_path`, `stem` and `updated_at` of `document` for the document whose id is
        `document.id`, its other fields kept, in one atomic step; a second document of its project with that
        `source_path`, or with a `stem` equal without regard to ASCII case, is refused: nothing is stored and it raises."""
        ...

    def get(self, document_id: str) -> Document | None:
        """The document whose id is exactly `document_id`, of any project; `None` when there is none, the id of a card
        or an issue included. Reads only."""
        ...

    def delete(self, document_id: str) -> None:
        """Delete the document whose id is `document_id`, with every `blocked_by` and `refs` row pointing at it from any
        project and every row of its own, all in one atomic step: every one of them, or none, the refusal raising. An id
        that is not a document deletes nothing."""
        ...
