"""Use case: list the current project's issues oldest first, optionally by stored status."""
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import AWAY, C1_ID, HOME, I1_ID, I2_ID, IA_ID, LATER, OLD, a_card, an_issue_detail, an_issue_value
from unlit.modules.board.contract import BlockedCard, Filed, Invalid, ListIssues, Outside, Reference

HERE = Path("/r/home")
I1 = an_issue_value(id=I1_ID, title="Older", created_at=OLD)
I2 = an_issue_value(id=I2_ID, title="Newer", created_at=LATER)
I2_CLOSED = an_issue_value(id=I2_ID, title="Closed", status="closed", close_reason="wontfix", created_at=LATER)
SAME_A = an_issue_value(id=I2_ID, title="First in", created_at=OLD)
SAME_B = an_issue_value(id=I1_ID, title="Second in", created_at=OLD)
IA = an_issue_value(id=IA_ID, title="Far", created_at=OLD)
C1 = a_card(id=C1_ID, title="Work")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, ListIssues(HERE, None), Filed(()), id="none"),
    pytest.param({"issues": ((HOME.id, I2), (HOME.id, I1))}, ListIssues(HERE, None),
                 Filed((an_issue_detail(I1), an_issue_detail(I2))), id="oldest first whatever the order given (brd test_issues.py:36)"),
    pytest.param({"issues": ((HOME.id, SAME_A), (HOME.id, SAME_B))}, ListIssues(HERE, None),
                 Filed((an_issue_detail(SAME_A), an_issue_detail(SAME_B))), id="equal times keep insertion order"),
    pytest.param({"issues": ((HOME.id, I1), (AWAY.id, IA))}, ListIssues(HERE, None), Filed((an_issue_detail(I1),)),
                 id="only this project's (brd test_project_scope.py:532, test_cli.py:1210)"),
    pytest.param({"issues": ((HOME.id, I1), (HOME.id, I2_CLOSED))}, ListIssues(HERE, "open"), Filed((an_issue_detail(I1),)),
                 id="open only"),
    pytest.param({"issues": ((HOME.id, I1), (HOME.id, I2_CLOSED))}, ListIssues(HERE, "closed"),
                 Filed((an_issue_detail(I2_CLOSED),)), id="closed only, with its reason"),
    pytest.param({"cards": ((HOME.id, C1),), "issues": ((HOME.id, I1),), "edges": ((C1_ID, I1_ID),)}, ListIssues(HERE, None),
                 Filed((an_issue_detail(I1, blocks=(BlockedCard(C1_ID, "Work"),)),)), id="the cards it blocks are listed"),
    pytest.param({"current": None}, ListIssues(Path("/elsewhere"), "opne"), Outside("/elsewhere"),
                 id="outside every project, before the status check"),
    pytest.param({"issues": ((HOME.id, I1),)}, ListIssues(HERE, "opne"), Invalid("opne"),
                 id="an unknown status (brd test_issues.py:118, test_cli_issues.py:72)"),
    pytest.param({"issues": ((HOME.id, I1),)}, ListIssues(HERE, ""), Invalid(""), id="an empty status is checked, not ignored"),
    pytest.param({"issues": ((HOME.id, I1),)}, ListIssues(HERE, "Open"), Invalid("Open"), id="case matters"),
    pytest.param({"cards": ((HOME.id, C1),), "issues": ((HOME.id, I1),), "refs": ((I1_ID, C1_ID, "explicit"), (C1_ID, I1_ID, "link"))},
                 ListIssues(HERE, None), Filed((an_issue_detail(I1, refs=(Reference(C1_ID, "card", "Work", "explicit"),),
                                                                referenced_by=(Reference(C1_ID, "card", "Work", "link"),)),)),
                 id="each issue answers its references both ways"),
])
def test_list_issues(given, when, then):
    assert controller(**given).list_issues(when) == then
