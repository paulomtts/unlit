import copy

import pytest

from tests.modules.runs.builders import a_story_plan, a_subtask_plan
from unlit.modules.runs.application.logic.run_total import run_total


@pytest.mark.parametrize("stories, completed, expected", [
    pytest.param([], [], 0, id="nothing_given"),
    pytest.param(
        [a_story_plan("s1", subtasks=[a_subtask_plan("t1"), a_subtask_plan("t2")]),
         a_story_plan("s2", subtasks=[a_subtask_plan("u1")])],
        [], 3, id="the_plan_alone",
    ),
    pytest.param([a_story_plan("s1", subtasks=[a_subtask_plan("t1", "done")])], ["t1", "u1"], 2,
                 id="a_completed_card_of_a_story_that_left"),
    pytest.param(
        [a_story_plan("s1", subtasks=[a_subtask_plan("t1", "done"), a_subtask_plan("t2", "canceled")])],
        ["t1", "t2"], 2, id="a_kept_canceled_card_counts_once",
    ),
    pytest.param([], ["u1", "u1"], 1, id="a_duplicate_completed_id_counts_once"),
    pytest.param(
        [a_story_plan("s1", subtasks=[a_subtask_plan("t1")]), a_story_plan("s2", subtasks=[a_subtask_plan("t1")])],
        [], 1, id="an_id_under_two_stories_counts_once",
    ),
    pytest.param([a_story_plan("s1", status="canceled", subtasks=[a_subtask_plan("t1", "canceled")])], [], 1,
                 id="a_canceled_story_still_counts"),
    pytest.param([a_story_plan("s1", subtasks=[])], [], 0, id="a_story_with_no_subtask"),
])
def test_run_total_counts_each_planned_or_completed_subtask_once(stories, completed, expected):
    before = copy.deepcopy((stories, completed))

    assert (run_total(stories, completed), (stories, completed)) == (expected, before)


def test_run_total_reads_completed_once():
    stories = [a_story_plan("s1", subtasks=[a_subtask_plan("t1")])]

    assert run_total(stories, (card for card in ["t1", "u1", "u2"])) == 3
