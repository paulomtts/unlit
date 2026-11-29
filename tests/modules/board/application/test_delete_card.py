"""Use case: delete a card of the current project, with `cascade` its whole subtree, children before their parent."""
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import AWAY, C1_ID, C2_ID, F1_ID, G1_ID, HOME, K1_ID, K2_ID, P1_ID, UNKNOWN, a_card, a_detail
from unlit.modules.board.contract import (
    Card,
    DeleteCard,
    Deleted,
    Foreign,
    Missing,
    Outside,
    Parental,
    ShowCard,
    Shown,
)

HERE = Path("/r/home")
C1 = a_card(id=C1_ID, title="Lone")
P1 = a_card(id=P1_ID, title="Parent")
K1 = a_card(id=K1_ID, title="Child", parent_id=P1_ID, created_at="2026-01-03T00:00:00+00:00")
C2 = a_card(id=C2_ID, title="Second child", parent_id=P1_ID, created_at="2026-01-04T00:00:00+00:00")
K2 = a_card(id=K2_ID, title="Grandchild", parent_id=K1_ID, created_at="2026-01-05T00:00:00+00:00")
F1 = a_card(id=F1_ID, title="Far")
G1 = a_card(id=G1_ID, title="Far child", parent_id=F1_ID, created_at="2026-01-03T00:00:00+00:00")
FAMILY_ORDER = (K2_ID, K1_ID, C2_ID, P1_ID)


def _home(*cards: Card) -> tuple[tuple[str, Card], ...]:
    return tuple((HOME.id, card) for card in cards)


FAMILY = _home(P1, K2, C2, K1)


def _delete(card_id: str, cascade: bool = False, cwd: Path = HERE) -> DeleteCard:
    return DeleteCard(cwd, card_id, cascade)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"cards": _home(C1)}, _delete(C1_ID), Deleted((C1_ID,)),
                 id="a leaf card (brd test_core.py:337, test_cli.py:532)"),
    pytest.param({"cards": _home(C1)}, _delete(C1_ID, True), Deleted((C1_ID,)), id="a leaf card with cascade"),
    pytest.param({"cards": FAMILY}, _delete(P1_ID, True), Deleted(FAMILY_ORDER),
                 id="a subtree, in brd's order (brd test_core.py:357, test_cli.py:564)"),
    pytest.param({"cards": FAMILY}, _delete(K1_ID, True), Deleted((K2_ID, K1_ID)), id="a child's subtree only"),
    pytest.param({"cards": FAMILY, "current": None}, _delete(P1_ID, cwd=Path("/elsewhere")), Outside("/elsewhere"),
                 id="outside every project, before any other check"),
    pytest.param({}, _delete(UNKNOWN), Missing(UNKNOWN),
                 id="an unknown card (brd test_core.py:344, test_cli.py:545, test_cli_social.py:68)"),
    pytest.param({"cards": _home(C1)}, _delete(C1_ID[:8]), Missing(C1_ID[:8]), id="an id is matched exactly, no prefix"),
    pytest.param({"cards": _home(C1)}, _delete(""), Missing(""), id="an empty id is unknown"),
    pytest.param({"cards": ((AWAY.id, F1),)}, _delete(F1_ID), Foreign(F1_ID, AWAY),
                 id="a card of another project (brd test_cli.py:950, test_project_scope.py:238)"),
    pytest.param({"cards": ((AWAY.id, F1),)}, _delete(F1_ID, True), Foreign(F1_ID, AWAY),
                 id="a foreign card with cascade (brd test_cli.py:952, test_project_scope.py:240)"),
    pytest.param({"cards": ((AWAY.id, F1), (AWAY.id, G1))}, _delete(F1_ID), Foreign(F1_ID, AWAY),
                 id="a foreign card with children is refused as foreign"),
    pytest.param({"cards": _home(P1, K1)}, _delete(P1_ID), Parental(P1_ID),
                 id="a card with children, no cascade (brd test_core.py:349, test_cli.py:553)"),
])
def test_delete_card(given, when, then):
    assert controller(**given).delete(when) == then


@pytest.mark.parametrize("cards, when", [
    pytest.param(_home(C1), _delete(UNKNOWN), id="an unknown card"),
    pytest.param(_home(C1), _delete(C1_ID[:8]), id="a prefix of an id"),
    pytest.param(_home(C1), _delete(""), id="an empty id"),
    pytest.param((*_home(C1), (AWAY.id, F1)), _delete(F1_ID), id="a foreign card"),
    pytest.param((*_home(C1), (AWAY.id, F1)), _delete(F1_ID, True), id="a foreign leaf card with cascade"),
    pytest.param((*_home(C1), (AWAY.id, F1), (AWAY.id, G1)), _delete(F1_ID), id="a foreign card with children"),
    pytest.param((*_home(C1), (AWAY.id, F1), (AWAY.id, G1)), _delete(F1_ID, True), id="a foreign card with children and cascade"),
    pytest.param(FAMILY, _delete(P1_ID), id="a card with children, no cascade (brd test_core.py:354)"),
])
def test_a_refused_delete_deletes_nothing(cards, when):
    board = controller(cards=cards)
    before = [board.show(ShowCard(HERE, card.id)) for _, card in cards]
    board.delete(when)
    assert [board.show(ShowCard(HERE, card.id)) for _, card in cards] == before


def test_deleted_cards_are_gone_and_the_others_are_kept():
    board = controller(cards=(*FAMILY, *_home(C1)))
    assert board.delete(_delete(P1_ID, True)) == Deleted(FAMILY_ORDER)
    gone = [board.show(ShowCard(HERE, card_id)) for card_id in FAMILY_ORDER]
    assert (gone, board.show(ShowCard(HERE, C1_ID))) == ([Missing(card_id) for card_id in FAMILY_ORDER],
                                                         Shown(a_detail(C1)))


def test_deleting_a_blocker_frees_the_card_it_blocked():
    board = controller(cards=_home(C1, C2), edges=((C1_ID, C2_ID),))
    board.delete(_delete(C2_ID))
    assert board.show(ShowCard(HERE, C1_ID)) == Shown(a_detail(C1))
