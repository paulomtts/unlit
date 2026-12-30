from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

import pytest

from tests.fakes.edges import REPO
from tests.modules.runs.application.services.milestone_program import two_stories
from tests.modules.runs.application.wired import (
    CardSeed,
    Wired,
    added,
    blocked_into_a_cycle,
    deleted,
    marked,
    moved,
    retitled,
)
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
from unlit.modules.runs.domain.errors import BoardError
from unlit.modules.runs.domain.published import CardNode


class CountedBoard:
    """The real board of a test, counting each `tree` it is asked."""

    def __init__(self, board: RunsBoard) -> None:
        self.board = board
        self.trees = 0

    def tree(self, card_id: str, *, repo_dir: Path | None = None) -> CardNode:
        self.trees += 1
        return self.board.tree(card_id, repo_dir=repo_dir)


def held(w: Wired) -> CardNode:
    """The milestone `M` as the board gives it now."""
    return w.app.ports.runs.board.tree(w.ids["M"], repo_dir=REPO)


def watching(w: Wired, built: Sequence[str] = ()) -> PlanWatchService:
    """A watch over the real board of `w`, holding `M` as the board gives it now, the cards titled `built` built."""
    return PlanWatchService(w.app.ports.runs.board, REPO, held(w), [w.ids[title] for title in built])


def ids(w: Wired, *titles: str) -> frozenset[str]:
    return frozenset(w.ids[title] for title in titles)


def with_a3(w: Wired, status: str | None = None) -> Wired:
    """`w` with a subtask `a3` added under `A`, blocked by `a2`, in `status` when one is given."""
    return replace(w, ids={**w.ids, **added(w, [CardSeed("a3", parent="A", blocked_by=["a2"], status=status)])})


def test_an_unchanged_board_lets_every_card_start() -> None:
    w = two_stories()
    watch = watching(w)

    picks = [watch.pick(w.ids[title]) for title in ("a1", "a2", "b1")] + [watch.pick(None)]

    assert picks == [True, True, True, True]
    assert watch.taken == ids(w, "a1", "a2", "b1")
    assert watch.asked is False


def test_a_card_added_since_stops_the_next_pick() -> None:
    w = two_stories()
    watch = watching(w)
    assert watch.pick(w.ids["a1"]) is True
    w = with_a3(w)

    assert watch.pick(w.ids["a2"]) is False
    assert watch.asked is True
    assert watch.taken == ids(w, "a1")


def test_a_card_added_and_already_finished_stops_the_next_pick() -> None:
    w = two_stories()
    watch = watching(w)
    assert watch.pick(w.ids["a1"]) is True
    w = with_a3(w, status="done")

    assert watch.pick(w.ids["a2"]) is False
    assert watch.asked is True


def test_once_one_pick_stopped_every_pick_stops_until_replanned() -> None:
    w = two_stories()
    board = CountedBoard(w.app.ports.runs.board)
    watch = PlanWatchService(board, REPO, held(w))
    w = with_a3(w)
    assert watch.pick(w.ids["a1"]) is False
    marked(w, "a3", "canceled")

    assert watch.pick(w.ids["b1"]) is False
    assert watch.pick(None) is False
    assert watch.asked is True
    assert watch.taken == frozenset()
    assert board.trees == 1


def test_a_pick_that_names_no_card_takes_none() -> None:
    w = two_stories()
    watch = watching(w)

    assert watch.pick(None) is True
    assert watch.taken == frozenset()
    marked(w, "a1", "done")
    assert watch.pick(w.ids["a2"]) is False


def test_a_mark_written_on_a_built_card_stops_nothing() -> None:
    w = two_stories()
    watch = watching(w, built=["a1"])
    marked(w, "a1", "done")

    assert watch.pick(w.ids["a2"]) is True
    assert watch.asked is False


def test_a_name_not_on_the_board_is_taken_as_given() -> None:
    w = two_stories()
    watch = watching(w)

    assert watch.pick("not-a-card") is True
    assert watch.pick(w.ids["A"]) is True
    assert watch.taken == frozenset({"not-a-card", w.ids["A"]})


def test_taken_is_a_copy_the_caller_cannot_change_the_watch_through() -> None:
    w = two_stories()
    watch = watching(w)
    before = watch.taken
    watch.pick(w.ids["a1"])

    assert before == frozenset()
    assert watch.taken == ids(w, "a1")
    assert watch.taken is not watch.taken


def test_after_replanned_the_new_board_is_the_measure() -> None:
    w = two_stories()
    watch = watching(w)
    w = with_a3(w)
    assert watch.pick(w.ids["a1"]) is False

    watch.replanned(held(w))

    assert watch.asked is False
    assert watch.pick(w.ids["a1"]) is True
    marked(w, "b1", "canceled")
    assert watch.pick(w.ids["a2"]) is False


def test_replanned_drops_the_built_cards_it_is_not_given() -> None:
    w = two_stories()
    watch = watching(w, built=["a1"])

    watch.replanned(held(w), built=[w.ids["b1"]])
    marked(w, "a1", "done")

    assert watch.pick(w.ids["a2"]) is False


def test_a_taken_card_planned_again_and_canceled_stops_its_pick() -> None:
    w = two_stories()
    watch = watching(w)
    assert watch.pick(w.ids["a1"]) is True
    marked(w, "a1", "done")
    marked(w, "a1", "todo")
    watch.replanned(held(w), remaining=[w.ids["a1"]])
    marked(w, "a1", "canceled")

    assert watch.pick(w.ids["a1"]) is False
    assert watch.asked is True
    assert w.ids["a1"] in watch.taken


def test_a_card_planned_again_is_settled_once_it_is_picked() -> None:
    w = two_stories()
    watch = watching(w)
    assert watch.pick(w.ids["a1"]) is True
    marked(w, "a1", "done")
    marked(w, "a1", "todo")
    watch.replanned(held(w), remaining=[w.ids["a1"]])

    assert watch.pick(w.ids["a1"]) is True
    marked(w, "a1", "done")
    assert watch.pick(w.ids["a2"]) is True


def test_a_board_that_cannot_be_read_raises_and_leaves_the_watch_as_it_was() -> None:
    w = two_stories()
    watch = PlanWatchService(w.app.ports.runs.board, REPO, CardNode(id="nope", title="M", status="todo"))

    with pytest.raises(BoardError):
        watch.pick(w.ids["a1"])

    assert watch.asked is False
    assert watch.taken == frozenset()
    watch.replanned(held(w))
    assert watch.pick(w.ids["a1"]) is True


def test_a_retitled_card_stops_nothing() -> None:
    w = two_stories()
    watch = watching(w)
    for title in ("M", "A", "a2"):
        retitled(w, title, f"renamed {title}")

    assert watch.pick(w.ids["a1"]) is True
    assert watch.pick(w.ids["a2"]) is True
    assert watch.asked is False


@pytest.mark.parametrize("status", ["in_progress", "done", "canceled"])
def test_a_status_written_on_a_taken_card_stops_nothing(status: str) -> None:
    w = two_stories()
    watch = watching(w)
    assert watch.pick(w.ids["a1"]) is True
    marked(w, "a1", status)

    assert watch.pick(w.ids["a2"]) is True
    assert watch.asked is False


def test_a_story_rolled_up_or_opened_again_stops_nothing() -> None:
    w = two_stories()
    watch = watching(w)
    assert watch.pick(w.ids["a1"]) is True
    assert watch.pick(w.ids["a2"]) is True
    marked(w, "a1", "done")
    marked(w, "a2", "done")
    marked(w, "A", "done")

    assert watch.pick(w.ids["b1"]) is True
    marked(w, "A", "in_progress")
    assert watch.pick(None) is True
    assert watch.asked is False


def test_a_card_moved_from_todo_to_in_progress_stops_nothing() -> None:
    w = two_stories()
    watch = watching(w)
    marked(w, "a2", "in_progress")

    assert watch.pick(w.ids["a1"]) is True
    assert watch.asked is False


def test_a_sibling_cycle_stops_the_pick() -> None:
    w = two_stories()
    watch = watching(w)
    assert watch.pick(w.ids["a1"]) is True
    blocked_into_a_cycle(w, "a1", "a2")

    assert watch.pick(w.ids["b1"]) is False
    assert watch.asked is True
    assert watch.taken == ids(w, "a1")


def test_a_board_error_propagates() -> None:
    w = two_stories()
    watch = watching(w)
    deleted(w, "M")

    with pytest.raises(BoardError):
        watch.pick(w.ids["b1"])

    assert not watch.asked
    assert watch.taken == ids(w)


def test_an_open_card_added_below_a_subtask_stops_the_pick() -> None:
    w = two_stories()
    watch = watching(w)
    assert watch.pick(w.ids["a1"]) is True
    added(w, [CardSeed("x", parent="a1")])

    assert watch.pick(w.ids["a2"]) is False
    assert watch.asked is True
    assert watch.taken == ids(w, "a1")


def test_a_finished_card_added_below_a_subtask_stops_nothing() -> None:
    w = two_stories()
    watch = watching(w)
    added(w, [CardSeed("x", parent="a1", status="done")])

    assert watch.pick(w.ids["a1"]) is True
    assert watch.asked is False


def test_a_misplaced_card_already_held_stops_nothing() -> None:
    w = two_stories()
    added(w, [CardSeed("x", parent="a1")])
    watch = watching(w)

    assert watch.pick(w.ids["a2"]) is True
    assert watch.asked is False


def test_settled_it_asks_no_more_though_the_board_changed() -> None:
    w = two_stories()
    watch = watching(w)
    watch.settle()
    w = with_a3(w)
    retitled(w, "a2", "renamed a2")
    added(w, [CardSeed("x", parent="a1")])
    blocked_into_a_cycle(w, "a1", "a2")

    picks = [watch.pick(w.ids[title]) for title in ("a1", "a2", "b1")] + [watch.pick(None)]

    assert picks == [True, True, True, True]
    assert watch.asked is False
    assert watch.taken == ids(w, "a1", "a2", "b1")


def test_settled_while_it_asked_it_stops_asking() -> None:
    w = two_stories()
    watch = watching(w)
    assert watch.pick(w.ids["a1"]) is True
    w = with_a3(w)
    assert watch.pick(w.ids["a2"]) is False
    assert watch.asked is True

    watch.settle()

    assert watch.asked is False
    assert watch.pick(w.ids["b1"]) is True
    assert watch.taken == ids(w, "a1", "b1")
    watch.settle()
    assert watch.asked is False
    assert watch.taken == ids(w, "a1", "b1")
    assert watch.pick(w.ids["a2"]) is True
    watch.replanned(held(w), remaining=[w.ids["a1"]])
    added(w, [CardSeed("y", parent="B")])
    assert watch.pick(w.ids["a1"]) is True
    assert watch.pick(None) is True
    assert watch.asked is False
    assert watch.taken == ids(w, "a1", "a2", "b1")


def test_settled_a_pick_of_none_reads_nothing_and_a_board_error_propagates() -> None:
    w = two_stories()
    board = CountedBoard(w.app.ports.runs.board)
    watch = PlanWatchService(board, REPO, held(w))
    watch.settle()

    assert watch.pick(None) is True
    assert board.trees == 0
    deleted(w, "M")
    with pytest.raises(BoardError):
        watch.pick(w.ids["b1"])
    assert watch.asked is False
    assert watch.taken == frozenset()


@pytest.mark.parametrize("status", ["canceled", "archived", "done", "merged"])
def test_settled_it_stops_only_before_a_card_now_canceled_or_done(status: str) -> None:
    w = two_stories()
    watch = watching(w)
    watch.settle()
    marked(w, "b1", status)

    assert watch.pick(w.ids["b1"]) is False
    assert w.ids["b1"] not in watch.taken
    assert watch.asked is False


@pytest.mark.parametrize("status", ["todo", "in_progress"])
def test_settled_an_open_card_starts(status: str) -> None:
    w = two_stories()
    watch = watching(w)
    watch.settle()
    marked(w, "b1", status)

    assert watch.pick(w.ids["b1"]) is True
    assert watch.pick(w.ids["a2"]) is True
    assert watch.taken == ids(w, "b1", "a2")


def test_settled_a_stopped_pick_does_not_stop_the_next_one() -> None:
    w = two_stories()
    watch = watching(w)
    watch.settle()
    marked(w, "a1", "canceled")

    assert watch.pick(w.ids["a1"]) is False
    assert watch.asked is False
    assert w.ids["a1"] not in watch.taken
    assert watch.pick(w.ids["a2"]) is True
    assert watch.pick(w.ids["b1"]) is True
    assert watch.taken == ids(w, "a2", "b1")
    marked(w, "a1", "todo")
    assert watch.pick(w.ids["a1"]) is True
    assert watch.taken == ids(w, "a1", "a2", "b1")


@pytest.mark.parametrize("status", ["canceled", "archived"])
def test_settled_no_card_of_a_story_now_out_of_play_starts(status: str) -> None:
    w = two_stories()
    watch = watching(w)
    watch.settle()
    marked(w, "A", status)

    assert [watch.pick(w.ids[title]) for title in ("a1", "a2", "b1")] == [False, False, True]
    assert (watch.asked, watch.taken) == (False, ids(w, "b1"))


def test_settled_only_the_named_card_counts() -> None:
    w = two_stories()
    watch = watching(w)
    watch.settle()
    w = replace(w, ids={**w.ids, **added(w, [CardSeed("N")])})
    moved(w, "b1", "N")
    marked(w, "a2", "canceled")

    assert watch.pick("not-a-card") is False
    assert watch.pick(w.ids["b1"]) is False
    assert watch.pick(w.ids["a1"]) is True
    assert watch.pick(w.ids["M"]) is True
    assert watch.pick(w.ids["B"]) is True
    assert watch.asked is False
    assert watch.taken == ids(w, "a1", "M", "B")
    deleted(w, "a2")
    assert watch.pick(w.ids["a2"]) is False
    assert w.ids["a2"] not in watch.taken
