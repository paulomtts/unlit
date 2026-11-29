import json
import re
from dataclasses import asdict
from pathlib import Path
from unittest.mock import Mock, call

import pytest

from unlit.cli.commands import snapshot as snapshot_commands
from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.contract import (
    Blocker,
    Card,
    CardTree,
    Comment,
    Corrupt,
    Document,
    DocumentDetail,
    EntityTag,
    Escaped,
    ExportBoard,
    Exported,
    Held,
    ImportBoard,
    Imported,
    ImportedProject,
    ImportReport,
    Inconsistent,
    Issue,
    Occupied,
    Outside,
    Owned,
    Owner,
    ProjectRecord,
    ProjectSnapshot,
    Removed,
    Repeated,
    Replacement,
    Rootless,
    StoredRef,
    Unreadable,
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


AWAY = Owner(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away")
CAFE = ProjectRecord(id=HOME.id, name="café", root_path="/r/café", created_at=STAMP)
AWAY_RECORD = ProjectRecord(id=AWAY.id, name="away", root_path="/r/away", created_at=STAMP)
ONE = Replacement(RECORD, Removed(2, 1, 0, 3), Removed(1, 0, 1, 0))
TWO = Replacement(AWAY_RECORD, Removed(0, 0, 1, 0), Removed(0, 2, 0, 0))
ONE_LINE = ("unlit: replacing home (/r/home): -2 cards, -1 issues, -0 documents, -3 comments / +1 cards, +0 issues, +1 documents, "
            "+0 comments")
TWO_LINE = ("unlit: replacing away (/r/away): -0 cards, -0 issues, -1 documents, -0 comments / +0 cards, +2 issues, +0 documents, "
            "+0 comments")
REPLACED = ImportReport(2, 1, 0, 1, 0, (ImportedProject(RECORD, False, 2, 1, 0, 1, 0, Removed(2, 1, 0, 3)),), 0)
REPLACED_TEXT = "home (/r/home): +1 cards, +0 issues, +1 documents, +0 comments [replaced]\nnot-found edge targets: 0\n"
REPLACED_ENVELOPE = json.loads(json.dumps({"ok": True, "data": asdict(REPLACED)}))
CANCELLED = _error("Aborted", "Import cancelled; nothing was written.")
REPORT = ImportReport(4, 2, 1, 1, 1, (ImportedProject(RECORD, False, 4, 2, 1, 1, 1, Removed(0, 0, 0, 0)),), 3)
REGISTERED = ImportReport(1, 1, 0, 0, 0, (ImportedProject(CAFE, True, 1, 1, 0, 0, 0, Removed(0, 0, 0, 0)),), 0)
REPORT_LINE = ('{"ok": true, "data": {"imported": 4, "cards": 2, "issues": 1, "documents": 1, "comments": 1, "projects": [{"project": '
               '{"id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "name": "home", "root_path": "/r/home", "created_at": '
               '"2026-01-02T03:04:05.000006+00:00"}, "registered": false, "imported": 4, "cards": 2, "issues": 1, "documents": 1, '
               '"comments": 1, "removed": {"cards": 0, "issues": 0, "documents": 0, "comments": 0}}], "not_found_edges": 3}}\n')
NOT_EMPTY = (f"target project already has entities: home ({HOME.id}) has 2 cards, 1 issues and 0 documents; "
             "pass --yes to replace their contents")
NOT_EMPTY_TWO = (f"target project already has entities: home ({HOME.id}) has 2 cards, 1 issues and 0 documents; away ({AWAY.id}) "
                 "has 0 cards, 0 issues and 1 documents; pass --yes to replace their contents")
SOURCE_ID = "5e5e5e5e-5e5e-45e5-85e5-5e5e5e5e5e5e"
SQUATTING = ProjectRecord(id=SOURCE_ID, name="source", root_path="/r/home", created_at=STAMP)
GONE_SOURCE = ProjectRecord(id=SOURCE_ID, name="source", root_path="/gone/source", created_at=STAMP)
GONE_OTHER = ProjectRecord(id="5f5f5f5f-5f5f-45f5-85f5-5f5f5f5f5f5f", name="other", root_path="relative/dir", created_at=STAMP)
HELD_ROOT = (f"/r/home is already the root of project home ({HOME.id}), not of the snapshot's source ({SOURCE_ID}); "
             "import that entry alone from its directory")
MISSING = "[Errno 2] No such file or directory: 's.json'"
IMPORT_REFUSALS = [
    pytest.param(Unreadable("s.json", MISSING), "ImportReadError", f"could not read a JSON snapshot from s.json: {MISSING}",
                 id="an unreadable file, named as typed (brd test_cli.py:724)"),
    pytest.param(Corrupt("snapshot contains duplicate ids"), "ImportFormatError", "snapshot contains duplicate ids",
                 id="a corrupt snapshot shows its detail (brd test_snapshot.py:148)"),
    pytest.param(Inconsistent("FOREIGN KEY constraint failed"), "ImportFormatError",
                 "snapshot is internally inconsistent: FOREIGN KEY constraint failed",
                 id="an inconsistent snapshot (brd test_snapshot.py:158)"),
    pytest.param(Owned(CARD_ID, AWAY), "EntityAlreadyExistsError", f"entity {CARD_ID} already exists in project away ({AWAY.id})",
                 id="an entity id another project owns (brd test_snapshot.py:610)"),
    pytest.param(Repeated(COMMENT_ID, AWAY), "EntityAlreadyExistsError",
                 f"comment {COMMENT_ID} already exists in project away ({AWAY.id})", id="a comment id stored in another project"),
    pytest.param(Repeated(COMMENT_ID, None), "EntityAlreadyExistsError", f"comment {COMMENT_ID} already exists",
                 id="a comment id stored on an entity no project owns"),
    pytest.param(Occupied((ONE,)), "ProjectNotEmptyError", NOT_EMPTY, id="a current project that is not empty (brd test_snapshot.py:116)"),
    pytest.param(Occupied((ONE, TWO)), "ProjectNotEmptyError", NOT_EMPTY_TWO, id="two projects that are not empty, joined in file order"),
    pytest.param(Held(SQUATTING, RECORD), "ProjectAlreadyExistsError", HELD_ROOT,
                 id="a recorded root another project holds (brd test_snapshot.py:793)"),
    pytest.param(Rootless((GONE_SOURCE,)), "ProjectRootNotFoundError",
                 "no directory at the recorded root of source (/gone/source); create those directories, or import each entry alone from "
                 "its directory", id="one recorded root with no folder (brd test_snapshot.py:743)"),
    pytest.param(Rootless((GONE_SOURCE, GONE_OTHER)), "ProjectRootNotFoundError",
                 "no directory at the recorded root of source (/gone/source), other (relative/dir); create those directories, or import "
                 "each entry alone from its directory", id="two, joined in file order"),
]


def test_an_import_is_one_line_of_the_envelope_with_every_key_in_brds_order(client):
    assert client(board=_board(load=lambda cmd: Imported(REPORT)))(["import", "s.json"]).output == REPORT_LINE


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("report, shown", [
    pytest.param(REPORT, "home (/r/home): +2 cards, +1 issues, +1 documents, +1 comments\nnot-found edge targets: 3\n",
                 id="into the current project"),
    pytest.param(REGISTERED, "café (/r/café): +1 cards, +0 issues, +0 documents, +0 comments [registered]\nnot-found edge targets: 0\n",
                 id="registered, a non-ASCII name printed as it is (brd test_snapshot.py:634)"),
    pytest.param(REPLACED, REPLACED_TEXT, id="a replaced project ends [replaced] (brd cli/snapshot.py:51)"),
    pytest.param(ImportReport(0, 0, 0, 0, 0, (ImportedProject(CAFE, True, 0, 0, 0, 0, 0, Removed(1, 0, 0, 0)),), 0),
                 "café (/r/café): +0 cards, +0 issues, +0 documents, +0 comments [registered]\nnot-found edge targets: 0\n",
                 id="[registered] wins over a non-zero removed (brd cli/snapshot.py:49)"),
    pytest.param(ImportReport(0, 0, 0, 0, 0, (ImportedProject(RECORD, False, 0, 0, 0, 0, 0, Removed(0, 0, 0, 1)),), 0),
                 "home (/r/home): +0 cards, +0 issues, +0 documents, +0 comments [replaced]\nnot-found edge targets: 0\n",
                 id="comments alone removed reads replaced"),
])
def test_a_pretty_import_is_brds_two_lines(client, flag, report, shown):
    assert client(board=_board(load=lambda cmd: Imported(report)))(["import", "s.json", flag]).output == shown


@pytest.mark.parametrize("result, type, message", IMPORT_REFUSALS)
def test_a_refused_import(client, result, type, message):
    assert client(board=_board(load=lambda cmd: result))(["import", "s.json"]).output == _error(type, message)


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, type, message", IMPORT_REFUSALS)
def test_a_pretty_refused_import_is_one_error_line(client, flag, result, type, message):
    assert client(board=_board(load=lambda cmd: result))(["import", "s.json", flag]).output == f"Error ({type}): {message}\n"


def test_import_sends_the_resolved_working_directory_and_the_file_as_typed(client, tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    board = _board(load=Mock(return_value=Imported(REPORT)))
    client(board=board)(["import", "s.json"])
    assert board.load.call_args.args == (ImportBoard(tmp_path.resolve(), Path("s.json")),)


@pytest.mark.parametrize("args", [
    pytest.param(["import"], id="no file"),
    pytest.param(["import", "a", "b"], id="a second positional argument"),
    pytest.param(["import", "a", "--bogus"], id="an unknown option"),
])
def test_an_import_usage_error_does_not_ask_the_controller(client, args):
    board = _board()
    result = client(board=board)(args)
    assert (result.exit_code, '"ok"' in result.output, board.load.called) == (2, False, False)


def test_an_existing_file_without_read_permission_is_a_usage_error(client, tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "s.json").write_text("{}", encoding="utf-8")
    (tmp_path / "s.json").chmod(0)
    board = _board()
    result = client(board=board)(["import", "s.json"])
    assert (result.exit_code, '"ok"' in result.output, board.load.called) == (2, False, False)


def test_import_help_explains_the_command_and_its_argument(client):
    shown = _plain(client()(["import", "--help"]).output)
    texts = ("Restore a snapshot. A one-project snapshot lands in the current project, registering the current directory if it is "
             "not in one. A multi-project snapshot places each entry in the registered project with its id, else registers it at its "
             "recorded root; it works from any directory. A target project that already has entities is replaced after a y/N "
             "confirmation; --yes skips it, and without a terminal and without --yes import refuses, writing nothing.",
             "Path to a `brd export` file (or an older `brd tree` snapshot).", "--yes",
             "Replace target projects that already have entities without asking.", "--pretty", "--human", "Human-readable output.")
    assert [text in shown for text in texts] == [True] * len(texts)


@pytest.fixture
def terminal(monkeypatch):
    monkeypatch.setattr(snapshot_commands, "_stdin_is_tty", lambda: True)


def _from_envelope(stdout: str) -> str:
    return stdout[stdout.index("{"):]


@pytest.mark.parametrize("replacements, message", [
    pytest.param((ONE,), NOT_EMPTY, id="one replacement (brd test_snapshot.py:923)"),
    pytest.param((ONE, TWO), NOT_EMPTY_TWO, id="two replacements, joined in file order"),
])
def test_without_a_terminal_or_yes_replacements_are_refused_and_nothing_is_asked_or_sent_again(client, replacements, message):
    board = _board(load=Mock(return_value=Occupied(replacements)))
    result = client(board=board)(["import", "s.json"])
    assert (result.stdout, result.stderr, board.load.call_count) == (_error("ProjectNotEmptyError", message), "", 1)


def test_with_yes_each_replacement_is_a_stderr_line_and_the_import_is_sent_again_agreeing(client, tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    board = _board(load=Mock(side_effect=[Occupied((ONE, TWO)), Imported(REPLACED)]))
    result = client(board=board)(["import", "s.json", "--yes"])
    cwd = tmp_path.resolve()
    assert (json.loads(result.stdout), result.stderr, board.load.call_args_list) == (
        REPLACED_ENVELOPE, f"{ONE_LINE}\n{TWO_LINE}\n",
        [call(ImportBoard(cwd, Path("s.json"))), call(ImportBoard(cwd, Path("s.json"), (HOME.id, AWAY.id)))])


@pytest.mark.parametrize("flag", FLAGS)
def test_with_yes_and_pretty_the_replacing_line_stays_on_stderr(client, flag):
    board = _board(load=Mock(side_effect=[Occupied((ONE,)), Imported(REPLACED)]))
    result = client(board=board)(["import", "s.json", "--yes", flag])
    assert (result.stdout, result.stderr) == (REPLACED_TEXT, f"{ONE_LINE}\n")


@pytest.mark.parametrize("answer", [pytest.param("y\n", id="y"), pytest.param("yes\n", id="yes"), pytest.param("Y\n", id="Y")])
def test_at_a_terminal_a_yes_sends_the_import_again_agreeing(client, terminal, answer):
    board = _board(load=Mock(side_effect=[Occupied((ONE,)), Imported(REPLACED)]))
    result = client(board=board)(["import", "s.json"], input=answer)
    assert (json.loads(_from_envelope(result.stdout)), board.load.call_args_list[1].args[0].replace, result.stderr) == (
        REPLACED_ENVELOPE, (HOME.id,), f"{ONE_LINE}\nReplace 1 project(s)? This cannot be undone. [y/N]:")


@pytest.mark.parametrize("answer", [pytest.param("n\n", id="n"), pytest.param("no\n", id="no"), pytest.param("\n", id="an empty line"),
                                    pytest.param("", id="end of input (brd cli/snapshot.py:90)")])
def test_at_a_terminal_anything_but_yes_cancels_and_sends_nothing_more(client, terminal, answer):
    board = _board(load=Mock(side_effect=[Occupied((ONE,)), Imported(REPLACED)]))
    result = client(board=board)(["import", "s.json"], input=answer)
    assert (_from_envelope(result.stdout), board.load.call_count) == (CANCELLED, 1)


def test_at_a_terminal_an_answer_that_is_neither_is_asked_again(client, terminal):
    board = _board(load=Mock(side_effect=[Occupied((ONE, TWO)), Imported(REPLACED)]))
    result = client(board=board)(["import", "s.json"], input="maybe\ny\n")
    assert ("Error: invalid input" in result.stderr, result.stderr.count("Replace 2 project(s)? This cannot be undone. [y/N]"),
            board.load.call_count) == (True, 2, 2)


def test_a_second_answer_of_replacements_is_refused_without_asking_again(client, terminal):
    board = _board(load=Mock(side_effect=[Occupied((ONE,)), Occupied((ONE, TWO))]))
    result = client(board=board)(["import", "s.json"], input="y\n")
    assert (_from_envelope(result.stdout), result.stderr.count("[y/N]"), board.load.call_count) == (
        _error("ProjectNotEmptyError", NOT_EMPTY_TWO), 1, 2)


def test_with_yes_a_second_answer_of_replacements_is_refused_too(client):
    board = _board(load=Mock(side_effect=[Occupied((ONE,)), Occupied((TWO,))]))
    result = client(board=board)(["import", "s.json", "--yes"])
    message = (f"target project already has entities: away ({AWAY.id}) has 0 cards, 0 issues and 1 documents; "
               "pass --yes to replace their contents")
    assert (result.stdout, result.stderr, board.load.call_count) == (_error("ProjectNotEmptyError", message), f"{ONE_LINE}\n", 2)
