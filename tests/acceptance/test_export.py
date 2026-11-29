import hashlib
import json
import re
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

import pytest

from unlit.bootstrap.settings import Settings

ENTRY_KEYS = ["project", "cards", "issues", "documents", "comments", "tags", "refs"]
NODE_KEYS = ["id", "title", "description", "status", "blocked_by", "created_at", "updated_at", "children"]
ISSUE_KEYS = ["id", "title", "body", "status", "close_reason", "created_at", "updated_at"]
DOCUMENT_KEYS = ["id", "title", "source_path", "content", "content_hash", "created_at", "updated_at"]
COMMENT_KEYS = ["id", "entity_id", "author", "body", "created_at"]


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


def _shown(result) -> str:
    assert (result.exit_code, result.stderr) == (0, "")
    return result.stdout


def _refused(result) -> str:
    assert (result.exit_code, result.stderr) == (1, "")
    return result.stdout


def _sql(settings: Settings, sql: str, *parameters: object) -> list[tuple]:
    connection = sqlite3.connect(settings.data_dir / "unlit.db")
    try:
        rows = connection.execute(sql, parameters).fetchall()
        connection.commit()
        return rows
    finally:
        connection.close()


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _project(client, folder: Path, monkeypatch) -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    return _data(client(["init"]))


def _card(client, title: str, *more: str) -> str:
    return _data(client(["add", "--title", title, *more]))["id"]


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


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
def away(client, tmp_path: Path, root: Path, monkeypatch, home) -> dict:
    project = _project(client, tmp_path / "away", monkeypatch)
    far = _card(client, "Far")
    _write(tmp_path / "away" / "docs" / "far.md", "# Far\n")
    doc = _data(client(["doc", "add", "docs/far.md", "--tag", "far"]))["id"]
    issue = _data(client(["issue", "open", "--title", "Far bug", "--ref", far]))["id"]
    comment = _data(client(["comment", "add", far, "far note", "--author", "claude"]))["id"]
    monkeypatch.chdir(root)
    return {"project": project, "ids": [project["id"], far, doc, issue, comment]}


def test_export_is_format_2_with_the_current_projects_entry_in_brds_shape(client, home, board):
    snapshot = _data(client(["export"]))
    entry = snapshot["projects"][0]
    top = entry["cards"][0]
    child = top["children"][0]
    assert (list(snapshot), snapshot["brd_export"], len(snapshot["projects"]), list(entry)) == (
        ["brd_export", "projects"], 2, 1, ENTRY_KEYS)
    assert (entry["project"], [node["id"] for node in entry["cards"]], list(top), list(child), child["id"], child["status"],
            child["blocked_by"]) == (
        _data(client(["projects"]))[0], [board["card"]], NODE_KEYS, NODE_KEYS, board["child"], "blocked", [board["issue"]])
    assert ([list(item) for item in entry["issues"]], [item["id"] for item in entry["issues"]],
            [list(item) for item in entry["documents"]], entry["documents"][0]["content"].startswith("# Notes"),
            [list(item) for item in entry["comments"]], [(item["id"], item["author"], item["body"]) for item in entry["comments"]]) == (
        [ISSUE_KEYS], [board["issue"]], [DOCUMENT_KEYS], True, [COMMENT_KEYS], [(board["comment"], "claude", "a note")])
    assert (entry["tags"], entry["refs"]) == (
        [{"entity_id": board["doc"], "tag": "design"}], [{"src_id": board["issue"], "dst_id": board["doc"], "origin": "explicit"}])


def test_an_empty_project_exports_its_record_and_six_empty_lists(client, home):
    assert _data(client(["export"])) == {"brd_export": 2, "projects": [{
        "project": _data(client(["projects"]))[0], "cards": [], "issues": [], "documents": [], "comments": [], "tags": [], "refs": []}]}


@pytest.mark.parametrize("where", ["home", "away", "outside"])
def test_export_all_is_every_project_in_registry_order_the_same_from_any_directory(client, tmp_path: Path, monkeypatch, home, where):
    mine = _card(client, "Mine")
    _project(client, tmp_path / "away", monkeypatch)
    theirs = _card(client, "Theirs")
    away_entry = _data(client(["export"]))["projects"][0]
    monkeypatch.chdir(tmp_path / "home")
    home_entry = _data(client(["export"]))["projects"][0]
    (tmp_path / "outside").mkdir()
    monkeypatch.chdir(tmp_path / where)
    entries = _data(client(["export", "--all"]))["projects"]
    assert (entries, [entry["project"] for entry in entries], [[node["id"] for node in entry["cards"]] for entry in entries]) == (
        [home_entry, away_entry], _data(client(["projects"])), [[mine], [theirs]])


def test_plain_export_outside_every_project_is_refused(client, tmp_path: Path, monkeypatch, home):
    (tmp_path / "outside").mkdir()
    monkeypatch.chdir(tmp_path / "outside")
    start = (tmp_path / "outside").resolve()
    assert _error(client(["export"])) == {
        "type": "ProjectNotFoundError", "message": f"no registered project at or above {start}; run `unlit init` there"}


def test_export_all_with_no_project_is_an_empty_list_in_both_modes(client, tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert (_data(client(["export", "--all"])), _shown(client(["export", "--all", "--pretty"]))) == (
        {"brd_export": 2, "projects": []}, '{\n  "brd_export": 2,\n  "projects": []\n}\n')


def test_a_project_whose_root_is_gone_exports_its_documents_from_their_backups(client, tmp_path: Path, root, monkeypatch, home):
    _write(root / "docs" / "notes.md", "# Notes\nbody")
    added = _data(client(["doc", "add", "docs/notes.md"]))
    _project(client, tmp_path / "away", monkeypatch)
    shutil.rmtree(root)
    document = _data(client(["export", "--all"]))["projects"][0]["documents"][0]
    assert (document["id"], document["content"], document["content_hash"], document["updated_at"]) == (
        added["id"], "# Notes\nbody", _hash("# Notes\nbody"), added["updated_at"])


def test_blockers_and_refs_to_another_or_a_forgotten_project_are_kept_by_their_source_only(client, tmp_path: Path, root, monkeypatch,
                                                                                           home):
    mine = _card(client, "Mine")
    away = _project(client, tmp_path / "away", monkeypatch)
    far = _card(client, "Far")
    far_issue = _data(client(["issue", "open", "--title", "Far bug"]))["id"]
    gone = _project(client, tmp_path / "gone", monkeypatch)
    lost = _card(client, "Lost")
    monkeypatch.chdir(root)
    _data(client(["block", mine, "--by", far]))
    _data(client(["block", mine, "--by", far_issue]))
    _data(client(["block", mine, "--by", lost]))
    _data(client(["ref", "add", mine, far_issue]))
    _data(client(["ref", "add", mine, lost]))
    _data(client(["forget", "--project", gone["id"]]))
    entries = _data(client(["export", "--all"]))["projects"]
    assert (entries[0]["cards"][0]["blocked_by"], entries[0]["refs"], [entry["project"]["id"] for entry in entries],
            mine in json.dumps(entries[1])) == (
        sorted([far, far_issue, lost]), [{"src_id": mine, "dst_id": target, "origin": "explicit"} for target in sorted([far_issue, lost])],
        [home["id"], away["id"]], False)


@pytest.mark.parametrize("where", ["", "sub/deeper"])
@pytest.mark.parametrize("flag", [[], ["--pretty"]])
def test_export_holds_only_the_current_projects_from_its_root_or_a_subfolder(client, root, monkeypatch, home, board, away, where,
                                                                             flag):
    (root / where).mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(root / where)
    text = _shown(client(["export", *flag]))
    assert (home["id"] in text, board["card"] in text, [item in text for item in away["ids"]]) == (True, True, [False] * 5)


def test_a_link_reference_is_not_exported_while_show_lists_it(client, home, board):
    shown = _data(client(["show", board["card"]]))
    refs = _data(client(["export"]))["projects"][0]["refs"]
    link = {"id": board["doc"], "kind": "document", "title": "notes", "origin": "link"}
    assert (link in shown["refs"], [ref["origin"] for ref in refs]) == (True, ["explicit"])


def test_export_syncs_the_current_projects_documents_and_not_another_projects(client, settings, tmp_path: Path, root, monkeypatch,
                                                                              home):
    _write(root / "docs" / "notes.md", "one")
    mine = _data(client(["doc", "add", "docs/notes.md"]))
    _project(client, tmp_path / "away", monkeypatch)
    _write(tmp_path / "away" / "docs" / "far.md", "far")
    far = _data(client(["doc", "add", "docs/far.md"]))
    _write(tmp_path / "away" / "docs" / "far.md", "far edited")
    monkeypatch.chdir(root)
    _write(root / "docs" / "notes.md", "two")
    document = _data(client(["export"]))["projects"][0]["documents"][0]
    stored_far = _sql(settings, "SELECT content_hash, updated_at FROM documents WHERE id = ?", far["id"])
    synced_far = _data(client(["export", "--all"]))["projects"][1]["documents"][0]
    newer = datetime.fromisoformat(document["updated_at"]) > datetime.fromisoformat(mine["updated_at"])
    assert (document["content"], document["content_hash"], newer, stored_far, synced_far["content_hash"]) == (
        "two", _hash("two"), True, [(_hash("far"), far["updated_at"])], _hash("far edited"))


@pytest.mark.parametrize("flag", ["--pretty", "--human"])
@pytest.mark.parametrize("args", [pytest.param([], id="current"), pytest.param(["--all"], id="all")])
def test_pretty_export_is_indented_json_of_the_data(client, home, board, flag, args):
    text = _shown(client(["export", *args, flag]))
    assert (text.startswith("{\n  "), json.loads(text)) == (True, _data(client(["export", *args])))


def test_a_pretty_refused_export_is_one_error_line(client, tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert _refused(client(["export", "--pretty"])) == (
        f"Error (ProjectNotFoundError): no registered project at or above {tmp_path.resolve()}; run `unlit init` there\n")


@pytest.mark.parametrize("args", [pytest.param([], id="current"), pytest.param(["--all"], id="all")])
def test_a_stored_path_escaping_the_root_refuses_the_whole_export(client, settings, root, home, args):
    _write(root / "docs" / "a.md", "x")
    doc = _data(client(["doc", "add", "docs/a.md"]))["id"]
    _sql(settings, "UPDATE documents SET source_path = '../outside.md' WHERE id = ?", doc)
    assert _error(client(["export", *args])) == {
        "type": "PathOutsideProjectError", "message": f"../outside.md is outside the project root {root.resolve()}"}


def test_export_help_names_all_and_every_registered_project(client):
    result = client(["export", "--help"])
    assert (result.exit_code, "--all" in _plain(result.stdout), "every registered project" in _plain(result.stdout)) == (0, True, True)


def test_an_empty_projects_export_holds_none_of_another_projects_comments_tags_or_refs(client, tmp_path: Path, monkeypatch, home):
    _project(client, tmp_path / "away", monkeypatch)
    first, second = _card(client, "First"), _card(client, "Second")
    _write(tmp_path / "away" / "notes.md", "far")
    _data(client(["doc", "add", "notes.md", "--tag", "far"]))
    _data(client(["comment", "add", first, "there", "--author", "claude"]))
    _data(client(["ref", "add", first, second]))
    monkeypatch.chdir(tmp_path / "home")
    [entry] = _data(client(["export"]))["projects"]
    assert (entry["comments"], entry["tags"], entry["refs"]) == ([], [], [])
