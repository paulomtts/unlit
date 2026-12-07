import pytest

from tests.modules.runs.builders import a_plan_id, a_plan_story, a_plan_subtask
from unlit.modules.runs.application.logic.already_done_entries import already_done_entries


@pytest.mark.parametrize("story", [
    pytest.param(a_plan_story(1, [a_plan_subtask(11)], status="done"), id="closed"),
    pytest.param(a_plan_story(1, [a_plan_subtask(11, "done"), a_plan_subtask(12, "Done")]), id="all-subtasks-done"),
    pytest.param(a_plan_story(1, []), id="no-subtasks"),
    pytest.param(a_plan_story(1, [a_plan_subtask(11, "canceled"), a_plan_subtask(12, "canceled")]),
                 id="all-subtasks-canceled"),
])
def test_a_finished_story_is_one_story_entry_and_its_subtasks_are_not_listed(story):
    assert already_done_entries([story]) == [{"kind": "story", "id": a_plan_id(1), "title": story.title}]


def test_a_done_subtask_of_a_pending_story_names_its_story():
    story = a_plan_story(1, [a_plan_subtask(11, "done"), a_plan_subtask(12)])

    assert already_done_entries([story]) == [
        {"kind": "subtask", "id": a_plan_id(11), "title": "subtask 11", "story": a_plan_id(1)},
    ]


@pytest.mark.parametrize("status", [
    pytest.param("canceled", id="canceled"),
    pytest.param("archived", id="archived"),
    pytest.param("Canceled", id="any-case"),
])
def test_an_out_of_play_story_is_not_listed(status):
    story = a_plan_story(1, [a_plan_subtask(11, "done"), a_plan_subtask(12, "done")], status=status)

    assert already_done_entries([story]) == []


def test_an_out_of_play_subtask_of_a_pending_story_is_not_listed():
    story = a_plan_story(1, [a_plan_subtask(11, "canceled"), a_plan_subtask(12, "archived"), a_plan_subtask(13)])

    assert already_done_entries([story]) == []


def test_entries_keep_census_order_and_their_key_order():
    pending = a_plan_story(1, [a_plan_subtask(11, "merged"), a_plan_subtask(12)])
    closed = a_plan_story(2, [a_plan_subtask(21)], status="merged")
    later = a_plan_story(3, [a_plan_subtask(31), a_plan_subtask(32, "done")])

    entries = already_done_entries(iter([pending, closed, later]))

    assert ([entry["id"] for entry in entries], [list(entry) for entry in entries]) == (
        [a_plan_id(11), a_plan_id(2), a_plan_id(32)],
        [["kind", "id", "title", "story"], ["kind", "id", "title"], ["kind", "id", "title", "story"]],
    )
