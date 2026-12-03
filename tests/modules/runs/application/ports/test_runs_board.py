import threading
from pathlib import Path

import pytest

from tests.fakes.fake_runs_board import FakeRunsBoard
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.domain.board import BoardComment
from unlit.modules.runs.domain.errors import BoardError, BoardLockError

REPO = Path("/w/repo")


def seeded(*card_ids: str) -> FakeRunsBoard:
    fake = FakeRunsBoard()
    for card_id in card_ids:
        fake.board.add_card(card_id, card_id=card_id)
    return fake


def test_comment_list_answers_runs_comments_oldest_first():
    fake = seeded("T")
    fake.board.add_comment("T", "first", author="reviewer", comment_id="c1")
    fake.board.add_comment("T", "second", comment_id="c2")
    board: RunsBoard = fake
    assert board.comment_list("T") == [BoardComment(id="c1", body="first", author="reviewer"),
                                       BoardComment(id="c2", body="second", author="unlit")]


def test_comment_add_answers_the_new_id_and_keeps_the_body_byte_for_byte():
    body = "  leading space\n$(touch pwned)\n`echo x`\n\ttab, accents é, check ✓\n"
    fake = seeded("T")
    board: RunsBoard = fake
    new_id = board.comment_add("T", body)
    assert board.comment_list("T") == [BoardComment(id=new_id, body=body, author="unlit")]
    assert fake.board.writes == [("comment_add", "T", body, "unlit")]


def test_the_same_comment_twice_is_two_comments():
    fake = seeded("T")
    board: RunsBoard = fake
    first = board.comment_add("T", "same", author="reviewer")
    second = board.comment_add("T", "same", author="reviewer")
    assert (first != second, [each.id for each in board.comment_list("T")]) == (True, [first, second])


@pytest.mark.parametrize("when, then", [
    pytest.param(lambda board: board.comment_add("nope", "orphan"), ("no entity with id nope", "EntityNotFoundError"),
                 id="comment_add on an unknown card"),
    pytest.param(lambda board: board.comment_add("T", "  \n\t"), ("comment body is empty", "EmptyCommentError"),
                 id="a whitespace-only comment body"),
    pytest.param(lambda board: board.comment_list("nope"), ("no entity with id nope", "EntityNotFoundError"),
                 id="comment_list of an unknown card"),
])
def test_a_board_refusal_is_runs_board_error(when, then):
    fake = seeded("T")
    board: RunsBoard = fake
    with pytest.raises(BoardError) as raised:
        when(board)
    assert (raised.value.message, raised.value.error_type, fake.board.writes) == (*then, [])


def test_the_write_lock_is_reentrant_and_records_its_repo_dir():
    fake = FakeRunsBoard()
    board: RunsBoard = fake
    with board.write_lock(REPO), board.write_lock(None):
        held = (fake.board.lock_held, fake.board.lock_entries)
    assert (held, fake.board.lock_held, fake.board.lock_dirs) == ((True, 1), False, [REPO, None])


def test_calls_say_whether_the_calling_thread_held_the_lock():
    fake = seeded("T")
    board: RunsBoard = fake
    with board.write_lock(REPO):
        board.comment_list("T", repo_dir=REPO)
        other = threading.Thread(target=board.comment_list, args=("T",))
        other.start()
        other.join()
    assert (fake.board.calls, fake.board.call_dirs) == ([("comment_list", True), ("comment_list", False)], [REPO, None])


@pytest.mark.parametrize("arrange, when, message", [
    pytest.param(lambda fake: setattr(fake, "down", True), lambda board: board.comment_list("T"), "the board is down",
                 id="a down board refuses a read"),
    pytest.param(lambda fake: setattr(fake, "down", True), lambda board: board.comment_add("T", "x"),
                 "the board is down", id="a down board refuses a write"),
    pytest.param(lambda fake: fake.failing.add("T"), lambda board: board.comment_add("T", "x"), "card T is failing",
                 id="a failing card refuses a write"),
    pytest.param(lambda fake: fake.failing.add("T"), lambda board: board.comment_list("T"), "card T is failing",
                 id="a failing card refuses a read"),
])
def test_a_scripted_failure_reaches_nothing(arrange, when, message):
    fake = seeded("T")
    arrange(fake)
    board: RunsBoard = fake
    with pytest.raises(BoardError) as raised:
        when(board)
    assert (raised.value.message, raised.value.error_type, fake.board.calls, fake.board.writes) == (message, None, [], [])


def test_a_failing_card_leaves_the_other_cards_alone():
    fake = seeded("T", "U")
    fake.failing.add("T")
    board: RunsBoard = fake
    board.comment_add("U", "fine")
    assert fake.board.writes == [("comment_add", "U", "fine", "unlit")]


def test_a_scripted_lock_error_raises_on_entry_and_holds_nothing():
    fake = FakeRunsBoard()
    fake.lock_error = BoardLockError("the board lock is busy", kind="LockTimeoutError")
    board: RunsBoard = fake
    with pytest.raises(BoardLockError) as raised:
        board.write_lock(REPO).__enter__()
    assert (raised.value.kind, fake.board.lock_held, fake.board.lock_entries, fake.board.lock_dirs) == (
        "LockTimeoutError", False, 0, [])
