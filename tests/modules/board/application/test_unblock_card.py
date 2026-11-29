"""Use case: remove a blocked-by edge from a card of the current project, whatever the blocker is."""
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import (
    AWAY,
    C1_ID,
    C2_ID,
    F1_ID,
    GHOST,
    HOME,
    K2_ID,
    UNKNOWN,
    a_card,
    a_detail,
    a_shown_detail,
)
from unlit.modules.board.contract import Blocker, Card, Foreign, Missing, Outside, Reference, ShowCard, Shown, UnblockCard, Unblocked

HERE = Path("/r/home")
C1 = a_card(id=C1_ID, title="Mine")
C2 = a_card(id=C2_ID, title="Theirs")
K2 = a_card(id=K2_ID, title="Other")
F1 = a_card(id=F1_ID, title="Far")
BY_K2 = Blocker(K2_ID, "card", HOME, "Other", "todo", False)


def _home(*cards: Card) -> tuple[tuple[str, Card], ...]:
    return tuple((HOME.id, card) for card in cards)


def _unblock(card_id: str, blocker_id: str, cwd: Path = HERE) -> UnblockCard:
    return UnblockCard(cwd, card_id, blocker_id)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"cards": _home(C1, C2), "edges": ((C1_ID, C2_ID),)}, _unblock(C1_ID, C2_ID), Unblocked(a_detail(C1)),
                 id="the edge is removed (brd test_core.py:324, test_cli.py:579)"),
    pytest.param({"cards": _home(C1, C2, K2), "edges": ((C1_ID, C2_ID), (C1_ID, K2_ID))}, _unblock(C1_ID, C2_ID),
                 Unblocked(a_detail(C1, status="blocked", blockers=(BY_K2,))), id="one of two edges is removed"),
    pytest.param({"cards": _home(C1), "edges": ((C1_ID, GHOST),)}, _unblock(C1_ID, GHOST), Unblocked(a_detail(C1)),
                 id="an edge to an id that is not found is removed (brd test_core.py:222)"),
    pytest.param({"cards": _home(C1, C2)}, _unblock(C1_ID, C2_ID), Unblocked(a_detail(C1)),
                 id="an edge that is not stored is a silent success"),
    pytest.param({"cards": _home(C1)}, _unblock(C1_ID, "nope"), Unblocked(a_detail(C1)), id="the blocker is not looked up"),
    pytest.param({"cards": (*_home(C1), (AWAY.id, F1)), "edges": ((C1_ID, F1_ID),)}, _unblock(C1_ID, F1_ID), Unblocked(a_detail(C1)),
                 id="an edge to a card of another project (brd test_cli.py:1020)"),
    pytest.param({"cards": _home(C1), "current": None}, _unblock(C1_ID, C2_ID, Path("/elsewhere")), Outside("/elsewhere"),
                 id="outside every project, before any other check"),
    pytest.param({}, _unblock(UNKNOWN, C2_ID), Missing(UNKNOWN), id="an unknown card (brd test_core.py:445)"),
    pytest.param({"cards": (*_home(C1), (AWAY.id, F1)), "edges": ((F1_ID, C1_ID),)}, _unblock(F1_ID, C1_ID), Foreign(F1_ID, AWAY),
                 id="a card of another project (brd test_cli.py:956)"),
    pytest.param({"cards": _home(C1, C2), "edges": ((C1_ID, C2_ID),), "refs": ((C1_ID, C2_ID, "explicit"),)}, _unblock(C1_ID, C2_ID),
                 Unblocked(a_detail(C1, refs=(Reference(C2_ID, "card", "Theirs", "explicit"),))),
                 id="unblocking keeps the reference to the same card"),
])
def test_unblock_card(given, when, then):
    assert controller(**given).unblock(when) == then


def test_a_refused_unblock_keeps_the_edge():
    board = controller(cards=(*_home(C1), (AWAY.id, F1)), edges=((F1_ID, C1_ID),))
    board.unblock(_unblock(F1_ID, C1_ID))
    shown = Shown(a_shown_detail(F1, (), AWAY, "blocked", (Blocker(C1_ID, "card", HOME, "Mine", "todo", False),)))
    assert board.show(ShowCard(HERE, F1_ID)) == shown
