"""Use case: add an explicit reference from an entity of the current project to an entity of any project."""
from pathlib import Path

import pytest

from tests.modules.board.application.wired import ROOT, Wired, controller, wired
from tests.modules.board.builders import AWAY, C1_ID, C2_ID, D1_ID, DA_ID, F1_ID, GHOST, HOME, IA_ID, a_card, an_issue_value
from unlit.modules.board.contract import AddRef, Alien, Nowhere, Outside, Reference, Referenced, Reflexive

ELSEWHERE = Path("/elsewhere")
C1 = a_card(id=C1_ID, title="A")
C2 = a_card(id=C2_ID, title="B")
CA = a_card(id=F1_ID, title="Far")
D1 = (HOME.id, D1_ID, "document", "Notes", None)
DA = (AWAY.id, DA_ID, "document", "Far notes", None)
IA = an_issue_value(id=IA_ID, title="Far issue")
MINE = {"cards": ((HOME.id, C1), (HOME.id, C2))}
WITH_FAR = {"cards": ((HOME.id, C1), (AWAY.id, CA)), "others": (DA,), "issues": ((AWAY.id, IA),)}
TO_C2 = Reference(C2_ID, "card", "B", "explicit")


def _stored_refs(wiring: Wired) -> dict[str, tuple[Reference, ...]]:
    refs = wiring.app.ports.board.refs
    return {**refs.outgoing_in(HOME.id), **refs.outgoing_in(AWAY.id)}


@pytest.mark.parametrize("given, when, then", [
    pytest.param(MINE, AddRef(ROOT, C1_ID, C2_ID), Referenced(C1_ID, (TO_C2,)), id="adds (brd test_cli_social.py:49)"),
    pytest.param({**MINE, "refs": ((C1_ID, C2_ID, "explicit"),)}, AddRef(ROOT, C1_ID, C2_ID), Referenced(C1_ID, (TO_C2,)),
                 id="a repeat is ignored (brd test_refs.py:122)"),
    pytest.param({**MINE, "refs": ((C1_ID, C2_ID, "link"),)}, AddRef(ROOT, C1_ID, C2_ID),
                 Referenced(C1_ID, (TO_C2, Reference(C2_ID, "card", "B", "link"))), id="keeps a link row beside it"),
    pytest.param({**MINE, "refs": ((C1_ID, GHOST, "explicit"),)}, AddRef(ROOT, C1_ID, C2_ID),
                 Referenced(C1_ID, (Reference(GHOST, None, None, "explicit"), TO_C2)),
                 id="answers every outgoing reference by id, one to no entity read null (brd test_refs.py:148)"),
    pytest.param(WITH_FAR, AddRef(ROOT, C1_ID, DA_ID), Referenced(C1_ID, (Reference(DA_ID, "document", "Far notes", "explicit"),)),
                 id="a foreign document target (brd test_project_scope.py:870)"),
    pytest.param(WITH_FAR, AddRef(ROOT, C1_ID, IA_ID), Referenced(C1_ID, (Reference(IA_ID, "issue", "Far issue", "explicit"),)),
                 id="a foreign issue target (brd test_cli.py:1255)"),
    pytest.param({"cards": ((HOME.id, C1),), "others": (D1,)}, AddRef(ROOT, D1_ID, C1_ID),
                 Referenced(D1_ID, (Reference(C1_ID, "card", "A", "explicit"),)), id="a document source"),
    pytest.param(MINE, AddRef(ELSEWHERE, C1_ID, C2_ID), Outside("/elsewhere"), id="outside every project"),
    pytest.param({}, AddRef(ELSEWHERE, GHOST, GHOST), Outside("/elsewhere"), id="outside wins over a bad source"),
    pytest.param(MINE, AddRef(ROOT, GHOST, C1_ID), Nowhere(GHOST), id="an unknown source (brd test_refs.py:114)"),
    pytest.param(MINE, AddRef(ROOT, C1_ID[:8], C2_ID), Nowhere(C1_ID[:8]), id="a source is matched exactly, never by prefix"),
    pytest.param(WITH_FAR, AddRef(ROOT, F1_ID, C1_ID), Alien(F1_ID, "card", AWAY), id="a foreign source (brd test_project_scope.py:575)"),
    pytest.param(WITH_FAR, AddRef(ROOT, DA_ID, C1_ID), Alien(DA_ID, "document", AWAY), id="a foreign document source"),
    pytest.param(WITH_FAR, AddRef(ROOT, F1_ID, "nope"), Alien(F1_ID, "card", AWAY), id="a foreign source before an unknown target"),
    pytest.param(MINE, AddRef(ROOT, C1_ID, "nope"), Nowhere("nope"), id="an unknown target (brd test_project_scope.py:883)"),
    pytest.param(MINE, AddRef(ROOT, C1_ID, C2_ID[:8]), Nowhere(C2_ID[:8]), id="a target is matched exactly, never by prefix"),
    pytest.param(MINE, AddRef(ROOT, C1_ID, C1_ID), Reflexive(C1_ID), id="self (brd test_refs.py:110)"),
    pytest.param({}, AddRef(ROOT, GHOST, GHOST), Nowhere(GHOST), id="unknown self, the source's error first"),
    pytest.param({"cards": ((AWAY.id, CA),)}, AddRef(ROOT, F1_ID, F1_ID), Alien(F1_ID, "card", AWAY),
                 id="foreign self, the source's error first"),
])
def test_add_ref(given, when, then):
    assert controller(**given).add_ref(when) == then


SEEDED = ((C1_ID, C2_ID, "link"),)


@pytest.mark.parametrize("given, when", [
    pytest.param(MINE, AddRef(ELSEWHERE, C1_ID, C2_ID), id="outside every project"),
    pytest.param(MINE, AddRef(ROOT, GHOST, C1_ID), id="an unknown source"),
    pytest.param({"cards": (*MINE["cards"], (AWAY.id, CA))}, AddRef(ROOT, F1_ID, C1_ID),
                 id="a foreign source (brd test_project_scope.py:882)"),
    pytest.param(MINE, AddRef(ROOT, C1_ID, "nope"), id="an unknown target (brd test_project_scope.py:885)"),
    pytest.param(MINE, AddRef(ROOT, C1_ID, C1_ID), id="self"),
])
def test_a_refused_add_leaves_the_references_as_they_were(given, when):
    wiring = wired(**given, refs=SEEDED)
    wiring.board.add_ref(when)
    assert _stored_refs(wiring) == {C1_ID: (Reference(C2_ID, "card", "B", "link"),)}
