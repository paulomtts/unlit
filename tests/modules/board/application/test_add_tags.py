"""Use case: add tags to a document of the current project."""
from pathlib import Path

import pytest

from tests.modules.board.application.wired import ROOT, Wired, controller, wired
from tests.modules.board.builders import AWAY, C1_ID, D1_ID, DA_ID, F1_ID, HOME, I1_ID, a_card, an_issue_value
from unlit.modules.board.contract import AddTags, Alien, Malformed, Nowhere, Outside, Tagged, Untaggable

D1 = (HOME.id, D1_ID, "document", "Notes", None)
DA = (AWAY.id, DA_ID, "document", "Far", None)
MINE = {"others": (D1,)}
CARD = {"cards": ((HOME.id, a_card(id=C1_ID)),)}
ISSUE = {"issues": ((HOME.id, an_issue_value(id=I1_ID)),)}
FAR_DOC = {"others": (D1, DA)}
FAR_CARD = {"cards": ((AWAY.id, a_card(id=F1_ID)),)}


def _stored_tags(wiring: Wired) -> set[tuple[str, str]]:
    tags = wiring.app.ports.board.tags
    return {(row.entity_id, row.tag) for project in (HOME.id, AWAY.id) for row in tags.in_project(project)}


@pytest.mark.parametrize("given, when, then", [
    pytest.param(MINE, AddTags(ROOT, D1_ID, ("B", "a", "b")), Tagged(D1_ID, ("a", "b")),
                 id="adds sorted, a repeat stored once (brd test_tags.py:24)"),
    pytest.param(MINE, AddTags(ROOT, D1_ID, ("Design", "#wip")), Tagged(D1_ID, ("design", "wip")),
                 id="normalises (brd test_cli_docs.py:21)"),
    pytest.param({**MINE, "tags": ((D1_ID, "one"),)}, AddTags(ROOT, D1_ID, ("two", "one")), Tagged(D1_ID, ("one", "two")),
                 id="keeps the existing ones (brd test_cli_docs.py:88)"),
    pytest.param(MINE, AddTags(ROOT, D1_ID, ("A", "a", "#a")), Tagged(D1_ID, ("a",)), id="one tag in three spellings is stored once"),
    pytest.param(MINE, AddTags(Path("/elsewhere"), D1_ID, ("x",)), Outside("/elsewhere"),
                 id="outside every project"),
    pytest.param(MINE, AddTags(Path("/elsewhere"), D1_ID, ("bad tag",)), Outside("/elsewhere"),
                 id="outside every project, before the tags"),
    pytest.param({}, AddTags(ROOT, "nope", ("x",)), Nowhere("nope"), id="an unknown id (brd test_cli_social.py:45)"),
    pytest.param(MINE, AddTags(ROOT, D1_ID[:8], ("x",)), Nowhere(D1_ID[:8]), id="an id is matched exactly, never by prefix"),
    pytest.param(CARD, AddTags(ROOT, C1_ID, ("x",)), Untaggable("card"), id="a card (brd test_cli_social.py:44, test_tags.py:36)"),
    pytest.param(ISSUE, AddTags(ROOT, I1_ID, ("x",)), Untaggable("issue"), id="an issue"),
    pytest.param(CARD, AddTags(ROOT, C1_ID, ("bad tag",)), Untaggable("card"), id="a card with a bad tag, capability first"),
    pytest.param(FAR_DOC, AddTags(ROOT, DA_ID, ("x",)), Alien(DA_ID, "document", AWAY),
                 id="foreign document (brd test_project_scope.py:584)"),
    pytest.param(FAR_DOC, AddTags(ROOT, DA_ID, ("bad tag",)), Alien(DA_ID, "document", AWAY),
                 id="foreign document, a bad tag, ownership first (brd test_project_scope.py:588)"),
    pytest.param(FAR_CARD, AddTags(ROOT, F1_ID, ("x",)), Alien(F1_ID, "card", AWAY),
                 id="foreign card, not untaggable (brd test_project_scope.py:600)"),
    pytest.param(MINE, AddTags(ROOT, D1_ID, ("good", "bad tag")), Malformed("bad tag"),
                 id="invalid, the raw value kept (brd test_tags.py:29)"),
    pytest.param(MINE, AddTags(ROOT, D1_ID, ("#Bad Tag", "worse tag")), Malformed("#Bad Tag"), id="the first refused tag, as typed"),
])
def test_add_tags(given, when, then):
    assert controller(**given).add_tags(when) == then


@pytest.mark.parametrize("given, when, kept", [
    pytest.param({**MINE, "tags": ((D1_ID, "one"),)}, AddTags(ROOT, D1_ID, ("good", "bad tag")), {(D1_ID, "one")},
                 id="an invalid tag writes none of the batch (brd test_tags.py:33)"),
    pytest.param({**FAR_DOC, "tags": ((DA_ID, "t"),)}, AddTags(ROOT, DA_ID, ("x",)), {(DA_ID, "t")}, id="a foreign document"),
    pytest.param({**CARD, **MINE, "tags": ((D1_ID, "one"),)}, AddTags(ROOT, C1_ID, ("x",)), {(D1_ID, "one")}, id="a card"),
    pytest.param({**MINE, "tags": ((D1_ID, "one"),)}, AddTags(ROOT, "nope", ("x",)), {(D1_ID, "one")}, id="an unknown id"),
])
def test_a_refused_add_leaves_the_tags_as_they_were(given, when, kept):
    wiring = wired(**given)
    wiring.board.add_tags(when)
    assert _stored_tags(wiring) == kept
