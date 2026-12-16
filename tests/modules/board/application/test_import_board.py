"""Use case: import a one-project snapshot into the current project, or into the working directory registered as a new
project when it is in none, everything checked before anything is written and the links rebuilt after."""
import json
from pathlib import Path

import pytest

from tests.fakes.edges import DATA, REPO, SANDBOX
from tests.modules.board.application.wired import AWAY_RECORD, AWAY_ROOT, HOME_RECORD, ROOT, Wired, controller, wired
from tests.modules.board.builders import (
    AN_ID,
    AWAY,
    C1_ID,
    C2_ID,
    C3_ID,
    D1_ID,
    D2_ID,
    D3_ID,
    GHOST,
    HOME,
    I1_ID,
    I2_ID,
    K1_ID,
    LATER,
    M1_ID,
    M2_ID,
    NOW,
    OLD,
    a_card,
    a_comment,
    a_doc,
    an_issue_value,
)
from unlit.modules.board.contract import (
    Card,
    Comment,
    Corrupt,
    Held,
    ImportBoard,
    Imported,
    ImportedProject,
    ImportReport,
    Inconsistent,
    Issue,
    Occupied,
    Owned,
    Owner,
    ProjectRecord,
    Removed,
    Repeated,
    Replacement,
    Rootless,
    Unreadable,
)

FILE = SANDBOX / "s.json"
FRESH = REPO / "fresh"
SOURCE_ROOT = str(REPO / "source")
OTHER_ROOT = str(REPO / "other")
SOURCE_ID = "5e5e5e5e-5e5e-45e5-85e5-5e5e5e5e5e5e"
SOURCE = {"id": SOURCE_ID, "name": "source", "root_path": SOURCE_ROOT, "created_at": LATER}
OTHER_ID = "5f5f5f5f-5f5f-45f5-85f5-5f5f5f5f5f5f"
OTHER = {"id": OTHER_ID, "name": "other", "root_path": OTHER_ROOT, "created_at": OLD}
SOURCE_RECORD = ProjectRecord(SOURCE_ID, "source", SOURCE_ROOT, LATER)
OTHER_RECORD = ProjectRecord(OTHER_ID, "other", OTHER_ROOT, OLD)
BOTH = ImportBoard(ROOT, FILE, (HOME.id, AWAY.id))
ZERO = Removed(0, 0, 0, 0)
UNKNOWN = "expected a `brd export` object or a `brd tree` snapshot list"


def _node(card_id: str, children=(), title: str = "t", status: str = "todo", blocked_by=(), description: str | None = None) -> dict:
    return {"id": card_id, "title": title, "description": description, "status": status, "blocked_by": list(blocked_by),
            "created_at": OLD, "updated_at": LATER, "children": list(children)}


def _issue(issue_id: str = I1_ID, **more) -> dict:
    return {"id": issue_id, "title": "Bug", "body": None, "status": "open", "close_reason": None, "created_at": OLD,
            "updated_at": LATER, **more}


def _document(document_id: str = D1_ID, source_path: str = "docs/notes.md", content: str | None = "# Notes\n", **more) -> dict:
    return {"id": document_id, "title": "Notes", "source_path": source_path, "content": content, "content_hash": "stale",
            "created_at": OLD, "updated_at": LATER, **more}


def _comment(comment_id: str = M1_ID, entity_id: str = C1_ID, body: str = "a note", created_at: str = OLD) -> dict:
    return {"id": comment_id, "entity_id": entity_id, "author": "claude", "body": body, "created_at": created_at}


def _entry(project: dict = SOURCE, cards=(), issues=(), documents=(), comments=(), tags=(), refs=()) -> dict:
    return {"project": dict(project), "cards": list(cards), "issues": list(issues), "documents": list(documents),
            "comments": list(comments), "tags": list(tags), "refs": list(refs)}


def _v2(*entries: dict) -> dict:
    return {"brd_export": 2, "projects": list(entries)}


def _json(snapshot: object) -> dict[Path, bytes]:
    return {FILE: json.dumps(snapshot).encode()}


def _given(entry: dict, **more) -> dict:
    return {"sources": _json(_v2(entry)), **more}


def _report(project: ProjectRecord, registered: bool, cards: int = 0, issues: int = 0, documents: int = 0, comments: int = 0,
            not_found: int = 0, removed: Removed = ZERO) -> ImportReport:
    imported = cards + issues + documents
    line = ImportedProject(project, registered, imported, cards, issues, documents, comments, removed)
    return ImportReport(imported, cards, issues, documents, comments, (line,), not_found)


def _load(entry: dict, when: ImportBoard = ImportBoard(ROOT, FILE), **given):
    board = wired(sources=_json(_v2(entry)), **given)
    return board, board.board.load(when)


def _load_all(entries, when: ImportBoard = ImportBoard(ROOT, FILE), **given):
    board = wired(sources=_json(_v2(*entries)), **given)
    return board, board.board.load(when)


def _line(project: ProjectRecord, registered: bool, cards: int = 0, removed: Removed = ZERO) -> ImportedProject:
    return ImportedProject(project, registered, cards, cards, 0, 0, 0, removed)


BLOCKED = _entry(cards=[_node(C1_ID, blocked_by=[C2_ID])], refs=[{"src_id": C1_ID, "dst_id": C2_ID}])
BLOCKER = _entry(project=OTHER, cards=[_node(C2_ID)])
FULL = _entry(cards=[_node(C1_ID, [_node(C2_ID)])], issues=[_issue()], documents=[_document()], comments=[_comment()])
HELD = ((HOME.id, a_card(C3_ID)),)
AGREED = ImportBoard(ROOT, FILE, (HOME.id,))
FULL_ADDED = Removed(2, 1, 1, 1)
GHOST_NOTE = _comment(M2_ID, GHOST)
REFUSED = _entry(cards=[_node(C1_ID, [_node(C2_ID)])], issues=[_issue()], documents=[_document()], comments=[_comment(), GHOST_NOTE])


@pytest.mark.parametrize("given, when, then", [
    pytest.param(_given(FULL), ImportBoard(ROOT, FILE), Imported(_report(HOME_RECORD, False, 2, 1, 1, 1)),
                 id="a snapshot lands in the empty current project (brd test_snapshot.py:634)"),
    pytest.param(_given(_entry()), ImportBoard(FRESH, FILE),
                 Imported(_report(ProjectRecord(SOURCE_ID, "source", str(FRESH), LATER), True)),
                 id="from a folder in no project it registers the folder with the recorded id (brd test_snapshot.py:499)"),
    pytest.param(_given(_entry(project={**SOURCE, "id": HOME.id})), ImportBoard(FRESH, FILE),
                 Imported(_report(ProjectRecord(str(AN_ID), "source", str(FRESH), LATER), True)),
                 id="a recorded id already registered is replaced by a fresh one (brd test_snapshot.py:520)"),
    pytest.param({}, ImportBoard(ROOT, FILE), Unreadable(str(FILE), f"[Errno 2] No such file or directory: '{FILE}'"),
                 id="a missing file is unreadable (brd test_cli.py:724)"),
    pytest.param({"sources": _json({"hello": 1})}, ImportBoard(ROOT, FILE), Corrupt(UNKNOWN),
                 id="an unknown format is corrupt (brd test_snapshot.py:148)"),
    pytest.param(_given(_entry(cards=[_node(C1_ID), _node(C1_ID)])), ImportBoard(ROOT, FILE), Corrupt("snapshot contains duplicate ids"),
                 id="a repeated entity id is corrupt"),
    pytest.param(_given(REFUSED), ImportBoard(ROOT, FILE),
                 Inconsistent("FOREIGN KEY constraint failed"), id="a load the store refuses is inconsistent (brd test_snapshot.py:158)"),
    pytest.param(_given(_entry(cards=[_node(C3_ID)]), cards=((AWAY.id, a_card(C3_ID)),)), ImportBoard(ROOT, FILE), Owned(C3_ID, AWAY),
                 id="an entity id another project owns (brd test_snapshot.py:610)"),
    pytest.param(_given(FULL, cards=((AWAY.id, a_card(C3_ID)),), comments=(a_comment(M1_ID, C3_ID),)), ImportBoard(ROOT, FILE),
                 Repeated(M1_ID, AWAY), id="a comment id stored on another project's entity"),
    pytest.param(_given(FULL, cards=HELD, comments=(a_comment(M2_ID, C3_ID),)), ImportBoard(ROOT, FILE),
                 Occupied((Replacement(HOME_RECORD, Removed(1, 0, 0, 1), FULL_ADDED),)),
                 id="a current project holding a card and a comment on it, not agreed (brd test_snapshot.py:923, brd test_cli.py:712)"),
    pytest.param(_given(_entry(cards=[_node(C1_ID)]), cards=((HOME.id, a_card(C1_ID)),)), ImportBoard(ROOT, FILE),
                 Occupied((Replacement(HOME_RECORD, Removed(1, 0, 0, 0), Removed(1, 0, 0, 0)),)),
                 id="an id the current project owns itself is no clash: the project is not empty"),
    pytest.param(_given(FULL, cards=HELD), ImportBoard(ROOT, FILE, (AWAY.id,)),
                 Occupied((Replacement(HOME_RECORD, Removed(1, 0, 0, 0), FULL_ADDED),)),
                 id="agreeing to another project only is no agreement"),
    pytest.param(_given(_entry(cards=[_node(C1_ID), _node(C1_ID)]), cards=HELD), ImportBoard(ROOT, FILE),
                 Corrupt("snapshot contains duplicate ids"),
                 id="repeated ids are answered before a non-empty target (brd test_snapshot.py:1007)"),
    pytest.param(_given(_entry(documents=[_document(), _document(D2_ID, "other/NOTES.md")]), cards=HELD), ImportBoard(ROOT, FILE),
                 Corrupt("snapshot has two documents with stem NOTES"),
                 id="a repeated document stem is answered before a non-empty target (brd test_snapshot.py:1089)"),
    pytest.param(_given(_entry(documents=[_document(), _document(D2_ID)]), cards=HELD), ImportBoard(ROOT, FILE),
                 Corrupt("snapshot has two documents with path docs/notes.md"),
                 id="a repeated document path is answered before a non-empty target (brd test_snapshot.py:1089)"),
    pytest.param(_given(_entry(cards=[_node(C2_ID)]), cards=(*HELD, (AWAY.id, a_card(C2_ID)))), ImportBoard(ROOT, FILE),
                 Owned(C2_ID, AWAY), id="an id another project owns is answered before a non-empty target"),
    pytest.param(_given(_entry(cards=[{"id": C1_ID}]), cards=HELD), ImportBoard(ROOT, FILE),
                 Corrupt("malformed snapshot: KeyError: 'title'"), id="a malformed snapshot is answered before a non-empty target"),
    pytest.param({"sources": _json(_v2(_entry(project={**SOURCE, "root_path": str(AWAY_ROOT)}), _entry(project=OTHER)))},
                 ImportBoard(ROOT, FILE), Held(ProjectRecord(SOURCE_ID, "source", str(AWAY_ROOT), LATER), AWAY_RECORD),
                 id="a recorded root another project holds (brd test_snapshot.py:793)"),
    pytest.param({"sources": _json(_v2(_entry(), _entry(project=OTHER)))}, ImportBoard(ROOT, FILE), Rootless((SOURCE_RECORD, OTHER_RECORD)),
                 id="recorded roots with no folder (brd test_snapshot.py:743)"),
])
def test_import_board(given, when, then):
    assert controller(**given).load(when) == then


def test_a_project_the_import_registers_is_stored_as_the_report_names_it():
    board, result = _load(_entry(), ImportBoard(FRESH, FILE))
    record = ProjectRecord(SOURCE_ID, "source", str(FRESH), LATER)
    assert (board.app.ports.board.current.registered(), result.report.projects[0].project) == ((HOME_RECORD, AWAY_RECORD, record), record)


def test_from_a_subfolder_the_entry_lands_in_the_current_project_its_recorded_root_ignored():
    board, result = _load(_entry(cards=[_node(C1_ID)]), ImportBoard(ROOT / "src" / "deep", FILE))
    ports = board.app.ports.board
    assert (result, ports.current.registered(), ports.cards.owner(C1_ID)) == (
        Imported(_report(HOME_RECORD, False, 1)), (HOME_RECORD, AWAY_RECORD), HOME)


def test_every_record_is_stored_as_the_snapshot_holds_it_a_blocked_child_as_todo():
    child = _node(C2_ID, title="Child", status="blocked", blocked_by=[I1_ID], description="d")
    entry = _entry(cards=[_node(C1_ID, [child], title="Parent")],
                   issues=[_issue(body="b", status="closed", close_reason="wontfix")],
                   comments=[_comment(M2_ID, C1_ID, "second", LATER), _comment(M1_ID, I1_ID, "first")],
                   tags=[{"entity_id": I1_ID, "tag": "#Odd"}],
                   refs=[{"src_id": C1_ID, "dst_id": I1_ID, "origin": "explicit"}, {"src_id": C2_ID, "dst_id": GHOST, "origin": "link"}])
    board, _ = _load(entry)
    ports = board.app.ports.board
    assert (ports.cards.get(C1_ID), ports.cards.get(C2_ID), ports.cards.graph()[C2_ID].blocked_by, ports.issues.get(I1_ID)) == (
        Card(C1_ID, "Parent", None, "todo", None, OLD, LATER), Card(C2_ID, "Child", "d", "todo", C1_ID, OLD, LATER), (I1_ID,),
        Issue(I1_ID, "Bug", "b", "closed", "wontfix", OLD, LATER))
    stored = _stored_rows(board)
    assert (ports.comments.in_project(HOME.id), {(row.entity_id, row.tag) for row in ports.tags.in_project(HOME.id)},
            {row for row in stored if row[2] == "explicit"}, (C2_ID, GHOST, "link") in stored) == (
        (Comment(M1_ID, I1_ID, "claude", "first", OLD), Comment(M2_ID, C1_ID, "claude", "second", LATER)), {(I1_ID, "#Odd")},
        {(C1_ID, I1_ID, "explicit")}, False)


def test_each_documents_content_becomes_its_backup():
    _load(_entry(documents=[_document()]))
    assert _backups() == {D1_ID: b"# Notes\n"}


def test_a_refused_load_puts_an_earlier_backup_back_byte_for_byte_and_removes_a_new_one():
    entry = _entry(documents=[_document(), _document(D2_ID, "docs/other.md", "# Other\n")], comments=[GHOST_NOTE])
    _, result = _load(entry, backups={D1_ID: b"old \xff"})
    assert (result, _backups()) == (Inconsistent("FOREIGN KEY constraint failed"), {D1_ID: b"old \xff"})


def test_a_document_without_content_leaves_an_existing_backup_alone_and_keeps_its_hash():
    board, _ = _load(_entry(documents=[_document(content=None, content_hash="abc")]), backups={D1_ID: b"kept"})
    assert (_backups(), board.app.ports.board.documents.get(D1_ID).content_hash) == ({D1_ID: b"kept"}, "abc")


def test_a_blocker_stored_in_another_project_is_found():
    _, result = _load(_entry(cards=[_node(C1_ID, blocked_by=[C3_ID])]), cards=((AWAY.id, a_card(C3_ID)),))
    assert result.report.not_found_edges == 0


def test_a_ghost_blocker_and_a_ghost_explicit_ref_are_stored_and_counted_a_link_ref_is_not():
    entry = _entry(cards=[_node(C1_ID, blocked_by=[GHOST])],
                   refs=[{"src_id": C1_ID, "dst_id": GHOST}, {"src_id": C1_ID, "dst_id": M2_ID, "origin": "link"}])
    board, result = _load(entry)
    assert (result.report.not_found_edges, board.app.ports.board.cards.graph()[C1_ID].blocked_by,
            (C1_ID, GHOST, "explicit") in _stored_rows(board)) == (2, (GHOST,), True)


def test_links_are_rebuilt_after_the_load_against_the_whole_import():
    entry = _entry(cards=[_node(C1_ID, description="see [[notes]]")], issues=[_issue()], documents=[_document()],
                   comments=[_comment(M1_ID, C1_ID, f"about [[{I1_ID}]]")])
    board, _ = _load(entry)
    assert {row for row in _stored_rows(board) if row[2] == "link"} == {(C1_ID, D1_ID, "link"), (C1_ID, I1_ID, "link")}


def test_the_graph_is_loaded_once_to_rebuild_every_link_however_many_records_there_are(monkeypatch):
    entry = _entry(cards=[_node(C1_ID, description="see [[notes]]"), _node(C2_ID), _node(C3_ID)], issues=[_issue()],
                   documents=[_document()], comments=[_comment(M1_ID, C1_ID, f"about [[{I1_ID}]]")])
    board = wired(sources=_json(_v2(entry)))
    cards = board.app.ports.board.cards
    loads = []
    graph = cards.graph
    monkeypatch.setattr(cards, "graph", lambda: loads.append(1) or graph())
    board.board.load(ImportBoard(ROOT, FILE))
    assert len(loads) == 1
    assert {row for row in _stored_rows(board) if row[2] == "link"} == {(C1_ID, D1_ID, "link"), (C1_ID, I1_ID, "link")}


@pytest.mark.parametrize("snapshot", [
    pytest.param({"brd_export": 1, "cards": [_node(C1_ID)]}, id="format 1 (brd test_snapshot.py:538)"),
    pytest.param([_node(C1_ID)], id="a bare tree list (brd test_snapshot.py:125)"),
    pytest.param({"ok": True, "data": [_node(C1_ID)]}, id="a tree envelope (brd test_cli.py:685)"),
])
def test_a_snapshot_recording_no_project_registers_the_working_directory_under_its_name(snapshot):
    board = wired(sources=_json(snapshot))
    result = board.board.load(ImportBoard(FRESH, FILE))
    record = ProjectRecord(str(AN_ID), "fresh", str(FRESH), NOW.isoformat())
    ports = board.app.ports.board
    assert (result, ports.current.registered(), ports.cards.owner(C1_ID)) == (
        Imported(_report(record, True, 1)), (HOME_RECORD, AWAY_RECORD, record), Owner(str(AN_ID), "fresh"))


def test_a_snapshot_recording_no_project_lands_in_the_current_project():
    board = wired(sources=_json({"brd_export": 1, "cards": [_node(C1_ID)]}))
    ports = board.app.ports.board
    assert (board.board.load(ImportBoard(ROOT, FILE)), ports.cards.owner(C1_ID), ports.current.registered()) == (
        Imported(_report(HOME_RECORD, False, 1)), HOME, (HOME_RECORD, AWAY_RECORD))


def test_an_envelope_around_format_2_is_unwrapped():
    board = wired(sources=_json({"ok": True, "data": _v2(_entry(cards=[_node(C1_ID)]))}))
    assert board.board.load(ImportBoard(ROOT, FILE)) == Imported(_report(HOME_RECORD, False, 1))


def test_an_agreed_replacement_removes_the_old_contents_and_keeps_the_registry_record():
    entry = _entry(project={**SOURCE, "name": "renamed"}, cards=[_node(C1_ID)])
    board, result = _load(entry, AGREED, cards=HELD, issues=((HOME.id, an_issue_value(I2_ID)),), comments=(a_comment(M2_ID, C3_ID),))
    ports = board.app.ports.board
    assert (result, ports.cards.get(C3_ID), ports.issues.get(I2_ID), I2_ID in ports.cards.graph(), ports.comments.in_project(HOME.id),
            ports.cards.owner(C1_ID), ports.current.registered()) == (
        Imported(_report(HOME_RECORD, False, 1, removed=Removed(1, 1, 0, 1))), None, None, False, (), HOME, (HOME_RECORD, AWAY_RECORD))


@pytest.mark.parametrize("given, then", [
    pytest.param({"cards": (*HELD, (AWAY.id, a_card(C2_ID)))}, Owned(C2_ID, AWAY),
                 id="an entity of a project not replaced (brd test_snapshot.py:1052)"),
    pytest.param({"cards": (*HELD, (AWAY.id, a_card(K1_ID))), "comments": (a_comment(M1_ID, K1_ID),)}, Repeated(M1_ID, AWAY),
                 id="a comment of a project not replaced (brd test_snapshot.py:1052)"),
])
def test_with_the_target_agreed_what_another_project_owns_is_still_refused_and_nothing_is_written(given, then):
    board, result = _load(FULL, AGREED, **given)
    cards = board.app.ports.board.cards
    assert (result, cards.get(C3_ID), cards.get(C1_ID), _backups()) == (then, a_card(C3_ID), None, {})


def test_after_an_agreed_replacement_old_backups_go_new_content_stays_and_other_projects_keep_theirs():
    entry = _entry(documents=[_document(D2_ID, "docs/two.md", "# Two\n")])
    held = ((HOME.id, a_doc(D1_ID)), (HOME.id, a_doc(D2_ID, "docs/old-two.md")), (AWAY.id, a_doc(D3_ID, "docs/away.md")))
    board, _ = _load(entry, AGREED, documents=held, backups={D1_ID: b"one", D2_ID: b"old two", D3_ID: b"away"})
    assert (_backups(), board.app.ports.board.documents.get(D1_ID)) == ({D2_ID: b"# Two\n", D3_ID: b"away"}, None)


def test_a_replacement_bringing_a_document_back_without_content_discards_its_old_backup():
    board, _ = _load(_entry(documents=[_document(content=None, content_hash="abc")]), AGREED, documents=((HOME.id, a_doc(D1_ID)),),
                     backups={D1_ID: b"old"})
    assert (_backups(), board.app.ports.board.documents.get(D1_ID).content_hash) == ({}, "abc")


def test_a_refused_replacement_keeps_every_old_entity_and_puts_every_backup_back():
    entry = _entry(cards=[_node(C1_ID)], documents=[_document(), _document(D2_ID, "docs/other.md", "# Other\n")], comments=[GHOST_NOTE])
    board, result = _load(entry, AGREED, cards=HELD, documents=((HOME.id, a_doc(D1_ID)),), backups={D1_ID: b"old \xff"})
    ports = board.app.ports.board
    assert (result, ports.cards.get(C3_ID), ports.documents.get(D1_ID), ports.cards.get(C1_ID), _backups()) == (
        Inconsistent("FOREIGN KEY constraint failed"), a_card(C3_ID), a_doc(D1_ID), None, {D1_ID: b"old \xff"})


def test_another_projects_blocker_and_reference_into_a_replaced_project_survive_it():
    board, result = _load(_entry(cards=[_node(C1_ID)]), AGREED, cards=(*HELD, (AWAY.id, a_card(C2_ID))), edges=((C2_ID, C3_ID),),
                          refs=((C2_ID, C3_ID, "explicit"),))
    cards = board.app.ports.board.cards
    assert (result.report.not_found_edges, cards.get(C3_ID), cards.graph()[C2_ID].blocked_by,
            (C2_ID, C3_ID, "explicit") in _stored_rows(board)) == (0, None, (C3_ID,), True)


def test_entries_are_placed_by_record_the_working_directory_ignored():
    by_id = _entry(project={**SOURCE, "id": HOME.id, "name": "renamed", "root_path": "/x"})
    board, result = _load_all([by_id, _entry(cards=[_node(C1_ID)])], ImportBoard(AWAY_ROOT, FILE), folders=(REPO / "source",))
    ports = board.app.ports.board
    assert (result, ports.current.registered(), ports.cards.owner(C1_ID)) == (
        Imported(ImportReport(1, 1, 0, 0, 0, (_line(HOME_RECORD, False), _line(SOURCE_RECORD, True, 1)), 0)),
        (HOME_RECORD, AWAY_RECORD, SOURCE_RECORD), Owner(SOURCE_ID, "source"))


def test_ids_may_move_between_two_agreed_replacements():
    entries = [_entry(project={**SOURCE, "id": HOME.id, "root_path": "/x/a"}, cards=[_node(C2_ID)]),
               _entry(project={**SOURCE, "id": AWAY.id, "root_path": "/x/b"}, cards=[_node(C1_ID)])]
    board, result = _load_all(entries, BOTH, cards=((HOME.id, a_card(C1_ID)), (AWAY.id, a_card(C2_ID))))
    one = Removed(1, 0, 0, 0)
    cards = board.app.ports.board.cards
    assert (result, cards.owner(C2_ID), cards.owner(C1_ID)) == (
        Imported(ImportReport(2, 2, 0, 0, 0, (_line(HOME_RECORD, False, 1, one), _line(AWAY_RECORD, False, 1, one)), 0)), HOME, AWAY)


def test_agreeing_to_one_of_two_non_empty_targets_replaces_neither():
    entries = [_entry(project={**SOURCE, "id": HOME.id, "root_path": "/x/a"}),
               _entry(project={**SOURCE, "id": AWAY.id, "root_path": "/x/b"})]
    board, result = _load_all(entries, AGREED, cards=((HOME.id, a_card(C1_ID)), (AWAY.id, a_card(C2_ID))))
    one = Removed(1, 0, 0, 0)
    cards = board.app.ports.board.cards
    assert (result, cards.get(C1_ID), cards.get(C2_ID)) == (
        Occupied((Replacement(HOME_RECORD, one, ZERO), Replacement(AWAY_RECORD, one, ZERO))), a_card(C1_ID), a_card(C2_ID))


@pytest.mark.parametrize("entries", [pytest.param([BLOCKED, BLOCKER], id="the blocked entry first (brd test_snapshot.py:843)"),
                                     pytest.param([BLOCKER, BLOCKED], id="the blocked entry last")])
def test_edges_and_references_across_entries_connect_whatever_their_order(entries):
    board, result = _load_all(entries, folders=(REPO / "source", REPO / "other"))
    assert (result.report.not_found_edges, board.app.ports.board.cards.graph()[C1_ID].blocked_by,
            (C1_ID, C2_ID, "explicit") in _stored_rows(board)) == (0, (C2_ID,), True)


def test_links_are_rebuilt_across_entries():
    entries = [_entry(cards=[_node(C1_ID, description=f"see [[{C2_ID}]]")]), _entry(project=OTHER, cards=[_node(C2_ID)])]
    board, _ = _load_all(entries, folders=(REPO / "source", REPO / "other"))
    assert (C1_ID, C2_ID, "link") in _stored_rows(board)


def _backups() -> dict[str, bytes]:
    folder = DATA / "unlit" / "docs"
    if not folder.exists():
        return {}
    return {p.stem: p.read_bytes() for p in folder.iterdir() if p.is_file()}


def _stored_rows(board: Wired) -> set[tuple[str, str, str]]:
    refs = board.app.ports.board.refs
    every = {src: made for project_id in (HOME.id, AWAY.id, SOURCE_ID, OTHER_ID) for src, made in refs.outgoing_in(project_id).items()}
    return {(src, ref.id, ref.origin) for src, made in every.items() for ref in made}
