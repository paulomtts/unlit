"""Use case: record a document's move or new title, then sync that one document."""
import hashlib
from pathlib import Path

import pytest

from tests.fakes.edges import DATA, REPO
from tests.modules.board.application.wired import AWAY_ROOT, ROOT, Wired, controller, wired
from tests.modules.board.builders import (
    AWAY,
    C1_ID,
    C2_ID,
    D1_ID,
    D2_ID,
    DA_ID,
    GHOST,
    HOME,
    NOW,
    a_card,
    a_doc,
    a_doc_detail,
)
from unlit.modules.board.contract import (
    Abroad,
    Ambiguous,
    Amended,
    Document,
    Escaped,
    Outside,
    Plain,
    Sourceless,
    Taken,
    Untracked,
    UpdateDocument,
)

X = b"x"
X_HASH = hashlib.sha256(X).hexdigest()
V2 = b"v2"
V2_HASH = hashlib.sha256(V2).hexdigest()
STAMP = NOW.isoformat()
OLD_AT = ROOT / "docs" / "old.md"
OUT = REPO / "x.md"
HOME_AT = str(ROOT.resolve())
KEPT = {D1_ID: X}


def _d1(source_path: str = "docs/old.md", title: str | None = None, content_hash: str = X_HASH, updated_at: str | None = None) -> Document:
    return a_doc(D1_ID, source_path, title, content_hash, updated_at=updated_at)


D1 = _d1()
DA = a_doc(DA_ID, "docs/notes.md", content_hash=X_HASH)
D2_AT_B = a_doc(D2_ID, "docs/b.md", content_hash=X_HASH)
D2_AT_A = a_doc(D2_ID, "docs/a.md", content_hash=X_HASH)
HOME_D1 = ((HOME.id, D1),)
BOTH = ((HOME.id, D1), (AWAY.id, DA))
ESCAPING = ((HOME.id, _d1("../outside.md")),)


def _given(*paths: str, documents=HOME_D1, backups=KEPT, **more) -> dict:
    return {"documents": documents, "sources": {ROOT / path: X for path in paths}, "backups": backups, **more}


AWAY_GIVEN = {"documents": BOTH, "sources": {OLD_AT: X, AWAY_ROOT / "docs" / "notes.md": V2}, "backups": {D1_ID: X, DA_ID: X}}
TAKEN_GIVEN = _given("docs/old.md", "docs/b.md", documents=((HOME.id, D1), (HOME.id, D2_AT_B)))
STEM_GIVEN = _given("docs/old.md", "docs/a.md", "other/a.md", documents=((HOME.id, D1), (HOME.id, D2_AT_A)))
ESCAPING_GIVEN = {"documents": ESCAPING, "sources": {REPO / "outside.md": X}, "backups": KEPT}
LINKED_OUT = {**_given(), "sources": {OUT: X}, "links": {ROOT / "docs" / "link.md": OUT}}


@pytest.mark.parametrize("given, when, then", [
    pytest.param(_given("docs/new.md"), UpdateDocument(ROOT, D1_ID, ROOT / "docs" / "new.md", None),
                 Amended(a_doc_detail(_d1("docs/new.md", "old", updated_at=STAMP), "ok", "x")),
                 id="rename: path and stem, the title kept (brd test_documents.py:145)"),
    pytest.param(_given("docs/new.md"), UpdateDocument(ROOT / "src", D1_ID, Path("../docs/new.md"), None),
                 Amended(a_doc_detail(_d1("docs/new.md", "old", updated_at=STAMP), "ok", "x")), id="a relative --path from a subdirectory"),
    pytest.param(_given("docs/old.md"), UpdateDocument(ROOT, D1_ID, None, "Better"),
                 Amended(a_doc_detail(_d1(title="Better", updated_at=STAMP), "ok", "x")), id="title only (brd test_documents.py:171)"),
    pytest.param(_given("docs/old.md"), UpdateDocument(ROOT, D1_ID, None, ""),
                 Amended(a_doc_detail(_d1(title="", updated_at=STAMP), "ok", "x")), id="an empty title is stored"),
    pytest.param(_given("docs/old.md"), UpdateDocument(ROOT, D1_ID, None, "old"),
                 Amended(a_doc_detail(_d1(updated_at=STAMP), "ok", "x")), id="the same title still bumps updated_at"),
    pytest.param(_given("docs/old.md"), UpdateDocument(ROOT, D1_ID, None, None), Amended(a_doc_detail(D1, "ok", "x")),
                 id="sync only, unchanged (brd test_cli_docs.py:46)"),
    pytest.param({"documents": HOME_D1, "sources": {OLD_AT: V2}, "backups": KEPT}, UpdateDocument(ROOT, D1_ID, None, None),
                 Amended(a_doc_detail(_d1(content_hash=V2_HASH, updated_at=STAMP), "updated", "v2")), id="sync only, edited"),
    pytest.param(_given(), UpdateDocument(ROOT, D1_ID, None, None), Amended(a_doc_detail(D1, "missing", "x")), id="sync only, missing"),
    pytest.param(_given(backups={}), UpdateDocument(ROOT, D1_ID, None, None), Amended(a_doc_detail(D1, "lost", None)),
                 id="sync only, lost"),
    pytest.param(_given("docs/b.md"), UpdateDocument(ROOT, D1_ID, Path("docs/b.md"), "Bee"),
                 Amended(a_doc_detail(_d1("docs/b.md", "Bee", updated_at=STAMP), "ok", "x")),
                 id="rename and title together (brd test_cli_docs.py:51)"),
    pytest.param(_given("docs/old.md"), UpdateDocument(ROOT, D1_ID, Path("docs/old.md"), None),
                 Amended(a_doc_detail(_d1(updated_at=STAMP), "ok", "x")), id="its own current path again"),
    pytest.param(_given("docs/Old.md"), UpdateDocument(ROOT, D1_ID, Path("docs/Old.md"), None),
                 Amended(a_doc_detail(_d1("docs/Old.md", "old", updated_at=STAMP), "ok", "x")), id="a stem's case only"),
    pytest.param(_given("elsewhere/qnotes.md", documents=((HOME.id, D1), (AWAY.id, a_doc(DA_ID, "docs/qnotes.md", content_hash=X_HASH)))),
                 UpdateDocument(ROOT, D1_ID, Path("elsewhere/qnotes.md"), None),
                 Amended(a_doc_detail(_d1("elsewhere/qnotes.md", "old", updated_at=STAMP), "ok", "x")),
                 id="a stem another project holds (brd test_project_scope.py:680)"),
    pytest.param(_given("docs/real.md", links={ROOT / "docs" / "link.md": ROOT / "docs" / "real.md"}),
                 UpdateDocument(ROOT, D1_ID, Path("docs/link.md"), None),
                 Amended(a_doc_detail(_d1("docs/real.md", "old", updated_at=STAMP), "ok", "x")),
                 id="a symlink inside to a file inside records the target"),
    pytest.param({}, UpdateDocument(Path("/elsewhere"), D1_ID, None, None), Outside("/elsewhere"),
                 id="outside every project"),
    pytest.param(_given(), UpdateDocument(ROOT, "nope", None, None), Untracked("nope"), id="unknown (brd test_documents.py:177)"),
    pytest.param({"cards": ((HOME.id, a_card()),)}, UpdateDocument(ROOT, C1_ID, None, None), Untracked(C1_ID), id="a card's id"),
    pytest.param(AWAY_GIVEN, UpdateDocument(ROOT, DA_ID, None, "x"), Abroad(DA_ID, AWAY),
                 id="foreign, title (brd test_project_scope.py:688)"),
    pytest.param({**AWAY_GIVEN, "sources": {OLD_AT: X, ROOT / "docs" / "moved.md": X}},
                 UpdateDocument(ROOT, DA_ID, Path("docs/moved.md"), None), Abroad(DA_ID, AWAY), id="foreign, path"),
    pytest.param(AWAY_GIVEN, UpdateDocument(ROOT, DA_ID, None, None), Abroad(DA_ID, AWAY), id="foreign, sync only"),
    pytest.param(AWAY_GIVEN, UpdateDocument(ROOT, DA_ID, Path("notes.txt"), None), Abroad(DA_ID, AWAY), id="foreign before the path rules"),
    pytest.param(_given(), UpdateDocument(ROOT, D1_ID, OUT, None), Escaped(str(OUT), HOME_AT), id="--path outside the root"),
    pytest.param(LINKED_OUT, UpdateDocument(ROOT, D1_ID, Path("docs/link.md"), None), Escaped("docs/link.md", HOME_AT),
                 id="--path through a symlink inside to a file outside, named as typed"),
    pytest.param(_given("notes.txt"), UpdateDocument(ROOT, D1_ID, Path("notes.txt"), None), Plain("notes.txt"), id="--path not markdown"),
    pytest.param(_given(), UpdateDocument(ROOT, D1_ID, Path("docs/ghost.md"), None), Sourceless("docs/ghost.md"), id="--path absent"),
    pytest.param(TAKEN_GIVEN, UpdateDocument(ROOT, D1_ID, Path("docs/b.md"), None), Taken("docs/b.md", D2_ID), id="--path taken"),
    pytest.param(STEM_GIVEN, UpdateDocument(ROOT, D1_ID, Path("other/a.md"), None), Ambiguous("a", "docs/a.md"),
                 id="--path to a taken stem (brd test_documents.py:163)"),
    pytest.param(ESCAPING_GIVEN, UpdateDocument(ROOT, D1_ID, None, None), Escaped("../outside.md", HOME_AT),
                 id="a stored path escaping the root (brd test_documents.py:234)"),
    pytest.param({**_given("docs/old.md"), "tags": ((D1_ID, "x"),)}, UpdateDocument(ROOT, D1_ID, None, None),
                 Amended(a_doc_detail(D1, "ok", "x", tags=("x",))), id="the stored tags in the answer"),
])
def test_update_document(given, when, then):
    assert controller(**given).update_document(when) == then


def _backups() -> dict[str, bytes]:
    folder = DATA / "unlit" / "docs"
    if not folder.exists():
        return {}
    return {p.stem: p.read_bytes() for p in folder.iterdir() if p.is_file()}


def _files() -> tuple[tuple[Path, bytes], ...]:
    return tuple(sorted((p, p.read_bytes()) for p in REPO.rglob("*") if p.is_file()))


def _stored_rows(wiring: Wired) -> set[tuple[str, str, str]]:
    refs = wiring.app.ports.board.refs
    both = {**refs.outgoing_in(HOME.id), **refs.outgoing_in(AWAY.id)}
    return {(src, ref.id, ref.origin) for src, made in both.items() for ref in made}


def _held(wiring: Wired) -> tuple:
    documents = wiring.app.ports.board.documents
    return documents.in_project(HOME.id), documents.in_project(AWAY.id), _backups(), _files()


@pytest.mark.parametrize("given, when", [
    pytest.param(AWAY_GIVEN, UpdateDocument(ROOT, DA_ID, None, "New"), id="foreign, title (brd test_project_scope.py:707)"),
    pytest.param(AWAY_GIVEN, UpdateDocument(ROOT, DA_ID, Path("docs/old.md"), None), id="foreign, path"),
    pytest.param(AWAY_GIVEN, UpdateDocument(ROOT, DA_ID, None, None), id="foreign, sync only"),
    pytest.param(_given("docs/old.md"), UpdateDocument(ROOT, D1_ID, OUT, "New"), id="outside the root, with a title"),
    pytest.param(_given("docs/old.md", "notes.txt"), UpdateDocument(ROOT, D1_ID, Path("notes.txt"), "New"),
                 id="not markdown, with a title"),
    pytest.param(_given("docs/old.md"), UpdateDocument(ROOT, D1_ID, Path("docs/ghost.md"), "New"), id="absent, with a title"),
    pytest.param(TAKEN_GIVEN, UpdateDocument(ROOT, D1_ID, Path("docs/b.md"), "New"), id="taken path, with a title"),
    pytest.param(STEM_GIVEN, UpdateDocument(ROOT, D1_ID, Path("other/a.md"), "New"), id="taken stem, with a title"),
    pytest.param(ESCAPING_GIVEN, UpdateDocument(ROOT, D1_ID, None, None), id="a stored path escaping the root"),
])
def test_a_refused_update_writes_nothing(given, when):
    wiring = wired(**given)
    before = _held(wiring)
    wiring.board.update_document(when)
    assert _held(wiring) == before


def test_an_edited_source_is_backed_up_by_update():
    wiring = wired(documents=HOME_D1, sources={OLD_AT: V2}, backups=KEPT)
    wiring.board.update_document(UpdateDocument(ROOT, D1_ID, None, None))
    assert _backups() == {D1_ID: V2}


def test_a_renamed_document_is_found_at_its_new_path_and_stem():
    wiring = wired(**_given("docs/new.md"))
    wiring.board.update_document(UpdateDocument(ROOT, D1_ID, Path("docs/new.md"), None))
    renamed = _d1("docs/new.md", "old", updated_at=STAMP)
    documents = wiring.app.ports.board.documents
    assert (documents.in_project(HOME.id), documents.named(HOME.id, "NEW"), documents.named(HOME.id, "old")) == ((renamed,), renamed, None)


def test_update_syncs_only_its_own_document():
    wiring = wired(documents=((HOME.id, D1), (HOME.id, D2_AT_B)), sources={OLD_AT: X, ROOT / "docs" / "b.md": V2},
                   backups={D1_ID: X, D2_ID: X})
    wiring.board.update_document(UpdateDocument(ROOT, D1_ID, None, None))
    assert (wiring.app.ports.board.documents.get(D2_ID), _backups()) == (D2_AT_B, {D1_ID: X, D2_ID: X})


def test_a_title_is_stored_before_an_escaping_stored_path_fails_the_sync():
    wiring = wired(**ESCAPING_GIVEN)
    assert (wiring.board.update_document(UpdateDocument(ROOT, D1_ID, None, "Better")), wiring.app.ports.board.documents.get(D1_ID)) == (
        Escaped("../outside.md", HOME_AT), _d1("../outside.md", "Better", updated_at=STAMP))


OLD_AND_NEW = ((HOME.id, a_card(C1_ID, description="[[old]]")), (HOME.id, a_card(C2_ID, description="[[new]]")))
STALE = ((C1_ID, GHOST, "link"),)


@pytest.mark.parametrize("given, when, rows", [
    pytest.param(_given("docs/new.md", cards=OLD_AND_NEW, refs=((C1_ID, D1_ID, "link"),)),
                 UpdateDocument(ROOT, D1_ID, Path("docs/new.md"), None), {(C2_ID, D1_ID, "link")},
                 id="a rename moves which links resolve (brd test_documents.py:153)"),
    pytest.param(_given("docs/notes.md", documents=((HOME.id, _d1("docs/Notes.md")),),
                        cards=((HOME.id, a_card(C1_ID, description="notes")),), refs=STALE),
                 UpdateDocument(ROOT, D1_ID, Path("docs/notes.md"), None), set(STALE),
                 id="a rename in ascii case only rescans nothing, a stale row kept"),
    pytest.param(_given("docs/moved/old.md", cards=((HOME.id, a_card(C1_ID, description="old")),), refs=STALE),
                 UpdateDocument(ROOT, D1_ID, Path("docs/moved/old.md"), None), set(STALE), id="a move keeping the stem rescans nothing"),
    pytest.param({**_given(), "sources": {OLD_AT: f"see [[{C1_ID}]]".encode()}, "cards": ((HOME.id, a_card(C1_ID)),)},
                 UpdateDocument(ROOT, D1_ID, None, "T"), {(D1_ID, C1_ID, "link")}, id="a changed source reindexes the document"),
])
def test_updating_a_document_reindexes_what_its_change_names(given, when, rows):
    wiring = wired(**given)
    wiring.board.update_document(when)
    assert _stored_rows(wiring) == rows
