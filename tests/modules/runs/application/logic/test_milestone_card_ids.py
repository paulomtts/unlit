from tests.modules.runs.builders import a_plan_id, a_plan_story, a_plan_subtask
from unlit.modules.runs.application.logic.milestone_card_ids import milestone_card_ids


def test_milestone_card_ids_cover_the_milestone_every_story_and_every_subtask():
    a = a_plan_story(1, [a_plan_subtask(11, "done"), a_plan_subtask(12)])
    closed = a_plan_story(2, [a_plan_subtask(21)], status="done")
    empty = a_plan_story(3, [])
    shared = a_plan_story(4, [a_plan_subtask(12)])

    ids = milestone_card_ids(a_plan_id(99), [a, closed, empty, shared])

    assert ids == [
        a_plan_id(99),
        a_plan_id(1),
        a_plan_id(11),
        a_plan_id(12),
        a_plan_id(2),
        a_plan_id(21),
        a_plan_id(3),
        a_plan_id(4),
    ]
