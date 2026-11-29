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
    Blocker,
    Card,
    CardDetail,
    Cyclic,
    DeleteCard,
    Deleted,
    Derived,
    Foreign,
    Invalid,
    ListCards,
    Listed,
    Missing,
    Outside,
    Owner,
    Parental,
    ShowCard,
    Shown,
    UpdateCard,
    Updated,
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
INVALID = "invalid card status {}; use one of todo, in_progress, done, merged, canceled, archived"
FOREIGN = f"no card with id f1 in this project; it belongs to project away ({AWAY.id})"
OWNED = Blocker("b1", "card", AWAY, "Blocker", "todo", False)
GONE = Blocker("g1", None, None, None, "not-found", False)
HELD = CardDetail(C, (), AWAY, "blocked", (OWNED, GONE))
ENTRIES = [{"id": "b1", "kind": "card", "project": {"id": AWAY.id, "name": "away"}, "title": "Blocker", "status": "todo",
            "released": False},
           {"id": "g1", "kind": None, "project": None, "title": None, "status": "not-found", "released": False}]
BLOCKED = {**DETAIL, "status": "blocked", "blocked_by": ["b1", "g1"], "blockers": ENTRIES}


def _error(type: str, message: str) -> str:
    return json.dumps({"ok": False, "error": {"type": type, "message": message}}) + "\n"


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


def _board(**answers) -> Mock:
    return Mock(spec=BoardController, **answers)


def _d(card: Card, children: tuple[str, ...] = ()) -> CardDetail:
    return CardDetail(card, children, AWAY, card.status, ())


def test_an_added_card_is_one_line_of_its_detail_in_order(client):
    shown = client(board=_board(add=lambda cmd: Added(_d(C))))(["add", "--title", "My card"]).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document), list(document["data"]), document) == (
        1, ["ok", "data"], KEYS, {"ok": True, "data": DETAIL})


def test_a_non_ascii_title_is_escaped_in_json(client):
    shown = client(board=_board(add=lambda cmd: Added(_d(replace(C, title="café ✓")))))(["add", "--title", "x"]).output
    assert '"title": "caf\\u00e9 \\u2713"' in shown


@pytest.mark.parametrize("args, answers, data", [
    pytest.param(["add", "--title", "t"], {"add": lambda cmd: Added(HELD)}, BLOCKED, id="add"),
    pytest.param(["show", C.id], {"show": lambda cmd: Shown(HELD)}, {**BLOCKED, "project": {"id": AWAY.id, "name": "away"}},
                 id="show, its project last"),
    pytest.param(["list"], {"list_cards": lambda cmd: Listed((HELD,))}, [BLOCKED], id="list"),
    pytest.param(["update", C.id], {"update": lambda cmd: Updated(HELD)}, BLOCKED, id="update"),
])
def test_a_detail_shows_its_derived_status_and_its_blockers_in_order(client, args, answers, data):
    assert client(board=_board(**answers))(args).output == json.dumps({"ok": True, "data": data}) + "\n"


@pytest.mark.parametrize("result, shown", [
    pytest.param(Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project is the error envelope"),
    pytest.param(Missing("nope"), _error("CardNotFoundError", "no card with id nope"), id="an unknown parent is the error envelope"),
    pytest.param(Foreign("f1", AWAY), _error("CardNotFoundError", FOREIGN), id="a parent of another project names its owner"),
])
def test_add(client, result, shown):
    assert client(board=_board(add=lambda cmd: result))(["add", "--title", "T"]).output == shown


def _sent(cmd: AddCard) -> Added:
    return Added(_d(Card(str(cmd.cwd), cmd.title, repr(cmd.description), type(cmd).__name__, repr(cmd.parent_id), "t", "t")))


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
    shown = client(board=_board(show=lambda cmd: Shown(_d(C, ("k1", "k2")))))(["show", C.id]).output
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
    return Shown(_d(Card(str(cmd.cwd), cmd.card_id, None, type(cmd).__name__, None, "t", "t")))


def test_show_sends_the_resolved_working_directory_and_the_id(client, tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    data = json.loads(client(board=_board(show=_shown))(["show", "X"]).output)["data"]
    assert (data["id"], data["title"], data["status"]) == (str(tmp_path.resolve()), "X", "ShowCard")


def test_show_help_explains_its_argument(client):
    shown = _plain(client()(["show", "--help"]).output)
    assert ("Show a card, issue, or document in full." in shown, "Id of the card, issue, or document to show." in shown) == (
        True, True)


def test_listed_cards_are_one_line_of_their_details_in_order(client):
    listed = Listed((_d(C, ("k1",)), _d(C2)))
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
    return Listed((_d(card),))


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


def test_an_updated_card_is_one_line_of_its_detail_with_no_project(client):
    shown = client(board=_board(update=lambda cmd: Updated(_d(C))))(["update", C.id, "--title", "x"]).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document["data"]), document) == (1, KEYS, {"ok": True, "data": DETAIL})


@pytest.mark.parametrize("result, shown", [
    pytest.param(Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project is the error envelope"),
    pytest.param(Missing("nope"), _error("CardNotFoundError", "no card with id nope"), id="an unknown card or parent"),
    pytest.param(Foreign("f1", AWAY), _error("CardNotFoundError", FOREIGN), id="a card or parent of another project names its owner"),
    pytest.param(Derived(), _error("InvalidStatusError", "status cannot be set to 'blocked' directly; it is derived"),
                 id="blocked is derived"),
    pytest.param(Invalid("cancelled"), _error("InvalidStatusError", INVALID.format("'cancelled'")), id="an unknown status"),
    pytest.param(Invalid(""), _error("InvalidStatusError", INVALID.format("''")), id="an empty status reads as two quotes"),
    pytest.param(Cyclic("a", "b"), _error("CycleError", "setting a's parent to b would create a cycle"), id="a cycle"),
])
def test_update(client, result, shown):
    assert client(board=_board(update=lambda cmd: result))(["update", "X"]).output == shown


def _updated(cmd: UpdateCard) -> Updated:
    card = Card(str(cmd.cwd), cmd.card_id, repr(cmd.title), type(cmd).__name__, repr(cmd.description), repr(cmd.status),
                repr((cmd.parent_id, cmd.clear_parent)))
    return Updated(_d(card))


@pytest.mark.parametrize("args, title, description, status, parent", [
    pytest.param(["update", "X"], None, None, None, (None, False), id="an id alone sends no field"),
    pytest.param(["update", "X", "--title", "T", "--description", "D", "--status", "done", "--parent", "P", "--clear-parent"],
                 "T", "D", "done", ("P", True), id="every field is sent"),
    pytest.param(["update", "X", "--title", "", "--description", ""], "", "", None, (None, False),
                 id="an empty title and description are sent as given"),
])
def test_update_sends_the_resolved_working_directory_and_what_was_given(client, tmp_path: Path, monkeypatch, args, title,
                                                                         description, status, parent):
    monkeypatch.chdir(tmp_path)
    data = json.loads(client(board=_board(update=_updated))(args).output)["data"]
    sent = (data["id"], data["title"], data["description"], data["status"], data["parent_id"], data["created_at"],
            data["updated_at"])
    assert sent == (str(tmp_path.resolve()), "X", repr(title), "UpdateCard", repr(description), repr(status), repr(parent))


def test_update_without_an_id_does_not_ask_the_controller(client):
    board = _board()
    result = client(board=board)(["update"])
    assert "Missing argument 'CARD_ID'." in _plain(result.output)
    board.update.assert_not_called()


def test_update_help_explains_its_argument_and_options(client):
    shown = _plain(client()(["update", "--help"]).output)
    texts = ("Edit a card's fields.", "Id of the card to update.", "New title.", "New description.",
             "New stored status: todo, in_progress, done, merged, canceled or archived (cannot be 'blocked').",
             "New parent card id.", "Detach the card from its parent.")
    flags = ("CARD_ID", "--title", "--description", "--status", "--parent", "--clear-parent")
    assert ([flag in shown for flag in flags], [text in shown for text in texts]) == ([True] * 6, [True] * 7)


def test_deleted_ids_are_one_line_in_their_order(client):
    shown = client(board=_board(delete=lambda cmd: Deleted(("g", "a", "p"))))(["delete", "p"]).output
    assert shown == '{"ok": true, "data": {"deleted": ["g", "a", "p"]}}\n'


@pytest.mark.parametrize("result, shown", [
    pytest.param(Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project is the error envelope"),
    pytest.param(Missing("nope"), _error("CardNotFoundError", "no card, issue, or document with id nope"),
                 id="an unknown id names cards, issues and documents"),
    pytest.param(Foreign("f1", AWAY), _error("CardNotFoundError", FOREIGN), id="a card of another project names its owner"),
    pytest.param(Parental("p"), _error("CardHasChildrenError", "card p has children; use --cascade to delete them too"),
                 id="a card with children asks for cascade"),
])
def test_delete(client, result, shown):
    assert client(board=_board(delete=lambda cmd: result))(["delete", "X"]).output == shown


def _deleted(cmd: DeleteCard) -> Deleted:
    return Deleted((str(cmd.cwd), cmd.card_id, repr(cmd.cascade), type(cmd).__name__))


@pytest.mark.parametrize("args, cascade", [
    pytest.param(["delete", "X"], False, id="no cascade by default"),
    pytest.param(["delete", "X", "--cascade"], True, id="cascade after the id"),
    pytest.param(["delete", "--cascade", "X"], True, id="cascade before the id"),
])
def test_delete_sends_the_resolved_working_directory_the_id_and_cascade(client, tmp_path: Path, monkeypatch, args, cascade):
    monkeypatch.chdir(tmp_path)
    data = json.loads(client(board=_board(delete=_deleted))(args).output)["data"]
    assert data["deleted"] == [str(tmp_path.resolve()), "X", repr(cascade), "DeleteCard"]


def test_delete_without_an_id_does_not_ask_the_controller(client):
    board = _board()
    result = client(board=board)(["delete"])
    assert "ENTITY_ID" in _plain(result.output)
    board.delete.assert_not_called()


def test_delete_help_explains_its_argument_and_option(client):
    shown = _plain(client()(["delete", "--help"]).output)
    texts = ("Delete a card, issue, or document (a document's source file is kept).",
             "Id of the card, issue, or document to delete.", "Also delete all descendant cards (cards only).")
    assert ([flag in shown for flag in ("ENTITY_ID", "--cascade")], [text in shown for text in texts]) == (
        [True, True], [True, True, True])
