from copy import deepcopy
from datetime import UTC, datetime

import pytest

from tests.modules.runs.builders import a_phase_run, a_plan_id, a_plan_story, a_plan_subtask, a_run, a_story_run, a_subtask_run
from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.foreign_cuts import foreign_cut_text, foreign_cuts
from unlit.modules.runs.application.logic.merged_base import resolver_card_id
from unlit.modules.runs.application.logic.stack_geometry import base_branch_name, subtask_branch
from unlit.modules.runs.domain.bases import BASES_STORY_ID
from unlit.modules.runs.domain.census import Census, ForeignCut, StoryPlan
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun


def on(n: int) -> str:
    return f"m1/task-{short_id(a_plan_id(n))}"


def a_row(n: int, base: str = "main", status: str = "done") -> SubtaskRun:
    return a_subtask_run(a_plan_id(n), status).model_copy(update={"base_branch": base, "branch": on(n)})


def rows(story: int, *subtasks: SubtaskRun) -> StoryRun:
    return a_story_run(a_plan_id(story), list(subtasks))


def story(n: int, *subtasks: tuple[int, str], blocked_by: tuple[int, ...] = ()) -> StoryPlan:
    return a_plan_story(n, [a_plan_subtask(m, status) for m, status in subtasks], "in_progress", [a_plan_id(k) for k in blocked_by])


def a_census(*stories: StoryPlan) -> Census:
    return Census(milestone_title="milestone 1", stories=list(stories))


def planned_again(n: int, base: str, **started: int) -> SubtaskRun:
    """The `pending` row of the card `n`, with a phase for each name of `started`, begun in that minute."""
    phases = [
        a_phase_run(name).model_copy(update={"started_at": datetime(2026, 10, 6, 12, minute, tzinfo=UTC)})
        for name, minute in started.items()
    ]
    return a_row(n, base, "pending").model_copy(update={"phases": phases})


def taken_up(n: int, base: str, status: str) -> SubtaskRun:
    """The row of the card `n` in `status`, its last phase `mark_done`."""
    return planned_again(n, base, explore=1, mark_done=2).model_copy(update={"status": status})


def planned(n: int) -> str:
    return subtask_branch("m1", a_plan_subtask(n))


def merged(n: int) -> str:
    return base_branch_name("m1", story(n))


def cut(n: int, recorded: str, plan_base: str) -> ForeignCut:
    return ForeignCut(a_plan_id(n), on(n), recorded, plan_base)


def resolver(n: int, base: str) -> StoryRun:
    row = SubtaskRun(card_id=resolver_card_id(a_plan_id(n)), branch=merged(n), base_branch=base, status="done")
    return a_story_run(BASES_STORY_ID, [row])


def board_a(twelve: SubtaskRun | None = None) -> list[StoryRun]:
    return [rows(1, a_row(11), a_row(12, on(11)) if twelve is None else twelve)]


A_12 = a_census(story(1, (12, "todo")))


@pytest.mark.parametrize("census, stories, elsewhere, expected", [
    pytest.param(A_12, board_a(), (), [cut(12, on(11), "main")], id="first-card-after-a-deleted-built-card"),
    pytest.param(a_census(story(1, (11, "done")), story(2, (21, "todo"))), [rows(1, a_row(11)), rows(2, a_row(21, on(11)))], (),
                 [cut(21, on(11), "main")], id="first-card-of-a-story-unblocked-since"),
    pytest.param(a_census(story(1, (11, "done"), (13, "todo"))), [rows(1, a_row(11), a_row(12, on(11)), a_row(13, on(12)))], (),
                 [cut(13, on(12), planned(11))], id="later-card-after-a-deleted-built-card"),
    pytest.param(a_census(story(1, (11, "done")), story(2, (21, "done"), blocked_by=(1,)), story(3, (31, "todo"), blocked_by=(2,))),
                 [rows(1, a_row(11)), rows(2, a_row(21)), rows(3, a_row(31, on(11)))], (),
                 [cut(31, on(11), planned(21))], id="the-card-now-before-it-was-built-elsewhere"),
    pytest.param(A_12, board_a(planned_again(12, on(11), explore=1, mark_done=2)), (), [cut(12, on(11), "main")],
                 id="a-built-card-taken-up-again-and-not-started"),
    pytest.param(A_12, board_a(planned_again(12, on(11), explore=1, implement=2)), (), [], id="a-card-in-hand-planned-again"),
    pytest.param(A_12, board_a(planned_again(12, on(11), explore=3, mark_done=2)), (), [], id="a-second-build-in-hand-planned-again"),
    pytest.param(a_census(story(1, (11, "done")), story(2, (21, "done")), story(3, (31, "todo"), blocked_by=(1,))),
                 [rows(1, a_row(11)), rows(2, a_row(21)), rows(3, a_row(31, merged(3)))], (),
                 [cut(31, merged(3), planned(11))], id="merged-base-given-up-for-one-blocker"),
    pytest.param(a_census(story(2, (21, "todo"), blocked_by=(1,))), [rows(1, a_row(11)), rows(2, a_row(21, on(11)))], (),
                 [cut(21, on(11), "main")], id="blocker-merged-into-the-base-and-archived"),
    pytest.param(a_census(story(1, (11, "done"), (12, "done"), (13, "todo")), story(2, (21, "todo"), blocked_by=(1,))),
                 [rows(1, a_row(11), a_row(12, on(11))), rows(2, a_row(21, on(12)))], (), [], id="blocker-story-gained-a-card"),
    pytest.param(a_census(story(1, (11, "done")), story(2, (21, "todo"), blocked_by=(1,))), [rows(1, a_row(11)), rows(2, a_row(21))],
                 (), [], id="new-edge-onto-a-story"),
    pytest.param(a_census(story(1, (11, "done")), story(2, (21, "done")), story(3, (31, "todo"), blocked_by=(1, 2))),
                 [rows(1, a_row(11)), rows(2, a_row(21)), rows(3, a_row(31, on(21))), resolver(3, on(11))], (), [],
                 id="second-blocker-gives-a-merged-base"),
    pytest.param(a_census(story(1, (11, "done")), story(2, (21, "done")), story(3, (31, "done"), (32, "todo"), blocked_by=(1, 2))),
                 [rows(1, a_row(11)), rows(2, a_row(21)), rows(3, a_row(31, merged(3)), a_row(32, on(21))), resolver(3, on(11))], (),
                 [], id="a-merged-base-in-the-middle-of-the-walk"),
    pytest.param(a_census(story(1), story(2, (21, "done")), story(3, (31, "todo"), blocked_by=(1, 2))),
                 [rows(2, a_row(21)), rows(3, a_row(31, on(21)))], (), [], id="a-blocker-with-no-cards-under-a-merged-base"),
    pytest.param(a_census(story(1, (11, "done"), (12, "todo"))), [rows(1, a_row(11), a_row(12, planned(11)))], (), [], id="same-base"),
    pytest.param(a_census(story(1, (11, "done"), (12, "todo"))), [rows(1, a_row(11), a_row(12, on(11)))], (), [],
                 id="a-branch-under-an-older-title-is-the-same-card"),
    pytest.param(A_12, board_a(a_row(12, on(11), "started")), (), [], id="a-started-card"),
    pytest.param(A_12, board_a(a_row(12, on(11), "stopped")), (), [], id="a-stopped-card"),
    pytest.param(A_12, board_a(a_row(12, on(11), "escalated")), (), [], id="an-escalated-card"),
    pytest.param(A_12, board_a(taken_up(12, on(11), "started")), (), [], id="a-card-started-in-its-last-phase"),
    pytest.param(A_12, board_a(taken_up(12, on(11), "stopped")), (), [], id="a-card-stopped-in-its-last-phase"),
    pytest.param(A_12, board_a(taken_up(12, on(11), "escalated")), (), [], id="a-card-escalated-in-its-last-phase"),
    pytest.param(a_census(story(1, (12, "done"))), board_a(), (), [], id="finished-card"),
    pytest.param(A_12, board_a(a_row(12, on(11), "pending")), (), [], id="card-not-begun"),
    pytest.param(A_12, board_a(), (a_plan_id(12),), [], id="card-in-play-elsewhere"),
    pytest.param(A_12, [rows(1, a_row(11)), a_story_run(INTEGRATE_STORY_ID, [a_row(12, on(11))])], (), [], id="rows-of-integrate"),
    pytest.param(a_census(story(1, (11, "done"), (12, "done"), (13, "todo"))),
                 [rows(1, a_row(11, on(12)), a_row(12, on(11)), a_row(13, on(99)))], (),
                 [cut(13, on(99), planned(12))], id="rows-that-name-each-other"),
    pytest.param(a_census(story(1, (12, "todo")), story(2, (21, "todo"))), [*board_a(), rows(2, a_row(21, on(12)))], (),
                 [cut(12, on(11), "main"), cut(21, on(12), "main")], id="two-cuts-in-the-order-of-the-rows"),
])
def test_the_built_cards_a_plan_would_build_again_on_a_base_that_does_not_hold_their_branch_s(census, stories, elsewhere, expected):
    run = a_run(stories)
    before = deepcopy((census, run, elsewhere))

    result = foreign_cuts(census, run, elsewhere)

    assert (result, (census, run, elsewhere)) == (expected, before)


def test_the_text_names_the_card_its_branch_and_both_bases():
    text = foreign_cut_text(ForeignCut(a_plan_id(12), on(12), on(11), "main"))

    assert text == (
        "card 0000000c-0000-4000-8000-000000000000, which this run already built on branch m1/task-0000000c, is open again;"
        " its branch was cut from m1/task-0000000b and the board now puts it on main, which does not hold m1/task-0000000b;"
        " set it done again to keep its work and add a new card after it for the change, or put the cards and blockers"
        " before it back as they were"
    )
