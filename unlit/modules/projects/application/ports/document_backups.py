from collections.abc import Sequence
from typing import Protocol


class DocumentBackups(Protocol):
    def discard(self, document_ids: Sequence[str]) -> None:
        """Remove the stored backup of each document of `document_ids`; a backup already missing is not an error."""
        ...
