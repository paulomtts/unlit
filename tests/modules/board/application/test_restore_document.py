"""Use case: write a document's backup back to its source path, never over a differing source without force."""
import hashlib
from pathlib import Path

import pytest

from tests.fakes.edges import DATA, REPO
from tests.modules.board.application.wired import AWAY_ROOT, ROOT, controller, wired
from tests.modules.board.builders import AWAY, D1_ID, DA_ID, HOME, a_doc, a_doc_detail
from unlit.modules.board.contract import Abroad, Diverged, Escaped, Outside, Restored, RestoreDocument, Unbacked, Untracked

V1 = b"v1"
V1_HASH = hashlib.sha256(V1).hexdigest()
EDIT = b"local edit"
SECRET = b"secret"
A_AT = ROOT / "docs" / "a.md"
REAL_AT = ROOT / "docs" / "real.md"
OUT = REPO / "outside.md"
HOME_AT = str(ROOT.resolve())
D1 = a_doc(D1_ID, "docs/a.md", content_hash=V1_HASH)
DEEP = a_doc(D1_ID, "deep/dir/a.md", content_hash=V1_HASH)
DA = a_doc(DA_ID, "docs/a.md", content_hash=V1_HASH)
HOME_D1 = ((HOME.id, D1),)
KEPT = {D1_ID: V1}
RESTORE = RestoreDocument(ROOT, D1_ID, False)
FORCE = RestoreDocument(ROOT, D1_ID, True)
AWAY_GIVEN = {"documents": ((HOME.id, D1), (AWAY.id, DA)), "sources": {AWAY_ROOT / "docs" / "a.md": EDIT}, "backups": {DA_ID: V1}}
CONFLICT = {"documents": HOME_D1, "sources": {A_AT: EDIT}, "backups": KEPT}
LINKED_OUT = {"documents": HOME_D1, "sources": {OUT: SECRET}, "links": {A_AT: OUT}, "backups": KEPT}


def _escaping(source_path: str, backups=KEPT) -> dict:
    return {"documents": ((HOME.id, a_doc(D1_ID, source_path, content_hash=V1_HASH)),), "sources": {OUT: SECRET}, "backups": backups}


def _repo() -> dict[Path, Path | bytes]:
    if not REPO.exists():
        return {}
    return {p: p.readlink() if p.is_symlink() else p.read_bytes() for p in REPO.rglob("*") if p.is_symlink() or p.is_file()}


def _backups() -> dict[str, bytes]:
    folder = DATA / "unlit" / "docs"
    if not folder.exists():
        return {}
    return {p.stem: p.read_bytes() for p in folder.iterdir() if p.is_file()}


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"documents": HOME_D1, "backups": KEPT}, RESTORE, Restored(a_doc_detail(D1, "ok", "v1")),
                 id="missing source (brd test_documents.py:182)"),
    pytest.param({"documents": ((HOME.id, DEEP),), "backups": KEPT}, RESTORE, Restored(a_doc_detail(DEEP, "ok", "v1")),
                 id="recreates parent folders (brd test_documents.py:190)"),
    pytest.param({"documents": HOME_D1, "sources": {A_AT: V1}, "backups": KEPT}, RESTORE, Restored(a_doc_detail(D1, "ok", "v1")),
                 id="matching is a no-op (brd test_documents.py:211)"),
    pytest.param({"documents": HOME_D1, "sources": {A_AT: V1}, "backups": KEPT}, FORCE, Restored(a_doc_detail(D1, "ok", "v1")),
                 id="matching with force is a no-op too"),
    pytest.param(CONFLICT, RESTORE, Diverged("docs/a.md"), id="conflict (brd test_documents.py:199)"),
    pytest.param(CONFLICT, FORCE, Restored(a_doc_detail(D1, "ok", "v1")), id="force (brd test_documents.py:205)"),
    pytest.param({"documents": HOME_D1, "sources": {REAL_AT: EDIT}, "links": {A_AT: REAL_AT}, "backups": KEPT}, RESTORE,
                 Diverged("docs/a.md"), id="a symlink at the source is followed for the comparison"),
    pytest.param({"documents": HOME_D1}, RESTORE, Unbacked(D1_ID), id="lost (brd test_documents.py:218)"),
    pytest.param({"documents": HOME_D1, "sources": {A_AT: V1}}, RESTORE, Unbacked(D1_ID), id="no backup, source present and matching"),
    pytest.param({}, RestoreDocument(Path("/elsewhere"), D1_ID, False), Outside("/elsewhere"), id="outside every project"),
    pytest.param({"documents": HOME_D1, "backups": KEPT}, RestoreDocument(ROOT, "nope", False), Untracked("nope"), id="unknown"),
    pytest.param(AWAY_GIVEN, RestoreDocument(ROOT, DA_ID, True), Abroad(DA_ID, AWAY), id="foreign (brd test_project_scope.py:696)"),
    pytest.param(_escaping("../outside.md"), FORCE, Escaped("../outside.md", HOME_AT),
                 id="escape, even with force (brd test_documents.py:234)"),
    pytest.param(_escaping("docs/../../outside.md"), FORCE, Escaped("docs/../../outside.md", HOME_AT),
                 id="escape through docs, even with force"),
    pytest.param(LINKED_OUT, FORCE, Escaped("docs/a.md", HOME_AT), id="a symlink at the source to a file outside, even with force"),
    pytest.param(_escaping("../outside.md", backups={}), FORCE, Unbacked(D1_ID), id="no backup before containment"),
    pytest.param({"documents": HOME_D1, "backups": KEPT, "tags": ((D1_ID, "x"),)}, RESTORE,
                 Restored(a_doc_detail(D1, "ok", "v1", tags=("x",))),
                 id="the stored tags in the answer"),
])
def test_restore_document(given, when, then):
    assert controller(**given).restore_document(when) == then


@pytest.mark.parametrize("given, when, path", [
    pytest.param({"documents": HOME_D1, "backups": KEPT}, RESTORE, A_AT, id="a missing source"),
    pytest.param({"documents": ((HOME.id, DEEP),), "backups": KEPT}, RESTORE, ROOT / "deep" / "dir" / "a.md", id="in missing folders"),
    pytest.param(CONFLICT, FORCE, A_AT, id="a differing source with force"),
    pytest.param({"documents": HOME_D1, "sources": {REAL_AT: EDIT}, "links": {A_AT: REAL_AT}, "backups": KEPT}, FORCE, REAL_AT,
                 id="through a symlink inside, its target"),
])
def test_a_restore_writes_the_backups_bytes(given, when, path):
    wiring = wired(**given)
    wiring.board.restore_document(when)
    assert path.read_bytes() == V1


def test_a_source_with_the_stored_hash_is_not_written_even_when_the_backup_differs():
    wiring = wired(documents=HOME_D1, sources={A_AT: V1}, backups={D1_ID: b"other"})
    assert (wiring.board.restore_document(FORCE), _repo()) == (Restored(a_doc_detail(D1, "ok", "other")), {A_AT: V1})


@pytest.mark.parametrize("given, when", [
    pytest.param(CONFLICT, RESTORE, id="conflict"),
    pytest.param({"documents": HOME_D1, "sources": {A_AT: EDIT}}, FORCE, id="lost, with force"),
    pytest.param(AWAY_GIVEN, RestoreDocument(ROOT, DA_ID, True), id="foreign, with force"),
    pytest.param(_escaping("../outside.md"), FORCE, id="escape"),
    pytest.param(_escaping("docs/../../outside.md"), FORCE, id="escape through docs"),
    pytest.param(LINKED_OUT, FORCE, id="a symlink to a file outside"),
])
def test_a_refused_restore_writes_no_source(given, when):
    wiring = wired(**given)
    before = _repo()
    wiring.board.restore_document(when)
    assert _repo() == before


def test_a_restore_changes_neither_the_row_nor_the_backup():
    wiring = wired(**CONFLICT)
    wiring.board.restore_document(FORCE)
    assert (wiring.app.ports.board.documents.in_project(HOME.id), _backups()) == ((D1,), KEPT)
