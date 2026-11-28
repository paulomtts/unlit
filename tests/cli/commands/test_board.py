import json
import re
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.contract import (
    AddCard,
    Added,
    Card,
    CardDetail,
    Foreign,
    ListCards,
    Listed,
    Missing,
    Outside,
    Owner,
    ShowCard,
    Shown,
)

C = Card(id="c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1", title="My card", description=None, status="todo", parent_id=None,
         created_at="2026-11-28T20:10:15.123456+00:00", updated_at="2026-11-28T20:10:15.123456+00:00")
C2 = Card(id="c2c2c2c2-c2c2-4c2c-8c2c-c2c2c2c2c2c2", title="Second", description="d", status="done", parent_id="p1",
          created_at="2026-11-28T20:10:16+00:00", updated_at="2026-11-28T20:10:17+00:00")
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


def test_a_shown_card_is_its_detail_then_its_owner(client):
    shown = client(board=_board(show=lambda cmd: Shown(CardDetail(C, ("k1", "k2"), AWAY))))(["show", C.id]).output
    document = json.loads(shown)
    data = {**DETAIL, "children": ["k1", "k2"], "project": {"id": AWAY.id, "name": "away"}}
    assert (shown.count("\n"), list(document["data"]), document) == (1, [*KEYS, "project"], {"ok": True, "data": data})


@pytest.mark.parametrize("result, shown", [
    pytest.param(Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project is the error envelope"),
    pytest.param(Missing("nope"), _error("CardNotFoundError", "no card, issue, or document with id nope"),
                 id="an unknown id names cards, issues and documents"),
])
def test_show(client, result, shown):
    assert client(board=_board(show=lambda cmd: result))(["show", "nope"]).output == shown


def _shown(cmd: ShowCard) -> Shown:
    return Shown(CardDetail(Card(str(cmd.cwd), cmd.card_id, None, type(cmd).__name__, None, "t", "t"), (), AWAY))


def test_show_sends_the_resolved_working_directory_and_the_id(client, tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    data = json.loads(client(board=_board(show=_shown))(["show", "X"]).output)["data"]
    assert (data["id"], data["title"], data["status"]) == (str(tmp_path.resolve()), "X", "ShowCard")


def test_show_help_explains_its_argument(client):
    shown = _plain(client()(["show", "--help"]).output)
    assert ("Show a card, issue, or document in full." in shown, "Id of the card, issue, or document to show." in shown) == (
        True, True)


def test_listed_cards_are_one_line_of_their_details_in_order(client):
    listed = Listed((CardDetail(C, ("k1",), AWAY), CardDetail(C2, (), AWAY)))
    shown = client(board=_board(list_cards=lambda cmd: listed))(["list"]).output
    document = json.loads(shown)
    second = {**DETAIL, "id": C2.id, "title": "Second", "description": "d", "status": "done", "parent_id": "p1",
              "created_at": C2.created_at, "updated_at": C2.updated_at}
    assert (shown.count("\n"), [list(item) for item in document["data"]], document) == (
        1, [KEYS, KEYS], {"ok": True, "data": [{**DETAIL, "children": ["k1"]}, second]})


@pytest.mark.parametrize("result, shown", [
    pytest.param(Listed(()), json.dumps({"ok": True, "data": []}) + "\n", id="an empty list is an empty data list"),
    pytest.param(Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project is the error envelope"),
])
def test_list(client, result, shown):
    assert client(board=_board(list_cards=lambda cmd: result))(["list"]).output == shown


def _listed(cmd: ListCards) -> Listed:
    card = Card(str(cmd.cwd), repr(cmd.status), None, type(cmd).__name__, repr(cmd.parent_id), "t", "t")
    return Listed((CardDetail(card, (), AWAY),))


@pytest.mark.parametrize("args, status, parent_id", [
    pytest.param(["list"], None, None, id="no filter is sent as none"),
    pytest.param(["list", "--status", "done", "--parent", "P"], "done", "P", id="both filters are sent"),
    pytest.param(["list", "--parent", ""], None, "", id="an empty parent is sent as given"),
])
def test_list_sends_the_resolved_working_directory_and_the_filters(client, tmp_path: Path, monkeypatch, args, status, parent_id):
    monkeypatch.chdir(tmp_path)
    data = json.loads(client(board=_board(list_cards=_listed))(args).output)["data"][0]
    sent = (data["id"], data["title"], data["status"], data["parent_id"])
    assert sent == (str(tmp_path.resolve()), repr(status), "ListCards", repr(parent_id))


def test_list_help_explains_its_options(client):
    shown = _plain(client()(["list", "--help"]).output)
    texts = ("List cards, optionally filtered.", "Filter by stored status.", "Only cards whose parent is this card id.")
    assert ([flag in shown for flag in ("--status", "--parent")], [text in shown for text in texts]) == (
        [True, True], [True, True, True])
