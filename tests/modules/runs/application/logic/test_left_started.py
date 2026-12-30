import pytest

from tests.modules.runs.builders import a_lane_outcome, a_run, a_story_plan, a_story_run, a_subtask_plan, a_subtask_run
from unlit.modules.runs.application.logic.left_started import left_started
from unlit.modules.runs.domain.bases import BASES_STORY_ID
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID
from unlit.modules.runs.domain.models import StoryRun


def a_row(card_id: str, status: str = "started") -> StoryRun:
    return a_story_run(card_id, []).model_copy(update={"status": status})


def a_built(status: str) -> StoryRun:
    return a_story_run("s1", [a_subtask_run("t1", "done")]).model_copy(update={"status": status})


OPEN = [a_story_plan("s1", subtasks=[a_subtask_plan("t1", "done"), a_subtask_plan("t2")])]
COMPLETE = [a_story_plan("s1", subtasks=[a_subtask_plan("t1", "done"), a_subtask_plan("t2", "done")])]


@pytest.mark.parametrize("rows, outcomes, stories, expected", [
    pytest.param([], [], [], [], id="no_rows"),
    pytest.param(
        [a_row("s1", "pending"), a_row("s2", "done"), a_row("s3", "stopped"), a_row("s4", "escalated"),
         a_row("s5", "canceled")],
        [a_lane_outcome("stopped", "s3"), a_lane_outcome("escalated", "s4")], [], [], id="none_started",
    ),
    pytest.param([a_row("s1")], [a_lane_outcome("stopped", "s1")], OPEN, [("s1", "stopped")],
                 id="a_yielded_story_is_stopped"),
    pytest.param([a_row("s1")], [a_lane_outcome("done", "s1")], OPEN, [("s1", "done")],
                 id="a_story_with_nothing_left_is_done"),
    pytest.param([a_row("s1")], [], COMPLETE, [("s1", "done")], id="a_complete_story_a_kill_left_started_is_done"),
    pytest.param([a_row("s1")], [], OPEN, [("s1", "stopped")], id="a_story_with_no_outcome_and_cards_left_is_stopped"),
    pytest.param([a_row("s1")], [], [], [("s1", "stopped")], id="a_story_the_plan_does_not_hold_is_stopped"),
    pytest.param(
        [a_row(BASES_STORY_ID), a_row(INTEGRATE_STORY_ID)],
        [a_lane_outcome("done", BASES_STORY_ID), a_lane_outcome("done", INTEGRATE_STORY_ID)],
        [a_story_plan(BASES_STORY_ID, subtasks=[]), a_story_plan(INTEGRATE_STORY_ID, subtasks=[])],
        [], id="the_bases_and_integrate_rows_are_left",
    ),
    pytest.param([a_row("s1")], [a_lane_outcome("stopped", "s1")], COMPLETE, [("s1", "stopped")],
                 id="a_stopped_outcome_is_stopped_though_nothing_is_left"),
    pytest.param([a_row("s1")], [a_lane_outcome("stopped", "s1"), a_lane_outcome("done", "s1")], COMPLETE,
                 [("s1", "stopped")], id="the_first_outcome_of_a_story_decides"),
    pytest.param([a_row("s1")], [a_lane_outcome("done", None, None)], [], [("s1", "stopped")],
                 id="an_outcome_of_no_story_matches_no_row"),
    pytest.param(
        [a_row("s1"), a_row("s2")], [a_lane_outcome("escalated", "s1"), a_lane_outcome("pending", "s2")],
        [*COMPLETE, a_story_plan("s2", subtasks=[])], [("s1", "stopped"), ("s2", "stopped")],
        id="an_escalated_or_a_pending_outcome_is_stopped",
    ),
    pytest.param([a_built("pending")], [a_lane_outcome("done", "s1")], OPEN, [("s1", "done")],
                 id="a_built_story_a_replan_left_pending_is_done_with_its_outcome"),
    pytest.param([a_built("pending")], [], COMPLETE, [("s1", "done")],
                 id="a_built_story_a_replan_left_pending_is_done_with_nothing_left"),
    pytest.param([a_built("pending")], [a_lane_outcome("stopped", "s1")], OPEN, [], id="a_built_pending_story_with_cards_left_stays"),
    pytest.param([a_built("stopped")], [], COMPLETE, [("s1", "done")], id="a_built_story_an_earlier_life_stopped_is_done_when_complete"),
    pytest.param([a_built("escalated")], [], OPEN, [], id="a_built_escalated_story_with_cards_left_stays"),
    pytest.param([a_row("s1", "pending")], [], COMPLETE, [], id="a_pending_story_the_run_built_nothing_of_stays"),
    pytest.param(
        [a_row("s2"), a_row("s3", "done"), a_row("s1")], [a_lane_outcome("done", "s1")], OPEN,
        [("s2", "stopped"), ("s1", "done")], id="two_started_stories_in_the_order_of_the_run",
    ),
])
def test_left_started_closes_each_started_story_row_of_the_board(rows, outcomes, stories, expected):
    run = a_run(rows)
    before = run.model_copy(deep=True)

    assert (left_started(run, outcomes, stories), run) == (expected, before)
