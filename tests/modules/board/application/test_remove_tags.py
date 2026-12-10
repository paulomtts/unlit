"""Use case: remove tags from a document of the current project."""
from pathlib import Path

import pytest

from tests.modules.board.application.wired import ROOT, Wired, controller, wired
from tests.modules.board.builders import AWAY, C1_ID, D1_ID, DA_ID, F1_ID, HOME, I1_ID, a_card, an_issue_value
from unlit.modules.board.contract import Alien, Malformed, Nowhere, Outside, RemoveTags, Untaggable, Untagged

D1 = (HOME.id, D1_ID, "document", "Notes", None)
DA = (AWAY.id, DA_ID, "document", "Far", None)
AB = {"others": (D1,), "tags": ((D1_ID, "a"), (D1_ID, "b"))}
CARD = {"cards": ((HOME.id, a_card(id=C1_ID)),)}
ISSUE = {"issues": ((HOME.id, an_issue_value(id=I1_ID)),)}
FAR_DOC = {"others": (D1, DA), "tags": ((DA_ID, "t"),)}
FAR_CARD = {"cards": ((AWAY.id, a_card(id=F1_ID)),)}


def _stored_tags(wiring: Wired) -> set[tuple[str, str]]:
    tags = wiring.app.ports.board.tags
    return {(row.entity_id, row.tag) for project in (HOME.id, AWAY.id) for row in tags.in_project(project)}


@pytest.mark.parametrize("given, when, then", [
    pytest.param(AB, RemoveTags(ROOT, D1_ID, ("a", "missing")), Untagged(D1_ID, ("b",)),
                 id="removes, an absent tag ignored (brd test_tags.py:25)"),
    pytest.param(AB, RemoveTags(ROOT, D1_ID, ("#A",)), Untagged(D1_ID, ("b",)), id="normalises"),
    pytest.param(AB, RemoveTags(ROOT, D1_ID, ("b", "a", "B")), Untagged(D1_ID, ()), id="every tag, one given twice"),
    pytest.param(AB, RemoveTags(Path("/elsewhere"), D1_ID, ("a",)), Outside("/elsewhere"),
                 id="outside every project"),
    pytest.param({}, RemoveTags(ROOT, "nope", ("a",)), Nowhere("nope"), id="an unknown id"),
    pytest.param(CARD, RemoveTags(ROOT, C1_ID, ("a",)), Untaggable("card"), id="a card"),
    pytest.param(ISSUE, RemoveTags(ROOT, I1_ID, ("bad tag",)), Untaggable("issue"), id="an issue with a bad tag, capability first"),
    pytest.param(FAR_DOC, RemoveTags(ROOT, DA_ID, ("t",)), Alien(DA_ID, "document", AWAY),
                 id="foreign document (brd test_project_scope.py:592)"),
    pytest.param(FAR_DOC, RemoveTags(ROOT, DA_ID, ("bad tag",)), Alien(DA_ID, "document", AWAY),
                 id="foreign document, a bad tag, ownership first"),
    pytest.param(FAR_CARD, RemoveTags(ROOT, F1_ID, ("a",)), Alien(F1_ID, "card", AWAY), id="foreign card"),
    pytest.param(AB, RemoveTags(ROOT, D1_ID, ("a", "bad tag")), Malformed("bad tag"), id="invalid, the raw value kept"),
])
def test_remove_tags(given, when, then):
    assert controller(**given).remove_tags(when) == then


@pytest.mark.parametrize("given, when, kept", [
    pytest.param(AB, RemoveTags(ROOT, D1_ID, ("a", "bad tag")), {(D1_ID, "a"), (D1_ID, "b")},
                 id="an invalid tag removes none of the batch"),
    pytest.param(FAR_DOC, RemoveTags(ROOT, DA_ID, ("t",)), {(DA_ID, "t")}, id="a foreign document's tags are kept"),
])
def test_a_refused_remove_leaves_the_tags_as_they_were(given, when, kept):
    wiring = wired(**given)
    wiring.board.remove_tags(when)
    assert _stored_tags(wiring) == kept
