"""Integration: a whole milestone run, wired as `bootstrap/` wires it, refuses a plan that would build a card it built
again on a base that does not hold the base its branch was cut from, by the replan of the live run and by the resume,
records nothing for it, and goes on with the boards whose base still holds that base."""
from typing import Any

import pytest

from tests.fakes.edges import REPO
from tests.modules.runs.application.services.milestone_program import (
    PREFIX,
    DoneClock,
    Steering,
    a_board,
    a_story,
    branch,
    joined,
    phases,
    playing,
    run_id,
    stored,
    written,
)
from tests.modules.runs.application.wired import CardSeed, Wired, deleted, git, marked, rechained
from tests.modules.runs.graph_works import Killed
from unlit.modules.runs.application.services.milestone_engine_service import SuperviseFactory
from unlit.modules.runs.application.services.replan_service import ReplanService
from unlit.modules.runs.domain.errors import CardShapeError


def run_of_m(w: Wired, supervisors: SuperviseFactory | None = None, replans: ReplanService | None = None) -> dict[str, Any]:
    """The report of a fresh run of `M` on `main` under `PREFIX` with the suite `true`, its lanes supervised by
    `supervisors` and its board read again by `replans`, each as `bootstrap/` builds it when not given."""
    runs = w.milestone_runs(supervisors, "wired" if replans is None else replans)
    return runs.run(w.ids["M"], root=REPO, base_branch="main", branch_prefix=PREFIX, commands=["true"])


def resumed(w: Wired, supervisors: SuperviseFactory | None = None) -> dict[str, Any]:
    """The report of the resume of the run of `M` with the suite `true`, its lanes supervised by `supervisors`, as
    `bootstrap/` builds them when not given."""
    return w.milestone_runs(supervisors).run(None, root=REPO, commands=["true"], resume_run_id=run_id(w))


def refusals(w: Wired) -> list[str]:
    """The `text` of each `board_change_refused` warning the store took, oldest first."""
    return [each["text"] for each in written(w, "warning") if each.get("code") == "board_change_refused"]


def rebuilt(w: Wired, title: str, recorded: str, planned: str) -> str:
    """The refusal of the built card `title`, its branch cut from `recorded`, that the plan puts on `planned`."""
    return (
        f"card {w.ids[title]}, which this run already built on branch {branch(w, title)}, is open again; its branch was"
        f" cut from {recorded} and the board now puts it on {planned}, which does not hold {recorded}; set it done again"
        " to keep its work and add a new card after it for the change, or put the cards and blockers before it back as"
        " they were"
    )


def told_on_m(w: Wired) -> list[str]:
    """The `detail: ` line of each comment `unlit` put on `M`, in the order the board gives them."""
    comments = w.app.ports.runs.board.comment_list(w.ids["M"], repo_dir=REPO)
    return [
        line for each in comments if each.author == "unlit" for line in each.body.splitlines() if line.startswith("detail: ")
    ]


def killing(w: Wired) -> ReplanService:
    """The replan `bootstrap/` builds, whose pause raises `Killed`."""

    async def pause(_seconds: float) -> None:
        raise Killed()

    return w.replans(pause)


def base_of(w: Wired, title: str) -> str:
    """The `base_branch` of the row of the subtask `title` in the run of `M`."""
    return next(row.base_branch for story in stored(w).stories for row in story.subtasks if row.card_id == w.ids[title])


def deleted_before_a2(w: Wired) -> None:
    """`a2` set `todo`, `a1` deleted and `a3` added after `a2`, on the board of `w`."""
    marked(w, "a2", "todo")
    deleted(w, "a1")
    joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))


def board_a() -> Wired:
    """`A` (`a1`, `a2`) and `B` (`b1`) blocked by `A`, the board edited by `deleted_before_a2` while `b1` is
    implemented."""
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1", blocked_by=["A"]))
    playing(w, calls={("b1", "implement"): lambda: deleted_before_a2(w)})
    return w


def test_a_built_card_set_back_while_its_blocker_story_gained_a_card_is_built_again():
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1", blocked_by=["A"]), a_story("C", "c1", blocked_by=["B"]))

    def edit() -> None:
        marked(w, "b1", "todo")
        joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))

    playing(w, calls={("c1", "implement"): edit})

    report = run_of_m(w)

    hashes = git(
        REPO, "log", "--format=[%(trailers:key=Plan-Hash,valueonly,separator=%x2C)]", f"{branch(w, 'a3')}..{branch(w, 'b1')}",
    ).splitlines()
    assert report.get("done") is True
    assert (bool(hashes), len(set(hashes)), "[]" in hashes) == (True, 1, False)


def test_a_card_paused_in_hand_goes_on_after_the_card_before_it_was_deleted():
    w = a_board(a_story("A", "a1", "a2"))
    steer = Steering(w)
    playing(w, calls={("a2", "implement"): lambda: steer.stop.request("pause")})
    assert run_of_m(w, steer.supervisors).get("paused") is True
    deleted(w, "a1")

    report = resumed(w)

    assert report.get("done") is True


def test_a_card_paused_in_hand_and_planned_again_goes_on_after_the_card_before_it_was_deleted():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", "b2"))
    first, second = Steering(w), Steering(w)
    playing(w, calls={("b2", "implement"): lambda: first.stop.request("pause")})
    assert run_of_m(w, first.supervisors).get("paused") is True
    joined(w, CardSeed("a2", parent="A", blocked_by=["a1"]))
    marked(w, "A", "todo")

    def a3_joins() -> None:
        joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))
        playing(w, calls={("a3", "implement"): lambda: second.stop.request("pause")})

    playing(w, calls={("a2", "implement"): a3_joins})
    assert resumed(w, second.supervisors).get("paused") is True
    deleted(w, "b1")

    report = resumed(w)

    assert (report.get("done"), [phase for card, phase in phases(w) if card == "b2"]) == (True, ["review"]), report


def test_a_built_first_card_set_back_after_the_card_before_it_was_deleted_is_refused_until_it_is_done_again():
    w = board_a()
    waited: list[float] = []

    async def pause(seconds: float) -> None:
        waited.append(seconds)
        if len(waited) == 1:
            marked(w, "a2", "done")

    report = run_of_m(w, replans=w.replans(pause))

    assert refusals(w) == ["CardShapeError: built work: " + rebuilt(w, "a2", branch(w, "a1"), "main")]
    assert (report.get("done"), phases(w).count(("a2", "implement"))) == (True, 1)


def test_a_built_first_card_of_a_story_unblocked_since_is_refused():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]), a_story("C", "c1", blocked_by=["B"]))

    def edit() -> None:
        marked(w, "b1", "todo")
        rechained(w, "B")
        joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))

    playing(w, calls={("c1", "implement"): edit})

    with pytest.raises(Killed):
        run_of_m(w, replans=killing(w))

    notice = "CardShapeError: built work: " + rebuilt(w, "b1", branch(w, "a1"), "main")
    assert (refusals(w), told_on_m(w)) == ([notice], [f'detail: "{notice}"'])


def test_a_built_later_card_set_back_after_the_card_before_it_was_deleted_is_refused():
    w = a_board(a_story("A", "a1", "a2", "a3"), a_story("B", "b1", blocked_by=["A"]))

    def edit() -> None:
        deleted(w, "a2")
        marked(w, "a3", "todo")
        rechained(w, "a3", "a1")

    playing(w, calls={("b1", "implement"): edit})

    with pytest.raises(Killed):
        run_of_m(w, replans=killing(w))

    notice = "CardShapeError: built work: " + rebuilt(w, "a3", branch(w, "a2"), branch(w, "a1"))
    assert (refusals(w), told_on_m(w)) == ([notice], [f'detail: "{notice}"'])


def test_a_built_card_put_after_a_card_that_was_built_elsewhere_is_refused():
    w = a_board(
        a_story("A", "a1"), a_story("B", "b1"), a_story("C", "c1", blocked_by=["A"]), a_story("D", "d1", blocked_by=["C"]),
    )

    def edit() -> None:
        rechained(w, "B", "A")
        rechained(w, "C", "B")
        marked(w, "c1", "todo")
        joined(w, CardSeed("d2", parent="D", blocked_by=["d1"]))

    playing(w, calls={("d1", "implement"): edit})

    with pytest.raises(Killed):
        run_of_m(w, replans=killing(w))

    notice = "CardShapeError: built work: " + rebuilt(w, "c1", branch(w, "a1"), branch(w, "b1"))
    assert (refusals(w), told_on_m(w)) == ([notice], [f'detail: "{notice}"'])


def test_a_built_card_whose_branch_is_gone_is_built_anew_on_the_base_the_board_now_gives():
    w = a_board(a_story("A", "a1", "a2"))
    steer = Steering(w)
    w.fakes.clock = DoneClock(w, "a2", lambda: steer.stop.request("pause"))
    assert run_of_m(w, steer.supervisors).get("paused") is True
    git(REPO, "worktree", "remove", "--force", str(REPO / ".claude/worktrees" / branch(w, "a2")))
    git(REPO, "branch", "-D", branch(w, "a2"))
    deleted(w, "a1")
    stopped = resumed(w)
    marked(w, "a2", "todo")

    report = resumed(w)

    assert "or set the card to `todo` to build it again" in stopped["detail"]
    assert (report.get("done"), phases(w).count(("a2", "implement")), base_of(w, "a2")) == (True, 2, "main"), report


def test_a_built_card_set_back_while_its_blocker_was_merged_into_the_base_and_archived_is_refused():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    steer = Steering(w)
    w.fakes.clock = DoneClock(w, "b1", lambda: steer.stop.request("pause"))
    assert run_of_m(w, steer.supervisors).get("paused") is True
    git(REPO, "checkout", "-q", "main")
    git(REPO, "merge", "-q", "--no-edit", branch(w, "a1"))
    marked(w, "A", "archived")
    marked(w, "b1", "todo")

    with pytest.raises(CardShapeError) as refused:
        resumed(w)

    assert str(refused.value) == "built work: " + rebuilt(w, "b1", branch(w, "a1"), "main")


def test_a_resume_of_the_refused_board_answers_the_same_text_and_records_nothing():
    w = board_a()
    with pytest.raises(Killed):
        run_of_m(w, replans=killing(w))

    with pytest.raises(CardShapeError) as refused:
        resumed(w)

    assert ([f"CardShapeError: {refused.value}"], base_of(w, "a2")) == (refusals(w), branch(w, "a1"))
