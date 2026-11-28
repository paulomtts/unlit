import json
import re
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.contract import AddCard, Added, Card, Foreign, Missing, Outside, Owner

C = Card(id="c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1", title="My card", description=None, status="todo", parent_id=None,
         created_at="2026-11-28T20:10:15.123456+00:00", updated_at="2026-11-28T20:10:15.123456+00:00")
AWAY = Owner(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away")
KEYS = ["id", "kind", "title", "description", "status", "parent_id", "created_at", "updated_at", "blocked_by", "blockers",
        "children", "comments", "refs", "referenced_by"]
DETAIL = {"id": C.id, "kind": "card", "title": "My card", "description": None, "status": "todo", "parent_id": None,
          "created_at": C.created_at, "updated_at": C.updated_at, "blocked_by": [], "blockers": [], "children": [],
          "comments": [], "refs": [], "referenced_by": []}
NOT_ABOVE = "no registered project at or above /r/x; run `unlit init` there"
FOREIGN = f"no card with id f1 in this project; it belongs to project away ({AWAY.id})"


def _error(type: str, message: str) -> str:
    return json.dumps({"ok": False, "error": {"type": type, "message": message}}) + "\n"


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


def _board(**answers) -> Mock:
    return Mock(spec=BoardController, **answers)


def test_an_added_card_is_one_line_of_its_detail_in_order(client):
    shown = client(board=_board(add=lambda cmd: Added(C)))(["add", "--title", "My card"]).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document), list(document["data"]), document) == (
        1, ["ok", "data"], KEYS, {"ok": True, "data": DETAIL})


def test_a_non_ascii_title_is_escaped_in_json(client):
    shown = client(board=_board(add=lambda cmd: Added(replace(C, title="café ✓"))))(["add", "--title", "x"]).output
    assert '"title": "caf\\u00e9 \\u2713"' in shown


@pytest.mark.parametrize("result, shown", [
    pytest.param(Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project is the error envelope"),
    pytest.param(Missing("nope"), _error("CardNotFoundError", "no card with id nope"), id="an unknown parent is the error envelope"),
    pytest.param(Foreign("f1", AWAY), _error("CardNotFoundError", FOREIGN), id="a parent of another project names its owner"),
])
def test_add(client, result, shown):
    assert client(board=_board(add=lambda cmd: result))(["add", "--title", "T"]).output == shown


def _sent(cmd: AddCard) -> Added:
    return Added(Card(str(cmd.cwd), cmd.title, repr(cmd.description), type(cmd).__name__, repr(cmd.parent_id), "t", "t"))


@pytest.mark.parametrize("args, title, description, parent_id", [
    pytest.param(["add", "--title", "T"], "T", None, None, id="a title alone is sent with no description and no parent"),
    pytest.param(["add", "--title", "T", "--description", "D", "--parent", "P"], "T", "D", "P", id="a description and a parent are sent"),
    pytest.param(["add", "--title", "T", "--parent", ""], "T", None, "", id="an empty parent is sent as given"),
])
def test_add_sends_the_resolved_working_directory_and_what_was_given(client, tmp_path: Path, monkeypatch, args, title,
                                                                      description, parent_id):
    monkeypatch.chdir(tmp_path)
    data = json.loads(client(board=_board(add=_sent))(args).output)["data"]
    sent = (data["id"], data["title"], data["description"], data["status"], data["parent_id"])
    assert sent == (str(tmp_path.resolve()), title, repr(description), "AddCard", repr(parent_id))


def test_add_without_a_title_does_not_ask_the_controller(client):
    board = _board()
    result = client(board=board)(["add"])
    assert "--title" in _plain(result.output)
    board.add.assert_not_called()


def test_add_help_explains_its_options(client):
    shown = _plain(client()(["add", "--help"]).output)
    texts = ("Create a card.", "Card title.", "Card description.", "Parent card id.")
    assert ([flag in shown for flag in ("--title", "--description", "--parent")], [text in shown for text in texts]) == (
        [True, True, True], [True, True, True, True])
