"""Use case: export the current project, or with `everything` every registered project, as one snapshot entry per
project, each project's documents synced first."""
import hashlib
from pathlib import Path

import pytest

from tests.fakes.edges import DATA, REPO
from tests.modules.board.application.wired import AWAY_RECORD, AWAY_ROOT, HOME_RECORD, ROOT, controller, wired
from tests.modules.board.builders import (
    AWAY,
    C1_ID,
    C2_ID,
    C3_ID,
    D1_ID,
    DA_ID,
    GHOST,
    HOME,
    I1_ID,
    IA_ID,
    LATER,
    M1_ID,
    M2_ID,
    MA_ID,
    NOTES,
    NOW,
    a_card,
    a_comment,
    a_doc,
    a_doc_detail,
    an_issue_value,
)
from unlit.modules.board.contract import (
    Blocker,
    CardTree,
    EntityTag,
    Escaped,
    ExportBoard,
    Exported,
    Outside,
    ProjectRecord,
    ProjectSnapshot,
    StoredRef,
)

STAMP = NOW.isoformat()
CHANGED = b"# New\n"
CHANGED_HASH = hashlib.sha256(CHANGED).hexdigest()
OLD_BYTES = b"# Old\n"
M3_ID = "e9e9e9e9-e9e9-4e9e-8e9e-e9e9e9e9e9e9"
NOTES_PATH = ROOT / "docs" / "notes.md"
FAR_PATH = AWAY_ROOT / "docs" / "notes.md"
OUT = REPO / "outside.md"
HOME_AT = str(ROOT.resolve())
AWAY_AT = str(AWAY_ROOT.resolve())
PARENT = a_card(C1_ID)
CHILD = a_card(C2_ID, parent_id=C1_ID)
FAR = a_card(C3_ID)
ISSUE = an_issue_value()
NOTE = a_comment()
FULL = {"cards": ((HOME.id, PARENT), (HOME.id, CHILD)), "issues": ((HOME.id, ISSUE),), "documents": ((HOME.id, a_doc()),),
        "sources": {NOTES_PATH: NOTES}, "backups": {D1_ID: NOTES}, "tags": ((D1_ID, "design"),), "comments": (NOTE,),
        "refs": ((C1_ID, I1_ID, "explicit"),)}


def _backups() -> dict[str, bytes]:
    folder = DATA / "unlit" / "docs"
    if not folder.exists():
        return {}
    return {p.stem: p.read_bytes() for p in folder.iterdir() if p.is_file()}


def _tree(card, children=()) -> CardTree:
    return CardTree(card=card, status="todo", blockers=(), children=children)


def _snapshot(record: ProjectRecord, cards=(), issues=(), documents=(), comments=(), tags=(), refs=()) -> ProjectSnapshot:
    return ProjectSnapshot(project=record, cards=cards, issues=issues, documents=documents, comments=comments, tags=tags,
                           refs=refs)


@pytest.mark.parametrize("given, when, then", [
    pytest.param(FULL, ExportBoard(ROOT, False),
                 Exported((_snapshot(HOME_RECORD, (_tree(PARENT, (_tree(CHILD),)),), (ISSUE,), (a_doc_detail(a_doc(), tags=("design",)),),
                                     (NOTE,), (EntityTag(D1_ID, "design"),), (StoredRef(C1_ID, I1_ID, "explicit"),)),)),
                 id="one entry of the current project (brd test_snapshot.py:62)"),
    pytest.param({}, ExportBoard(ROOT, False), Exported((_snapshot(HOME_RECORD),)), id="an empty project (brd test_snapshot.py:77)"),
    pytest.param({"cards": ((HOME.id, PARENT), (AWAY.id, FAR))}, ExportBoard(ROOT, True),
                 Exported((_snapshot(HOME_RECORD, (_tree(PARENT),)), _snapshot(AWAY_RECORD, (_tree(FAR),)))),
                 id="every project in the registry's order, each with its own (brd test_snapshot.py:324)"),
    pytest.param({}, ExportBoard(Path("/elsewhere"), True), Exported((_snapshot(HOME_RECORD), _snapshot(AWAY_RECORD))),
                 id="every project from outside every project (brd test_snapshot.py:354)"),
    pytest.param({"registered": ()}, ExportBoard(Path("/elsewhere"), True), Exported(()),
                 id="no registered project (brd test_snapshot.py:366)"),
    pytest.param({"registered": (AWAY_RECORD,)}, ExportBoard(ROOT, False), Outside(str(ROOT)),
                 id="outside every project (brd test_snapshot.py:363)"),
    pytest.param({"documents": ((HOME.id, a_doc(source_path="../outside.md")),), "sources": {OUT: CHANGED}},
                 ExportBoard(ROOT, False), Escaped("../outside.md", HOME_AT),
                 id="a stored path escaping the root (brd documents.py:175)"),
    pytest.param({"documents": ((AWAY.id, a_doc(DA_ID, source_path="../outside.md")),)},
                 ExportBoard(Path("/elsewhere"), True), Escaped("../outside.md", AWAY_AT),
                 id="with everything, one escaping path refuses the whole export"),
])
def test_export_board(given, when, then):
    assert controller(**given).export(when) == then


def test_a_tree_carries_each_cards_derived_status_and_its_blockers():
    board = controller(cards=((HOME.id, PARENT), (HOME.id, CHILD)), issues=((HOME.id, ISSUE),), edges=((C2_ID, I1_ID),))
    held = CardTree(CHILD, "blocked", (Blocker(I1_ID, "issue", HOME, "t", "open", False),), ())
    assert board.export(ExportBoard(ROOT, False)) == Exported((_snapshot(HOME_RECORD, (_tree(PARENT, (held,)),), (ISSUE,)),))


def test_a_tree_keeps_a_blocker_of_another_project_and_one_that_is_no_entity_ascending():
    board = controller(cards=((HOME.id, PARENT), (AWAY.id, FAR)), edges=((C1_ID, C3_ID), (C1_ID, GHOST)))
    mine, theirs = board.export(ExportBoard(ROOT, True)).snapshots
    top = mine.cards[0]
    assert (top.status, [blocker.id for blocker in top.blockers], theirs.cards) == ("blocked", [GHOST, C3_ID], (_tree(FAR),))


def test_an_entry_holds_only_what_its_project_owns():
    board = controller(
        cards=((HOME.id, PARENT), (AWAY.id, FAR)),
        issues=((HOME.id, ISSUE), (AWAY.id, an_issue_value(IA_ID))),
        documents=((HOME.id, a_doc()), (AWAY.id, a_doc(DA_ID))),
        sources={NOTES_PATH: NOTES},
        backups={D1_ID: NOTES},
        comments=(a_comment(M1_ID, created_at=LATER), a_comment(M3_ID), a_comment(M2_ID, entity_id=I1_ID),
                  a_comment(MA_ID, entity_id=C3_ID)),
        tags=((D1_ID, "b"), (D1_ID, "a"), (C1_ID, "x"), (DA_ID, "z")),
        refs=((C1_ID, IA_ID, "explicit"), (C1_ID, D1_ID, "link"), (I1_ID, C1_ID, "explicit"), (C3_ID, C1_ID, "explicit")),
    )
    result = board.export(ExportBoard(ROOT, False))
    entry = result.snapshots[0]
    assert (len(result.snapshots), [tree.card.id for tree in entry.cards], [issue.id for issue in entry.issues],
            [detail.document.id for detail in entry.documents], [comment.id for comment in entry.comments], entry.tags, entry.refs) == (
        1, [C1_ID], [I1_ID], [D1_ID], [M3_ID, M2_ID, M1_ID],
        (EntityTag(C1_ID, "x"), EntityTag(D1_ID, "a"), EntityTag(D1_ID, "b")),
        (StoredRef(I1_ID, C1_ID, "explicit"), StoredRef(C1_ID, IA_ID, "explicit")))


@pytest.mark.parametrize("everything, far", [
    pytest.param(False, a_doc(DA_ID), id="a plain export leaves another project's document as stored (brd test_project_scope.py:731)"),
    pytest.param(True, a_doc(DA_ID, content_hash=CHANGED_HASH, updated_at=STAMP), id="everything syncs every project's documents"),
])
def test_each_exported_projects_documents_are_synced_before_its_entry_is_read(everything, far):
    wiring = wired(documents=((HOME.id, a_doc()), (AWAY.id, a_doc(DA_ID))), sources={NOTES_PATH: CHANGED, FAR_PATH: CHANGED},
                   backups={D1_ID: NOTES, DA_ID: NOTES})
    mine = wiring.board.export(ExportBoard(ROOT, everything)).snapshots[0].documents[0]
    assert ((mine.document, mine.state, mine.content), _backups()[D1_ID], wiring.app.ports.board.documents.get(DA_ID)) == (
        (a_doc(content_hash=CHANGED_HASH, updated_at=STAMP), "updated", "# New\n"), CHANGED, far)


@pytest.mark.parametrize("backups, state, content", [
    pytest.param({D1_ID: OLD_BYTES}, "missing", "# Old\n", id="the backup's text when the source is gone (brd test_snapshot.py:372)"),
    pytest.param({}, "lost", None, id="no content when the backup is gone too"),
])
def test_a_document_whose_source_is_gone_exports_its_backup_and_keeps_its_hash(backups, state, content):
    wiring = wired(documents=((HOME.id, a_doc()),), backups=backups)
    mine = wiring.board.export(ExportBoard(ROOT, False)).snapshots[0].documents[0]
    assert ((mine.document, mine.state, mine.content), wiring.app.ports.board.documents.get(D1_ID)) == ((a_doc(), state, content), a_doc())
