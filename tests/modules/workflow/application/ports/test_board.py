import threading
from operator import methodcaller
from pathlib import Path

import pytest

from tests.fakes.fake_board_port import FakeBoardPort
from unlit.modules.workflow.application.ports.board import BoardPort
from unlit.modules.workflow.domain.board import Card, CardNode
from unlit.modules.workflow.domain.errors import BoardError


def card(name: str, parent: str | None = None, **fields) -> methodcaller:
    """Seeds the card `name`, its title and id both `name`."""
    return methodcaller("add_card", name, card_id=name, parent_id=parent, **fields)


def comment(card_id: str, body: str, **fields) -> methodcaller:
    """Seeds a comment on `card_id`."""
    return methodcaller("add_comment", card_id, body, **fields)


def block(card_id: str, by: str) -> methodcaller:
    """Makes `card_id` wait on `by` after both are seeded."""
    return methodcaller("block", card_id, by)


def seeded(*steps: methodcaller) -> FakeBoardPort:
    """A fake board with every seeding step applied, in order."""
    fake = FakeBoardPort()
    for step in steps:
        step(fake)
    return fake


def shape(node: CardNode) -> tuple[str, list]:
    """A node as its id and its children's shapes."""
    return (node.id, [shape(child) for child in node.children])


@pytest.mark.parametrize("given, when, then", [
    pytest.param((card("M"), card("T", "M", description="the fake")), lambda board: board.show("T"),
                 Card(id="T", title="T", status="todo", parent_id="M", description="the fake", blocked_by=[],
                      created_at="2026-01-01T00:00:00.000002+00:00"),
                 id="show returns the seeded card"),
    pytest.param((card("X"), card("Y", blocked_by=("X",))), lambda board: board.show("Y").blocked_by, ["X"],
                 id="show keeps the blocked_by ids"),
    pytest.param((card("M"), card("S", "M"), card("A", "S"), card("B", "S")), lambda board: shape(board.tree("M")),
                 ("M", [("S", [("A", []), ("B", [])])]),
                 id="tree nests children in creation order"),
    pytest.param((card("M"), card("S", "M")), lambda board: "parent_id" in board.tree("S").model_dump(), False,
                 id="a tree node carries no parent id"),
    pytest.param((card("P", created_at="2026-01-01T00:00:00.000000+00:00"),
                  card("later", "P", created_at="2026-03-01T00:00:00.000000+00:00"),
                  card("earlier", "P", created_at="2026-02-01T00:00:00.000000+00:00")),
                 lambda board: shape(board.tree("P")), ("P", [("earlier", []), ("later", [])]),
                 id="children are ordered by created_at, not insertion"),
    pytest.param((card("M1"), card("S", "M1"), card("M2")), lambda board: [shape(node) for node in board.roots()],
                 [("M1", [("S", [])]), ("M2", [])],
                 id="roots lists every top-level card with its children"),
    pytest.param((), lambda board: board.roots(), [], id="roots of an empty board is empty"),
    pytest.param((card("X"), card("Y", blocked_by=("X",))), lambda board: board.show("Y").status, "blocked",
                 id="a card behind an unfinished blocker reads blocked"),
    pytest.param((card("X"), card("Y", blocked_by=("X",)), card("Z", "Y")), lambda board: board.show("Z").status, "blocked",
                 id="a card under a blocked parent reads blocked"),
    pytest.param((card("F", status="done"), card("Y", blocked_by=("F",))), lambda board: board.show("Y").status, "todo",
                 id="a card behind a finished blocker reads todo"),
    pytest.param((card("Y", blocked_by=("ghost",)),), lambda board: board.show("Y").status, "blocked",
                 id="a blocker not on the board holds the card back"),
    pytest.param((card("F", status="merged"), card("Y", blocked_by=("F",))), lambda board: board.show("Y").status, "todo",
                 id="a card behind a merged blocker reads todo"),
    pytest.param((card("F", status="canceled"), card("Y", blocked_by=("F",))), lambda board: board.show("Y").status, "todo",
                 id="a card behind a canceled blocker reads todo"),
    pytest.param((card("F", status="archived"), card("Y", blocked_by=("F",))), lambda board: board.show("Y").status, "todo",
                 id="a card behind an archived blocker reads todo"),
    pytest.param((card("P"), card("C1", "P", status="done"), card("C2", "P", status="canceled"), card("Y", blocked_by=("P",))),
                 lambda board: board.show("Y").status, "todo", id="a card behind a blocker whose children are all released reads todo"),
    pytest.param((card("P"), card("C1", "P", status="done"), card("C2", "P"), card("Y", blocked_by=("P",))),
                 lambda board: board.show("Y").status, "blocked", id="a card behind a blocker with one child left reads blocked"),
    pytest.param((card("X"), card("Y", status="in_progress", blocked_by=("X",))), lambda board: board.show("Y").status,
                 "in_progress", id="a stored status other than todo is kept behind an unfinished blocker"),
    pytest.param((card("X"), card("Y", blocked_by=("X",))), lambda board: board.tree("Y").status, "blocked",
                 id="the tree shows the derived status"),
    pytest.param((card("P"), card("C", "P"), block("P", "C")), lambda board: board.show("P").status, "blocked",
                 id="a parent blocked by its own child reads blocked"),
    pytest.param((card("P"), card("C", "P"), block("P", "C")),
                 lambda board: (board.show("C").status, board.tree("P").children[0].status), ("blocked", "blocked"),
                 id="a child under a parent blocked by it reads blocked"),
    pytest.param((card("A"), card("B"), comment("B", "not mine")), lambda board: board.comment_list("A"), [],
                 id="comment_list of a card with no comments is empty"),
    pytest.param((card("A"), card("B"), card("Y", blocked_by=("B", "A"))),
                 lambda board: (board.show("Y").blocked_by, board.tree("Y").blocked_by), (["A", "B"], ["A", "B"]),
                 id="blocked_by lists the ids ascending"),
])
def test_the_fake(given, when, then):
    board: BoardPort = seeded(*given)
    assert when(board) == then


@pytest.mark.parametrize("given, when, then", [
    pytest.param((), lambda board: board.show("nope"), ("no card, issue, or document with id nope", "CardNotFoundError"),
                 id="show of an unknown card"),
    pytest.param((), lambda board: board.show(""), ("no card, issue, or document with id ", "CardNotFoundError"),
                 id="show of an empty card id"),
    pytest.param((), lambda board: board.tree("nope"), ("no card with id nope", "CardNotFoundError"),
                 id="tree of an unknown card"),
    pytest.param((), lambda board: board.set_status("nope", "done"), ("no card with id nope", "CardNotFoundError"),
                 id="set_status of an unknown card"),
    pytest.param((), lambda board: board.set_status("nope", "blocked"), ("no card with id nope", "CardNotFoundError"),
                 id="set_status of an unknown card to blocked is refused for the card first"),
    pytest.param((card("T"),), lambda board: board.set_status("T", "blocked"),
                 ("status cannot be set to 'blocked' directly; it is derived", "InvalidStatusError"),
                 id="set_status to blocked"),
    pytest.param((), lambda board: board.comment_add("nope", "orphan"), ("no entity with id nope", "EntityNotFoundError"),
                 id="comment_add on an unknown card"),
    pytest.param((), lambda board: board.comment_add("nope", ""), ("no entity with id nope", "EntityNotFoundError"),
                 id="comment_add of an empty body on an unknown card is refused for the card first"),
    pytest.param((card("T"),), lambda board: board.comment_add("T", ""), ("comment body is empty", "EmptyCommentError"),
                 id="an empty comment body"),
    pytest.param((card("T"),), lambda board: board.comment_add("T", "  \n\t"), ("comment body is empty", "EmptyCommentError"),
                 id="a whitespace-only comment body"),
    pytest.param((), lambda board: board.comment_list("nope"), ("no entity with id nope", "EntityNotFoundError"),
                 id="comment_list of an unknown card"),
    pytest.param((card("T"),), lambda board: board.set_status("T", "shipped"),
                 ("invalid card status 'shipped'; use one of todo, in_progress, done, merged, canceled, archived",
                  "InvalidStatusError"),
                 id="set_status to a status outside the board's vocabulary"),
    pytest.param((card("T"),), lambda board: board.set_status("T", "MERGED"),
                 ("invalid card status 'MERGED'; use one of todo, in_progress, done, merged, canceled, archived",
                  "InvalidStatusError"),
                 id="set_status to a status of the vocabulary in another case"),
])
def test_the_fake_refuses(given, when, then):
    fake = seeded(*given)
    board: BoardPort = fake
    with pytest.raises(BoardError) as raised:
        when(board)
    assert (raised.value.message, raised.value.error_type, fake.writes) == (*then, [])


def test_a_refused_write_changes_nothing():
    fake = seeded(card("T"))
    board: BoardPort = fake
    with pytest.raises(BoardError):
        board.set_status("T", "blocked")
    with pytest.raises(BoardError):
        board.comment_add("T", " ")
    assert (board.show("T").status, board.comment_list("T"), fake.writes) == ("todo", [], [])


@pytest.mark.parametrize("given, when, then", [
    pytest.param((card("T"),), lambda board: (board.set_status("T", "in_progress").status, board.show("T").status),
                 (("in_progress", "in_progress"), [("set_status", "T", "in_progress")]),
                 id="set_status is recorded and seen by a later show"),
    pytest.param((card("T"),), lambda board: board.set_status("T", "done"),
                 (Card(id="T", title="T", status="done", created_at="2026-01-01T00:00:00.000001+00:00"),
                  [("set_status", "T", "done")]),
                 id="set_status answers the card as it is after the write"),
    pytest.param((card("T"),), lambda board: [board.set_status("T", "done").status, board.set_status("T", "done").status],
                 (["done", "done"], [("set_status", "T", "done"), ("set_status", "T", "done")]),
                 id="set_status to the same value twice succeeds twice and is recorded twice"),
    pytest.param((card("T"),), lambda board: board.set_status("T", "merged").status,
                 ("merged", [("set_status", "T", "merged")]),
                 id="set_status stores a status of the board's vocabulary"),
    pytest.param((card("X"), card("Y", status="in_progress", blocked_by=("X",))),
                 lambda board: board.set_status("Y", "todo").status,
                 ("blocked", [("set_status", "Y", "todo")]),
                 id="set_status to todo behind an unfinished blocker answers blocked"),
])
def test_the_fake_records_writes(given, when, then):
    fake = seeded(*given)
    board: BoardPort = fake
    assert (when(board), fake.writes) == then


def test_comment_add_returns_a_new_id_and_lists_after_seeded_comments():
    fake = seeded(card("T", created_at="2030-01-01T00:00:00.000000+00:00"),
                  comment("T", "seeded", author="reviewer", created_at="2030-01-02T00:00:00.000000+00:00"))
    board: BoardPort = fake
    first = board.comment_add("T", "first")
    second = board.comment_add("T", "second", author="reviewer")
    assert isinstance(first, str) and first and first != second
    listed = board.comment_list("T")
    assert [(each.body, each.author) for each in listed] == [("seeded", "reviewer"), ("first", "unlit"), ("second", "reviewer")]
    assert [each.id for each in listed[1:]] == [first, second]
    assert fake.writes == [("comment_add", "T", "first", "unlit"), ("comment_add", "T", "second", "reviewer")]


def test_writes_are_kept_in_call_order_across_kinds():
    fake = seeded(card("T"))
    board: BoardPort = fake
    board.set_status("T", "in_progress")
    board.comment_add("T", "started")
    board.set_status("T", "done")
    assert fake.writes == [("set_status", "T", "in_progress"), ("comment_add", "T", "started", "unlit"), ("set_status", "T", "done")]
    assert board.show("T").status == "done"


def test_a_comment_body_reaches_the_fake_byte_for_byte():
    body = "  leading space\nsee [[other-card]]\n$(touch pwned)\n`echo x`\n\ttab, accents é, check ✓\n"
    fake = seeded(card("T"))
    board: BoardPort = fake
    board.comment_add("T", body)
    assert [each.body for each in board.comment_list("T")] == [body]
    assert fake.writes == [("comment_add", "T", body, "unlit")]


def test_the_default_comment_author_is_unlit():
    fake = seeded(card("T"), comment("T", "seeded"))
    board: BoardPort = fake
    board.comment_add("T", "written")
    assert [each.author for each in board.comment_list("T")] == ["unlit", "unlit"]


def test_seeding_is_not_recorded():
    fake = seeded(card("A"), card("B", "A"), block("A", "B"), comment("A", "seeded"))
    assert (fake.writes, fake.calls, fake.lock_entries) == ([], [], 0)


@pytest.mark.parametrize("given, when, then", [
    pytest.param((), methodcaller("add_card", "orphan", parent_id="nope"), "unknown parent",
                 id="a card under an unknown parent"),
    pytest.param((), methodcaller("add_card", "x", status="blocked"), "'blocked' is derived",
                 id="a stored blocked status"),
    pytest.param((card("c1"),), methodcaller("add_card", "second", card_id="c1"), "duplicate card id 'c1'",
                 id="a duplicate card id"),
    pytest.param((card("T"),), methodcaller("add_comment", "nope", "orphan"), "unknown card 'nope'",
                 id="a comment on an unknown card"),
    pytest.param((card("T"),), methodcaller("add_comment", "T", "  \n\t"), "no empty body",
                 id="a blank comment body"),
])
def test_seeding_refuses(given, when, then):
    fake = seeded(*given)
    before = ({card_id: stored.title for card_id, stored in fake.cards.items()}, list(fake.comments))
    with pytest.raises(AssertionError, match=then):
        when(fake)
    assert ({card_id: stored.title for card_id, stored in fake.cards.items()}, list(fake.comments)) == before


def test_the_write_lock_is_reentrant_and_entered_once():
    fake = FakeBoardPort()
    board: BoardPort = fake
    with board.write_lock(Path("/repo")):
        with board.write_lock(Path("/repo")):
            assert (fake.lock_held, fake.lock_entries) == (True, 1)
        assert fake.lock_held
    assert (fake.lock_held, fake.lock_entries) == (False, 1)


def test_the_write_lock_is_free_after_an_error_inside_it():
    fake = FakeBoardPort()
    board: BoardPort = fake
    with pytest.raises(BoardError), board.write_lock(None):
        board.show("nope")
    assert not fake.lock_held


def test_the_write_lock_records_each_repo_dir():
    fake = FakeBoardPort()
    board: BoardPort = fake
    with board.write_lock(Path("/a")), board.write_lock(None):
        pass
    assert fake.lock_dirs == [Path("/a"), None]


def test_a_lock_error_raises_on_entry_and_holds_nothing():
    fake = FakeBoardPort()
    fake.lock_error = TimeoutError("the board lock is busy")
    board: BoardPort = fake
    with pytest.raises(TimeoutError, match="the board lock is busy"):
        board.write_lock(None).__enter__()
    assert (fake.lock_held, fake.lock_entries, fake.lock_dirs) == (False, 0, [None])


def test_calls_say_whether_the_calling_thread_held_the_lock():
    fake = seeded(card("T"))
    board: BoardPort = fake
    with board.write_lock(None):
        board.show("T")
        other = threading.Thread(target=board.show, args=("T",))
        other.start()
        other.join()
    board.tree("T")
    assert fake.calls == [("show", True), ("show", False), ("tree", False)]


def test_call_dirs_hold_the_repo_dir_of_every_operation():
    fake = seeded(card("T"))
    board: BoardPort = fake
    board.show("T", repo_dir=Path("/a"))
    board.tree("T")
    board.roots(repo_dir=Path("/b"))
    board.set_status("T", "done", repo_dir=Path("/c"))
    board.comment_add("T", "x", repo_dir=Path("/d"))
    board.comment_list("T", repo_dir=Path("/e"))
    assert fake.call_dirs == [Path("/a"), None, Path("/b"), Path("/c"), Path("/d"), Path("/e")]
