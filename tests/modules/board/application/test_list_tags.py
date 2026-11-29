"""Use case: list one entity's tags, or every tag of the current project with how many entities hold it."""
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import AWAY, C1_ID, D1_ID, D2_ID, D3_ID, DA_ID, F1_ID, HOME, ROOT, a_card
from unlit.modules.board.contract import Alien, Labels, ListTags, Nowhere, Outside, TagCount, Tally

D1 = (HOME.id, D1_ID, "document", "Notes", None)
D2 = (HOME.id, D2_ID, "document", "Two", None)
DA = (AWAY.id, DA_ID, "document", "Far", None)
D3_AWAY = (AWAY.id, D3_ID, "document", "Farther", None)
CARD = {"cards": ((HOME.id, a_card(id=C1_ID)),)}
SCOPED = {"others": (D1, DA, D3_AWAY), "tags": ((D1_ID, "x"), (DA_ID, "x"), (D3_ID, "x"), (D3_ID, "y"))}


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"others": (D1,), "tags": ((D1_ID, "b"),)}, ListTags(ROOT, D1_ID), Labels(D1_ID, ("b",)),
                 id="one document's tags (brd test_tags.py:26)"),
    pytest.param({"others": (D1,), "tags": ((D1_ID, "b"), (D1_ID, "a"))}, ListTags(ROOT, D1_ID), Labels(D1_ID, ("a", "b")),
                 id="ascending"),
    pytest.param(CARD, ListTags(ROOT, C1_ID), Labels(C1_ID, ()), id="an own card, no capability check (brd cli/tags.py:52)"),
    pytest.param({"others": (D1, D2), "tags": ((D1_ID, "x"), (D1_ID, "y"), (D2_ID, "x"))}, ListTags(ROOT, None),
                 Tally((TagCount("x", 2), TagCount("y", 1))), id="every tag with its count, by tag (brd test_tags.py:42)"),
    pytest.param({"others": (D1,)}, ListTags(ROOT, None), Tally(()), id="no tags (brd test_cli_social.py:46)"),
    pytest.param(SCOPED, ListTags(ROOT, None), Tally((TagCount("x", 1),)),
                 id="only this project's entities count (brd test_project_scope.py:904)"),
    pytest.param({"current": None}, ListTags(Path("/elsewhere"), None), Outside("/elsewhere"), id="outside every project, no id"),
    pytest.param({"others": (D1,), "current": None}, ListTags(Path("/elsewhere"), D1_ID), Outside("/elsewhere"),
                 id="outside every project, an id"),
    pytest.param({}, ListTags(ROOT, "nope"), Nowhere("nope"), id="an unknown id"),
    pytest.param(SCOPED, ListTags(ROOT, DA_ID), Alien(DA_ID, "document", AWAY), id="foreign document (brd test_project_scope.py:596)"),
    pytest.param({"cards": ((AWAY.id, a_card(id=F1_ID)),)}, ListTags(ROOT, F1_ID), Alien(F1_ID, "card", AWAY), id="foreign card"),
])
def test_list_tags(given, when, then):
    assert controller(**given).list_tags(when) == then
