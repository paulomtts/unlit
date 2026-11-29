import json
import re
import sqlite3
from datetime import datetime
from pathlib import Path

import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import build_app
from unlit.bootstrap.settings import Settings

OLD = "2026-01-02T03:04:05.000006+00:00"
SOURCE_ID = "5e5e5e5e-5e5e-45e5-85e5-5e5e5e5e5e5e"
OTHER_ID = "5f5f5f5f-5f5f-45f5-85f5-5f5f5f5f5f5f"
C1 = "c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1"
C2 = "c2c2c2c2-c2c2-4c2c-8c2c-c2c2c2c2c2c2"
I1 = "91919191-9191-4919-8919-919191919191"
D1 = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"
D2 = "d2d2d2d2-d2d2-4d2d-8d2d-d2d2d2d2d2d2"
M1 = "e7e7e7e7-e7e7-4e7e-8e7e-e7e7e7e7e7e7"
GHOST = "6a6a6a6a-6a6a-4a6a-8a6a-6a6a6a6a6a6a"
GHOST2 = "6b6b6b6b-6b6b-4b6b-8b6b-6b6b6b6b6b6b"
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}")
UNKNOWN = "expected a `brd export` object or a `brd tree` snapshot list"


def _data(result) -> object:
    assert (result.exit_code, result.stderr, result.stdout.count("\n")) == (0, "", 1)
    document = json.loads(result.stdout)
    assert (list(document), document["ok"]) == (["ok", "data"], True)
    return document["data"]


def _error(result) -> dict:
    assert (result.exit_code, result.stderr, result.stdout.count("\n")) == (1, "", 1)
    document = json.loads(result.stdout)
    assert (list(document), document["ok"], list(document["error"])) == (["ok", "error"], False, ["type", "message"])
    return document["error"]


def _sql(settings: Settings, sql: str, *parameters: object) -> list[tuple]:
    connection = sqlite3.connect(settings.data_dir / "unlit.db")
    try:
        return connection.execute(sql, parameters).fetchall()
    finally:
        connection.close()


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _save(path: Path, data: object) -> Path:
    return _write(path, json.dumps(data))


def _project(client, folder: Path, monkeypatch) -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    return _data(client(["init"]))


def _card(client, title: str, *more: str) -> str:
    return _data(client(["add", "--title", title, *more]))["id"]


def _store(tmp_path: Path, name: str):
    app = build_app(Settings.from_env({"XDG_DATA_HOME": str(tmp_path / name)}))

    def run(args: list[str]):
        return CliRunner().invoke(app.cli, args, obj=app)
    return run


def _backups(settings: Settings) -> list[str]:
    folder = settings.data_dir / "docs"
    return sorted(path.name for path in folder.iterdir()) if folder.is_dir() else []


def _comparable(shown: dict) -> dict:
    blockers = [{key: value for key, value in blocker.items() if key != "project"} for blocker in shown.get("blockers", [])]
    return {**{key: value for key, value in shown.items() if key not in ("project", "source_state")}, "blockers": blockers}


def _without_project(entry: dict) -> dict:
    return {key: value for key, value in entry.items() if key != "project"}


def _not_empty(project: dict, cards: int, issues: int, documents: int) -> str:
    return (f"target project already has entities: {project['name']} ({project['id']}) has {cards} cards, {issues} issues and "
            f"{documents} documents; pass --yes to replace their contents")


def _node(card_id: str, title: object = "t", status: str = "todo", blocked_by=(), children=()) -> dict:
    return {"id": card_id, "title": title, "description": None, "status": status, "blocked_by": list(blocked_by), "created_at": OLD,
            "updated_at": OLD, "children": list(children)}


def _issue(issue_id: str = I1) -> dict:
    return {"id": issue_id, "title": "Bug", "body": None, "status": "open", "close_reason": None, "created_at": OLD, "updated_at": OLD}


def _document(document_id: str = D1, source_path: str = "docs/notes.md", content: str | None = "# Notes\n") -> dict:
    return {"id": document_id, "title": "Notes", "source_path": source_path, "content": content, "content_hash": "stale",
            "created_at": OLD, "updated_at": OLD}


def _comment(comment_id: str = M1, entity_id: str = C1) -> dict:
    return {"id": comment_id, "entity_id": entity_id, "author": "claude", "body": "a note", "created_at": OLD}


def _entry(project_id: str = SOURCE_ID, cards=(), issues=(), documents=(), comments=(), tags=(), refs=()) -> dict:
    return {"project": {"id": project_id, "name": "source", "root_path": "/elsewhere/source", "created_at": OLD}, "cards": list(cards),
            "issues": list(issues), "documents": list(documents), "comments": list(comments), "tags": list(tags), "refs": list(refs)}


def _v2(*entries: dict) -> dict:
    return {"brd_export": 2, "projects": list(entries)}


def _unsafe(path: str) -> str:
    return f"document source_path {path!r} must be a relative .md path inside the project"


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path / "home"


@pytest.fixture
def home(client, root: Path, monkeypatch) -> dict:
    return _project(client, root, monkeypatch)


@pytest.fixture
def board(client, root: Path, home) -> dict:
    card = _card(client, "Card", "--description", "see [[notes]]")
    child = _card(client, "Child", "--parent", card)
    _write(root / "docs" / "notes.md", f"# Notes\nabout [[{card}]]")
    doc = _data(client(["doc", "add", "docs/notes.md", "--tag", "design"]))["id"]
    issue = _data(client(["issue", "open", "--title", "Bug", "--ref", doc, "--blocks", child]))["id"]
    comment = _data(client(["comment", "add", card, "a note", "--author", "claude"]))["id"]
    return {"card": card, "child": child, "doc": doc, "issue": issue, "comment": comment}


@pytest.fixture
def outside(tmp_path: Path, monkeypatch) -> Path:
    folder = tmp_path / "fresh"
    folder.mkdir()
    monkeypatch.chdir(folder)
    return folder


def test_a_round_trip_into_an_empty_project_of_a_fresh_store_keeps_every_entity_ref_and_link(client, tmp_path: Path, monkeypatch,
                                                                                             board):
    ids = [board[key] for key in ("card", "child", "doc", "issue")]
    before = {entity_id: _data(client(["show", entity_id])) for entity_id in ids}
    exported = _data(client(["export"]))
    snapshot = _save(tmp_path / "snapshot.json", exported)
    other = _store(tmp_path, "other-data")
    _project(other, tmp_path / "fresh", monkeypatch)
    report = _data(other(["import", str(snapshot)]))
    after = {entity_id: _data(other(["show", entity_id])) for entity_id in ids}
    assert ((report["cards"], report["issues"], report["documents"], report["comments"]), after[board["doc"]]["source_state"]) == (
        (2, 1, 1, 1), "missing")
    assert {key: _comparable(shown) for key, shown in after.items()} == {key: _comparable(shown) for key, shown in before.items()}
    assert [(ref["id"], ref["origin"]) for ref in after[board["card"]]["refs"]] == [(board["doc"], "link")]
    _data(other(["doc", "restore", board["doc"]]))
    assert (tmp_path / "fresh" / "docs" / "notes.md").read_text(encoding="utf-8").startswith("# Notes")
    again = _data(other(["export"]))
    assert [_without_project(entry) for entry in again["projects"]] == [_without_project(entry) for entry in exported["projects"]]


def test_re_importing_a_projects_own_export_is_refused_as_not_empty_and_changes_nothing(client, tmp_path: Path, settings, home, board):
    snapshot = _save(tmp_path / "s.json", _data(client(["export"])))
    before = (_data(client(["list"])), _data(client(["projects"])), _backups(settings))
    assert _error(client(["import", str(snapshot)])) == {"type": "ProjectNotEmptyError", "message": _not_empty(home, 2, 1, 1)}
    assert (_data(client(["list"])), _data(client(["projects"])), _backups(settings)) == before


def test_a_pretty_refusal_is_one_error_line(client, tmp_path: Path, home, board):
    snapshot = _save(tmp_path / "s.json", _data(client(["export"])))
    result = client(["import", str(snapshot), "--pretty"])
    assert (result.exit_code, result.stderr, result.stdout) == (1, "", f"Error (ProjectNotEmptyError): {_not_empty(home, 2, 1, 1)}\n")


def test_a_current_project_holding_only_a_document_is_not_empty(client, root: Path, home):
    _write(root / "docs" / "notes.md", "# Notes\n")
    _data(client(["doc", "add", "docs/notes.md"]))
    _save(root / "s.json", _v2(_entry(cards=[_node(C1)])))
    assert (_error(client(["import", "s.json"])), _data(client(["list"]))) == (
        {"type": "ProjectNotEmptyError", "message": _not_empty(home, 0, 0, 1)}, [])


@pytest.mark.parametrize("text, type, message", [
    pytest.param('{"hello": 1}', "ImportFormatError", UNKNOWN, id="an unknown format (brd test_snapshot.py:148)"),
    pytest.param('{"brd_export": 99}', "ImportFormatError", "unsupported brd_export version 99",
                 id="an unknown version (brd test_snapshot.py:152)"),
    pytest.param(json.dumps(_v2(_entry(), _entry(OTHER_ID))), "ImportFormatError",
                 "snapshot has 2 project entries; only a one-project snapshot can be imported", id="two entries, refused in this slice"),
    pytest.param('{"brd_export": 2, "projects": []}', "ImportFormatError", "snapshot has no project entries",
                 id="no entries (brd test_snapshot.py:317)"),
    pytest.param("not json", "ImportReadError", "could not read a JSON snapshot from s.json: Expecting value: line 1 column 1 (char 0)",
                 id="not JSON (brd test_snapshot.py:155)"),
    pytest.param(json.dumps(_v2(_entry(documents=[_document(), _document(D2)]))), "ImportFormatError",
                 "snapshot has two documents with path docs/notes.md", id="two documents with one path (brd test_snapshot.py:689)"),
    pytest.param(json.dumps(_v2(_entry(documents=[_document(), _document(D2, "other/NOTES.md")]))), "ImportFormatError",
                 "snapshot has two documents with stem NOTES", id="two documents with one stem (brd test_snapshot.py:1089)"),
    pytest.param(json.dumps(_v2(_entry(cards=[_node(C1)], documents=[_document()], comments=[_comment(M1, "does-not-exist")]))),
                 "ImportFormatError", "snapshot is internally inconsistent: FOREIGN KEY constraint failed",
                 id="a store refusal rolls back, its new backup removed, nothing registered (brd test_snapshot.py:158,668)"),
    pytest.param(json.dumps(_v2(_entry(documents=[_document(source_path="/tmp/evil.md")]))), "ImportFormatError", _unsafe("/tmp/evil.md"),
                 id="an absolute source path (brd test_snapshot.py:204)"),
    pytest.param(json.dumps(_v2(_entry(documents=[_document(source_path="../evil.md")]))), "ImportFormatError", _unsafe("../evil.md"),
                 id="a source path above the root (brd test_snapshot.py:205)"),
    pytest.param(json.dumps(_v2(_entry(documents=[_document(source_path="docs/../../evil.md")]))), "ImportFormatError",
                 _unsafe("docs/../../evil.md"), id="a source path with .. (brd test_snapshot.py:206)"),
    pytest.param(json.dumps(_v2(_entry(documents=[_document(source_path="docs/notes.txt")]))), "ImportFormatError",
                 _unsafe("docs/notes.txt"), id="a source path that is not markdown (brd test_snapshot.py:207)"),
    pytest.param(json.dumps(_v2(_entry(documents=[_document("../escape", "docs/escape.md")]))), "ImportFormatError",
                 "document id '../escape' cannot name a backup file", id="a document id that would leave the backup folder"),
])
def test_a_snapshot_that_cannot_be_imported_is_refused_and_writes_nothing(client, settings, outside: Path, text, type, message):
    _write(outside / "s.json", text)
    assert (_error(client(["import", "s.json"])), _data(client(["projects"])), _backups(settings)) == (
        {"type": type, "message": message}, [], [])


def test_a_document_id_that_would_leave_the_backup_folder_writes_no_file_anywhere(client, tmp_path: Path, outside: Path):
    _save(outside / "s.json", _v2(_entry(documents=[_document("../escape", "docs/escape.md")])))
    assert (_error(client(["import", "s.json"]))["type"], sorted(tmp_path.rglob("escape*"))) == ("ImportFormatError", [])


def test_a_missing_file_is_a_read_error_naming_it_as_typed(client, outside: Path):
    assert _error(client(["import", "nope.json"])) == {
        "type": "ImportReadError",
        "message": "could not read a JSON snapshot from nope.json: [Errno 2] No such file or directory: 'nope.json'"}


def test_a_file_that_is_not_utf8_is_a_read_error(client, outside: Path):
    (outside / "s.json").write_bytes(b"\xff")
    assert _error(client(["import", "s.json"])) == {
        "type": "ImportReadError",
        "message": "could not read a JSON snapshot from s.json: 'utf-8' codec can't decode byte 0xff in position 0: invalid start byte"}


@pytest.mark.parametrize("snapshot", [
    pytest.param(_v2(_entry(cards=[{"id": C1}])), id="a card missing its fields (brd test_snapshot.py:230)"),
    pytest.param({"brd_export": 2, "projects": "x"}, id="projects not a list (brd test_snapshot.py:240)"),
    pytest.param({"brd_export": 2, "projects": [{"project": {}, "cards": []}]}, id="an entry missing keys (brd test_snapshot.py:255)"),
    pytest.param(_v2({**_entry(), "project": {"id": SOURCE_ID, "name": "source", "created_at": OLD}}),
                 id="a project without root_path (brd test_snapshot.py:269)"),
    pytest.param(_v2(_entry(cards=[_node(C1, title=5)])), id="a title of the wrong type"),
    pytest.param({"brd_export": 1, "cards": 5}, id="format 1 cards that is no list (brd test_snapshot.py:230)"),
    pytest.param({"brd_export": 1, "cards": [{"id": C1}]}, id="a format 1 card without title (brd test_snapshot.py:230)"),
])
def test_a_malformed_snapshot_is_a_format_error_saying_so(client, outside: Path, snapshot):
    _save(outside / "s.json", snapshot)
    error = _error(client(["import", "s.json"]))
    assert (error["type"], error["message"].startswith("malformed snapshot: "), _data(client(["projects"]))) == (
        "ImportFormatError", True, [])


def test_a_blocker_already_on_the_board_is_found(client, tmp_path: Path, monkeypatch, home):
    issue = _data(client(["issue", "open", "--title", "Bug"]))["id"]
    folder = tmp_path / "fresh"
    folder.mkdir()
    monkeypatch.chdir(folder)
    _save(folder / "s.json", _v2(_entry(cards=[_node(C1, blocked_by=[issue])])))
    report = _data(client(["import", "s.json"]))
    shown = _data(client(["show", C1]))
    assert (report["not_found_edges"], shown["status"], [(blocker["id"], blocker["status"]) for blocker in shown["blockers"]]) == (
        0, "blocked", [(issue, "open")])


def test_a_folder_in_no_project_is_registered_with_the_entrys_id_name_and_created_at(client, outside: Path):
    _save(outside / "s.json", _v2(_entry(cards=[_node(C1)])))
    report = _data(client(["import", "s.json"]))
    expected = {"id": SOURCE_ID, "name": "source", "root_path": str(outside.resolve()), "created_at": OLD}
    assert (report["projects"][0]["project"], report["projects"][0]["registered"], _data(client(["projects"])),
            [card["id"] for card in _data(client(["list"]))]) == (expected, True, [expected], [C1])


def test_a_recorded_id_already_registered_gets_a_fresh_one(client, tmp_path: Path, monkeypatch, home):
    folder = tmp_path / "fresh"
    folder.mkdir()
    monkeypatch.chdir(folder)
    _save(folder / "s.json", _v2(_entry(home["id"])))
    project = _data(client(["import", "s.json"]))["projects"][0]["project"]
    assert (project["id"] != home["id"], bool(UUID.fullmatch(project["id"])), project["name"],
            sorted(item["id"] for item in _data(client(["projects"])))) == (True, True, "source", sorted([home["id"], project["id"]]))


def test_from_a_subfolder_the_entry_lands_in_the_current_project(client, root: Path, monkeypatch, home):
    (root / "src" / "deep").mkdir(parents=True)
    monkeypatch.chdir(root / "src" / "deep")
    _save(root / "src" / "deep" / "s.json", _v2(_entry(cards=[_node(C1)])))
    report = _data(client(["import", "s.json"]))
    assert (report["projects"][0]["project"], report["projects"][0]["registered"], _data(client(["projects"])),
            [card["id"] for card in _data(client(["list"]))]) == (home, False, [home], [C1])


def test_unknown_targets_are_kept_and_counted_a_link_ref_neither(client, root: Path, home):
    refs = [{"src_id": C1, "dst_id": GHOST2, "origin": "explicit"}, {"src_id": C1, "dst_id": GHOST, "origin": "link"}]
    _save(root / "s.json", _v2(_entry(cards=[_node(C1, blocked_by=[GHOST])], refs=refs)))
    report = _data(client(["import", "s.json"]))
    shown = _data(client(["show", C1]))
    assert (report["not_found_edges"], shown["status"], [(blocker["id"], blocker["status"]) for blocker in shown["blockers"]],
            shown["refs"]) == (2, "blocked", [(GHOST, "not-found")], [{"id": GHOST2, "kind": None, "title": None, "origin": "explicit"}])


def test_a_blocker_imported_later_reconnects(client, tmp_path: Path, monkeypatch, root: Path, home):
    _save(root / "a.json", _v2(_entry(cards=[_node(C1, blocked_by=[C2])])))
    first = _data(client(["import", "a.json"]))
    _project(client, tmp_path / "away", monkeypatch)
    _save(tmp_path / "away" / "b.json", _v2(_entry(OTHER_ID, cards=[_node(C2)])))
    second = _data(client(["import", "b.json"]))
    monkeypatch.chdir(root)
    shown = _data(client(["show", C1]))
    assert (first["not_found_edges"], second["not_found_edges"], [(blocker["id"], blocker["status"]) for blocker in shown["blockers"]]) == (
        1, 0, [(C2, "todo")])


def test_an_id_another_project_owns_is_refused_and_nothing_is_written(client, tmp_path: Path, monkeypatch, home):
    card = _card(client, "Mine")
    _project(client, tmp_path / "away", monkeypatch)
    _save(tmp_path / "away" / "s.json", _v2(_entry(cards=[_node(card)])))
    assert (_error(client(["import", "s.json"])), _data(client(["list"]))) == (
        {"type": "EntityAlreadyExistsError", "message": f"entity {card} already exists in project {home['name']} ({home['id']})"}, [])


def test_the_report_is_brds_shape_and_its_pretty_form_brds_two_lines(client, tmp_path: Path, monkeypatch, root: Path, home):
    snapshot = _v2(_entry(cards=[_node(C1, children=[_node(C2)])], issues=[_issue()], documents=[_document()], comments=[_comment()]))
    _save(root / "s.json", snapshot)
    result = client(["import", "s.json"])
    expected = {"imported": 4, "cards": 2, "issues": 1, "documents": 1, "comments": 1, "projects": [{
        "project": home, "registered": False, "imported": 4, "cards": 2, "issues": 1, "documents": 1, "comments": 1,
        "removed": {"cards": 0, "issues": 0, "documents": 0, "comments": 0}}], "not_found_edges": 0}
    third = _store(tmp_path, "third-data")
    folder = tmp_path / "third"
    folder.mkdir()
    monkeypatch.chdir(folder)
    _save(folder / "s.json", snapshot)
    shown = third(["import", "s.json", "--human"])
    assert (result.exit_code, result.stdout, shown.exit_code, shown.stdout) == (
        0, json.dumps({"ok": True, "data": expected}) + "\n", 0,
        f"source ({folder.resolve()}): +2 cards, +1 issues, +1 documents, +1 comments [registered]\nnot-found edge targets: 0\n")


def test_a_child_exported_blocked_is_stored_todo_and_reads_todo_once_its_blocker_closes(client, settings, root: Path, home):
    _save(root / "s.json", _v2(_entry(cards=[_node(C1, children=[_node(C2, status="blocked", blocked_by=[I1])])], issues=[_issue()])))
    _data(client(["import", "s.json"]))
    held = _data(client(["show", C2]))["status"]
    _data(client(["issue", "close", I1]))
    assert (_sql(settings, "SELECT status FROM cards WHERE id = ?", C2), held, _data(client(["show", C2]))["status"]) == (
        [("todo",)], "blocked", "todo")


def test_a_backup_that_cannot_be_written_stops_the_import_before_anything_is_stored(client, settings, outside: Path):
    _write(settings.data_dir / "docs", "")
    _save(outside / "s.json", _v2(_entry(documents=[_document()])))
    result = client(["import", "s.json"])
    assert (isinstance(result.exception, OSError), _data(client(["projects"]))) == (True, [])


def test_the_whole_envelope_export_prints_is_imported(client, tmp_path: Path, monkeypatch, board):
    snapshot = _write(tmp_path / "s.json", client(["export"]).stdout)
    other = _store(tmp_path, "other-data")
    _project(other, tmp_path / "fresh", monkeypatch)
    assert _data(other(["import", str(snapshot)]))["cards"] == 2


def test_trees_envelope_with_a_blocker_imports_into_a_fresh_store(client, tmp_path: Path, monkeypatch, home):
    blocker = _card(client, "Blocker")
    _card(client, "Blocked", "--blocked-by", blocker)
    snapshot = _write(tmp_path / "tree.json", client(["tree"]).stdout)
    other = _store(tmp_path, "other-data")
    _project(other, tmp_path / "fresh", monkeypatch)
    report = _data(other(["import", str(snapshot)]))
    assert (report["imported"], report["cards"], report["not_found_edges"]) == (2, 2, 0)


@pytest.mark.parametrize("snapshot", [
    pytest.param({"brd_export": 1, "cards": [_node(C1)]}, id="format 1 (brd test_snapshot.py:538)"),
    pytest.param([_node(C1)], id="a bare tree list (brd test_snapshot.py:125)"),
])
def test_a_snapshot_recording_no_project_registers_the_folder_under_its_own_name(client, outside: Path, snapshot):
    _save(outside / "s.json", snapshot)
    line = _data(client(["import", "s.json"]))["projects"][0]
    project = line["project"]
    assert (project["name"], project["root_path"], bool(UUID.fullmatch(project["id"])),
            datetime.fromisoformat(project["created_at"]).isoformat() == project["created_at"], line["registered"],
            _data(client(["projects"])), [card["id"] for card in _data(client(["list"]))]) == (
        "fresh", str(outside.resolve()), True, True, True, [project], [C1])


def test_a_tree_id_another_project_owns_is_refused_naming_its_owner(client, tmp_path: Path, monkeypatch, home):
    card = _card(client, "A")
    snapshot = _write(tmp_path / "tree.json", client(["tree"]).stdout)
    _project(client, tmp_path / "second", monkeypatch)
    assert (_error(client(["import", str(snapshot)])), _data(client(["list"]))) == (
        {"type": "EntityAlreadyExistsError", "message": f"entity {card} already exists in project {home['name']} ({home['id']})"}, [])


@pytest.mark.parametrize("snapshot, counted", [
    pytest.param({"brd_export": 1, "cards": [_node(C1, blocked_by=[GHOST])],
                  "refs": [{"src_id": C1, "dst_id": GHOST2, "origin": "explicit"}]}, 2, id="format 1 (brd test_snapshot.py:573)"),
    pytest.param([_node(C1, blocked_by=[GHOST])], 1, id="a tree list (brd test_snapshot.py:573)"),
])
def test_unknown_targets_of_a_snapshot_recording_no_project_are_kept_and_counted(client, outside: Path, snapshot, counted):
    _save(outside / "s.json", snapshot)
    report = _data(client(["import", "s.json"]))
    shown = _data(client(["show", C1]))
    assert (report["not_found_edges"], shown["status"], [(blocker["id"], blocker["status"]) for blocker in shown["blockers"]]) == (
        counted, "blocked", [(GHOST, "not-found")])


def test_a_tree_blocker_already_on_the_board_is_found(client, tmp_path: Path, monkeypatch, home):
    issue = _data(client(["issue", "open", "--title", "Bug"]))["id"]
    folder = tmp_path / "fresh"
    folder.mkdir()
    monkeypatch.chdir(folder)
    _save(folder / "s.json", [_node(C1, blocked_by=[issue])])
    assert _data(client(["import", "s.json"]))["not_found_edges"] == 0


def test_format_1_document_paths_are_unique_per_project_only(client, settings, tmp_path: Path, monkeypatch, root: Path, home):
    _write(root / "docs" / "notes.md", "# Notes\n")
    _data(client(["doc", "add", "docs/notes.md"]))
    _project(client, tmp_path / "third", monkeypatch)
    _save(tmp_path / "third" / "twice.json", {"brd_export": 1, "documents": [_document(D1), _document(D2)]})
    _save(tmp_path / "third" / "once.json", {"brd_export": 1, "documents": [_document(D2)]})
    refused = _error(client(["import", "twice.json"]))
    _data(client(["import", "once.json"]))
    assert (refused["message"], _sql(settings, "SELECT id FROM documents WHERE id = ?", D2)) == (
        "snapshot has two documents with path docs/notes.md", [(D2,)])
