import json
import re
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.contract import (
    AddComment,
    Alien,
    Anonymous,
    Blank,
    Comment,
    Commented,
    DeleteComment,
    Erased,
    ListComments,
    Mute,
    Nowhere,
    Outside,
    Overseas,
    Owner,
    Thread,
    Unheard,
)

AWAY = Owner(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away")
CARD_ID = "c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1"
STAMP = "2026-11-28T20:10:15.123456+00:00"
NOTE = Comment(id="e7e7e7e7-e7e7-4e7e-8e7e-e7e7e7e7e7e7", entity_id=CARD_ID, author="claude", body="line one\nline two",
               created_at=STAMP)
SECOND = Comment(id="e8e8e8e8-e8e8-4e8e-8e8e-e8e8e8e8e8e8", entity_id=CARD_ID, author="me", body="hi",
                 created_at="2026-11-29T08:00:00+00:00")
KEYS = ["id", "entity_id", "author", "body", "created_at"]
OBJECT = {"id": NOTE.id, "entity_id": CARD_ID, "author": "claude", "body": "line one\nline two", "created_at": STAMP}
SECOND_OBJECT = {"id": SECOND.id, "entity_id": CARD_ID, "author": "me", "body": "hi", "created_at": "2026-11-29T08:00:00+00:00"}
NOT_ABOVE = "no registered project at or above /r/x; run `unlit init` there"
NO_AUTHOR = "no comment author; pass --author or set $UNLIT_AUTHOR"
FLAGS = ["--pretty", "--human"]


def _foreign(kind: str, item_id: str) -> str:
    return f"no {kind} with id {item_id} in this project; it belongs to project away ({AWAY.id})"


def _error(type: str, message: str) -> str:
    return json.dumps({"ok": False, "error": {"type": type, "message": message}}) + "\n"


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


def _board(**answers) -> Mock:
    return Mock(spec=BoardController, **answers)


ADD_REFUSALS = [
    pytest.param(Outside("/r/x"), "ProjectNotFoundError", NOT_ABOVE, id="outside every project"),
    pytest.param(Anonymous(), "NoAuthorError", NO_AUTHOR, id="no author anywhere"),
    pytest.param(Nowhere("nope"), "EntityNotFoundError", "no entity with id nope", id="no entity (brd entities.py:34)"),
    pytest.param(Alien("f1", "card", AWAY), "CardNotFoundError", _foreign("card", "f1"), id="another project's card"),
    pytest.param(Alien("i9", "issue", AWAY), "IssueNotFoundError", _foreign("issue", "i9"), id="another project's issue"),
    pytest.param(Alien("d9", "document", AWAY), "DocumentNotFoundError", _foreign("document", "d9"),
                 id="another project's document"),
    pytest.param(Mute("document"), "NotCommentableError", "documents can't be commented on",
                 id="an own document (brd test_comments.py:25)"),
    pytest.param(Blank(), "EmptyCommentError", "comment body is empty", id="an empty body (brd test_comments.py:38)"),
]
LIST_REFUSALS = [
    pytest.param(Outside("/r/x"), "ProjectNotFoundError", NOT_ABOVE, id="outside every project"),
    pytest.param(Nowhere("nope"), "EntityNotFoundError", "no entity with id nope", id="no entity"),
    pytest.param(Alien("f1", "card", AWAY), "CardNotFoundError", _foreign("card", "f1"), id="another project's card"),
    pytest.param(Alien("i9", "issue", AWAY), "IssueNotFoundError", _foreign("issue", "i9"), id="another project's issue"),
]


def test_an_added_comment_is_one_line_of_the_comment_object_in_order(client):
    shown = client(board=_board(add_comment=lambda cmd: Commented(NOTE)))(["comment", "add", "X", "hi"]).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document), list(document["data"]), document) == (
        1, ["ok", "data"], KEYS, {"ok": True, "data": OBJECT})


def test_a_non_ascii_body_is_escaped_in_json_and_printed_as_it_is_in_pretty(client):
    board = _board(add_comment=lambda cmd: Commented(replace(NOTE, body="café ✓")))
    shown = client(board=board)(["comment", "add", "X", "hi"]).output
    pretty = client(board=board)(["comment", "add", "X", "hi", "--pretty"]).output
    assert ('"body": "caf\\u00e9 \\u2713"' in shown, "'body': 'café ✓'" in pretty) == (True, True)


@pytest.mark.parametrize("result, type, message", ADD_REFUSALS)
def test_add(client, result, type, message):
    assert client(board=_board(add_comment=lambda cmd: result))(["comment", "add", "X", "hi"]).output == _error(type, message)


@pytest.mark.parametrize("flag", FLAGS)
def test_pretty_add_is_the_python_text_of_the_comment(client, flag):
    shown = client(board=_board(add_comment=lambda cmd: Commented(NOTE)))(["comment", "add", "X", "hi", flag]).output
    assert shown == str(OBJECT) + "\n"


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, type, message", ADD_REFUSALS)
def test_a_pretty_refused_add_is_one_error_line(client, flag, result, type, message):
    shown = client(board=_board(add_comment=lambda cmd: result))(["comment", "add", "X", "hi", flag]).output
    assert shown == f"Error ({type}): {message}\n"


def test_a_thread_is_one_line_of_the_comment_objects_in_order(client):
    shown = client(board=_board(list_comments=lambda cmd: Thread((NOTE, SECOND))))(["comment", "list", "X"]).output
    assert (shown.count("\n"), json.loads(shown)) == (1, {"ok": True, "data": [OBJECT, SECOND_OBJECT]})


def test_an_empty_thread_is_an_empty_list(client):
    assert client(board=_board(list_comments=lambda cmd: Thread(())))(["comment", "list", "X"]).output == '{"ok": true, "data": []}\n'


@pytest.mark.parametrize("result, type, message", LIST_REFUSALS)
def test_list(client, result, type, message):
    assert client(board=_board(list_comments=lambda cmd: result))(["comment", "list", "X"]).output == _error(type, message)


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, shown", [
    pytest.param(Thread((NOTE, SECOND)), "claude · 2026-11-28 20:10\n  line one\n  line two\nme · 2026-11-29 08:00\n  hi",
                 id="author and minute, then each body line indented (brd test_pretty.py:44)"),
    pytest.param(Thread((replace(NOTE, body="a\n\nb"),)), "claude · 2026-11-28 20:10\n  a\n  \n  b",
                 id="a blank middle line prints two spaces"),
    pytest.param(Thread((replace(NOTE, body="hi\n"),)), "claude · 2026-11-28 20:10\n  hi",
                 id="a trailing newline prints no extra line"),
    pytest.param(Thread((replace(NOTE, body="café ✓"),)), "claude · 2026-11-28 20:10\n  café ✓", id="non-ascii printed as it is"),
    pytest.param(Thread(()), "", id="no comments, one empty line"),
])
def test_pretty_list_is_brds_comment_text(client, flag, result, shown):
    assert client(board=_board(list_comments=lambda cmd: result))(["comment", "list", "X", flag]).output == shown + "\n"


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, type, message", LIST_REFUSALS)
def test_a_pretty_refused_list_is_one_error_line(client, flag, result, type, message):
    shown = client(board=_board(list_comments=lambda cmd: result))(["comment", "list", "X", flag]).output
    assert shown == f"Error ({type}): {message}\n"


@pytest.mark.parametrize("args, input, sent", [
    pytest.param(["X", "hi"], None, lambda cwd: AddComment(cwd, "X", "hi", None), id="an id and a body, no author"),
    pytest.param(["X", "hi", "--author", "bot"], None, lambda cwd: AddComment(cwd, "X", "hi", "bot"), id="an author"),
    pytest.param(["X", "hi", "--author", ""], None, lambda cwd: AddComment(cwd, "X", "hi", ""),
                 id="an empty author is sent, the default is the service's"),
    pytest.param(["X", "-"], "long\ntext\n", lambda cwd: AddComment(cwd, "X", "long\ntext\n", None),
                 id="- reads stdin verbatim (brd test_cli_social.py:30)"),
    pytest.param(["X", "-"], "", lambda cwd: AddComment(cwd, "X", "", None), id="- with an empty stdin sends an empty body"),
    pytest.param(["X", " -"], "not read", lambda cwd: AddComment(cwd, "X", " -", None), id="a space before - is the text"),
    pytest.param(["X", "--", "--"], "not read", lambda cwd: AddComment(cwd, "X", "--", None),
                 id="-- after the end-of-options marker is the text"),
    pytest.param(["--human", "X", "hi"], None, lambda cwd: AddComment(cwd, "X", "hi", None), id="the flag sends the same command"),
])
def test_add_sends_the_resolved_working_directory_and_what_was_given(client, tmp_path: Path, monkeypatch, args, input, sent):
    monkeypatch.chdir(tmp_path)
    board = _board(add_comment=Mock(return_value=Commented(NOTE)))
    client(board=board)(["comment", "add", *args], input=input)
    assert board.add_comment.call_args.args == (sent(tmp_path.resolve()),)


def test_list_sends_the_resolved_working_directory_and_the_id(client, tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    board = _board(list_comments=Mock(return_value=Thread(())))
    client(board=board)(["comment", "list", "X", "--pretty"])
    assert board.list_comments.call_args.args == (ListComments(tmp_path.resolve(), "X"),)


@pytest.mark.parametrize("args", [
    pytest.param(["comment", "add"], id="add without an id"),
    pytest.param(["comment", "add", "X"], id="add without a body"),
    pytest.param(["comment", "list"], id="list without an id"),
])
def test_a_usage_error_does_not_ask_the_controller(client, args):
    board = _board()
    result = client(board=board)(args)
    assert ("Missing argument" in _plain(result.output), board.add_comment.called, board.list_comments.called) == (True, False, False)


def test_the_comment_group_help_names_itself_and_its_commands_in_order(client):
    shown = _plain(client()(["comment", "--help"]).output)
    bare = _plain(client()(["comment"]).output)
    assert ("Comment on cards and issues." in shown, "Comment on cards and issues." in bare,
            shown.index("Add a comment.") < shown.index("List comments, oldest first.")) == (True, True, True)


def test_add_help_explains_its_arguments_and_options(client):
    shown = _plain(client()(["comment", "add", "--help"]).output)
    texts = ("Add a comment.", "Card or issue id.", 'Comment text; "-" reads it from stdin.',
             "Author name (default: $UNLIT_AUTHOR, then $BRD_AUTHOR, then the OS user).", "Human-readable output.")
    flags = ("ENTITY_ID", "BODY", "--author", "--pretty", "--human")
    assert ([flag in shown for flag in flags], [text in shown for text in texts]) == ([True] * 5, [True] * 5)


def test_list_help_explains_its_argument(client):
    shown = _plain(client()(["comment", "list", "--help"]).output)
    assert ("List comments, oldest first." in shown, "Card or issue id." in shown, "--human" in shown) == (True, True, True)


DELETE_REFUSALS = [
    pytest.param(Outside("/r/x"), "ProjectNotFoundError", NOT_ABOVE, id="outside every project"),
    pytest.param(Unheard("nope"), "CommentNotFoundError", "no comment with id nope", id="no comment (brd comments.py:70)"),
    pytest.param(Overseas("k9", AWAY), "CommentNotFoundError", _foreign("comment", "k9"),
                 id="a comment of another project (brd test_project_scope.py:920)"),
]


def test_a_deleted_comment_is_one_line_of_the_comment_object_in_order(client):
    shown = client(board=_board(delete_comment=lambda cmd: Erased(NOTE)))(["comment", "delete", "K"]).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document["data"]), document) == (1, KEYS, {"ok": True, "data": OBJECT})


@pytest.mark.parametrize("result, type, message", DELETE_REFUSALS)
def test_delete(client, result, type, message):
    assert client(board=_board(delete_comment=lambda cmd: result))(["comment", "delete", "K"]).output == _error(type, message)


@pytest.mark.parametrize("flag", FLAGS)
def test_pretty_delete_is_the_python_text_of_the_comment(client, flag):
    shown = client(board=_board(delete_comment=lambda cmd: Erased(NOTE)))(["comment", "delete", "K", flag]).output
    assert shown == str(OBJECT) + "\n"


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, type, message", DELETE_REFUSALS)
def test_a_pretty_refused_delete_is_one_error_line(client, flag, result, type, message):
    shown = client(board=_board(delete_comment=lambda cmd: result))(["comment", "delete", "K", flag]).output
    assert shown == f"Error ({type}): {message}\n"


def test_delete_sends_the_resolved_working_directory_and_the_id(client, tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    board = _board(delete_comment=Mock(return_value=Erased(NOTE)))
    client(board=board)(["comment", "delete", "K"])
    assert board.delete_comment.call_args.args == (DeleteComment(tmp_path.resolve(), "K"),)


def test_delete_without_an_id_does_not_ask_the_controller(client):
    board = _board()
    result = client(board=board)(["comment", "delete"])
    assert ("Missing argument" in _plain(result.output), board.delete_comment.called) == (True, False)


def test_the_comment_group_lists_add_list_and_delete_in_order(client):
    shown = _plain(client()(["comment", "--help"]).output)
    assert shown.index("Add a comment.") < shown.index("List comments, oldest first.") < shown.index("Delete a comment.")


def test_delete_help_explains_its_argument(client):
    shown = _plain(client()(["comment", "delete", "--help"]).output)
    assert ("Delete a comment." in shown, "Comment id." in shown, "COMMENT_ID" in shown, "--pretty" in shown) == (True, True, True, True)


@pytest.mark.parametrize("flag", FLAGS)
def test_pretty_list_prints_the_rendered_bodies_paired_by_position(client, flag):
    thread = Thread((NOTE, SECOND), ("line [[one]]\nline two", "hi [[there]] (unresolved)"))
    shown = client(board=_board(list_comments=lambda cmd: thread))(["comment", "list", "X", flag]).output
    assert shown == "claude · 2026-11-28 20:10\n  line [[one]]\n  line two\nme · 2026-11-29 08:00\n  hi [[there]] (unresolved)\n"


def test_a_listed_thread_keeps_the_stored_bodies_in_json(client):
    thread = Thread((NOTE,), ("rendered",))
    assert json.loads(client(board=_board(list_comments=lambda cmd: thread))(["comment", "list", "X"]).output)["data"] == [OBJECT]
