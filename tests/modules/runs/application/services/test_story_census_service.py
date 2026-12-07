from pathlib import Path

import pytest

from tests.fakes.fake_board_port import FakeBoardPort
from tests.fakes.fake_runs_board import FakeRunsBoard
from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from tests.modules.runs.application.services.board_seeds import (
    MILESTONE_TITLE,
    PREFIX,
    SHAPES,
    branch_of,
    seed_milestone,
    seed_misshapen_story,
    seed_story,
    shape_problem,
    shape_refusal,
)
from tests.modules.runs.builders import a_plan_id
from unlit.modules.runs.application.services.story_census_service import StoryCensusService
from unlit.modules.runs.domain.census import Census
from unlit.modules.runs.domain.errors import CardShapeError, CensusOrderError, StoryBlockedError, WorkflowStepError
from unlit.modules.runs.domain.supervisor_plan import PlannedStory

ROOT = Path("/w/repo")


def census_of(board: FakeBoardPort, milestone: str, story: str, steps: FakeWorkflowSteps) -> Census:
    runs_board = FakeRunsBoard(board)
    return StoryCensusService(steps).story_census(
        runs_board.tree(milestone), runs_board.tree(story), root=ROOT, branch_prefix=PREFIX,
    )


def plan_of(
    board: FakeBoardPort, milestone: str, story: str, steps: FakeWorkflowSteps,
) -> tuple[Census, list[list[PlannedStory]], list[dict[str, str]], list[str]]:
    runs_board = FakeRunsBoard(board)
    return StoryCensusService(steps).story_plan(
        runs_board.tree(milestone), runs_board.tree(story), root=ROOT, base_branch="main", branch_prefix=PREFIX,
    )


def edges(census: Census) -> list[tuple[str, list[str]]]:
    return [(story.id, story.blocked_by) for story in census.stories]


def wave_ids(levels: list[list[PlannedStory]]) -> list[list[str]]:
    return [[planned.story.id for planned in level] for level in levels]


def lookup(tip: str) -> tuple[str, Path, str]:
    return ("ref_exists", ROOT, f"refs/heads/{tip}")


def test_a_done_blocker_whose_tip_is_local_is_kept_with_no_edges_and_the_story_stacks_on_it():
    board = FakeBoardPort()
    milestone = seed_milestone(board)
    blocker, (_b1, b2) = seed_story(board, milestone, 1, subtasks=2, status="done")
    seed_story(board, milestone, 2)
    story, _subtasks = seed_story(board, milestone, 3, blocked_by=[blocker])
    tip = branch_of(board, b2)
    steps = FakeWorkflowSteps(refs={f"refs/heads/{tip}": True})

    cut = census_of(board, milestone, story, steps)

    assert (cut.milestone_title, edges(cut), steps.journal) == (
        MILESTONE_TITLE, [(blocker, []), (story, [blocker])], [lookup(tip)],
    )


@pytest.mark.parametrize("status", ["canceled", "archived"])
def test_an_out_of_play_story_gives_no_stories_and_asks_no_git(status):
    board = FakeBoardPort()
    milestone = seed_milestone(board)
    story, _subtasks = seed_story(board, milestone, 1, status=status)
    seed_story(board, milestone, 2)
    steps = FakeWorkflowSteps()

    assert (census_of(board, milestone, story, steps), steps.journal) == (Census(MILESTONE_TITLE, []), [])


def test_a_done_blocker_whose_tip_is_gone_is_dropped_and_the_story_has_no_blocker():
    board = FakeBoardPort()
    milestone = seed_milestone(board)
    blocker, (b1,) = seed_story(board, milestone, 1, status="done")
    story, _subtasks = seed_story(board, milestone, 2, blocked_by=[blocker])
    tip = branch_of(board, b1)
    steps = FakeWorkflowSteps(refs={f"refs/heads/{tip}": False})

    cut = census_of(board, milestone, story, steps)

    assert (edges(cut), steps.journal) == ([(story, [])], [lookup(tip)])


def test_an_open_blocker_refuses_before_any_ref_lookup():
    board = FakeBoardPort()
    milestone = seed_milestone(board)
    blocker, _chain = seed_story(board, milestone, 1, status="in_progress")
    story, _subtasks = seed_story(board, milestone, 2, blocked_by=[blocker])
    steps = FakeWorkflowSteps()

    with pytest.raises(StoryBlockedError) as raised:
        census_of(board, milestone, story, steps)

    assert (raised.value.story_id, raised.value.blockers, steps.journal) == (story, (blocker,), [])


def test_a_cycle_elsewhere_in_the_milestone_refuses_before_any_git():
    board = FakeBoardPort()
    milestone = seed_milestone(board)
    seed_story(board, milestone, 1, blocked_by=[a_plan_id(2)])
    seed_story(board, milestone, 2, blocked_by=[a_plan_id(1)])
    story, _subtasks = seed_story(board, milestone, 3)
    steps = FakeWorkflowSteps()

    with pytest.raises(CensusOrderError, match="could not be ordered"):
        census_of(board, milestone, story, steps)

    assert steps.journal == []


def test_a_ref_lookup_failure_propagates():
    board = FakeBoardPort()
    milestone = seed_milestone(board)
    blocker, (b1,) = seed_story(board, milestone, 1, status="done")
    story, _subtasks = seed_story(board, milestone, 2, blocked_by=[blocker])
    tip = branch_of(board, b1)
    broke = WorkflowStepError("fatal: not a git repository")
    steps = FakeWorkflowSteps(refs={f"refs/heads/{tip}": broke})

    with pytest.raises(WorkflowStepError) as raised:
        census_of(board, milestone, story, steps)

    assert (raised.value is broke, steps.journal) == (True, [lookup(tip)])


def test_story_plan_names_only_its_story_in_tips_and_claims_no_integration_branch():
    board = FakeBoardPort()
    milestone = seed_milestone(board)
    blocker, (_b1, b2) = seed_story(board, milestone, 1, subtasks=2, status="done")
    story, (s1, s2) = seed_story(board, milestone, 2, subtasks=2, blocked_by=[blocker])
    seed_story(board, milestone, 3)
    tip = branch_of(board, b2)
    steps = FakeWorkflowSteps(refs={f"refs/heads/{tip}": True})

    plan, levels, tips, keys = plan_of(board, milestone, story, steps)

    assert (edges(plan), wave_ids(levels), levels[0][0].bases[s1], tips, keys) == (
        [(blocker, []), (story, [blocker])],
        [[story]],
        tip,
        [{"story": story, "tip": branch_of(board, s2)}],
        [
            f"card:{milestone}",
            f"card:{story}",
            f"card:{s1}",
            f"card:{s2}",
            f"branch:{branch_of(board, s1)}",
            f"branch:{branch_of(board, s2)}",
        ],
    )


def test_story_plan_of_an_out_of_play_story_claims_its_milestone_and_story_cards_only():
    board = FakeBoardPort()
    milestone = seed_milestone(board)
    story, _subtasks = seed_story(board, milestone, 1, status="canceled")
    steps = FakeWorkflowSteps()

    plan, levels, tips, keys = plan_of(board, milestone, story, steps)

    assert (plan, levels, tips, keys, steps.journal) == (
        Census(MILESTONE_TITLE, []), [], [], [f"card:{milestone}", f"card:{story}"], [],
    )


@pytest.mark.parametrize("shape", SHAPES)
def test_a_misshapen_story_is_refused_before_any_git(shape):
    board = FakeBoardPort()
    milestone = seed_milestone(board)
    blocker, (b1,) = seed_story(board, milestone, 1, status="done")
    story = seed_misshapen_story(board, milestone, 2, shape, blocked_by=[blocker])
    steps = FakeWorkflowSteps(refs={f"refs/heads/{branch_of(board, b1)}": True})

    with pytest.raises(CardShapeError) as raised:
        census_of(board, milestone, story, steps)

    assert (str(raised.value), steps.journal) == (shape_refusal(milestone, MILESTONE_TITLE, shape_problem(2, shape)), [])


@pytest.mark.parametrize("shape", SHAPES)
def test_a_misshapen_sibling_does_not_refuse_the_story(shape):
    board = FakeBoardPort()
    milestone = seed_milestone(board)
    story, _subtasks = seed_story(board, milestone, 1, subtasks=2)
    before = census_of(board, milestone, story, FakeWorkflowSteps())
    seed_misshapen_story(board, milestone, 2, shape)

    after = census_of(board, milestone, story, FakeWorkflowSteps())

    assert (after, edges(after)) == (before, [(story, [])])


def test_a_misshapen_story_is_refused_before_its_open_blocker():
    board = FakeBoardPort()
    milestone = seed_milestone(board)
    blocker, _chain = seed_story(board, milestone, 1, status="in_progress")
    story = seed_misshapen_story(board, milestone, 2, "unchained", blocked_by=[blocker])
    steps = FakeWorkflowSteps()

    with pytest.raises(CardShapeError) as raised:
        census_of(board, milestone, story, steps)

    assert (str(raised.value), steps.journal) == (
        shape_refusal(milestone, MILESTONE_TITLE, shape_problem(2, "unchained")), [],
    )


def test_a_cycle_elsewhere_wins_over_a_misshapen_story():
    board = FakeBoardPort()
    milestone = seed_milestone(board)
    seed_story(board, milestone, 1, blocked_by=[a_plan_id(2)])
    seed_story(board, milestone, 2, blocked_by=[a_plan_id(1)])
    story = seed_misshapen_story(board, milestone, 3, "unchained")
    steps = FakeWorkflowSteps()

    with pytest.raises(CensusOrderError, match="could not be ordered"):
        census_of(board, milestone, story, steps)

    assert steps.journal == []
