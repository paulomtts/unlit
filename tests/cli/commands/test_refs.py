import json
import re
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.contract import (
    AddRef,
    Alien,
    Nowhere,
    Outside,
    Owner,
    Reference,
    Referenced,
    Reflexive,
    RemoveRef,
    Unreferenced,
)

AWAY = Owner(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away")
SRC = "c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1"
DST = "c2c2c2c2-c2c2-4c2c-8c2c-c2c2c2c2c2c2"
GHOST = "6a6a6a6a-6a6a-4a6a-8a6a-6a6a6a6a6a6a"
TO_DST = Reference(DST, "card", "B", "explicit")
LOST = Reference(GHOST, None, None, "link")
ENTRIES = [{"id": DST, "kind": "card", "title": "B", "origin": "explicit"}, {"id": GHOST, "kind": None, "title": None, "origin": "link"}]
NOT_ABOVE = "no registered project at or above /r/x; run `unlit init` there"
SELF = f"{SRC} can't reference itself"
FLAGS = ["--pretty", "--human"]
VERBS = [pytest.param("add", "add_ref", id="add"), pytest.param("remove", "remove_ref", id="remove")]


def _foreign(kind: str, item_id: str) -> str:
    return f"no {kind} with id {item_id} in this project; it belongs to project away ({AWAY.id})"


def _error(type: str, message: str) -> str:
    return json.dumps({"ok": False, "error": {"type": type, "message": message}}) + "\n"


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


def _board(**answers) -> Mock:
    return Mock(spec=BoardController, **answers)


REFUSALS = [
    pytest.param(Outside("/r/x"), "ProjectNotFoundError", NOT_ABOVE, id="outside every project"),
    pytest.param(Nowhere("nope"), "EntityNotFoundError", "no entity with id nope", id="no entity (brd entities.py:34)"),
    pytest.param(Alien("f1", "card", AWAY), "CardNotFoundError", _foreign("card", "f1"),
                 id="another project's card (brd test_cli.py:1241)"),
    pytest.param(Alien("i9", "issue", AWAY), "IssueNotFoundError", _foreign("issue", "i9"), id="another project's issue"),
    pytest.param(Alien("d9", "document", AWAY), "DocumentNotFoundError", _foreign("document", "d9"), id="another project's document"),
]


@pytest.mark.parametrize("args, answers", [
    pytest.param(["ref", "add", SRC, DST], {"add_ref": lambda cmd: Referenced(SRC, (TO_DST, LOST))}, id="add"),
    pytest.param(["ref", "remove", SRC, DST], {"remove_ref": lambda cmd: Unreferenced(SRC, (TO_DST, LOST))}, id="remove"),
])
def test_an_answer_is_one_line_of_the_source_id_and_its_outgoing_references(client, args, answers):
    shown = client(board=_board(**answers))(args).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document["data"]), [list(entry) for entry in document["data"]["refs"]], document) == (
        1, ["id", "refs"], [["id", "kind", "title", "origin"]] * 2, {"ok": True, "data": {"id": SRC, "refs": ENTRIES}})


def test_a_null_entry_is_json_null(client):
    shown = client(board=_board(add_ref=lambda cmd: Referenced(SRC, (LOST,))))(["ref", "add", SRC, GHOST]).output
    assert '"kind": null, "title": null' in shown


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("args, answers, shown", [
    pytest.param(["ref", "add", SRC, DST], {"add_ref": lambda cmd: Referenced(SRC, (TO_DST,))},
                 f"{{'id': '{SRC}', 'refs': [{{'id': '{DST}', 'kind': 'card', 'title': 'B', 'origin': 'explicit'}}]}}",
                 id="add, the python text of the data"),
    pytest.param(["ref", "add", SRC, GHOST], {"add_ref": lambda cmd: Referenced(SRC, (LOST,))},
                 f"{{'id': '{SRC}', 'refs': [{{'id': '{GHOST}', 'kind': None, 'title': None, 'origin': 'link'}}]}}",
                 id="a null entry, None"),
    pytest.param(["ref", "remove", SRC, DST], {"remove_ref": lambda cmd: Unreferenced(SRC, ())}, f"{{'id': '{SRC}', 'refs': []}}",
                 id="remove, none left"),
])
def test_a_pretty_answer_is_the_python_text_of_the_data(client, flag, args, answers, shown):
    assert client(board=_board(**answers))([*args, flag]).output == shown + "\n"


@pytest.mark.parametrize("verb, method", VERBS)
@pytest.mark.parametrize("result, type, message", REFUSALS)
def test_a_refused_change(client, verb, method, result, type, message):
    assert client(board=_board(**{method: lambda cmd: result}))(["ref", verb, "X", "Y"]).output == _error(type, message)


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("verb, method", VERBS)
@pytest.mark.parametrize("result, type, message", REFUSALS)
def test_a_pretty_refused_change_is_one_error_line(client, flag, verb, method, result, type, message):
    shown = client(board=_board(**{method: lambda cmd: result}))(["ref", verb, "X", "Y", flag]).output
    assert shown == f"Error ({type}): {message}\n"


@pytest.mark.parametrize("args, shown", [
    pytest.param(["ref", "add", SRC, SRC], _error("SelfReferenceError", SELF), id="json (brd refs.py:112)"),
    pytest.param(["ref", "add", SRC, SRC, "--pretty"], f"Error (SelfReferenceError): {SELF}\n", id="pretty"),
    pytest.param(["ref", "add", SRC, SRC, "--human"], f"Error (SelfReferenceError): {SELF}\n", id="human"),
])
def test_a_self_reference_is_refused_with_brds_message(client, args, shown):
    assert client(board=_board(add_ref=lambda cmd: Reflexive(SRC)))(args).output == shown


@pytest.mark.parametrize("args, method, answer, sent", [
    pytest.param(["add", "A", "B"], "add_ref", Referenced("A", ()), lambda cwd: AddRef(cwd, "A", "B"), id="add"),
    pytest.param(["add", "A", "B", "--pretty"], "add_ref", Referenced("A", ()), lambda cwd: AddRef(cwd, "A", "B"),
                 id="the flag sends the same command"),
    pytest.param(["add", "A", "A"], "add_ref", Reflexive("A"), lambda cwd: AddRef(cwd, "A", "A"),
                 id="the same id twice is sent, the check is the service's"),
    pytest.param(["remove", "A", "B"], "remove_ref", Unreferenced("A", ()), lambda cwd: RemoveRef(cwd, "A", "B"), id="remove"),
])
def test_a_ref_command_sends_the_resolved_working_directory_and_both_ids(client, tmp_path: Path, monkeypatch, args, method, answer,
                                                                         sent):
    monkeypatch.chdir(tmp_path)
    board = _board(**{method: Mock(return_value=answer)})
    client(board=board)(["ref", *args])
    assert getattr(board, method).call_args.args == (sent(tmp_path.resolve()),)


@pytest.mark.parametrize("args", [
    pytest.param(["ref", "add"], id="add without ids"),
    pytest.param(["ref", "add", "A"], id="add without a target"),
    pytest.param(["ref", "remove", "A"], id="remove without a target"),
])
def test_a_missing_id_is_a_usage_error_that_does_not_ask_the_controller(client, args):
    board = _board()
    result = client(board=board)(args)
    assert (result.exit_code, "Missing argument" in _plain(result.output), board.add_ref.called, board.remove_ref.called) == (
        2, True, False, False)


def test_the_ref_group_help_names_itself_and_its_commands_in_order(client):
    shown = _plain(client()(["ref", "--help"]).output)
    bare = _plain(client()(["ref"]).output)
    order = [shown.index(text) for text in ("Add an explicit reference.", "Remove an explicit reference")]
    named = "Explicit references between entities."
    assert (named in shown, named in bare, order == sorted(order)) == (True, True, True)


@pytest.mark.parametrize("verb, texts", [
    pytest.param("add", ("Add an explicit reference.", "SRC_ID", "Referencing entity id.", "DST_ID", "Referenced entity id.",
                         "--pretty", "--human", "Human-readable output."), id="add"),
    pytest.param("remove", ("Remove an explicit reference ([] are managed by editing text).", "SRC_ID", "Referencing entity id.",
                            "DST_ID", "Referenced entity id.", "--pretty", "--human"),
                 id="remove, its [[links]] rendered [] as rich markup renders --body's"),
])
def test_each_ref_command_help_explains_its_arguments(client, verb, texts):
    shown = _plain(client()(["ref", verb, "--help"]).output)
    assert [text in shown for text in texts] == [True] * len(texts)
