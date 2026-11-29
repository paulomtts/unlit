"""Use case: mark a card of the current project as blocked by a card or an issue of any project."""
from dataclasses import replace
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import (
    AWAY,
    C1_ID,
    C2_ID,
    D1_DOC,
    D1_ID,
    F1_ID,
    GHOST,
    HOME,
    I1_CLOSED,
    I1_ID,
    I1_OPEN,
    K2_ID,
    LATER,
    UNKNOWN,
    a_card,
    a_detail,
    a_shown_detail,
)
from unlit.modules.board.contract import (
    BlockCard,
    Blocked,
    Blocker,
    Card,
    Foreign,
    Looped,
    Missing,
    Outside,
    Reference,
    ShowCard,
    Shown,
    Unfit,
    Unknown,
)

HERE = Path("/r/home")
C1 = a_card(id=C1_ID, title="Mine")
C2 = a_card(id=C2_ID, title="Theirs")
K2 = a_card(id=K2_ID, title="Other")
CHILD = a_card(id=K2_ID, title="Child", parent_id=C1_ID, created_at=LATER)
F1 = a_card(id=F1_ID, title="Far")
BY_C2 = Blocker(C2_ID, "card", HOME, "Theirs", "todo", False)
BY_K2 = Blocker(K2_ID, "card", HOME, "Other", "todo", False)


def _home(*cards: Card) -> tuple[tuple[str, Card], ...]:
    return tuple((HOME.id, card) for card in cards)


def _block(card_id: str, blocker_id: str, cwd: Path = HERE) -> BlockCard:
    return BlockCard(cwd, card_id, blocker_id)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"cards": _home(C1, C2)}, _block(C1_ID, C2_ID), Blocked(a_detail(C1, status="blocked", blockers=(BY_C2,))),
                 id="by a todo card (brd test_core.py:309, test_cli.py:579)"),
    pytest.param({"cards": _home(C1, replace(C2, status="done"))}, _block(C1_ID, C2_ID),
                 Blocked(a_detail(C1, blockers=(Blocker(C2_ID, "card", HOME, "Theirs", "done", True),))),
                 id="by a done card (brd test_cli.py:1104)"),
    pytest.param({"cards": (*_home(C1), (AWAY.id, F1))}, _block(C1_ID, F1_ID),
                 Blocked(a_detail(C1, status="blocked", blockers=(Blocker(F1_ID, "card", AWAY, "Far", "todo", False),))),
                 id="by a card of another project (brd test_cli.py:963, test_project_scope.py:313)"),
    pytest.param({"cards": _home(C1), "others": (I1_OPEN,)}, _block(C1_ID, I1_ID),
                 Blocked(a_detail(C1, status="blocked", blockers=(Blocker(I1_ID, "issue", AWAY, "An issue", "open", False),))),
                 id="by an open issue of another project (brd test_project_scope.py:313)"),
    pytest.param({"cards": _home(C1), "others": (I1_CLOSED,)}, _block(C1_ID, I1_ID),
                 Blocked(a_detail(C1, blockers=(Blocker(I1_ID, "issue", AWAY, "An issue", "closed", True),))),
                 id="by a closed issue"),
    pytest.param({"cards": _home(C1, C2, K2), "edges": ((C1_ID, K2_ID),)}, _block(C1_ID, C2_ID),
                 Blocked(a_detail(C1, status="blocked", blockers=(BY_C2, BY_K2))), id="a second blocker, ascending by id"),
    pytest.param({"cards": _home(C1, CHILD, C2)}, _block(C1_ID, C2_ID),
                 Blocked(a_detail(C1, (K2_ID,), status="blocked", blockers=(BY_C2,))), id="a card with children keeps them"),
    pytest.param({"cards": _home(C1), "current": None}, _block(UNKNOWN, UNKNOWN, Path("/elsewhere")), Outside("/elsewhere"),
                 id="outside every project, before any other check"),
    pytest.param({"cards": _home(C2)}, _block(UNKNOWN, C2_ID), Missing(UNKNOWN), id="an unknown card (brd test_core.py:433)"),
    pytest.param({}, _block(UNKNOWN, GHOST), Missing(UNKNOWN), id="an unknown card before an unknown blocker"),
    pytest.param({"cards": _home(C2), "others": (I1_OPEN,)}, _block(I1_ID, C2_ID), Missing(I1_ID), id="an issue is not a card"),
    pytest.param({"cards": ((AWAY.id, F1), *_home(C1))}, _block(F1_ID, C1_ID), Foreign(F1_ID, AWAY),
                 id="a card of another project (brd test_cli.py:956)"),
    pytest.param({"cards": ((AWAY.id, F1),)}, _block(F1_ID, GHOST), Foreign(F1_ID, AWAY), id="a foreign card before an unknown blocker"),
    pytest.param({"cards": _home(C1)}, _block(C1_ID, GHOST), Unknown(GHOST),
                 id="an unknown blocker (brd test_core.py:439, test_project_scope.py:300)"),
    pytest.param({"cards": _home(C1, C2)}, _block(C1_ID, C2_ID[:8]), Unknown(C2_ID[:8]), id="a blocker is matched exactly"),
    pytest.param({"cards": _home(C1)}, _block(C1_ID, ""), Unknown(""), id="an empty blocker id is looked up"),
    pytest.param({"cards": _home(C1), "others": (D1_DOC,)}, _block(C1_ID, D1_ID), Unfit("document"),
                 id="a document cannot block (brd test_project_scope.py:294,325)"),
    pytest.param({"cards": _home(C1, C2), "edges": ((C2_ID, C1_ID),)}, _block(C1_ID, C2_ID), Looped(C1_ID, C2_ID),
                 id="a direct cycle (brd test_core.py:316, test_cli.py:592)"),
    pytest.param({"cards": _home(C1)}, _block(C1_ID, C1_ID), Looped(C1_ID, C1_ID), id="itself (brd test_project_scope.py:335)"),
    pytest.param({"cards": (*_home(C1, C2), (AWAY.id, F1)), "edges": ((C1_ID, F1_ID), (F1_ID, C2_ID))}, _block(C2_ID, C1_ID),
                 Looped(C2_ID, C1_ID), id="a cycle through another project (brd test_project_scope.py:387)"),
    pytest.param({"cards": _home(C1, C2), "refs": ((C2_ID, C1_ID, "link"),)}, _block(C1_ID, C2_ID),
                 Blocked(a_detail(C1, status="blocked", blockers=(BY_C2,), referenced_by=(Reference(C2_ID, "card", "Theirs", "link"),))),
                 id="the detail answers its references, a reference never blocks"),
])
def test_block_card(given, when, then):
    assert controller(**given).block(when) == then


@pytest.mark.parametrize("state, refused, card_id", [
    pytest.param({"cards": _home(C2)}, _block(UNKNOWN, C2_ID), C2_ID, id="an unknown card"),
    pytest.param({"cards": (*_home(C1), (AWAY.id, F1))}, _block(F1_ID, C1_ID), F1_ID, id="a card of another project"),
    pytest.param({"cards": _home(C1)}, _block(C1_ID, GHOST), C1_ID, id="an unknown blocker"),
    pytest.param({"cards": _home(C1), "others": (D1_DOC,)}, _block(C1_ID, D1_ID), C1_ID, id="a document (brd test_project_scope.py:325)"),
    pytest.param({"cards": _home(C1, C2), "edges": ((C2_ID, C1_ID),)}, _block(C1_ID, C2_ID), C1_ID,
                 id="a cycle (brd test_project_scope.py:335)"),
])
def test_a_refused_block_writes_nothing(state, refused, card_id):
    board = controller(**state)
    before = board.show(ShowCard(HERE, card_id))
    board.block(refused)
    assert board.show(ShowCard(HERE, card_id)) == before


def test_a_block_is_stored_and_does_not_stamp_the_card():
    board = controller(cards=_home(C1, C2))
    board.block(_block(C1_ID, C2_ID))
    assert board.show(ShowCard(HERE, C1_ID)) == Shown(a_shown_detail(C1, status="blocked", blockers=(BY_C2,)))
