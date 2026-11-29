import ast
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from uuid import UUID

import pytest

from unlit.bootstrap.settings import Settings

ISSUE_KEYS = ["id", "kind", "title", "body", "status", "close_reason", "blocks", "created_at", "updated_at", "comments", "refs",
              "referenced_by"]
SEEDED = "2026-01-02T03:04:05+00:00"


def _data(result) -> dict:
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


def _issue_by_sql(settings: Settings, project_id: str, status: str = "open", close_reason: str | None = None,
                  title: str = "An issue") -> str:
    issue_id = "91919191-9191-4919-8919-919191919191"
    _sql(settings, "INSERT INTO entities (id, kind, project_id) VALUES (?, 'issue', ?)", issue_id, project_id)
    _sql(settings, "INSERT INTO issues (id, title, status, close_reason, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
         issue_id, title, status, close_reason, SEEDED, SEEDED)
    return issue_id


def _document_by_sql(settings: Settings, project_id: str) -> str:
    document_id = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"
    _sql(settings, "INSERT INTO entities (id, kind, project_id) VALUES (?, 'document', ?)", document_id, project_id)
    _sql(settings, "INSERT INTO documents (id, project_id, title, source_path, stem, content_hash, created_at, updated_at) "
                   "VALUES (?, ?, 'Notes', 'docs/notes.md', 'notes', 'h', ?, ?)", document_id, project_id, SEEDED, SEEDED)
    return document_id


def _project(client, folder: Path, monkeypatch) -> dict:
    folder.mkdir(parents=True)
    monkeypatch.chdir(folder)
    return _data(client(["init"]))


@pytest.fixture
def home(client, tmp_path: Path, monkeypatch) -> dict:
    return _project(client, tmp_path / "home", monkeypatch)


def test_issue_open_answers_an_open_issue_with_its_detail(client, home):
    issue = _data(client(["issue", "open", "--title", "Grammar ambiguity", "--body", "details"]))
    assert (list(issue), issue["kind"], issue["title"], issue["body"], issue["status"], issue["close_reason"]) == (
        ISSUE_KEYS, "issue", "Grammar ambiguity", "details", "open", None)
    assert (str(UUID(issue["id"], version=4)), issue["created_at"] == issue["updated_at"]) == (issue["id"], True)
    assert datetime.fromisoformat(issue["created_at"]).tzinfo is not None
    assert [issue[key] for key in ISSUE_KEYS[9:]] == [[], [], []]


def test_issue_open_keeps_a_title_and_body_exactly_as_given(client, settings, home):
    title = 'say "hi" \\ café ✓'
    issue = _data(client(["issue", "open", "--title", title, "--body", "line one\nline two"]))
    empty = _data(client(["issue", "open", "--title", "", "--body", ""]))
    stored = _sql(settings, "SELECT title, body FROM issues WHERE id IN (?, ?) ORDER BY title", issue["id"], empty["id"])
    assert ((issue["title"], issue["body"]), (empty["title"], empty["body"]), stored) == (
        (title, "line one\nline two"), ("", ""), [("", ""), (title, "line one\nline two")])


def test_issue_open_from_a_subfolder_lands_in_the_project(client, settings, tmp_path: Path, monkeypatch, home):
    deep = tmp_path / "home" / "sub" / "deeper"
    deep.mkdir(parents=True)
    monkeypatch.chdir(deep)
    issue = _data(client(["issue", "open", "--title", "Deep"]))
    assert _sql(settings, "SELECT project_id FROM entities WHERE id = ?", issue["id"]) == [(home["id"],)]


def test_issue_open_blocking_a_card_holds_it_back(client, home):
    card = _data(client(["add", "--title", "Work"]))["id"]
    issue = _data(client(["issue", "open", "--title", "Q", "--blocks", card, "--blocks", card]))
    shown = _data(client(["show", card]))
    assert (issue["blocks"], shown["status"], shown["blocked_by"], _data(client(["next"]))) == ([card], "blocked", [issue["id"]], [])


def test_issue_open_blocking_an_unknown_id_is_refused_and_writes_nothing(client, settings, home):
    card = _data(client(["add", "--title", "Work"]))["id"]
    error = _error(client(["issue", "open", "--title", "Q", "--blocks", card, "--blocks", "ghost"]))
    assert (error, _sql(settings, "SELECT id FROM issues"), _data(client(["show", card]))["blocked_by"]) == (
        {"type": "CardNotFoundError", "message": "no card with id ghost"}, [], [])


@pytest.mark.parametrize("seed, kept", [
    pytest.param(_issue_by_sql, 1, id="an issue id (brd test_project_scope.py:420 foreign_issue)"),
    pytest.param(_document_by_sql, 0, id="a document id (brd test_project_scope.py:420 foreign_document)"),
])
def test_issue_open_blocking_what_is_no_card_is_refused_and_writes_nothing(client, settings, home, seed, kept):
    entity_id = seed(settings, home["id"])
    error = _error(client(["issue", "open", "--title", "Q", "--blocks", entity_id]))
    assert (error, len(_sql(settings, "SELECT id FROM issues"))) == (
        {"type": "CardNotFoundError", "message": f"no card with id {entity_id}"}, kept)


def test_issue_open_blocking_another_projects_card_is_owned_here_and_holds_it_back(client, settings, tmp_path: Path, monkeypatch,
                                                                                   home):
    _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    issue = _data(client(["issue", "open", "--title", "Q", "--blocks", far]))
    owner = _sql(settings, "SELECT project_id FROM entities WHERE id = ?", issue["id"])
    assert (owner, issue["blocks"], _data(client(["show", far]))["status"]) == ([(home["id"],)], [far], "blocked")


def test_issue_open_outside_every_project_is_refused_and_writes_nothing(client, settings, tmp_path: Path, monkeypatch, home):
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert (_error(client(["issue", "open", "--title", "Q"])), _sql(settings, "SELECT id FROM issues")) == (
        {"type": "ProjectNotFoundError", "message": message}, [])


def test_issue_open_without_a_title_is_a_usage_error(client, home):
    result = client(["issue", "open"])
    assert (result.exit_code, result.stdout) == (2, "")


def test_issue_alone_shows_the_group_help(client, home):
    assert "Track bugs, questions, and findings." in client(["issue"]).output


def test_pretty_issue_open_is_the_python_text_of_its_detail(client, home):
    shown = _shown(client(["issue", "open", "--title", "Q", "--pretty"]))
    data = ast.literal_eval(shown)
    assert (shown.count("\n"), list(data), data["title"], data["status"]) == (1, ISSUE_KEYS, "Q", "open")


def test_a_pretty_refused_open_is_one_error_line(client, home):
    assert _refused(client(["issue", "open", "--title", "Q", "--blocks", "nope", "--human"])) == (
        "Error (CardNotFoundError): no card with id nope\n")
