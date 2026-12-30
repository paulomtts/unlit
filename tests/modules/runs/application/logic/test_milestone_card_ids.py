from tests.modules.runs.builders import a_plan_id, a_plan_story, a_plan_subtask, a_run, a_story_run, a_subtask_run
from unlit.modules.runs.application.logic.milestone_card_ids import milestone_card_ids
from unlit.modules.runs.domain.bases import BASES_STORY_ID
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID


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


def a_plan():
    return [a_plan_story(1, [a_plan_subtask(11, "done"), a_plan_subtask(12)]), a_plan_story(2, [a_plan_subtask(21)])]


PLAN_S = [a_plan_id(99), a_plan_id(1), a_plan_id(11), a_plan_id(12), a_plan_id(2), a_plan_id(21)]


def test_without_a_recorded_run_the_list_is_the_plan_s():
    answers = (
        milestone_card_ids(a_plan_id(99), a_plan()),
        milestone_card_ids(a_plan_id(99), a_plan(), None),
        milestone_card_ids(a_plan_id(99), a_plan(), recorded=None),
    )

    assert answers == (PLAN_S, PLAN_S, PLAN_S)


def test_a_recorded_run_adds_the_cards_of_its_rows_after_the_plan_s():
    recorded = a_run([a_story_run(a_plan_id(3), [a_subtask_run(a_plan_id(31)), a_subtask_run(a_plan_id(32), "done")])])

    ids = milestone_card_ids(a_plan_id(99), a_plan(), recorded)

    assert ids == [*PLAN_S, a_plan_id(3), a_plan_id(31), a_plan_id(32)]


def test_a_card_of_the_plan_and_of_the_rows_is_listed_once_in_the_plan_s_place():
    recorded = a_run([
        a_story_run(a_plan_id(3), [a_subtask_run(a_plan_id(12)), a_subtask_run(a_plan_id(31))]),
        a_story_run(a_plan_id(1), [a_subtask_run(a_plan_id(11)), a_subtask_run(a_plan_id(3))]),
    ])

    ids = milestone_card_ids(a_plan_id(99), a_plan(), recorded)

    assert ids == [*PLAN_S, a_plan_id(3), a_plan_id(31)]


def test_the_rows_of_integrate_and_of_bases_add_nothing():
    recorded = a_run([
        a_story_run(INTEGRATE_STORY_ID, [a_subtask_run("check"), a_subtask_run(a_plan_id(41))]),
        a_story_run(BASES_STORY_ID, [a_subtask_run(a_plan_id(51))]),
        a_story_run(a_plan_id(3), [a_subtask_run(a_plan_id(31))]),
    ])

    ids = milestone_card_ids(a_plan_id(99), a_plan(), recorded)

    assert ids == [*PLAN_S, a_plan_id(3), a_plan_id(31)]
