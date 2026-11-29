"""Use case: close an issue of the current project with a reason, releasing the cards it blocks."""
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import (
    AWAY,
    C1_ID,
    C2_ID,
    C3_ID,
    F1_ID,
    HOME,
    I1_ID,
    I2_ID,
    IA_ID,
    LATER,
    OLD,
    P1_ID,
    UNKNOWN,
    a_card,
    a_viewed_detail,
    an_issue_detail,
    an_issue_value,
)
from unlit.modules.board.contract import (
    Absent,
    BlockedCard,
    Blocker,
    Closed,
    CloseIssue,
    Elsewhere,
    Filed,
    ListIssues,
    NextCards,
    Outside,
    Ready,
    Reference,
    ShowCard,
    Unreasoned,
    UpdateCard,
    Viewed,
)
from unlit.modules.board.domain.status import CLOSE_REASONS

HERE = Path("/r/home")
THEN = datetime.fromisoformat(LATER)
I1 = an_issue_value(id=I1_ID, title="Q", body="the body", created_at=OLD)
SHUT = an_issue_value(id=I1_ID, title="Q", body="the body", status="closed", close_reason="wontfix", created_at=OLD)
I2 = an_issue_value(id=I2_ID, title="Other", created_at=LATER)
IA = an_issue_value(id=IA_ID, title="Far", created_at=OLD)
C1 = a_card(id=C1_ID, title="Work")
F1 = a_card(id=F1_ID, title="Far work")


def _home(issue=I1) -> dict:
    return {"issues": ((HOME.id, issue),), "now": THEN}


def _closed(issue, reason: str):
    return replace(issue, status="closed", close_reason=reason, updated_at=LATER)


@pytest.mark.parametrize("given, when, then", [
    pytest.param(_home(), CloseIssue(HERE, I1_ID, "resolved"), Closed(an_issue_detail(_closed(I1, "resolved"))),
                 id="the default reason resolved, stamped now, created_at, title and body kept (brd test_issues.py:27)"),
    pytest.param(_home(), CloseIssue(HERE, I1_ID, "wontfix"), Closed(an_issue_detail(_closed(I1, "wontfix"))),
                 id="wontfix (brd test_cli_issues.py:8)"),
    pytest.param(_home(), CloseIssue(HERE, I1_ID, "duplicate"), Closed(an_issue_detail(_closed(I1, "duplicate"))),
                 id="duplicate"),
    pytest.param(_home(SHUT), CloseIssue(HERE, I1_ID, "duplicate"), Closed(an_issue_detail(_closed(SHUT, "duplicate"))),
                 id="closing a closed issue overwrites the reason and stamps it"),
    pytest.param({**_home(), "cards": ((HOME.id, C1),), "edges": ((C1_ID, I1_ID),)}, CloseIssue(HERE, I1_ID, "resolved"),
                 Closed(an_issue_detail(_closed(I1, "resolved"), blocks=(BlockedCard(C1_ID, "Work"),))),
                 id="the cards it blocks are still listed"),
    pytest.param({**_home(), "current": None}, CloseIssue(Path("/elsewhere"), I1_ID, "meh"), Outside("/elsewhere"),
                 id="outside every project, before the reason"),
    pytest.param(_home(), CloseIssue(HERE, I1_ID, "meh"), Unreasoned("meh"),
                 id="a bad reason (brd test_issues.py:32, test_cli_issues.py:50)"),
    pytest.param(_home(), CloseIssue(HERE, I1_ID, ""), Unreasoned(""), id="an empty reason"),
    pytest.param({}, CloseIssue(HERE, UNKNOWN, "meh"), Unreasoned("meh"), id="a bad reason wins over an unknown id"),
    pytest.param({"issues": ((AWAY.id, IA),)}, CloseIssue(HERE, IA_ID, "meh"), Unreasoned("meh"),
                 id="a bad reason wins over a foreign id"),
    pytest.param({}, CloseIssue(HERE, UNKNOWN, "resolved"), Absent(UNKNOWN), id="an unknown id (brd test_cli_issues.py:49)"),
    pytest.param({"cards": ((HOME.id, C1),)}, CloseIssue(HERE, C1_ID, "resolved"), Absent(C1_ID), id="a card id is no issue"),
    pytest.param(_home(), CloseIssue(HERE, I1_ID[:8], "resolved"), Absent(I1_ID[:8]), id="a prefix is no id"),
    pytest.param({"issues": ((AWAY.id, IA),)}, CloseIssue(HERE, IA_ID, "resolved"), Elsewhere(IA_ID, AWAY),
                 id="another project's issue (brd test_project_scope.py:564 issue_close, test_cli.py:1216)"),
    pytest.param({**_home(), "cards": ((HOME.id, C1),), "refs": ((C1_ID, I1_ID, "explicit"),)}, CloseIssue(HERE, I1_ID, "resolved"),
                 Closed(an_issue_detail(_closed(I1, "resolved"), referenced_by=(Reference(C1_ID, "card", "Work", "explicit"),))),
                 id="the detail answers its references"),
])
def test_close_issue(given, when, then):
    assert controller(**given).close_issue(when) == then


def test_a_bad_reason_leaves_the_issue_unchanged():
    board = controller(**_home())
    board.close_issue(CloseIssue(HERE, I1_ID, "meh"))
    assert board.show(ShowCard(HERE, I1_ID)) == Viewed(a_viewed_detail(I1))


def test_a_refused_close_of_another_projects_issue_leaves_it_open_and_unstamped():
    board = controller(issues=((AWAY.id, IA),), now=THEN)
    board.close_issue(CloseIssue(HERE, IA_ID, "resolved"))
    assert board.show(ShowCard(HERE, IA_ID)) == Viewed(a_viewed_detail(IA, AWAY))


@pytest.mark.parametrize("reason", CLOSE_REASONS)
def test_closing_with_any_reason_releases_the_card_it_blocks(reason):
    board = controller(cards=((HOME.id, C1),), issues=((HOME.id, I1),), edges=((C1_ID, I1_ID),), now=THEN)
    before = (board.show(ShowCard(HERE, C1_ID)).detail.status, board.next_cards(NextCards(HERE, None, None)))
    board.close_issue(CloseIssue(HERE, I1_ID, reason))
    after = board.show(ShowCard(HERE, C1_ID)).detail
    assert (before, after.status, after.blockers, board.next_cards(NextCards(HERE, None, None))) == (
        ("blocked", Ready(())), "todo", (Blocker(I1_ID, "issue", HOME, "Q", "closed", True),), Ready((replace(after, rendered=None),)))


def test_closing_releases_a_card_of_another_project():
    board = controller(cards=((AWAY.id, F1),), issues=((HOME.id, I1),), edges=((F1_ID, I1_ID),), now=THEN)
    board.close_issue(CloseIssue(HERE, I1_ID, "resolved"))
    assert board.show(ShowCard(HERE, F1_ID)).detail.status == "todo"


def test_a_card_held_by_two_issues_stays_blocked_when_one_is_closed():
    board = controller(cards=((HOME.id, C1),), issues=((HOME.id, I1), (HOME.id, I2)), edges=((C1_ID, I1_ID), (C1_ID, I2_ID)),
                       now=THEN)
    board.close_issue(CloseIssue(HERE, I1_ID, "resolved"))
    shown = board.show(ShowCard(HERE, C1_ID)).detail
    assert (shown.status, shown.blockers) == ("blocked", (Blocker(I1_ID, "issue", HOME, "Q", "closed", True),
                                                         Blocker(I2_ID, "issue", HOME, "Other", "open", False)))


def test_a_closed_issue_is_listed_with_the_closed_and_left_out_of_the_open():
    board = controller(issues=((HOME.id, I1), (HOME.id, I2)), now=THEN)
    board.close_issue(CloseIssue(HERE, I1_ID, "wontfix"))
    closed, other = an_issue_detail(_closed(I1, "wontfix")), an_issue_detail(I2)
    lists = [board.list_issues(ListIssues(HERE, status)) for status in (None, "open", "closed")]
    assert lists == [Filed((closed, other)), Filed((other,)), Filed((closed,))]


def test_closing_the_issue_holding_a_storys_child_releases_the_storys_dependent_once_the_child_is_done():
    story = a_card(id=P1_ID, title="Story")
    done = a_card(id=C1_ID, title="Done child", status="done", parent_id=P1_ID)
    held = a_card(id=C2_ID, title="Held child", parent_id=P1_ID)
    dependent = a_card(id=C3_ID, title="Dependent")
    board = controller(cards=((HOME.id, story), (HOME.id, done), (HOME.id, held), (HOME.id, dependent)), issues=((HOME.id, I1),),
                       edges=((C2_ID, I1_ID), (C3_ID, P1_ID)), now=THEN)
    before = board.show(ShowCard(HERE, C3_ID)).detail.status
    board.close_issue(CloseIssue(HERE, I1_ID, "resolved"))
    closed_only = board.show(ShowCard(HERE, C3_ID)).detail.status
    board.update(UpdateCard(HERE, C2_ID, None, None, "done", None, False))
    assert (before, closed_only, board.show(ShowCard(HERE, C3_ID)).detail.status) == ("blocked", "blocked", "todo")
