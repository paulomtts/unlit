"""Integration: a milestone run is paused in the middle of a card, a person edits its board, and the run is resumed,
through the real controller and over real git."""
from collections.abc import Callable
from dataclasses import replace

import pytest

from tests.fakes.edges import REPO
from tests.fakes.fake_command_runner import a_result
from tests.modules.runs.application.services.milestone_program import (
    INTEGRATED_BRANCH,
    PREFIX,
    CallingAgent,
    Steering,
    a_board,
    a_story,
    branch,
    phases,
    playing,
    run_id,
    stored,
    verifying,
)
from tests.modules.runs.application.wired import CardSeed, Wired, added, git, marked, rechained, retitled
from tests.modules.runs.graph_works import Killed
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.contract import ResumeRefused, ResumeResult, ResumeRun, RunResumed
from unlit.modules.runs.domain.census import SubtaskPlan

Edit = Callable[[Wired], Wired]


def killing() -> None:
    raise Killed


def paused_in_a2() -> Wired:
    """The run of `M`, with `A` (`a1` to `a4`) and `B` (`b1`), paused once `a2` had committed its work: `a1` is built,
    `a2` started, nothing else."""
    w = a_board(a_story("A", "a1", "a2", "a3", "a4"), a_story("B", "b1"))
    steer = Steering(w)
    playing(w, calls={("a2", "implement"): lambda: steer.stop.request("pause")})
    report = w.milestone_runs(steer.supervisors).run(
        w.ids["M"], root=REPO, base_branch="main", branch_prefix=PREFIX, commands=["true"],
    )
    assert report["paused"] is True, report
    return w


def resumed(w: Wired, killed_in: str | None = None) -> ResumeResult | None:
    """What the resume of `w`'s run answers, the same agent playing on; `None` when it died in the review of the card
    `killed_in`."""
    agent = w.fakes.launcher.agent
    assert isinstance(agent, CallingAgent)
    agent.calls = {} if killed_in is None else {(w.ids[killed_in], "review"): killing}
    try:
        return w.runs.resume(ResumeRun(run_id(w), REPO))
    except Killed:
        return None


def with_card(w: Wired, title: str, *blocked_by: str) -> Wired:
    """`w` with the new card `title` under `A`, blocked by the cards `blocked_by`."""
    w = replace(w, ids={**w.ids, **added(w, [CardSeed(title, parent="A", blocked_by=blocked_by)])})
    w.fakes.commands.directories.add(str(worktree_for(REPO, branch(w, title))))
    return w


def renamed(w: Wired, title: str) -> Wired:
    """`w` with the card `title` titled `another title` on its board, the folder a branch of that title would take
    ready too."""
    retitled(w, title, "another title")
    derived = subtask_branch(PREFIX, SubtaskPlan(w.ids[title], "another title", "todo"))
    w.fakes.commands.directories.add(str(worktree_for(REPO, derived)))
    return w


def unedited(w: Wired) -> Wired:
    return w


def a_card_after_the_started_one(w: Wired) -> Wired:
    w = with_card(w, "n", "a2")
    rechained(w, "a3", "n")
    return w


def a_card_before_the_started_one(w: Wired) -> Wired:
    w = with_card(w, "n", "a1")
    rechained(w, "a2", "n")
    return w


def the_started_card_canceled(w: Wired) -> Wired:
    marked(w, "a2", "canceled")
    rechained(w, "a3", "a1")
    return w


def the_started_card_renamed(w: Wired) -> Wired:
    return renamed(w, "a2")


def the_built_card_before_it_canceled(w: Wired) -> Wired:
    marked(w, "a1", "canceled")
    return w


def the_cards_after_it_reordered(w: Wired) -> Wired:
    rechained(w, "a4", "a2")
    rechained(w, "a3", "a4")
    return w


def built(w: Wired) -> dict[str, str]:
    """The title of each card `w`'s run built, with its recorded branch."""
    titles = {card: title for title, card in w.ids.items()}
    return {
        titles[row.card_id]: row.branch
        for story in stored(w).stories for row in story.subtasks
        if row.status == "done" and titles.get(row.card_id, "M").islower()
    }


def integrated_cards(w: Wired) -> set[str]:
    """The title of each card `w`'s run built whose branch is an ancestor of the integration branch."""
    held = git(REPO, "branch", "--format=%(refname:short)", "--merged", INTEGRATED_BRANCH).split()
    return {title for title, name in built(w).items() if name in held}


def implemented(w: Wired) -> dict[str, int]:
    """The title of each card with how often an agent implemented it."""
    walked = [title for title, phase in phases(w) if phase == "implement"]
    return {title: walked.count(title) for title in walked}


ALL = {"a1", "a2", "a3", "a4", "b1"}


@pytest.mark.parametrize("edit, killed_in, completed, twice", [
    pytest.param(unedited, "a2", ALL, set(), id="no edit"),
    pytest.param(a_card_after_the_started_one, "n", ALL | {"n"}, set(), id="a new card after the started one"),
    pytest.param(the_started_card_canceled, "a3", ALL - {"a2"}, set(), id="the started card canceled"),
    pytest.param(the_started_card_renamed, "a2", ALL, {"a2"}, id="the started card renamed starts afresh"),
    pytest.param(the_built_card_before_it_canceled, "a2", ALL, set(), id="the built card before it canceled"),
    pytest.param(the_cards_after_it_reordered, "a4", ALL, set(), id="the cards after it reordered"),
])
def test_every_completed_card_is_integrated_after_an_accepted_edit_and_a_kill(edit, killed_in, completed, twice):
    w = edit(paused_in_a2())

    died = resumed(w, killed_in)
    answer = resumed(w)

    assert (died, type(answer), answer.data.get("done")) == (None, RunResumed, True)
    assert (set(built(w)), integrated_cards(w)) == (completed, completed)
    assert {title for title, times in implemented(w).items() if times > 1} == twice


def test_a_card_put_before_a_started_one_is_refused_until_it_is_moved_after_it():
    w = a_card_before_the_started_one(paused_in_a2())
    n, a2 = w.ids["n"], w.ids["a2"]

    refused = resumed(w)
    rechained(w, "a2", "a1")
    rechained(w, "n", "a2")
    rechained(w, "a3", "n")
    answer = resumed(w)

    assert refused == ResumeRefused(
        "CardShapeError",
        f"built work: card {a2}, which this run already started on branch {branch(w, 'a2')}, was cut from"
        f" {branch(w, 'a1')} and the board now puts it after card {n}, on {branch(w, 'n')};"
        f" move card {n} after card {a2}, or cancel card {a2} and add it again",
    )
    assert (type(answer), answer.data.get("done"), integrated_cards(w)) == (
        RunResumed, True, ALL | {"n"},
    )


def test_a_started_card_canceled_and_added_again_is_built_on_the_card_put_before_it():
    w = a_card_before_the_started_one(paused_in_a2())
    marked(w, "a2", "canceled")
    w = with_card(w, "again", "n")
    rechained(w, "a3", "again")

    answer = resumed(w)

    assert (type(answer), answer.data.get("done"), integrated_cards(w)) == (
        RunResumed, True, {"a1", "n", "again", "a3", "a4", "b1"},
    )


def test_a_built_card_renamed_and_built_again_keeps_its_branch_over_a_killed_resume():
    w = a_board(a_story("A", "a1"))
    verifying(w, a_result(), a_result("1 failed", 1))
    playing(w)
    first = w.milestone_runs().run(w.ids["M"], root=REPO, base_branch="main", branch_prefix=PREFIX, commands=["true"])
    verifying(w, a_result())
    renamed(w, "a1")
    marked(w, "a1", "todo")
    before = len(phases(w))

    died = resumed(w, "a1")
    continued_from = len(phases(w))
    answer = resumed(w)

    assert (first["escalated"], died, type(answer), answer.data.get("done")) == (True, None, RunResumed, True)
    assert (phases(w)[before][1], [phase for title, phase in phases(w)[continued_from:] if title == "a1"]) == ("explore", ["review"])
    assert (built(w), integrated_cards(w)) == ({"a1": branch(w, "a1")}, {"a1"})
