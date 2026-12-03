from tests.modules.runs.builders import a_plan_id, a_plan_story, a_plan_subtask
from unlit.modules.runs.application.logic.stale_story_anchors import stale_story_anchors


def test_only_a_stale_story_is_anchored_and_on_its_last_done_subtask():
    stale = a_plan_story(1, [a_plan_subtask(11, "done"), a_plan_subtask(12, "done")], status="in_progress")
    closed = a_plan_story(2, [a_plan_subtask(21, "done")], status="done")
    pending = a_plan_story(3, [a_plan_subtask(31, "done"), a_plan_subtask(32)])
    empty = a_plan_story(4, [])

    [(story, anchor)] = stale_story_anchors([stale, closed, pending, empty])

    assert (story is stale, anchor is stale.subtasks[1], anchor.id) == (True, True, a_plan_id(12))


def test_a_stale_story_whose_subtasks_are_all_out_of_play_has_no_anchor():
    out_of_play = a_plan_story(5, [a_plan_subtask(51, "canceled"), a_plan_subtask(52, "archived")], status="in_progress")

    assert stale_story_anchors([out_of_play]) == []


def test_an_out_of_play_last_subtask_leaves_the_anchor_on_the_last_done_one():
    story = a_plan_story(6, [a_plan_subtask(61, "done"), a_plan_subtask(62, "canceled")], status="in_progress")

    assert stale_story_anchors([story]) == [(story, story.subtasks[0])]
