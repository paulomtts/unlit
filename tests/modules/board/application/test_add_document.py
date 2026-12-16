"""Use case: register a Markdown file inside the current project's root as a document, with a backup of its bytes."""
import hashlib
from pathlib import Path

import pytest

from tests.fakes.edges import DATA, REPO
from tests.modules.board.application.wired import ROOT, Wired, controller, wired
from tests.modules.board.builders import (
    AN_ID,
    AWAY,
    C1_ID,
    D1_ID,
    DA_ID,
    F1_ID,
    GHOST,
    HOME,
    I1_ID,
    NOTES,
    NOTES_HASH,
    NOW,
    a_card,
    a_comment,
    a_doc,
    a_doc_detail,
    an_issue_value,
)
from unlit.modules.board.contract import (
    AddDocument,
    Ambiguous,
    Catalogued,
    Document,
    Escaped,
    ListDocuments,
    Malformed,
    Outside,
    Plain,
    Sourceless,
    Taken,
    Tracked,
)

NEW = str(AN_ID)
STAMP = NOW.isoformat()
ELSEWHERE = REPO / "outside.md"
HOME_AT = str(ROOT.resolve())
BINARY = b"ok \xff\xfe"
BINARY_HASH = hashlib.sha256(BINARY).hexdigest()
A_AT = {ROOT / "docs" / "a.md": NOTES}
NOTES_AT = {ROOT / "docs" / "notes.md": NOTES}
D1_HOME = ((HOME.id, a_doc()),)


def _backups() -> dict[str, bytes]:
    folder = DATA / "unlit" / "docs"
    if not folder.exists():
        return {}
    return {p.stem: p.read_bytes() for p in folder.iterdir() if p.is_file()}


def _stored_tags(wiring: Wired) -> set[tuple[str, str]]:
    tags = wiring.app.ports.board.tags
    return {(row.entity_id, row.tag) for project in (HOME.id, AWAY.id) for row in tags.in_project(project)}


def _stored_rows(wiring: Wired) -> set[tuple[str, str, str]]:
    refs = wiring.app.ports.board.refs
    both = {**refs.outgoing_in(HOME.id), **refs.outgoing_in(AWAY.id)}
    return {(src, ref.id, ref.origin) for src, made in both.items() for ref in made}


def _new(source_path: str, title: str | None = None, content_hash: str = NOTES_HASH) -> Document:
    return a_doc(NEW, source_path, title, content_hash, STAMP)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"sources": {ROOT / "docs" / "parser-notes.md": NOTES}}, AddDocument(ROOT, Path("docs/parser-notes.md"), None),
                 Tracked(a_doc_detail(_new("docs/parser-notes.md"))), id="registers and backs up (brd test_documents.py:31)"),
    pytest.param({"sources": A_AT}, AddDocument(ROOT / "src", Path("../docs/a.md"), None), Tracked(a_doc_detail(_new("docs/a.md"))),
                 id="from a subdirectory (brd test_cli_docs.py:11)"),
    pytest.param({"sources": A_AT}, AddDocument(ROOT, ROOT / "docs" / "a.md", None), Tracked(a_doc_detail(_new("docs/a.md"))),
                 id="an absolute path inside"),
    pytest.param({"sources": A_AT}, AddDocument(ROOT, Path("docs/a.md"), "Alpha"), Tracked(a_doc_detail(_new("docs/a.md", "Alpha"))),
                 id="a title given (brd test_documents.py:40)"),
    pytest.param({"sources": A_AT}, AddDocument(ROOT, Path("docs/a.md"), ""), Tracked(a_doc_detail(_new("docs/a.md"))),
                 id="an empty title falls back to the stem"),
    pytest.param({"sources": {ROOT / "docs" / "README.MD": NOTES}}, AddDocument(ROOT, Path("docs/README.MD"), None),
                 Tracked(a_doc_detail(_new("docs/README.MD"))), id="an upper-case suffix, stem README"),
    pytest.param({"sources": {ROOT / "docs" / "real.md": NOTES}, "links": {ROOT / "docs" / "link.md": ROOT / "docs" / "real.md"}},
                 AddDocument(ROOT, Path("docs/link.md"), None), Tracked(a_doc_detail(_new("docs/real.md"))),
                 id="a symlink inside to a file inside registers the target"),
    pytest.param({"sources": {ROOT / "docs" / "bin.md": BINARY}}, AddDocument(ROOT, Path("docs/bin.md"), None),
                 Tracked(a_doc_detail(_new("docs/bin.md", content_hash=BINARY_HASH), content="ok ��")),
                 id="non-utf-8 bytes, the hash of the raw bytes (brd test_documents.py:120)"),
    pytest.param({"documents": ((HOME.id, a_doc(source_path="docs/ä.md")),), "sources": {ROOT / "docs" / "Ä.md": NOTES}},
                 AddDocument(ROOT, Path("docs/Ä.md"), None), Tracked(a_doc_detail(_new("docs/Ä.md"))),
                 id="a stem differing only by non-ascii case is another name"),
    pytest.param({"documents": ((AWAY.id, a_doc(DA_ID)),), "sources": NOTES_AT}, AddDocument(ROOT, Path("docs/notes.md"), None),
                 Tracked(a_doc_detail(_new("docs/notes.md"))),
                 id="another project's path and stem do not count (brd test_project_scope.py:672)"),
    pytest.param({}, AddDocument(Path("/elsewhere"), Path("a.md"), None), Outside("/elsewhere"),
                 id="outside every project"),
    pytest.param({"sources": {ELSEWHERE: NOTES}}, AddDocument(ROOT, ELSEWHERE, None), Escaped(str(ELSEWHERE), HOME_AT),
                 id="outside the root (brd test_documents.py:46)"),
    pytest.param({"sources": {REPO / "outside.md": NOTES}}, AddDocument(ROOT, Path("docs/../../outside.md"), None),
                 Escaped("docs/../../outside.md", HOME_AT), id="dot-dot out of the root, named as typed"),
    pytest.param({"sources": {REPO / "x.md": NOTES}}, AddDocument(ROOT / "src", Path("../../x.md"), None),
                 Escaped("../../x.md", HOME_AT), id="dot-dot out from a subdirectory"),
    pytest.param({"sources": {ELSEWHERE: NOTES}, "links": {ROOT / "docs" / "link.md": ELSEWHERE}},
                 AddDocument(ROOT, Path("docs/link.md"), None), Escaped("docs/link.md", HOME_AT),
                 id="a symlink inside to a file outside (brd test_documents.py:55)"),
    pytest.param({"sources": {ROOT / "notes.txt": NOTES}}, AddDocument(ROOT, Path("notes.txt"), None), Plain("notes.txt"),
                 id="not markdown (brd test_cli_docs.py:27)"),
    pytest.param({"sources": {ROOT / "README": NOTES}}, AddDocument(ROOT, Path("README"), None), Plain("README"), id="no suffix"),
    pytest.param({}, AddDocument(ROOT, Path("ghost.md"), None), Sourceless("ghost.md"), id="an absent file"),
    pytest.param({"documents": D1_HOME, "sources": NOTES_AT}, AddDocument(ROOT, Path("docs/notes.md"), None),
                 Taken("docs/notes.md", D1_ID), id="same path, checked before the stem (brd test_documents.py:70)"),
    pytest.param({"documents": D1_HOME, "sources": {ROOT / "other" / "Notes.md": NOTES}}, AddDocument(ROOT, Path("other/Notes.md"), None),
                 Ambiguous("Notes", "docs/notes.md"), id="same stem in another ascii case"),
    pytest.param({"documents": D1_HOME, "sources": {ROOT / "docs" / "notes.txt": NOTES}}, AddDocument(ROOT, Path("docs/notes.txt"), None),
                 Plain("docs/notes.txt"), id="the path rules before uniqueness"),
    pytest.param({"documents": D1_HOME}, AddDocument(ROOT, Path("other/notes.md"), None), Sourceless("other/notes.md"),
                 id="an absent file before uniqueness"),
    pytest.param({"sources": A_AT}, AddDocument(ROOT, Path("docs/a.md"), None, ("design", "#WIP")),
                 Tracked(a_doc_detail(_new("docs/a.md"), tags=("design", "wip"))),
                 id="tags normalised and sorted (brd test_documents.py:40, test_cli_docs.py:21)"),
    pytest.param({"sources": A_AT}, AddDocument(ROOT, Path("docs/a.md"), None, ("x", "X", "#x")),
                 Tracked(a_doc_detail(_new("docs/a.md"), tags=("x",))), id="one tag in three spellings is stored once"),
    pytest.param({"sources": A_AT}, AddDocument(ROOT, Path("docs/a.md"), None, ("bad tag",)), Malformed("bad tag"),
                 id="an invalid tag, the raw value kept (brd test_documents.py:78)"),
    pytest.param({"sources": A_AT}, AddDocument(ROOT, Path("docs/a.md"), None, ("good", "bad tag")), Malformed("bad tag"),
                 id="the first refused tag after a valid one"),
    pytest.param({"sources": {ROOT / "notes.txt": NOTES}}, AddDocument(ROOT, Path("notes.txt"), None, ("bad tag",)),
                 Plain("notes.txt"), id="the path rules before the tags"),
    pytest.param({"documents": D1_HOME, "sources": NOTES_AT}, AddDocument(ROOT, Path("docs/notes.md"), None, ("bad tag",)),
                 Taken("docs/notes.md", D1_ID), id="uniqueness before the tags"),
    pytest.param({}, AddDocument(Path("/elsewhere"), Path("a.md"), None, ("bad tag",)), Outside("/elsewhere"),
                 id="the current project before the tags"),
])
def test_add_document(given, when, then):
    assert controller(**given).add_document(when) == then


def test_an_added_document_is_backed_up_and_listed():
    wiring = wired(sources=A_AT)
    wiring.board.add_document(AddDocument(ROOT, Path("docs/a.md"), None))
    assert (_backups(), wiring.board.list_documents(ListDocuments(ROOT, False))) == (
        {NEW: NOTES}, Catalogued((a_doc_detail(_new("docs/a.md")),)))


@pytest.mark.parametrize("given, when, kept", [
    pytest.param({"sources": {ELSEWHERE: NOTES}}, AddDocument(ROOT, ELSEWHERE, None), (), id="outside the root"),
    pytest.param({"sources": {ROOT / "notes.txt": NOTES}}, AddDocument(ROOT, Path("notes.txt"), None), (), id="not markdown"),
    pytest.param({}, AddDocument(ROOT, Path("ghost.md"), None), (), id="an absent file"),
    pytest.param({"documents": D1_HOME, "sources": NOTES_AT}, AddDocument(ROOT, Path("docs/notes.md"), None), (a_doc(),),
                 id="same path"),
    pytest.param({"documents": D1_HOME, "sources": {ROOT / "other" / "Notes.md": NOTES}}, AddDocument(ROOT, Path("other/Notes.md"), None),
                 (a_doc(),), id="same stem"),
    pytest.param({"sources": A_AT}, AddDocument(ROOT, Path("docs/a.md"), None, ("good", "bad tag")), (),
                 id="an invalid tag (brd test_documents.py:78)"),
])
def test_a_refused_add_stores_no_document_and_no_backup(given, when, kept):
    wiring = wired(**given)
    wiring.board.add_document(when)
    assert (wiring.app.ports.board.documents.in_project(HOME.id), _backups(), _stored_tags(wiring)) == (kept, {}, set())


def test_an_added_documents_tags_are_stored_for_it():
    wiring = wired(sources=A_AT)
    wiring.board.add_document(AddDocument(ROOT, Path("docs/a.md"), None, ("design", "#WIP")))
    assert _stored_tags(wiring) == {(NEW, "design"), (NEW, "wip")}


LATER_AT = {ROOT / "docs" / "later.md": NOTES}
DESIGN_NOTES = {"cards": ((HOME.id, a_card(C1_ID, description="see [[Design Notes]]")),),
                "sources": {ROOT / "docs" / "design notes.md": NOTES}}
NAMED_ELSEWHERE = {"cards": ((HOME.id, a_card(C1_ID)),), "issues": ((HOME.id, an_issue_value(I1_ID, body="read [[later]]")),),
                   "comments": (a_comment(entity_id=C1_ID, body="and [[LATER.md]]"),), "sources": LATER_AT}


@pytest.mark.parametrize("given, path, rows", [
    pytest.param(DESIGN_NOTES, "docs/design notes.md", {(C1_ID, NEW, "link")},
                 id="a link written before the document resolves once it is added (brd test_documents.py:127)"),
    pytest.param({"documents": D1_HOME, "backups": {D1_ID: b"see [[Later]]"}, "sources": LATER_AT}, "docs/later.md",
                 {(D1_ID, NEW, "link")}, id="a document whose backup names the stem is rescanned (brd test_refs.py:131)"),
    pytest.param(NAMED_ELSEWHERE, "docs/later.md", {(I1_ID, NEW, "link"), (C1_ID, NEW, "link")},
                 id="an issue body and a comment naming the stem are rescanned"),
    pytest.param({"cards": ((AWAY.id, a_card(F1_ID, description="[[later]]")),), "sources": LATER_AT}, "docs/later.md", set(),
                 id="another project's text naming the stem is not rescanned (brd test_project_scope.py:820)"),
    pytest.param({"cards": ((HOME.id, a_card(C1_ID, description="nothing")),), "refs": ((C1_ID, GHOST, "link"),), "sources": LATER_AT},
                 "docs/later.md", {(C1_ID, GHOST, "link")}, id="a text not naming the stem is not rescanned, its stale row kept"),
    pytest.param({"cards": ((HOME.id, a_card(C1_ID)),), "sources": {ROOT / "docs" / "later.md": f"see [[{C1_ID}]]".encode()}},
                 "docs/later.md", {(NEW, C1_ID, "link")}, id="the added document's own links are its references"),
    pytest.param({"sources": {ROOT / "docs" / "later.md": b"see [[later]]"}}, "docs/later.md", set(),
                 id="a link to its own stem is not stored"),
])
def test_adding_a_document_reindexes_it_and_the_texts_mentioning_its_stem(given, path, rows):
    wiring = wired(**given)
    wiring.board.add_document(AddDocument(ROOT, Path(path), None))
    assert _stored_rows(wiring) == rows
