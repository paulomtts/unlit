"""Use case: edit the title or body of an issue of the current project."""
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
from unlit.modules.board.contract import Absent, Elsewhere, Outside, Reference, Revised, ShowCard, UpdateIssue, Viewed

HERE = Path("/r/home")
THEN = datetime.fromisoformat(LATER)
I1 = an_issue_value(id=I1_ID, title="Before", body="the body", created_at=OLD)
SHUT = an_issue_value(id=I1_ID, title="Before", status="closed", close_reason="duplicate", created_at=OLD)
IA = an_issue_value(id=IA_ID, title="Far", created_at=OLD)
C1 = a_card(id=C1_ID, title="Work")


def _home(issue=I1) -> dict:
    return {"issues": ((HOME.id, issue),), "now": THEN}


@pytest.mark.parametrize("given, when, then", [
    pytest.param(_home(), UpdateIssue(HERE, I1_ID, "Renamed", None), Revised(an_issue_detail(replace(I1, title="Renamed",
                 updated_at=LATER))), id="a new title, stamped now, created_at kept, body unchanged (brd test_cli_issues.py:7)"),
    pytest.param(_home(), UpdateIssue(HERE, I1_ID, None, "about it"), Revised(an_issue_detail(replace(I1, body="about it",
                 updated_at=LATER))), id="a new body (brd test_issues.py:44)"),
    pytest.param(_home(), UpdateIssue(HERE, I1_ID, None, ""), Revised(an_issue_detail(replace(I1, body="", updated_at=LATER))),
                 id="an empty body is written"),
    pytest.param(_home(), UpdateIssue(HERE, I1_ID, "", None), Revised(an_issue_detail(replace(I1, title="", updated_at=LATER))),
                 id="an empty title is written"),
    pytest.param(_home(), UpdateIssue(HERE, I1_ID, None, None), Revised(an_issue_detail(I1)), id="no field: nothing written"),
    pytest.param(_home(SHUT), UpdateIssue(HERE, I1_ID, "x", None), Revised(an_issue_detail(replace(SHUT, title="x",
                 updated_at=LATER))), id="a closed issue keeps its status and reason"),
    pytest.param({**_home(), "current": None}, UpdateIssue(Path("/elsewhere"), I1_ID, "x", None), Outside("/elsewhere"),
                 id="outside every project"),
    pytest.param({}, UpdateIssue(HERE, UNKNOWN, "x", None), Absent(UNKNOWN),
                 id="an unknown id (brd test_issues.py:21, test_project_scope.py:544)"),
    pytest.param({"cards": ((HOME.id, C1),)}, UpdateIssue(HERE, C1_ID, "x", None), Absent(C1_ID),
                 id="a card id is no issue (brd test_project_scope.py:544 p1)"),
    pytest.param(_home(), UpdateIssue(HERE, I1_ID[:8], "x", None), Absent(I1_ID[:8]), id="a prefix is no id"),
    pytest.param({"issues": ((AWAY.id, IA),)}, UpdateIssue(HERE, IA_ID, "x", None), Elsewhere(IA_ID, AWAY),
                 id="another project's issue (brd test_project_scope.py:550)"),
    pytest.param({"issues": ((AWAY.id, IA),)}, UpdateIssue(HERE, IA_ID, None, None), Elsewhere(IA_ID, AWAY),
                 id="another project's issue, no field (brd test_project_scope.py:555 issue_update_no_fields)"),
    pytest.param({**_home(), "cards": ((HOME.id, C1),), "refs": ((I1_ID, C1_ID, "explicit"),)}, UpdateIssue(HERE, I1_ID, "Renamed", None),
                 Revised(an_issue_detail(replace(I1, title="Renamed", updated_at=LATER),
                                         refs=(Reference(C1_ID, "card", "Work", "explicit"),))),
                 id="the detail answers its references"),
    pytest.param({**_home(), "cards": ((HOME.id, C1),)}, UpdateIssue(HERE, I1_ID, None, f"see [[{C1_ID}]]"),
                 Revised(an_issue_detail(replace(I1, body=f"see [[{C1_ID}]]", updated_at=LATER),
                                         refs=(Reference(C1_ID, "card", "Work", "link"),))),
                 id="a new body's links become its refs (brd test_issues.py:44)"),
    pytest.param({**_home(replace(I1, body=f"see [[{C1_ID}]]")), "cards": ((HOME.id, C1),)}, UpdateIssue(HERE, I1_ID, "Renamed", None),
                 Revised(an_issue_detail(replace(I1, title="Renamed", body=f"see [[{C1_ID}]]", updated_at=LATER))),
                 id="a title-only update reindexes nothing"),
])
def test_update_issue(given, when, then):
    assert controller(**given).update_issue(when) == then


def test_a_refused_update_of_another_projects_issue_writes_nothing():
    board = controller(issues=((AWAY.id, IA),))
    first = board.update_issue(UpdateIssue(HERE, IA_ID, "x", "y"))
    assert (first, board.update_issue(UpdateIssue(HERE, IA_ID, None, None)), board.show(ShowCard(HERE, IA_ID))) == (
        Elsewhere(IA_ID, AWAY), Elsewhere(IA_ID, AWAY), Viewed(a_viewed_detail(IA, AWAY)))


def test_after_a_refused_update_another_projects_issue_shows_unchanged():
    board = controller(issues=((AWAY.id, IA),))
    board.update_issue(UpdateIssue(HERE, IA_ID, "x", "y"))
    assert board.show(ShowCard(HERE, IA_ID)) == Viewed(a_viewed_detail(IA, AWAY))
