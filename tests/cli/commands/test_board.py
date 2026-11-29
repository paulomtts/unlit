import json
import re
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.contract import (
    Abroad,
    AddCard,
    Added,
    BlockCard,
    Blocked,
    BlockedCard,
    Blocker,
    Card,
    CardDetail,
    CardTree,
    Comment,
    Cyclic,
    DeleteCard,
    Deleted,
    Derived,
    Displayed,
    Document,
    DocumentDetail,
    Elsewhere,
    Escaped,
    Foreign,
    Grown,
    Invalid,
    Issue,
    IssueDetail,
    ListCards,
    Listed,
    Looped,
    Missing,
    NextCards,
    Outside,
    Owner,
    Parental,
    Ready,
    Reference,
    Rendered,
    ShowCard,
    Shown,
    ShowTree,
    UnblockCard,
    Unblocked,
    Unfit,
    Unknown,
    UpdateCard,
    Updated,
    Viewed,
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
UNFIT = "a document can't block a card; only cards and issues can"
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


NOTE = Comment(id="e7e7e7e7-e7e7-4e7e-8e7e-e7e7e7e7e7e7", entity_id=C.id, author="claude", body="line one\nline two",
               created_at="2026-11-28T20:10:15.123456+00:00")
SECOND = Comment(id="e8e8e8e8-e8e8-4e8e-8e8e-e8e8e8e8e8e8", entity_id=C.id, author="me", body="hi",
                 created_at="2026-11-29T08:00:00+00:00")
OBJECTS = [{"id": NOTE.id, "entity_id": C.id, "author": "claude", "body": "line one\nline two", "created_at": NOTE.created_at},
           {"id": SECOND.id, "entity_id": C.id, "author": "me", "body": "hi", "created_at": SECOND.created_at}]


TALKED = CardDetail(C, (), AWAY, "todo", (), (NOTE, SECOND))


@pytest.mark.parametrize("args, answers, pick", [
    pytest.param(["add", "--title", "x"], {"add": lambda cmd: Added(TALKED)}, lambda data: data, id="add"),
    pytest.param(["show", C.id], {"show": lambda cmd: Shown(TALKED)}, lambda data: data, id="show"),
    pytest.param(["list"], {"list_cards": lambda cmd: Listed((TALKED,))}, lambda data: data[0], id="list"),
])
def test_a_card_detail_carries_its_comments_in_order_in_its_place(client, args, answers, pick):
    detail = pick(json.loads(client(board=_board(**answers))(args).output)["data"])
    assert (detail["comments"], list(detail)[: len(KEYS)]) == (OBJECTS, KEYS)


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
    pytest.param(["block", C.id, "--by", "b1"], {"block": lambda cmd: Blocked(HELD)}, BLOCKED, id="block"),
    pytest.param(["unblock", C.id, "--by", "b1"], {"unblock": lambda cmd: Unblocked(HELD)}, BLOCKED, id="unblock"),
])
def test_a_detail_shows_its_derived_status_and_its_blockers_in_order(client, args, answers, data):
    assert client(board=_board(**answers))(args).output == json.dumps({"ok": True, "data": data}) + "\n"


@pytest.mark.parametrize("result, shown", [
    pytest.param(Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project is the error envelope"),
    pytest.param(Missing("nope"), _error("CardNotFoundError", "no card with id nope"), id="an unknown parent is the error envelope"),
    pytest.param(Foreign("f1", AWAY), _error("CardNotFoundError", FOREIGN), id="a parent of another project names its owner"),
    pytest.param(Unknown("nope"), _error("CardNotFoundError", "no card or issue with id nope"), id="an unknown blocker"),
    pytest.param(Unfit("document"), _error("InvalidBlockerError", UNFIT), id="a document cannot block"),
])
def test_add(client, result, shown):
    assert client(board=_board(add=lambda cmd: result))(["add", "--title", "T"]).output == shown


def _sent(cmd: AddCard) -> Added:
    card = Card(str(cmd.cwd), cmd.title, repr(cmd.description), type(cmd).__name__, repr(cmd.parent_id), repr(cmd.blocked_by), "t")
    return Added(_d(card))


@pytest.mark.parametrize("args, title, description, parent_id, blocked_by", [
    pytest.param(["add", "--title", "T"], "T", None, None, (), id="a title alone is sent with no description, parent or blocker"),
    pytest.param(["add", "--title", "T", "--description", "D", "--parent", "P"], "T", "D", "P", (),
                 id="a description and a parent are sent"),
    pytest.param(["add", "--title", "T", "--parent", ""], "T", None, "", (), id="an empty parent is sent as given"),
    pytest.param(["add", "--title", "T", "--blocked-by", "b", "--blocked-by", "a"], "T", None, None, ("b", "a"),
                 id="blockers are sent in the order given"),
])
def test_add_sends_the_resolved_working_directory_and_what_was_given(client, tmp_path: Path, monkeypatch, args, title,
                                                                      description, parent_id, blocked_by):
    monkeypatch.chdir(tmp_path)
    data = json.loads(client(board=_board(add=_sent))(args).output)["data"]
    sent = (data["id"], data["title"], data["description"], data["status"], data["parent_id"], data["created_at"])
    assert sent == (str(tmp_path.resolve()), title, repr(description), "AddCard", repr(parent_id), repr(blocked_by))


def test_add_without_a_title_does_not_ask_the_controller(client):
    board = _board()
    result = client(board=board)(["add"])
    assert "--title" in _plain(result.output)
    board.add.assert_not_called()


def test_add_help_explains_its_options(client):
    shown = _plain(client()(["add", "--help"]).output)
    texts = ("Create a card.", "Card title.", "Card description.", "Parent card id.", "Id of a card this one is blocked by (repeatable).")
    flags = ("--title", "--description", "--parent", "--blocked-by")
    assert ([flag in shown for flag in flags], [text in shown for text in texts]) == ([True] * 4, [True] * 5)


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


@pytest.mark.parametrize("result, shown", [
    pytest.param(Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project is the error envelope"),
    pytest.param(Missing("x"), _error("CardNotFoundError", "no card with id x"), id="an unknown card"),
    pytest.param(Foreign("f1", AWAY), _error("CardNotFoundError", FOREIGN), id="a card of another project names its owner"),
    pytest.param(Unknown("nope"), _error("CardNotFoundError", "no card or issue with id nope"), id="an unknown blocker"),
    pytest.param(Unfit("document"), _error("InvalidBlockerError", UNFIT), id="a document cannot block"),
    pytest.param(Looped("a", "b"), _error("CycleError", "blocking a on b would create a cycle"), id="a cycle"),
])
def test_block(client, result, shown):
    assert client(board=_board(block=lambda cmd: result))(["block", "X", "--by", "Y"]).output == shown


@pytest.mark.parametrize("result, shown", [
    pytest.param(Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project is the error envelope"),
    pytest.param(Missing("x"), _error("CardNotFoundError", "no card with id x"), id="an unknown card"),
    pytest.param(Foreign("f1", AWAY), _error("CardNotFoundError", FOREIGN), id="a card of another project names its owner"),
])
def test_unblock(client, result, shown):
    assert client(board=_board(unblock=lambda cmd: result))(["unblock", "X", "--by", "Y"]).output == shown


def _blocked(cmd: BlockCard) -> Blocked:
    return Blocked(_d(Card(str(cmd.cwd), cmd.card_id, cmd.blocker_id, type(cmd).__name__, None, "t", "t")))


def _unblocked(cmd: UnblockCard) -> Unblocked:
    return Unblocked(_d(Card(str(cmd.cwd), cmd.card_id, cmd.blocker_id, type(cmd).__name__, None, "t", "t")))


@pytest.mark.parametrize("args, answers, sent", [
    pytest.param(["block", "X", "--by", "Y"], {"block": _blocked}, "BlockCard", id="block"),
    pytest.param(["unblock", "X", "--by", "Y"], {"unblock": _unblocked}, "UnblockCard", id="unblock"),
])
def test_block_and_unblock_send_the_resolved_working_directory_the_card_and_the_blocker(client, tmp_path: Path, monkeypatch, args,
                                                                                        answers, sent):
    monkeypatch.chdir(tmp_path)
    data = json.loads(client(board=_board(**answers))(args).output)["data"]
    assert (data["id"], data["title"], data["description"], data["status"]) == (str(tmp_path.resolve()), "X", "Y", sent)


@pytest.mark.parametrize("args, named", [
    pytest.param(["block", "X"], "--by", id="block without --by"),
    pytest.param(["block", "--by", "Y"], "CARD_ID", id="block without a card"),
    pytest.param(["unblock", "X"], "--by", id="unblock without --by"),
    pytest.param(["unblock", "--by", "Y"], "CARD_ID", id="unblock without a card"),
])
def test_block_and_unblock_without_an_argument_do_not_ask_the_controller(client, args, named):
    board = _board()
    result = client(board=board)(args)
    assert (named in _plain(result.output), board.block.called, board.unblock.called) == (True, False, False)


@pytest.mark.parametrize("command, texts", [
    pytest.param("block", ("Mark a card as blocked by another card or an open issue.", "Id of the card to block.",
                           "Id of the card or issue blocking it; it may belong to another project."), id="block"),
    pytest.param("unblock", ("Remove a blocked-by relationship.", "Id of the card to unblock.", "Id of the blocker to remove."),
                 id="unblock"),
])
def test_block_and_unblock_help_explain_their_argument_and_option(client, command, texts):
    shown = _plain(client()([command, "--help"]).output)
    assert ([flag in shown for flag in ("CARD_ID", "--by")], [text in shown for text in texts]) == ([True, True], [True] * 3)


NODE_KEYS = ["id", "title", "description", "status", "blocked_by", "blockers", "created_at", "updated_at", "children"]
LEAF = {"id": C2.id, "title": "Second", "description": "d", "status": "blocked", "blocked_by": ["b1", "g1"], "blockers": ENTRIES,
        "created_at": C2.created_at, "updated_at": C2.updated_at, "children": []}
ROOT = {"id": C.id, "title": "My card", "description": None, "status": "todo", "blocked_by": [], "blockers": [],
        "created_at": C.created_at, "updated_at": C.updated_at, "children": [LEAF]}
GROWN = Grown((CardTree(C, "todo", (), (CardTree(C2, "blocked", (OWNED, GONE), ()),)),))
DEPTH = 200


def _chain(depth: int) -> CardTree:
    tree = CardTree(Card(f"n{depth - 1}", "t", None, "todo", None, "t", "t"), "todo", (), ())
    for level in reversed(range(depth - 1)):
        tree = CardTree(Card(f"n{level}", "t", None, "todo", None, "t", "t"), "todo", (), (tree,))
    return tree


def _depth(node: dict) -> int:
    return 1 + max((_depth(child) for child in node["children"]), default=0)


def test_a_tree_is_one_line_of_nested_nodes_with_their_derived_status_and_blockers_in_order(client):
    shown = client(board=_board(tree=lambda cmd: GROWN))(["tree"]).output
    document = json.loads(shown)
    root = document["data"][0]
    assert (shown.count("\n"), list(root), list(root["children"][0]), document) == (
        1, NODE_KEYS, NODE_KEYS, {"ok": True, "data": [ROOT]})


@pytest.mark.parametrize("args, result, shown", [
    pytest.param(["tree"], Grown(()), json.dumps({"ok": True, "data": []}) + "\n", id="an empty tree is an empty data list"),
    pytest.param(["tree"], Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project is the error envelope"),
    pytest.param(["tree", "x"], Missing("x"), _error("CardNotFoundError", "no card with id x"), id="an unknown card"),
    pytest.param(["tree", "f1"], Foreign("f1", AWAY), _error("CardNotFoundError", FOREIGN), id="a card of another project names its owner"),
])
def test_tree(client, args, result, shown):
    assert client(board=_board(tree=lambda cmd: result))(args).output == shown


def test_a_tree_200_levels_deep_is_shown_in_full(client):
    shown = client(board=_board(tree=lambda cmd: Grown((_chain(DEPTH),))))(["tree"]).output
    assert _depth(json.loads(shown)["data"][0]) == DEPTH


def _sent_tree(cmd: ShowTree) -> Grown:
    return Grown((CardTree(Card(str(cmd.cwd), repr(cmd.card_id), None, "todo", None, "t", "t"), type(cmd).__name__, (), ()),))


@pytest.mark.parametrize("args, card_id", [
    pytest.param(["tree"], None, id="no card id is sent as none"),
    pytest.param(["tree", "X"], "X", id="a card id is sent as given"),
])
def test_tree_sends_the_resolved_working_directory_and_the_card_id(client, tmp_path: Path, monkeypatch, args, card_id):
    monkeypatch.chdir(tmp_path)
    data = json.loads(client(board=_board(tree=_sent_tree))(args).output)["data"][0]
    assert (data["id"], data["title"], data["status"]) == (str(tmp_path.resolve()), repr(card_id), "ShowTree")


def test_tree_with_two_card_ids_does_not_ask_the_controller(client):
    board = _board()
    result = client(board=board)(["tree", "X", "Y"])
    assert "Got unexpected extra argument" in _plain(result.output)
    board.tree.assert_not_called()


def test_tree_help_explains_its_argument(client):
    shown = _plain(client()(["tree", "--help"]).output)
    texts = ("Print the hierarchy and dependency tree.", "[card_id]", "Root the tree at this card id (default: whole board).")
    assert [text in shown for text in texts] == [True] * 3


def _n(card_id: str, title: str, *children: CardTree, status: str = "todo", blockers: tuple[Blocker, ...] = ()) -> CardTree:
    return CardTree(Card(card_id, title, "never shown", "todo", None, "t", "t"), status, blockers, children)


PARENT_AND_CHILD = Grown((_n("p1", "Parent", _n("c1", "Child", status="blocked", blockers=(OWNED, GONE))),))
TWO_ROOTS = Grown((_n("a", "A", _n("a1", "A1"), _n("a2", "A2", _n("a2x", "A2x", status="blocked"), status="blocked")),
                   _n("b", "B", status="done")))
TWO_ROOTS_DRAWN = ("├── A [todo] (a)\n"
                   "│   ├── A1 [todo] (a1)\n"
                   "│   └── A2 [blocked] (a2)\n"
                   "│       └── A2x [blocked] (a2x)\n"
                   "└── B [done] (b)\n")
SIBLINGS = Grown((_n("r", "R", _n("x", "X", _n("x1", "X1")), _n("y", "Y", _n("y1", "Y1", _n("y1a", "Y1a"))), _n("z", "Z")),))
SIBLINGS_DRAWN = ("└── R [todo] (r)\n"
                  "    ├── X [todo] (x)\n"
                  "    │   └── X1 [todo] (x1)\n"
                  "    ├── Y [todo] (y)\n"
                  "    │   └── Y1 [todo] (y1)\n"
                  "    │       └── Y1a [todo] (y1a)\n"
                  "    └── Z [todo] (z)\n")


@pytest.mark.parametrize("flag", ["--pretty", "--human"])
@pytest.mark.parametrize("result, shown", [
    pytest.param(PARENT_AND_CHILD, "└── Parent [todo] (p1)\n    └── Child [blocked] (c1)\n",
                 id="one root and its child, no blockers drawn (brd test_output.py:76)"),
    pytest.param(TWO_ROOTS, TWO_ROOTS_DRAWN, id="two roots, the first with a nested child"),
    pytest.param(SIBLINGS, SIBLINGS_DRAWN, id="three siblings at a nested level, only the last closes"),
    pytest.param(Grown(()), "\n", id="an empty tree is one empty line"),
    pytest.param(Outside("/r/x"), f"Error (ProjectNotFoundError): {NOT_ABOVE}\n", id="outside every project"),
    pytest.param(Missing("x"), "Error (CardNotFoundError): no card with id x\n", id="an unknown card"),
    pytest.param(Foreign("f1", AWAY), f"Error (CardNotFoundError): {FOREIGN}\n", id="a card of another project names its owner"),
])
def test_tree_pretty(client, flag, result, shown):
    assert client(board=_board(tree=lambda cmd: result))(["tree", flag]).output == shown


def test_a_pretty_tree_never_shows_a_blocked_by_line(client):
    assert "blocked by" not in client(board=_board(tree=lambda cmd: PARENT_AND_CHILD))(["tree", "--pretty"]).output


def test_a_pretty_tree_200_levels_deep_is_drawn_in_full(client):
    lines = client(board=_board(tree=lambda cmd: Grown((_chain(DEPTH),))))(["tree", "--pretty"]).output.splitlines()
    assert (len(lines), lines[0], lines[-1]) == (DEPTH, "└── t [todo] (n0)", f"{'    ' * (DEPTH - 1)}└── t [todo] (n{DEPTH - 1})")


def test_a_non_ascii_title_is_escaped_in_json_and_drawn_as_it_is(client):
    board = _board(tree=lambda cmd: Grown((_n("n1", "café → ✓"),)))
    shown = (client(board=board)(["tree"]).output, client(board=board)(["tree", "--human"]).output)
    assert ('"title": "caf\\u00e9 \\u2192 \\u2713"' in shown[0], shown[1]) == (True, "└── café → ✓ [todo] (n1)\n")


@pytest.mark.parametrize("args", [
    pytest.param(["tree", "--pretty", "X"], id="the flag before the card id"),
    pytest.param(["tree", "X", "--human"], id="the other name after the card id"),
])
def test_pretty_tree_sends_the_same_command(client, tmp_path: Path, monkeypatch, args):
    monkeypatch.chdir(tmp_path)
    assert client(board=_board(tree=_sent_tree))(args).output == f"└── 'X' [ShowTree] ({tmp_path.resolve()})\n"


def test_tree_help_explains_its_flag(client):
    shown = _plain(client()(["tree", "--help"]).output)
    assert [text in shown for text in ("--pretty", "--human", "Human-readable output.")] == [True] * 3


def test_ready_cards_are_one_line_of_their_details_in_order(client):
    ready = Ready((_d(C, ("k1",)), _d(C2)))
    shown = client(board=_board(next_cards=lambda cmd: ready))(["next"]).output
    document = json.loads(shown)
    second = {**DETAIL, "id": C2.id, "title": "Second", "description": "d", "status": "done", "parent_id": "p1",
              "created_at": C2.created_at, "updated_at": C2.updated_at}
    assert (shown.count("\n"), [list(item) for item in document["data"]], document) == (
        1, [KEYS, KEYS], {"ok": True, "data": [{**DETAIL, "children": ["k1"]}, second]})


@pytest.mark.parametrize("args, result, shown", [
    pytest.param(["next"], Ready(()), json.dumps({"ok": True, "data": []}) + "\n", id="no ready card is an empty data list"),
    pytest.param(["next"], Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project is the error envelope"),
    pytest.param(["next", "--parent", "x"], Missing("x"), _error("CardNotFoundError", "no card with id x"), id="an unknown parent"),
    pytest.param(["next", "--parent", "f1"], Foreign("f1", AWAY), _error("CardNotFoundError", FOREIGN),
                 id="a parent of another project names its owner"),
])
def test_next(client, args, result, shown):
    assert client(board=_board(next_cards=lambda cmd: result))(args).output == shown


def test_a_non_ascii_ready_title_is_escaped_in_json(client):
    shown = client(board=_board(next_cards=lambda cmd: Ready((_d(replace(C, title="café → ✓")),))))(["next"]).output
    assert '"title": "caf\\u00e9 \\u2192 \\u2713"' in shown


def _sent_next(cmd: NextCards) -> Ready:
    card = Card(str(cmd.cwd), repr(cmd.limit), None, type(cmd).__name__, repr(cmd.parent_id), "t", "t")
    return Ready((_d(card),))


@pytest.mark.parametrize("args, limit, parent_id", [
    pytest.param(["next"], None, None, id="no limit and no parent are sent as none"),
    pytest.param(["next", "--limit", "2", "--parent", "X"], 2, "X", id="both are sent"),
    pytest.param(["next", "--limit", "-1"], -1, None, id="a negative limit is sent as given"),
    pytest.param(["next", "--parent", ""], None, "", id="an empty parent is sent as given"),
])
def test_next_sends_the_resolved_working_directory_the_limit_and_the_parent(client, tmp_path: Path, monkeypatch, args, limit,
                                                                            parent_id):
    monkeypatch.chdir(tmp_path)
    data = json.loads(client(board=_board(next_cards=_sent_next))(args).output)["data"][0]
    sent = (data["id"], data["title"], data["status"], data["parent_id"])
    assert sent == (str(tmp_path.resolve()), repr(limit), "NextCards", repr(parent_id))


@pytest.mark.parametrize("args, said", [
    pytest.param(["next", "--limit", "x"], "Invalid value for '--limit'", id="a limit that is no integer"),
    pytest.param(["next", "X"], "Got unexpected extra argument", id="a positional argument"),
])
def test_next_with_a_usage_error_does_not_ask_the_controller(client, args, said):
    board = _board()
    result = client(board=board)(args)
    assert said in _plain(result.output)
    board.next_cards.assert_not_called()


def test_next_help_explains_its_options(client):
    shown = _plain(client()(["next", "--help"]).output)
    texts = ("List unblocked todo cards, oldest first.", "--limit", "Return at most this many cards.", "--parent",
             "Ready direct children of this card id, instead of leaf cards across the whole board.")
    assert [text in shown for text in texts] == [True] * 5


FLAGS = ["--pretty", "--human"]
QUOTED = {**DETAIL, "title": "it's \"quoted\""}


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("args, method, result, shown", [
    pytest.param(["add", "--title", "t"], "add", Added(_d(C)), str(DETAIL) + "\n", id="add (brd output.py:42)"),
    pytest.param(["add", "--title", "t"], "add", Added(_d(replace(C, title="it's \"quoted\""))), str(QUOTED) + "\n",
                 id="add of a title holding both quotes, as repr gives it"),
    pytest.param(["update", "X"], "update", Updated(_d(C)), str(DETAIL) + "\n", id="update"),
    pytest.param(["block", "X", "--by", "Y"], "block", Blocked(HELD), str(BLOCKED) + "\n", id="block, with its blockers"),
    pytest.param(["unblock", "X", "--by", "Y"], "unblock", Unblocked(_d(C)), str(DETAIL) + "\n", id="unblock"),
    pytest.param(["delete", "X"], "delete", Deleted(("a", "b")), "{'deleted': ['a', 'b']}\n", id="delete, the ids in order"),
])
def test_a_pretty_answer_is_the_python_text_of_its_data(client, flag, args, method, result, shown):
    assert client(board=_board(**{method: lambda cmd: result}))([*args, flag]).output == shown


def test_a_pretty_blocker_entry_shows_its_project_or_none(client):
    shown = client(board=_board(block=lambda cmd: Blocked(HELD)))(["block", "X", "--by", "Y", "--pretty"]).output
    assert (f"'project': {{'id': '{AWAY.id}', 'name': 'away'}}" in shown, "'project': None" in shown) == (
        True, True)


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("args, method, result, shown", [
    pytest.param(["add", "--title", "T"], "add", Outside("/r/x"), f"Error (ProjectNotFoundError): {NOT_ABOVE}\n",
                 id="add outside every project (brd test_output.py:38)"),
    pytest.param(["add", "--title", "T"], "add", Missing("nope"), "Error (CardNotFoundError): no card with id nope\n",
                 id="add of an unknown parent"),
    pytest.param(["add", "--title", "T"], "add", Foreign("f1", AWAY), f"Error (CardNotFoundError): {FOREIGN}\n",
                 id="add of a parent of another project"),
    pytest.param(["add", "--title", "T"], "add", Unknown("nope"), "Error (CardNotFoundError): no card or issue with id nope\n",
                 id="add of an unknown blocker"),
    pytest.param(["add", "--title", "T"], "add", Unfit("document"), f"Error (InvalidBlockerError): {UNFIT}\n",
                 id="add blocked by a document"),
    pytest.param(["update", "X"], "update", Outside("/r/x"), f"Error (ProjectNotFoundError): {NOT_ABOVE}\n",
                 id="update outside every project"),
    pytest.param(["update", "X"], "update", Missing("nope"), "Error (CardNotFoundError): no card with id nope\n",
                 id="update of an unknown card"),
    pytest.param(["update", "X"], "update", Foreign("f1", AWAY), f"Error (CardNotFoundError): {FOREIGN}\n",
                 id="update of a card of another project"),
    pytest.param(["update", "X"], "update", Derived(),
                 "Error (InvalidStatusError): status cannot be set to 'blocked' directly; it is derived\n", id="update to blocked"),
    pytest.param(["update", "X"], "update", Invalid("x"), f"Error (InvalidStatusError): {INVALID.format(repr('x'))}\n",
                 id="update to an unknown status"),
    pytest.param(["update", "X"], "update", Cyclic("a", "b"), "Error (CycleError): setting a's parent to b would create a cycle\n",
                 id="update closing a loop"),
    pytest.param(["delete", "X"], "delete", Outside("/r/x"), f"Error (ProjectNotFoundError): {NOT_ABOVE}\n",
                 id="delete outside every project"),
    pytest.param(["delete", "X"], "delete", Missing("nope"),
                 "Error (CardNotFoundError): no card, issue, or document with id nope\n", id="delete of an unknown id"),
    pytest.param(["delete", "X"], "delete", Foreign("f1", AWAY), f"Error (CardNotFoundError): {FOREIGN}\n",
                 id="delete of a card of another project"),
    pytest.param(["delete", "X"], "delete", Parental("p"),
                 "Error (CardHasChildrenError): card p has children; use --cascade to delete them too\n",
                 id="delete of a card with children"),
    pytest.param(["block", "X", "--by", "Y"], "block", Outside("/r/x"), f"Error (ProjectNotFoundError): {NOT_ABOVE}\n",
                 id="block outside every project"),
    pytest.param(["block", "X", "--by", "Y"], "block", Missing("x"), "Error (CardNotFoundError): no card with id x\n",
                 id="block of an unknown card"),
    pytest.param(["block", "X", "--by", "Y"], "block", Foreign("f1", AWAY), f"Error (CardNotFoundError): {FOREIGN}\n",
                 id="block of a card of another project"),
    pytest.param(["block", "X", "--by", "Y"], "block", Unknown("nope"),
                 "Error (CardNotFoundError): no card or issue with id nope\n", id="block by an unknown blocker"),
    pytest.param(["block", "X", "--by", "Y"], "block", Unfit("document"), f"Error (InvalidBlockerError): {UNFIT}\n",
                 id="block by a document"),
    pytest.param(["block", "X", "--by", "Y"], "block", Looped("a", "b"), "Error (CycleError): blocking a on b would create a cycle\n",
                 id="block closing a loop"),
    pytest.param(["unblock", "X", "--by", "Y"], "unblock", Outside("/r/x"), f"Error (ProjectNotFoundError): {NOT_ABOVE}\n",
                 id="unblock outside every project"),
    pytest.param(["unblock", "X", "--by", "Y"], "unblock", Missing("x"), "Error (CardNotFoundError): no card with id x\n",
                 id="unblock of an unknown card"),
    pytest.param(["unblock", "X", "--by", "Y"], "unblock", Foreign("f1", AWAY), f"Error (CardNotFoundError): {FOREIGN}\n",
                 id="unblock of a card of another project"),
    pytest.param(["list"], "list_cards", Outside("/r/x"), f"Error (ProjectNotFoundError): {NOT_ABOVE}\n",
                 id="list outside every project"),
    pytest.param(["next"], "next_cards", Outside("/r/x"), f"Error (ProjectNotFoundError): {NOT_ABOVE}\n",
                 id="next outside every project"),
    pytest.param(["next", "--parent", "x"], "next_cards", Missing("x"), "Error (CardNotFoundError): no card with id x\n",
                 id="next under an unknown parent"),
    pytest.param(["next", "--parent", "f1"], "next_cards", Foreign("f1", AWAY), f"Error (CardNotFoundError): {FOREIGN}\n",
                 id="next under a parent of another project"),
    pytest.param(["show", "X"], "show", Outside("/r/x"), f"Error (ProjectNotFoundError): {NOT_ABOVE}\n",
                 id="show outside every project"),
    pytest.param(["show", "nope"], "show", Missing("nope"),
                 "Error (CardNotFoundError): no card, issue, or document with id nope\n", id="show of an unknown id"),
])
def test_a_pretty_refusal_is_one_error_line(client, flag, args, method, result, shown):
    assert client(board=_board(**{method: lambda cmd: result}))([*args, flag]).output == shown


@pytest.mark.parametrize("args, method, answer, sent", [
    pytest.param(["update", "X", "--human", "--title", "T"], "update", Updated(_d(C)),
                 lambda cwd: UpdateCard(cwd, "X", "T", None, None, None, False), id="update, the flag between the id and an option"),
    pytest.param(["update", "X", "--pretty", "--title", "T", "--clear-parent"], "update", Updated(_d(C)),
                 lambda cwd: UpdateCard(cwd, "X", "T", None, None, None, True), id="update, the flag between two options"),
    pytest.param(["add", "--pretty", "--title", "T", "--blocked-by", "b"], "add", Added(_d(C)),
                 lambda cwd: AddCard(cwd, "T", None, None, ("b",)), id="add, the flag first"),
    pytest.param(["delete", "--pretty", "X", "--cascade"], "delete", Deleted(("X",)),
                 lambda cwd: DeleteCard(cwd, "X", True), id="delete, the flag before the id"),
    pytest.param(["block", "X", "--human", "--by", "Y"], "block", Blocked(_d(C)),
                 lambda cwd: BlockCard(cwd, "X", "Y"), id="block"),
    pytest.param(["unblock", "X", "--by", "Y", "--pretty"], "unblock", Unblocked(_d(C)),
                 lambda cwd: UnblockCard(cwd, "X", "Y"), id="unblock, the flag last"),
    pytest.param(["list", "--human", "--status", "todo"], "list_cards", Listed(()),
                 lambda cwd: ListCards(cwd, "todo", None), id="list"),
    pytest.param(["next", "--pretty", "--limit", "2", "--parent", "P"], "next_cards", Ready(()),
                 lambda cwd: NextCards(cwd, 2, "P"), id="next"),
    pytest.param(["show", "X", "--pretty"], "show", Shown(_d(C)), lambda cwd: ShowCard(cwd, "X"), id="show"),
])
def test_the_flag_sends_the_same_command(client, tmp_path: Path, monkeypatch, args, method, answer, sent):
    monkeypatch.chdir(tmp_path)
    board = _board(**{method: Mock(return_value=answer)})
    client(board=board)(args)
    assert getattr(board, method).call_args.args == (sent(tmp_path.resolve()),)


@pytest.mark.parametrize("command", ["add", "show", "list", "update", "delete", "block", "unblock", "next"])
def test_every_card_command_help_explains_its_flag(client, command):
    shown = _plain(client()([command, "--help"]).output)
    assert [text in shown for text in ("--pretty", "--human", "Human-readable output.")] == [True] * 3


LINES = f"{C.id}  [todo]  My card\n{C.id}  [blocked]  My card\n"


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("args, method, result, shown", [
    pytest.param(["list"], "list_cards", Listed((_d(C), HELD)), LINES, id="list, one line per card (brd test_output.py:46)"),
    pytest.param(["next"], "next_cards", Ready((_d(C), HELD)), LINES, id="next, one line per card (brd test_pretty.py:46)"),
    pytest.param(["list"], "list_cards", Listed(()), "\n", id="no card listed is one empty line"),
    pytest.param(["next"], "next_cards", Ready(()), "\n", id="no ready card is one empty line"),
    pytest.param(["list"], "list_cards", Listed((_d(replace(C, title="café → ✓")),)), f"{C.id}  [todo]  café → ✓\n",
                 id="a non-ascii title is printed as it is"),
])
def test_pretty_list_and_next_are_one_line_per_card(client, flag, args, method, result, shown):
    assert client(board=_board(**{method: lambda cmd: result}))([*args, flag]).output == shown


def test_pretty_list_never_shows_a_blocked_by_line(client):
    assert "blocked by" not in client(board=_board(list_cards=lambda cmd: Listed((HELD,))))(["list", "--pretty"]).output


HOME = Owner(id="a0a0a0a0-a0a0-4a0a-8a0a-a0a0a0a0a0a0", name="home")
TWIN_HOME = Owner(id="e0e0e0e0-e0e0-4e0e-8e0e-e0e0e0e0e0e0", name="home")
HEAD = f"My card  [todo]  ({C.id})"
HELD_HEAD = f"My card  [blocked]  ({C.id})"


def _card(*blockers: Blocker, owner: Owner = HOME, description: str | None = None, status: str = "blocked") -> Shown:
    return Shown(CardDetail(replace(C, description=description), (), owner, status, blockers))


def _b(blocker_id: str, kind: str, project: Owner, title: str, status: str | None = "todo") -> Blocker:
    return Blocker(blocker_id, kind, project, title, status, False)


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, shown", [
    pytest.param(_card(status="todo"), HEAD, id="no blockers and no description, the header alone"),
    pytest.param(_card(status="todo", description=""), HEAD, id="an empty description, the header alone"),
    pytest.param(_card(status="todo", description="line one\nline two"), f"{HEAD}\n\nline one\nline two",
                 id="a description after an empty line, its lines kept (brd test_pretty.py:4)"),
    pytest.param(_card(status="todo", description="  "), f"{HEAD}\n\n  ", id="a description of only spaces is shown"),
    pytest.param(_card(_b("b2", "card", HOME, "Blocker")), f"{HELD_HEAD}\nblocked by: [[Blocker]] (card)",
                 id="a local card blocker (brd test_pretty.py:51)"),
    pytest.param(_card(_b("i1", "issue", HOME, "Grammar ambiguity", "open")),
                 f"{HELD_HEAD}\nblocked by: [[Grammar ambiguity]] (issue, open)", id="a local issue blocker (brd test_pretty.py:17)"),
    pytest.param(_card(_b("n1", "document", HOME, "Notes", None), status="todo"), f"{HEAD}\nblocked by: [[Notes]] (card)",
                 id="a local document blocker reads card, brd's oddity"),
    pytest.param(_card(_b("b1", "card", AWAY, "Far card")), f"{HELD_HEAD}\nblocked by: away: Far card",
                 id="a foreign card blocker (brd test_cli.py:980)"),
    pytest.param(_card(_b("i2", "issue", AWAY, "Far issue", "open")), f"{HELD_HEAD}\nblocked by: away: Far issue",
                 id="a foreign issue blocker (brd test_cli.py:997)"),
    pytest.param(_card(_b("n2", "document", AWAY, "Far notes", None), status="todo"), f"{HEAD}\nblocked by: away: Far notes",
                 id="a foreign document blocker (brd test_cli.py:1008)"),
    pytest.param(_card(GONE), f"{HELD_HEAD}\nblocked by: not-found g1", id="a not-found blocker (brd test_cli.py:1164)"),
    pytest.param(_card(_b("a1", "card", HOME, "A"), _b("b3", "card", AWAY, "B"), GONE),
                 f"{HELD_HEAD}\nblocked by: [[A]] (card), away: B, not-found g1", id="mixed, in order (brd test_cli.py:1020)"),
    pytest.param(_card(_b("x1", "card", AWAY, "X"), _b("y1", "card", HOME, "Y"), owner=AWAY),
                 f"{HELD_HEAD}\nblocked by: [[X]] (card), home: Y", id="local is the card's owner (brd test_cli.py:1031)"),
    pytest.param(_card(_b("t1", "card", TWIN_HOME, "Twin")), f"{HELD_HEAD}\nblocked by: home: Twin",
                 id="a project of the same name is told apart by id (brd test_cli.py:1048)"),
    pytest.param(_card(_b("b2", "card", HOME, "Blocker"), description="Why."), f"{HELD_HEAD}\nblocked by: [[Blocker]] (card)\n\nWhy.",
                 id="blockers, then the description"),
    pytest.param(Shown(_d(replace(C, title="café → ✓"))), f"café → ✓  [todo]  ({C.id})", id="a non-ascii title is printed as it is"),
])
def test_pretty_show_is_brds_card_text(client, flag, result, shown):
    assert client(board=_board(show=lambda cmd: result))(["show", "X", flag]).output == shown + "\n"


ISSUE = Issue(id="91919191-9191-4919-8919-919191919191", title="Q", body=None, status="open", close_reason=None,
              created_at="2026-11-28T20:10:15+00:00", updated_at="2026-11-28T20:10:16+00:00")
ISSUE_KEYS = ["id", "kind", "title", "body", "status", "close_reason", "blocks", "created_at", "updated_at", "comments", "refs",
              "referenced_by"]
ISSUE_HEAD = f"Q  [open]  ({ISSUE.id})"
ELSEWHERE = f"no issue with id i9 in this project; it belongs to project away ({AWAY.id})"


def _viewed(*blocks: BlockedCard, **changes) -> Viewed:
    return Viewed(IssueDetail(replace(ISSUE, **changes), AWAY, blocks))


def test_a_viewed_issue_is_its_detail_then_its_owner(client):
    shown = client(board=_board(show=lambda cmd: _viewed(BlockedCard("a1", "A"))))(["show", ISSUE.id]).output
    document = json.loads(shown)
    data = {"id": ISSUE.id, "kind": "issue", "title": "Q", "body": None, "status": "open", "close_reason": None, "blocks": ["a1"],
            "created_at": ISSUE.created_at, "updated_at": ISSUE.updated_at, "comments": [], "refs": [], "referenced_by": [],
            "project": {"id": AWAY.id, "name": "away"}}
    assert (shown.count("\n"), list(document["data"]), document) == (1, [*ISSUE_KEYS, "project"], {"ok": True, "data": data})


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, shown", [
    pytest.param(_viewed(), ISSUE_HEAD, id="no blocks and no body, the header alone"),
    pytest.param(_viewed(status="closed", close_reason="wontfix"), f"Q  [closed: wontfix]  ({ISSUE.id})",
                 id="a close reason beside the status (brd test_pretty.py:30)"),
    pytest.param(_viewed(status="closed"), f"Q  [closed]  ({ISSUE.id})", id="closed without a reason"),
    pytest.param(_viewed(BlockedCard("a1", "Work"), BlockedCard("e1", "Other")), f"{ISSUE_HEAD}\nblocks: [[Work]], [[Other]]",
                 id="the cards it blocks in order, a foreign one unprefixed"),
    pytest.param(Viewed(IssueDetail(replace(ISSUE, body="line one\n[[ghost]]"), AWAY, (),
                                    rendered=Rendered("line one\n[[ghost]] (unresolved)", ()))),
                 f"{ISSUE_HEAD}\n\nline one\n[[ghost]] (unresolved)",
                 id="the body after an empty line, its links rendered (brd pretty.py:96)"),
    pytest.param(_viewed(body="line one\n[[ghost]]"), f"{ISSUE_HEAD}\n\nline one\n[[ghost]]",
                 id="with no rendered text the stored body is printed"),
    pytest.param(_viewed(body=""), ISSUE_HEAD, id="an empty body, the header alone"),
    pytest.param(_viewed(BlockedCard("a1", "Work"), body="Why."), f"{ISSUE_HEAD}\nblocks: [[Work]]\n\nWhy.", id="blocks, then the body"),
    pytest.param(_viewed(title="café → ✓", body='say "hi"'), f"café → ✓  [open]  ({ISSUE.id})\n\nsay \"hi\"",
                 id="non-ascii and quotes printed as they are"),
])
def test_pretty_show_of_an_issue_is_brds_issue_text(client, flag, result, shown):
    assert client(board=_board(show=lambda cmd: result))(["show", "X", flag]).output == shown + "\n"


COMMENT_LINES = "claude · 2026-11-28 20:10\n  line one\n  line two\nme · 2026-11-29 08:00\n  hi"


def _talked(*comments: Comment, description: str | None = None, status: str = "todo", blockers: tuple[Blocker, ...] = ()) -> Shown:
    return Shown(CardDetail(replace(C, description=description), (), HOME, status, blockers, comments))


def _discussed(*comments: Comment, body: str | None = None, blocks: tuple[BlockedCard, ...] = ()) -> Viewed:
    return Viewed(IssueDetail(replace(ISSUE, body=body), AWAY, blocks, comments))


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, shown", [
    pytest.param(_talked(NOTE, SECOND, description="Why."), f"{HEAD}\n\nWhy.\n\n── comments ──\n{COMMENT_LINES}",
                 id="a card's description, then its comments (brd test_pretty.py:4)"),
    pytest.param(_talked(SECOND), f"{HEAD}\n\n── comments ──\nme · 2026-11-29 08:00\n  hi",
                 id="a card with no description, the comments after one empty line"),
    pytest.param(_talked(SECOND, status="blocked", blockers=(_b("b2", "card", HOME, "Blocker"),)),
                 f"{HELD_HEAD}\nblocked by: [[Blocker]] (card)\n\n── comments ──\nme · 2026-11-29 08:00\n  hi",
                 id="a card's blocker line, then its comments"),
    pytest.param(Shown(CardDetail(C, (), HOME, "todo", (), (replace(SECOND, body="see [[ghost]]"),),
                                  rendered=Rendered("", ("see [[ghost]] (unresolved)",)))),
                 f"{HEAD}\n\n── comments ──\nme · 2026-11-29 08:00\n  see [[ghost]] (unresolved)",
                 id="a comment body rendered (brd pretty.py:99)"),
    pytest.param(Shown(CardDetail(C, (), HOME, "todo", (), (NOTE,), rendered=Rendered("", ("rendered one\nrendered two",)))),
                 f"{HEAD}\n\n── comments ──\nclaude · 2026-11-28 20:10\n  rendered one\n  rendered two",
                 id="a rendered comment body split into lines"),
    pytest.param(_talked(replace(SECOND, body="see [[ghost]]")), f"{HEAD}\n\n── comments ──\nme · 2026-11-29 08:00\n  see [[ghost]]",
                 id="with no rendered texts the stored comment body is printed"),
    pytest.param(_discussed(NOTE, SECOND, body="Why."), f"{ISSUE_HEAD}\n\nWhy.\n\n── comments ──\n{COMMENT_LINES}",
                 id="an issue's body, then its comments (brd test_pretty.py:10)"),
    pytest.param(_discussed(SECOND), f"{ISSUE_HEAD}\n\n── comments ──\nme · 2026-11-29 08:00\n  hi",
                 id="an issue with no body, the comments after one empty line"),
    pytest.param(_discussed(SECOND, blocks=(BlockedCard("a1", "Work"),)),
                 f"{ISSUE_HEAD}\nblocks: [[Work]]\n\n── comments ──\nme · 2026-11-29 08:00\n  hi",
                 id="an issue's blocks line, then its comments"),
])
def test_pretty_show_ends_with_the_comments_section(client, flag, result, shown):
    assert client(board=_board(show=lambda cmd: result))(["show", "X", flag]).output == shown + "\n"


@pytest.mark.parametrize("args, shown", [
    pytest.param(["delete", "i9"], _error("IssueNotFoundError", ELSEWHERE), id="json"),
    pytest.param(["delete", "i9", "--pretty"], f"Error (IssueNotFoundError): {ELSEWHERE}\n", id="pretty"),
])
def test_delete_of_another_projects_issue_names_its_owner(client, args, shown):
    assert client(board=_board(delete=lambda cmd: Elsewhere("i9", AWAY)))(args).output == shown


DOC = Document(id="d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0", title="notes", source_path="docs/notes.md", stem="notes", content_hash="h",
               created_at="2026-11-28T20:10:15.123456+00:00", updated_at="2026-11-28T20:10:16+00:00")
PAPER = DocumentDetail(DOC, "ok", "# Notes\n\nSee [[x]].\n", AWAY)
DOC_KEYS = ["id", "kind", "title", "source_path", "source_state", "tags", "created_at", "updated_at", "content", "refs", "referenced_by",
            "project"]
DOC_DATA = {"id": DOC.id, "kind": "document", "title": "notes", "source_path": "docs/notes.md", "source_state": "ok", "tags": [],
            "created_at": DOC.created_at, "updated_at": DOC.updated_at, "content": "# Notes\n\nSee [[x]].\n", "refs": [],
            "referenced_by": [], "project": {"id": AWAY.id, "name": "away"}}
DOC_HEAD = f"notes  [ok]  ({DOC.id})\npath: docs/notes.md"
ESCAPED = "../outside.md is outside the project root /r/home"
ABROAD = f"no document with id d9 in this project; it belongs to project away ({AWAY.id})"
TAGGED_PAPER = replace(PAPER, tags=("design", "wip"))
PAPER_SHOWN = replace(PAPER, rendered=Rendered("# Notes\n\nSee [[x]] (unresolved).\n", ()))


def test_a_shown_document_is_its_summary_its_content_and_its_owner(client):
    shown = client(board=_board(show=lambda cmd: Displayed(PAPER)))(["show", DOC.id]).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document["data"]), document) == (1, DOC_KEYS, {"ok": True, "data": DOC_DATA})


def test_a_shown_lost_document_has_null_content(client):
    lost = replace(PAPER, state="lost", content=None)
    data = json.loads(client(board=_board(show=lambda cmd: Displayed(lost)))(["show", DOC.id]).output)["data"]
    assert (data["source_state"], data["content"]) == ("lost", None)


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, shown", [
    pytest.param(Displayed(PAPER_SHOWN), f"{DOC_HEAD}\n\n# Notes\n\nSee [[x]] (unresolved).\n",
                 id="header, path, an empty line, then the content, its links rendered (brd test_pretty.py:23)"),
    pytest.param(Displayed(PAPER), f"{DOC_HEAD}\n\n# Notes\n\nSee [[x]].\n", id="with no rendered text the stored content is printed"),
    pytest.param(Displayed(replace(PAPER_SHOWN, content="")), DOC_HEAD, id="an empty stored content prints none, rendered or not"),
    pytest.param(Displayed(replace(PAPER, content="no newline")), f"{DOC_HEAD}\n\nno newline", id="content without a final newline"),
    pytest.param(Displayed(replace(PAPER, state="lost", content=None)), f"notes  [lost]  ({DOC.id})\npath: docs/notes.md",
                 id="no content, two lines"),
    pytest.param(Displayed(replace(PAPER, content="")), DOC_HEAD, id="empty content, two lines"),
    pytest.param(Displayed(TAGGED_PAPER), f"{DOC_HEAD}\ntags: #design #wip\n\n# Notes\n\nSee [[x]].\n",
                 id="a tags line right after the path (brd test_pretty.py:34)"),
    pytest.param(Displayed(replace(TAGGED_PAPER, state="lost", content=None)),
                 f"notes  [lost]  ({DOC.id})\npath: docs/notes.md\ntags: #design #wip", id="tags and no content, three lines"),
])
def test_pretty_show_of_a_document_is_brds_document_text(client, flag, result, shown):
    assert client(board=_board(show=lambda cmd: result))(["show", "X", flag]).output == shown + "\n"


@pytest.mark.parametrize("args, shown", [
    pytest.param(["show", "X"], _error("PathOutsideProjectError", ESCAPED), id="json"),
    pytest.param(["show", "X", "--pretty"], f"Error (PathOutsideProjectError): {ESCAPED}\n", id="pretty"),
])
def test_show_refused_by_an_escaping_document_names_its_path_and_the_root(client, args, shown):
    assert client(board=_board(show=lambda cmd: Escaped("../outside.md", "/r/home")))(args).output == shown


@pytest.mark.parametrize("args, shown", [
    pytest.param(["delete", "d9"], _error("DocumentNotFoundError", ABROAD), id="json"),
    pytest.param(["delete", "d9", "--pretty"], f"Error (DocumentNotFoundError): {ABROAD}\n", id="pretty"),
])
def test_delete_of_another_projects_document_names_its_owner(client, args, shown):
    assert client(board=_board(delete=lambda cmd: Abroad("d9", AWAY)))(args).output == shown


def test_a_shown_document_answers_its_tags_in_place(client):
    data = json.loads(client(board=_board(show=lambda cmd: Displayed(TAGGED_PAPER)))(["show", DOC.id]).output)["data"]
    assert (list(data), data["tags"]) == (DOC_KEYS, ["design", "wip"])


SPIKE = Reference("b1", "card", "Tokenizer spike", "explicit")
ASKED = Reference("q1", "issue", "Q", "explicit")
LOST = Reference("g1", None, None, "link")
SPIKE_ENTRY = {"id": "b1", "kind": "card", "title": "Tokenizer spike", "origin": "explicit"}
ASKED_ENTRY = {"id": "q1", "kind": "issue", "title": "Q", "origin": "explicit"}
LOST_ENTRY = {"id": "g1", "kind": None, "title": None, "origin": "link"}
REFERRED = replace(_d(C), refs=(SPIKE, LOST), referenced_by=(ASKED,))


@pytest.mark.parametrize("args, answers, pick", [
    pytest.param(["add", "--title", "x"], {"add": lambda cmd: Added(REFERRED)}, lambda data: data, id="add"),
    pytest.param(["show", C.id], {"show": lambda cmd: Shown(REFERRED)}, lambda data: data, id="show"),
    pytest.param(["list"], {"list_cards": lambda cmd: Listed((REFERRED,))}, lambda data: data[0], id="list"),
    pytest.param(["update", "X"], {"update": lambda cmd: Updated(REFERRED)}, lambda data: data, id="update"),
    pytest.param(["block", "X", "--by", "Y"], {"block": lambda cmd: Blocked(REFERRED)}, lambda data: data, id="block"),
    pytest.param(["unblock", "X", "--by", "Y"], {"unblock": lambda cmd: Unblocked(REFERRED)}, lambda data: data, id="unblock"),
    pytest.param(["next"], {"next_cards": lambda cmd: Ready((REFERRED,))}, lambda data: data[0], id="next"),
])
def test_a_card_detail_answers_its_references_in_place_in_order(client, args, answers, pick):
    detail = pick(json.loads(client(board=_board(**answers))(args).output)["data"])
    assert (detail["refs"], detail["referenced_by"], list(detail)[: len(KEYS)], [list(entry) for entry in detail["refs"]]) == (
        [SPIKE_ENTRY, LOST_ENTRY], [ASKED_ENTRY], KEYS, [["id", "kind", "title", "origin"]] * 2)


def test_a_viewed_issue_answers_its_references_in_place(client):
    viewed = Viewed(IssueDetail(ISSUE, AWAY, (), (), (SPIKE,), (ASKED, LOST)))
    data = json.loads(client(board=_board(show=lambda cmd: viewed))(["show", ISSUE.id]).output)["data"]
    assert (list(data), data["refs"], data["referenced_by"]) == ([*ISSUE_KEYS, "project"], [SPIKE_ENTRY], [ASKED_ENTRY, LOST_ENTRY])


def test_a_shown_document_answers_its_references_in_place(client):
    shown = Displayed(replace(PAPER, refs=(LOST,), referenced_by=(SPIKE,)))
    data = json.loads(client(board=_board(show=lambda cmd: shown))(["show", DOC.id]).output)["data"]
    assert (list(data), data["refs"], data["referenced_by"]) == (DOC_KEYS, [LOST_ENTRY], [SPIKE_ENTRY])


@pytest.mark.parametrize("flag", FLAGS)
def test_a_pretty_detail_shows_its_references_inside_its_python_text(client, flag):
    shown = client(board=_board(add=lambda cmd: Added(REFERRED)))(["add", "--title", "t", flag]).output
    assert shown == str({**DETAIL, "refs": [SPIKE_ENTRY, LOST_ENTRY], "referenced_by": [ASKED_ENTRY]}) + "\n"


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, shown", [
    pytest.param(Shown(replace(_d(C), refs=(SPIKE,))), f"{HEAD}\n\nrefs: Tokenizer spike (card)",
                 id="a card's refs after an empty line (brd test_pretty.py:11)"),
    pytest.param(Shown(replace(_d(C), referenced_by=(ASKED,))), f"{HEAD}\n\nreferenced by: Q (issue)", id="only incoming, no refs line"),
    pytest.param(Shown(REFERRED), f"{HEAD}\n\nrefs: Tokenizer spike (card), not-found g1\nreferenced by: Q (issue)",
                 id="refs then referenced by, a null entry not-found, joined by a comma"),
    pytest.param(Shown(replace(_d(C), refs=(SPIKE, replace(SPIKE, origin="link")))), f"{HEAD}\n\nrefs: Tokenizer spike (card)",
                 id="an id held twice is shown once (brd pretty.py:24)"),
    pytest.param(Shown(CardDetail(replace(C, description="Why."), (), HOME, "blocked", (_b("b2", "card", HOME, "Blocker"),), (SECOND,),
                                  (SPIKE,))),
                 f"{HELD_HEAD}\nblocked by: [[Blocker]] (card)\n\nWhy.\n\nrefs: Tokenizer spike (card)"
                 "\n\n── comments ──\nme · 2026-11-29 08:00\n  hi",
                 id="blockers, the description, the references, then the comments (brd pretty.py:87)"),
    pytest.param(Viewed(IssueDetail(replace(ISSUE, body="Why."), AWAY, (BlockedCard("a1", "Work"),), (), (SPIKE,), (LOST,))),
                 f"{ISSUE_HEAD}\nblocks: [[Work]]\n\nWhy.\n\nrefs: Tokenizer spike (card)\nreferenced by: not-found g1",
                 id="an issue's blocks, its body, then its references"),
    pytest.param(Displayed(replace(TAGGED_PAPER, referenced_by=(ASKED,), rendered=PAPER_SHOWN.rendered)),
                 f"{DOC_HEAD}\ntags: #design #wip\n\n# Notes\n\nSee [[x]] (unresolved).\n\n\nreferenced by: Q (issue)",
                 id="a document's tags, its rendered content, then its references (brd test_pretty.py:35)"),
    pytest.param(Displayed(replace(PAPER, state="lost", content=None, refs=(SPIKE,))),
                 f"notes  [lost]  ({DOC.id})\npath: docs/notes.md\n\nrefs: Tokenizer spike (card)", id="a document with no content"),
])
def test_pretty_show_adds_the_reference_lines_before_the_comments(client, flag, result, shown):
    assert client(board=_board(show=lambda cmd: result))(["show", "X", flag]).output == shown + "\n"


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, shown", [
    pytest.param(Shown(CardDetail(replace(C, description="after [[b1]]"), (), HOME, "todo", (),
                                  rendered=Rendered("after [[Tokenizer spike]]", ()))),
                 f"{HEAD}\n\nafter [[Tokenizer spike]]", id="a card's description rendered (brd test_pretty.py:4)"),
    pytest.param(Shown(CardDetail(replace(C, description=""), (), HOME, "todo", (), rendered=Rendered("x", ()))), HEAD,
                 id="an empty stored description prints none, rendered or not (brd pretty.py:96)"),
])
def test_pretty_show_prints_the_rendered_texts(client, flag, result, shown):
    assert client(board=_board(show=lambda cmd: result))(["show", "X", flag]).output == shown + "\n"


@pytest.mark.parametrize("result, pick, stored", [
    pytest.param(Shown(CardDetail(replace(C, description="see [[b1]]"), (), HOME, "todo", (), (replace(SECOND, body="[[b1]]"),),
                                  rendered=Rendered("see [[B]]", ("[[B]]",)))),
                 lambda data: (data["description"], data["comments"][0]["body"]), ("see [[b1]]", "[[b1]]"), id="a card"),
    pytest.param(Viewed(IssueDetail(replace(ISSUE, body="see [[b1]]"), AWAY, (), rendered=Rendered("see [[B]]", ()))),
                 lambda data: data["body"], "see [[b1]]", id="an issue"),
    pytest.param(Displayed(PAPER_SHOWN), lambda data: data["content"], "# Notes\n\nSee [[x]].\n", id="a document"),
])
def test_json_keeps_the_stored_texts(client, result, pick, stored):
    document = json.loads(client(board=_board(show=lambda cmd: result))(["show", "X"]).output)
    assert pick(document["data"]) == stored
