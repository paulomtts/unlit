import threading
from contextlib import AbstractContextManager, chdir
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

import pytest

from tests.modules.workflow.application.wired import REPO, Wired, lock_free, no_wait_lock, wired
from unlit.modules.workflow.application.ports.board import BoardPort
from unlit.modules.workflow.application.services.rollup import RollupService
from unlit.modules.workflow.domain.board import Card, CardNode
from unlit.modules.workflow.domain.errors import BoardError, BoardLockError


def uid(name: str) -> str:
    """The id of the card named `name`."""
    return str(uuid5(NAMESPACE_URL, f"rollup/{name}"))


def card(name: str, parent: str | None = None, status: str = "todo", blocked_by: tuple[str, ...] = ()) -> Card:
    """The card `name`, titled `name`, with the id `uid(name)`."""
    return Card(id=uid(name), title=name, status=status, parent_id=None if parent is None else uid(parent),
                blocked_by=[uid(each) for each in blocked_by])


def chain(length: int) -> list[Card]:
    """`L0` to `L<length>`, each the child of the one before: `L<n>` has exactly `n` ancestors."""
    return [card("L0"), *(card(f"L{level}", f"L{level - 1}") for level in range(1, length + 1))]


def shown(w: Wired, given: tuple[Card, ...]) -> dict[str, str]:
    """Every given card's status as the real board shows it, by name."""
    return {each.title: w.app.workflow_board.show(each.id, repo_dir=REPO).status for each in given}


def named(answer: dict[str, object], given: tuple[Card, ...]) -> dict[str, object]:
    """A rollup's answer with every card id read as the card's name."""
    names = {each.id: each.title for each in given}
    rolled = answer["rolled_up"]
    assert isinstance(rolled, list)
    return {"card": names[str(answer["card"])], "status": answer["status"],
            "rolled_up": [{"card": names[each["card"]], "status": each["status"]} for each in rolled]}


def written(name: str, status: str, *rolled: tuple[str, str]) -> dict[str, object]:
    """The mapping a rollup answers, by name."""
    return {"card": name, "status": status, "rolled_up": [{"card": each, "status": state} for each, state in rolled]}


class Watched:
    """The real board of the wired program, as the rollup sees it: `calls` holds every `show`, `tree` and `set_status`
    as `(name, held)`, `held` saying whether the real board lock of `REPO` was held when it was called; `dirs` the
    `repo_dir` each was given; `locks` the `repo_dir` of each `write_lock` asked."""

    def __init__(self, board: BoardPort) -> None:
        self.board = board
        self.calls: list[tuple[str, bool]] = []
        self.dirs: list[Path | None] = []
        self.locks: list[Path | None] = []

    def note(self, name: str, repo_dir: Path | None) -> None:
        self.calls.append((name, not lock_free(REPO, "board")))
        self.dirs.append(repo_dir)

    def show(self, card_id: str, *, repo_dir: Path | None = None) -> Card:
        self.note("show", repo_dir)
        return self.board.show(card_id, repo_dir=repo_dir)

    def tree(self, card_id: str, *, repo_dir: Path | None = None) -> CardNode:
        self.note("tree", repo_dir)
        return self.board.tree(card_id, repo_dir=repo_dir)

    def set_status(self, card_id: str, status: str, *, repo_dir: Path | None = None) -> Card:
        self.note("set_status", repo_dir)
        return self.board.set_status(card_id, status, repo_dir=repo_dir)

    def write_lock(self, repo_dir: Path | None) -> AbstractContextManager[None]:
        self.locks.append(repo_dir)
        return self.board.write_lock(repo_dir)


def watched(*given: Card) -> tuple[Wired, Watched, RollupService]:
    """The wired program with `given` on its board, the real board watched, and the rollup over it."""
    w = wired(cards=given)
    board = Watched(w.app.ports.workflow.board)
    return w, board, RollupService(board)


TERMINAL_CARD = (card("M", status="in_progress"), card("S", "M", status="in_progress"))
TERMINAL_PARENT = (card("M", status="in_progress"),)
STORY = (card("M"), card("S", "M"), card("T", "S"))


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
    pytest.param((*TERMINAL_PARENT, card("S", "M", status="merged"), card("T", "S")), [("T", "done")],
                 ([written("T", "done", ("M", "done"))], {"M": "done", "S": "merged", "T": "done"}),
                 id="a merged parent is never written"),
    pytest.param((*TERMINAL_PARENT, card("S", "M", status="canceled"), card("T", "S")), [("T", "done")],
                 ([written("T", "done")], {"M": "in_progress", "S": "canceled", "T": "done"}),
                 id="a canceled parent is never written"),
    pytest.param((*TERMINAL_PARENT, card("S", "M", status="archived"), card("T", "S")), [("T", "done")],
                 ([written("T", "done")], {"M": "in_progress", "S": "archived", "T": "done"}),
                 id="an archived parent is never written"),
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
    w = wired(cards=given)
    service = RollupService(w.app.ports.workflow.board)
    with chdir(REPO):
        answers = [named(service.set_status(uid(name), status), given) for name, status in when]
    assert (answers, shown(w, given)) == then


@pytest.mark.parametrize("given, when, then", [
    pytest.param((card("T"),), ("deadbeef", "done"),
                 ("no card, issue, or document with id deadbeef", "CardNotFoundError", {"T": "todo"}),
                 id="a nonexistent card raises the board's error and writes nothing"),
    pytest.param((card("T"),), ("", "done"), ("no card, issue, or document with id ", "CardNotFoundError", {"T": "todo"}),
                 id="an empty card id raises the board's error and writes nothing"),
    pytest.param(tuple(chain(17)), (uid("L17"), "done"),
                 ("exceeded maximum ancestry depth", None,
                  {"L0": "todo", **{f"L{level}": "done" for level in range(1, 18)}}),
                 id="a seventeenth ancestor raises after the card and sixteen ancestors are written"),
])
def test_set_status_refuses(given, when, then):
    w = wired(cards=given)
    with chdir(REPO), pytest.raises(BoardError) as raised:
        RollupService(w.app.ports.workflow.board).set_status(*when)
    assert (raised.value.message, raised.value.error_type, shown(w, given)) == then


def test_every_board_call_of_a_rollup_is_made_under_the_write_lock():
    _, board, service = watched(*STORY)
    service.set_status(uid("T"), "done", repo_dir=REPO)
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
    _, board, service = watched(*STORY)
    with chdir(REPO):
        service.set_status(uid("T"), "done", repo_dir=repo_dir)
    assert board.dirs == [repo_dir] * len(board.calls) and len(board.calls) == 9


def test_a_rollup_that_writes_three_cards_takes_the_lock_once():
    w, board, service = watched(*STORY)
    result = service.set_status(uid("T"), "done", repo_dir=REPO)
    assert named(result, STORY) == written("T", "done", ("S", "done"), ("M", "done"))
    assert (board.locks, lock_free(REPO, "board"), shown(w, STORY)) == ([REPO], True, {"M": "done", "S": "done", "T": "done"})


@pytest.mark.parametrize("given, when", [
    pytest.param((card("T"),), ("deadbeef", "done"), id="after the board refuses the card"),
    pytest.param(tuple(chain(17)), (uid("L17"), "done"), id="after the depth guard refuses the walk"),
])
def test_the_lock_is_free_after_a_refused_rollup(given, when):
    _, board, service = watched(*given)
    with pytest.raises(BoardError):
        service.set_status(*when, repo_dir=REPO)
    assert (lock_free(REPO, "board"), board.locks) == (True, [REPO])


def test_a_rollup_inside_a_write_lock_its_thread_holds_completes():
    given = (card("S"), card("T", "S"))
    w = wired(cards=given)
    board = w.app.ports.workflow.board
    with board.write_lock(REPO):
        result = RollupService(board).set_status(uid("T"), "done", repo_dir=REPO)
        held_then = not lock_free(REPO, "board")
    assert named(result, given) == written("T", "done", ("S", "done"))
    assert (held_then, lock_free(REPO, "board")) == (True, True)


@pytest.mark.parametrize("repo_dir", [
    pytest.param(REPO, id="a repo_dir given is the lock's"),
    pytest.param(None, id="no repo_dir is passed on as none"),
])
def test_the_lock_is_taken_for_the_repo_dir_given(repo_dir):
    _, board, service = watched(card("T"))
    with chdir(REPO):
        service.set_status(uid("T"), "done", repo_dir=repo_dir)
    assert board.locks == [repo_dir]


def test_a_lock_error_propagates_before_any_board_call():
    w, board, service = watched(card("T"))
    with no_wait_lock(w).held(str(REPO)), pytest.raises(BoardLockError) as raised:
        service.set_status(uid("T"), "done", repo_dir=REPO)
    assert (raised.value.kind, board.calls, shown(w, (card("T"),)), lock_free(REPO, "board")) == (
        "LockOrderError", [], {"T": "todo"}, True)


def test_concurrent_rollups_reach_done():
    stories = ("S0", "S1")
    subtasks = [f"{story}.T{index}" for story in stories for index in range(4)]
    w = wired(cards=[card("M"), *(card(story, "M") for story in stories),
                     *(card(each, each.split(".")[0]) for each in subtasks)])
    service = RollupService(w.app.ports.workflow.board)
    barrier = threading.Barrier(len(subtasks))
    results: dict[str, dict[str, object]] = {}
    errors: list[BaseException] = []

    def finish(subtask: str) -> None:
        barrier.wait()
        try:
            results[subtask] = service.set_status(uid(subtask), "done")
        except BaseException as error:
            errors.append(error)

    threads = [threading.Thread(target=finish, args=(subtask,)) for subtask in subtasks]
    with chdir(REPO):
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

    assert errors == []
    assert sorted(results) == sorted(subtasks)
    assert {result["status"] for result in results.values()} == {"done"}
    assert {name: w.app.workflow_board.show(uid(name), repo_dir=REPO).status for name in ("M", *stories)} == {
        "M": "done", "S0": "done", "S1": "done"}
