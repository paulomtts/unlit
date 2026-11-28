from collections.abc import Sequence
from pathlib import Path

from unlit.platform.files import LocalFiles


class LocalDocumentBackups:
    def __init__(self, files: LocalFiles, folder: Path) -> None:
        self._files = files
        self._folder = folder

    def discard(self, document_ids: Sequence[str]) -> None:
        for document_id in document_ids:
            self._files.delete(self._folder / f"{document_id}.md")
