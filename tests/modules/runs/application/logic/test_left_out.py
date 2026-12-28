from datetime import UTC, datetime

import pytest

from tests.modules.runs.builders import a_card, a_phase_run, a_run, a_story_run, a_subtask_run
from unlit.modules.runs.application.logic.left_out import finished_rows, left_out
from unlit.modules.runs.domain.bases import BASES_STORY_ID
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID, LeftOut

ROOT = a_card("m", "in_progress", [
    a_card("s1", "in_progress", [a_card("t1", "done"), a_card("t2", "canceled"), a_card("t3", "Archived")]),
    a_card("s2", "canceled", [a_card("t4", "done")]),
])


def test_the_finished_rows_are_those_of_the_cards_whose_branch_is_listed():
    closing = [a_phase_run("mark_done", "started").model_copy(update={"started_at": datetime(2026, 12, 27, 9, 0, tzinfo=UTC)})]
    run = a_run([
        a_story_run("s1", [a_subtask_run("t1", "done"), a_subtask_run("t2", "started"), a_subtask_run("t3", "done")]),
        a_story_run(BASES_STORY_ID, [a_subtask_run("base", "done")]),
        a_story_run(INTEGRATE_STORY_ID, [a_subtask_run("s1", "done")]),
        a_story_run("s2", [a_subtask_run("t4", "started").model_copy(update={"phases": closing})]),
    ])

    found = finished_rows(run, {f"m1/task-{card}" for card in ("t1", "t2", "t4", "base", "s1")})

    assert [(story.card_id, row.card_id) for story, row in found] == [("s1", "t1"), ("s2", "t4")]


@pytest.mark.parametrize("card, expected", [
    pytest.param("t1", LeftOut(missing=(
        "card t1 is finished and m1-integrate does not hold its branch m1/task-t1, because m1/task-t9, the tip of its story,"
        " does not; merge m1/task-t1 into m1/task-t9, or cancel card t1 to leave its work out, then `unlit resume r1`",
    )), id="a_card_in_play_is_missing"),
    pytest.param("t2", LeftOut(warnings=(
        "the work of card t2 is left out: it is canceled, and m1-integrate does not hold its branch m1/task-t2",
    )), id="a_canceled_card_is_a_warning"),
    pytest.param("t3", LeftOut(warnings=(
        "the work of card t3 is left out: it is archived, and m1-integrate does not hold its branch m1/task-t3",
    )), id="an_archived_card_is_a_warning"),
    pytest.param("t4", LeftOut(warnings=(
        "the work of card t4 is left out: its story s2 is canceled, and m1-integrate does not hold its branch m1/task-t4",
    )), id="a_card_of_a_canceled_story_is_a_warning"),
    pytest.param("t5", LeftOut(warnings=(
        "the work of card t5 is left out: it is no longer on the milestone, and m1-integrate does not hold its branch m1/task-t5",
    )), id="a_deleted_card_is_a_warning"),
])
def test_left_out_tells_what_the_branch_does_not_hold(card, expected):
    rows = [(a_story_run("s1", []), a_subtask_run(card, "done"))]

    assert left_out(rows, ROOT, {"s1": "m1/task-t9"}, "m1-integrate", "r1") == expected
