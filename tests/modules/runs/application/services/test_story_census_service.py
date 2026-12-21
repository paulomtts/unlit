from collections.abc import Sequence
from pathlib import Path

import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.runs.application.wired import (
    SPREAD_UUIDS,
    CardSeed,
    Wired,
    a_repository,
    a_tip,
    added,
    blocked_into_a_cycle,
    git,
    wired,
)
from unlit.modules.runs.application.logic.card_status import is_finished
from unlit.modules.runs.application.logic.stack_geometry import story_root, subtask_branch
from unlit.modules.runs.application.services.story_census_service import StoryCensusService
from unlit.modules.runs.domain.census import Census, SubtaskPlan
from unlit.modules.runs.domain.errors import CardShapeError, CensusOrderError, StoryBlockedError, WorkflowStepError
from unlit.modules.runs.domain.stack import RootPlan
from unlit.modules.runs.domain.supervisor_plan import PlannedStory

PREFIX = "m3"

MILESTONE_TITLE = "Milestone 3: orchestration"

PLAIN = SANDBOX / "plain"
"""A folder that is no git repository: a census rooted there fails on the first `git` it asks."""


def story(
    n: int, *, subtasks: int = 1, status: str | None = None, blocked_by: Sequence[int] = (),
) -> list[CardSeed]:
    """The seeds of `Story <n>` under the milestone, blocked by the stories numbered in `blocked_by`, with its
    `subtasks` chained in order, each `done` when the story is finished."""
    title = f"Story {n}"
    chained = "done" if status is not None and is_finished(status) else None
    seeds = [CardSeed(title, parent=MILESTONE_TITLE, blocked_by=[f"Story {each}" for each in blocked_by], status=status)]
    for k in range(1, subtasks + 1):
        before = [f"{title} subtask {k - 1}"] if k > 1 else []
        seeds.append(CardSeed(f"{title} subtask {k}", parent=title, blocked_by=before, status=chained))
    return seeds


def misshapen(n: int, shape: str, *, blocked_by: Sequence[int] = ()) -> list[CardSeed]:
    """The seeds of `Story <n>` with no subtask (`"no subtask"`), or with a second subtask its first does not block
    (`"unchained"`)."""
    if shape == "no subtask":
        return story(n, subtasks=0, blocked_by=blocked_by)
    return [*story(n, blocked_by=blocked_by), CardSeed(f"Story {n} subtask 2", parent=f"Story {n}")]


def a_board(*stories: list[CardSeed]) -> Wired:
    a_repository()
    PLAIN.mkdir()
    return wired(cards=[CardSeed(MILESTONE_TITLE), *(seed for seeds in stories for seed in seeds)], uuids=SPREAD_UUIDS)


def census_of(w: Wired, title: str, root: Path = REPO) -> Census:
    board = w.app.ports.runs.board
    return StoryCensusService(w.app.ports.runs.steps).story_census(
        board.tree(w.ids[MILESTONE_TITLE], repo_dir=REPO), board.tree(w.ids[title], repo_dir=REPO), root=root,
        base_branch="main", branch_prefix=PREFIX,
    )


def plan_of(
    w: Wired, title: str, root: Path = REPO,
) -> tuple[Census, list[list[PlannedStory]], list[dict[str, str]], list[str]]:
    board = w.app.ports.runs.board
    return StoryCensusService(w.app.ports.runs.steps).story_plan(
        board.tree(w.ids[MILESTONE_TITLE], repo_dir=REPO), board.tree(w.ids[title], repo_dir=REPO), root=root,
        base_branch="main", branch_prefix=PREFIX,
    )


def branch_of(w: Wired, title: str) -> str:
    return subtask_branch(PREFIX, SubtaskPlan(w.ids[title], title, w.statuses()[title]))


def branched(w: Wired, title: str) -> str:
    """The branch of the subtask `title`, cut in `REPO` from `main` with one commit `main` does not hold."""
    return a_tip(branch_of(w, title))


def merged_into_main(tip: str) -> None:
    """`tip` merged into `main` in `REPO`, then one more commit on `main`, as a later fix round."""
    git(REPO, "merge", "-q", "--no-ff", "-m", f"merge {tip}", tip)
    git(REPO, "commit", "-q", "--allow-empty", "-m", "a later fix round")


def with_origin() -> None:
    """`REPO` given a real `origin`, a bare clone under the sandbox, fetched as `REPO` is now."""
    origin = SANDBOX / "origin.git"
    git(SANDBOX, "clone", "-q", "--bare", str(REPO), str(origin))
    git(REPO, "remote", "add", "origin", str(origin))
    git(REPO, "fetch", "-q", "origin")


def pushed() -> None:
    """`REPO`'s `main` pushed to `origin` and fetched back."""
    git(REPO, "push", "-q", "origin", "main")
    git(REPO, "fetch", "-q", "origin")


def edges(census: Census) -> list[tuple[str, list[str]]]:
    return [(each.id, each.blocked_by) for each in census.stories]


def wave_ids(levels: list[list[PlannedStory]]) -> list[list[str]]:
    return [[planned.story.id for planned in level] for level in levels]


def unchained(w: Wired, n: int) -> str:
    title = f"Story {n}"
    return (
        f'subtask "{title} subtask 2" ({w.ids[f"{title} subtask 2"]}) of story "{title}" ({w.ids[title]}) '
        f'is not blocked by "{title} subtask 1" ({w.ids[f"{title} subtask 1"]}), the subtask before it'
    )


def shape_refusal(w: Wired, *problems: str) -> str:
    return (
        f'card shape: milestone "{MILESTONE_TITLE}" ({w.ids[MILESTONE_TITLE]}) has {len(problems)} problem(s) — '
        + "; ".join(problems)
        + " — a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again"
    )


def test_a_done_blocker_whose_tip_is_local_is_kept_with_no_edges_and_the_story_stacks_on_it():
    w = a_board(story(1, subtasks=2, status="done"), story(2), story(3, blocked_by=[1]))
    branched(w, "Story 1 subtask 2")

    cut = census_of(w, "Story 3")

    blocker, selected = w.ids["Story 1"], w.ids["Story 3"]
    assert (cut.milestone_title, edges(cut)) == (MILESTONE_TITLE, [(blocker, []), (selected, [blocker])])


def test_a_done_blocker_whose_tip_is_merged_into_the_base_is_dropped_and_the_story_roots_on_the_base():
    w = a_board(story(1, subtasks=2, status="done"), story(2, subtasks=2, blocked_by=[1]))
    merged_into_main(branched(w, "Story 1 subtask 2"))

    plan, levels, _, _ = plan_of(w, "Story 2")

    assert (edges(plan), levels[0][0].bases[w.ids["Story 2 subtask 1"]]) == ([(w.ids["Story 2"], [])], "main")


@pytest.mark.parametrize("on_origin, root", [
    pytest.param(False, "tip", id="merged into the local base only: kept"),
    pytest.param(True, "main", id="merged into origin's base: dropped"),
])
def test_a_merged_blocker_is_judged_against_origins_base_when_origin_has_it(on_origin, root):
    w = a_board(story(1, subtasks=2, status="done"), story(2, subtasks=2, blocked_by=[1]))
    with_origin()
    tip = branched(w, "Story 1 subtask 2")
    merged_into_main(tip)
    if on_origin:
        pushed()

    plan, levels, _, _ = plan_of(w, "Story 2")

    blocker, selected = w.ids["Story 1"], w.ids["Story 2"]
    expected = [(blocker, []), (selected, [blocker])] if root == "tip" else [(selected, [])]
    assert (edges(plan), levels[0][0].bases[w.ids["Story 2 subtask 1"]]) == (expected, tip if root == "tip" else "main")


def test_of_two_done_blockers_only_the_one_the_base_lacks_is_kept_and_the_story_roots_on_its_tip():
    w = a_board(story(1, status="done"), story(2, status="done"), story(3, blocked_by=[1, 2]))
    merged_into_main(branched(w, "Story 1 subtask 1"))
    kept = branched(w, "Story 2 subtask 1")

    plan, _, _, _ = plan_of(w, "Story 3")

    by_id = {each.id: each for each in plan.stories}
    selected, unmerged = w.ids["Story 3"], w.ids["Story 2"]
    assert (edges(plan), story_root(by_id[selected], by_id, PREFIX, "main")) == (
        [(unmerged, []), (selected, [unmerged])], RootPlan("tip", kept, (unmerged,)),
    )


@pytest.mark.parametrize("status", ["canceled", "archived"])
def test_an_out_of_play_story_gives_no_stories_and_asks_no_git(status):
    w = a_board(story(1, status=status), story(2))

    assert census_of(w, "Story 1", root=PLAIN) == Census(MILESTONE_TITLE, [])


def test_a_done_blocker_whose_tip_is_gone_is_dropped_and_the_story_has_no_blocker():
    w = a_board(story(1, status="done"), story(2, blocked_by=[1]))

    cut = census_of(w, "Story 2")

    assert edges(cut) == [(w.ids["Story 2"], [])]


def test_an_open_blocker_refuses_before_any_ref_lookup():
    w = a_board(story(1, status="in_progress"), story(2, blocked_by=[1]))

    with pytest.raises(StoryBlockedError) as raised:
        census_of(w, "Story 2", root=PLAIN)

    assert (raised.value.story_id, raised.value.blockers) == (w.ids["Story 2"], (w.ids["Story 1"],))


def test_a_cycle_elsewhere_in_the_milestone_refuses_before_any_git():
    w = a_board(story(2), story(1, blocked_by=[2]), story(3))
    blocked_into_a_cycle(w, "Story 2", "Story 1")

    with pytest.raises(CensusOrderError, match="could not be ordered"):
        census_of(w, "Story 3", root=PLAIN)


def test_a_ref_lookup_failure_propagates():
    w = a_board(story(1, status="done"), story(2, blocked_by=[1]))

    with pytest.raises(WorkflowStepError) as raised:
        census_of(w, "Story 2", root=PLAIN)

    assert "not a git repository" in str(raised.value)


def test_story_plan_names_only_its_story_in_tips_and_claims_no_integration_branch():
    w = a_board(story(1, subtasks=2, status="done"), story(2, subtasks=2, blocked_by=[1]), story(3))
    tip = branched(w, "Story 1 subtask 2")

    plan, levels, tips, keys = plan_of(w, "Story 2")

    blocker, selected, s1, s2 = (w.ids[title] for title in ("Story 1", "Story 2", "Story 2 subtask 1", "Story 2 subtask 2"))
    assert (edges(plan), wave_ids(levels), levels[0][0].bases[s1], tips, keys) == (
        [(blocker, []), (selected, [blocker])],
        [[selected]],
        tip,
        [{"story": selected, "tip": branch_of(w, "Story 2 subtask 2")}],
        [
            f"card:{w.ids[MILESTONE_TITLE]}",
            f"card:{selected}",
            f"card:{s1}",
            f"card:{s2}",
            f"branch:{branch_of(w, 'Story 2 subtask 1')}",
            f"branch:{branch_of(w, 'Story 2 subtask 2')}",
        ],
    )


def test_story_plan_of_an_out_of_play_story_claims_its_milestone_and_story_cards_only():
    w = a_board(story(1, status="canceled"))

    plan, levels, tips, keys = plan_of(w, "Story 1", root=PLAIN)

    assert (plan, levels, tips, keys) == (
        Census(MILESTONE_TITLE, []), [], [], [f"card:{w.ids[MILESTONE_TITLE]}", f"card:{w.ids['Story 1']}"],
    )


def test_a_misshapen_story_is_refused_before_any_git():
    w = a_board(story(1, status="done"), misshapen(2, "unchained", blocked_by=[1]))

    with pytest.raises(CardShapeError) as raised:
        census_of(w, "Story 2", root=PLAIN)

    assert str(raised.value) == shape_refusal(w, unchained(w, 2))


def test_a_misshapen_sibling_does_not_refuse_the_story():
    w = a_board(story(1, subtasks=2))
    before = census_of(w, "Story 1")
    added(w, misshapen(2, "no subtask"))

    after = census_of(w, "Story 1")

    assert (after, edges(after)) == (before, [(w.ids["Story 1"], [])])


def test_a_misshapen_story_is_refused_before_its_open_blocker():
    w = a_board(story(1, status="in_progress"), misshapen(2, "unchained", blocked_by=[1]))

    with pytest.raises(CardShapeError) as raised:
        census_of(w, "Story 2", root=PLAIN)

    assert str(raised.value) == shape_refusal(w, unchained(w, 2))


def test_a_cycle_elsewhere_wins_over_a_misshapen_story():
    w = a_board(story(2), story(1, blocked_by=[2]), misshapen(3, "unchained"))
    blocked_into_a_cycle(w, "Story 2", "Story 1")

    with pytest.raises(CensusOrderError, match="could not be ordered"):
        census_of(w, "Story 3", root=PLAIN)
