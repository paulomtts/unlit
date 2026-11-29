from typing import Protocol


class DocumentBackups(Protocol):
    def read(self, document_id: str) -> bytes | None:
        """The bytes of the backup kept for the document whose id is `document_id`; `None` when there is none. Reads
        only."""
        ...

    def write(self, document_id: str, data: bytes) -> None:
        """Make `data` the backup of the document whose id is `document_id`, in one step: the old backup or the new one
        is there, never part of one; a failure raises and leaves no partial file."""
        ...

    def discard(self, document_id: str) -> None:
        """Remove the backup of the document whose id is `document_id`; a backup already missing is not an error."""
        ...
