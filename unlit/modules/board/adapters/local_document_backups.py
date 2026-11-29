from pathlib import Path

from unlit.platform.files import LocalFiles


class LocalDocumentBackups:
    def __init__(self, files: LocalFiles, folder: Path) -> None:
        self._files = files
        self._folder = folder

    def read(self, document_id: str) -> bytes | None:
        return self._files.read_bytes(self._folder / f"{document_id}.md")

    def write(self, document_id: str, data: bytes) -> None:
        self._files.write_atomic(self._folder / f"{document_id}.md", data)

    def discard(self, document_id: str) -> None:
        self._files.delete(self._folder / f"{document_id}.md")
