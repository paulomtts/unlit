import json
import re
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.contract import BlockedCard, Issue, IssueDetail, Missing, Opened, OpenIssue, Outside, Owner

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
])
def test_open(client, result, shown):
    assert client(board=_board(open_issue=lambda cmd: result))(["issue", "open", "--title", "x"]).output == shown


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, shown", [
    pytest.param(Opened(_d(ISSUE)), str(DETAIL) + "\n", id="the python text of the detail, no renderer in brd"),
    pytest.param(Outside("/r/x"), f"Error (ProjectNotFoundError): {NOT_ABOVE}\n", id="outside every project"),
    pytest.param(Missing("nope"), "Error (CardNotFoundError): no card with id nope\n", id="a blocked id that is no card"),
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
])
def test_open_sends_the_resolved_working_directory_and_what_was_given(client, tmp_path: Path, monkeypatch, args, sent):
    monkeypatch.chdir(tmp_path)
    board = _board(open_issue=Mock(return_value=Opened(_d(ISSUE))))
    client(board=board)(["issue", "open", *args])
    assert board.open_issue.call_args.args == (sent(tmp_path.resolve()),)


@pytest.mark.parametrize("args, named", [
    pytest.param(["issue", "open"], "--title", id="without a title"),
    pytest.param(["issue", "open", "--title", "T", "--ref", "x"], "--ref", id="--ref is no option here"),
])
def test_open_with_a_usage_error_does_not_ask_the_controller(client, args, named):
    board = _board()
    result = client(board=board)(args)
    assert named in _plain(result.output)
    board.open_issue.assert_not_called()


def test_the_issue_group_help_names_itself_and_open(client):
    shown = _plain(client()(["issue", "--help"]).output)
    assert ("Track bugs, questions, and findings." in shown, "open" in shown, "Open an issue." in shown) == (True, True, True)


def test_open_help_explains_its_options(client):
    shown = _plain(client()(["issue", "open", "--help"]).output)
    texts = ("Open an issue.", "Issue title.", "Issue body; may contain [].",
             "Id of a card it blocks while open (repeatable).", "Human-readable output.")
    flags = ("--title", "--body", "--blocks", "--pretty", "--human")
    assert ([flag in shown for flag in flags], [text in shown for text in texts]) == ([True] * 5, [True] * 5)
