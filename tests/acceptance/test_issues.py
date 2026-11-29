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
    shown = _data(client(["show", far]))
    assert (owner, issue["blocks"], shown["blocked_by"], shown["status"]) == ([(home["id"],)], [far], [issue["id"]], "blocked")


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


def test_issue_list_answers_the_projects_issues_oldest_first(client, home):
    first = _data(client(["issue", "open", "--title", "First"]))["id"]
    second = _data(client(["issue", "open", "--title", "Second"]))["id"]
    listed = _data(client(["issue", "list"]))
    assert ([item["id"] for item in listed], [list(item) for item in listed]) == ([first, second], [ISSUE_KEYS] * 2)


def test_issue_list_of_a_new_project_is_empty(client, home):
    assert _data(client(["issue", "list"])) == []


def test_issue_list_filters_by_stored_status(client, settings, home):
    opened = _data(client(["issue", "open", "--title", "Q"]))["id"]
    closed = _issue_by_sql(settings, home["id"], "closed", "wontfix")
    shut = [(item["id"], item["status"], item["close_reason"]) for item in _data(client(["issue", "list", "--status", "closed"]))]
    still = [item["id"] for item in _data(client(["issue", "list", "--status", "open"]))]
    assert (shut, still) == ([(closed, "closed", "wontfix")], [opened])


@pytest.mark.parametrize("status", [
    pytest.param("opne", id="a misspelling (brd test_cli_issues.py:72)"),
    pytest.param("", id="an empty status"),
    pytest.param("Open", id="case matters"),
])
def test_issue_list_refuses_an_unknown_status(client, home, status):
    assert _error(client(["issue", "list", "--status", status])) == {
        "type": "InvalidStatusError", "message": f"invalid issue status {status!r}; use one of open, closed"}


def test_a_refused_open_lists_no_issue(client, home):
    _error(client(["issue", "open", "--title", "Q", "--blocks", "ghost"]))
    assert _data(client(["issue", "list"])) == []


def test_issue_list_answers_only_the_current_projects_issues(client, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["issue", "open", "--title", "Mine"]))["id"]
    _project(client, tmp_path / "away", monkeypatch)
    theirs = _data(client(["issue", "open", "--title", "Theirs"]))["id"]
    away = [item["id"] for item in _data(client(["issue", "list"]))]
    monkeypatch.chdir(tmp_path / "home")
    opened = [item["id"] for item in _data(client(["issue", "list", "--status", "open"]))]
    assert ([item["id"] for item in _data(client(["issue", "list"]))], opened, away) == ([mine], [mine], [theirs])


def test_an_issue_blocking_another_projects_card_is_listed_where_it_was_opened(client, tmp_path: Path, monkeypatch, home):
    _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    issue = _data(client(["issue", "open", "--title", "Q", "--blocks", far]))["id"]
    here = [item["id"] for item in _data(client(["issue", "list"]))]
    monkeypatch.chdir(tmp_path / "away")
    assert (here, _data(client(["issue", "list"])), _data(client(["show", far]))["status"]) == ([issue], [], "blocked")


@pytest.mark.parametrize("args", [
    pytest.param(["issue", "list"], id="list"),
    pytest.param(["issue", "list", "--status", "opne"], id="list with a bad status, the project checked first"),
])
def test_issue_list_outside_every_project_is_refused(client, tmp_path: Path, monkeypatch, home, args):
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert _error(client(args)) == {"type": "ProjectNotFoundError", "message": message}


def test_pretty_issue_list_is_one_line_per_issue(client, settings, home):
    issue = _data(client(["issue", "open", "--title", "Q"]))["id"]
    assert _shown(client(["issue", "list", "--pretty"])) == f"{issue}  [open]  Q\n"


def test_pretty_issue_list_of_a_new_project_is_one_empty_line(client, home):
    assert _shown(client(["issue", "list", "--human"])) == "\n"


def _away_marker(client, tmp_path: Path, monkeypatch) -> dict:
    mine = _data(client(["issue", "open", "--title", "HOME-MARKER"]))["id"]
    _project(client, tmp_path / "away", monkeypatch)
    theirs = _data(client(["issue", "open", "--title", "AWAY-MARKER"]))["id"]
    return {"mine": mine, "theirs": theirs}


@pytest.mark.parametrize("where", [
    pytest.param(".", id="from the project's root (brd test_cli_leak_guard.py:143)"),
    pytest.param("sub/deeper", id="from a subfolder (brd test_cli_leak_guard.py:150)"),
])
def test_issue_list_never_leaks_another_projects_issues(client, tmp_path: Path, monkeypatch, home, where):
    ids = _away_marker(client, tmp_path, monkeypatch)
    folder = tmp_path / "home" / where
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    outputs = [_shown(client(args)).strip() for args in (["issue", "list"], ["issue", "list", "--pretty"])]
    assert ([("AWAY-MARKER" in out, ids["theirs"] in out, ids["mine"] in out) for out in outputs]) == [(False, False, True)] * 2


def test_issue_update_writes_the_title_and_keeps_the_creation_time(client, home):
    issue = _data(client(["issue", "open", "--title", "Q", "--body", "kept"]))
    updated = _data(client(["issue", "update", issue["id"], "--title", "Renamed"]))
    assert (updated["title"], updated["body"], updated["created_at"], updated["updated_at"] >= updated["created_at"]) == (
        "Renamed", "kept", issue["created_at"], True)


def test_issue_update_writes_an_empty_body(client, home):
    issue = _data(client(["issue", "open", "--title", "Q", "--body", "gone"]))["id"]
    assert _data(client(["issue", "update", issue, "--body", ""]))["body"] == ""


def test_issue_update_with_no_field_writes_nothing(client, settings, home):
    issue = _issue_by_sql(settings, home["id"])
    updated = _data(client(["issue", "update", issue]))
    assert (updated["title"], updated["updated_at"]) == ("An issue", SEEDED)


def test_issue_update_of_a_closed_issue_keeps_its_status_and_reason(client, settings, home):
    issue = _issue_by_sql(settings, home["id"], "closed", "wontfix")
    updated = _data(client(["issue", "update", issue, "--title", "x"]))
    assert (updated["title"], updated["status"], updated["close_reason"]) == ("x", "closed", "wontfix")


def test_issue_update_of_another_projects_issue_is_refused_and_writes_nothing(client, settings, tmp_path: Path, monkeypatch, home):
    away = _project(client, tmp_path / "away", monkeypatch)
    theirs = _data(client(["issue", "open", "--title", "Theirs"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    message = f"no issue with id {theirs} in this project; it belongs to project away ({away['id']})"
    errors = [_error(client(["issue", "update", theirs, *args])) for args in (["--title", "x"], [])]
    assert (errors, _sql(settings, "SELECT title FROM issues")) == (
        [{"type": "IssueNotFoundError", "message": message}] * 2, [("Theirs",)])


def test_issue_update_of_a_card_and_update_of_an_issue_are_refused(client, home):
    card = _data(client(["add", "--title", "Work"]))["id"]
    issue = _data(client(["issue", "open", "--title", "Q"]))["id"]
    assert (_error(client(["issue", "update", card, "--title", "x"])), _error(client(["update", issue, "--title", "x"]))) == (
        {"type": "IssueNotFoundError", "message": f"no issue with id {card}"},
        {"type": "CardNotFoundError", "message": f"no card with id {issue}"})


def test_issue_update_outside_every_project_is_refused(client, tmp_path: Path, monkeypatch, home):
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert _error(client(["issue", "update", "X", "--title", "x"])) == {"type": "ProjectNotFoundError", "message": message}


def test_issue_update_without_an_id_is_a_usage_error(client, home):
    result = client(["issue", "update"])
    assert (result.exit_code, result.stdout) == (2, "")


def test_a_pretty_refused_update_is_one_error_line(client, home):
    assert _refused(client(["issue", "update", "nope", "--title", "x", "--pretty"])) == (
        "Error (IssueNotFoundError): no issue with id nope\n")


def test_show_of_an_issue_answers_its_detail_and_its_project(client, home):
    card = _data(client(["add", "--title", "Work"]))["id"]
    issue = _data(client(["issue", "open", "--title", "Q", "--blocks", card]))["id"]
    shown = _data(client(["show", issue]))
    assert (list(shown), shown["blocks"], shown["project"]) == ([*ISSUE_KEYS, "project"], [card], {"id": home["id"], "name": "home"})


def test_show_of_another_projects_issue_answers_it_with_that_project(client, tmp_path: Path, monkeypatch, home):
    away = _project(client, tmp_path / "away", monkeypatch)
    theirs = _data(client(["issue", "open", "--title", "Theirs"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    shown = _data(client(["show", theirs]))
    assert (shown["title"], shown["status"], shown["project"]) == ("Theirs", "open", {"id": away["id"], "name": "away"})


@pytest.mark.parametrize("args", [
    pytest.param([], id="without cascade (brd test_cli_issues.py:55)"),
    pytest.param(["--cascade"], id="cascade is ignored for an issue"),
])
def test_delete_of_an_issue_frees_the_card_it_blocked(client, home, args):
    card = _data(client(["add", "--title", "Work"]))["id"]
    issue = _data(client(["issue", "open", "--title", "Q", "--blocks", card]))["id"]
    deleted = _data(client(["delete", issue, *args]))
    shown = _data(client(["show", card]))
    assert (deleted, _data(client(["issue", "list"])), shown["status"], shown["blocked_by"]) == ({"deleted": [issue]}, [], "todo", [])


def test_delete_of_another_projects_issue_is_refused_and_deletes_nothing(client, tmp_path: Path, monkeypatch, home):
    away = _project(client, tmp_path / "away", monkeypatch)
    theirs = _data(client(["issue", "open", "--title", "Theirs"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    message = f"no issue with id {theirs} in this project; it belongs to project away ({away['id']})"
    errors = [_error(client(["delete", theirs, *args])) for args in ([], ["--cascade"])]
    monkeypatch.chdir(tmp_path / "away")
    assert (errors, [item["id"] for item in _data(client(["issue", "list"]))]) == (
        [{"type": "IssueNotFoundError", "message": message}] * 2, [theirs])


def test_a_deleted_card_leaves_the_blocks_of_the_issue(client, home):
    gone = _data(client(["add", "--title", "Gone"]))["id"]
    kept = _data(client(["add", "--title", "Kept"]))["id"]
    issue = _data(client(["issue", "open", "--title", "Q", "--blocks", gone, "--blocks", kept]))["id"]
    _data(client(["delete", gone]))
    assert _data(client(["show", issue]))["blocks"] == [kept]


def test_pretty_show_of_an_issue_is_brds_text(client, home):
    card = _data(client(["add", "--title", "Work"]))["id"]
    issue = _data(client(["issue", "open", "--title", "Q", "--body", "line one\nline two", "--blocks", card]))["id"]
    assert _shown(client(["show", issue, "--human"])) == f"Q  [open]  ({issue})\nblocks: [[Work]]\n\nline one\nline two\n"


def test_pretty_show_of_a_closed_issue_names_its_reason(client, settings, home):
    issue = _issue_by_sql(settings, home["id"], "closed", "wontfix", "Q")
    assert _shown(client(["show", issue, "--pretty"])) == f"Q  [closed: wontfix]  ({issue})\n"


def test_pretty_show_of_a_card_names_the_issue_blocking_it(client, home):
    card = _data(client(["add", "--title", "Work"]))["id"]
    _data(client(["issue", "open", "--title", "Grammar ambiguity", "--blocks", card]))
    assert "blocked by: [[Grammar ambiguity]] (issue, open)" in _shown(client(["show", card, "--pretty"]))


def test_show_and_delete_of_an_unknown_id_are_unchanged(client, home):
    message = {"type": "CardNotFoundError", "message": "no card, issue, or document with id nope"}
    assert (_error(client(["show", "nope"])), _error(client(["delete", "nope"]))) == (message, message)


@pytest.mark.parametrize("where", [
    pytest.param(".", id="from the project's root (brd test_cli_leak_guard.py:143)"),
    pytest.param("sub/deeper", id="from a subfolder (brd test_cli_leak_guard.py:150)"),
])
def test_show_of_a_home_issue_never_leaks_another_projects_issues(client, tmp_path: Path, monkeypatch, home, where):
    ids = _away_marker(client, tmp_path, monkeypatch)
    folder = tmp_path / "home" / where
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    outputs = [_shown(client(["show", ids["mine"], *flag])) for flag in ([], ["--pretty"])]
    assert [("AWAY-MARKER" in out, ids["theirs"] in out, "HOME-MARKER" in out) for out in outputs] == [(False, False, True)] * 2


CLOSE_MEH = "invalid close reason 'meh'; use one of resolved, wontfix, duplicate"


def test_issue_close_answers_the_issue_closed_with_its_reason(client, settings, home):
    issue = _data(client(["issue", "open", "--title", "Q"]))
    closed = _data(client(["issue", "close", issue["id"], "--reason", "wontfix"]))
    stored = _sql(settings, "SELECT status, close_reason FROM issues WHERE id = ?", issue["id"])
    assert (list(closed), closed["status"], closed["close_reason"], closed["created_at"], closed["updated_at"] >= closed["created_at"],
            stored) == (ISSUE_KEYS, "closed", "wontfix", issue["created_at"], True, [("closed", "wontfix")])


def test_issue_close_without_a_reason_closes_it_resolved(client, home):
    issue = _data(client(["issue", "open", "--title", "Q"]))["id"]
    assert _data(client(["issue", "close", issue]))["close_reason"] == "resolved"


def test_issue_close_from_a_subfolder_closes_the_projects_issue(client, tmp_path: Path, monkeypatch, home):
    issue = _data(client(["issue", "open", "--title", "Q"]))["id"]
    deep = tmp_path / "home" / "sub" / "deeper"
    deep.mkdir(parents=True)
    monkeypatch.chdir(deep)
    assert _data(client(["issue", "close", issue]))["status"] == "closed"


def test_issue_list_after_a_close_filters_by_status(client, home):
    first = _data(client(["issue", "open", "--title", "a"]))["id"]
    second = _data(client(["issue", "open", "--title", "b"]))["id"]
    _data(client(["issue", "close", second]))
    filters = ([], ["--status", "open"], ["--status", "closed"])
    lists = [[item["id"] for item in _data(client(["issue", "list", *args]))] for args in filters]
    assert (lists, _data(client(["issue", "list", "--status", "closed"]))[0]["close_reason"]) == (
        [[first, second], [first], [second]], "resolved")


@pytest.mark.parametrize("reason", [
    pytest.param("resolved", id="resolved (brd test_cli_issues.py:22)"),
    pytest.param("wontfix", id="wontfix (brd test_issues.py:66)"),
    pytest.param("duplicate", id="duplicate"),
])
def test_issue_close_releases_the_card_it_blocks(client, home, reason):
    card = _data(client(["add", "--title", "Work"]))["id"]
    issue = _data(client(["issue", "open", "--title", "Q", "--blocks", card]))["id"]
    before = _data(client(["show", card]))["status"]
    _data(client(["issue", "close", issue, "--reason", reason]))
    shown = _data(client(["show", card]))
    entry = shown["blockers"][0]
    assert (before, shown["status"], shown["blocked_by"], entry["status"], entry["released"],
            [item["id"] for item in _data(client(["next"]))]) == ("blocked", "todo", [issue], "closed", True, [card])


def test_issue_close_releases_the_card_in_the_tree(client, home):
    card = _data(client(["add", "--title", "Work"]))["id"]
    issue = _data(client(["issue", "open", "--title", "Q", "--blocks", card]))["id"]
    _data(client(["issue", "close", issue]))
    assert _data(client(["tree"]))[0]["status"] == "todo"


def test_issue_close_releases_another_projects_card(client, tmp_path: Path, monkeypatch, home):
    _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    issue = _data(client(["issue", "open", "--title", "Q", "--blocks", far]))["id"]
    _data(client(["issue", "close", issue]))
    assert _data(client(["show", far]))["status"] == "todo"


def test_issue_close_of_another_projects_issue_is_refused_and_writes_nothing(client, tmp_path: Path, monkeypatch, home):
    away = _project(client, tmp_path / "away", monkeypatch)
    theirs = _data(client(["issue", "open", "--title", "Theirs"]))
    monkeypatch.chdir(tmp_path / "home")
    message = f"no issue with id {theirs['id']} in this project; it belongs to project away ({away['id']})"
    error = _error(client(["issue", "close", theirs["id"]]))
    shown = _data(client(["show", theirs["id"]]))
    assert (error, shown["status"], shown["close_reason"], shown["updated_at"]) == (
        {"type": "IssueNotFoundError", "message": message}, "open", None, theirs["updated_at"])


def test_issue_close_of_an_unknown_id_or_a_card_is_refused(client, home):
    card = _data(client(["add", "--title", "Work"]))["id"]
    assert (_error(client(["issue", "close", "nope"])), _error(client(["issue", "close", card]))) == (
        {"type": "IssueNotFoundError", "message": "no issue with id nope"},
        {"type": "IssueNotFoundError", "message": f"no issue with id {card}"})


def test_issue_close_with_a_bad_reason_is_refused_and_leaves_it_open(client, home):
    issue = _data(client(["issue", "open", "--title", "Q"]))["id"]
    errors = [_error(client(["issue", "close", target, "--reason", "meh"])) for target in (issue, "nope")]
    assert (errors, _data(client(["show", issue]))["status"]) == ([{"type": "InvalidCloseReasonError", "message": CLOSE_MEH}] * 2, "open")


def test_issue_close_with_an_empty_reason_is_refused(client, home):
    issue = _data(client(["issue", "open", "--title", "Q"]))["id"]
    assert _error(client(["issue", "close", issue, "--reason", ""])) == {
        "type": "InvalidCloseReasonError", "message": "invalid close reason ''; use one of resolved, wontfix, duplicate"}


def test_issue_close_outside_every_project_is_refused(client, tmp_path: Path, monkeypatch, home):
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    errors = [_error(client(["issue", "close", "X", *args])) for args in ([], ["--reason", "meh"])]
    assert errors == [{"type": "ProjectNotFoundError", "message": message}] * 2


def test_issue_close_without_an_id_is_a_usage_error(client, home):
    result = client(["issue", "close"])
    assert (result.exit_code, result.stdout) == (2, "")


def test_pretty_issue_close_is_the_python_text_of_its_detail(client, home):
    issue = _data(client(["issue", "open", "--title", "Q"]))["id"]
    shown = _shown(client(["issue", "close", issue, "--reason", "wontfix", "--pretty"]))
    data = ast.literal_eval(shown)
    assert (shown.count("\n"), list(data), data["status"], data["close_reason"]) == (1, ISSUE_KEYS, "closed", "wontfix")


def test_pretty_show_after_a_close_names_the_reason_and_the_released_blocker(client, home):
    card = _data(client(["add", "--title", "Work"]))["id"]
    issue = _data(client(["issue", "open", "--title", "Q", "--blocks", card]))["id"]
    _data(client(["issue", "close", issue, "--reason", "wontfix"]))
    first = _shown(client(["show", issue, "--human"])).splitlines()[0]
    assert (first, "blocked by: [[Q]] (issue, closed)" in _shown(client(["show", card, "--pretty"]))) == (
        f"Q  [closed: wontfix]  ({issue})", True)


def test_a_pretty_refused_close_is_one_error_line(client, home):
    issue = _data(client(["issue", "open", "--title", "Q"]))["id"]
    assert _refused(client(["issue", "close", issue, "--reason", "meh", "--pretty"])) == f"Error (InvalidCloseReasonError): {CLOSE_MEH}\n"


def test_issue_close_reopen_and_close_again_round_trips_the_reason(client, settings, home):
    issue = _data(client(["issue", "open", "--title", "Q"]))["id"]
    closed = _data(client(["issue", "close", issue, "--reason", "wontfix"]))
    reopened = _data(client(["issue", "reopen", issue]))
    stored = _sql(settings, "SELECT status, close_reason FROM issues WHERE id = ?", issue)
    again = _data(client(["issue", "close", issue]))
    assert ((closed["status"], closed["close_reason"]), list(reopened), (reopened["status"], reopened["close_reason"]),
            reopened["updated_at"] >= closed["updated_at"], stored, (again["status"], again["close_reason"])) == (
        ("closed", "wontfix"), ISSUE_KEYS, ("open", None), True, [("open", None)], ("closed", "resolved"))


def test_issue_reopen_holds_the_card_back_again(client, home):
    card = _data(client(["add", "--title", "Work"]))["id"]
    issue = _data(client(["issue", "open", "--title", "Q", "--blocks", card]))["id"]
    _data(client(["issue", "close", issue]))
    released = [item["id"] for item in _data(client(["next"]))]
    _data(client(["issue", "reopen", issue]))
    assert (released, _data(client(["show", card]))["status"], _data(client(["next"]))) == ([card], "blocked", [])


def test_issue_list_after_a_reopen_lists_it_open_again(client, home):
    issue = _data(client(["issue", "open", "--title", "Q"]))["id"]
    _data(client(["issue", "close", issue]))
    _data(client(["issue", "reopen", issue]))
    lists = [[item["id"] for item in _data(client(["issue", "list", "--status", status]))] for status in ("open", "closed")]
    assert lists == [[issue], []]


def test_issue_reopen_of_another_projects_issue_is_refused_and_leaves_it_closed(client, tmp_path: Path, monkeypatch, home):
    away = _project(client, tmp_path / "away", monkeypatch)
    theirs = _data(client(["issue", "open", "--title", "Theirs"]))["id"]
    closed = _data(client(["issue", "close", theirs, "--reason", "wontfix"]))
    monkeypatch.chdir(tmp_path / "home")
    message = f"no issue with id {theirs} in this project; it belongs to project away ({away['id']})"
    error = _error(client(["issue", "reopen", theirs]))
    shown = _data(client(["show", theirs]))
    assert (error, shown["status"], shown["close_reason"], shown["updated_at"]) == (
        {"type": "IssueNotFoundError", "message": message}, "closed", "wontfix", closed["updated_at"])


def test_issue_reopen_of_an_unknown_id_or_a_card_is_refused(client, home):
    card = _data(client(["add", "--title", "Work"]))["id"]
    assert (_error(client(["issue", "reopen", "nope"])), _error(client(["issue", "reopen", card]))) == (
        {"type": "IssueNotFoundError", "message": "no issue with id nope"},
        {"type": "IssueNotFoundError", "message": f"no issue with id {card}"})


def test_issue_reopen_outside_every_project_is_refused(client, tmp_path: Path, monkeypatch, home):
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert _error(client(["issue", "reopen", "X"])) == {"type": "ProjectNotFoundError", "message": message}


@pytest.mark.parametrize("args", [
    pytest.param([], id="without an id"),
    pytest.param(["X", "--reason", "wontfix"], id="reopen takes no reason"),
])
def test_issue_reopen_usage_errors(client, home, args):
    result = client(["issue", "reopen", *args])
    assert (result.exit_code, result.stdout) == (2, "")


def test_pretty_issue_reopen_is_the_python_text_and_show_reads_open(client, home):
    issue = _data(client(["issue", "open", "--title", "Q"]))["id"]
    _data(client(["issue", "close", issue, "--reason", "wontfix"]))
    shown = _shown(client(["issue", "reopen", issue, "--human"]))
    data = ast.literal_eval(shown)
    assert (shown.count("\n"), data["status"], data["close_reason"], _shown(client(["show", issue, "--pretty"]))) == (
        1, "open", None, f"Q  [open]  ({issue})\n")


def test_issue_open_with_a_ref_and_a_block_on_one_card(client, home):
    card = _data(client(["add", "--title", "C"]))["id"]
    issue = _data(client(["issue", "open", "--title", "q", "--ref", card, "--blocks", card]))
    shown = _data(client(["show", card]))
    assert (issue["blocks"], [entry["id"] for entry in issue["refs"]], shown["referenced_by"], shown["status"]) == (
        [card], [card], [{"id": issue["id"], "kind": "issue", "title": "q", "origin": "explicit"}], "blocked")


@pytest.mark.parametrize("args", [
    pytest.param(["--ref", "nope"], id="an unknown ref (brd test_cli_issues.py:29)"),
    pytest.param(["--ref", "nope", "--blocks", "nope"], id="refs are checked before blocks"),
])
def test_issue_open_with_an_unknown_ref_is_refused_and_writes_nothing(client, settings, home, args):
    error = _error(client(["issue", "open", "--title", "q", *args]))
    written = (_data(client(["issue", "list"])), _sql(settings, "SELECT src_id FROM refs"), _sql(settings, "SELECT id FROM issues"))
    assert (error, *written) == (
        {"type": "EntityNotFoundError", "message": "no entity with id nope"}, [], [], [])


def test_issue_open_with_a_good_and_a_bad_ref_writes_nothing(client, settings, home):
    card = _data(client(["add", "--title", "C"]))["id"]
    error = _error(client(["issue", "open", "--title", "q", "--ref", card, "--ref", "nope", "--blocks", card]))
    assert (error, _sql(settings, "SELECT src_id FROM refs"), _data(client(["show", card]))["status"]) == (
        {"type": "EntityNotFoundError", "message": "no entity with id nope"}, [], "todo")


def test_issue_open_may_reference_another_projects_card(client, tmp_path: Path, monkeypatch, home):
    _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    issue = _data(client(["issue", "open", "--title", "q", "--ref", far]))["id"]
    refs = [entry["id"] for entry in _data(client(["show", issue]))["refs"]]
    assert (refs, [entry["id"] for entry in _data(client(["show", far]))["referenced_by"]]) == ([far], [issue])


def test_a_document_referenced_by_an_issue_names_it_in_its_text(client, tmp_path: Path, home):
    (tmp_path / "home" / "docs").mkdir()
    (tmp_path / "home" / "docs" / "d.md").write_text("x", encoding="utf-8")
    doc = _data(client(["doc", "add", "docs/d.md"]))["id"]
    _data(client(["issue", "open", "--title", "Q", "--ref", doc]))
    assert _shown(client(["show", doc, "--human"])) == f"d  [ok]  ({doc})\npath: docs/d.md\n\nx\n\nreferenced by: Q (issue)\n"


def test_a_pretty_refused_ref_is_one_error_line(client, home):
    assert _refused(client(["issue", "open", "--title", "Q", "--ref", "nope", "--human"])) == (
        "Error (EntityNotFoundError): no entity with id nope\n")


def test_block_by_an_own_issue_holds_the_card_out_of_next_and_unblock_frees_it(client, home):
    card = _data(client(["add", "--title", "Work"]))["id"]
    issue = _data(client(["issue", "open", "--title", "Q"]))["id"]
    blocked = _data(client(["block", card, "--by", issue]))
    ready = _data(client(["next"]))
    unblocked = _data(client(["unblock", card, "--by", issue]))
    assert (blocked["status"], ready, unblocked["status"]) == ("blocked", [], "todo")


def _state_of(client, card: str) -> tuple[str, bool]:
    return _data(client(["show", card]))["status"], card in [item["id"] for item in _data(client(["next"]))]


def test_another_projects_issue_holds_a_card_while_open_whatever_the_close_reason(client, tmp_path: Path, monkeypatch, home):
    _project(client, tmp_path / "away", monkeypatch)
    issue = _data(client(["issue", "open", "--title", "Far issue"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    _data(client(["block", mine, "--by", issue]))
    held = _state_of(client, mine)
    monkeypatch.chdir(tmp_path / "away")
    _data(client(["issue", "close", issue, "--reason", "wontfix"]))
    monkeypatch.chdir(tmp_path / "home")
    freed = _state_of(client, mine)
    monkeypatch.chdir(tmp_path / "away")
    _data(client(["issue", "reopen", issue]))
    monkeypatch.chdir(tmp_path / "home")
    assert (held, freed, _state_of(client, mine)) == (("blocked", False), ("todo", True), ("blocked", False))


def test_an_issue_blocking_another_projects_card_holds_it_out_of_that_projects_next(client, tmp_path: Path, monkeypatch, home):
    _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    issue = _data(client(["issue", "open", "--title", "Q", "--blocks", far]))["id"]
    monkeypatch.chdir(tmp_path / "away")
    held = far in [item["id"] for item in _data(client(["next"]))]
    monkeypatch.chdir(tmp_path / "home")
    _data(client(["issue", "close", issue]))
    monkeypatch.chdir(tmp_path / "away")
    assert (held, far in [item["id"] for item in _data(client(["next"]))]) == (False, True)


@pytest.mark.parametrize("args", [
    pytest.param(["issue", "update", "--title", "x"], id="issue update"),
    pytest.param(["issue", "close"], id="issue close"),
])
def test_an_issue_command_on_another_projects_card_is_no_issue_without_an_owner(client, settings, tmp_path: Path, monkeypatch, home,
                                                                                args):
    _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    before = _sql(settings, "SELECT * FROM cards")
    assert (_error(client([*args[:2], far, *args[2:]])), _sql(settings, "SELECT * FROM cards")) == (
        {"type": "IssueNotFoundError", "message": f"no issue with id {far}"}, before)


def test_issue_update_of_another_projects_body_is_refused_and_links_nothing(client, settings, tmp_path: Path, monkeypatch, home):
    away = _project(client, tmp_path / "away", monkeypatch)
    (tmp_path / "away" / "docs").mkdir()
    (tmp_path / "away" / "docs" / "notes.md").write_text("x", encoding="utf-8")
    _data(client(["doc", "add", "docs/notes.md"]))
    issue = _data(client(["issue", "open", "--title", "Far issue"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    before = (_sql(settings, "SELECT * FROM issues"), _sql(settings, "SELECT * FROM refs"))
    error = _error(client(["issue", "update", issue, "--body", "[[notes]]"]))
    assert (error, (_sql(settings, "SELECT * FROM issues"), _sql(settings, "SELECT * FROM refs"))) == (
        {"type": "IssueNotFoundError", "message": f"no issue with id {issue} in this project; it belongs to project away ({away['id']})"},
        before)
