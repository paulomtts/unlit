import hashlib
import json
import os
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from uuid import UUID

import pytest

from unlit.bootstrap.settings import Settings

SUMMARY_KEYS = ["id", "kind", "title", "source_path", "source_state", "tags", "created_at", "updated_at"]
DETAIL_KEYS = [*SUMMARY_KEYS, "content", "refs", "referenced_by", "project"]
INVALID = {"type": "InvalidTagError", "message": "invalid tag 'bad tag': use lowercase letters, digits, '-', '_' and '/'"}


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


def _backup(settings: Settings, document_id: str) -> Path:
    return settings.data_dir / "docs" / f"{document_id}.md"


def _backups(settings: Settings) -> list[str]:
    return sorted(path.name for path in (settings.data_dir / "docs").glob("*"))


def _project(client, folder: Path, monkeypatch) -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    return _data(client(["init"]))


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path / "home"


@pytest.fixture
def home(client, root: Path, monkeypatch) -> dict:
    return _project(client, root, monkeypatch)


@pytest.fixture
def away(client, tmp_path: Path, monkeypatch, home) -> dict:
    project = _project(client, tmp_path / "away", monkeypatch)
    _write(tmp_path / "away" / "docs" / "notes.md", "far")
    doc = _data(client(["doc", "add", "docs/notes.md"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    return {"project": project, "doc": doc}


@pytest.fixture
def litter(root: Path, tmp_path: Path, home) -> Path:
    _write(root / "notes.txt", "t")
    (root / "dir.md").mkdir()
    outside = _write(tmp_path / "elsewhere" / "outside.md", "o")
    (root / "docs").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "link.md").symlink_to(outside)
    return outside


def test_doc_add_registers_the_file_and_keeps_a_backup_of_its_bytes(client, settings, root, home):
    _write(root / "docs" / "a.md", "x")
    added = _data(client(["doc", "add", "docs/a.md"]))
    assert (list(added), added["kind"], added["title"], added["source_path"], added["source_state"], added["tags"]) == (
        SUMMARY_KEYS, "document", "a", "docs/a.md", "ok", [])
    assert (str(UUID(added["id"], version=4)), datetime.fromisoformat(added["created_at"]).utcoffset(), added["updated_at"]) == (
        added["id"], timedelta(0), added["created_at"])
    listed = [item["id"] for item in _data(client(["doc", "list"]))]
    assert (_backup(settings, added["id"]).read_bytes(), _backups(settings), listed) == (b"x", [f"{added['id']}.md"], [added["id"]])


def test_doc_add_with_a_title(client, root, home):
    _write(root / "docs" / "a.md", "x")
    assert _data(client(["doc", "add", "docs/a.md", "--title", "Alpha"]))["title"] == "Alpha"


def test_doc_add_from_a_subdirectory_registers_the_path_from_the_root(client, root, monkeypatch, home):
    _write(root / "docs" / "a.md", "x")
    (root / "src").mkdir()
    monkeypatch.chdir(root / "src")
    added = _data(client(["doc", "add", "../docs/a.md"]))
    assert (added["source_path"], added["source_state"], added["kind"]) == ("docs/a.md", "ok", "document")


@pytest.mark.parametrize("path, type, message", [
    pytest.param("notes.txt", "NotMarkdownError", "notes.txt is not a .md file", id="not markdown (brd test_cli_docs.py:27)"),
    pytest.param("ghost.md", "DocumentSourceNotFoundError", "ghost.md does not exist", id="an absent file"),
    pytest.param("dir.md", "DocumentSourceNotFoundError", "dir.md does not exist", id="a folder named .md is no file"),
])
def test_doc_add_of_what_is_no_markdown_file_is_refused_and_stores_nothing(client, settings, litter, path, type, message):
    assert (_error(client(["doc", "add", path])), _sql(settings, "SELECT id FROM documents"), _backups(settings)) == (
        {"type": type, "message": message}, [], [])


def test_doc_add_outside_the_root_is_refused_naming_the_path_and_the_real_root(client, settings, root, litter):
    paths = (str(litter), "docs/link.md", "../elsewhere/outside.md")
    errors = [_error(client(["doc", "add", path])) for path in paths]
    expected = [{"type": "PathOutsideProjectError", "message": f"{path} is outside the project root {root.resolve()}"} for path in paths]
    assert (errors, _sql(settings, "SELECT id FROM documents"), _backups(settings)) == (expected, [], [])


def test_doc_add_of_a_registered_path_or_stem_is_refused_and_stores_nothing_more(client, settings, root, home):
    _write(root / "docs" / "notes.md", "n")
    _write(root / "other" / "Notes.md", "N")
    first = _data(client(["doc", "add", "docs/notes.md"]))["id"]
    stem = ("a document named 'Notes' is already registered (docs/notes.md); rename one of the files so [[Notes]] stays "
            "unambiguous")
    assert (_error(client(["doc", "add", "docs/notes.md"])), _error(client(["doc", "add", "other/Notes.md"])),
            _sql(settings, "SELECT id FROM documents"), _backups(settings)) == (
        {"type": "DuplicatePathError", "message": f"docs/notes.md is already registered as document {first}"},
        {"type": "DuplicateStemError", "message": stem}, [(first,)], [f"{first}.md"])


def test_doc_list_follows_the_source_updated_ok_missing_then_lost(client, settings, root, home):
    source = _write(root / "docs" / "a.md", "x")
    added = _data(client(["doc", "add", "docs/a.md"]))
    none_gone = _data(client(["doc", "list", "--missing"]))
    source.write_text("y", encoding="utf-8")
    updated = _data(client(["doc", "list"]))[0]
    again = _data(client(["doc", "list"]))[0]
    refreshed = _backup(settings, added["id"]).read_bytes()
    source.unlink()
    missing = [(item["source_state"], item["id"]) for item in _data(client(["doc", "list", "--missing"]))]
    _backup(settings, added["id"]).unlink()
    lost = [item["source_state"] for item in _data(client(["doc", "list"]))]
    newer = datetime.fromisoformat(updated["updated_at"]) > datetime.fromisoformat(added["updated_at"])
    assert (none_gone, updated["source_state"], again["source_state"], refreshed, newer, missing, lost) == (
        [], "updated", "ok", b"y", True, [("missing", added["id"])], ["lost"])


def test_doc_list_refuses_a_stored_path_escaping_the_root_and_keeps_its_backup(client, settings, root, home):
    _write(root / "docs" / "a.md", "x")
    doc = _data(client(["doc", "add", "docs/a.md"]))["id"]
    _sql(settings, "UPDATE documents SET source_path = '../outside.md' WHERE id = ?", doc)
    assert (_error(client(["doc", "list"])), _backup(settings, doc).read_bytes()) == (
        {"type": "PathOutsideProjectError", "message": f"../outside.md is outside the project root {root.resolve()}"}, b"x")


def test_another_projects_documents_neither_count_nor_list(client, settings, root, home, away):
    _write(root / "docs" / "notes.md", "mine")
    mine = _data(client(["doc", "add", "docs/notes.md"]))["id"]
    listed = [item["id"] for item in _data(client(["doc", "list"]))]
    assert (listed, _backup(settings, away["doc"]).read_bytes()) == ([mine], b"far")


@pytest.mark.parametrize("where", ["", "sub/deeper"])
@pytest.mark.parametrize("flag", [[], ["--pretty"]])
def test_doc_list_names_nothing_of_the_other_project(client, root, monkeypatch, home, away, where, flag):
    _write(root / "docs" / "a.md", "x")
    mine = _data(client(["doc", "add", "docs/a.md"]))["id"]
    folder = root / where
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    shown = _shown(client(["doc", "list", *flag]))
    assert (mine in shown, away["doc"] in shown, away["project"]["id"] in shown) == (True, False, False)


@pytest.mark.parametrize("args", [
    pytest.param(["doc", "add", "x.md"], id="add"),
    pytest.param(["doc", "list"], id="list"),
    pytest.param(["doc", "update", "x"], id="update"),
    pytest.param(["doc", "restore", "x"], id="restore"),
    pytest.param(["doc", "add", "x.md", "--tag", "bad tag"], id="add with a bad tag, the project first"),
    pytest.param(["doc", "list", "--tag", "bad tag"], id="list with a bad tag, the project first"),
])
def test_a_doc_command_outside_every_project_is_refused(client, tmp_path: Path, monkeypatch, home, args):
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    monkeypatch.chdir(outside)
    assert _error(client(args)) == {
        "type": "ProjectNotFoundError", "message": f"no registered project at or above {outside.resolve()}; run `unlit init` there"}


def test_pretty_doc_text_is_brds(client, root, home):
    _write(root / "docs" / "a.md", "x")
    _write(root / "notes.txt", "t")
    empty = _shown(client(["doc", "list", "--pretty"]))
    added = _shown(client(["doc", "add", "docs/a.md", "--pretty"]))
    doc = _data(client(["doc", "list"]))[0]["id"]
    assert (empty, added.startswith("{'id': '"), "'source_state': 'ok'" in added, _shown(client(["doc", "list", "--human"])),
            _refused(client(["doc", "add", "notes.txt", "--pretty"]))) == (
        "\n", True, True, f"{doc}  [ok]  a  (docs/a.md)\n", "Error (NotMarkdownError): notes.txt is not a .md file\n")


def test_doc_add_without_a_path_is_a_usage_error(client, home):
    assert client(["doc", "add"]).exit_code == 2


def test_bare_doc_shows_the_group_help(client):
    assert "Register and track markdown documents." in client(["doc"]).output


def test_show_then_delete_of_a_document_keeps_its_source(client, settings, root, home):
    source = _write(root / "docs" / "a.md", "x")
    doc = _data(client(["doc", "add", "docs/a.md"]))["id"]
    shown = _data(client(["show", doc]))
    assert (list(shown), shown["content"], shown["source_state"], shown["refs"], shown["referenced_by"], shown["project"]) == (
        DETAIL_KEYS, "x", "ok", [], [], {"id": home["id"], "name": "home"})
    assert (_data(client(["delete", doc])), source.read_bytes(), _backups(settings), _data(client(["doc", "list"])),
            _error(client(["show", doc]))) == (
        {"deleted": [doc]}, b"x", [], [], {"type": "CardNotFoundError", "message": f"no card, issue, or document with id {doc}"})


def test_show_of_a_document_whose_source_is_gone_answers_its_backup_then_nothing(client, settings, root, home):
    source = _write(root / "docs" / "a.md", "x")
    doc = _data(client(["doc", "add", "docs/a.md"]))["id"]
    source.unlink()
    missing = _data(client(["show", doc]))
    _backup(settings, doc).unlink()
    lost = _data(client(["show", doc]))
    assert ((missing["source_state"], missing["content"]), (lost["source_state"], lost["content"])) == (("missing", "x"), ("lost", None))


def test_showing_a_card_syncs_the_documents_of_its_project(client, settings, root, home):
    source = _write(root / "docs" / "a.md", "x")
    added = _data(client(["doc", "add", "docs/a.md"]))
    card = _data(client(["add", "--title", "Work"]))["id"]
    source.write_text("y", encoding="utf-8")
    _data(client(["show", card]))
    backup = _backup(settings, added["id"]).read_bytes()
    listed = _data(client(["doc", "list"]))[0]
    newer = datetime.fromisoformat(listed["updated_at"]) > datetime.fromisoformat(added["updated_at"])
    assert (backup, listed["source_state"], newer) == (b"y", "ok", True)


def test_a_stored_path_escaping_the_root_fails_every_show_of_its_project(client, settings, root, home):
    _write(root / "docs" / "a.md", "x")
    doc = _data(client(["doc", "add", "docs/a.md"]))["id"]
    card = _data(client(["add", "--title", "Work"]))["id"]
    issue = _data(client(["issue", "open", "--title", "Q"]))["id"]
    _sql(settings, "UPDATE documents SET source_path = '../outside.md' WHERE id = ?", doc)
    error = {"type": "PathOutsideProjectError", "message": f"../outside.md is outside the project root {root.resolve()}"}
    assert [_error(client(["show", entity])) for entity in (card, issue, doc)] == [error] * 3


def test_a_document_of_another_project_is_shown_but_not_deleted(client, settings, home, away):
    refused = _error(client(["delete", away["doc"]]))
    shown = _data(client(["show", away["doc"]]))
    owner = away["project"]
    assert (refused, _backup(settings, away["doc"]).read_bytes(), shown["title"], shown["content"], shown["project"]) == (
        {"type": "DocumentNotFoundError",
         "message": f"no document with id {away['doc']} in this project; it belongs to project away ({owner['id']})"},
        b"far", "notes", "far", {"id": owner["id"], "name": "away"})


def test_a_document_whose_root_is_gone_shows_missing_from_another_project(client, tmp_path: Path, root, monkeypatch, home):
    _write(root / "docs" / "a.md", "x")
    doc = _data(client(["doc", "add", "docs/a.md"]))["id"]
    _project(client, tmp_path / "other", monkeypatch)
    root.rename(tmp_path / "moved")
    shown = _data(client(["show", doc]))
    assert (shown["source_state"], shown["content"]) == ("missing", "x")


@pytest.mark.parametrize("where", ["", "sub/deeper"])
@pytest.mark.parametrize("flag", [[], ["--pretty"]])
def test_show_of_an_own_document_names_nothing_of_the_other_project(client, root, monkeypatch, home, away, where, flag):
    _write(root / "docs" / "a.md", "x")
    mine = _data(client(["doc", "add", "docs/a.md"]))["id"]
    folder = root / where
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    shown = _shown(client(["show", mine, *flag]))
    assert (mine in shown, away["doc"] in shown, away["project"]["id"] in shown) == (True, False, False)


def test_forgetting_a_project_removes_its_backups_and_keeps_the_others(client, settings, tmp_path: Path, root, monkeypatch, home, away):
    _write(root / "docs" / "a.md", "x")
    mine = _data(client(["doc", "add", "docs/a.md"]))["id"]
    monkeypatch.chdir(tmp_path / "away")
    _data(client(["forget"]))
    monkeypatch.chdir(root)
    assert (_backups(settings), _data(client(["show", mine]))["source_state"]) == ([f"{mine}.md"], "ok")


def test_pretty_show_of_a_document_is_brds_text(client, root, home):
    _write(root / "docs" / "notes.md", "# Notes\n")
    doc = _data(client(["doc", "add", "docs/notes.md"]))["id"]
    lines = _shown(client(["show", doc, "--human"])).split("\n")
    assert lines == [f"notes  [ok]  ({doc})", "path: docs/notes.md", "", "# Notes", "", ""]


@pytest.fixture
def pair(client, root: Path, litter: Path) -> tuple[str, str]:
    _write(root / "docs" / "a.md", "x")
    _write(root / "docs" / "b.md", "y")
    _write(root / "other" / "B.md", "z")
    return _data(client(["doc", "add", "docs/a.md"]))["id"], _data(client(["doc", "add", "docs/b.md"]))["id"]


def test_doc_update_syncs_an_edit_then_records_a_rename_and_a_title(client, settings, root, home):
    source = _write(root / "docs" / "a.md", "v1")
    doc = _data(client(["doc", "add", "docs/a.md"]))["id"]
    source.write_text("v2", encoding="utf-8")
    synced = _data(client(["doc", "update", doc]))
    backup = _backup(settings, doc).read_bytes()
    source.rename(root / "docs" / "b.md")
    renamed = _data(client(["doc", "update", doc, "--path", "docs/b.md", "--title", "Bee"]))
    listed = _data(client(["doc", "list"]))[0]
    shown = _data(client(["show", doc]))
    assert (list(synced), synced["source_state"], backup, list(renamed)) == (SUMMARY_KEYS, "updated", b"v2", SUMMARY_KEYS)
    assert [(item["source_path"], item["title"], item["source_state"]) for item in (renamed, listed, shown)] == [
        ("docs/b.md", "Bee", "ok")] * 3


@pytest.mark.parametrize("path, type, message", [
    pytest.param("../elsewhere/outside.md", "PathOutsideProjectError", "../elsewhere/outside.md is outside the project root {root}",
                 id="outside the root"),
    pytest.param("docs/link.md", "PathOutsideProjectError", "docs/link.md is outside the project root {root}",
                 id="a symlink inside to a file outside"),
    pytest.param("notes.txt", "NotMarkdownError", "notes.txt is not a .md file", id="not markdown"),
    pytest.param("ghost.md", "DocumentSourceNotFoundError", "ghost.md does not exist", id="an absent file"),
    pytest.param("dir.md", "DocumentSourceNotFoundError", "dir.md does not exist", id="a folder named .md is no file"),
    pytest.param("docs/b.md", "DuplicatePathError", "docs/b.md is already registered as document {second}", id="another document's path"),
    pytest.param("other/B.md", "DuplicateStemError",
                 "a document named 'B' is already registered (docs/b.md); rename one of the files so [[B]] stays unambiguous",
                 id="another document's stem"),
])
def test_a_refused_doc_update_changes_no_row(client, settings, root, pair, path, type, message):
    first, second = pair
    before = _sql(settings, "SELECT * FROM documents ORDER BY id")
    error = _error(client(["doc", "update", first, "--path", path, "--title", "New"]))
    assert (error, _sql(settings, "SELECT * FROM documents ORDER BY id")) == (
        {"type": type, "message": message.format(root=root.resolve(), second=second)}, before)


@pytest.mark.parametrize("verb", ["update", "restore"])
def test_a_doc_command_on_an_unknown_id_or_a_cards_is_refused(client, home, verb):
    card = _data(client(["add", "--title", "Work"]))["id"]
    assert [_error(client(["doc", verb, target])) for target in ("nope", card)] == [
        {"type": "DocumentNotFoundError", "message": f"no document with id {target}"} for target in ("nope", card)]


@pytest.mark.parametrize("args", [
    pytest.param(["doc", "update"], id="update, a sync (brd test_cli.py:1224)"),
    pytest.param(["doc", "update", "--title", "Mine"], id="update with a title (brd test_project_scope.py:688)"),
    pytest.param(["doc", "update", "--path", "docs/notes.md"], id="update with a path"),
    pytest.param(["doc", "restore", "--force"], id="restore with force (brd test_project_scope.py:696)"),
    pytest.param(["doc", "restore"], id="restore (brd test_cli.py:1224)"),
])
def test_a_doc_command_on_another_projects_document_is_refused_and_writes_nothing(client, settings, tmp_path: Path, root, away, args):
    mine = _write(root / "docs" / "notes.md", "mine")
    far = _write(tmp_path / "away" / "docs" / "notes.md", "edited")
    row = _sql(settings, "SELECT * FROM documents WHERE id = ?", away["doc"])
    owner = away["project"]
    refused = _error(client([*args, away["doc"]]))
    assert (refused, _sql(settings, "SELECT * FROM documents WHERE id = ?", away["doc"]), _backup(settings, away["doc"]).read_bytes(),
            far.read_bytes(), mine.read_bytes()) == (
        {"type": "DocumentNotFoundError",
         "message": f"no document with id {away['doc']} in this project; it belongs to project away ({owner['id']})"},
        row, b"far", b"edited", b"mine")


@pytest.mark.parametrize("args", [
    pytest.param(["doc", "update"], id="update without an id"),
    pytest.param(["doc", "update", "x", "--tag", "t"], id="update with a tag"),
    pytest.param(["doc", "restore"], id="restore without an id"),
])
def test_a_doc_command_without_its_id_or_with_an_unknown_option_is_a_usage_error(client, home, args):
    assert client(args).exit_code == 2


def test_doc_restore_refuses_a_differing_source_forces_recreates_and_leaves_a_match(client, settings, root, home):
    source = _write(root / "docs" / "a.md", "v1")
    doc = _data(client(["doc", "add", "docs/a.md"]))["id"]
    source.write_text("local edit", encoding="utf-8")
    conflict = _error(client(["doc", "restore", doc]))
    kept = source.read_bytes()
    forced = _data(client(["doc", "restore", doc, "--force"]))
    after_force = source.read_bytes()
    source.unlink()
    (root / "docs").rmdir()
    recreated = _data(client(["doc", "restore", doc]))
    after_recreate = source.read_bytes()
    os.utime(source, ns=(1_000_000_000, 1_000_000_000))
    matching = _data(client(["doc", "restore", doc, "--force"]))
    assert (conflict, kept, after_force, after_recreate, source.stat().st_mtime_ns) == (
        {"type": "RestoreConflictError", "message": "docs/a.md exists and differs from unlit's backup; pass --force to overwrite it"},
        b"local edit", b"v1", b"v1", 1_000_000_000)
    assert [(list(item), item["source_state"], item["source_path"]) for item in (forced, recreated, matching)] == [
        (SUMMARY_KEYS, "ok", "docs/a.md")] * 3


def test_doc_restore_without_a_backup_is_refused(client, settings, root, home):
    _write(root / "docs" / "a.md", "v1")
    doc = _data(client(["doc", "add", "docs/a.md"]))["id"]
    _backup(settings, doc).unlink()
    assert _error(client(["doc", "restore", doc])) == {
        "type": "DocumentContentLostError", "message": f"no backup exists for document {doc}"}


def test_doc_restore_of_a_stored_path_escaping_the_root_is_refused_even_with_force(client, settings, tmp_path: Path, root, home):
    _write(root / "docs" / "a.md", "v1")
    doc = _data(client(["doc", "add", "docs/a.md"]))["id"]
    outside = _write(tmp_path / "outside.md", "secret")
    _sql(settings, "UPDATE documents SET source_path = '../outside.md' WHERE id = ?", doc)
    assert (_error(client(["doc", "restore", doc, "--force"])), outside.read_bytes()) == (
        {"type": "PathOutsideProjectError", "message": f"../outside.md is outside the project root {root.resolve()}"}, b"secret")


def test_pretty_doc_restore_is_the_summary_text_and_a_refusal_is_one_error_line(client, root, home):
    source = _write(root / "docs" / "a.md", "v1")
    doc = _data(client(["doc", "add", "docs/a.md"]))["id"]
    restored = _shown(client(["doc", "restore", doc, "--human"]))
    source.write_text("local edit", encoding="utf-8")
    refused = _refused(client(["doc", "restore", doc, "--pretty"]))
    assert (restored.startswith("{'id': '"), "'source_state': 'ok'" in restored, restored.count("\n"), refused) == (
        True, True, 1, "Error (RestoreConflictError): docs/a.md exists and differs from unlit's backup; pass --force to overwrite it\n")


def test_doc_add_with_tags_stores_them_normalised_sorted_and_once(client, root, home):
    _write(root / "docs" / "a.md", "x")
    added = _data(client(["doc", "add", "docs/a.md", "--title", "Alpha", "--tag", "design", "--tag", "#WIP", "--tag", "Design"]))
    assert (added["title"], added["tags"], _data(client(["tag", "list", added["id"]]))["tags"]) == (
        "Alpha", ["design", "wip"], ["design", "wip"])


def test_doc_add_with_an_invalid_tag_stores_nothing(client, settings, root, home):
    _write(root / "docs" / "a.md", "x")
    refused = _error(client(["doc", "add", "docs/a.md", "--tag", "ok", "--tag", "bad tag"]))
    assert (refused, _data(client(["doc", "list"])), _backups(settings), _sql(settings, "SELECT entity_id, tag FROM tags")) == (
        INVALID, [], [], [])


def test_doc_list_with_tags_keeps_the_documents_holding_every_one(client, root, home):
    _write(root / "docs" / "a.md", "x")
    _write(root / "docs" / "b.md", "y")
    a = _data(client(["doc", "add", "docs/a.md", "--tag", "x", "--tag", "y"]))["id"]
    b = _data(client(["doc", "add", "docs/b.md", "--tag", "x"]))["id"]
    only = [item["id"] for item in _data(client(["doc", "list", "--tag", "x", "--tag", "y"]))]
    both = [item["id"] for item in _data(client(["doc", "list", "--tag", "X"]))]
    assert (only, both, _error(client(["doc", "list", "--tag", "bad tag"]))) == ([a], [a, b], INVALID)


def test_doc_list_with_an_invalid_tag_syncs_nothing(client, settings, root, home):
    source = _write(root / "docs" / "a.md", "x")
    doc = _data(client(["doc", "add", "docs/a.md"]))["id"]
    source.write_text("y", encoding="utf-8")
    refused = _error(client(["doc", "list", "--tag", "bad tag"]))
    stored = _sql(settings, "SELECT content_hash FROM documents WHERE id = ?", doc)
    assert (refused, _backup(settings, doc).read_bytes(), stored) == (INVALID, b"x", [(hashlib.sha256(b"x").hexdigest(),)])


def test_show_answers_a_documents_tags_and_delete_removes_them(client, root, home):
    _write(root / "docs" / "a.md", "hello")
    doc = _data(client(["doc", "add", "docs/a.md", "--tag", "x"]))["id"]
    shown = _data(client(["show", doc]))
    assert (shown["content"], shown["tags"], shown["source_state"]) == ("hello", ["x"], "ok")
    assert (_data(client(["delete", doc])), _data(client(["tag", "list"]))) == ({"deleted": [doc]}, [])


def test_doc_update_and_restore_answer_the_stored_tags(client, root, home):
    source = _write(root / "docs" / "a.md", "x")
    doc = _data(client(["doc", "add", "docs/a.md", "--tag", "x"]))["id"]
    updated = _data(client(["doc", "update", doc]))
    source.unlink()
    restored = _data(client(["doc", "restore", doc]))
    assert (updated["tags"], restored["tags"]) == (["x"], ["x"])


def test_another_projects_document_shows_its_tags_and_never_lists_here(client, tmp_path: Path, monkeypatch, home, away):
    monkeypatch.chdir(tmp_path / "away")
    _data(client(["tag", "add", away["doc"], "t"]))
    monkeypatch.chdir(tmp_path / "home")
    assert (_data(client(["show", away["doc"]]))["tags"], _data(client(["doc", "list", "--tag", "t"])), _data(client(["tag", "list"]))) == (
        ["t"], [], [])


def test_pretty_text_shows_a_documents_tags(client, root, home):
    _write(root / "docs" / "notes.md", "# Notes\n")
    doc = _data(client(["doc", "add", "docs/notes.md", "--tag", "design"]))["id"]
    lines = _shown(client(["show", doc, "--human"])).split("\n")
    listed = _shown(client(["doc", "list", "--human"]))
    assert (lines[:3], listed) == (
        [f"notes  [ok]  ({doc})", "path: docs/notes.md", "tags: #design"], f"{doc}  [ok]  notes  (docs/notes.md)  #design\n")


def test_doc_list_answers_every_document_and_missing_keeps_only_the_gone_one(client, root, home):
    _write(root / "docs" / "a.md", "")
    _write(root / "docs" / "b.md", "")
    a = _data(client(["doc", "add", "docs/a.md", "--tag", "x", "--tag", "y"]))["id"]
    b = _data(client(["doc", "add", "docs/b.md", "--tag", "x"]))["id"]
    listed = [item["id"] for item in _data(client(["doc", "list"]))]
    (root / "docs" / "b.md").unlink()
    missing = [(item["id"], item["source_state"]) for item in _data(client(["doc", "list", "--missing"]))]
    assert (listed, missing) == ([a, b], [(b, "missing")])


def test_showing_another_projects_document_syncs_none_of_this_projects(client, settings, root, away):
    source = _write(root / "docs" / "mine.md", "old")
    mine = _data(client(["doc", "add", "docs/mine.md"]))["id"]
    source.write_text("new", encoding="utf-8")
    row = _sql(settings, "SELECT * FROM documents WHERE id = ?", mine)
    _data(client(["show", away["doc"]]))
    assert (_sql(settings, "SELECT * FROM documents WHERE id = ?", mine), _backup(settings, mine).read_bytes()) == (row, b"old")
