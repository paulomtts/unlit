import json
import re
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.contract import (
    Blocker,
    Card,
    CardTree,
    Comment,
    Document,
    DocumentDetail,
    EntityTag,
    Escaped,
    ExportBoard,
    Exported,
    Issue,
    Outside,
    Owner,
    ProjectRecord,
    ProjectSnapshot,
    StoredRef,
)

HOME = Owner(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home")
STAMP = "2026-01-02T03:04:05.000006+00:00"
CARD_ID = "c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1"
CHILD_ID = "c2c2c2c2-c2c2-4c2c-8c2c-c2c2c2c2c2c2"
ISSUE_ID = "91919191-9191-4919-8919-919191919191"
DOC_ID = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"
COMMENT_ID = "e7e7e7e7-e7e7-4e7e-8e7e-e7e7e7e7e7e7"
GHOST = "6a6a6a6a-6a6a-4a6a-8a6a-6a6a6a6a6a6a"
NOT_ABOVE = "no registered project at or above /r/x; run `unlit init` there"
ESCAPED = "../outside.md is outside the project root /r/home"
FLAGS = ["--pretty", "--human"]
RECORD = ProjectRecord(id=HOME.id, name="home", root_path="/r/home", created_at=STAMP)
CARD = Card(id=CARD_ID, title="Card", description="see [[notes]]", status="todo", parent_id=None, created_at=STAMP,
            updated_at=STAMP)
CHILD = Card(id=CHILD_ID, title="Child", description=None, status="todo", parent_id=CARD_ID, created_at=STAMP, updated_at=STAMP)
GONE = Blocker(id=GHOST, kind=None, project=None, title=None, status="not-found", released=False)
HELD = Blocker(id=ISSUE_ID, kind="issue", project=HOME, title="Bug", status="open", released=False)
ISSUE = Issue(id=ISSUE_ID, title="Bug", body=None, status="open", close_reason=None, created_at=STAMP, updated_at=STAMP)
DOCUMENT = Document(id=DOC_ID, title="notes", source_path="docs/notes.md", stem="notes", content_hash="ab12", created_at=STAMP,
                    updated_at=STAMP)
NOTE = Comment(id=COMMENT_ID, entity_id=CARD_ID, author="claude", body="a note", created_at=STAMP)
FULL = ProjectSnapshot(
    project=RECORD,
    cards=(CardTree(CARD, "todo", (), (CardTree(CHILD, "blocked", (GONE, HELD), ()),)),),
    issues=(ISSUE,),
    documents=(DocumentDetail(DOCUMENT, "ok", "# Notes\n", HOME, tags=("design",)),),
    comments=(NOTE,),
    tags=(EntityTag(DOC_ID, "design"),),
    refs=(StoredRef(ISSUE_ID, DOC_ID, "explicit"),),
)
FULL_DATA = {"brd_export": 2, "projects": [{
    "project": {"id": HOME.id, "name": "home", "root_path": "/r/home", "created_at": STAMP},
    "cards": [{"id": CARD_ID, "title": "Card", "description": "see [[notes]]", "status": "todo", "blocked_by": [],
               "created_at": STAMP, "updated_at": STAMP,
               "children": [{"id": CHILD_ID, "title": "Child", "description": None, "status": "blocked", "blocked_by": [GHOST, ISSUE_ID],
                             "created_at": STAMP, "updated_at": STAMP, "children": []}]}],
    "issues": [{"id": ISSUE_ID, "title": "Bug", "body": None, "status": "open", "close_reason": None, "created_at": STAMP,
                "updated_at": STAMP}],
    "documents": [{"id": DOC_ID, "title": "notes", "source_path": "docs/notes.md", "content": "# Notes\n", "content_hash": "ab12",
                   "created_at": STAMP, "updated_at": STAMP}],
    "comments": [{"id": COMMENT_ID, "entity_id": CARD_ID, "author": "claude", "body": "a note", "created_at": STAMP}],
    "tags": [{"entity_id": DOC_ID, "tag": "design"}],
    "refs": [{"src_id": ISSUE_ID, "dst_id": DOC_ID, "origin": "explicit"}],
}]}
EMPTY_DATA = {"brd_export": 2, "projects": []}
ACCENTED = ProjectSnapshot(RECORD, (CardTree(Card(CARD_ID, "café", None, "todo", None, STAMP, STAMP), "todo", (), ()),), (), (), (),
                           (), ())
EXPORTS = [
    pytest.param(Exported((FULL,)), FULL_DATA, id="one full entry, a nested child, no blockers key (brd test_snapshot.py:62,309)"),
    pytest.param(Exported(()), EMPTY_DATA, id="no projects (brd test_snapshot.py:366)"),
]
REFUSALS = [
    pytest.param(Outside("/r/x"), "ProjectNotFoundError", NOT_ABOVE, id="outside every project (brd test_snapshot.py:363)"),
    pytest.param(Escaped("../outside.md", "/r/home"), "PathOutsideProjectError", ESCAPED,
                 id="a stored path escaping the root (brd documents.py:175)"),
]


def _board(**answers) -> Mock:
    return Mock(spec=BoardController, **answers)


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


def _error(type: str, message: str) -> str:
    return json.dumps({"ok": False, "error": {"type": type, "message": message}}) + "\n"


@pytest.mark.parametrize("result, data", EXPORTS)
def test_an_export_is_one_line_of_the_envelope_with_every_key_in_brds_order(client, result, data):
    shown = client(board=_board(export=lambda cmd: result))(["export"]).output
    assert shown == json.dumps({"ok": True, "data": data}) + "\n"


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, data", EXPORTS)
def test_a_pretty_export_is_the_snapshot_indented_with_no_envelope(client, flag, result, data):
    shown = client(board=_board(export=lambda cmd: result))(["export", flag]).output
    assert shown == json.dumps(data, indent=2) + "\n"


@pytest.mark.parametrize("flag", FLAGS)
def test_a_pretty_export_of_no_projects_is_the_indented_object(client, flag):
    shown = client(board=_board(export=lambda cmd: Exported(())))(["export", "--all", flag]).output
    assert shown == '{\n  "brd_export": 2,\n  "projects": []\n}\n'


@pytest.mark.parametrize("args", [pytest.param(["export"], id="json"), pytest.param(["export", "--pretty"], id="pretty")])
def test_non_ascii_text_is_printed_escaped(client, args):
    shown = client(board=_board(export=lambda cmd: Exported((ACCENTED,))))(args).output
    assert ("caf\\u00e9" in shown, "é" in shown) == (True, False)


@pytest.mark.parametrize("result, type, message", REFUSALS)
def test_a_refused_export(client, result, type, message):
    assert client(board=_board(export=lambda cmd: result))(["export"]).output == _error(type, message)


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, type, message", REFUSALS)
def test_a_pretty_refused_export_is_one_error_line(client, flag, result, type, message):
    assert client(board=_board(export=lambda cmd: result))(["export", flag]).output == f"Error ({type}): {message}\n"


@pytest.mark.parametrize("args, sent", [
    pytest.param(["export"], lambda cwd: ExportBoard(cwd, False), id="the current project"),
    pytest.param(["export", "--all"], lambda cwd: ExportBoard(cwd, True), id="every project"),
    pytest.param(["export", "--all", "--human"], lambda cwd: ExportBoard(cwd, True), id="every project, pretty"),
])
def test_export_sends_the_resolved_working_directory_and_whether_all(client, tmp_path: Path, monkeypatch, args, sent):
    monkeypatch.chdir(tmp_path)
    board = _board(export=Mock(return_value=Exported(())))
    client(board=board)(args)
    assert board.export.call_args.args == (sent(tmp_path.resolve()),)


@pytest.mark.parametrize("args", [pytest.param(["export", "extra"], id="a positional argument"),
                                  pytest.param(["export", "--bogus"], id="an unknown option")])
def test_a_usage_error_does_not_ask_the_controller(client, args):
    board = _board()
    result = client(board=board)(args)
    assert (result.exit_code, '"ok"' in result.output, board.export.called) == (2, False, False)


def test_export_help_explains_the_command_and_its_options(client):
    shown = _plain(client()(["export", "--help"]).output)
    texts = ("Print a JSON snapshot: a list of project entries, each with its cards, issues, documents, comments, tags and refs. "
             "Only the current project unless --all.", "--all",
             "Export every registered project, not just the current one; works from any directory.", "--pretty", "--human",
             "Human-readable output.")
    assert [text in shown for text in texts] == [True] * len(texts)
