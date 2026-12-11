"""Use case: open an issue in the current project, optionally blocking cards of any project."""
from dataclasses import replace
from pathlib import Path

import pytest

from tests.modules.board.application.wired import ROOT, Wired, controller, wired
from tests.modules.board.builders import (
    AN_ID,
    AWAY,
    C1_ID,
    C2_ID,
    D1_DOC,
    D1_ID,
    DA_ID,
    F1_ID,
    GHOST,
    HOME,
    IA_ID,
    NOW,
    UNKNOWN,
    a_card,
    a_shown_detail,
    an_issue_detail,
    an_issue_value,
)
from unlit.modules.board.contract import (
    BlockedCard,
    Blocker,
    Filed,
    ListIssues,
    Missing,
    NextCards,
    Nowhere,
    Opened,
    OpenIssue,
    Outside,
    Ready,
    Reference,
    ShowCard,
    Shown,
)

HERE = ROOT
ELSEWHERE = Path("/elsewhere")
NEW = an_issue_value(id=str(AN_ID), title="Grammar ambiguity", body="details", created_at=NOW.isoformat())
Q = replace(NEW, title="q", body=None)
C1 = a_card(id=C1_ID, title="Work")
C2 = a_card(id=C2_ID, title="Other")
F1 = a_card(id=F1_ID, title="Far")
IA = an_issue_value(id=IA_ID, title="Far issue")
DA = (AWAY.id, DA_ID, "document", "Far notes", None)
TO_C1 = Reference(C1_ID, "card", "Work", "explicit")


def _stored_refs(wiring: Wired) -> dict[str, tuple[Reference, ...]]:
    refs = wiring.app.ports.board.refs
    return {**refs.outgoing_in(HOME.id), **refs.outgoing_in(AWAY.id)}


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, OpenIssue(HERE, "Grammar ambiguity", "details", ()), Opened(an_issue_detail(NEW)),
                 id="an issue with a body is open, stamped now, owned here (brd test_issues.py:15)"),
    pytest.param({}, OpenIssue(HERE, "t", None, ()), Opened(an_issue_detail(replace(NEW, title="t", body=None))),
                 id="no body is None"),
    pytest.param({}, OpenIssue(HERE, "", "", ()), Opened(an_issue_detail(replace(NEW, title="", body=""))),
                 id="an empty title and body are kept as given"),
    pytest.param({"cards": ((HOME.id, C1),)}, OpenIssue(HERE, "q", None, (C1_ID,)),
                 Opened(an_issue_detail(Q, blocks=(BlockedCard(C1_ID, "Work"),))), id="blocks a card (brd test_issues.py:51)"),
    pytest.param({"cards": ((AWAY.id, F1),)}, OpenIssue(HERE, "q", None, (F1_ID,)),
                 Opened(an_issue_detail(Q, HOME, (BlockedCard(F1_ID, "Far"),))),
                 id="blocks another project's card and is owned here (brd test_project_scope.py:399, test_cli.py:1119)"),
    pytest.param({"cards": ((HOME.id, C1), (HOME.id, C2))}, OpenIssue(HERE, "q", None, (C2_ID, C1_ID, C2_ID)),
                 Opened(an_issue_detail(Q, blocks=(BlockedCard(C1_ID, "Work"), BlockedCard(C2_ID, "Other")))),
                 id="repeated ids kept once, ascending by id (brd test_issues.py:110)"),
    pytest.param({"cards": ((HOME.id, C1),)}, OpenIssue(ELSEWHERE, "q", None, (C1_ID,)), Outside("/elsewhere"),
                 id="outside every project"),
    pytest.param({}, OpenIssue(ELSEWHERE, "q", None, (GHOST,)), Outside("/elsewhere"),
                 id="outside wins over a bad id"),
    pytest.param({}, OpenIssue(HERE, "q", None, (GHOST,)), Missing(GHOST),
                 id="an unknown id (brd test_cli_issues.py:52, test_issues.py:58)"),
    pytest.param({"cards": ((HOME.id, C1),), "issues": ((AWAY.id, IA),)}, OpenIssue(HERE, "q", None, (C1_ID, IA_ID)),
                 Missing(IA_ID), id="an issue id is no card (brd test_project_scope.py:420 foreign_issue)"),
    pytest.param({"cards": ((HOME.id, C1),), "others": (D1_DOC,)}, OpenIssue(HERE, "q", None, (C1_ID, D1_ID)), Missing(D1_ID),
                 id="a document id is no card (brd test_project_scope.py:420 foreign_document)"),
    pytest.param({}, OpenIssue(HERE, "q", None, (GHOST, UNKNOWN)), Missing(GHOST), id="the first bad id is named"),
    pytest.param({"cards": ((HOME.id, C1),)}, OpenIssue(HERE, "q", None, (C1_ID[:8],)), Missing(C1_ID[:8]),
                 id="a prefix is no id"),
    pytest.param({}, OpenIssue(HERE, "q", None, ("",)), Missing(""), id="an empty id is no card"),
    pytest.param({"cards": ((HOME.id, C2),)}, OpenIssue(HERE, "q", None, (), (C2_ID, C2_ID)),
                 Opened(an_issue_detail(Q, refs=(Reference(C2_ID, "card", "Other", "explicit"),))),
                 id="a ref given twice is stored once (brd test_issues.py:110)"),
    pytest.param({"cards": ((HOME.id, C1),), "others": (DA,)}, OpenIssue(HERE, "q", None, (), (DA_ID, C1_ID)),
                 Opened(an_issue_detail(Q, refs=(TO_C1, Reference(DA_ID, "document", "Far notes", "explicit")))),
                 id="refs of any project and kind, ordered by id, not as given (brd test_project_scope.py:891)"),
    pytest.param({"cards": ((HOME.id, C1),)}, OpenIssue(HERE, "q", None, (C1_ID,), (C1_ID,)),
                 Opened(an_issue_detail(Q, blocks=(BlockedCard(C1_ID, "Work"),), refs=(TO_C1,))),
                 id="one card both referenced and blocked (brd test_issues.py:51)"),
    pytest.param({}, OpenIssue(HERE, "q", None, (), ("nope",)), Nowhere("nope"), id="a ref that is no entity (brd test_issues.py:58)"),
    pytest.param({}, OpenIssue(HERE, "q", None, ("nope",), ("nope",)), Nowhere("nope"), id="refs are checked before blocks"),
    pytest.param({"cards": ((HOME.id, C1),)}, OpenIssue(HERE, "q", None, (), (C1_ID, "nope")), Nowhere("nope"),
                 id="the first missing ref is named (brd test_project_scope.py:896)"),
    pytest.param({"cards": ((HOME.id, C1),)}, OpenIssue(HERE, "q", None, (), (C1_ID[:8],)), Nowhere(C1_ID[:8]), id="a ref prefix is no id"),
    pytest.param({}, OpenIssue(ELSEWHERE, "q", None, (), ("nope",)), Outside("/elsewhere"),
                 id="outside wins over a bad ref"),
    pytest.param({"cards": ((HOME.id, C1),)}, OpenIssue(HERE, "Grammar ambiguity", f"about [[{C1_ID}]]", ()),
                 Opened(an_issue_detail(replace(NEW, body=f"about [[{C1_ID}]]"), refs=(Reference(C1_ID, "card", "Work", "link"),))),
                 id="a body's link is the issue's reference (brd issues.py:103)"),
    pytest.param({"cards": ((HOME.id, C1),)}, OpenIssue(HERE, "Grammar ambiguity", f"about [[{C1_ID}]]", (), (C1_ID,)),
                 Opened(an_issue_detail(replace(NEW, body=f"about [[{C1_ID}]]"),
                                        refs=(Reference(C1_ID, "card", "Work", "explicit"), Reference(C1_ID, "card", "Work", "link")))),
                 id="an explicit and a link reference to one card, side by side"),
])
def test_open_issue(given, when, then):
    assert controller(**given).open_issue(when) == then


def test_a_refused_open_writes_nothing():
    board = controller(cards=((HOME.id, C1),), issues=((AWAY.id, IA),))
    board.open_issue(OpenIssue(HERE, "q", None, (C1_ID, GHOST)))
    shown = (board.show(ShowCard(HERE, C1_ID)), board.show(ShowCard(HERE, str(AN_ID))))
    assert shown == (Shown(a_shown_detail(C1)), Missing(str(AN_ID)))


def test_an_opened_issue_holds_back_the_card_it_blocks():
    board = controller(cards=((HOME.id, C1),))
    board.open_issue(OpenIssue(HERE, "q", None, (C1_ID,)))
    held = Shown(a_shown_detail(C1, status="blocked", blockers=(Blocker(str(AN_ID), "issue", HOME, "q", "open", False),)))
    assert (board.show(ShowCard(HERE, C1_ID)), board.next_cards(NextCards(HERE, None, None))) == (held, Ready(()))


def test_a_refused_open_lists_no_issue():
    board = controller(cards=((HOME.id, C1),))
    board.open_issue(OpenIssue(HERE, "q", None, (C1_ID, GHOST)))
    assert board.list_issues(ListIssues(HERE, None)) == Filed(())


def test_a_refused_ref_writes_no_issue_and_no_reference():
    wiring = wired(cards=((HOME.id, C1),), refs=((C1_ID, GHOST, "link"),))
    wiring.board.open_issue(OpenIssue(HERE, "q", None, (C1_ID,), (C1_ID, "nope")))
    shown = wiring.board.show(ShowCard(HERE, C1_ID))
    to_ghost = Reference(GHOST, None, None, "link")
    stored = (_stored_refs(wiring), wiring.app.ports.board.refs.outgoing(str(AN_ID)))
    assert (wiring.board.list_issues(ListIssues(HERE, None)), stored, shown) == (
        Filed(()), ({C1_ID: (to_ghost,)}, ()), Shown(a_shown_detail(C1, refs=(to_ghost,))))


def test_an_opened_issue_is_in_its_targets_referenced_by():
    board = controller(cards=((HOME.id, C1),))
    board.open_issue(OpenIssue(HERE, "q", None, (), (C1_ID,)))
    assert board.show(ShowCard(HERE, C1_ID)) == Shown(a_shown_detail(C1, referenced_by=(Reference(str(AN_ID), "issue", "q", "explicit"),)))
