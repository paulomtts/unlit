"""Use case: list the current project's documents, each synced with its source first."""
import hashlib
from pathlib import Path

import pytest

from tests.fakes.edges import DATA, REPO
from tests.modules.board.application.wired import ROOT, Wired, controller, wired
from tests.modules.board.builders import (
    AWAY,
    C1_ID,
    D1_ID,
    D2_ID,
    D3_ID,
    DA_ID,
    GHOST,
    HOME,
    LATER,
    NOTES,
    NOW,
    a_card,
    a_doc,
    a_doc_detail,
)
from unlit.modules.board.contract import Catalogued, Escaped, ListDocuments, Malformed, Outside

STAMP = NOW.isoformat()
CHANGED = b"# New\n"
CHANGED_HASH = hashlib.sha256(CHANGED).hexdigest()
OLD_BYTES = b"# Old\n"
NOTES_PATH = ROOT / "docs" / "notes.md"
NOTES_AT = {NOTES_PATH: NOTES}
KEPT = {D1_ID: NOTES}
D1_HOME = ((HOME.id, a_doc()),)
A = a_doc(D1_ID, "docs/a.md")
B = a_doc(D2_ID, "docs/b.md")
LATE_A = a_doc(D1_ID, "docs/a.md", created_at=LATER)
BOTH_AT = {ROOT / "docs" / "a.md": NOTES, ROOT / "docs" / "b.md": NOTES}
BOTH_KEPT = {D1_ID: NOTES, D2_ID: NOTES}
TWO = a_doc(D2_ID, "docs/two.md")
THREE = a_doc(D3_ID, "docs/three.md")
TRIO = ((HOME.id, a_doc()), (HOME.id, TWO), (HOME.id, THREE))
REVISED = a_doc(content_hash=CHANGED_HASH, updated_at=STAMP)
OUT = REPO / "outside.md"
HOME_AT = str(ROOT.resolve())
ESCAPING = ((HOME.id, a_doc(source_path="../outside.md")),)
AB = {"documents": ((HOME.id, A), (HOME.id, B)), "sources": BOTH_AT, "backups": BOTH_KEPT,
      "tags": ((D1_ID, "x"), (D1_ID, "y"), (D2_ID, "x"))}


def _backups() -> dict[str, bytes]:
    folder = DATA / "unlit" / "docs"
    if not folder.exists():
        return {}
    return {p.stem: p.read_bytes() for p in folder.iterdir() if p.is_file()}


def _stored_rows(wiring: Wired) -> set[tuple[str, str, str]]:
    refs = wiring.app.ports.board.refs
    both = {**refs.outgoing_in(HOME.id), **refs.outgoing_in(AWAY.id)}
    return {(src, ref.id, ref.origin) for src, made in both.items() for ref in made}


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"documents": ((HOME.id, B), (HOME.id, A)), "sources": BOTH_AT, "backups": BOTH_KEPT}, ListDocuments(ROOT, False),
                 Catalogued((a_doc_detail(A), a_doc_detail(B))), id="same created_at: by source_path (brd test_cli_docs.py:33)"),
    pytest.param({"documents": ((HOME.id, LATE_A), (HOME.id, B)), "sources": BOTH_AT, "backups": BOTH_KEPT}, ListDocuments(ROOT, False),
                 Catalogued((a_doc_detail(B), a_doc_detail(LATE_A))), id="by created_at first"),
    pytest.param({"documents": D1_HOME, "sources": NOTES_AT, "backups": KEPT}, ListDocuments(ROOT, False),
                 Catalogued((a_doc_detail(a_doc()),)), id="ok, updated_at unchanged (brd test_documents.py:86)"),
    pytest.param({"documents": D1_HOME, "sources": {NOTES_PATH: CHANGED}, "backups": KEPT}, ListDocuments(ROOT, False),
                 Catalogued((a_doc_detail(REVISED, "updated", "# New\n"),)),
                 id="updated on change, the new hash and time (brd test_documents.py:91)"),
    pytest.param({"documents": D1_HOME, "sources": NOTES_AT}, ListDocuments(ROOT, False),
                 Catalogued((a_doc_detail(a_doc(), "updated"),)),
                 id="updated when only the backup is gone, updated_at unchanged (brd test_documents.py:104)"),
    pytest.param({"documents": D1_HOME, "backups": {D1_ID: OLD_BYTES}}, ListDocuments(ROOT, False),
                 Catalogued((a_doc_detail(a_doc(), "missing", "# Old\n"),)), id="missing: the backup's text (brd test_documents.py:96)"),
    pytest.param({"documents": D1_HOME}, ListDocuments(ROOT, False), Catalogued((a_doc_detail(a_doc(), "lost", None),)),
                 id="lost: no content (brd test_documents.py:99)"),
    pytest.param({"documents": TRIO, "sources": NOTES_AT, "backups": {D1_ID: NOTES, D2_ID: OLD_BYTES}}, ListDocuments(ROOT, True),
                 Catalogued((a_doc_detail(THREE, "lost", None), a_doc_detail(TWO, "missing", "# Old\n"))),
                 id="missing only keeps the missing and the lost (brd test_cli_docs.py:40)"),
    pytest.param({"documents": D1_HOME, "sources": NOTES_AT, "backups": KEPT}, ListDocuments(ROOT, True), Catalogued(()),
                 id="missing only, none gone"),
    pytest.param({}, ListDocuments(ROOT, False), Catalogued(()), id="no documents"),
    pytest.param({"documents": ((HOME.id, a_doc()), (AWAY.id, a_doc(DA_ID))), "sources": {NOTES_PATH: CHANGED},
                  "backups": {D1_ID: NOTES, DA_ID: NOTES}}, ListDocuments(ROOT, False),
                 Catalogued((a_doc_detail(REVISED, "updated", "# New\n"),)), id="only this project's (brd test_project_scope.py:660)"),
    pytest.param({}, ListDocuments(Path("/elsewhere"), False), Outside("/elsewhere"), id="outside every project"),
    pytest.param({"documents": ESCAPING, "sources": {OUT: CHANGED}, "backups": KEPT}, ListDocuments(ROOT, False),
                 Escaped("../outside.md", HOME_AT), id="a stored path escaping the root (brd test_documents.py:236)"),
    pytest.param({"documents": ((HOME.id, a_doc(source_path="docs/../../outside.md")),)}, ListDocuments(ROOT, False),
                 Escaped("docs/../../outside.md", HOME_AT), id="a stored path climbing out through docs"),
    pytest.param(AB, ListDocuments(ROOT, False, ("x", "y")), Catalogued((a_doc_detail(A, tags=("x", "y")),)),
                 id="every wanted tag must be held (brd test_cli_docs.py:36)"),
    pytest.param(AB, ListDocuments(ROOT, False, ("X",)), Catalogued((a_doc_detail(A, tags=("x", "y")), a_doc_detail(B, tags=("x",)))),
                 id="a wanted tag is normalised"),
    pytest.param(AB, ListDocuments(ROOT, False), Catalogued((a_doc_detail(A, tags=("x", "y")), a_doc_detail(B, tags=("x",)))),
                 id="no tag wanted keeps all, each with its tags"),
    pytest.param(AB, ListDocuments(ROOT, False, ("z",)), Catalogued(()), id="a tag nobody holds"),
    pytest.param({"documents": TRIO, "sources": NOTES_AT, "backups": {D1_ID: NOTES, D2_ID: OLD_BYTES},
                  "tags": ((D1_ID, "x"), (D2_ID, "x"))},
                 ListDocuments(ROOT, True, ("x",)), Catalogued((a_doc_detail(TWO, "missing", "# Old\n", tags=("x",)),)),
                 id="missing and a tag, both filters"),
    pytest.param({"documents": ((HOME.id, a_doc()), (AWAY.id, a_doc(DA_ID))), "sources": NOTES_AT, "backups": {D1_ID: NOTES, DA_ID: NOTES},
                  "tags": ((DA_ID, "t"),)}, ListDocuments(ROOT, False, ("t",)), Catalogued(()),
                 id="another project's tagged document is never listed (brd test_cli_leak_guard.py:182)"),
    pytest.param({"documents": D1_HOME, "sources": NOTES_AT, "backups": KEPT}, ListDocuments(ROOT, False, ("bad tag",)),
                 Malformed("bad tag"), id="an invalid tag (brd test_cli_docs.py:44)"),
    pytest.param({"documents": ESCAPING, "sources": {OUT: CHANGED}, "backups": KEPT},
                 ListDocuments(ROOT, False, ("bad tag",)), Malformed("bad tag"), id="the tags before the sync"),
    pytest.param({}, ListDocuments(Path("/elsewhere"), False, ("bad tag",)), Outside("/elsewhere"),
                 id="the current project before the tags"),
])
def test_list_documents(given, when, then):
    assert controller(**given).list_documents(when) == then


@pytest.mark.parametrize("given, documents, backups", [
    pytest.param({"documents": D1_HOME, "sources": {NOTES_PATH: CHANGED}, "backups": KEPT}, (REVISED,), {D1_ID: CHANGED},
                 id="a changed source rewrites the backup and stores its hash (brd test_documents.py:91)"),
    pytest.param({"documents": D1_HOME, "sources": NOTES_AT}, (a_doc(),), KEPT, id="a backup gone is written again, the row kept"),
    pytest.param({"documents": D1_HOME, "backups": {D1_ID: OLD_BYTES}}, (a_doc(),), {D1_ID: OLD_BYTES}, id="missing writes nothing"),
    pytest.param({"documents": D1_HOME}, (a_doc(),), {}, id="lost writes nothing"),
    pytest.param({"documents": ESCAPING, "sources": {OUT: CHANGED}, "backups": KEPT},
                 (a_doc(source_path="../outside.md"),), KEPT, id="an escaping path leaves its backup (brd test_documents.py:236)"),
])
def test_a_sync_writes_only_what_its_state_calls_for(given, documents, backups):
    wiring = wired(**given)
    wiring.board.list_documents(ListDocuments(ROOT, False))
    assert (wiring.app.ports.board.documents.in_project(HOME.id), _backups()) == (documents, backups)


def test_another_projects_document_and_backup_are_untouched():
    wiring = wired(documents=((HOME.id, a_doc()), (AWAY.id, a_doc(DA_ID))), sources={NOTES_PATH: CHANGED}, backups={DA_ID: NOTES})
    wiring.board.list_documents(ListDocuments(ROOT, False))
    assert (wiring.app.ports.board.documents.in_project(AWAY.id), _backups()) == ((a_doc(DA_ID),), {D1_ID: CHANGED, DA_ID: NOTES})


def test_a_refusal_stops_the_sync_and_what_was_synced_before_it_stays():
    wiring = wired(documents=((HOME.id, a_doc()), (HOME.id, a_doc(D2_ID, "../outside.md", created_at=LATER))),
                   sources={NOTES_PATH: CHANGED}, backups=KEPT)
    assert (wiring.board.list_documents(ListDocuments(ROOT, False)), _backups()) == (
        Escaped("../outside.md", HOME_AT), {D1_ID: CHANGED})


def test_a_second_list_after_an_update_reads_ok():
    wiring = wired(documents=D1_HOME, sources={NOTES_PATH: CHANGED}, backups=KEPT)
    wiring.board.list_documents(ListDocuments(ROOT, False))
    assert wiring.board.list_documents(ListDocuments(ROOT, False)) == Catalogued((a_doc_detail(REVISED, "ok", "# New\n"),))


def test_an_invalid_tag_filter_syncs_nothing():
    wiring = wired(documents=D1_HOME, sources={NOTES_PATH: CHANGED}, backups=KEPT)
    wiring.board.list_documents(ListDocuments(ROOT, False, ("bad tag",)))
    assert (wiring.app.ports.board.documents.in_project(HOME.id), _backups()) == ((a_doc(),), KEPT)


LINKING = f"see [[{C1_ID}]]".encode()
STALE = ((D1_ID, GHOST, "link"),)


@pytest.mark.parametrize("given, rows", [
    pytest.param({"sources": {NOTES_PATH: LINKING}, "backups": KEPT}, {(D1_ID, C1_ID, "link")},
                 id="a source edited to link a card is reindexed (brd test_documents.py:111)"),
    pytest.param({"sources": {NOTES_PATH: b"ok \xff\xfe " + LINKING}, "backups": KEPT}, {(D1_ID, C1_ID, "link")},
                 id="a source not in utf-8 is reindexed, read with replacement (brd test_documents.py:119)"),
    pytest.param({"sources": NOTES_AT, "refs": STALE}, set(STALE),
                 id="a missing backup rewritten with an unchanged hash reindexes nothing"),
    pytest.param({"sources": NOTES_AT, "backups": KEPT, "refs": STALE}, set(STALE), id="an unchanged source reindexes nothing"),
    pytest.param({"backups": KEPT, "refs": STALE}, set(STALE), id="a missing source reindexes nothing"),
])
def test_listing_documents_reindexes_each_whose_source_changed(given, rows):
    wiring = wired(cards=((HOME.id, a_card(C1_ID)),), documents=D1_HOME, **given)
    wiring.board.list_documents(ListDocuments(ROOT, False))
    assert _stored_rows(wiring) == rows
