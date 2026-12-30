"""Integration: a milestone run is paused in the middle of a card, a person edits its board, and the run is resumed,
through the real controller and over real git."""
import contextlib
from collections.abc import Callable
from dataclasses import replace

import pytest
from typer.testing import CliRunner

from tests.fakes.edges import REPO
from tests.fakes.fake_command_runner import a_result
from tests.modules.runs.application.services.milestone_program import (
    INTEGRATED_BRANCH,
    PREFIX,
    CallingAgent,
    DoneClock,
    Steering,
    a_board,
    a_story,
    branch,
    followed,
    phases,
    playing,
    run_id,
    stored,
    verifying,
)
from tests.modules.runs.application.wired import CardSeed, Wired, added, deleted, git, marked, moved, rechained, retitled
from tests.modules.runs.graph_works import Killed
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.contract import ResetRun, ResumeRefused, ResumeResult, ResumeRun, RunResumed
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.models import SubtaskRun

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
    `killed_in`. One that ends `done` has integrated each card the run built, or names its branch in a warning."""
    agent = w.fakes.launcher.agent
    assert isinstance(agent, CallingAgent)
    agent.calls = {} if killed_in is None else {(w.ids[killed_in], "review"): killing}
    try:
        answer = w.runs.resume(ResumeRun(run_id(w), REPO))
    except Killed:
        return None
    if isinstance(answer, RunResumed) and answer.data.get("done"):
        said = " ".join(answer.data["warnings"])
        assert {title for title, name in built(w).items() if name not in said} <= integrated_cards(w)
    return answer


def with_card(w: Wired, title: str, *blocked_by: str, parent: str = "A") -> Wired:
    """`w` with the new card `title` under `parent`, blocked by the cards `blocked_by`."""
    w = replace(w, ids={**w.ids, **added(w, [CardSeed(title, parent=parent, blocked_by=blocked_by)])})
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


def a_new_story(w: Wired) -> Wired:
    return with_card(with_card(w, "C", parent="M"), "c1", parent="C")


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
    pytest.param(a_new_story, "c1", ALL | {"c1"}, set(), id="a new story"),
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
    stopped = resumed(w)
    followed(stopped.data["detail"])
    answer = resumed(w)

    assert (stopped.data["phase"], f"an earlier build of card {w.ids['a1']}" in stopped.data["detail"]) == ("integrate", True)
    assert (first["escalated"], died, type(answer), answer.data.get("done")) == (True, None, RunResumed, True)
    assert (phases(w)[before][1], [phase for title, phase in phases(w)[continued_from:] if title == "a1"]) == ("explore", ["review"])
    assert (built(w), integrated_cards(w)) == ({"a1": branch(w, "a1")}, {"a1"})


def test_a_card_renamed_after_a_kill_between_its_done_mark_and_its_row_keeps_its_branch(monkeypatch):
    w = a_board(a_story("A", "a1", "a2"))
    playing(w)
    monkeypatch.setattr(w.fakes.clock, "now", DoneClock(w, "a1", killing).now)
    with pytest.raises(Killed):
        w.milestone_runs().run(w.ids["M"], root=REPO, base_branch="main", branch_prefix=PREFIX, commands=["true"])
    [row, _] = stored(w).stories[0].subtasks
    assert (w.statuses()["a1"], row.status) == ("done", "started")

    answer = resumed(renamed(w, "a1"))

    assert (type(answer), answer.data.get("done"), implemented(w)) == (RunResumed, True, {"a1": 1, "a2": 1})
    assert row.branch in git(REPO, "branch", "--format=%(refname:short)", "--merged", INTEGRATED_BRANCH).split()


def test_an_older_run_that_built_beside_a_started_card_goes_on_once_the_card_is_added_again():
    w = a_card_before_the_started_one(paused_in_a2())
    records = w.app.ports.runs.records
    with records.hold(run_id(w), ()):
        records.record_subtask(w.ids["A"], SubtaskRun(
            card_id=w.ids["n"], branch=branch(w, "n"), base_branch=branch(w, "a1"), status="started",
            worktree_path=worktree_for(REPO, branch(w, "n")),
        ))

    refused = resumed(w)
    marked(w, "a2", "canceled")
    w = with_card(w, "again", "n")
    rechained(w, "a3", "again")
    answer = resumed(w)

    assert refused == ResumeRefused(
        "CardShapeError",
        f"built work: card {w.ids['a2']}, which this run already started on branch {branch(w, 'a2')}, was cut from"
        f" {branch(w, 'a1')} and the board now puts it after card {w.ids['n']}, on {branch(w, 'n')};"
        f" cancel card {w.ids['a2']} and add it again",
    )
    assert (type(answer), answer.data.get("done"), integrated_cards(w)) == (
        RunResumed, True, {"a1", "n", "again", "a3", "a4", "b1"},
    )


@pytest.mark.parametrize("put_right, completed", [
    pytest.param(lambda w: moved(w, "a1", "A"), {"b1"}, id="moved back"),
    pytest.param(lambda w: marked(w, "a1", "canceled"), {"b1"}, id="canceled"),
])
def test_a_built_card_moved_out_of_a_canceled_story_is_refused_until_it_is_put_right(put_right, completed):
    w = paused_in_a2()
    marked(w, "A", "canceled")
    rechained(w, "a1", "b1")
    moved(w, "a1", "B")

    refused = resumed(w)
    put_right(w)
    answer = resumed(w)

    assert refused == ResumeRefused(
        "CardShapeError",
        f"built work: card {w.ids['a1']}, which this run built under story {w.ids['A']}, is now under story {w.ids['B']};"
        " move it back, or cancel it to leave its work out",
    )
    assert (type(answer), answer.data.get("done"), integrated_cards(w)) == (RunResumed, True, completed)


def test_a_card_put_before_one_a_person_finished_is_refused_until_it_is_moved_after_it():
    w = paused_in_a2()
    marked(w, "a2", "done")
    w = a_card_before_the_started_one(w)

    refused = resumed(w)
    rechained(w, "a2", "a1")
    rechained(w, "n", "a2")
    rechained(w, "a3", "n")
    answer = resumed(w)

    assert refused == ResumeRefused(
        "CardShapeError",
        f"stack: card {w.ids['n']} is open and stands before card {w.ids['a2']}, which is already finished;"
        " move it after the finished cards",
    )
    assert (type(answer), answer.data.get("done"), integrated_cards(w)) == (RunResumed, True, ALL - {"a2"} | {"n"})


def test_several_edits_each_followed_by_a_kill_lose_nothing_and_build_nothing_twice():
    w = a_card_after_the_started_one(paused_in_a2())
    died = [resumed(w, "n")]
    marked(w, "a1", "canceled")
    died.append(resumed(w, "a3"))
    marked(w, "n", "canceled")
    w = with_card(w, "last", "a3")
    rechained(w, "a4", "last")
    died.append(resumed(w, "last"))
    renamed(w, "a3")
    answer = resumed(w)

    assert (died, type(answer), answer.data.get("done")) == ([None, None, None], RunResumed, True)
    assert integrated_cards(w) == set(built(w)) == ALL | {"n", "last"}
    assert implemented(w) == dict.fromkeys(ALL | {"n", "last"}, 1)


def test_an_open_card_with_a_missing_link_is_refused_until_the_card_done_by_hand_is_canceled():
    w = paused_in_a2()
    marked(w, "a3", "done")

    refused = resumed(w)
    marked(w, "a3", "canceled")
    rechained(w, "a4", "a2")
    answer = resumed(w)

    assert refused == ResumeRefused(
        "CardShapeError",
        f"stack: card {w.ids['a3']} is done, this run did not build it, and its branch {branch(w, 'a3')} does not exist;"
        " cancel the card to leave it out of the stack",
    )
    assert (type(answer), answer.data.get("done"), integrated_cards(w)) == (RunResumed, True, ALL - {"a3"})


def test_a_built_card_canceled_beside_a_killed_one_that_was_planned_after_it_stays_in_the_stack():
    w = a_board(a_story("A", "a1", "a2", "a3"), a_story("B", "b1"))
    steer = Steering(w)
    playing(w, calls={("a1", "implement"): lambda: steer.stop.request("pause")})
    w.milestone_runs(steer.supervisors).run(
        w.ids["M"], root=REPO, base_branch="main", branch_prefix=PREFIX, commands=["true"],
    )
    rechained(w, "a2")
    rechained(w, "a3", "a1")
    rechained(w, "a2", "a3")
    died = [resumed(w, "a3")]
    marked(w, "a3", "canceled")
    rechained(w, "a2", "a1")
    died.append(resumed(w, "b1"))
    marked(w, "a2", "canceled")

    answer = resumed(w)

    assert (died, type(answer), answer.data["done"], answer.data["warnings"]) == ([None, None], RunResumed, True, [])
    assert integrated_cards(w) == {"a1", "a2", "b1"}


def as_an_older_engine_left_it(a2_status: str) -> Wired:
    """The run of `M`, with `A` (`a1`, `n`, `a2`) and `B` (`b1`), killed in `b1`: `a1` and `n` are built, `a2` was
    cut from `a1` and its row, set to `a2_status`, records the branch of `n` as its base, as a run that took an insertion wrote it."""
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1"))
    playing(w, calls={("a2", "review"): killing})
    with pytest.raises(Killed):
        w.milestone_runs().run(w.ids["M"], root=REPO, base_branch="main", branch_prefix=PREFIX, commands=["true"])
    marked(w, "a2", "canceled")
    w = with_card(w, "n", "a1")
    assert resumed(w, "b1") is None
    marked(w, "a2", "done" if a2_status == "done" else "in_progress")
    rechained(w, "a2", "n")
    [row] = [each for each in stored(w).stories[0].subtasks if each.card_id == w.ids["a2"]]
    records = w.app.ports.runs.records
    with records.hold(run_id(w), ()):
        records.record_subtask(w.ids["A"], row.model_copy(update={"base_branch": branch(w, "n"), "status": a2_status}))
    return w


def merged_into(w: Wired, title: str, tip: str) -> None:
    """The branch of `title` merged into the branch of `tip` in its worktree, the conflicts settled for `tip`."""
    git(worktree_for(REPO, branch(w, tip)), "merge", "-q", "-X", "ours", "-m", "take it in", branch(w, title))


@pytest.mark.parametrize("a2_status, follow, warned", [
    pytest.param("started", lambda w: merged_into(w, "n", "a2"), False, id="merged into a card finished by the resume"),
    pytest.param("done", lambda w: merged_into(w, "n", "a2"), False, id="merged"),
    pytest.param("done", lambda w: marked(w, "n", "canceled"), True, id="canceled"),
])
def test_finished_work_no_tip_holds_escalates_until_it_is_merged_or_canceled(a2_status, follow, warned):
    w = as_an_older_engine_left_it(a2_status)
    n, a2 = branch(w, "n"), branch(w, "a2")

    held = resumed(w)
    status = stored(w).status
    follow(w)
    answer = resumed(w)

    assert (status, held.data["phase"], held.data["story"], held.data["detail"]) == (
        "escalated", "integrate", None,
        f"card {w.ids['n']} is finished and {INTEGRATED_BRANCH} does not hold its branch {n}, because {a2}, the tip of its"
        f" story, does not; merge {n} into {a2}, or cancel card {w.ids['n']} to leave its work out, then"
        f" `unlit resume {run_id(w)}`",
    )
    assert (answer.data["done"], answer.data["warnings"]) == (True, [
        f"the work of card {w.ids['n']} is left out: it is canceled, and {INTEGRATED_BRANCH} does not hold its branch {n}",
    ] if warned else [])
    assert ("n" in integrated_cards(w)) is not warned


def test_two_cards_built_side_by_side_are_refused_until_one_is_canceled_and_added_again():
    w = as_an_older_engine_left_it("done")
    [row] = [each for each in stored(w).stories[0].subtasks if each.card_id == w.ids["a2"]]
    records = w.app.ports.runs.records
    with records.hold(run_id(w), ()):
        records.record_subtask(w.ids["A"], row.model_copy(update={"base_branch": branch(w, "a1")}))

    refused = resumed(w)
    marked(w, "n", "canceled")
    rechained(w, "a2", "a1")
    w = with_card(w, "again", "a2")
    answer = resumed(w)

    assert refused == ResumeRefused(
        "CardShapeError",
        f"built work: card {w.ids['a2']} and card {w.ids['n']}, which the board now puts before it, were built side by side:"
        f" neither holds the other's work; cancel card {w.ids['n']}, which leaves its work out, and add it again after card"
        f" {w.ids['a2']}",
    )
    assert (answer.data["done"], integrated_cards(w)) == (True, {"a1", "a2", "again", "b1"})
    assert [branch(w, "n") in each for each in answer.data["warnings"]] == [True]


def test_a_moved_built_card_another_one_stands_on_keeps_its_work_when_it_is_canceled():
    w = paused_in_a2()
    rechained(w, "a2")
    rechained(w, "a1", "b1")
    moved(w, "a1", "B")

    refused = resumed(w)
    marked(w, "a1", "canceled")
    answer = resumed(w)

    assert refused == ResumeRefused(
        "CardShapeError",
        f"built work: card {w.ids['a1']}, which this run built under story {w.ids['A']}, is now under story {w.ids['B']};"
        f" move it back, or cancel it: its work stays all the same, because card {w.ids['a2']} stands on it",
    )
    assert (answer.data["done"], integrated_cards(w)) == (True, ALL)


def described(w: Wired, title: str, text: str) -> None:
    """Give the card `title` of `w`'s board the description `text` and put it back to `todo`."""
    with contextlib.chdir(REPO):
        done = CliRunner().invoke(w.app.cli, ["update", w.ids[title], "--description", text, "--status", "todo"], obj=w.app)
    assert done.exit_code == 0, done.output


def test_a_relaunch_over_changed_cards_paused_before_a_stale_branch_is_cut_again_goes_on():
    w = a_board(a_story("A", "a1", "a2"))
    given = {"root": REPO, "base_branch": "main", "branch_prefix": PREFIX, "commands": ["true"]}
    steer = Steering(w)
    playing(w, calls={("a2", "implement"): lambda: steer.stop.request("pause")})
    w.milestone_runs(steer.supervisors).run(w.ids["M"], **given)
    w.runs.reset(ResetRun(run_id(w), REPO))
    w.fakes.clock.advance(60)
    described(w, "a1", "other")
    described(w, "a2", "other")
    playing(w, calls={("a2", "explore"): lambda: steer.stop.request("pause")})
    paused = w.milestone_runs(steer.supervisors).run(w.ids["M"], **given)

    answer = w.runs.resume(ResumeRun(paused["run_id"], REPO))

    held = git(REPO, "branch", "--format=%(refname:short)", "--merged", INTEGRATED_BRANCH).split()
    assert (paused.get("paused"), type(answer), answer.data.get("done")) == (True, RunResumed, True)
    assert {branch(w, "a1"), branch(w, "a2")} <= set(held)


@pytest.mark.parametrize("take_out, reason", [
    pytest.param(lambda w: marked(w, "a3", "canceled"), "it is canceled", id="canceled"),
    pytest.param(lambda w: deleted(w, "a3"), "it is no longer on the milestone", id="deleted"),
])
def test_a_finished_card_taken_out_while_it_was_built_again_is_named_as_left_out(take_out, reason):
    w = a_board(a_story("A", "a1", "a3"), a_story("B", "b1"))
    playing(w, calls={("b1", "review"): killing})
    with pytest.raises(Killed):
        w.milestone_runs().run(w.ids["M"], root=REPO, base_branch="main", branch_prefix=PREFIX, commands=["true"])
    w.fakes.clock.advance(60)
    marked(w, "a3", "todo")
    assert resumed(w, "a3") is None
    name = branch(w, "a3")
    take_out(w)

    answer = w.runs.resume(ResumeRun(run_id(w), REPO))

    assert (answer.data["done"], [each for each in answer.data["warnings"] if "left out" in each]) == (True, [
        f"the work of card {w.ids['a3']} is left out: {reason}, and {INTEGRATED_BRANCH} does not hold its branch {name}",
    ])


def test_a_card_built_again_to_the_end_is_not_named():
    w = a_board(a_story("A", "a1", "a3"), a_story("B", "b1"))
    playing(w, calls={("b1", "review"): killing})
    with pytest.raises(Killed):
        w.milestone_runs().run(w.ids["M"], root=REPO, base_branch="main", branch_prefix=PREFIX, commands=["true"])
    w.fakes.clock.advance(60)
    marked(w, "a3", "todo")
    assert resumed(w, "a3") is None

    answer = resumed(w)

    assert (answer.data["done"], answer.data["warnings"], integrated_cards(w)) == (True, [], {"a1", "a3", "b1"})
