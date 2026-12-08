"""Use case: list the current project's cards that are ready to work on, across the board or under one of its cards."""
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import (
    AWAY,
    C1_ID,
    C2_ID,
    C3_ID,
    F1_ID,
    G1_ID,
    GHOST,
    HOME,
    I1_ID,
    I1_OPEN,
    K1_ID,
    K2_ID,
    LATER,
    M1_ID,
    M2_ID,
    OLD,
    P1_ID,
    UNKNOWN,
    a_card,
    a_comment,
    a_detail,
)
from unlit.modules.board.contract import Card, CardDetail, Foreign, Missing, NextCards, Outside, Ready, Reference

HERE = Path("/r/home")
C1 = a_card(id=C1_ID, title="First", created_at=OLD)
C2 = a_card(id=C2_ID, title="Second", created_at=LATER)
C3 = a_card(id=C3_ID, title="Third", created_at="2026-03-01T00:00:00+00:00")
P1 = a_card(id=P1_ID, title="Parent", created_at="2026-04-01T00:00:00+00:00")
K1 = a_card(id=K1_ID, title="Older child", parent_id=P1_ID, created_at="2026-05-01T00:00:00+00:00")
K2 = a_card(id=K2_ID, title="Newer child", parent_id=P1_ID, created_at="2026-06-01T00:00:00+00:00")
G1 = a_card(id=G1_ID, title="Grandchild", parent_id=K1_ID, created_at="2026-07-01T00:00:00+00:00")
F1 = a_card(id=F1_ID, title="Far")
ON_C1 = a_comment(id=M1_ID, entity_id=C1_ID, body="on the first")
ON_C2 = a_comment(id=M2_ID, entity_id=C2_ID, body="on the second")
OWN_DATA = {"cards": (*((HOME.id, card) for card in (C1, C2)), (AWAY.id, F1)), "comments": (ON_C1, ON_C2),
            "refs": ((C1_ID, C2_ID, "explicit"), (C2_ID, GHOST, "link"), (F1_ID, C1_ID, "explicit"))}
C1_OWN = a_detail(C1, comments=(ON_C1,), refs=(Reference(C2_ID, "card", "Second", "explicit"),),
                  referenced_by=(Reference(F1_ID, "card", "Far", "explicit"),))
C2_OWN = a_detail(C2, comments=(ON_C2,), refs=(Reference(GHOST, None, None, "link"),),
                  referenced_by=(Reference(C1_ID, "card", "First", "explicit"),))


def _home(*cards: Card) -> tuple[tuple[str, Card], ...]:
    return tuple((HOME.id, card) for card in cards)


def _d(card: Card, children: tuple[str, ...] = ()) -> CardDetail:
    return a_detail(card, children)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, NextCards(HERE, None, None), Ready(()), id="an empty board"),
    pytest.param({"cards": _home(C2, C1)}, NextCards(HERE, None, None), Ready((_d(C1), _d(C2))),
                 id="ready cards oldest first as details (brd test_cli.py:732)"),
    pytest.param({"cards": _home(C1, C2, C3), "edges": ((C1_ID, C2_ID),)}, NextCards(HERE, 1, None), Ready((_d(C2),)),
                 id="a limit after the filter (brd test_cli.py:744, test_core.py:471)"),
    pytest.param({"cards": _home(C1, C2)}, NextCards(HERE, 0, None), Ready(()), id="a limit of zero (brd test_core.py:528)"),
    pytest.param({"cards": _home(C1)}, NextCards(HERE, 5, None), Ready((_d(C1),)), id="a limit above the count"),
    pytest.param({"cards": _home(C1, C2, C3)}, NextCards(HERE, -1, None), Ready((_d(C1), _d(C2))),
                 id="a negative limit drops from the end"),
    pytest.param({"cards": _home(C1, C2, C3)}, NextCards(HERE, -5, None), Ready(()),
                 id="a negative limit past the count answers nothing"),
    pytest.param({"cards": _home(C1, C2), "edges": ((C1_ID, GHOST),)}, NextCards(HERE, None, None), Ready((_d(C2),)),
                 id="a blocked card is left out"),
    pytest.param({"cards": _home(P1, K1, G1)}, NextCards(HERE, None, None), Ready((_d(G1),)),
                 id="the whole board answers leaves only"),
    pytest.param({"cards": _home(P1, K1, K2), "edges": ((K2_ID, K1_ID),)}, NextCards(HERE, None, P1_ID), Ready((_d(K1),)),
                 id="ready direct children (brd test_cli.py:770)"),
    pytest.param({"cards": _home(P1, K1, G1)}, NextCards(HERE, None, P1_ID), Ready((_d(K1, (G1_ID,)),)),
                 id="a ready child with children names them"),
    pytest.param({"cards": _home(P1, K1, K2)}, NextCards(HERE, 1, P1_ID), Ready((_d(K1),)), id="a limit applies to --parent too"),
    pytest.param({"cards": _home(C1, P1, K1, K2)}, NextCards(HERE, -1, P1_ID), Ready((_d(K1),)),
                 id="a negative limit drops from the end under --parent too"),
    pytest.param({"cards": _home(P1, K1, K2), "edges": ((K1_ID, GHOST),)}, NextCards(HERE, None, P1_ID), Ready((_d(K2),)),
                 id="a child blocked by a blocker not found is left out under --parent"),
    pytest.param({"cards": (*_home(C1), (AWAY.id, F1))}, NextCards(HERE, None, None), Ready((_d(C1),)),
                 id="another project's cards are left out (brd test_project_scope.py:437, test_cli.py:1183)"),
    pytest.param({"cards": _home(C1), "current": None}, NextCards(Path("/elsewhere"), None, UNKNOWN), Outside("/elsewhere"),
                 id="outside every project, before any other check (brd test_cli.py:395)"),
    pytest.param({"cards": _home(C1)}, NextCards(HERE, None, UNKNOWN), Missing(UNKNOWN),
                 id="an unknown parent (brd test_core.py:573, test_cli.py:792)"),
    pytest.param({"cards": _home(C1)}, NextCards(HERE, None, C1_ID[:8]), Missing(C1_ID[:8]), id="a parent id matched exactly"),
    pytest.param({"cards": _home(C1)}, NextCards(HERE, None, ""), Missing(""), id="an empty parent id is checked"),
    pytest.param({"others": (I1_OPEN,)}, NextCards(HERE, None, I1_ID), Missing(I1_ID), id="an issue id is no parent"),
    pytest.param({"cards": ((AWAY.id, F1),)}, NextCards(HERE, None, F1_ID), Foreign(F1_ID, AWAY),
                 id="a parent of another project names its owner (brd test_project_scope.py:262, test_cli.py:1193)"),
    pytest.param({"cards": _home(C1), "refs": ((C1_ID, GHOST, "explicit"),)}, NextCards(HERE, None, None),
                 Ready((a_detail(C1, refs=(Reference(GHOST, None, None, "explicit"),)),)),
                 id="a ready card answers its references, one to no entity does not hold it back"),
    pytest.param(OWN_DATA, NextCards(HERE, None, None), Ready((C1_OWN, C2_OWN)),
                 id="each ready card answers exactly its own comments and references"),
    pytest.param(OWN_DATA, NextCards(HERE, 1, None), Ready((C1_OWN,)),
                 id="a limit keeps the first ready card with its own data"),
])
def test_next_cards(given, when, then):
    assert controller(**given).next_cards(when) == then
