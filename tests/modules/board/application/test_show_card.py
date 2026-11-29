"""Use case: show a card, whichever project owns it."""
from dataclasses import replace
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import AWAY, C1_ID, F1_ID, GHOST, GONE, HOME, I1_ID, I2_ID, K1_ID, K2_ID, a_card, a_detail
from unlit.modules.board.contract import Blocker, Missing, Outside, ShowCard, Shown

HERE = Path("/r/home")
C1 = a_card(id=C1_ID, title="Card")
K1 = a_card(id=K1_ID, title="Older child", parent_id=C1_ID, created_at="2026-02-01T00:00:00+00:00")
K2 = a_card(id=K2_ID, title="Newer child", parent_id=C1_ID, created_at="2026-03-01T00:00:00+00:00")
F1 = a_card(id=F1_ID, title="Far")
FAMILY = ((HOME.id, C1), (HOME.id, K2), (HOME.id, K1))
ISSUES = ((AWAY.id, I1_ID, "issue", "Open one", "open"), (HOME.id, I2_ID, "issue", "Closed one", "closed"))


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
    pytest.param({}, ShowCard(HERE, "nope"), Missing("nope"), id="an unknown id is missing (brd test_cli.py:452)"),
    pytest.param({"cards": ((HOME.id, C1),)}, ShowCard(HERE, C1_ID[:8]), Missing(C1_ID[:8]),
                 id="an id is matched exactly, never by prefix"),
    pytest.param({"cards": ((HOME.id, C1),), "current": None}, ShowCard(Path("/elsewhere"), C1_ID), Outside("/elsewhere"),
                 id="outside every project even a known card is refused (brd test_cli.py:395)"),
])
def test_show_card(given, when, then):
    assert controller(**given).show(when) == then
