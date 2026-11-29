import json
import re
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.contract import (
    AddTags,
    Alien,
    Labels,
    ListTags,
    Malformed,
    Nowhere,
    Outside,
    Owner,
    RemoveTags,
    TagCount,
    Tagged,
    Tally,
    Untaggable,
    Untagged,
)

AWAY = Owner(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away")
DOC_ID = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"
CARD_ID = "c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1"
NOT_ABOVE = "no registered project at or above /r/x; run `unlit init` there"
INVALID = "invalid tag 'bad tag': use lowercase letters, digits, '-', '_' and '/'"
FLAGS = ["--pretty", "--human"]


def _foreign(kind: str, item_id: str) -> str:
    return f"no {kind} with id {item_id} in this project; it belongs to project away ({AWAY.id})"


def _error(type: str, message: str) -> str:
    return json.dumps({"ok": False, "error": {"type": type, "message": message}}) + "\n"


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


def _board(**answers) -> Mock:
    return Mock(spec=BoardController, **answers)


FOUND_REFUSALS = [
    pytest.param(Outside("/r/x"), "ProjectNotFoundError", NOT_ABOVE, id="outside every project"),
    pytest.param(Nowhere("nope"), "EntityNotFoundError", "no entity with id nope", id="no entity (brd entities.py:34)"),
    pytest.param(Alien("f1", "card", AWAY), "CardNotFoundError", _foreign("card", "f1"),
                 id="another project's card (brd test_project_scope.py:600)"),
    pytest.param(Alien("i9", "issue", AWAY), "IssueNotFoundError", _foreign("issue", "i9"), id="another project's issue"),
    pytest.param(Alien("d9", "document", AWAY), "DocumentNotFoundError", _foreign("document", "d9"),
                 id="another project's document (brd test_project_scope.py:584)"),
]
CHANGE_REFUSALS = [
    *FOUND_REFUSALS,
    pytest.param(Untaggable("card"), "NotTaggableError", "cards can't be tagged", id="a card (brd test_cli_social.py:44)"),
    pytest.param(Untaggable("issue"), "NotTaggableError", "issues can't be tagged", id="an issue"),
    pytest.param(Malformed("bad tag"), "InvalidTagError", INVALID, id="an invalid tag by repr (brd tags.py:13)"),
    pytest.param(Malformed("émoji"), "InvalidTagError", "invalid tag 'émoji': use lowercase letters, digits, '-', '_' and '/'",
                 id="a non-ascii tag by repr, unescaped in the message"),
]
VERBS = [pytest.param("add", "add_tags", id="add"), pytest.param("remove", "remove_tags", id="remove")]


@pytest.mark.parametrize("args, answers", [
    pytest.param(["tag", "add", DOC_ID, "a"], {"add_tags": lambda cmd: Tagged(DOC_ID, ("a", "b"))}, id="add"),
    pytest.param(["tag", "remove", DOC_ID, "c"], {"remove_tags": lambda cmd: Untagged(DOC_ID, ("a", "b"))}, id="remove"),
    pytest.param(["tag", "list", DOC_ID], {"list_tags": lambda cmd: Labels(DOC_ID, ("a", "b"))}, id="list one"),
])
def test_an_entitys_tags_are_one_line_of_its_id_and_its_tags(client, args, answers):
    shown = client(board=_board(**answers))(args).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document["data"]), document) == (
        1, ["id", "tags"], {"ok": True, "data": {"id": DOC_ID, "tags": ["a", "b"]}})


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("args, answers, shown", [
    pytest.param(["tag", "add", DOC_ID, "a"], {"add_tags": lambda cmd: Tagged(DOC_ID, ("a", "b"))},
                 f"{{'id': '{DOC_ID}', 'tags': ['a', 'b']}}", id="add (brd test_pretty.py:25)"),
    pytest.param(["tag", "remove", DOC_ID, "a"], {"remove_tags": lambda cmd: Untagged(DOC_ID, ())},
                 f"{{'id': '{DOC_ID}', 'tags': []}}", id="remove, none left"),
    pytest.param(["tag", "list", CARD_ID], {"list_tags": lambda cmd: Labels(CARD_ID, ())}, f"{{'id': '{CARD_ID}', 'tags': []}}",
                 id="list one, an own card"),
    pytest.param(["tag", "list"], {"list_tags": lambda cmd: Tally((TagCount("x", 2), TagCount("y", 1)))},
                 "[{'tag': 'x', 'count': 2}, {'tag': 'y', 'count': 1}]", id="list all"),
    pytest.param(["tag", "list"], {"list_tags": lambda cmd: Tally(())}, "", id="list all, none, one empty line"),
])
def test_pretty_tags_are_the_python_text_of_the_data(client, flag, args, answers, shown):
    assert client(board=_board(**answers))([*args, flag]).output == shown + "\n"


@pytest.mark.parametrize("result, data", [
    pytest.param(Tally((TagCount("x", 2), TagCount("y", 1))), [{"tag": "x", "count": 2}, {"tag": "y", "count": 1}],
                 id="each tag and its count, in order (brd test_tags.py:42)"),
    pytest.param(Tally(()), [], id="no tags, an empty list (brd test_cli_social.py:46)"),
])
def test_every_tag_is_one_line_of_tag_and_count_objects(client, result, data):
    shown = client(board=_board(list_tags=lambda cmd: result))(["tag", "list"]).output
    document = json.loads(shown)
    assert (shown.count("\n"), document, [list(item) for item in document["data"]]) == (
        1, {"ok": True, "data": data}, [["tag", "count"]] * len(data))


@pytest.mark.parametrize("verb, method", VERBS)
@pytest.mark.parametrize("result, type, message", CHANGE_REFUSALS)
def test_a_refused_change(client, verb, method, result, type, message):
    shown = client(board=_board(**{method: lambda cmd: result}))(["tag", verb, "X", "t"]).output
    assert shown == _error(type, message)


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("verb, method", VERBS)
@pytest.mark.parametrize("result, type, message", CHANGE_REFUSALS)
def test_a_pretty_refused_change_is_one_error_line(client, flag, verb, method, result, type, message):
    shown = client(board=_board(**{method: lambda cmd: result}))(["tag", verb, "X", "t", flag]).output
    assert shown == f"Error ({type}): {message}\n"


@pytest.mark.parametrize("args", [pytest.param(["tag", "list"], id="no id"), pytest.param(["tag", "list", "X"], id="an id")])
@pytest.mark.parametrize("result, type, message", FOUND_REFUSALS)
def test_a_refused_list(client, args, result, type, message):
    assert client(board=_board(list_tags=lambda cmd: result))(args).output == _error(type, message)


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, type, message", FOUND_REFUSALS)
def test_a_pretty_refused_list_is_one_error_line(client, flag, result, type, message):
    shown = client(board=_board(list_tags=lambda cmd: result))(["tag", "list", "X", flag]).output
    assert shown == f"Error ({type}): {message}\n"


@pytest.mark.parametrize("args, method, answer, sent", [
    pytest.param(["add", "D", "a", "b"], "add_tags", Tagged("D", ()), lambda cwd: AddTags(cwd, "D", ("a", "b")), id="add"),
    pytest.param(["add", "D", "#A", "--pretty"], "add_tags", Tagged("D", ()), lambda cwd: AddTags(cwd, "D", ("#A",)),
                 id="a tag sent as typed, the flag after it"),
    pytest.param(["remove", "D", "a"], "remove_tags", Untagged("D", ()), lambda cwd: RemoveTags(cwd, "D", ("a",)), id="remove"),
    pytest.param(["list"], "list_tags", Tally(()), lambda cwd: ListTags(cwd, None), id="list, no id"),
    pytest.param(["list", "D"], "list_tags", Labels("D", ()), lambda cwd: ListTags(cwd, "D"), id="list, an id"),
])
def test_a_tag_command_sends_the_resolved_working_directory_and_what_was_given(client, tmp_path: Path, monkeypatch, args, method,
                                                                                answer, sent):
    monkeypatch.chdir(tmp_path)
    board = _board(**{method: Mock(return_value=answer)})
    client(board=board)(["tag", *args])
    assert getattr(board, method).call_args.args == (sent(tmp_path.resolve()),)


@pytest.mark.parametrize("args", [
    pytest.param(["tag", "add"], id="add without an id"),
    pytest.param(["tag", "add", "D"], id="add without a tag"),
    pytest.param(["tag", "remove"], id="remove without an id"),
    pytest.param(["tag", "remove", "D"], id="remove without a tag"),
])
def test_a_missing_argument_is_a_usage_error_that_does_not_ask_the_controller(client, args):
    board = _board()
    result = client(board=board)(args)
    assert (result.exit_code, "Missing argument" in _plain(result.output), board.add_tags.called, board.remove_tags.called) == (
        2, True, False, False)


def test_the_tag_group_help_names_itself_and_its_commands_in_order(client):
    shown = _plain(client()(["tag", "--help"]).output)
    bare = _plain(client()(["tag"]).output)
    order = [shown.index(text) for text in ("Add tags.", "Remove tags.", "List one entity's tags")]
    assert ("Tag documents." in shown, "Tag documents." in bare, order == sorted(order)) == (True, True, True)


@pytest.mark.parametrize("verb, texts", [
    pytest.param("add", ("Add tags.", "ENTITY_ID", "Document id.", "TAG...", "Tags to add.", "--pretty", "--human",
                         "Human-readable output."), id="add"),
    pytest.param("remove", ("Remove tags.", "ENTITY_ID", "Document id.", "TAG...", "Tags to remove.", "--pretty", "--human"),
                 id="remove"),
    pytest.param("list", ("List one entity's tags, or every tag in the project with counts.", "ENTITY_ID", "Only this entity's tags.",
                          "--pretty", "--human"), id="list"),
])
def test_each_tag_command_help_explains_its_arguments(client, verb, texts):
    shown = _plain(client()(["tag", verb, "--help"]).output)
    assert [text in shown for text in texts] == [True] * len(texts)
