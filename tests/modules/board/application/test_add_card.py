"""Use case: add a card to the current project, optionally blocked by cards and issues of any project."""
from dataclasses import replace
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import (
    AN_ID,
    AWAY,
    C2_ID,
    D1_DOC,
    D1_ID,
    DA_ID,
    F1_ID,
    GHOST,
    HOME,
    I1_ID,
    I1_OPEN,
    K2_ID,
    NOW,
    P1_ID,
    UNKNOWN,
    a_card,
    a_detail,
    a_doc,
    a_shown_detail,
)
from unlit.modules.board.contract import AddCard, Added, Blocker, Foreign, Missing, Outside, Reference, ShowCard, Shown, Unfit, Unknown

HERE = Path("/r/home")
ELSEWHERE = Path("/elsewhere")
NEW = a_card(id=str(AN_ID), title="My card", created_at=NOW.isoformat())
P1 = a_card(id=P1_ID, title="Parent")
F1 = a_card(id=F1_ID, title="Far")
C2 = a_card(id=C2_ID, title="Second")
K2 = a_card(id=K2_ID, title="Other")
BY_C2 = Blocker(C2_ID, "card", HOME, "Second", "todo", False)
BY_K2 = Blocker(K2_ID, "card", HOME, "Other", "todo", False)
LINKED = f"see [[{C2_ID}]], [[notes]] and [[nowhere]]"
LINK_C2 = Reference(C2_ID, "card", "Second", "link")
LINK_D1 = Reference(D1_ID, "document", "notes", "link")
GHOST_STEM = ((HOME.id, a_doc(source_path=f"docs/{GHOST}.md")),)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, AddCard(HERE, "My card", None, None, ()), Added(a_detail(NEW)),
                 id="a card with a title only is todo (brd test_cli.py:344, test_core.py:256)"),
    pytest.param({}, AddCard(HERE, "My card", "the details", None, ()), Added(a_detail(replace(NEW, description="the details"))),
                 id="the description is stored (brd test_cli.py:361)"),
    pytest.param({}, AddCard(HERE, "", "", None, ()), Added(a_detail(replace(NEW, title="", description=""))),
                 id="an empty title and description are kept as given"),
    pytest.param({"cards": ((HOME.id, P1),)}, AddCard(HERE, "Child", None, P1_ID, ()),
                 Added(a_detail(replace(NEW, title="Child", parent_id=P1_ID))),
                 id="a child of a card of this project (brd test_core.py:263)"),
    pytest.param({"cards": ((HOME.id, P1),), "edges": ((P1_ID, GHOST),)}, AddCard(HERE, "Child", None, P1_ID, ()),
                 Added(a_detail(replace(NEW, title="Child", parent_id=P1_ID), status="blocked")),
                 id="a child of a blocked parent is added blocked"),
    pytest.param({"cards": ((HOME.id, C2),)}, AddCard(HERE, "My card", None, None, (C2_ID,)),
                 Added(a_detail(NEW, status="blocked", blockers=(BY_C2,))),
                 id="a todo card blocks it (brd test_cli.py:369, test_core.py:263)"),
    pytest.param({"cards": ((HOME.id, C2), (HOME.id, K2))}, AddCard(HERE, "My card", None, None, (K2_ID, C2_ID)),
                 Added(a_detail(NEW, status="blocked", blockers=(BY_C2, BY_K2))), id="several blockers, shown ascending"),
    pytest.param({"cards": ((AWAY.id, F1),), "others": (I1_OPEN,)}, AddCard(HERE, "My card", None, None, (F1_ID, I1_ID)),
                 Added(a_detail(NEW, status="blocked", blockers=(Blocker(I1_ID, "issue", AWAY, "An issue", "open", False),
                                                                  Blocker(F1_ID, "card", AWAY, "Far", "todo", False)))),
                 id="a card of another project and an open issue (brd test_project_scope.py:319)"),
    pytest.param({}, AddCard(HERE, "Child", None, UNKNOWN, ()), Missing(UNKNOWN),
                 id="an unknown parent is missing (brd test_cli.py:353, test_core.py:271)"),
    pytest.param({}, AddCard(HERE, "Child", None, "", ()), Missing(""), id="an empty parent id is looked up, not ignored"),
    pytest.param({"cards": ((AWAY.id, F1),)}, AddCard(HERE, "t", None, F1_ID, ()), Foreign(F1_ID, AWAY),
                 id="a parent of another project is foreign (brd test_cli.py:943, test_project_scope.py:202)"),
    pytest.param({}, AddCard(HERE, "My card", None, None, (GHOST,)), Unknown(GHOST),
                 id="an unknown blocker (brd test_cli.py:382, test_core.py:277)"),
    pytest.param({"cards": ((HOME.id, C2),), "others": (D1_DOC,)}, AddCard(HERE, "My card", None, None, (C2_ID, GHOST, D1_ID)),
                 Unknown(GHOST), id="the first bad blocker is named"),
    pytest.param({"others": (D1_DOC,)}, AddCard(HERE, "My card", None, None, (D1_ID,)), Unfit("document"),
                 id="a document cannot block (brd test_project_scope.py:325)"),
    pytest.param({}, AddCard(HERE, "Child", None, UNKNOWN, (GHOST,)), Missing(UNKNOWN), id="the parent is checked before the blockers"),
    pytest.param({"current": None}, AddCard(ELSEWHERE, "X", None, None, ()), Outside("/elsewhere"),
                 id="outside every project (brd test_cli.py:395)"),
    pytest.param({"current": None}, AddCard(ELSEWHERE, "X", None, "nope", (GHOST,)), Outside("/elsewhere"),
                 id="outside wins over a bad parent and a bad blocker"),
    pytest.param({"cards": ((HOME.id, C2),), "refs": ((C2_ID, str(AN_ID), "explicit"),)}, AddCard(HERE, "My card", None, None, ()),
                 Added(a_detail(NEW, referenced_by=(Reference(C2_ID, "card", "Second", "explicit"),))),
                 id="the detail answers its references"),
    pytest.param({"cards": ((HOME.id, C2),), "documents": ((HOME.id, a_doc()),)}, AddCard(HERE, "My card", LINKED, None, ()),
                 Added(a_detail(replace(NEW, description=LINKED), refs=(LINK_C2, LINK_D1))),
                 id="a card and a stem are linked, a link to nothing is not stored (brd test_refs.py:37, test_core.py:647)"),
    pytest.param({"cards": ((AWAY.id, F1),)}, AddCard(HERE, "My card", f"[[{F1_ID}]]", None, ()),
                 Added(a_detail(replace(NEW, description=f"[[{F1_ID}]]"), refs=(Reference(F1_ID, "card", "Far", "link"),))),
                 id="an id resolves in any project (brd test_project_scope.py:790)"),
    pytest.param({"documents": ((AWAY.id, a_doc(DA_ID)),)}, AddCard(HERE, "My card", "[[notes]]", None, ()),
                 Added(a_detail(replace(NEW, description="[[notes]]"))),
                 id="a stem only another project has resolves to nothing (brd test_project_scope.py:808)"),
    pytest.param({"documents": GHOST_STEM}, AddCard(HERE, "My card", f"[[{GHOST}]]", None, ()),
                 Added(a_detail(replace(NEW, description=f"[[{GHOST}]]"))), id="an unknown id is never read as a stem (brd refs.py:24)"),
    pytest.param({"cards": ((HOME.id, C2),)}, AddCard(HERE, "My card", f"`[[{C2_ID}]]`", None, ()),
                 Added(a_detail(replace(NEW, description=f"`[[{C2_ID}]]`"))), id="a link in inline code is not stored"),
])
def test_add_card(given, when, then):
    assert controller(**given).add(when) == then


def test_a_new_card_is_created_and_updated_at_the_same_moment():
    result = controller().add(AddCard(HERE, "My card", None, None, ()))
    assert isinstance(result, Added) and result.detail.card.created_at == result.detail.card.updated_at == NOW.isoformat()


def test_an_added_card_is_then_shown_in_its_project():
    board = controller()
    board.add(AddCard(HERE, "My card", None, None, ()))
    assert board.show(ShowCard(HERE, NEW.id)) == Shown(a_shown_detail(NEW))


def test_a_new_child_is_listed_by_its_parent():
    board = controller(cards=((HOME.id, P1),))
    board.add(AddCard(HERE, "Child", None, P1_ID, ()))
    assert board.show(ShowCard(HERE, P1_ID)) == Shown(a_shown_detail(P1, (NEW.id,)))


def test_an_added_card_keeps_its_blockers():
    board = controller(cards=((HOME.id, C2),))
    board.add(AddCard(HERE, "My card", None, None, (C2_ID,)))
    assert board.show(ShowCard(HERE, NEW.id)) == Shown(a_shown_detail(NEW, status="blocked", blockers=(BY_C2,)))


@pytest.mark.parametrize("parent_id, blocked_by", [
    pytest.param(UNKNOWN, (), id="an unknown parent"),
    pytest.param(F1_ID, (), id="a parent of another project"),
    pytest.param(None, (GHOST,), id="an unknown blocker"),
    pytest.param(None, (D1_ID,), id="a document as a blocker"),
])
def test_a_refused_card_is_not_stored(parent_id, blocked_by):
    board = controller(cards=((AWAY.id, F1),), others=(D1_DOC,))
    board.add(AddCard(HERE, "Child", None, parent_id, blocked_by))
    assert board.show(ShowCard(HERE, NEW.id)) == Missing(NEW.id)
