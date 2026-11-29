import json
import re
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from uuid import UUID

import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import build_app
from unlit.bootstrap.settings import Settings

COMMENT_KEYS = ["id", "entity_id", "author", "body", "created_at"]
SEEDED = "2026-01-02T03:04:05+00:00"
HOME_DOC = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"
AWAY_DOC = "dadadada-dada-4ada-8ada-dadadadadada"
NO_AUTHOR = {"type": "NoAuthorError", "message": "no comment author; pass --author or set $UNLIT_AUTHOR"}
EMPTY = {"type": "EmptyCommentError", "message": "comment body is empty"}


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings.from_env({"XDG_DATA_HOME": str(tmp_path / "data"), "USER": "osuser"})


def _as(tmp_path: Path, **env: str):
    app = build_app(Settings.from_env({"XDG_DATA_HOME": str(tmp_path / "data"), **env}))

    def run(args: list[str], input: str | None = None):
        return CliRunner().invoke(app.cli, args, obj=app, input=input)
    return run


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


def _document_by_sql(settings: Settings, project_id: str, document_id: str) -> str:
    _sql(settings, "INSERT INTO entities (id, kind, project_id) VALUES (?, 'document', ?)", document_id, project_id)
    _sql(settings, "INSERT INTO documents (id, project_id, title, source_path, stem, content_hash, created_at, updated_at) "
                   "VALUES (?, ?, 'Notes', ?, ?, 'h', ?, ?)", document_id, project_id, f"docs/{document_id}.md", document_id,
         SEEDED, SEEDED)
    return document_id


def _project(client, folder: Path, monkeypatch) -> dict:
    folder.mkdir(parents=True)
    monkeypatch.chdir(folder)
    return _data(client(["init"]))


@pytest.fixture
def home(client, tmp_path: Path, monkeypatch) -> dict:
    return _project(client, tmp_path / "home", monkeypatch)


@pytest.fixture
def card(client, home) -> str:
    return _data(client(["add", "--title", "Work"]))["id"]


@pytest.fixture
def away(client, settings, tmp_path: Path, monkeypatch, home) -> dict:
    project = _project(client, tmp_path / "away", monkeypatch)
    far_card = _data(client(["add", "--title", "Far"]))["id"]
    far_issue = _data(client(["issue", "open", "--title", "Far issue"]))["id"]
    far_doc = _document_by_sql(settings, project["id"], AWAY_DOC)
    _sql(settings, "INSERT INTO comments (id, entity_id, author, body, created_at) VALUES ('k-foreign', ?, 'far', 'there', ?)",
         far_card, SEEDED)
    monkeypatch.chdir(tmp_path / "home")
    return {"project": project, "card": far_card, "issue": far_issue, "doc": far_doc}


def test_comment_add_answers_the_comment_by_the_login_name_and_it_is_listed_and_shown(client, home, card):
    comment = _data(client(["comment", "add", card, "first"]))
    assert (list(comment), comment["entity_id"], comment["author"], comment["body"]) == (COMMENT_KEYS, card, "osuser", "first")
    assert (str(UUID(comment["id"], version=4)), datetime.fromisoformat(comment["created_at"]).utcoffset()) == (
        comment["id"], timedelta(0))
    assert ([item["body"] for item in _data(client(["comment", "list", card]))], _data(client(["show", card]))["comments"]) == (
        ["first"], [comment])


@pytest.mark.parametrize("env, args, author", [
    pytest.param({"BRD_AUTHOR": "claude"}, [], "claude", id="BRD_AUTHOR (brd test_cli_social.py:23)"),
    pytest.param({"UNLIT_AUTHOR": "u", "BRD_AUTHOR": "claude"}, [], "u", id="UNLIT_AUTHOR before BRD_AUTHOR"),
    pytest.param({"UNLIT_AUTHOR": "u", "BRD_AUTHOR": "claude"}, ["--author", "bot"], "bot",
                 id="--author beats both (brd test_cli_social.py:27)"),
    pytest.param({"UNLIT_AUTHOR": "u"}, ["--author", ""], "u", id="an empty --author falls through to the default"),
    pytest.param({}, ["--author", "bot"], "bot", id="--author with no default at all"),
])
def test_comment_add_takes_the_author_in_order(tmp_path: Path, home, card, env, args, author):
    assert _data(_as(tmp_path, **env)(["comment", "add", card, "x", *args]))["author"] == author


def test_comment_add_with_no_author_anywhere_is_refused_and_writes_nothing(tmp_path: Path, settings, home, card):
    assert (_error(_as(tmp_path)(["comment", "add", card, "x"])), _sql(settings, "SELECT id FROM comments")) == (NO_AUTHOR, [])


def test_comment_add_dash_reads_the_body_from_stdin_verbatim(client, home, card):
    assert _data(client(["comment", "add", card, "-"], input="long\ntext\n"))["body"] == "long\ntext\n"


def test_comment_add_dash_with_a_blank_stdin_is_refused_and_writes_nothing(client, settings, home, card):
    assert (_error(client(["comment", "add", card, "-"], input="   \n")), _sql(settings, "SELECT id FROM comments")) == (EMPTY, [])


def test_comment_add_from_a_subfolder_lands_on_the_projects_card(client, tmp_path: Path, monkeypatch, home, card):
    deep = tmp_path / "home" / "sub" / "deeper"
    deep.mkdir(parents=True)
    monkeypatch.chdir(deep)
    comment = _data(client(["comment", "add", card, "deep"]))
    assert _data(client(["comment", "list", card])) == [comment]


def test_a_comment_on_an_issue_is_in_every_issue_detail(client, home):
    issue = _data(client(["issue", "open", "--title", "Q"]))["id"]
    comment = _data(client(["comment", "add", issue, "thoughts", "--author", "claude"]))
    shown = _data(client(["show", issue]))
    listed = _data(client(["issue", "list"]))
    closed = _data(client(["issue", "close", issue]))
    assert (shown["comments"][0]["author"], listed[0]["comments"], closed["comments"]) == ("claude", [comment], [comment])


def test_a_comment_on_a_card_is_in_every_card_detail_and_leaves_its_updated_at(client, home, card):
    before = _data(client(["show", card]))
    comment = _data(client(["comment", "add", card, "x"]))
    after = _data(client(["show", card]))
    other = _data(client(["add", "--title", "Other"]))["id"]
    answers = [_data(client(["list"]))[0], _data(client(["next"]))[0], _data(client(["block", card, "--by", other])),
               _data(client(["unblock", card, "--by", other])), _data(client(["update", card, "--title", "Renamed"]))]
    assert (after["updated_at"], [answer["comments"] for answer in answers]) == (before["updated_at"], [[comment]] * 5)


def test_comment_list_answers_the_comments_in_the_order_added(client, home, card):
    ids = [_data(client(["comment", "add", card, body]))["id"] for body in ("one", "two", "three")]
    assert [item["id"] for item in _data(client(["comment", "list", card]))] == ids


@pytest.mark.parametrize("args, error", [
    pytest.param(["comment", "add", "nope", "x"], {"type": "EntityNotFoundError", "message": "no entity with id nope"},
                 id="add on an unknown id (brd test_cli_social.py:35)"),
    pytest.param(["comment", "list", "nope"], {"type": "EntityNotFoundError", "message": "no entity with id nope"},
                 id="list of an unknown id"),
])
def test_an_unknown_id_is_refused(client, home, args, error):
    assert _error(client(args)) == error


def test_comment_add_of_a_blank_body_is_refused_and_writes_nothing(client, settings, home, card):
    assert (_error(client(["comment", "add", card, "  "])), _sql(settings, "SELECT id FROM comments")) == (EMPTY, [])


def test_a_document_cannot_be_commented_on_but_lists_no_comments(client, settings, home):
    doc = _document_by_sql(settings, home["id"], HOME_DOC)
    assert (_error(client(["comment", "add", doc, "hi"])), _data(client(["comment", "list", doc]))) == (
        {"type": "NotCommentableError", "message": "documents can't be commented on"}, [])


def test_another_projects_entities_are_refused_with_their_owner_and_nothing_is_written(client, settings, home, away):
    owner = f"in this project; it belongs to project away ({away['project']['id']})"
    refused = [_error(client(args)) for args in (["comment", "list", away["card"]], ["comment", "add", away["card"], "hi"],
                                                 ["comment", "add", away["issue"], "hi"], ["comment", "add", away["doc"], "hi"])]
    assert (refused, _sql(settings, "SELECT id FROM comments")) == ([
        {"type": "CardNotFoundError", "message": f"no card with id {away['card']} {owner}"},
        {"type": "CardNotFoundError", "message": f"no card with id {away['card']} {owner}"},
        {"type": "IssueNotFoundError", "message": f"no issue with id {away['issue']} {owner}"},
        {"type": "DocumentNotFoundError", "message": f"no document with id {away['doc']} {owner}"},
    ], [("k-foreign",)])


def test_show_of_another_projects_entities_carries_their_comments(client, home, away):
    far_card = _data(client(["show", away["card"]]))
    far_issue = _data(client(["show", away["issue"]]))
    assert ([comment["id"] for comment in far_card["comments"]], far_issue["comments"]) == (["k-foreign"], [])


@pytest.mark.parametrize("where", ["", "sub/deeper"])
@pytest.mark.parametrize("flag", [[], ["--pretty"]])
def test_comment_list_never_leaks_another_project(client, tmp_path: Path, monkeypatch, home, card, away, where, flag):
    _data(client(["comment", "add", card, "mine"]))
    folder = tmp_path / "home" / where
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    shown = _shown(client(["comment", "list", card, *flag]))
    refused = _refused(client(["comment", "list", away["card"], *flag]))
    assert ("mine" in shown, "there" in shown, "k-foreign" in shown, "far" in shown, "CardNotFoundError" in refused) == (
        True, False, False, False, True)


def test_forgetting_a_project_removes_its_comments_and_keeps_the_others(client, settings, tmp_path: Path, monkeypatch, home, card,
                                                                         away):
    _data(client(["comment", "add", card, "mine"]))
    monkeypatch.chdir(tmp_path / "away")
    _data(client(["forget"]))
    monkeypatch.chdir(tmp_path / "home")
    assert (_sql(settings, "SELECT body FROM comments"), [item["body"] for item in _data(client(["show", card]))["comments"]]) == (
        [("mine",)], ["mine"])


@pytest.mark.parametrize("args, input", [
    pytest.param(["comment", "add", "X", "hi"], None, id="add"),
    pytest.param(["comment", "add", "X", "-"], "hello\n", id="add from stdin, read first"),
    pytest.param(["comment", "list", "X"], None, id="list"),
])
def test_a_comment_command_outside_every_project_is_refused(client, tmp_path: Path, monkeypatch, home, args, input):
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    monkeypatch.chdir(outside)
    assert _error(client(args, input=input)) == {
        "type": "ProjectNotFoundError", "message": f"no registered project at or above {outside.resolve()}; run `unlit init` there"}


def test_pretty_comment_list_is_brds_text(client, home, card):
    _data(client(["comment", "add", card, "hi", "--author", "me"]))
    lines = _shown(client(["comment", "list", card, "--human"])).split("\n")
    assert (re.fullmatch(r"me · \d{4}-\d\d-\d\d \d\d:\d\d", lines[0]) is not None, lines[1:]) == (True, ["  hi", ""])


def test_pretty_comment_list_of_a_card_with_none_is_one_empty_line(client, home, card):
    assert _shown(client(["comment", "list", card, "--pretty"])) == "\n"


def test_pretty_comment_add_is_the_python_text_of_the_comment(client, home, card):
    shown = _shown(client(["comment", "add", card, "hi", "--pretty"]))
    assert (shown.startswith("{'id': '"), f"'entity_id': '{card}'" in shown, "'body': 'hi'" in shown, shown.count("\n")) == (
        True, True, True, 1)


def test_a_pretty_refused_comment_is_one_error_line(client, home, card):
    assert _refused(client(["comment", "add", card, " ", "--pretty"])) == "Error (EmptyCommentError): comment body is empty\n"


def test_comment_add_without_arguments_is_a_usage_error(client, home):
    assert client(["comment", "add"]).exit_code == 2


def test_comment_delete_answers_the_comment_and_it_is_gone(client, home, card):
    before = _data(client(["show", card]))
    comment = _data(client(["comment", "add", card, "first"]))
    deleted = _data(client(["comment", "delete", comment["id"]]))
    after = _data(client(["show", card]))
    assert (deleted, _data(client(["comment", "list", card])), after["comments"], after["updated_at"]) == (
        comment, [], [], before["updated_at"])


def test_comment_delete_of_an_unknown_id_is_refused(client, home):
    assert _error(client(["comment", "delete", "nope"])) == {"type": "CommentNotFoundError", "message": "no comment with id nope"}


def test_comment_delete_of_another_projects_comment_is_refused_and_deletes_nothing(client, settings, home, away):
    message = f"no comment with id k-foreign in this project; it belongs to project away ({away['project']['id']})"
    assert (_error(client(["comment", "delete", "k-foreign"])), _sql(settings, "SELECT id FROM comments")) == (
        {"type": "CommentNotFoundError", "message": message}, [("k-foreign",)])


@pytest.mark.parametrize("deleted, left, gone", [
    pytest.param(["delete", "{child}"], ["card", "issue"], ["child"], id="a card (brd test_comments.py:58)"),
    pytest.param(["delete", "{card}", "--cascade"], ["issue"], ["card", "child"], id="its parent with --cascade"),
    pytest.param(["delete", "{issue}"], ["card", "child"], ["issue"], id="the issue"),
])
def test_a_deleted_entity_takes_its_comments(client, settings, home, deleted, left, gone):
    card = _data(client(["add", "--title", "Work"]))["id"]
    child = _data(client(["add", "--title", "Child", "--parent", card]))["id"]
    issue = _data(client(["issue", "open", "--title", "Q"]))["id"]
    ids = {name: _data(client(["comment", "add", target, name]))["id"] for name, target in (("card", card), ("child", child),
                                                                                             ("issue", issue))}
    _data(client([arg.format(card=card, child=child, issue=issue) for arg in deleted]))
    refused = [_error(client(["comment", "delete", ids[name]]))["type"] for name in gone]
    assert (sorted(body for (body,) in _sql(settings, "SELECT body FROM comments")), refused) == (
        left, ["CommentNotFoundError"] * len(gone))


def test_comment_delete_outside_every_project_is_refused(client, tmp_path: Path, monkeypatch, home):
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    monkeypatch.chdir(outside)
    assert _error(client(["comment", "delete", "X"]))["type"] == "ProjectNotFoundError"


def test_pretty_show_of_a_card_ends_with_its_comments(client, home, card):
    _data(client(["comment", "add", card, "hi", "--author", "me"]))
    lines = _shown(client(["show", card, "--human"])).split("\n")
    marker = lines.index("── comments ──")
    assert (lines[marker - 1], re.fullmatch(r"me · \d{4}-\d\d-\d\d \d\d:\d\d", lines[marker + 1]) is not None, lines[marker + 2:]) == (
        "", True, ["  hi", ""])


def test_pretty_show_of_an_issue_ends_with_its_comments(client, home):
    issue = _data(client(["issue", "open", "--title", "Q", "--body", "Why."]))["id"]
    _data(client(["comment", "add", issue, "thoughts", "--author", "claude"]))
    shown = _shown(client(["show", issue, "--pretty"]))
    opening = f"Q  [open]  ({issue})\n\nWhy.\n\n── comments ──\nclaude · "
    assert (shown.startswith(opening), shown.endswith("\n  thoughts\n")) == (True, True)


def test_pretty_comment_delete_is_the_python_text_of_the_comment(client, home, card):
    comment = _data(client(["comment", "add", card, "hi"]))
    shown = _shown(client(["comment", "delete", comment["id"], "--pretty"]))
    assert (shown.startswith(f"{{'id': '{comment['id']}'"), shown.count("\n")) == (True, 1)


def test_a_blank_comment_on_another_projects_issue_names_the_owner_first_and_writes_nothing(client, settings, home, away):
    message = f"no issue with id {away['issue']} in this project; it belongs to project away ({away['project']['id']})"
    assert (_error(client(["comment", "add", away["issue"], "   "])), _sql(settings, "SELECT id FROM comments")) == (
        {"type": "IssueNotFoundError", "message": message}, [("k-foreign",)])
