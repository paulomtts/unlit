"""Use case: list the comments of a card or an issue of the current project, oldest first."""
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import (
    AWAY,
    C1_ID,
    C2_ID,
    D1_ID,
    F1_ID,
    GHOST,
    HOME,
    I1_ID,
    IA_ID,
    LATER,
    M1_ID,
    M2_ID,
    MA_ID,
    OLD,
    UNKNOWN,
    a_card,
    a_comment,
    an_issue_value,
)
from unlit.modules.board.contract import Alien, ListComments, Nowhere, Outside, Thread

HERE = Path("/r/home")
C1 = a_card(id=C1_ID, title="Work")
F1 = a_card(id=F1_ID, title="Far")
I1 = an_issue_value(id=I1_ID, title="Mine")
IA = an_issue_value(id=IA_ID, title="Theirs")
D1 = (HOME.id, D1_ID, "document", "Notes", None)
MINE = {"cards": ((HOME.id, C1),)}
ONE = a_comment(id=M1_ID, body="one", created_at=OLD)
TWO = a_comment(id=M2_ID, body="two", created_at=LATER)
A = a_comment(id=M2_ID, body="a", created_at=OLD)
B = a_comment(id=M1_ID, body="b", created_at=OLD)
ASKED = a_comment(id=M1_ID, entity_id=I1_ID, body="q")
MA = a_comment(id=MA_ID, entity_id=F1_ID, body="there")
LINKING = a_comment(id=M1_ID, body=f"see [[{C2_ID}|that]] and [[{GHOST}]]")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({**MINE, "comments": (TWO, ONE)}, ListComments(HERE, C1_ID), Thread((ONE, TWO), ("one", "two")),
                 id="oldest first (brd test_comments.py:21)"),
    pytest.param({**MINE, "comments": (A, B)}, ListComments(HERE, C1_ID), Thread((A, B), ("a", "b")),
                 id="equal times keep the order stored, not the id order"),
    pytest.param(MINE, ListComments(HERE, C1_ID), Thread(()), id="none"),
    pytest.param({"issues": ((HOME.id, I1),), "comments": (ASKED,)}, ListComments(HERE, I1_ID), Thread((ASKED,), ("q",)),
                 id="an issue's"),
    pytest.param({"others": (D1,)}, ListComments(HERE, D1_ID), Thread(()), id="an own document, no capability check"),
    pytest.param({**MINE, "current": None}, ListComments(Path("/elsewhere"), C1_ID), Outside("/elsewhere"),
                 id="outside every project"),
    pytest.param({}, ListComments(HERE, UNKNOWN), Nowhere(UNKNOWN), id="an unknown id (brd test_comments.py:34)"),
    pytest.param({"cards": ((AWAY.id, F1),), "comments": (MA,)}, ListComments(HERE, F1_ID), Alien(F1_ID, "card", AWAY),
                 id="another project's card (brd test_project_scope.py:620 comments_list_foreign_card)"),
    pytest.param({"issues": ((AWAY.id, IA),)}, ListComments(HERE, IA_ID), Alien(IA_ID, "issue", AWAY),
                 id="another project's issue (brd test_project_scope.py:616)"),
    pytest.param({"cards": ((HOME.id, C1), (HOME.id, a_card(id=C2_ID, title="Other"))), "comments": (LINKING,)},
                 ListComments(HERE, C1_ID), Thread((LINKING,), (f"see [[that]] and [[{GHOST}]] (unresolved)",)),
                 id="each body rendered, in order (brd pretty.py:115)"),
])
def test_list_comments(given, when, then):
    assert controller(**given).list_comments(when) == then
