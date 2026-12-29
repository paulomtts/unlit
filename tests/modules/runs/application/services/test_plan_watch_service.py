from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

from tests.fakes.edges import REPO
from tests.modules.runs.application.services.milestone_program import two_stories
from tests.modules.runs.application.wired import CardSeed, Wired, added, marked
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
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
