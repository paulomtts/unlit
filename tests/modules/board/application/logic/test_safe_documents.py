from pathlib import PurePosixPath

import pytest

from unlit.modules.board.application.logic.safe_documents import require_safe_documents
from unlit.modules.board.domain.errors import SnapshotMalformed
from unlit.modules.board.domain.incoming import IncomingDocument
from unlit.modules.board.domain.published import Document

OLD = "2026-01-02T03:04:05.000006+00:00"
D1 = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"
D2 = "d2d2d2d2-d2d2-4d2d-8d2d-d2d2d2d2d2d2"
D3 = "d3d3d3d3-d3d3-4d3d-8d3d-d3d3d3d3d3d3"


def _doc(source_path: str, document_id: str = D1) -> IncomingDocument:
    return IncomingDocument(Document(document_id, "t", source_path, PurePosixPath(source_path).stem, "h", OLD, OLD), None)


def _unsafe(path: str) -> str:
    return f"document source_path {path!r} must be a relative .md path inside the project"


@pytest.mark.parametrize("documents, detail", [
    pytest.param([_doc("/tmp/evil.md")], _unsafe("/tmp/evil.md"), id="an absolute path (brd test_snapshot.py:204)"),
    pytest.param([_doc("../evil.md")], _unsafe("../evil.md"), id="a path above the root (brd test_snapshot.py:205)"),
    pytest.param([_doc("docs/../../evil.md")], _unsafe("docs/../../evil.md"), id="a path with a .. part (brd test_snapshot.py:206)"),
    pytest.param([_doc("docs/notes.txt")], _unsafe("docs/notes.txt"), id="a path that is not markdown (brd test_snapshot.py:207)"),
    pytest.param([_doc("docs/a.md", "../x")], "document id '../x' cannot name a backup file", id="an id with a slash"),
    pytest.param([_doc("docs/a.md", "a\\b")], "document id 'a\\\\b' cannot name a backup file", id="an id with a backslash"),
    pytest.param([_doc("docs/a.md", "a\x00b")], "document id 'a\\x00b' cannot name a backup file", id="an id with a NUL"),
    pytest.param([_doc("/tmp/evil.md", "../x")], "document id '../x' cannot name a backup file", id="the id is checked before the path"),
    pytest.param([_doc("docs/notes.md"), _doc("docs/notes.md", D2)], "snapshot has two documents with path docs/notes.md",
                 id="two documents with one path (brd test_snapshot.py:689)"),
    pytest.param([_doc("docs/notes.md"), _doc("other/NOTES.md", D2)], "snapshot has two documents with stem NOTES",
                 id="two stems equal without regard to ASCII case, the later one named (brd test_snapshot.py:1089)"),
    pytest.param([_doc("docs/notes.md"), _doc("docs/notes.md", D2), _doc("../evil.md", D3)], _unsafe("../evil.md"),
                 id="every path is checked before any two documents are compared"),
])
def test_unsafe_or_clashing_documents_are_refused(documents, detail):
    with pytest.raises(SnapshotMalformed) as raised:
        require_safe_documents(documents)
    assert raised.value.detail == detail


@pytest.mark.parametrize("documents", [
    pytest.param([_doc("docs/a.MD")], id="a markdown suffix in any case"),
    pytest.param([_doc("docs/é.md"), _doc("other/É.md", D2)], id="non-ASCII letters are not folded"),
    pytest.param([_doc("docs/a.md"), _doc("docs/b.md", D2)], id="two distinct documents"),
    pytest.param([], id="no documents"),
])
def test_safe_distinct_documents_pass(documents):
    assert require_safe_documents(documents) is None
