"""Use case: show a card, whichever project owns it."""
from dataclasses import replace
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import (
    AWAY,
    C1_ID,
    D1_DOC,
    D1_ID,
    F1_ID,
    GHOST,
    GONE,
    HOME,
    I1_ID,
    I2_ID,
    IA_ID,
    K1_ID,
    K2_ID,
    LATER,
    M1_ID,
    M2_ID,
    MA_ID,
    a_card,
    a_comment,
    a_detail,
    an_issue_detail,
    an_issue_value,
)
from unlit.modules.board.contract import BlockedCard, Blocker, Missing, Outside, ShowCard, Shown, Viewed

HERE = Path("/r/home")
C1 = a_card(id=C1_ID, title="Card")
K1 = a_card(id=K1_ID, title="Older child", parent_id=C1_ID, created_at="2026-02-01T00:00:00+00:00")
K2 = a_card(id=K2_ID, title="Newer child", parent_id=C1_ID, created_at="2026-03-01T00:00:00+00:00")
F1 = a_card(id=F1_ID, title="Far")
FAMILY = ((HOME.id, C1), (HOME.id, K2), (HOME.id, K1))
ISSUES = ((AWAY.id, I1_ID, "issue", "Open one", "open"), (HOME.id, I2_ID, "issue", "Closed one", "closed"))
I1_HOME = an_issue_value(id=I1_ID, title="Mine", body="b")
IA = an_issue_value(id=IA_ID, title="Theirs")
EARLY = a_comment(id=M1_ID, body="early")
LATE = a_comment(id=M2_ID, body="late", created_at=LATER)
ON_F1 = a_comment(id=MA_ID, entity_id=F1_ID, body="there")
ON_I1 = a_comment(id=M1_ID, entity_id=I1_ID, body="q")
ON_IA = a_comment(id=MA_ID, entity_id=IA_ID, body="far q")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"cards": ((HOME.id, C1),)}, ShowCard(HERE, C1_ID), Shown(a_detail(C1, (), HOME)),
                 id="a card of this project is shown with its owner (brd test_cli.py:416)"),
    pytest.param({"cards": FAMILY}, ShowCard(HERE, C1_ID), Shown(a_detail(C1, (K1_ID, K2_ID), HOME)),
                 id="its children are listed oldest first (brd test_cli.py:430)"),
    pytest.param({"cards": FAMILY}, ShowCard(HERE, K1_ID), Shown(a_detail(K1, (), HOME)),
                 id="a child names its parent and has no children"),
    pytest.param({"cards": ((AWAY.id, F1),)}, ShowCard(HERE, F1_ID), Shown(a_detail(F1, (), AWAY)),
                 id="a card of another project is shown with that owner (brd test_cli.py:1198)"),
    pytest.param({"cards": ((HOME.id, replace(C1, status="in_progress")),)}, ShowCard(HERE, C1_ID),
                 Shown(a_detail(replace(C1, status="in_progress"), (), HOME)), id="a stored status is shown as it is"),
    pytest.param({"cards": ((HOME.id, C1),), "edges": ((C1_ID, GHOST),)}, ShowCard(HERE, C1_ID),
                 Shown(a_detail(C1, status="blocked", blockers=(GONE,))),
                 id="a blocker that is not found blocks (brd test_cli.py:1128)"),
    pytest.param({"cards": ((AWAY.id, F1), (HOME.id, C1)), "edges": ((F1_ID, C1_ID),)}, ShowCard(HERE, F1_ID),
                 Shown(a_detail(F1, (), AWAY, "blocked", (Blocker(C1_ID, "card", HOME, "Card", "todo", False),))),
                 id="a card of another project shows its own blockers (brd test_cli.py:963)"),
    pytest.param({"cards": FAMILY, "edges": ((C1_ID, GHOST),)}, ShowCard(HERE, K1_ID), Shown(a_detail(K1, status="blocked")),
                 id="a child of a blocked parent reads blocked"),
    pytest.param({"cards": ((HOME.id, C1),), "edges": ((C1_ID, I2_ID), (C1_ID, I1_ID)), "others": ISSUES}, ShowCard(HERE, C1_ID),
                 Shown(a_detail(C1, status="blocked", blockers=(Blocker(I1_ID, "issue", AWAY, "Open one", "open", False),
                                                                 Blocker(I2_ID, "issue", HOME, "Closed one", "closed", True)))),
                 id="an open and a closed issue, ascending by id"),
    pytest.param({"cards": ((HOME.id, replace(C1, status="done")),), "edges": ((C1_ID, GHOST),)}, ShowCard(HERE, C1_ID),
                 Shown(a_detail(replace(C1, status="done"), blockers=(GONE,))), id="a done card reads done whatever blocks it"),
    pytest.param({"issues": ((HOME.id, I1_HOME),)}, ShowCard(HERE, I1_ID), Viewed(an_issue_detail(I1_HOME)),
                 id="an issue of this project is viewed with its owner"),
    pytest.param({"issues": ((AWAY.id, IA),)}, ShowCard(HERE, IA_ID), Viewed(an_issue_detail(IA, AWAY)),
                 id="another project's issue, show is global (brd test_project_scope.py:572)"),
    pytest.param({"cards": ((AWAY.id, F1), (HOME.id, C1)), "issues": ((HOME.id, I1_HOME),), "edges": ((F1_ID, I1_ID), (C1_ID, I1_ID))},
                 ShowCard(HERE, I1_ID), Viewed(an_issue_detail(I1_HOME, blocks=(BlockedCard(C1_ID, "Card"), BlockedCard(F1_ID, "Far")))),
                 id="an issue with the cards it blocks, ascending by id"),
    pytest.param({"others": (D1_DOC,)}, ShowCard(HERE, D1_ID), Missing(D1_ID), id="a document id stays missing"),
    pytest.param({"issues": ((HOME.id, I1_HOME),), "current": None}, ShowCard(Path("/elsewhere"), I1_ID), Outside("/elsewhere"),
                 id="outside every project even a known issue is refused"),
    pytest.param({}, ShowCard(HERE, "nope"), Missing("nope"), id="an unknown id is missing (brd test_cli.py:452)"),
    pytest.param({"cards": ((HOME.id, C1),)}, ShowCard(HERE, C1_ID[:8]), Missing(C1_ID[:8]),
                 id="an id is matched exactly, never by prefix"),
    pytest.param({"cards": ((HOME.id, C1),), "current": None}, ShowCard(Path("/elsewhere"), C1_ID), Outside("/elsewhere"),
                 id="outside every project even a known card is refused (brd test_cli.py:395)"),
    pytest.param({"cards": ((HOME.id, C1),), "comments": (LATE, EARLY)}, ShowCard(HERE, C1_ID),
                 Shown(a_detail(C1, comments=(EARLY, LATE))), id="a card's comments, oldest first"),
    pytest.param({"cards": ((AWAY.id, F1),), "comments": (ON_F1,)}, ShowCard(HERE, F1_ID), Shown(a_detail(F1, (), AWAY, comments=(ON_F1,))),
                 id="another project's card shows its comments (brd test_project_scope.py:937)"),
    pytest.param({"issues": ((HOME.id, I1_HOME),), "comments": (ON_I1,)}, ShowCard(HERE, I1_ID),
                 Viewed(an_issue_detail(I1_HOME, comments=(ON_I1,))), id="an issue's comments"),
    pytest.param({"issues": ((AWAY.id, IA),), "comments": (ON_IA,)}, ShowCard(HERE, IA_ID),
                 Viewed(an_issue_detail(IA, AWAY, comments=(ON_IA,))), id="another project's issue shows its comments"),
])
def test_show_card(given, when, then):
    assert controller(**given).show(when) == then
