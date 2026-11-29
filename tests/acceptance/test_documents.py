import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from uuid import UUID

import pytest

from unlit.bootstrap.settings import Settings

SUMMARY_KEYS = ["id", "kind", "title", "source_path", "source_state", "tags", "created_at", "updated_at"]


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
    assert _data(client(["doc", "add", "../docs/a.md"]))["source_path"] == "docs/a.md"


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


def test_doc_add_without_a_path_or_with_a_tag_is_a_usage_error(client, home):
    assert [client(args).exit_code for args in (["doc", "add"], ["doc", "add", "a.md", "--tag", "t"])] == [2, 2]


def test_bare_doc_shows_the_group_help(client):
    assert "Register and track markdown documents." in client(["doc"]).output
