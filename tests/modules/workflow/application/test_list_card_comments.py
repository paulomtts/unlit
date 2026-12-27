"""Integration: every comment of one card of the board of an absolute repository, oldest first, listed through the
controller and answered as a result."""

from pathlib import Path
from uuid import UUID

import pytest

from tests.fakes.edges import SANDBOX
from tests.modules.workflow.application.wired import REPO, wired
from unlit.modules.workflow.contract import BoardComment, BoardRefused, Card, CardCommentsListed, ListCardComments, StepRefused

CARD, QUIET, OTHER, ABSENT = (str(UUID(int=number)) for number in range(441, 445))
CARDS = (
    Card(id=CARD, title="Card", status="todo"),
    Card(id=QUIET, title="Quiet", status="todo"),
    Card(id=OTHER, title="Other", status="todo"),
)
ELSEWHERE = SANDBOX / "elsewhere"


@pytest.mark.parametrize("given, when, then", [
    pytest.param(CARDS, ListCardComments(REPO, QUIET), CardCommentsListed(()),
                 id="a card with no comment lists none"),
    pytest.param(CARDS, ListCardComments(REPO, ABSENT), BoardRefused(f"no entity with id {ABSENT}", "EntityNotFoundError"),
                 id="an unknown card is refused with the board's message and type"),
    pytest.param(CARDS, ListCardComments(ELSEWHERE, CARD),
                 BoardRefused(f"no registered project at or above {ELSEWHERE}; run `unlit init` there", "ProjectNotFoundError"),
                 id="a folder with no project is refused"),
    pytest.param(CARDS, ListCardComments(Path("repo"), CARD),
                 StepRefused("list_card_comments needs an absolute path for repo, got PosixPath('repo')"),
                 id="a relative repo is refused before the board"),
    pytest.param(CARDS, ListCardComments("  ", CARD),
                 StepRefused("list_card_comments needs an absolute path for repo, got '  '"),
                 id="a blank repo is refused before the board"),
])
def test_list_card_comments(given, when, then):
    w = wired(cards=given)

    assert w.workflow.list_card_comments(when) == then


def test_comments_are_listed_oldest_first_with_id_body_and_author():
    w = wired(cards=CARDS)
    board = w.app.workflow_board
    first = board.comment_add(CARD, "first", author="ana", repo_dir=REPO)
    board.comment_add(OTHER, "not this card's", author="ana", repo_dir=REPO)
    second = board.comment_add(CARD, "second", author="bo", repo_dir=REPO)
    third = board.comment_add(CARD, "third", author="ana", repo_dir=REPO)

    assert w.workflow.list_card_comments(ListCardComments(REPO, CARD)) == CardCommentsListed((
        BoardComment(id=first, body="first", author="ana"),
        BoardComment(id=second, body="second", author="bo"),
        BoardComment(id=third, body="third", author="ana"),
    ))
