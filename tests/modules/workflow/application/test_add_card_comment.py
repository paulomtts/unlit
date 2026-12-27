"""Integration: one comment added to a card of the board of an absolute repository through the controller, answered as
a result, and read back through the controller."""

from pathlib import Path
from uuid import UUID

import pytest

from tests.fakes.edges import SANDBOX
from tests.modules.workflow.application.wired import REPO, wired
from unlit.modules.workflow.contract import (
    AddCardComment,
    BoardComment,
    BoardRefused,
    Card,
    CardCommentAdded,
    CardCommentsListed,
    ListCardComments,
    StepRefused,
)

CARD, OTHER, ABSENT = (str(UUID(int=number)) for number in range(431, 434))
CARDS = (Card(id=CARD, title="Card", status="todo"), Card(id=OTHER, title="Other", status="todo"))
ELSEWHERE = SANDBOX / "elsewhere"
BODY = "  first line\nsecond line — ü  "


@pytest.mark.parametrize("given, when, then", [
    pytest.param(CARDS, AddCardComment(REPO, ABSENT, "note", "ana"),
                 BoardRefused(f"no entity with id {ABSENT}", "EntityNotFoundError"),
                 id="an unknown card is refused with the board's message and type"),
    pytest.param(CARDS, AddCardComment(REPO, CARD, "  \n ", "ana"), BoardRefused("comment body is empty", "EmptyCommentError"),
                 id="a blank body is refused"),
    pytest.param(CARDS, AddCardComment(REPO, CARD, "", "ana"), BoardRefused("comment body is empty", "EmptyCommentError"),
                 id="an empty body is refused"),
    pytest.param(CARDS, AddCardComment(ELSEWHERE, CARD, "note", "ana"),
                 BoardRefused(f"no registered project at or above {ELSEWHERE}; run `unlit init` there", "ProjectNotFoundError"),
                 id="a folder with no project is refused"),
    pytest.param(CARDS, AddCardComment(Path("repo"), CARD, "note", "ana"),
                 StepRefused("add_card_comment needs an absolute path for repo, got PosixPath('repo')"),
                 id="a relative repo is refused before the board"),
    pytest.param(CARDS, AddCardComment(None, CARD, "note", "ana"),
                 StepRefused("add_card_comment needs an absolute path for repo, got None"),
                 id="a repo that is no path is refused before the board"),
])
def test_add_card_comment(given, when, then):
    w = wired(cards=given)

    assert w.workflow.add_card_comment(when) == then


def test_a_comment_is_added_and_read_back_with_its_body_kept_exactly():
    w = wired(cards=CARDS)

    added = w.workflow.add_card_comment(AddCardComment(REPO, CARD, BODY, "ana"))

    assert isinstance(added, CardCommentAdded)
    assert added.comment_id != ""
    assert w.workflow.list_card_comments(ListCardComments(REPO, CARD)) == CardCommentsListed(
        (BoardComment(id=added.comment_id, body=BODY, author="ana"),)
    )
    assert w.workflow.list_card_comments(ListCardComments(REPO, OTHER)) == CardCommentsListed(())


def test_adding_the_same_comment_twice_adds_two_comments():
    w = wired(cards=CARDS)
    command = AddCardComment(REPO, CARD, "note", "ana")

    first = w.workflow.add_card_comment(command)
    second = w.workflow.add_card_comment(command)

    assert isinstance(first, CardCommentAdded)
    assert isinstance(second, CardCommentAdded)
    assert first.comment_id != second.comment_id
    assert w.workflow.list_card_comments(ListCardComments(REPO, CARD)) == CardCommentsListed((
        BoardComment(id=first.comment_id, body="note", author="ana"),
        BoardComment(id=second.comment_id, body="note", author="ana"),
    ))


def test_a_refused_comment_writes_nothing():
    w = wired(cards=CARDS)

    refused = w.workflow.add_card_comment(AddCardComment(REPO, CARD, "  \n ", "ana"))

    assert refused == BoardRefused("comment body is empty", "EmptyCommentError")
    assert w.workflow.list_card_comments(ListCardComments(REPO, CARD)) == CardCommentsListed(())


def test_an_absolute_repo_given_as_text_is_accepted():
    w = wired(cards=CARDS)

    added = w.workflow.add_card_comment(AddCardComment(str(REPO), CARD, "note", "ana"))

    assert isinstance(added, CardCommentAdded)
    assert w.workflow.list_card_comments(ListCardComments(REPO, CARD)) == CardCommentsListed(
        (BoardComment(id=added.comment_id, body="note", author="ana"),)
    )
