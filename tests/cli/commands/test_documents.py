import json
import re
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.contract import (
    Abroad,
    AddDocument,
    Ambiguous,
    Amended,
    Catalogued,
    Diverged,
    Document,
    DocumentDetail,
    Escaped,
    ListDocuments,
    Malformed,
    Outside,
    Owner,
    Plain,
    Restored,
    RestoreDocument,
    Sourceless,
    Taken,
    Tracked,
    Unbacked,
    Untracked,
    UpdateDocument,
)

HOME = Owner(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home")
AWAY = Owner(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away")
STAMP = "2026-11-28T20:10:15.123456+00:00"
LATE = "2026-11-29T08:00:00+00:00"
DOC = Document(id="d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0", title="notes", source_path="docs/notes.md", stem="notes", content_hash="h",
               created_at=STAMP, updated_at=STAMP)
OTHER = Document(id="d2d2d2d2-d2d2-4d2d-8d2d-d2d2d2d2d2d2", title="Alpha", source_path="docs/a.md", stem="a", content_hash="h2",
                 created_at=STAMP, updated_at=LATE)
OK = DocumentDetail(DOC, "ok", "# Notes\n", HOME)
GONE = DocumentDetail(OTHER, "missing", "old", HOME)
KEYS = ["id", "kind", "title", "source_path", "source_state", "tags", "created_at", "updated_at"]
SUMMARY = {"id": DOC.id, "kind": "document", "title": "notes", "source_path": "docs/notes.md", "source_state": "ok", "tags": [],
           "created_at": STAMP, "updated_at": STAMP}
GONE_SUMMARY = {"id": OTHER.id, "kind": "document", "title": "Alpha", "source_path": "docs/a.md", "source_state": "missing", "tags": [],
                "created_at": STAMP, "updated_at": LATE}
TAGGED = DocumentDetail(DOC, "ok", "# Notes\n", HOME, ("design", "wip"))
TAGGED_SUMMARY = {**SUMMARY, "tags": ["design", "wip"]}
INVALID = "invalid tag 'bad tag': use lowercase letters, digits, '-', '_' and '/'"
MALFORMED = pytest.param(Malformed("bad tag"), "InvalidTagError", INVALID, id="an invalid tag by repr (brd tags.py:13)")
NOT_ABOVE = "no registered project at or above /r/x; run `unlit init` there"
STEM = "a document named {} is already registered (docs/notes.md); rename one of the files so [[{}]] stays unambiguous"
FLAGS = ["--pretty", "--human"]


def _error(type: str, message: str) -> str:
    return json.dumps({"ok": False, "error": {"type": type, "message": message}}) + "\n"


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


def _board(**answers) -> Mock:
    return Mock(spec=BoardController, **answers)


ADD_REFUSALS = [
    pytest.param(Outside("/r/x"), "ProjectNotFoundError", NOT_ABOVE, id="outside every project"),
    pytest.param(Escaped("/elsewhere/a.md", "/r/home"), "PathOutsideProjectError", "/elsewhere/a.md is outside the project root /r/home",
                 id="outside the root (brd documents.py:103)"),
    pytest.param(Plain("notes.txt"), "NotMarkdownError", "notes.txt is not a .md file", id="not markdown (brd documents.py:103)"),
    pytest.param(Sourceless("ghost.md"), "DocumentSourceNotFoundError", "ghost.md does not exist",
                 id="no such file (brd documents.py:103)"),
    pytest.param(Taken("docs/notes.md", DOC.id), "DuplicatePathError", f"docs/notes.md is already registered as document {DOC.id}",
                 id="same path (brd documents.py:116)"),
    pytest.param(Ambiguous("Notes", "docs/notes.md"), "DuplicateStemError", STEM.format("'Notes'", "Notes"),
                 id="same stem (brd documents.py:116)"),
    pytest.param(Ambiguous("it's", "docs/notes.md"), "DuplicateStemError", STEM.format("\"it's\"", "it's"),
                 id="a stem holding a quote is shown by repr"),
]
LIST_REFUSALS = [
    pytest.param(Outside("/r/x"), "ProjectNotFoundError", NOT_ABOVE, id="outside every project"),
    pytest.param(Escaped("../outside.md", "/r/home"), "PathOutsideProjectError", "../outside.md is outside the project root /r/home",
                 id="a stored path escaping the root (brd documents.py:172)"),
    MALFORMED,
]
FOUND_REFUSALS = [
    pytest.param(Untracked("nope"), "DocumentNotFoundError", "no document with id nope", id="no such document (brd documents.py:86)"),
    pytest.param(Abroad(DOC.id, AWAY), "DocumentNotFoundError",
                 f"no document with id {DOC.id} in this project; it belongs to project away ({AWAY.id})",
                 id="another project's document (brd documents.py:86)"),
]
UPDATE_REFUSALS = [*ADD_REFUSALS, *FOUND_REFUSALS]
RESTORE_REFUSALS = [
    pytest.param(Outside("/r/x"), "ProjectNotFoundError", NOT_ABOVE, id="outside every project"),
    *FOUND_REFUSALS,
    pytest.param(Unbacked(DOC.id), "DocumentContentLostError", f"no backup exists for document {DOC.id}",
                 id="no backup (brd documents.py:237)"),
    pytest.param(Escaped("../outside.md", "/r/home"), "PathOutsideProjectError", "../outside.md is outside the project root /r/home",
                 id="a stored path escaping the root (brd documents.py:237)"),
    pytest.param(Diverged("docs/a.md"), "RestoreConflictError",
                 "docs/a.md exists and differs from unlit's backup; pass --force to overwrite it",
                 id="a differing source (brd documents.py:237)"),
]


def test_an_added_document_is_one_line_of_its_summary_in_order(client):
    shown = client(board=_board(add_document=lambda cmd: Tracked(OK)))(["doc", "add", "docs/notes.md"]).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document["data"]), document) == (1, KEYS, {"ok": True, "data": SUMMARY})


@pytest.mark.parametrize("result, type, message", [*ADD_REFUSALS, MALFORMED])
def test_add(client, result, type, message):
    assert client(board=_board(add_document=lambda cmd: result))(["doc", "add", "x.md"]).output == _error(type, message)


@pytest.mark.parametrize("flag", FLAGS)
def test_pretty_add_is_the_python_text_of_the_summary(client, flag):
    assert client(board=_board(add_document=lambda cmd: Tracked(OK)))(["doc", "add", "x.md", flag]).output == str(SUMMARY) + "\n"


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, type, message", [*ADD_REFUSALS, MALFORMED])
def test_a_pretty_refused_add_is_one_error_line(client, flag, result, type, message):
    shown = client(board=_board(add_document=lambda cmd: result))(["doc", "add", "x.md", flag]).output
    assert shown == f"Error ({type}): {message}\n"


def test_listed_documents_are_one_line_of_their_summaries_in_order(client):
    shown = client(board=_board(list_documents=lambda cmd: Catalogued((OK, GONE))))(["doc", "list"]).output
    assert (shown.count("\n"), json.loads(shown)) == (1, {"ok": True, "data": [SUMMARY, GONE_SUMMARY]})


def test_no_documents_is_an_empty_list(client):
    assert client(board=_board(list_documents=lambda cmd: Catalogued(())))(["doc", "list"]).output == '{"ok": true, "data": []}\n'


@pytest.mark.parametrize("result, type, message", LIST_REFUSALS)
def test_list(client, result, type, message):
    assert client(board=_board(list_documents=lambda cmd: result))(["doc", "list"]).output == _error(type, message)


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, shown", [
    pytest.param(Catalogued((OK, GONE)), f"{DOC.id}  [ok]  notes  (docs/notes.md)\n{OTHER.id}  [missing]  Alpha  (docs/a.md)",
                 id="one line per document (brd test_pretty.py:36, no tag)"),
    pytest.param(Catalogued(()), "", id="no documents, one empty line"),
    pytest.param(Catalogued((TAGGED, GONE)),
                 f"{DOC.id}  [ok]  notes  (docs/notes.md)  #design #wip\n{OTHER.id}  [missing]  Alpha  (docs/a.md)",
                 id="a tagged document's line ends with its tags (brd test_pretty.py:41)"),
])
def test_pretty_list_is_brds_document_lines(client, flag, result, shown):
    assert client(board=_board(list_documents=lambda cmd: result))(["doc", "list", flag]).output == shown + "\n"


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, type, message", LIST_REFUSALS)
def test_a_pretty_refused_list_is_one_error_line(client, flag, result, type, message):
    assert client(board=_board(list_documents=lambda cmd: result))(["doc", "list", flag]).output == f"Error ({type}): {message}\n"


@pytest.mark.parametrize("args, sent", [
    pytest.param(["docs/a.md"], lambda cwd: AddDocument(cwd, Path("docs/a.md"), None), id="a path, no title"),
    pytest.param(["docs/a.md", "--title", "Alpha"], lambda cwd: AddDocument(cwd, Path("docs/a.md"), "Alpha"), id="a title"),
    pytest.param(["x.md", "--title", ""], lambda cwd: AddDocument(cwd, Path("x.md"), ""), id="an empty title is sent as it is"),
    pytest.param(["/abs/x.md"], lambda cwd: AddDocument(cwd, Path("/abs/x.md"), None), id="an absolute path as typed"),
    pytest.param(["../docs/a.md"], lambda cwd: AddDocument(cwd, Path("../docs/a.md"), None), id="dot-dot kept, not resolved"),
    pytest.param(["--human", "docs/a.md"], lambda cwd: AddDocument(cwd, Path("docs/a.md"), None), id="the flag sends the same command"),
    pytest.param(["x.md", "--tag", "a", "--tag", "b"], lambda cwd: AddDocument(cwd, Path("x.md"), None, ("a", "b")),
                 id="tags in the order given"),
    pytest.param(["x.md", "--tag", "#A", "--title", "T"], lambda cwd: AddDocument(cwd, Path("x.md"), "T", ("#A",)),
                 id="a tag sent as typed, not normalised"),
])
def test_add_sends_the_resolved_working_directory_and_the_path_as_typed(client, tmp_path: Path, monkeypatch, args, sent):
    monkeypatch.chdir(tmp_path)
    board = _board(add_document=Mock(return_value=Tracked(OK)))
    client(board=board)(["doc", "add", *args])
    assert board.add_document.call_args.args == (sent(tmp_path.resolve()),)


@pytest.mark.parametrize("args, missing, tags", [
    pytest.param([], False, (), id="every document by default"),
    pytest.param(["--missing"], True, (), id="only the gone ones"),
    pytest.param(["--tag", "x"], False, ("x",), id="a tag (brd test_cli_docs.py:36)"),
    pytest.param(["--tag", "x", "--tag", "Y", "--missing"], True, ("x", "Y"), id="tags as typed, with missing"),
])
def test_list_sends_the_resolved_working_directory_missing_and_the_tags(client, tmp_path: Path, monkeypatch, args, missing, tags):
    monkeypatch.chdir(tmp_path)
    board = _board(list_documents=Mock(return_value=Catalogued(())))
    client(board=board)(["doc", "list", *args])
    assert board.list_documents.call_args.args == (ListDocuments(tmp_path.resolve(), missing, tags),)


@pytest.mark.parametrize("args, text", [
    pytest.param(["doc", "add"], "Missing argument", id="add without a path"),
])
def test_a_usage_error_does_not_ask_the_controller(client, args, text):
    board = _board()
    result = client(board=board)(args)
    assert (result.exit_code, text in _plain(result.output), board.add_document.called, board.list_documents.called) == (
        2, True, False, False)


def test_the_doc_group_help_names_itself_and_its_commands_in_order(client):
    shown = _plain(client()(["doc", "--help"]).output)
    bare = _plain(client()(["doc"]).output)
    order = [shown.index(text) for text in ("Register a markdown file as a document", "List documents, syncing each backup first.",
                                            "Sync unlit's backup", "Write unlit's backup")]
    group = "Register and track markdown documents."
    assert (group in shown, group in bare, order == sorted(order)) == (True, True, True)


def test_add_help_explains_its_argument_and_options(client):
    shown = _plain(client()(["doc", "add", "--help"]).output)
    texts = ("Register a markdown file as a document; unlit keeps a backup of it.", "Path to a .md file inside the project.",
             "Title (default: filename stem).", "Tag (repeatable).", "Human-readable output.")
    flags = ("PATH", "--title", "--tag", "--pretty", "--human")
    assert ([flag in shown for flag in flags], [text in shown for text in texts]) == ([True] * 5, [True] * 5)


def test_list_help_explains_its_options(client):
    shown = _plain(client()(["doc", "list", "--help"]).output)
    texts = ("List documents, syncing each backup first.", "Only documents with this tag (repeatable: all must match).",
             "Only documents whose source file is gone.", "--tag", "--missing", "--human")
    assert [text in shown for text in texts] == [True] * 6


def test_an_updated_document_is_one_line_of_its_summary_in_order(client):
    shown = client(board=_board(update_document=lambda cmd: Amended(OK)))(["doc", "update", DOC.id]).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document["data"]), document) == (1, KEYS, {"ok": True, "data": SUMMARY})


@pytest.mark.parametrize("result, type, message", UPDATE_REFUSALS)
def test_update(client, result, type, message):
    assert client(board=_board(update_document=lambda cmd: result))(["doc", "update", "D"]).output == _error(type, message)


@pytest.mark.parametrize("flag", FLAGS)
def test_pretty_update_is_the_python_text_of_the_summary(client, flag):
    assert client(board=_board(update_document=lambda cmd: Amended(OK)))(["doc", "update", "D", flag]).output == str(SUMMARY) + "\n"


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, type, message", UPDATE_REFUSALS)
def test_a_pretty_refused_update_is_one_error_line(client, flag, result, type, message):
    shown = client(board=_board(update_document=lambda cmd: result))(["doc", "update", "D", flag]).output
    assert shown == f"Error ({type}): {message}\n"


@pytest.mark.parametrize("args, sent", [
    pytest.param(["D"], lambda cwd: UpdateDocument(cwd, "D", None, None), id="the id alone is a sync"),
    pytest.param(["D", "--path", "docs/b.md"], lambda cwd: UpdateDocument(cwd, "D", Path("docs/b.md"), None), id="a path as typed"),
    pytest.param(["D", "--path", "../b.md"], lambda cwd: UpdateDocument(cwd, "D", Path("../b.md"), None), id="dot-dot kept, not resolved"),
    pytest.param(["D", "--title", "Bee"], lambda cwd: UpdateDocument(cwd, "D", None, "Bee"), id="a title"),
    pytest.param(["D", "--title", ""], lambda cwd: UpdateDocument(cwd, "D", None, ""), id="an empty title is sent as it is"),
    pytest.param(["D", "--path", "docs/b.md", "--title", "Bee"], lambda cwd: UpdateDocument(cwd, "D", Path("docs/b.md"), "Bee"),
                 id="a path and a title"),
])
def test_update_sends_the_resolved_working_directory_the_id_and_the_options(client, tmp_path: Path, monkeypatch, args, sent):
    monkeypatch.chdir(tmp_path)
    board = _board(update_document=Mock(return_value=Amended(OK)))
    client(board=board)(["doc", "update", *args])
    assert board.update_document.call_args.args == (sent(tmp_path.resolve()),)


@pytest.mark.parametrize("args, text", [
    pytest.param(["doc", "update"], "Missing argument", id="update without an id"),
    pytest.param(["doc", "update", "D", "--tag", "t"], "No such option", id="update with a tag, out of scope"),
])
def test_a_usage_error_of_update_does_not_ask_the_controller(client, args, text):
    board = _board()
    result = client(board=board)(args)
    assert (result.exit_code, text in _plain(result.output), board.update_document.called) == (2, True, False)


def test_update_help_explains_its_argument_and_options(client):
    shown = _plain(client()(["doc", "update", "--help"]).output)
    texts = ("Sync unlit's backup after editing a document (run this after every edit).", "Document id.",
             "Record a move/rename to this path.", "New title.", "Human-readable output.")
    flags = ("DOC_ID", "--path", "--title", "--pretty", "--human")
    assert ([flag in shown for flag in flags], [text in shown for text in texts]) == ([True] * 5, [True] * 5)


def test_a_restored_document_is_one_line_of_its_summary_in_order(client):
    shown = client(board=_board(restore_document=lambda cmd: Restored(OK)))(["doc", "restore", DOC.id]).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document["data"]), document) == (1, KEYS, {"ok": True, "data": SUMMARY})


@pytest.mark.parametrize("result, type, message", RESTORE_REFUSALS)
def test_restore(client, result, type, message):
    assert client(board=_board(restore_document=lambda cmd: result))(["doc", "restore", "D"]).output == _error(type, message)


@pytest.mark.parametrize("flag", FLAGS)
def test_pretty_restore_is_the_python_text_of_the_summary(client, flag):
    assert client(board=_board(restore_document=lambda cmd: Restored(OK)))(["doc", "restore", "D", flag]).output == str(SUMMARY) + "\n"


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, type, message", RESTORE_REFUSALS)
def test_a_pretty_refused_restore_is_one_error_line(client, flag, result, type, message):
    shown = client(board=_board(restore_document=lambda cmd: result))(["doc", "restore", "D", flag]).output
    assert shown == f"Error ({type}): {message}\n"


@pytest.mark.parametrize("args, force", [
    pytest.param(["D"], False, id="no force by default"),
    pytest.param(["D", "--force"], True, id="force after the id"),
    pytest.param(["--force", "D"], True, id="force before the id"),
])
def test_restore_sends_the_resolved_working_directory_the_id_and_force(client, tmp_path: Path, monkeypatch, args, force):
    monkeypatch.chdir(tmp_path)
    board = _board(restore_document=Mock(return_value=Restored(OK)))
    client(board=board)(["doc", "restore", *args])
    assert board.restore_document.call_args.args == (RestoreDocument(tmp_path.resolve(), "D", force),)


def test_restore_without_an_id_is_a_usage_error_that_does_not_ask_the_controller(client):
    board = _board()
    result = client(board=board)(["doc", "restore"])
    assert (result.exit_code, "Missing argument" in _plain(result.output), board.restore_document.called) == (2, True, False)


def test_restore_help_explains_its_argument_and_options(client):
    shown = _plain(client()(["doc", "restore", "--help"]).output)
    texts = ("Write unlit's backup back to the document's source path.", "Document id.", "Overwrite a source file that differs.",
             "Human-readable output.")
    flags = ("DOC_ID", "--force", "--pretty", "--human")
    assert ([flag in shown for flag in flags], [text in shown for text in texts]) == ([True] * 4, [True] * 4)


@pytest.mark.parametrize("args, answers", [
    pytest.param(["doc", "add", "x.md"], {"add_document": lambda cmd: Tracked(TAGGED)}, id="add (brd test_cli_docs.py:21)"),
    pytest.param(["doc", "update", "D"], {"update_document": lambda cmd: Amended(TAGGED)}, id="update"),
    pytest.param(["doc", "restore", "D"], {"restore_document": lambda cmd: Restored(TAGGED)}, id="restore"),
])
def test_a_documents_summary_answers_its_tags_in_place(client, args, answers):
    document = json.loads(client(board=_board(**answers))(args).output)
    assert (list(document["data"]), document["data"]) == (KEYS, TAGGED_SUMMARY)


def test_listed_documents_answer_their_tags(client):
    shown = client(board=_board(list_documents=lambda cmd: Catalogued((TAGGED, GONE))))(["doc", "list"]).output
    assert json.loads(shown) == {"ok": True, "data": [TAGGED_SUMMARY, GONE_SUMMARY]}


@pytest.mark.parametrize("flag", FLAGS)
def test_pretty_add_shows_the_tags_in_the_summary_text(client, flag):
    shown = client(board=_board(add_document=lambda cmd: Tracked(TAGGED)))(["doc", "add", "x.md", flag]).output
    assert shown == str(TAGGED_SUMMARY) + "\n"
