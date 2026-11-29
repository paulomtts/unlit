"""Use case: reopen an issue of the current project, clearing its reason and holding back the cards it blocks again."""
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import (
    AWAY,
    C1_ID,
    HOME,
    I1_ID,
    IA_ID,
    LATER,
    OLD,
    UNKNOWN,
    a_card,
    a_viewed_detail,
    an_issue_detail,
    an_issue_value,
)
from unlit.modules.board.contract import (
    Absent,
    Blocker,
    CloseIssue,
    Elsewhere,
    NextCards,
    Outside,
    Ready,
    Reference,
    Reopened,
    ReopenIssue,
    ShowCard,
    Viewed,
)

HERE = Path("/r/home")
THEN = datetime.fromisoformat(LATER)
I1 = an_issue_value(id=I1_ID, title="Q", body="the body", created_at=OLD)
SHUT = an_issue_value(id=I1_ID, title="Q", body="the body", status="closed", close_reason="wontfix", created_at=OLD)
IA_SHUT = an_issue_value(id=IA_ID, title="Far", status="closed", close_reason="wontfix", created_at=OLD)
C1 = a_card(id=C1_ID, title="Work")


def _home(issue=SHUT) -> dict:
    return {"issues": ((HOME.id, issue),), "now": THEN}


@pytest.mark.parametrize("given, when, then", [
    pytest.param(_home(), ReopenIssue(HERE, I1_ID), Reopened(an_issue_detail(replace(SHUT, status="open", close_reason=None,
                 updated_at=LATER))), id="reopen clears the reason, stamped now, created_at kept (brd test_issues.py:28)"),
    pytest.param(_home(I1), ReopenIssue(HERE, I1_ID), Reopened(an_issue_detail(replace(I1, updated_at=LATER))),
                 id="reopening an open issue still stamps it"),
    pytest.param({**_home(), "current": None}, ReopenIssue(Path("/elsewhere"), I1_ID), Outside("/elsewhere"),
                 id="outside every project"),
    pytest.param({}, ReopenIssue(HERE, UNKNOWN), Absent(UNKNOWN), id="an unknown id"),
    pytest.param({"cards": ((HOME.id, C1),)}, ReopenIssue(HERE, C1_ID), Absent(C1_ID), id="a card id is no issue"),
    pytest.param({"issues": ((AWAY.id, IA_SHUT),)}, ReopenIssue(HERE, IA_ID), Elsewhere(IA_ID, AWAY),
                 id="another project's issue (brd test_project_scope.py:567 issue_reopen, test_cli.py:1217)"),
    pytest.param({**_home(), "cards": ((HOME.id, C1),), "refs": ((I1_ID, C1_ID, "explicit"),)}, ReopenIssue(HERE, I1_ID),
                 Reopened(an_issue_detail(replace(SHUT, status="open", close_reason=None, updated_at=LATER),
                                          refs=(Reference(C1_ID, "card", "Work", "explicit"),))),
                 id="the detail answers its references"),
])
def test_reopen_issue(given, when, then):
    assert controller(**given).reopen_issue(when) == then


def test_a_refused_reopen_of_another_projects_issue_leaves_it_closed():
    board = controller(issues=((AWAY.id, IA_SHUT),), now=THEN)
    board.reopen_issue(ReopenIssue(HERE, IA_ID))
    assert board.show(ShowCard(HERE, IA_ID)) == Viewed(a_viewed_detail(IA_SHUT, AWAY))


def test_a_reopened_issue_holds_the_card_back_again():
    board = controller(cards=((HOME.id, C1),), issues=((HOME.id, I1),), edges=((C1_ID, I1_ID),), now=THEN)
    board.close_issue(CloseIssue(HERE, I1_ID, "resolved"))
    released = board.show(ShowCard(HERE, C1_ID)).detail.status
    board.reopen_issue(ReopenIssue(HERE, I1_ID))
    shown = board.show(ShowCard(HERE, C1_ID)).detail
    assert (released, shown.status, shown.blockers, board.next_cards(NextCards(HERE, None, None))) == (
        "todo", "blocked", (Blocker(I1_ID, "issue", HOME, "Q", "open", False),), Ready(()))
