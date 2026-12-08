"""Use case: list the cards of the current project, optionally filtered."""
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import (
    AWAY,
    C1_ID,
    C2_ID,
    F1_ID,
    G1_ID,
    GHOST,
    HOME,
    K1_ID,
    K2_ID,
    LATER,
    M1_ID,
    M2_ID,
    MA_ID,
    P1_ID,
    UNKNOWN,
    a_card,
    a_comment,
    a_detail,
)
from unlit.modules.board.contract import Blocker, Card, CardDetail, ListCards, Listed, Outside, Reference

HERE = Path("/r/home")
C1 = a_card(id=C1_ID, title="Earlier")
C2 = a_card(id=C2_ID, title="Later", created_at=LATER)
C1_DONE = a_card(id=C1_ID, title="Earlier", status="done")
C2_DONE = a_card(id=C2_ID, title="Later", status="done", created_at=LATER)
P1 = a_card(id=P1_ID, title="Parent")
K1 = a_card(id=K1_ID, title="Older child", parent_id=P1_ID, created_at="2026-03-01T00:00:00+00:00")
K2 = a_card(id=K2_ID, title="Newer child", parent_id=P1_ID, created_at="2026-04-01T00:00:00+00:00")
K2_DONE = a_card(id=K2_ID, title="Newer child", status="done", parent_id=P1_ID, created_at="2026-04-01T00:00:00+00:00")
F1 = a_card(id=F1_ID, title="Far")
EARLIER = Blocker(C1_ID, "card", HOME, "Earlier", "todo", False)
EARLIER_DONE = Blocker(C1_ID, "card", HOME, "Earlier", "done", True)
G1 = a_card(id=G1_ID, title="Grandchild", parent_id=K1_ID, created_at="2026-05-01T00:00:00+00:00")
ON_P1 = a_comment(id=M1_ID, entity_id=P1_ID, body="on the parent")
ON_K1 = a_comment(id=M2_ID, entity_id=K1_ID, body="first on the child")
ON_K1_AGAIN = a_comment(id=MA_ID, entity_id=K1_ID, body="again", created_at=LATER)
CROSSED_REFS = ((P1_ID, K1_ID, "link"), (P1_ID, K1_ID, "explicit"), (P1_ID, GHOST, "explicit"), (F1_ID, K2_ID, "explicit"))
K1_DETAIL = a_detail(K1, (G1_ID,), comments=(ON_K1, ON_K1_AGAIN),
                     referenced_by=(Reference(P1_ID, "card", "Parent", "explicit"), Reference(P1_ID, "card", "Parent", "link")))
K2_DETAIL = a_detail(K2, referenced_by=(Reference(F1_ID, "card", "Far", "explicit"),))


def _home(*cards: Card) -> tuple[tuple[str, Card], ...]:
    return tuple((HOME.id, card) for card in cards)


def _d(card: Card, children: tuple[str, ...] = ()) -> CardDetail:
    return a_detail(card, children)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"cards": _home(C2, C1)}, ListCards(HERE, None, None), Listed((_d(C1), _d(C2))),
                 id="all of this project's cards oldest first (brd test_cli.py:460, test_db.py:647)"),
    pytest.param({"cards": _home(P1, K1)}, ListCards(HERE, None, None), Listed((_d(P1, (K1_ID,)), _d(K1))),
                 id="children are listed with no parent filter and each names its children (brd test_cli.py:470)"),
    pytest.param({"cards": _home(P1, K2, K1, C1)}, ListCards(HERE, None, P1_ID), Listed((_d(K1), _d(K2))),
                 id="filtered by parent (brd test_cli.py:480, test_db.py:609)"),
    pytest.param({"cards": _home(C1, C2_DONE)}, ListCards(HERE, "done", None), Listed((_d(C2_DONE),)),
                 id="filtered by stored status (brd test_cli.py:490, test_db.py:602)"),
    pytest.param({"cards": _home(P1, K1, K2_DONE, C1_DONE)}, ListCards(HERE, "done", P1_ID), Listed((_d(K2_DONE),)),
                 id="both filters apply"),
    pytest.param({"cards": _home(C1)}, ListCards(HERE, "done", None), Listed(()), id="a status nothing has (brd test_cli.py:505)"),
    pytest.param({"cards": _home(C1)}, ListCards(HERE, "blocked", None), Listed(()), id="blocked is never stored"),
    pytest.param({"cards": _home(C1)}, ListCards(HERE, "bogus", None), Listed(()), id="an unknown status is not refused"),
    pytest.param({"cards": _home(C1)}, ListCards(HERE, None, UNKNOWN), Listed(()), id="an unknown parent is not refused"),
    pytest.param({"cards": _home(C1)}, ListCards(HERE, None, ""), Listed(()), id="an empty parent id matches no card"),
    pytest.param({"cards": ((AWAY.id, F1), *_home(C1))}, ListCards(HERE, None, F1_ID), Listed(()),
                 id="a parent of another project answers nothing (brd test_project_scope.py:432)"),
    pytest.param({"cards": (*_home(C1), (AWAY.id, F1))}, ListCards(HERE, None, None), Listed((_d(C1),)),
                 id="another project's cards are left out (brd test_project_scope.py:425, test_cli.py:1183)"),
    pytest.param({"cards": _home(C1, C2), "edges": ((C2_ID, C1_ID),)}, ListCards(HERE, None, None),
                 Listed((_d(C1), a_detail(C2, status="blocked", blockers=(EARLIER,)))),
                 id="a blocked card is listed with its derived status and its blockers (brd test_cli.py:1077)"),
    pytest.param({"cards": _home(C1, C2), "edges": ((C2_ID, C1_ID),)}, ListCards(HERE, "todo", None),
                 Listed((_d(C1), a_detail(C2, status="blocked", blockers=(EARLIER,)))),
                 id="the filter reads the stored todo and the answer shows blocked"),
    pytest.param({"cards": _home(C1_DONE, C2), "edges": ((C2_ID, C1_ID),)}, ListCards(HERE, None, None),
                 Listed((_d(C1_DONE), a_detail(C2, blockers=(EARLIER_DONE,)))),
                 id="a done blocker releases the card it blocks (brd test_cli.py:1104)"),
    pytest.param({}, ListCards(HERE, None, None), Listed(()), id="an empty board"),
    pytest.param({"cards": _home(C1), "current": None}, ListCards(Path("/elsewhere"), None, None), Outside("/elsewhere"),
                 id="outside every project (brd test_cli.py:395)"),
    pytest.param({"cards": _home(C1, C2), "refs": ((C1_ID, C2_ID, "explicit"),)}, ListCards(HERE, None, None),
                 Listed((a_detail(C1, refs=(Reference(C2_ID, "card", "Later", "explicit"),)),
                         a_detail(C2, referenced_by=(Reference(C1_ID, "card", "Earlier", "explicit"),)))),
                 id="each detail answers its references both ways"),
    pytest.param({"cards": (*_home(P1, K1, K2, G1), (AWAY.id, F1)), "comments": (ON_P1, ON_K1, ON_K1_AGAIN),
                  "refs": CROSSED_REFS},
                 ListCards(HERE, None, None),
                 Listed((a_detail(P1, (K1_ID, K2_ID), comments=(ON_P1,),
                                  refs=(Reference(GHOST, None, None, "explicit"), Reference(K1_ID, "card", "Older child", "explicit"),
                                        Reference(K1_ID, "card", "Older child", "link"))),
                         K1_DETAIL, K2_DETAIL, a_detail(G1))),
                 id="listing several cards gives each exactly its own children, comments, refs and referenced_by"),
    pytest.param({"cards": (*_home(P1, K1, K2, G1), (AWAY.id, F1)), "comments": (ON_P1, ON_K1, ON_K1_AGAIN),
                  "refs": CROSSED_REFS},
                 ListCards(HERE, None, P1_ID), Listed((K1_DETAIL, K2_DETAIL)),
                 id="a filtered list gives each listed card exactly its own data"),
])
def test_list_cards(given, when, then):
    assert controller(**given).list_cards(when) == then
