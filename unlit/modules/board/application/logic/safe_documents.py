from collections.abc import Sequence
from pathlib import PurePosixPath

from unlit.modules.board.domain.errors import SnapshotMalformed
from unlit.modules.board.domain.incoming import IncomingDocument

_UNSAFE = ("/", "\\", "\x00")


def require_safe_documents(documents: Sequence[IncomingDocument]) -> None:
    """Nothing when every one of `documents` is safe to write and none clashes; otherwise `SnapshotMalformed`. First,
    for each document in order: an id holding `/`, `\\` or NUL, then a `source_path` that is absolute, holds a `..`
    part or does not end in `.md` in any case. Then, in order, a document repeating an earlier one's `source_path`,
    then one whose stem equals an earlier one's once ASCII letters are lower-cased (the later stem named)."""
    for item in documents:
        document = item.document
        if any(character in document.id for character in _UNSAFE):
            raise SnapshotMalformed(f"document id {document.id!r} cannot name a backup file")
        path = PurePosixPath(document.source_path)
        if path.is_absolute() or ".." in path.parts or path.suffix.lower() != ".md":
            raise SnapshotMalformed(f"document source_path {document.source_path!r} must be a relative .md path inside the project")
    paths: set[str] = set()
    stems: set[str] = set()
    for item in documents:
        document = item.document
        if document.source_path in paths:
            raise SnapshotMalformed(f"snapshot has two documents with path {document.source_path}")
        if _folded(document.stem) in stems:
            raise SnapshotMalformed(f"snapshot has two documents with stem {document.stem}")
        paths.add(document.source_path)
        stems.add(_folded(document.stem))


def _folded(text: str) -> str:
    return "".join(letter.lower() if letter.isascii() else letter for letter in text)
