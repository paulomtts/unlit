"""Use case: add a comment to a card or an issue of the current project."""
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import (
    AN_ID,
    AWAY,
    C1_ID,
    C2_ID,
    D1_ID,
    DA_ID,
    F1_ID,
    HOME,
    I1_ID,
    IA_ID,
    LATER,
    M1_ID,
    NOW,
    UNKNOWN,
    a_card,
    a_comment,
    a_doc,
    a_shown_detail,
    an_issue_value,
)
from unlit.modules.board.contract import (
    AddComment,
    Alien,
    Anonymous,
    Blank,
    BlockCard,
    CloseIssue,
    Comment,
    Commented,
    ListCards,
    ListComments,
    ListIssues,
    Mute,
    NextCards,
    Nowhere,
    Outside,
    Reference,
    ShowCard,
    Shown,
    Thread,
    UnblockCard,
    UpdateCard,
    UpdateIssue,
)

HERE = Path("/r/home")
STAMP = NOW.isoformat()
NEW = str(AN_ID)
C1 = a_card(id=C1_ID, title="Work")
C2 = a_card(id=C2_ID, title="Other", created_at=LATER)
F1 = a_card(id=F1_ID, title="Far")
I1 = an_issue_value(id=I1_ID, title="Mine")
IA = an_issue_value(id=IA_ID, title="Theirs")
D1 = (HOME.id, D1_ID, "document", "Notes", None)
DA = (AWAY.id, DA_ID, "document", "Far notes", None)
MINE = {"cards": ((HOME.id, C1),)}
MADE = Comment(id=NEW, entity_id=C1_ID, author="bob", body="one", created_at=STAMP)


def _made(entity_id: str, body: str, author: str) -> Comment:
    return Comment(id=NEW, entity_id=entity_id, author=author, body=body, created_at=STAMP)


@pytest.mark.parametrize("given, when, then", [
    pytest.param(MINE, AddComment(HERE, C1_ID, "one", "bob"), Commented(_made(C1_ID, "one", "bob")),
                 id="on a card, a new id, stamped now (brd test_comments.py:15)"),
    pytest.param({"issues": ((HOME.id, I1),)}, AddComment(HERE, I1_ID, "on issue", "claude"), Commented(_made(I1_ID, "on issue", "claude")),
                 id="on an issue (brd test_cli_issues.py:41)"),
    pytest.param(MINE, AddComment(HERE, C1_ID, "x", None), Commented(_made(C1_ID, "x", "alice")),
                 id="the default author when none is given (brd test_comments.py:65)"),
    pytest.param(MINE, AddComment(HERE, C1_ID, "x", ""), Commented(_made(C1_ID, "x", "alice")),
                 id="an empty author falls through to the default"),
    pytest.param(MINE, AddComment(HERE, C1_ID, "long\ntext\n", "bob"), Commented(_made(C1_ID, "long\ntext\n", "bob")),
                 id="the body is kept verbatim (brd test_cli_social.py:30)"),
    pytest.param({**MINE, "current": None}, AddComment(Path("/elsewhere"), C1_ID, "x", "bob"), Outside("/elsewhere"),
                 id="outside every project"),
    pytest.param({**MINE, "author": None}, AddComment(HERE, C1_ID, "x", None), Anonymous(), id="no author anywhere"),
    pytest.param({"author": None}, AddComment(HERE, UNKNOWN, "x", None), Anonymous(), id="no author wins over an unknown id"),
    pytest.param({}, AddComment(HERE, UNKNOWN, "hi", "bob"), Nowhere(UNKNOWN), id="an unknown id (brd test_comments.py:31)"),
    pytest.param(MINE, AddComment(HERE, C1_ID[:8], "hi", "bob"), Nowhere(C1_ID[:8]), id="a prefix is no id"),
    pytest.param(MINE, AddComment(HERE, "", "hi", "bob"), Nowhere(""), id="an empty id"),
    pytest.param({**MINE, "comments": (a_comment(),)}, AddComment(HERE, M1_ID, "hi", "bob"), Nowhere(M1_ID),
                 id="a comment id is no entity"),
    pytest.param({"cards": ((AWAY.id, F1),)}, AddComment(HERE, F1_ID, "hi", "bob"), Alien(F1_ID, "card", AWAY),
                 id="another project's card (brd test_project_scope.py:258 comments_add_foreign_card)"),
    pytest.param({"issues": ((AWAY.id, IA),)}, AddComment(HERE, IA_ID, "hi", "bob"), Alien(IA_ID, "issue", AWAY),
                 id="another project's issue (brd test_project_scope.py:605 comments_add_foreign_issue)"),
    pytest.param({"issues": ((AWAY.id, IA),)}, AddComment(HERE, IA_ID, "   ", "bob"), Alien(IA_ID, "issue", AWAY),
                 id="another project's issue with an empty body, owner first (brd test_project_scope.py:609)"),
    pytest.param({"others": (DA,)}, AddComment(HERE, DA_ID, "hi", "bob"), Alien(DA_ID, "document", AWAY),
                 id="another project's document, owner before capability (brd test_project_scope.py:613)"),
    pytest.param({"others": (D1,)}, AddComment(HERE, D1_ID, "hi", "bob"), Mute("document"),
                 id="an own document (brd test_comments.py:25)"),
    pytest.param({"others": (D1,)}, AddComment(HERE, D1_ID, " ", "bob"), Mute("document"),
                 id="an own document with an empty body, capability first"),
    pytest.param(MINE, AddComment(HERE, C1_ID, "   ", "bob"), Blank(), id="a body of spaces (brd test_comments.py:38)"),
    pytest.param(MINE, AddComment(HERE, C1_ID, "", "bob"), Blank(), id="an empty body"),
    pytest.param(MINE, AddComment(HERE, C1_ID, "\n", "bob"), Blank(), id="a body of a newline only"),
    pytest.param(MINE, AddComment(HERE, C1_ID, "\t", "bob"), Blank(), id="a body of a tab only"),
])
def test_add_comment(given, when, then):
    assert controller(**given).add_comment(when) == then


def test_an_added_comment_is_listed_and_shown_and_the_card_is_unchanged():
    board = controller(cards=((HOME.id, C1),))
    added = board.add_comment(AddComment(HERE, C1_ID, "one", "bob"))
    assert (added, board.list_comments(ListComments(HERE, C1_ID)), board.show(ShowCard(HERE, C1_ID))) == (
        Commented(MADE), Thread((MADE,), ("one",)), Shown(a_shown_detail(C1, comments=(MADE,))))


@pytest.mark.parametrize("given, when, target", [
    pytest.param(MINE, AddComment(HERE, C1_ID, "  ", "bob"), C1_ID, id="an empty body"),
    pytest.param({**MINE, "author": None}, AddComment(HERE, C1_ID, "x", None), C1_ID, id="no author"),
    pytest.param({"others": (D1,)}, AddComment(HERE, D1_ID, "hi", "bob"), D1_ID, id="an own document"),
    pytest.param({"issues": ((HOME.id, I1),)}, AddComment(HERE, I1_ID, "\n", "bob"), I1_ID, id="an empty body on an issue"),
])
def test_a_refused_comment_stores_nothing(given, when, target):
    board = controller(**given)
    board.add_comment(when)
    assert board.list_comments(ListComments(HERE, target)) == Thread(())


def test_every_detail_of_an_issue_carries_its_comment():
    board = controller(issues=((HOME.id, I1),))
    board.add_comment(AddComment(HERE, I1_ID, "on issue", "claude"))
    made = Comment(id=NEW, entity_id=I1_ID, author="claude", body="on issue", created_at=STAMP)
    shown = board.show(ShowCard(HERE, I1_ID))
    filed = board.list_issues(ListIssues(HERE, None))
    revised = board.update_issue(UpdateIssue(HERE, I1_ID, "Renamed", None))
    closed = board.close_issue(CloseIssue(HERE, I1_ID, "resolved"))
    assert (shown.detail.comments, filed.details[0].comments, revised.detail.comments, closed.detail.comments) == ((made,),) * 4


def test_every_detail_of_a_card_carries_its_comment():
    board = controller(cards=((HOME.id, C1), (HOME.id, C2)))
    board.add_comment(AddComment(HERE, C1_ID, "one", "bob"))
    listed = board.list_cards(ListCards(HERE, None, None))
    ready = board.next_cards(NextCards(HERE, None, None))
    updated = board.update(UpdateCard(HERE, C1_ID, "Renamed", None, None, None, False))
    blocked = board.block(BlockCard(HERE, C1_ID, C2_ID))
    unblocked = board.unblock(UnblockCard(HERE, C1_ID, C2_ID))
    assert (listed.details[0].comments, ready.details[0].comments, updated.detail.comments, blocked.detail.comments,
            unblocked.detail.comments) == ((MADE,),) * 5


@pytest.mark.parametrize("given, entity_id, body, refs", [
    pytest.param({"cards": ((HOME.id, C1), (HOME.id, C2))}, C1_ID, f"see [[{C2_ID}]]", (Reference(C2_ID, "card", "Other", "link"),),
                 id="a comment's link is its card's reference (brd test_comments.py:44)"),
    pytest.param({"cards": ((HOME.id, C1), (HOME.id, C2)), "refs": ((C1_ID, C2_ID, "explicit"),)}, C1_ID, f"see [[{C2_ID}]]",
                 (Reference(C2_ID, "card", "Other", "explicit"), Reference(C2_ID, "card", "Other", "link")),
                 id="beside an explicit one for the same target"),
    pytest.param({"cards": ((HOME.id, C1),), "documents": ((HOME.id, a_doc()),)}, C1_ID, "read [[Notes]]",
                 (Reference(D1_ID, "document", "notes", "link"),), id="a stem in another ascii case"),
    pytest.param({"cards": ((HOME.id, C2),), "issues": ((HOME.id, I1),)}, I1_ID, f"see [[{C2_ID}]]",
                 (Reference(C2_ID, "card", "Other", "link"),), id="a comment's link is its issue's reference"),
])
def test_a_comments_links_become_its_entitys_references(given, entity_id, body, refs):
    board = controller(**given)
    board.add_comment(AddComment(HERE, entity_id, body, "bob"))
    assert board.show(ShowCard(HERE, entity_id)).detail.refs == refs
