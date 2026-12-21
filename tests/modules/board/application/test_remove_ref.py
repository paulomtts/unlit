"""Use case: remove an explicit reference made by an entity of the current project; its target is never checked."""
from pathlib import Path

import pytest

from tests.modules.board.application.wired import ROOT, Wired, controller, wired
from tests.modules.board.builders import AWAY, C1_ID, C2_ID, DA_ID, F1_ID, GHOST, HOME, a_card
from unlit.modules.board.contract import Alien, Nowhere, Outside, Reference, RemoveRef, Unreferenced

C1 = a_card(id=C1_ID, title="A")
C2 = a_card(id=C2_ID, title="B")
CA = a_card(id=F1_ID, title="Far")
DA = (AWAY.id, DA_ID, "document", "Far notes", None)
MINE = {"cards": ((HOME.id, C1), (HOME.id, C2))}
LINKED = Reference(C2_ID, "card", "B", "link")


def _stored_refs(wiring: Wired) -> dict[str, tuple[Reference, ...]]:
    refs = wiring.app.ports.board.refs
    return {**refs.outgoing_in(HOME.id), **refs.outgoing_in(AWAY.id)}


@pytest.mark.parametrize("given, when, then", [
    pytest.param({**MINE, "refs": ((C1_ID, C2_ID, "explicit"),)}, RemoveRef(ROOT, C1_ID, C2_ID), Unreferenced(C1_ID, ()),
                 id="removes (brd test_refs.py:122)"),
    pytest.param(MINE, RemoveRef(ROOT, C1_ID, C2_ID), Unreferenced(C1_ID, ()), id="an absent row is a no-op"),
    pytest.param({**MINE, "refs": ((C1_ID, C2_ID, "explicit"), (C1_ID, C2_ID, "link"))}, RemoveRef(ROOT, C1_ID, C2_ID),
                 Unreferenced(C1_ID, (LINKED,)), id="a link row for the pair is kept"),
    pytest.param({**MINE, "refs": ((C1_ID, C2_ID, "link"),)}, RemoveRef(ROOT, C1_ID, C2_ID), Unreferenced(C1_ID, (LINKED,)),
                 id="only a link row, never removed"),
    pytest.param({**MINE, "refs": ((C1_ID, C2_ID, "explicit"), (C1_ID, GHOST, "explicit"))}, RemoveRef(ROOT, C1_ID, C2_ID),
                 Unreferenced(C1_ID, (Reference(GHOST, None, None, "explicit"),)), id="the other references are kept"),
    pytest.param({"cards": ((HOME.id, C1),), "others": (DA,), "refs": ((C1_ID, DA_ID, "explicit"),)}, RemoveRef(ROOT, C1_ID, DA_ID),
                 Unreferenced(C1_ID, ()), id="a foreign target is removed (brd test_project_scope.py:866)"),
    pytest.param({**MINE, "refs": ((C1_ID, GHOST, "explicit"),)}, RemoveRef(ROOT, C1_ID, GHOST), Unreferenced(C1_ID, ()),
                 id="a target that is no entity is removed (brd test_cli.py:1172)"),
    pytest.param(MINE, RemoveRef(ROOT, C1_ID, "nope"), Unreferenced(C1_ID, ()), id="an unknown target, not checked"),
    pytest.param(MINE, RemoveRef(ROOT, C1_ID, C1_ID), Unreferenced(C1_ID, ()), id="the source itself, no refusal"),
    pytest.param(MINE, RemoveRef(Path("/elsewhere"), C1_ID, C2_ID), Outside("/elsewhere"),
                 id="outside every project"),
    pytest.param(MINE, RemoveRef(ROOT, GHOST, C1_ID), Nowhere(GHOST), id="an unknown source"),
    pytest.param({"cards": ((HOME.id, C1), (AWAY.id, CA))}, RemoveRef(ROOT, F1_ID, C1_ID), Alien(F1_ID, "card", AWAY),
                 id="a foreign source (brd test_project_scope.py:864)"),
])
def test_remove_ref(given, when, then):
    assert controller(**given).remove_ref(when) == then


def test_a_refused_remove_of_a_foreign_source_keeps_its_row():
    wiring = wired(cards=((HOME.id, C1), (AWAY.id, CA)), refs=((F1_ID, C1_ID, "explicit"),))
    wiring.board.remove_ref(RemoveRef(ROOT, F1_ID, C1_ID))
    assert _stored_refs(wiring) == {F1_ID: (Reference(C1_ID, "card", "A", "explicit"),)}
