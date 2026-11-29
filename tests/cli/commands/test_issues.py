import json
import re
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.contract import (
    Absent,
    BlockedCard,
    Closed,
    CloseIssue,
    Comment,
    Elsewhere,
    Filed,
    Invalid,
    Issue,
    IssueDetail,
    ListIssues,
    Missing,
    Nowhere,
    Opened,
    OpenIssue,
    Outside,
    Owner,
    Reference,
    Reopened,
    ReopenIssue,
    Revised,
    Unreasoned,
    UpdateIssue,
)

AWAY = Owner(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away")
STAMP = "2026-11-28T20:10:15.123456+00:00"
ISSUE = Issue(id="91919191-9191-4919-8919-919191919191", title="Grammar ambiguity", body="details", status="open",
              close_reason=None, created_at=STAMP, updated_at=STAMP)
KEYS = ["id", "kind", "title", "body", "status", "close_reason", "blocks", "created_at", "updated_at", "comments", "refs",
        "referenced_by"]
DETAIL = {"id": ISSUE.id, "kind": "issue", "title": "Grammar ambiguity", "body": "details", "status": "open", "close_reason": None,
          "blocks": [], "created_at": STAMP, "updated_at": STAMP, "comments": [], "refs": [], "referenced_by": []}
NOT_ABOVE = "no registered project at or above /r/x; run `unlit init` there"
FLAGS = ["--pretty", "--human"]


def _error(type: str, message: str) -> str:
    return json.dumps({"ok": False, "error": {"type": type, "message": message}}) + "\n"


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


def _board(**answers) -> Mock:
    return Mock(spec=BoardController, **answers)


def _d(issue: Issue, *blocks: BlockedCard) -> IssueDetail:
    return IssueDetail(issue, AWAY, blocks)


NOTE = Comment(id="e7e7e7e7-e7e7-4e7e-8e7e-e7e7e7e7e7e7", entity_id=ISSUE.id, author="claude", body="thoughts", created_at=STAMP)
SECOND = Comment(id="e8e8e8e8-e8e8-4e8e-8e8e-e8e8e8e8e8e8", entity_id=ISSUE.id, author="me", body="hi",
                 created_at="2026-11-29T08:00:00+00:00")


def test_an_issue_detail_carries_its_comments_in_order_in_its_place(client):
    result = Opened(IssueDetail(ISSUE, AWAY, (), (NOTE, SECOND)))
    data = json.loads(client(board=_board(open_issue=lambda cmd: result))(["issue", "open", "--title", "x"]).output)["data"]
    objects = [{"id": NOTE.id, "entity_id": ISSUE.id, "author": "claude", "body": "thoughts", "created_at": STAMP},
               {"id": SECOND.id, "entity_id": ISSUE.id, "author": "me", "body": "hi", "created_at": "2026-11-29T08:00:00+00:00"}]
    assert (list(data), data["comments"]) == (KEYS, objects)


def test_an_issue_detail_answers_its_references_in_place(client):
    result = Opened(IssueDetail(ISSUE, AWAY, (), (), (Reference("c1", "card", "Work", "explicit"),),
                                (Reference("g1", None, None, "link"),)))
    data = json.loads(client(board=_board(open_issue=lambda cmd: result))(["issue", "open", "--title", "x"]).output)["data"]
    assert (list(data), data["refs"], data["referenced_by"]) == (
        KEYS, [{"id": "c1", "kind": "card", "title": "Work", "origin": "explicit"}],
        [{"id": "g1", "kind": None, "title": None, "origin": "link"}])


def test_an_opened_issue_is_one_line_of_its_detail_in_order_with_no_project(client):
    shown = client(board=_board(open_issue=lambda cmd: Opened(_d(ISSUE))))(["issue", "open", "--title", "x"]).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document), list(document["data"]), document) == (
        1, ["ok", "data"], KEYS, {"ok": True, "data": DETAIL})


def test_an_opened_issue_lists_the_ids_of_the_cards_it_blocks_in_their_order(client):
    result = Opened(_d(ISSUE, BlockedCard("a1", "A"), BlockedCard("b1", "B")))
    shown = client(board=_board(open_issue=lambda cmd: result))(["issue", "open", "--title", "x"]).output
    assert json.loads(shown)["data"]["blocks"] == ["a1", "b1"]


def test_a_non_ascii_title_is_escaped_in_json(client):
    result = Opened(_d(replace(ISSUE, title="café ✓")))
    shown = client(board=_board(open_issue=lambda cmd: result))(["issue", "open", "--title", "x"]).output
    assert '"title": "caf\\u00e9 \\u2713"' in shown


@pytest.mark.parametrize("result, shown", [
    pytest.param(Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project"),
    pytest.param(Missing("nope"), _error("CardNotFoundError", "no card with id nope"),
                 id="a blocked id that is no card (brd core.py:160)"),
    pytest.param(Nowhere("nope"), _error("EntityNotFoundError", "no entity with id nope"), id="a ref that is no entity (brd issues.py:79)"),
])
def test_open(client, result, shown):
    assert client(board=_board(open_issue=lambda cmd: result))(["issue", "open", "--title", "x"]).output == shown


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, shown", [
    pytest.param(Opened(_d(ISSUE)), str(DETAIL) + "\n", id="the python text of the detail, no renderer in brd"),
    pytest.param(Outside("/r/x"), f"Error (ProjectNotFoundError): {NOT_ABOVE}\n", id="outside every project"),
    pytest.param(Missing("nope"), "Error (CardNotFoundError): no card with id nope\n", id="a blocked id that is no card"),
    pytest.param(Nowhere("nope"), "Error (EntityNotFoundError): no entity with id nope\n", id="a ref that is no entity"),
])
def test_pretty_open(client, flag, result, shown):
    assert client(board=_board(open_issue=lambda cmd: result))(["issue", "open", "--title", "x", flag]).output == shown


@pytest.mark.parametrize("args, sent", [
    pytest.param(["--title", "T"], lambda cwd: OpenIssue(cwd, "T", None, ()), id="a title only"),
    pytest.param(["--title", "T", "--body", "B", "--blocks", "a", "--blocks", "b"], lambda cwd: OpenIssue(cwd, "T", "B", ("a", "b")),
                 id="a body and two blocked ids in order"),
    pytest.param(["--blocks", "a", "--title", "T", "--blocks", "a"], lambda cwd: OpenIssue(cwd, "T", None, ("a", "a")),
                 id="a repeated id is sent as given, de-duplication is the service's"),
    pytest.param(["--title", "", "--body", ""], lambda cwd: OpenIssue(cwd, "", "", ()), id="empty texts are sent"),
    pytest.param(["--human", "--title", "T"], lambda cwd: OpenIssue(cwd, "T", None, ()), id="the flag sends the same command"),
    pytest.param(["--title", "T", "--ref", "X", "--blocks", "a", "--ref", "Y"], lambda cwd: OpenIssue(cwd, "T", None, ("a",), ("X", "Y")),
                 id="refs in the order given, beside the blocked ids"),
    pytest.param(["--title", "T", "--ref", "X", "--ref", "X"], lambda cwd: OpenIssue(cwd, "T", None, (), ("X", "X")),
                 id="a repeated ref is sent as given, de-duplication is the service's"),
])
def test_open_sends_the_resolved_working_directory_and_what_was_given(client, tmp_path: Path, monkeypatch, args, sent):
    monkeypatch.chdir(tmp_path)
    board = _board(open_issue=Mock(return_value=Opened(_d(ISSUE))))
    client(board=board)(["issue", "open", *args])
    assert board.open_issue.call_args.args == (sent(tmp_path.resolve()),)


@pytest.mark.parametrize("args, named", [
    pytest.param(["issue", "open"], "--title", id="without a title"),
])
def test_open_with_a_usage_error_does_not_ask_the_controller(client, args, named):
    board = _board()
    result = client(board=board)(args)
    assert named in _plain(result.output)
    board.open_issue.assert_not_called()


def test_the_issue_group_help_names_itself_and_open(client):
    shown = _plain(client()(["issue", "--help"]).output)
    assert ("Track bugs, questions, and findings." in shown, "open" in shown, "Open an issue." in shown) == (True, True, True)


def test_open_help_explains_its_options_ref_between_body_and_blocks(client):
    shown = _plain(client()(["issue", "open", "--help"]).output)
    texts = ("Open an issue.", "Issue title.", "Issue body; may contain [].", "Id of a card/issue/document it references (repeatable).",
             "Id of a card it blocks while open (repeatable).", "Human-readable output.")
    flags = ("--title", "--body", "--ref", "--blocks", "--pretty", "--human")
    order = [shown.index(flag) for flag in ("--body", "--ref", "--blocks")]
    assert ([flag in shown for flag in flags], [text in shown for text in texts], order == sorted(order)) == (
        [True] * 6, [True] * 6, True)


CLOSED = replace(ISSUE, id="92929292-9292-4929-8929-929292929292", title="Done one", status="closed", close_reason="wontfix")
INVALID = "invalid issue status {}; use one of open, closed"


def test_listed_issues_are_one_line_of_their_details_in_order(client):
    shown = client(board=_board(list_issues=lambda cmd: Filed((_d(ISSUE), _d(CLOSED)))))(["issue", "list"]).output
    document = json.loads(shown)
    second = {**DETAIL, "id": CLOSED.id, "title": "Done one", "status": "closed", "close_reason": "wontfix"}
    assert (shown.count("\n"), [list(item) for item in document["data"]], document) == (
        1, [KEYS, KEYS], {"ok": True, "data": [DETAIL, second]})


@pytest.mark.parametrize("result, shown", [
    pytest.param(Filed(()), json.dumps({"ok": True, "data": []}) + "\n", id="no issue is an empty data list"),
    pytest.param(Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project"),
    pytest.param(Invalid("opne"), _error("InvalidStatusError", INVALID.format("'opne'")),
                 id="an unknown status (brd issues.py:60)"),
    pytest.param(Invalid(""), _error("InvalidStatusError", INVALID.format("''")), id="an empty status, quoted"),
])
def test_list(client, result, shown):
    assert client(board=_board(list_issues=lambda cmd: result))(["issue", "list"]).output == shown


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, shown", [
    pytest.param(Filed((_d(ISSUE), _d(CLOSED))), f"{ISSUE.id}  [open]  Grammar ambiguity\n{CLOSED.id}  [closed]  Done one\n",
                 id="one line per issue, the status alone (brd test_pretty.py:45)"),
    pytest.param(Filed(()), "\n", id="no issue is one empty line"),
    pytest.param(Filed((_d(replace(ISSUE, title="café → ✓")),)), f"{ISSUE.id}  [open]  café → ✓\n", id="a non-ascii title as it is"),
    pytest.param(Outside("/r/x"), f"Error (ProjectNotFoundError): {NOT_ABOVE}\n", id="outside every project"),
    pytest.param(Invalid("opne"), f"Error (InvalidStatusError): {INVALID.format(repr('opne'))}\n", id="an unknown status"),
])
def test_pretty_list(client, flag, result, shown):
    assert client(board=_board(list_issues=lambda cmd: result))(["issue", "list", flag]).output == shown


@pytest.mark.parametrize("args, sent", [
    pytest.param([], lambda cwd: ListIssues(cwd, None), id="no filter"),
    pytest.param(["--status", "closed"], lambda cwd: ListIssues(cwd, "closed"), id="a status"),
    pytest.param(["--status", ""], lambda cwd: ListIssues(cwd, ""), id="an empty status is sent"),
    pytest.param(["--pretty", "--status", "open"], lambda cwd: ListIssues(cwd, "open"), id="the flag sends the same command"),
])
def test_list_sends_the_resolved_working_directory_and_the_status(client, tmp_path: Path, monkeypatch, args, sent):
    monkeypatch.chdir(tmp_path)
    board = _board(list_issues=Mock(return_value=Filed(())))
    client(board=board)(["issue", "list", *args])
    assert board.list_issues.call_args.args == (sent(tmp_path.resolve()),)


def test_the_issue_group_help_names_list(client):
    shown = _plain(client()(["issue", "--help"]).output)
    assert ("list" in shown, "List issues, oldest first." in shown) == (True, True)


def test_list_help_explains_its_options(client):
    shown = _plain(client()(["issue", "list", "--help"]).output)
    texts = ("List issues, oldest first.", "open or closed.", "Human-readable output.")
    assert ([flag in shown for flag in ("--status", "--pretty", "--human")], [text in shown for text in texts]) == (
        [True] * 3, [True] * 3)


ELSEWHERE = f"no issue with id i9 in this project; it belongs to project away ({AWAY.id})"


def test_a_revised_issue_is_one_line_of_its_detail_with_no_project(client):
    shown = client(board=_board(update_issue=lambda cmd: Revised(_d(ISSUE))))(["issue", "update", "X"]).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document["data"]), document) == (1, KEYS, {"ok": True, "data": DETAIL})


@pytest.mark.parametrize("result, shown", [
    pytest.param(Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project"),
    pytest.param(Absent("nope"), _error("IssueNotFoundError", "no issue with id nope"), id="no such issue (brd issues.py:49)"),
    pytest.param(Elsewhere("i9", AWAY), _error("IssueNotFoundError", ELSEWHERE),
                 id="another project's issue names its owner (brd entities.py:41)"),
])
def test_update(client, result, shown):
    assert client(board=_board(update_issue=lambda cmd: result))(["issue", "update", "X"]).output == shown


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, shown", [
    pytest.param(Revised(_d(ISSUE)), str(DETAIL) + "\n", id="the python text of the detail"),
    pytest.param(Outside("/r/x"), f"Error (ProjectNotFoundError): {NOT_ABOVE}\n", id="outside every project"),
    pytest.param(Absent("nope"), "Error (IssueNotFoundError): no issue with id nope\n", id="no such issue"),
    pytest.param(Elsewhere("i9", AWAY), f"Error (IssueNotFoundError): {ELSEWHERE}\n", id="another project's issue"),
])
def test_pretty_update(client, flag, result, shown):
    assert client(board=_board(update_issue=lambda cmd: result))(["issue", "update", "X", flag]).output == shown


@pytest.mark.parametrize("args, sent", [
    pytest.param(["X"], lambda cwd: UpdateIssue(cwd, "X", None, None), id="no field"),
    pytest.param(["X", "--title", "T"], lambda cwd: UpdateIssue(cwd, "X", "T", None), id="a title"),
    pytest.param(["X", "--body", ""], lambda cwd: UpdateIssue(cwd, "X", None, ""), id="an empty body is sent"),
    pytest.param(["--title", "T", "X", "--body", "B"], lambda cwd: UpdateIssue(cwd, "X", "T", "B"), id="options around the id"),
    pytest.param(["X", "--pretty", "--title", "T"], lambda cwd: UpdateIssue(cwd, "X", "T", None), id="the flag sends the same command"),
])
def test_update_sends_the_resolved_working_directory_and_what_was_given(client, tmp_path: Path, monkeypatch, args, sent):
    monkeypatch.chdir(tmp_path)
    board = _board(update_issue=Mock(return_value=Revised(_d(ISSUE))))
    client(board=board)(["issue", "update", *args])
    assert board.update_issue.call_args.args == (sent(tmp_path.resolve()),)


def test_update_without_an_id_does_not_ask_the_controller(client):
    board = _board()
    result = client(board=board)(["issue", "update"])
    assert "ISSUE_ID" in _plain(result.output)
    board.update_issue.assert_not_called()


def test_the_issue_group_help_names_update(client):
    shown = _plain(client()(["issue", "--help"]).output)
    assert ("update" in shown, "Edit an issue's title or body." in shown) == (True, True)


def test_update_help_explains_its_argument_and_options(client):
    shown = _plain(client()(["issue", "update", "--help"]).output)
    texts = ("Edit an issue's title or body.", "Issue id.", "New title.", "New body.", "Human-readable output.")
    flags = ("ISSUE_ID", "--title", "--body", "--pretty", "--human")
    assert ([flag in shown for flag in flags], [text in shown for text in texts]) == ([True] * 5, [True] * 5)


WONTFIXED = replace(ISSUE, status="closed", close_reason="wontfix")
SHUT_DETAIL = {**DETAIL, "status": "closed", "close_reason": "wontfix"}
UNREASONED = "invalid close reason 'meh'; use one of resolved, wontfix, duplicate"


def test_a_closed_issue_is_one_line_of_its_detail_in_order_with_no_project(client):
    shown = client(board=_board(close_issue=lambda cmd: Closed(_d(WONTFIXED))))(["issue", "close", "X"]).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document["data"]), document) == (1, KEYS, {"ok": True, "data": SHUT_DETAIL})


@pytest.mark.parametrize("result, shown", [
    pytest.param(Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project"),
    pytest.param(Unreasoned("meh"), _error("InvalidCloseReasonError", UNREASONED), id="a bad reason (brd errors.py:105)"),
    pytest.param(Unreasoned(""), _error("InvalidCloseReasonError", "invalid close reason ''; use one of resolved, wontfix, duplicate"),
                 id="an empty reason is quoted"),
    pytest.param(Absent("nope"), _error("IssueNotFoundError", "no issue with id nope"), id="no such issue"),
    pytest.param(Elsewhere("i9", AWAY), _error("IssueNotFoundError", ELSEWHERE), id="another project's issue names its owner"),
])
def test_close(client, result, shown):
    assert client(board=_board(close_issue=lambda cmd: result))(["issue", "close", "X"]).output == shown


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, shown", [
    pytest.param(Closed(_d(WONTFIXED)), str(SHUT_DETAIL) + "\n", id="the python text of the detail"),
    pytest.param(Outside("/r/x"), f"Error (ProjectNotFoundError): {NOT_ABOVE}\n", id="outside every project"),
    pytest.param(Unreasoned("meh"), f"Error (InvalidCloseReasonError): {UNREASONED}\n", id="a bad reason"),
    pytest.param(Absent("nope"), "Error (IssueNotFoundError): no issue with id nope\n", id="no such issue"),
    pytest.param(Elsewhere("i9", AWAY), f"Error (IssueNotFoundError): {ELSEWHERE}\n", id="another project's issue"),
])
def test_pretty_close(client, flag, result, shown):
    assert client(board=_board(close_issue=lambda cmd: result))(["issue", "close", "X", flag]).output == shown


@pytest.mark.parametrize("args, sent", [
    pytest.param(["X"], lambda cwd: CloseIssue(cwd, "X", "resolved"), id="the default reason is resolved"),
    pytest.param(["X", "--reason", "wontfix"], lambda cwd: CloseIssue(cwd, "X", "wontfix"), id="a reason"),
    pytest.param(["X", "--reason", "meh"], lambda cwd: CloseIssue(cwd, "X", "meh"), id="a bad reason is sent as is"),
    pytest.param(["--reason", "duplicate", "X", "--pretty"], lambda cwd: CloseIssue(cwd, "X", "duplicate"),
                 id="options around the id, the flag sends the same command"),
])
def test_close_sends_the_resolved_working_directory_and_the_reason(client, tmp_path: Path, monkeypatch, args, sent):
    monkeypatch.chdir(tmp_path)
    board = _board(close_issue=Mock(return_value=Closed(_d(WONTFIXED))))
    client(board=board)(["issue", "close", *args])
    assert board.close_issue.call_args.args == (sent(tmp_path.resolve()),)


def test_close_without_an_id_does_not_ask_the_controller(client):
    board = _board()
    result = client(board=board)(["issue", "close"])
    assert "ISSUE_ID" in _plain(result.output)
    board.close_issue.assert_not_called()


def test_the_issue_group_help_names_close_after_update(client):
    shown = _plain(client()(["issue", "--help"]).output)
    assert (shown.index("update ") < shown.index("close "), "Close an issue (unblocks any cards it blocks)." in shown) == (True, True)


def test_close_help_explains_its_argument_and_options(client):
    shown = _plain(client()(["issue", "close", "--help"]).output)
    texts = ("Close an issue (unblocks any cards it blocks).", "Issue id.", "resolved, wontfix, or duplicate.", "Human-readable output.")
    flags = ("ISSUE_ID", "--reason", "--pretty", "--human")
    assert ([flag in shown for flag in flags], [text in shown for text in texts]) == ([True] * 4, [True] * 4)


def test_a_reopened_issue_is_one_line_of_its_detail_with_no_reason(client):
    shown = client(board=_board(reopen_issue=lambda cmd: Reopened(_d(ISSUE))))(["issue", "reopen", "X"]).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document["data"]), document["data"]["close_reason"], document) == (
        1, KEYS, None, {"ok": True, "data": DETAIL})


@pytest.mark.parametrize("result, shown", [
    pytest.param(Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project"),
    pytest.param(Absent("nope"), _error("IssueNotFoundError", "no issue with id nope"), id="no such issue"),
    pytest.param(Elsewhere("i9", AWAY), _error("IssueNotFoundError", ELSEWHERE), id="another project's issue names its owner"),
])
def test_reopen(client, result, shown):
    assert client(board=_board(reopen_issue=lambda cmd: result))(["issue", "reopen", "X"]).output == shown


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, shown", [
    pytest.param(Reopened(_d(ISSUE)), str(DETAIL) + "\n", id="the python text of the detail, close_reason None"),
    pytest.param(Outside("/r/x"), f"Error (ProjectNotFoundError): {NOT_ABOVE}\n", id="outside every project"),
    pytest.param(Absent("nope"), "Error (IssueNotFoundError): no issue with id nope\n", id="no such issue"),
    pytest.param(Elsewhere("i9", AWAY), f"Error (IssueNotFoundError): {ELSEWHERE}\n", id="another project's issue"),
])
def test_pretty_reopen(client, flag, result, shown):
    assert client(board=_board(reopen_issue=lambda cmd: result))(["issue", "reopen", "X", flag]).output == shown


def test_pretty_reopen_shows_no_reason(client):
    shown = client(board=_board(reopen_issue=lambda cmd: Reopened(_d(ISSUE))))(["issue", "reopen", "X", "--pretty"]).output
    assert "'close_reason': None" in shown


@pytest.mark.parametrize("args", [
    pytest.param(["X"], id="the id"),
    pytest.param(["X", "--human"], id="the flag sends the same command"),
])
def test_reopen_sends_the_resolved_working_directory_and_the_id(client, tmp_path: Path, monkeypatch, args):
    monkeypatch.chdir(tmp_path)
    board = _board(reopen_issue=Mock(return_value=Reopened(_d(ISSUE))))
    client(board=board)(["issue", "reopen", *args])
    assert board.reopen_issue.call_args.args == (ReopenIssue(tmp_path.resolve(), "X"),)


@pytest.mark.parametrize("args, named", [
    pytest.param([], "ISSUE_ID", id="without an id"),
    pytest.param(["X", "--reason", "wontfix"], "No such option: --reason", id="reopen takes no reason"),
])
def test_a_reopen_usage_error_does_not_ask_the_controller(client, args, named):
    board = _board()
    result = client(board=board)(["issue", "reopen", *args])
    assert named in _plain(result.output)
    board.reopen_issue.assert_not_called()


def test_the_issue_group_help_names_reopen_after_close(client):
    shown = _plain(client()(["issue", "--help"]).output)
    assert (shown.index("close ") < shown.index("reopen "), "Reopen a closed issue." in shown) == (True, True)


def test_reopen_help_explains_its_argument(client):
    shown = _plain(client()(["issue", "reopen", "--help"]).output)
    texts = ("Reopen a closed issue.", "Issue id.", "Human-readable output.")
    flags = ("ISSUE_ID", "--pretty", "--human")
    assert ([flag in shown for flag in flags], [text in shown for text in texts], "--reason" in shown) == ([True] * 3, [True] * 3, False)
