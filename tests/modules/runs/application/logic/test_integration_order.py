import pytest

from tests.modules.runs.builders import a_card_uuid, a_story_plan, a_subtask_plan
from unlit.modules.runs.application.logic.integration_order import integration_branch, merge_order
from unlit.modules.runs.application.logic.stack_geometry import story_tip
from unlit.modules.runs.domain.census import SubtaskPlan

A_ID = a_card_uuid("0000000a")
B_ID = a_card_uuid("0000000b")
C_ID = a_card_uuid("0000000c")


def a_task(hex8: str, status: str = "todo") -> SubtaskPlan:
    return a_subtask_plan(a_card_uuid(hex8), status, title=f"task {hex8}")


A = a_story_plan(A_ID, subtasks=[a_task("aaaa0001")])
B = a_story_plan(B_ID, subtasks=[a_task("bbbb0001")])
C = a_story_plan(C_ID, subtasks=[a_task("cccc0001")])
B_AFTER_A = a_story_plan(B_ID, [A_ID], subtasks=[a_task("bbbb0001")])
A_DONE = a_story_plan(A_ID, status="done", subtasks=[a_task("aaaa0001", "done"), a_task("aaaa0002", "done")])
A_EMPTY = a_story_plan(A_ID, subtasks=[])


@pytest.mark.parametrize("prefix, branch", [
    pytest.param("m3", "m3-integrate", id="m3"),
    pytest.param("m3/x", "m3/x-integrate", id="nested"),
])
def test_the_integration_branch_is_the_prefix_dash_integrate(prefix, branch):
    assert integration_branch(prefix) == branch


@pytest.mark.parametrize("given, census, expected", [
    pytest.param([B_AFTER_A, A], [B_AFTER_A, A], [A, B_AFTER_A], id="blocker-first"),
    pytest.param([A, B, C], [A, B, C], [A, B, C], id="census-order-within-a-level"),
    pytest.param([A_DONE, B], [A_DONE, B], [A_DONE, B], id="done-stories-included"),
    pytest.param([A_EMPTY, B], [A_EMPTY, B], [B], id="a-story-without-subtasks-is-left-out"),
    pytest.param(iter([A, B_AFTER_A]), [A, B_AFTER_A], [A, B_AFTER_A], id="one-shot-iterator"),
    pytest.param([], [], [], id="empty"),
])
def test_merge_order_pairs_each_story_with_subtasks_with_its_tip_in_integrate_order(given, census, expected):
    by_id = {story.id: story for story in census}
    assert merge_order(given, "m3", "main") == [(story, story_tip(story, by_id, "m3", "main")) for story in expected]
