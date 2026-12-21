"""Use case: edit the given fields of a card of the current project."""
from dataclasses import replace
from pathlib import Path

import pytest

from tests.modules.board.application.wired import ROOT, Wired, controller, wired
from tests.modules.board.builders import (
    AWAY,
    C1_ID,
    C2_ID,
    F1_ID,
    GHOST,
    GONE,
    HOME,
    I1_ID,
    K1_ID,
    K2_ID,
    NOW,
    OLD,
    P1_ID,
    a_card,
    a_comment,
    a_detail,
    a_shown_detail,
    an_issue_value,
)
from unlit.modules.board.contract import (
    Blocker,
    Card,
    CardDetail,
    Cyclic,
    Derived,
    Foreign,
    Invalid,
    Missing,
    Outside,
    Reference,
    ShowCard,
    Shown,
    UpdateCard,
    Updated,
)

HERE = ROOT
STAMP = NOW.isoformat()
C1 = a_card(id=C1_ID, title="t", description="d")
P1 = a_card(id=P1_ID, title="Parent")
K1 = a_card(id=K1_ID, title="Child", parent_id=P1_ID, created_at="2026-01-03T00:00:00+00:00")
K2 = a_card(id=K2_ID, title="Grandchild", parent_id=K1_ID, created_at="2026-01-04T00:00:00+00:00")
F1 = a_card(id=F1_ID, title="Far")
LOOP_K1 = a_card(id=K1_ID, title="Loop one", parent_id=K2_ID)
LOOP_K2 = a_card(id=K2_ID, title="Loop two", parent_id=K1_ID)
UNDER_C1 = a_card(id=K1_ID, title="Child", parent_id=C1_ID, created_at="2026-01-03T00:00:00+00:00")
P1_ENTRY = Blocker(P1_ID, "card", HOME, "Parent", "todo", False)
C2 = a_card(id=C2_ID, title="Second")
LINK_C2 = Reference(C2_ID, "card", "Second", "link")
BOTH_TO_C2 = ((C1_ID, C2_ID, "explicit"), (C1_ID, C2_ID, "link"))
ON_C1 = a_comment(entity_id=C1_ID, body=f"see [[{C2_ID}]]")


def _home(*cards: Card) -> tuple[tuple[str, Card], ...]:
    return tuple((HOME.id, card) for card in cards)


def _stored_rows(wiring: Wired) -> set[tuple[str, str, str]]:
    refs = wiring.app.ports.board.refs
    both = {**refs.outgoing_in(HOME.id), **refs.outgoing_in(AWAY.id)}
    return {(src, ref.id, ref.origin) for src, made in both.items() for ref in made}


def _update(card_id: str, title: str | None = None, description: str | None = None, status: str | None = None,
            parent: str | None = None, clear: bool = False, cwd: Path = HERE) -> UpdateCard:
    return UpdateCard(cwd, card_id, title, description, status, parent, clear)


def _stamped(card: Card, **changes: str | None) -> CardDetail:
    return a_detail(replace(card, **changes, updated_at=STAMP), (), HOME)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"cards": _home(replace(C1, title="Old"))}, _update(C1_ID, "New"), Updated(_stamped(C1, title="New")),
                 id="a new title, other fields kept (brd test_cli.py:510, test_core.py:282)"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, description="the details"),
                 Updated(_stamped(C1, description="the details")), id="a new description"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, "", ""), Updated(_stamped(C1, title="", description="")),
                 id="an empty title and description are written as given"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, status="todo"), Updated(_stamped(C1, status="todo")),
                 id="the stored status todo is accepted (brd test_core.py:674)"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, status="in_progress"), Updated(_stamped(C1, status="in_progress")),
                 id="the stored status in_progress is accepted (brd test_core.py:674)"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, status="done"), Updated(_stamped(C1, status="done")),
                 id="the stored status done is accepted (brd test_core.py:674)"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, status="merged"), Updated(_stamped(C1, status="merged")),
                 id="the stored status merged is accepted (brd test_core.py:674)"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, status="canceled"), Updated(_stamped(C1, status="canceled")),
                 id="the stored status canceled is accepted (brd test_core.py:674)"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, status="archived"), Updated(_stamped(C1, status="archived")),
                 id="the stored status archived is accepted (brd test_core.py:674)"),
    pytest.param({"cards": _home(P1, C1)}, _update(C1_ID, parent=P1_ID), Updated(_stamped(C1, parent_id=P1_ID)),
                 id="reparented under a card of this project (brd test_cli.py:607)"),
    pytest.param({"cards": _home(P1, K1)}, _update(K1_ID, clear=True), Updated(_stamped(K1, parent_id=None)),
                 id="the parent is cleared (brd test_core.py:302)"),
    pytest.param({"cards": _home(P1, K1)}, _update(K1_ID, parent=P1_ID, clear=True), Updated(_stamped(K1, parent_id=None)),
                 id="clearing wins over a parent given with it (brd test_cli.py:620)"),
    pytest.param({"cards": _home(P1, K1)}, _update(K1_ID, parent="nope", clear=True), Updated(_stamped(K1, parent_id=None)),
                 id="clearing wins over an unknown parent, which is not looked up"),
    pytest.param({"cards": (*_home(P1, K1), (AWAY.id, F1))}, _update(K1_ID, parent=F1_ID, clear=True),
                 Updated(_stamped(K1, parent_id=None)), id="clearing wins over a foreign parent"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, clear=True), Updated(_stamped(C1)),
                 id="clearing a card with no parent still stamps it"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, "t"), Updated(_stamped(C1)),
                 id="a value equal to the stored one still stamps it"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID), Updated(a_detail(C1, (), HOME)),
                 id="no field given writes nothing (brd test_core.py:421)"),
    pytest.param({"cards": _home(C1, UNDER_C1)}, _update(C1_ID, "x"),
                 Updated(a_detail(replace(C1, title="x", updated_at=STAMP), (K1_ID,), HOME)),
                 id="the answer lists the card's children"),
    pytest.param({"cards": _home(C1, P1), "edges": ((C1_ID, P1_ID),)}, _update(C1_ID, "New"),
                 Updated(a_detail(replace(C1, title="New", updated_at=STAMP), status="blocked", blockers=(P1_ENTRY,))),
                 id="the blockers are kept after a title change (brd test_cli.py:1094)"),
    pytest.param({"cards": _home(C1), "edges": ((C1_ID, GHOST),)}, _update(C1_ID, status="todo"),
                 Updated(a_detail(replace(C1, updated_at=STAMP), status="blocked", blockers=(GONE,))),
                 id="todo written on a held-back card answers blocked"),
    pytest.param({"cards": _home(C1), "edges": ((C1_ID, GHOST),)}, _update(C1_ID, status="done"),
                 Updated(a_detail(replace(C1, status="done", updated_at=STAMP), blockers=(GONE,))),
                 id="done written on a held-back card answers done"),
    pytest.param({"cards": _home(P1, K1), "edges": ((P1_ID, GHOST),)}, _update(K1_ID, clear=True),
                 Updated(_stamped(K1, parent_id=None)), id="a child taken from a blocked parent reads todo again"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, status="blocked", cwd=Path("/elsewhere")),
                 Outside("/elsewhere"), id="outside every project before any other check (brd test_cli.py:395)"),
    pytest.param({}, _update("nope", "x"), Missing("nope"), id="an unknown card (brd test_core.py:332)"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID[:8], "x"), Missing(C1_ID[:8]), id="an id is matched exactly, no prefix"),
    pytest.param({"issues": ((HOME.id, an_issue_value(id=I1_ID)),)}, _update(I1_ID, "x"), Missing(I1_ID),
                 id="an issue id is no card (brd test_issues.py:96)"),
    pytest.param({"cards": ((AWAY.id, F1),)}, _update(F1_ID, "x"), Foreign(F1_ID, AWAY),
                 id="a card of another project (brd test_cli.py:938, test_project_scope.py:217)"),
    pytest.param({"cards": ((AWAY.id, F1),)}, _update(F1_ID, status="blocked"), Foreign(F1_ID, AWAY),
                 id="a foreign card is refused before its status"),
    pytest.param({"cards": ((AWAY.id, F1),)}, _update(F1_ID, clear=True), Foreign(F1_ID, AWAY),
                 id="a foreign card is refused even when only clearing its parent (brd test_project_scope.py:226)"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, status="blocked"), Derived(),
                 id="blocked is refused (brd test_cli.py:521, test_core.py:289)"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, status="blocked", parent="nope"), Derived(),
                 id="blocked is refused before a bad parent"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, status="cancelled"), Invalid("cancelled"),
                 id="an unknown status (brd test_core.py:681)"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, status=""), Invalid(""), id="an empty status is unknown"),
    pytest.param({"cards": _home(P1, K1)}, _update(P1_ID, status="bogus", parent=K1_ID), Invalid("bogus"),
                 id="an unknown status is refused before a cycle"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, parent="nope"), Missing("nope"),
                 id="an unknown parent (brd test_core.py:407)"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, parent=""), Missing(""), id="an empty parent id is looked up"),
    pytest.param({"cards": (*_home(C1), (AWAY.id, F1))}, _update(C1_ID, "x", parent=F1_ID), Foreign(F1_ID, AWAY),
                 id="a parent of another project (brd test_cli.py:943, test_project_scope.py:229)"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, parent=C1_ID), Cyclic(C1_ID, C1_ID), id="a card as its own parent"),
    pytest.param({"cards": _home(P1, K1)}, _update(P1_ID, parent=K1_ID), Cyclic(P1_ID, K1_ID),
                 id="under its own child (brd test_cli.py:626, test_core.py:295)"),
    pytest.param({"cards": _home(P1, K1, K2)}, _update(P1_ID, parent=K2_ID), Cyclic(P1_ID, K2_ID), id="under its grandchild"),
    pytest.param({"cards": _home(C1, LOOP_K1, LOOP_K2)}, _update(C1_ID, parent=K1_ID), Cyclic(C1_ID, K1_ID),
                 id="under a card hanging off a stored cycle fails closed"),
    pytest.param({"cards": _home(C1, P1), "refs": ((C1_ID, P1_ID, "explicit"),)}, _update(C1_ID, "New"),
                 Updated(replace(_stamped(C1, title="New"), refs=(Reference(P1_ID, "card", "Parent", "explicit"),))),
                 id="the detail answers its references"),
    pytest.param({"cards": _home(C1, C2), "refs": BOTH_TO_C2}, _update(C1_ID, description="plain"),
                 Updated(replace(_stamped(C1, description="plain"), refs=(Reference(C2_ID, "card", "Second", "explicit"),))),
                 id="a link taken out drops its row, the explicit one kept (brd test_core.py:653, test_refs.py:53)"),
    pytest.param({"cards": _home(C1, C2)}, _update(C1_ID, description=f"[[{C2_ID}]]"),
                 Updated(replace(_stamped(C1, description=f"[[{C2_ID}]]"), refs=(LINK_C2,))), id="a new description's link is stored"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, description=f"[[{C1_ID}]]"), Updated(_stamped(C1, description=f"[[{C1_ID}]]")),
                 id="a link to itself is not stored (brd test_refs.py:62)"),
    pytest.param({"cards": _home(C1, C2), "refs": ((C1_ID, C2_ID, "link"),)}, _update(C1_ID, description=""),
                 Updated(_stamped(C1, description="")), id="an emptied description drops its links"),
    pytest.param({"cards": _home(C1), "refs": ((C1_ID, GHOST, "link"),)}, _update(C1_ID, "New"),
                 Updated(replace(_stamped(C1, title="New"), refs=(Reference(GHOST, None, None, "link"),))),
                 id="a title-only update reindexes nothing, a stale row is kept"),
    pytest.param({"cards": _home(C1, C2), "comments": (ON_C1,)}, _update(C1_ID, description="plain"),
                 Updated(replace(_stamped(C1, description="plain"), comments=(ON_C1,), refs=(LINK_C2,))),
                 id="a link in a comment survives a description update"),
    pytest.param({"cards": _home(C1, C2)}, _update(C1_ID, description=f"[[{C2_ID}]] and [[{C2_ID}|again]]"),
                 Updated(replace(_stamped(C1, description=f"[[{C2_ID}]] and [[{C2_ID}|again]]"), refs=(LINK_C2,))),
                 id="a target linked twice is stored once"),
    pytest.param({"cards": _home(C1, C2)}, _update(C1_ID, description=f"[[{C2_ID.upper()}]]"),
                 Updated(replace(_stamped(C1, description=f"[[{C2_ID.upper()}]]"), refs=(LINK_C2,))),
                 id="an upper-case id resolves to its card (brd test_refs.py:20)"),
])
def test_update_card(given, when, then):
    assert controller(**given).update(when) == then


@pytest.mark.parametrize("cards, when", [
    pytest.param(_home(C1), _update("nope", "x"), id="an unknown card"),
    pytest.param((*_home(C1), (AWAY.id, F1)), _update(F1_ID, "x"), id="a card of another project (brd test_project_scope.py:217)"),
    pytest.param((*_home(C1), (AWAY.id, F1)), _update(C1_ID, "x", parent=F1_ID),
                 id="a parent of another project (brd test_cli.py:943, test_project_scope.py:229)"),
    pytest.param(_home(C1), _update(C1_ID, "x", status="blocked"), id="blocked"),
    pytest.param(_home(C1), _update(C1_ID, "x", status="cancelled"), id="an unknown status"),
    pytest.param(_home(C1), _update(C1_ID, "x", parent="nope"), id="an unknown parent"),
    pytest.param(_home(P1, K1), _update(P1_ID, "x", parent=K1_ID), id="a cycle"),
])
def test_a_refused_update_writes_nothing(cards, when):
    board = controller(cards=cards)
    before = [board.show(ShowCard(HERE, card.id)) for _, card in cards]
    board.update(when)
    assert [board.show(ShowCard(HERE, card.id)) for _, card in cards] == before


def test_an_update_is_stored_and_keeps_the_creation_time():
    board = controller(cards=_home(C1))
    board.update(_update(C1_ID, "New", status="done"))
    shown = board.show(ShowCard(HERE, C1_ID))
    assert shown == Shown(a_shown_detail(replace(C1, title="New", status="done", updated_at=STAMP), (), HOME))
    assert isinstance(shown, Shown) and shown.detail.card.created_at == OLD


def test_a_refused_update_reindexes_nothing():
    wiring = wired(cards=_home(C1, C2), refs=((C1_ID, GHOST, "link"),))
    wiring.board.update(_update(C1_ID, description=f"[[{C2_ID}]]", status="blocked"))
    assert _stored_rows(wiring) == {(C1_ID, GHOST, "link")}
