"""Use case: delete a comment on a card or an issue of the current project."""
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import (
    AWAY,
    C1_ID,
    C2_ID,
    F1_ID,
    HOME,
    I1_ID,
    LATER,
    M1_ID,
    M2_ID,
    MA_ID,
    a_card,
    a_comment,
    a_shown_detail,
    an_issue_value,
)
from unlit.modules.board.contract import (
    DeleteComment,
    Erased,
    ListComments,
    Outside,
    Overseas,
    Reference,
    ShowCard,
    Shown,
    Thread,
    Unheard,
)

HERE = Path("/r/home")
C1 = a_card(id=C1_ID, title="Work")
F1 = a_card(id=F1_ID, title="Far")
I1 = an_issue_value(id=I1_ID, title="Mine")
M1 = a_comment(id=M1_ID, body="mine")
ASKED = a_comment(id=M2_ID, entity_id=I1_ID, body="q")
MA = a_comment(id=MA_ID, entity_id=F1_ID, body="there")
MINE = {"cards": ((HOME.id, C1),), "comments": (M1,)}
THEIRS = {"cards": ((AWAY.id, F1),), "comments": (MA,)}


@pytest.mark.parametrize("given, when, then", [
    pytest.param(MINE, DeleteComment(HERE, M1_ID), Erased(M1), id="an own card's comment (brd test_project_scope.py:929)"),
    pytest.param({"issues": ((HOME.id, I1),), "comments": (ASKED,)}, DeleteComment(HERE, M2_ID), Erased(ASKED),
                 id="an own issue's comment"),
    pytest.param({**MINE, "current": None}, DeleteComment(Path("/elsewhere"), M1_ID), Outside("/elsewhere"),
                 id="outside every project"),
    pytest.param({}, DeleteComment(HERE, "nope"), Unheard("nope"),
                 id="an unknown id (brd test_comments.py:53, test_project_scope.py:926)"),
    pytest.param(MINE, DeleteComment(HERE, M1_ID[:8]), Unheard(M1_ID[:8]), id="a prefix is no id"),
    pytest.param(MINE, DeleteComment(HERE, C1_ID), Unheard(C1_ID), id="a card id is no comment"),
    pytest.param(THEIRS, DeleteComment(HERE, MA_ID), Overseas(MA_ID, AWAY),
                 id="a comment on another project's card (brd test_project_scope.py:920)"),
])
def test_delete_comment(given, when, then):
    assert controller(**given).delete_comment(when) == then


def test_an_erased_comment_is_no_longer_listed_or_shown():
    board = controller(**MINE)
    board.delete_comment(DeleteComment(HERE, M1_ID))
    assert (board.list_comments(ListComments(HERE, C1_ID)), board.show(ShowCard(HERE, C1_ID))) == (Thread(()), Shown(a_shown_detail(C1)))


def test_a_refused_delete_of_another_projects_comment_keeps_it_brd_test_project_scope_937():
    board = controller(**THEIRS)
    board.delete_comment(DeleteComment(HERE, MA_ID))
    assert board.show(ShowCard(HERE, F1_ID)) == Shown(a_shown_detail(F1, (), AWAY, comments=(MA,)))


C2 = a_card(id=C2_ID, title="Other")
LINKS_C2 = a_comment(id=M1_ID, body=f"see [[{C2_ID}]]")
ALSO_C2 = a_comment(id=M2_ID, body=f"and [[{C2_ID}]]", created_at=LATER)


@pytest.mark.parametrize("comments, refs", [
    pytest.param((LINKS_C2,), (), id="the only comment linking a card takes its reference with it (brd test_comments.py:50)"),
    pytest.param((LINKS_C2, ALSO_C2), (Reference(C2_ID, "card", "Other", "link"),), id="another comment still linking it keeps it"),
])
def test_deleting_a_comment_reindexes_its_entity(comments, refs):
    board = controller(cards=((HOME.id, C1), (HOME.id, C2)), comments=comments, refs=((C1_ID, C2_ID, "link"),))
    board.delete_comment(DeleteComment(HERE, M1_ID))
    assert board.show(ShowCard(HERE, C1_ID)).detail.refs == refs
