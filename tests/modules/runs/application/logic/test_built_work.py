from copy import deepcopy
from dataclasses import replace
from datetime import UTC, datetime

import pytest

from tests.modules.runs.builders import a_phase_run, a_plan_id, a_plan_story, a_plan_subtask, a_run, a_story_run, a_subtask_run
from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.built_work import built_again_problems, built_work_problems, rebuilt_under_others
from unlit.modules.runs.domain.census import Census, StoryPlan
from unlit.modules.runs.domain.integration import CHECK_CARD_ID, INTEGRATE_STORY_ID
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun


def on(n: int) -> str:
    return f"m1/task-{short_id(a_plan_id(n))}"


def a_row(n: int, base: str = "main", status: str = "done") -> SubtaskRun:
    return a_subtask_run(a_plan_id(n), status).model_copy(update={"base_branch": base, "branch": on(n)})


def rows(story: int, *subtasks: SubtaskRun) -> StoryRun:
    return a_story_run(a_plan_id(story), list(subtasks))


def story(n: int, *subtasks: tuple[int, str]) -> StoryPlan:
    return a_plan_story(n, [a_plan_subtask(m, status) for m, status in subtasks], "in_progress")


def a_census(*stories: StoryPlan) -> Census:
    return Census(milestone_title="milestone 1", stories=list(stories))


def moved_away(card: int, story: int, above: int) -> str:
    return (f"card {a_plan_id(card)}, which this run built under story {a_plan_id(story)}, is now under another milestone; "
            f"move it back, or cancel it: its work stays all the same, because card {a_plan_id(above)} stands on it")


def moved_story(card: int, story: int, other: int) -> str:
    return (f"card {a_plan_id(card)}, which this run built under story {a_plan_id(story)}, is now under story {a_plan_id(other)}; "
            "move it back, or cancel it to leave its work out")


def open_before(open_card: int, card: int) -> str:
    return (f"card {a_plan_id(open_card)} is open and stands before card {a_plan_id(card)}, which this run already built; "
            "set it done again, or move it after the built cards")


def moved_base(card: int, base: str, before: int) -> str:
    return (f"card {a_plan_id(card)} was built on {base} and the board now puts it after card {a_plan_id(before)}; "
            "put the cards before it back as they were")


def started_on(card: int, base: str, before: int, remedy: str) -> str:
    return (f"card {a_plan_id(card)}, which this run already started on branch {on(card)}, was cut from {base} and "
            f"the board now puts it after card {a_plan_id(before)}, on m1/task-subtask-{before}-{short_id(a_plan_id(before))}; "
            f"{remedy}cancel card {a_plan_id(card)} and add it again")


def stays(card: int, story: int, other: int, above: int) -> str:
    return moved_story(card, story, other).replace(
        "or cancel it to leave its work out",
        f"or cancel it: its work stays all the same, because card {a_plan_id(above)} stands on it",
    )


def side_by_side(card: int, before: int, out: int, stays: int) -> str:
    return (f"card {a_plan_id(card)} and card {a_plan_id(before)}, which the board now puts before it, were built side by side: "
            f"neither holds the other's work; cancel card {a_plan_id(out)}, which leaves its work out, and add it again after "
            f"card {a_plan_id(stays)}")


def move(card: int, after: int) -> str:
    return f"move card {a_plan_id(card)} after card {a_plan_id(after)}, or "


PUT_BACK = "put the cards before it back as they were, or "


def open_under(open_card: int, card: int) -> str:
    return (f"card {a_plan_id(open_card)} is open and stands before card {a_plan_id(card)}, which this run already started on "
            f"branch {on(card)}; set it done again to keep its work, or, to build it again, "
            f"cancel card {a_plan_id(card)} and add it again")


def stood_on(open_card: int, card: int, story: int, how: str, out: str) -> str:
    return (f"card {a_plan_id(open_card)} is open and card {a_plan_id(card)} of story {a_plan_id(story)}, which this run "
            f"already {how}, stands on it; set card {a_plan_id(open_card)} done again to keep its work, {out}")


def under_built(open_card: int, card: int, story: int) -> str:
    return stood_on(open_card, card, story, "built", f"and put what is to change in a new card after card {a_plan_id(card)}")


def under_started(open_card: int, card: int, story: int) -> str:
    return stood_on(open_card, card, story, f"started on branch {on(card)}",
                    f"or, to build it again, cancel card {a_plan_id(card)} and add it again")


def waiting(n: int, blockers: tuple[int, ...], *subtasks: tuple[int, str]) -> StoryPlan:
    return replace(story(n, *subtasks), blocked_by=[a_plan_id(each) for each in blockers])


def at(minute: int, row: SubtaskRun) -> SubtaskRun:
    started = datetime(2026, 1, 1, 0, minute, tzinfo=UTC)
    return row.model_copy(update={"phases": [a_phase_run("explore").model_copy(update={"started_at": started})]})


BASE_3 = f"m1/base-{short_id(a_plan_id(3))}"


def built_again(n: int, base: str) -> SubtaskRun:
    return a_row(n, base, "pending").model_copy(update={"phases": [a_phase_run("explore")]})


@pytest.mark.parametrize("census, stories, elsewhere, expected", [
    pytest.param(
        a_census(story(1, (11, "todo"), (12, "todo")), story(2, (21, "todo"))),
        [rows(1, a_row(11, "main", "started"), a_row(12, on(11), "pending")), rows(2)],
        (),
        [],
        id="nothing_built",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (12, "done"), (13, "todo"))),
        [rows(1, a_row(11), a_row(12, on(11)))],
        (),
        [],
        id="built_cards_in_place",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (14, "todo"), (12, "done"))),
        [rows(1, a_row(11), a_row(12, on(11)))],
        (),
        [open_before(14, 12)],
        id="an_open_card_put_before_a_built_one",
    ),
    pytest.param(
        a_census(story(1, (11, "todo"), (12, "done"))),
        [rows(1, a_row(11), a_row(12, on(11)))],
        (),
        [open_before(11, 12)],
        id="a_built_card_set_back_to_todo_before_a_built_one",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (12, "todo"))),
        [rows(1, a_row(11), a_row(12, on(11)))],
        (),
        [],
        id="a_built_card_set_back_to_todo_with_none_after_it",
    ),
    pytest.param(
        a_census(story(1, (12, "done"), (11, "done"))),
        [rows(1, a_row(11), a_row(12, on(11)))],
        (),
        [moved_base(11, "main", 12)],
        id="two_built_cards_swapped",
    ),
    pytest.param(
        a_census(story(1, (11, "done")), story(2, (21, "todo"), (12, "done"))),
        [rows(1, a_row(11), a_row(12, on(11)))],
        (),
        [moved_story(12, 1, 2)],
        id="a_built_card_moved_to_another_story",
    ),
    pytest.param(
        a_census(story(1, (11, "done"))),
        [rows(1, a_row(11), a_row(12, on(11)))],
        (a_plan_id(12),),
        [moved_story(12, 1, 0).replace(f"story {a_plan_id(0)}", "another milestone")],
        id="a_built_card_moved_to_another_milestone",
    ),
    pytest.param(
        a_census(story(1, (11, "done"))),
        [rows(1, a_row(11), a_row(12, on(11)))],
        (),
        [],
        id="a_built_card_that_left_the_board_is_not_judged",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (21, "todo"))),
        [rows(2, a_row(21))],
        (),
        [moved_story(21, 2, 1)],
        id="a_built_card_moved_out_of_a_story_that_left_the_plan",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (12, "done"))),
        [rows(1, a_row(11, on(29)))],
        (),
        [],
        id="the_first_card_may_change_its_base",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (12, "done"), (13, "done"))),
        [rows(1, a_row(11), a_row(12, on(11)), a_row(13, on(12)))],
        (),
        [],
        id="a_kept_canceled_card_keeps_the_next_ones_place",
    ),
    pytest.param(
        a_census(story(1, (10, "done"), (11, "done"))),
        [rows(1, a_row(11, f"m0/task-old-title-{short_id(a_plan_id(10))}"))],
        (),
        [],
        id="the_card_before_was_renamed_since",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (13, "done"), (14, "todo"))),
        [rows(1, a_row(11), a_row(12, on(11)), a_row(13, on(11)))],
        (),
        [],
        id="a_row_built_around_a_canceled_card",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (13, "todo"), (14, "todo"), (12, "done"))),
        [rows(1, a_row(11), a_row(12, on(11)))],
        (),
        [open_before(13, 12), open_before(14, 12)],
        id="two_open_cards_before_a_built_one",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (14, "todo"), (12, "done"), (13, "done"))),
        [rows(1, a_row(11), a_row(13, on(11)), a_row(12, on(11)))],
        (),
        [open_before(14, 12)],
        id="one_open_card_before_two_built_ones",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (14, "todo"), (12, "done")), story(2, (22, "done"), (21, "done"))),
        [rows(2, a_row(21), a_row(22, on(21))), rows(1, a_row(11), a_row(12, on(11)))],
        (),
        [moved_base(21, "main", 22), open_before(14, 12)],
        id="problems_follow_the_row_order",
    ),
    pytest.param(
        a_census(story(1, (11, "done")), StoryPlan(INTEGRATE_STORY_ID, "Integrate", "in_progress", [],
                                                    [a_plan_subtask(14, "todo"), a_plan_subtask(12, "done")])),
        [rows(1, a_row(11)),
         a_story_run(INTEGRATE_STORY_ID, [a_subtask_run(a_plan_id(1), "done"), a_subtask_run(CHECK_CARD_ID, "done"), a_row(12)])],
        (),
        [],
        id="the_integrate_story_is_not_judged",
    ),
    pytest.param(
        a_census(story(1, (11, "Done"), (12, "Merged"), (13, "done"))),
        [rows(1, a_row(11), a_row(12, on(11)), a_row(13, on(12)))],
        (a_plan_id(12),),
        [moved_away(12, 1, 13)],
        id="elsewhere_wins_over_the_plan",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (14, "todo"), (12, "done"), (13, "done"))),
        [rows(1, a_row(11), a_row(12, on(11)), a_row(13, on(12)))],
        (a_plan_id(12),),
        [moved_away(12, 1, 13), open_before(14, 13)],
        id="a_card_elsewhere_does_not_take_the_open_card",
    ),
    *[
        pytest.param(
            a_census(story(1, (11, "done"), (14, "todo"), (12, "in_progress"))),
            [rows(1, a_row(11), a_row(12, on(11), status))],
            (),
            [started_on(12, on(11), 14, move(14, 12))],
            id=f"an_open_card_put_before_a_{status}_one",
        )
        for status in ("started", "stopped", "escalated")
    ],
    pytest.param(
        a_census(story(1, (11, "done"), (14, "todo"), (12, "todo"))),
        [rows(1, a_row(11), built_again(12, on(11)))],
        (),
        [started_on(12, on(11), 14, move(14, 12))],
        id="an_open_card_put_before_a_built_one_planned_again",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (14, "todo"), (12, "todo"))),
        [rows(1, a_row(11), a_row(12, on(11), "pending"))],
        (),
        [],
        id="a_pending_card_moves_freely",
    ),
    pytest.param(
        a_census(story(1, (14, "todo"), (11, "in_progress"))),
        [rows(1, a_row(11, status="started"))],
        (),
        [started_on(11, "main", 14, move(14, 11))],
        id="an_open_card_put_before_a_started_first_one",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (14, "done"), (12, "in_progress"))),
        [rows(1, a_row(11), a_row(12, on(11), "stopped"))],
        (),
        [started_on(12, on(11), 14, PUT_BACK)],
        id="a_finished_card_put_before_a_started_one",
    ),
    pytest.param(
        a_census(story(1, (11, "done")), story(2, (21, "done"), (12, "in_progress"))),
        [rows(1, a_row(11), a_row(12, on(11), "stopped")), rows(2, a_row(21))],
        (),
        [started_on(12, on(11), 21, PUT_BACK)],
        id="a_started_card_moved_to_another_story",
    ),
    pytest.param(
        a_census(story(2, (21, "done"), (12, "in_progress"))),
        [rows(1, a_row(11), a_row(12, on(11), "stopped")), rows(2, a_row(21))],
        (),
        [started_on(12, on(11), 21, PUT_BACK)],
        id="a_started_card_moved_out_of_a_story_that_left_the_plan",
    ),
    pytest.param(
        a_census(story(1, (11, "todo"), (12, "in_progress"))),
        [rows(1, a_row(11), a_row(12, on(11), "stopped"))],
        (),
        [open_under(11, 12)],
        id="a_built_card_set_back_to_todo_before_a_started_one",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (13, "in_progress"), (12, "done"))),
        [rows(1, a_row(11), a_row(12, on(11)), a_row(13, on(29), "started"))],
        (),
        [open_before(13, 12)],
        id="a_started_card_put_before_a_built_one_is_named_once",
    ),
    pytest.param(
        a_census(story(1, (10, "done"), (11, "in_progress"), (12, "todo"))),
        [rows(1, a_row(11, f"m0/task-old-title-{short_id(a_plan_id(10))}", "escalated"))],
        (),
        [],
        id="the_card_before_a_started_one_was_renamed_since",
    ),
    pytest.param(
        a_census(story(1, (12, "in_progress"))),
        [rows(1, a_row(12, on(11), "started"))],
        (),
        [],
        id="a_started_card_that_is_now_the_first",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (14, "done"), (12, "done"))),
        [rows(1, a_row(11), a_row(12, on(11), "stopped"))],
        (),
        [],
        id="a_started_card_finished_outside_the_run",
    ),
    pytest.param(
        a_census(story(1, (11, "done"))),
        [rows(1, a_row(11), a_row(12, on(11), "started"))],
        (a_plan_id(12),),
        [],
        id="a_started_card_moved_to_another_milestone",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (14, "todo"), (12, "todo"))),
        [rows(1, a_row(11), a_row(12, on(11), "started"), a_row(14, on(11), "started"))],
        (),
        [started_on(12, on(11), 14, "")],
        id="two_started_cards_cut_from_one",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (14, "done"), (12, "todo"))),
        [rows(1, a_row(11), a_row(12, on(11), "started"), a_row(14, on(11)))],
        (),
        [started_on(12, on(11), 14, "")],
        id="a_started_card_cut_from_where_a_built_one_was",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (14, "done"), (12, "done"))),
        [rows(1, a_row(11), a_row(12, on(11)), a_row(14, on(11)))],
        (),
        [side_by_side(12, 14, 14, 12)],
        id="two_built_cards_cut_from_one",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (14, "done"), (15, "done"), (12, "done"))),
        [rows(1, a_row(11), a_row(12, on(11)), a_row(14, on(11)), a_row(15, on(14)))],
        (),
        [side_by_side(12, 15, 15, 12)],
        id="a_built_card_after_two_built_beside_it",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (14, "done"), (12, "done")), story(2, (21, "todo"))),
        [rows(1, a_row(11), a_row(12, on(11)), a_row(14, on(11))), rows(2, a_row(21, on(14), "started"))],
        (),
        [side_by_side(12, 14, 12, 14)],
        id="the_card_another_one_stands_on_stays",
    ),
    pytest.param(
        a_census(story(1, (13, "in_progress")), story(2, (11, "done"))),
        [rows(1, a_row(11), a_row(12, on(11)), a_row(13, on(12), "stopped"))],
        (),
        [stays(11, 1, 2, 13)],
        id="a_moved_built_card_another_one_stands_on",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (13, "done"), (14, "in_progress"))),
        [rows(1, a_row(11), a_row(12, on(11)), a_row(13, on(12)), a_row(14, on(13), "stopped"))],
        (),
        [],
        id="a_built_card_deleted_from_the_board_under_a_built_one",
    ),
    pytest.param(
        a_census(story(1, (13, "done"), (11, "done"), (12, "done"))),
        [rows(1, a_row(11, on(12)), a_row(12, on(11)), a_row(13))],
        (),
        [side_by_side(11, 13, 13, 11)],
        id="rows_that_name_each_other_end",
    ),
])
def test_built_work_problems_names_built_cards_the_plan_would_lose(census, stories, elsewhere, expected):
    run = a_run(stories)
    before = deepcopy((census, run, elsewhere))

    result = built_work_problems(census, run, elsewhere)

    assert result == expected
    assert (census, run, elsewhere) == before


@pytest.mark.parametrize("census, stories, expected", [
    pytest.param(
        a_census(story(1, (11, "todo")), waiting(2, (1,), (21, "done"), (22, "done"))),
        [rows(1, a_row(11)), rows(2, a_row(21, on(11)), a_row(22, on(21)))],
        [under_built(11, 21, 2)],
        id="an_open_card_under_a_built_one_of_another_story",
    ),
    pytest.param(
        a_census(story(1, (11, "todo")), waiting(2, (1,), (21, "in_progress"))),
        [rows(1, a_row(11)), rows(2, a_row(21, on(11), "stopped"))],
        [under_started(11, 21, 2)],
        id="an_open_card_under_a_started_one_of_another_story",
    ),
    pytest.param(
        a_census(story(1, (11, "todo"), (12, "done")), waiting(2, (1,), (21, "done"))),
        [rows(1, a_row(11), a_row(12, on(11))), rows(2, a_row(21, on(12)))],
        [],
        id="an_open_card_its_own_story_refuses",
    ),
    pytest.param(
        a_census(story(1, (11, "todo")), waiting(2, (1,), (22, "todo"))),
        [rows(1, a_row(11)), rows(2, a_row(21, on(11)))],
        [],
        id="the_built_card_of_the_other_story_left_the_plan",
    ),
    pytest.param(
        a_census(story(1, (11, "todo")), story(2, (21, "done"))),
        [rows(1, a_row(11)), rows(2, a_row(21, on(11)))],
        [],
        id="the_other_story_waits_for_it_no_more",
    ),
    pytest.param(
        a_census(story(1, (11, "todo")), story(2, (21, "done")), waiting(3, (1, 2), (31, "done")), waiting(4, (3,), (41, "done"))),
        [rows(1, a_row(11)), rows(2, a_row(21)), rows(3, a_row(31, BASE_3)), rows(4, a_row(41, on(31)))],
        [under_built(11, 31, 3)],
        id="an_open_card_in_a_merged_base",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (12, "todo")), story(2, (21, "done")), waiting(3, (1, 2), (31, "done"))),
        [rows(1, a_row(11), at(9, a_row(12, on(11)))), rows(2, a_row(21)), rows(3, at(5, a_row(31, BASE_3)))],
        [],
        id="a_card_built_after_the_merged_base",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (12, "todo")), story(2, (21, "done")), waiting(3, (1, 2), (31, "done"))),
        [rows(1, a_row(11)), rows(2, a_row(21)), rows(3, a_row(31, BASE_3))],
        [],
        id="a_new_card_after_the_merged_base",
    ),
])
def test_built_again_problems_names_a_built_card_opened_under_a_card_of_another_story(census, stories, expected):
    run = a_run(stories)
    before = deepcopy((census, run))

    assert (built_again_problems(census, run), (census, run)) == (expected, before)


def done_at(minute: int, row: SubtaskRun) -> SubtaskRun:
    [phase] = at(minute, row).phases
    return row.model_copy(update={"phases": [phase.model_copy(update={"name": "mark_done"})]})


@pytest.mark.parametrize("census, stories, card, above, over", [
    pytest.param(
        a_census(story(1, (11, "todo")), waiting(2, (1,), (21, "done"), (22, "todo")), waiting(3, (2,), (31, "in_progress"))),
        [rows(1, a_row(11)), rows(2, a_row(21, on(11)), a_row(22, on(21), "pending")), rows(3, a_row(31, on(21), "started"))],
        11, (21, 31), (2, 3), id="an_open_card_under_two_stories",
    ),
    pytest.param(
        a_census(story(1, (11, "in_progress")), story(2, (21, "done"))),
        [rows(1, done_at(1, a_row(11, status="started"))), rows(2, at(2, a_row(21, on(11))))],
        11, (21,), (2,), id="one_being_built_again_under_a_story_that_waits_no_more",
    ),
    pytest.param(
        a_census(story(1, (11, "done")), waiting(2, (1,), (21, "done"), (22, "done"))),
        [rows(1, done_at(9, a_row(11))), rows(2, at(5, a_row(21, on(11))), at(12, a_row(22, on(21))))],
        11, (21, 22), (2,), id="one_built_again_to_the_end",
    ),
    pytest.param(
        a_census(story(1, (11, "in_progress")), story(2, (21, "done")), waiting(3, (1, 2), (31, "done"))),
        [rows(1, done_at(1, a_row(11, status="started"))), rows(2, a_row(21)), rows(3, at(5, a_row(31, BASE_3)))],
        11, (31,), (3,), id="one_in_a_merged_base",
    ),
    pytest.param(
        a_census(story(1, (11, "done")), waiting(2, (1,), (21, "done"))),
        [rows(1, done_at(3, a_row(11))), rows(2, at(5, a_row(21, on(11))))],
        None, (), (), id="one_built_once",
    ),
    pytest.param(
        a_census(story(1, (11, "todo")), waiting(2, (1,), (22, "todo"))),
        [rows(1, a_row(11)), rows(2, a_row(21, on(11)))],
        None, (), (), id="the_other_card_left_the_plan",
    ),
    pytest.param(
        a_census(story(1, (11, "in_progress")), waiting(2, (1,), (21, "todo"))),
        [rows(1, a_row(11, status="started")), rows(2, a_row(21, on(11), "pending"))],
        None, (), (), id="a_first_build",
    ),
])
def test_rebuilt_under_others_names_every_card_on_the_earlier_build(census, stories, card, above, over):
    run = a_run(stories)
    before = deepcopy((census, run))

    texts = rebuilt_under_others(census, run)

    assert texts == ({} if card is None else {a_plan_id(card): (
        f"card {a_plan_id(card)} is built again while {', '.join(f'card {a_plan_id(each)}' for each in above)}"
        f" {'stands' if len(above) == 1 else 'stand'} on its earlier build, so the joined result holds both builds;"
        " to have that work stand on the new build alone, pause the"
        f" run, cancel {', '.join(f'story {a_plan_id(each)}' for each in over)}, add their cards again as new stories blocked"
        f" by story {a_plan_id(1)}, then `unlit resume {run.id}`"
    )})
    assert (census, run) == before
