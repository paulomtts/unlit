from collections.abc import Mapping


class FakeDocumentBackups:
    def __init__(self, backups: Mapping[str, bytes] = {}) -> None:
        self.stored = dict(backups)

    def read(self, document_id: str) -> bytes | None:
        return self.stored.get(document_id)

    def write(self, document_id: str, data: bytes) -> None:
        self.stored[document_id] = data

    def discard(self, document_id: str) -> None:
        self.stored.pop(document_id, None)
