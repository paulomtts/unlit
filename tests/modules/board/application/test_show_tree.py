"""Use case: show the current project's cards as trees, from its parentless cards or from one of its cards."""
from dataclasses import replace
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import (
    AWAY,
    C1_ID,
    C2_ID,
    F1_ID,
    GHOST,
    GONE,
    HOME,
    I1_ID,
    I1_OPEN,
    K1_ID,
    LATER,
    OLD,
    P1_ID,
    UNKNOWN,
    a_card,
)
from unlit.modules.board.contract import Blocker, Card, CardTree, Foreign, Grown, Missing, Outside, ShowTree

HERE = Path("/r/home")
C1 = a_card(id=C1_ID, title="First", created_at=OLD)
C2 = a_card(id=C2_ID, title="Second", created_at=LATER)
P1 = a_card(id=P1_ID, title="Parent", created_at="2026-03-01T00:00:00+00:00")
K1 = a_card(id=K1_ID, title="Child", parent_id=P1_ID, created_at="2026-04-01T00:00:00+00:00")
F1 = a_card(id=F1_ID, title="Far")
C1_FULL = replace(a_card(id=C1_ID, title="First", description="the details", created_at=OLD), updated_at=LATER)
BY_C2 = Blocker(C2_ID, "card", HOME, "Second", "todo", False)
BY_F1 = Blocker(F1_ID, "card", AWAY, "Far", "todo", False)
BY_I1 = Blocker(I1_ID, "issue", AWAY, "An issue", "open", False)


def _home(*cards: Card) -> tuple[tuple[str, Card], ...]:
    return tuple((HOME.id, card) for card in cards)


def _n(card: Card, *children: CardTree, status: str | None = None, blockers: tuple[Blocker, ...] = ()) -> CardTree:
    return CardTree(card=card, status=card.status if status is None else status, blockers=blockers, children=children)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, ShowTree(HERE, None), Grown(()), id="an empty board (brd test_output.py:73)"),
    pytest.param({"cards": _home(K1, P1, C2, C1)}, ShowTree(HERE, None), Grown((_n(C1), _n(C2), _n(P1, _n(K1)))),
                 id="the whole board, roots oldest first (brd test_core.py:507, test_cli.py:638)"),
    pytest.param({"cards": _home(P1, K1, C1)}, ShowTree(HERE, P1_ID), Grown((_n(P1, _n(K1)),)),
                 id="a rooted tree (brd test_cli.py:651)"),
    pytest.param({"cards": _home(P1, K1)}, ShowTree(HERE, K1_ID), Grown((_n(K1),)), id="rooted at a child card (brd test_cli.py:847)"),
    pytest.param({"cards": _home(C1_FULL)}, ShowTree(HERE, C1_ID), Grown((_n(C1_FULL),)),
                 id="description and timestamps kept (brd test_core.py:499)"),
    pytest.param({"cards": _home(P1, C2, K1), "edges": ((K1_ID, C2_ID), (K1_ID, GHOST))}, ShowTree(HERE, P1_ID),
                 Grown((_n(P1, _n(K1, status="blocked", blockers=(GONE, BY_C2))),)),
                 id="blockers on nodes, not-found included, ascending (brd test_core.py:968)"),
    pytest.param({"cards": (*_home(C1), (AWAY.id, F1))}, ShowTree(HERE, None), Grown((_n(C1),)),
                 id="another project's cards are left out (brd test_project_scope.py:448, test_cli.py:1183)"),
    pytest.param({"cards": (*_home(C1), (AWAY.id, F1)), "others": (I1_OPEN,), "edges": ((C1_ID, F1_ID), (C1_ID, I1_ID))},
                 ShowTree(HERE, None), Grown((_n(C1, status="blocked", blockers=(BY_I1, BY_F1)),)),
                 id="a foreign blocker shows its project (brd test_cli.py:1077)"),
    pytest.param({"cards": _home(C1), "current": None}, ShowTree(Path("/elsewhere"), UNKNOWN), Outside("/elsewhere"),
                 id="outside every project, before any other check (brd test_cli.py:395)"),
    pytest.param({"cards": _home(C1)}, ShowTree(HERE, UNKNOWN), Missing(UNKNOWN),
                 id="an unknown card (brd test_core.py:521, test_cli.py:676)"),
    pytest.param({"cards": _home(C1)}, ShowTree(HERE, C1_ID[:8]), Missing(C1_ID[:8]), id="a card id matched exactly"),
    pytest.param({"others": (I1_OPEN,)}, ShowTree(HERE, I1_ID), Missing(I1_ID), id="an issue id is no card"),
    pytest.param({"cards": ((AWAY.id, F1),)}, ShowTree(HERE, F1_ID), Foreign(F1_ID, AWAY),
                 id="a card of another project names its owner (brd test_project_scope.py:266, test_cli.py:1196)"),
])
def test_show_tree(given, when, then):
    assert controller(**given).tree(when) == then
