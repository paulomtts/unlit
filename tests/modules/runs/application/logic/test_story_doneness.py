import pytest

from tests.modules.runs.builders import a_story_plan, a_subtask_plan
from unlit.modules.runs.application.logic.story_doneness import is_story_closed, is_subtask_done, remaining_subtasks
from unlit.modules.runs.application.logic.story_levels import compute_levels
from unlit.modules.runs.domain.census import StoryPlan, SubtaskPlan


@pytest.mark.parametrize("status, expected", [
    pytest.param("done", True, id="done is done"),
    pytest.param("DONE", True, id="upper-case done is done"),
    pytest.param("Done", True, id="mixed-case done is done"),
    pytest.param("todo", False, id="todo is not done"),
    pytest.param("in_progress", False, id="in progress is not done"),
])
def test_doneness_is_case_insensitive_for_subtasks_and_stories(status, expected):
    assert is_subtask_done(a_subtask_plan("s", status)) is expected
    assert is_story_closed(a_story_plan("a", status=status)) is expected


def test_doneness_treats_a_missing_status_as_not_done():
    assert is_subtask_done(SubtaskPlan(id="s", title="s", status=None)) is False
    story = StoryPlan(id="a", title="a", status=None, blocked_by=[], subtasks=[])
    assert is_story_closed(story) is False


def test_a_closed_story_has_no_remaining_subtasks_even_if_they_are_todo():
    story = a_story_plan("a", status="done", subtasks=[a_subtask_plan("a1"), a_subtask_plan("a2", "in_progress")])
    assert remaining_subtasks(story) == []


def test_an_open_story_keeps_its_not_done_subtasks_in_order():
    a1, a2 = a_subtask_plan("a1", "done"), a_subtask_plan("a2")
    a3, a4 = a_subtask_plan("a3", "DONE"), a_subtask_plan("a4", "in_progress")
    story = a_story_plan("a", subtasks=[a1, a2, a3, a4])
    assert remaining_subtasks(story) == [a2, a4]


@pytest.mark.parametrize("status", [
    pytest.param("done", id="done finishes a subtask and closes a story"),
    pytest.param("merged", id="merged finishes a subtask and closes a story"),
    pytest.param("MERGED", id="upper-case merged finishes a subtask and closes a story"),
    pytest.param("Done", id="mixed-case done finishes a subtask and closes a story"),
])
def test_finished_statuses_are_done_for_subtasks_and_stories(status):
    assert is_subtask_done(a_subtask_plan("s", status)) is True
    assert is_story_closed(a_story_plan("a", status=status)) is True
    assert remaining_subtasks(a_story_plan("a", status=status)) == []


@pytest.mark.parametrize("status", [
    pytest.param("canceled", id="a canceled subtask is not remaining work"),
    pytest.param("archived", id="an archived subtask is not remaining work"),
    pytest.param("CANCELED", id="an upper-case canceled subtask is not remaining work"),
    pytest.param("Archived", id="a mixed-case archived subtask is not remaining work"),
])
def test_out_of_play_subtasks_are_not_remaining_work(status):
    story = a_story_plan("a", subtasks=[a_subtask_plan("a1", status), a_subtask_plan("a2")])
    assert [s.id for s in remaining_subtasks(story)] == ["a2"]
    only = a_story_plan("b", subtasks=[a_subtask_plan("b1", status)])
    assert remaining_subtasks(only) == []
    assert compute_levels([only]) == []
