import threading
from operator import methodcaller
from pathlib import Path

import pytest

from tests.fakes.fake_board_port import FakeBoardPort
from unlit.modules.workflow.application.services.rollup import RollupService
from unlit.modules.workflow.domain.errors import BoardError

REPO = Path("/repo")


def card(name: str, parent: str | None = None, **fields) -> methodcaller:
    """Seeds the card `name`, its title and id both `name`."""
    return methodcaller("add_card", name, card_id=name, parent_id=parent, **fields)


def chain(length: int) -> list[methodcaller]:
    """Seeds `L0` to `L<length>`, each the child of the one before: `L<n>` has exactly `n` ancestors."""
    return [card("L0"), *(card(f"L{level}", f"L{level - 1}") for level in range(1, length + 1))]


def seeded(*steps: methodcaller) -> FakeBoardPort:
    """A fake board with every seeding step applied, in order."""
    board = FakeBoardPort()
    for step in steps:
        step(board)
    return board


def shown(board: FakeBoardPort) -> dict[str, str]:
    """Every card's status as the board shows it."""
    return {card_id: board.show(card_id).status for card_id in board.cards}


def written(name: str, status: str, *rolled: tuple[str, str]) -> dict[str, object]:
    """The mapping a rollup answers."""
    return {"card": name, "status": status, "rolled_up": [{"card": each, "status": state} for each, state in rolled]}


TERMINAL_CARD = (card("M", status="in_progress"), card("S", "M", status="in_progress"))
TERMINAL_PARENT = (card("M", status="in_progress"),)


@pytest.mark.parametrize("given, when, then", [
    pytest.param((card("M"), card("S", "M"), card("T", "S")), [("T", "in_progress")],
                 ([written("T", "in_progress", ("S", "in_progress"), ("M", "in_progress"))],
                  {"M": "in_progress", "S": "in_progress", "T": "in_progress"}),
                 id="a card set in progress rolls its story and milestone to in progress"),
    pytest.param((card("T"),), [("T", "done"), ("T", "done")],
                 ([written("T", "done"), written("T", "done")], {"T": "done"}),
                 id="a second identical call returns the same mapping and rolls nothing up"),
    pytest.param((card("T"),), [("T", "in_progress"), ("T", "done")],
                 ([written("T", "in_progress"), written("T", "done")], {"T": "done"}),
                 id="a later call with a different status overwrites"),
    pytest.param((card("M"), card("S", "M"), card("T", "S"), card("U", "S")), [("T", "in_progress")],
                 ([written("T", "in_progress", ("S", "in_progress"), ("M", "in_progress"))],
                  {"M": "in_progress", "S": "in_progress", "T": "in_progress", "U": "todo"}),
                 id="the first subtask going in progress starts story and milestone"),
    pytest.param((card("M", status="in_progress"), card("S", "M", status="in_progress"), card("T", "S", status="done"),
                  card("U", "S", status="in_progress")), [("U", "done"), ("U", "done")],
                 ([written("U", "done", ("S", "done"), ("M", "done")), written("U", "done")],
                  {"M": "done", "S": "done", "T": "done", "U": "done"}),
                 id="the last subtask going done marks story and milestone done, and again changes nothing"),
    pytest.param((card("M"), card("S", "M", status="in_progress"), card("T", "S", status="in_progress"), card("U", "S")),
                 [("T", "in_progress")],
                 ([written("T", "in_progress", ("M", "in_progress"))],
                  {"M": "in_progress", "S": "in_progress", "T": "in_progress", "U": "todo"}),
                 id="a stale grandparent is repaired past a correct parent"),
    pytest.param((card("L"),), [("L", "in_progress")], ([written("L", "in_progress")], {"L": "in_progress"}),
                 id="a card with no parent rolls nothing up"),
    pytest.param((card("S", status="in_progress"), card("T", "S"), card("U", "S", blocked_by=("T",))), [("T", "todo")],
                 ([written("T", "todo", ("S", "todo"))], {"S": "todo", "T": "todo", "U": "blocked"}),
                 id="a blocked sibling counts as todo"),
    pytest.param((card("M"), card("E", "M"), card("S", "M", blocked_by=("E",)), card("T", "S")), [("T", "todo")],
                 ([written("T", "blocked")], {"M": "todo", "E": "todo", "S": "blocked", "T": "blocked"}),
                 id="a parent reported blocked is not rewritten and the card reports blocked"),
    pytest.param((*TERMINAL_CARD, card("T", "S", status="merged")), [("T", "done")],
                 ([written("T", "merged", ("S", "done"), ("M", "done"))], {"M": "done", "S": "done", "T": "merged"}),
                 id="a merged card is not written but its ancestors are rolled"),
    pytest.param((*TERMINAL_CARD, card("T", "S", status="canceled")), [("T", "done")],
                 ([written("T", "canceled")], {"M": "in_progress", "S": "in_progress", "T": "canceled"}),
                 id="a canceled card is not written and its ancestors stay"),
    pytest.param((*TERMINAL_CARD, card("T", "S", status="archived")), [("T", "done")],
                 ([written("T", "archived")], {"M": "in_progress", "S": "in_progress", "T": "archived"}),
                 id="an archived card is not written and its ancestors stay"),
    pytest.param((*TERMINAL_CARD, card("T", "S", status="MERGED")), [("T", "done")],
                 ([written("T", "MERGED", ("S", "done"), ("M", "done"))], {"M": "done", "S": "done", "T": "MERGED"}),
                 id="a MERGED card is not written but its ancestors are rolled"),
    pytest.param((*TERMINAL_PARENT, card("S", "M", status="merged"), card("T", "S")), [("T", "done")],
                 ([written("T", "done", ("M", "done"))], {"M": "done", "S": "merged", "T": "done"}),
                 id="a merged parent is never written"),
    pytest.param((*TERMINAL_PARENT, card("S", "M", status="canceled"), card("T", "S")), [("T", "done")],
                 ([written("T", "done")], {"M": "in_progress", "S": "canceled", "T": "done"}),
                 id="a canceled parent is never written"),
    pytest.param((*TERMINAL_PARENT, card("S", "M", status="archived"), card("T", "S")), [("T", "done")],
                 ([written("T", "done")], {"M": "in_progress", "S": "archived", "T": "done"}),
                 id="an archived parent is never written"),
    pytest.param((*TERMINAL_PARENT, card("S", "M", status="Canceled"), card("T", "S")), [("T", "done")],
                 ([written("T", "done")], {"M": "in_progress", "S": "Canceled", "T": "done"}),
                 id="a Canceled parent is never written"),
    pytest.param((card("M"), card("S", "M", status="in_progress"), card("A", "S", status="merged"),
                  card("B", "S", status="canceled"), card("C", "S"), card("D", "S", status="archived")), [("C", "done")],
                 ([written("C", "done", ("S", "done"), ("M", "done"))],
                  {"M": "done", "S": "done", "A": "merged", "B": "canceled", "C": "done", "D": "archived"}),
                 id="canceled and archived siblings are skipped and merged counts as done"),
    pytest.param((card("M"), card("S", "M", status="in_progress"), card("X", "S", status="canceled")), [("X", "done")],
                 ([written("X", "canceled", ("M", "in_progress"))], {"M": "in_progress", "S": "in_progress", "X": "canceled"}),
                 id="a parent whose children are all out of play is not written and the walk goes on"),
    pytest.param(tuple(chain(16)), [("L16", "in_progress")],
                 ([written("L16", "in_progress", *((f"L{level}", "in_progress") for level in range(15, -1, -1)))],
                  {f"L{level}": "in_progress" for level in range(17)}),
                 id="a chain of exactly sixteen ancestors is walked whole"),
])
def test_set_status_rolls_up(given, when, then):
    board = seeded(*given)
    service = RollupService(board)
    assert ([service.set_status(name, status) for name, status in when], shown(board)) == then


@pytest.mark.parametrize("given, when, then", [
    pytest.param((), ("deadbeef", "done"), ("no card, issue, or document with id deadbeef", "CardNotFoundError", []),
                 id="a nonexistent card raises the board's error and writes nothing"),
    pytest.param((), ("", "done"), ("no card, issue, or document with id ", "CardNotFoundError", []),
                 id="an empty card id raises the board's error and writes nothing"),
    pytest.param(tuple(chain(17)), ("L17", "done"),
                 ("exceeded maximum ancestry depth", None,
                  [("set_status", "L17", "done"), *(("set_status", f"L{level}", "done") for level in range(16, 0, -1))]),
                 id="a seventeenth ancestor raises after the card and sixteen ancestors are written"),
])
def test_set_status_refuses(given, when, then):
    board = seeded(*given)
    with pytest.raises(BoardError) as raised:
        RollupService(board).set_status(*when)
    assert (raised.value.message, raised.value.error_type, board.writes) == then


def test_every_board_call_of_a_rollup_is_made_under_the_write_lock():
    board = seeded(card("M"), card("S", "M"), card("T", "S"))
    RollupService(board).set_status("T", "done", repo_dir=REPO)
    assert board.calls == [
        ("show", True), ("set_status", True),
        ("show", True), ("tree", True), ("set_status", True),
        ("show", True), ("tree", True), ("set_status", True),
        ("show", True),
    ]


@pytest.mark.parametrize("repo_dir", [
    pytest.param(REPO, id="a repo_dir given reaches every board call"),
    pytest.param(None, id="no repo_dir reaches every board call as none"),
])
def test_every_board_call_of_a_rollup_is_given_the_repo_dir(repo_dir):
    board = seeded(card("M"), card("S", "M"), card("T", "S"))
    RollupService(board).set_status("T", "done", repo_dir=repo_dir)
    assert board.call_dirs == [repo_dir] * len(board.calls) and len(board.calls) == 9


def test_a_rollup_that_writes_three_cards_takes_the_lock_once():
    board = seeded(card("M"), card("S", "M"), card("T", "S"))
    result = RollupService(board).set_status("T", "done", repo_dir=REPO)
    assert result == written("T", "done", ("S", "done"), ("M", "done"))
    assert (board.lock_entries, board.lock_held) == (1, False)


@pytest.mark.parametrize("given, when", [
    pytest.param((), ("deadbeef", "done"), id="after the board refuses the card"),
    pytest.param(tuple(chain(17)), ("L17", "done"), id="after the depth guard refuses the walk"),
])
def test_the_lock_is_free_after_a_refused_rollup(given, when):
    board = seeded(*given)
    with pytest.raises(BoardError):
        RollupService(board).set_status(*when, repo_dir=REPO)
    assert (board.lock_held, board.lock_entries) == (False, 1)


def test_a_rollup_inside_a_write_lock_its_thread_holds_completes():
    board = seeded(card("S"), card("T", "S"))
    with board.write_lock(REPO):
        result = RollupService(board).set_status("T", "done", repo_dir=REPO)
    assert result == written("T", "done", ("S", "done"))
    assert (board.lock_entries, board.lock_held) == (1, False)


@pytest.mark.parametrize("repo_dir", [
    pytest.param(REPO, id="a repo_dir given is the lock's"),
    pytest.param(None, id="no repo_dir is passed on as none"),
])
def test_the_lock_is_taken_for_the_repo_dir_given(repo_dir):
    board = seeded(card("T"))
    RollupService(board).set_status("T", "done", repo_dir=repo_dir)
    assert board.lock_dirs == [repo_dir]


def test_a_lock_error_propagates_before_any_board_call():
    board = seeded(card("T"))
    error = TimeoutError("the board lock is busy")
    board.lock_error = error
    with pytest.raises(TimeoutError) as raised:
        RollupService(board).set_status("T", "done", repo_dir=REPO)
    assert raised.value is error
    assert (board.calls, board.writes, board.lock_held) == ([], [], False)


def test_concurrent_rollups_reach_done():
    stories = ("S0", "S1")
    subtasks = [f"{story}.T{index}" for story in stories for index in range(4)]
    board = seeded(card("M"), *(card(story, "M") for story in stories), *(card(each, each.split(".")[0]) for each in subtasks))
    service = RollupService(board)
    barrier = threading.Barrier(len(subtasks))
    results: dict[str, dict[str, object]] = {}
    errors: list[BaseException] = []

    def finish(subtask: str) -> None:
        barrier.wait()
        try:
            results[subtask] = service.set_status(subtask, "done")
        except BaseException as error:
            errors.append(error)

    threads = [threading.Thread(target=finish, args=(subtask,)) for subtask in subtasks]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert errors == []
    assert sorted(results) == sorted(subtasks)
    assert {result["status"] for result in results.values()} == {"done"}
    assert {name: board.show(name).status for name in ("M", *stories)} == {"M": "done", "S0": "done", "S1": "done"}
