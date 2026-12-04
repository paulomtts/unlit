from pathlib import Path

import pytest

from tests.fakes.fake_runs_board import FakeRunsBoard
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.domain.errors import BoardError
from unlit.modules.runs.domain.published import Card, CardNode

REPO = Path("/w/repo")


def a_board_of_two_milestones() -> FakeRunsBoard:
    fake = FakeRunsBoard()
    fake.board.add_card("Milestone 3", card_id="m3")
    fake.board.add_card("Story A", card_id="a", parent_id="m3")
    fake.board.add_card("Subtask A1", card_id="a1", parent_id="a", status="done")
    fake.board.add_card("Milestone 4", card_id="m4")
    return fake


def test_roots_and_tree_answer_runs_card_nodes_with_their_children():
    fake = a_board_of_two_milestones()
    board: RunsBoard = fake
    empty: RunsBoard = FakeRunsBoard()

    roots = board.roots(repo_dir=REPO)
    tree = board.tree("a")

    assert (
        [(root.id, [story.id for story in root.children]) for root in roots],
        roots[0].children[0].children[0].id,
        (tree.id, tree.children[0].id, tree.children[0].status, type(tree.children[0]) is CardNode),
        fake.board.call_dirs,
        empty.roots(),
    ) == ([("m3", ["a"]), ("m4", [])], "a1", ("a", "a1", "done", True), [REPO, None], [])


def test_a_missing_card_is_runs_board_error():
    board: RunsBoard = FakeRunsBoard()

    with pytest.raises(BoardError) as raised:
        board.tree("nope")

    assert (raised.value.message, raised.value.error_type) == ("no card with id nope", "CardNotFoundError")


@pytest.mark.parametrize("arrange, act, message", [
    pytest.param(lambda fake: setattr(fake, "down", True), lambda board: board.roots(), "the board is down",
                 id="a down board refuses the roots"),
    pytest.param(lambda fake: setattr(fake, "down", True), lambda board: board.tree("a"), "the board is down",
                 id="a down board refuses a tree"),
    pytest.param(lambda fake: fake.failing.add("a"), lambda board: board.tree("a"), "card a is failing",
                 id="a failing card refuses its tree"),
    pytest.param(lambda fake: setattr(fake, "down", True), lambda board: board.show("a"), "the board is down",
                 id="a down board refuses a show"),
    pytest.param(lambda fake: fake.failing.add("a"), lambda board: board.show("a"), "card a is failing",
                 id="a failing card refuses its show"),
])
def test_a_down_or_failing_board_reaches_nothing(arrange, act, message):
    fake = a_board_of_two_milestones()
    arrange(fake)
    board: RunsBoard = fake

    with pytest.raises(BoardError) as raised:
        act(board)

    assert (raised.value.message, raised.value.error_type, fake.board.calls) == (message, None, [])


def test_show_answers_one_runs_card_with_its_parent_status_and_blockers():
    fake = a_board_of_two_milestones()
    fake.board.add_card("Story B", card_id="b", parent_id="m3", blocked_by=["m4"])
    board: RunsBoard = fake

    card = board.show("b", repo_dir=REPO)

    assert (type(card) is Card, card.id, card.title, card.parent_id, card.status, card.blocked_by, fake.board.call_dirs) == (
        True, "b", "Story B", "m3", "blocked", ["m4"], [REPO],
    )


def test_a_missing_card_shown_is_runs_board_error():
    board: RunsBoard = FakeRunsBoard()

    with pytest.raises(BoardError) as raised:
        board.show("nope")

    assert (raised.value.message, raised.value.error_type) == (
        "no card, issue, or document with id nope", "CardNotFoundError",
    )


def test_each_show_is_journalled_into_a_shared_journal_before_it_is_answered_or_refused():
    journal: list[tuple] = [("before",)]
    fake = FakeRunsBoard(journal=journal)
    fake.board.add_card("Story A", card_id="a")
    fake.failing = {"b"}
    board: RunsBoard = fake

    shown = board.show("a", repo_dir=REPO)
    with pytest.raises(BoardError):
        board.show("b")

    assert (shown.id, fake.journal is journal) == ("a", True)
    assert journal == [("before",), ("show", "a", REPO), ("show", "b", None)]
