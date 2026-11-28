"""Use case: add a card to the current project."""
from dataclasses import replace
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import AN_ID, AWAY, F1_ID, HOME, NOW, P1_ID, UNKNOWN, a_card
from unlit.modules.board.contract import AddCard, Added, CardDetail, Foreign, Missing, Outside, ShowCard, Shown

HERE = Path("/r/home")
ELSEWHERE = Path("/elsewhere")
NEW = a_card(id=str(AN_ID), title="My card", created_at=NOW.isoformat())
P1 = a_card(id=P1_ID, title="Parent")
F1 = a_card(id=F1_ID, title="Far")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, AddCard(HERE, "My card", None, None), Added(NEW),
                 id="a card with a title only is todo (brd test_cli.py:344, test_core.py:256)"),
    pytest.param({}, AddCard(HERE, "My card", "the details", None), Added(replace(NEW, description="the details")),
                 id="the description is stored (brd test_cli.py:361)"),
    pytest.param({}, AddCard(HERE, "", "", None), Added(replace(NEW, title="", description="")),
                 id="an empty title and description are kept as given"),
    pytest.param({"cards": ((HOME.id, P1),)}, AddCard(HERE, "Child", None, P1_ID), Added(replace(NEW, title="Child", parent_id=P1_ID)),
                 id="a child of a card of this project (brd test_core.py:263)"),
    pytest.param({}, AddCard(HERE, "Child", None, UNKNOWN), Missing(UNKNOWN),
                 id="an unknown parent is missing (brd test_cli.py:353, test_core.py:271)"),
    pytest.param({}, AddCard(HERE, "Child", None, ""), Missing(""), id="an empty parent id is looked up, not ignored"),
    pytest.param({"cards": ((AWAY.id, F1),)}, AddCard(HERE, "t", None, F1_ID), Foreign(F1_ID, AWAY),
                 id="a parent of another project is foreign (brd test_cli.py:943, test_project_scope.py:202)"),
    pytest.param({"current": None}, AddCard(ELSEWHERE, "X", None, None), Outside("/elsewhere"),
                 id="outside every project (brd test_cli.py:395)"),
    pytest.param({"current": None}, AddCard(ELSEWHERE, "X", None, "nope"), Outside("/elsewhere"),
                 id="outside wins over a bad parent"),
])
def test_add_card(given, when, then):
    assert controller(**given).add(when) == then


def test_a_new_card_is_created_and_updated_at_the_same_moment():
    result = controller().add(AddCard(HERE, "My card", None, None))
    assert isinstance(result, Added) and result.card.created_at == result.card.updated_at == NOW.isoformat()


def test_an_added_card_is_then_shown_in_its_project():
    board = controller()
    board.add(AddCard(HERE, "My card", None, None))
    assert board.show(ShowCard(HERE, NEW.id)) == Shown(CardDetail(NEW, (), HOME))


def test_a_new_child_is_listed_by_its_parent():
    board = controller(cards=((HOME.id, P1),))
    board.add(AddCard(HERE, "Child", None, P1_ID))
    assert board.show(ShowCard(HERE, P1_ID)) == Shown(CardDetail(P1, (NEW.id,), HOME))


@pytest.mark.parametrize("parent_id", [
    pytest.param(UNKNOWN, id="an unknown parent"),
    pytest.param(F1_ID, id="a parent of another project"),
])
def test_a_refused_card_is_not_stored(parent_id):
    board = controller(cards=((AWAY.id, F1),))
    board.add(AddCard(HERE, "Child", None, parent_id))
    assert board.show(ShowCard(HERE, NEW.id)) == Missing(NEW.id)
