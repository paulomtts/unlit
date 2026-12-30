from datetime import UTC, datetime, timedelta

import pytest

from tests.modules.runs.builders import a_card, a_phase_run, a_plan_id, a_run, a_story_run, a_subtask_run
from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.built_tree import built_tree
from unlit.modules.runs.application.logic.recorded_work import has_begun, last_kept, recorded_work, without_kept
from unlit.modules.runs.domain.bases import BASES_STORY_ID
from unlit.modules.runs.domain.census import RecordedWork
from unlit.modules.runs.domain.integration import CHECK_CARD_ID, INTEGRATE_STORY_ID
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.published import CardNode

NOW = datetime(2026, 12, 27, 9, 0, tzinfo=UTC)


def on(n: int) -> str:
    return f"m1/task-{short_id(a_plan_id(n))}"


def a_row(n: int, status: str = "done", base: str = "main") -> SubtaskRun:
    return a_subtask_run(a_plan_id(n), status).model_copy(update={"base_branch": base, "branch": on(n)})


def built_again(n: int, base: str) -> SubtaskRun:
    return a_row(n, "pending", base).model_copy(update={"phases": [a_phase_run("explore")]})


def built_at(n: int, minute: int, base: str) -> SubtaskRun:
    phase = a_phase_run("mark_done").model_copy(update={"started_at": NOW + timedelta(minutes=minute)})
    return a_row(n, base=base).model_copy(update={"phases": [phase]})


def rows(story: int, *subtasks: SubtaskRun) -> StoryRun:
    return a_story_run(a_plan_id(story), list(subtasks))


def a_tree(*stories: tuple[int, dict[int, str]]) -> CardNode:
    return a_card("m", "in_progress", [
        a_card(a_plan_id(story), "in_progress", [a_card(a_plan_id(n), status) for n, status in cards.items()])
        for story, cards in stories
    ])


def ids(*numbers: int) -> frozenset[str]:
    return frozenset(a_plan_id(n) for n in numbers)


def branches(*numbers: int) -> dict[str, str]:
    return {a_plan_id(n): on(n) for n in numbers}


@pytest.mark.parametrize("stories, tree, expected", [
    pytest.param(
        [rows(1, a_row(11), a_row(12, "started", on(11)), a_row(13, "failed", on(12)), a_row(14, "pending", on(13)))],
        a_tree((1, {11: "done", 12: "in_progress", 13: "todo", 14: "todo"})),
        RecordedWork(branches=branches(11), begun=branches(12, 13), kept=ids(11), stories=ids(1)),
        id="done_rows_are_built_and_the_other_worked_ones_begun",
    ),
    pytest.param(
        [rows(1, a_row(11), built_again(12, on(11)))],
        a_tree((1, {11: "done", 12: "todo"})),
        RecordedWork(branches=branches(11), begun=branches(12), kept=ids(11), stories=ids(1)),
        id="a_built_card_planned_again_is_begun_while_its_row_is_pending",
    ),
    pytest.param(
        [rows(1, a_row(11)), a_story_run(INTEGRATE_STORY_ID, [a_row(1), a_subtask_run(CHECK_CARD_ID, "done")])],
        a_tree((1, {11: "done"})),
        RecordedWork(branches=branches(11), begun={}, kept=ids(11), stories=ids(1)),
        id="the_integrate_story_is_left_out",
    ),
    pytest.param(
        [],
        a_tree((1, {11: "todo"})),
        RecordedWork(branches={}, begun={}, kept=frozenset(), stories=frozenset()),
        id="a_run_with_no_rows",
    ),
    pytest.param(
        [rows(1, a_row(11)), rows(2, a_row(21, "pending")), rows(3)],
        a_tree((1, {11: "done"}), (2, {21: "todo"}), (3, {})),
        RecordedWork(branches=branches(11), begun={}, kept=ids(11), stories=ids(1, 2, 3)),
        id="a_story_with_no_done_row_is_in_stories",
    ),
])
def test_recorded_work_reads_what_the_run_built(stories, tree, expected):
    result = recorded_work(a_run(stories), tree)

    assert result == expected
    assert type(result.kept) is frozenset
    assert type(result.stories) is frozenset


@pytest.mark.parametrize("story_rows, cards, kept", [
    pytest.param(
        [a_row(11), a_row(12, base=on(11)), a_row(13, "pending", on(12))],
        {11: "done", 12: "canceled", 13: "todo"}, ids(11, 12),
        id="the_last_built_card_canceled",
    ),
    pytest.param(
        [a_row(11), a_row(12, base=on(11)), a_row(13, base=on(12)), a_row(14, "pending", on(13))],
        {11: "done", 12: "canceled", 13: "archived", 14: "todo"}, ids(11, 12, 13),
        id="two_canceled_in_a_row_with_nothing_built_around_them",
    ),
    pytest.param(
        [a_row(11), a_row(12, "started", on(11))],
        {11: "canceled", 12: "in_progress"}, ids(11),
        id="a_canceled_card_under_a_started_one",
    ),
    pytest.param(
        [a_row(11), a_row(12, base=on(11)), a_row(13, base=on(11))],
        {11: "done", 12: "Canceled", 13: "done"}, ids(11, 13),
        id="a_card_built_around_one",
    ),
    pytest.param(
        [a_row(11), a_row(12, base=on(11)), a_row(13, base=on(12)), a_row(14, base=on(11))],
        {11: "done", 12: "canceled", 13: "canceled", 14: "done"}, ids(11, 14),
        id="a_card_built_around_two_in_a_row",
    ),
    *[
        pytest.param(
            [a_row(11), a_row(12, base=on(11)), a_row(13, status, on(11))],
            {11: "done", 12: "canceled", 13: "in_progress"}, ids(11),
            id=f"a_{status}_card_stacked_around_one",
        )
        for status in ("started", "stopped", "escalated")
    ],
    pytest.param(
        [a_row(11), a_row(12, base=on(11)), built_again(13, on(11))],
        {11: "done", 12: "canceled", 13: "todo"}, ids(11),
        id="a_built_card_planned_again_stacked_around_one",
    ),
    pytest.param(
        [a_row(11), a_row(12, base=on(11)), a_row(13, "pending", on(11))],
        {11: "done", 12: "canceled", 13: "todo"}, ids(11, 12),
        id="a_pending_row_is_no_evidence",
    ),
    pytest.param(
        [a_row(11), a_row(13, base=on(11)), a_row(12, base=on(11))],
        {11: "done", 12: "canceled", 13: "done"}, ids(11, 13),
        id="the_card_in_play_wins_whatever_the_row_order",
    ),
    pytest.param(
        [a_row(11), built_at(13, 9, on(11)), built_at(12, 5, on(11)), a_row(14, base=on(13))],
        {11: "done", 12: "canceled", 13: "canceled", 14: "canceled"}, ids(11, 13, 14),
        id="of_two_canceled_on_one_card_the_one_built_last_stays_with_what_stands_on_it",
    ),
    pytest.param(
        [a_row(11), a_row(12, base=on(11)), a_row(13, base=on(11))],
        {11: "done", 12: "canceled", 13: "canceled"}, ids(11, 12, 13),
        id="of_two_canceled_on_one_card_with_no_times_both_stay",
    ),
    pytest.param(
        [a_row(11), built_at(12, 5, on(11)), built_at(13, 9, on(11)).model_copy(update={"status": "started"})],
        {11: "done", 12: "canceled", 13: "canceled"}, ids(11, 12),
        id="a_canceled_card_that_was_only_started_is_no_evidence",
    ),
    pytest.param(
        [a_row(11), a_row(12, base="m1/task-another-story-000000ff")],
        {11: "canceled", 12: "done"}, ids(12),
        id="a_first_card_built_around_one_on_a_root_that_moved",
    ),
    pytest.param(
        [a_row(11), a_row(13, base=on(12))],
        {11: "done", 12: "done", 13: "canceled"}, ids(11, 13),
        id="a_card_built_on_one_the_run_did_not_build",
    ),
    pytest.param(
        [a_row(11), a_row(12, base="m1/task-old-title-0000000b"), a_row(13, base=on(12))],
        {11: "done", 12: "canceled", 13: "done"}, ids(11, 12, 13),
        id="a_base_recorded_under_an_older_title",
    ),
    pytest.param(
        [a_row(11, base=on(12)), a_row(12, base=on(11))],
        {11: "canceled", 12: "canceled"}, ids(11, 12),
        id="rows_that_name_each_other",
    ),
])
def test_the_canceled_cards_that_stay_links(story_rows, cards, kept):
    assert recorded_work(a_run([rows(1, *story_rows)]), a_tree((1, cards))).kept == kept


def test_a_card_of_another_story_on_the_same_base_drops_nothing():
    run = a_run([rows(1, a_row(11)), rows(2, a_row(21))])

    assert recorded_work(run, a_tree((1, {11: "canceled"}), (2, {21: "done"}))).kept == ids(11, 21)


def test_the_rows_of_the_merged_bases_keep_nothing():
    run = a_run([a_story_run(BASES_STORY_ID, [a_subtask_run(f"base-{a_plan_id(1)}", "done")]), rows(1, a_row(11))])

    assert recorded_work(run, a_tree((1, {11: "done"}))).kept == ids(11)


@pytest.mark.parametrize("row, begun", [
    pytest.param(a_row(11, "pending"), False, id="a_pending_row_has_not"),
    pytest.param(built_again(11, "main"), True, id="a_pending_row_with_a_phase_has"),
    pytest.param(a_row(11, "stopped"), True, id="a_stopped_row_has"),
])
def test_has_begun(row, begun):
    assert has_begun(row) is begun


def test_recorded_work_changes_neither_the_run_nor_the_tree():
    run = a_run([rows(1, a_row(11), a_row(12)), a_story_run(INTEGRATE_STORY_ID, [a_row(1)])])
    tree = a_tree((1, {11: "canceled", 12: "done"}))
    before = run.model_copy(deep=True), tree.model_copy(deep=True)

    recorded_work(run, tree)

    assert (run, tree) == before


def phased(status: str, **minutes: int) -> SubtaskRun:
    """The row of card 11 of `status`, each phase of `minutes` started that many minutes after `NOW`."""
    phases = [
        a_phase_run(name).model_copy(update={"started_at": NOW + timedelta(minutes=at)}) for name, at in minutes.items()
    ]
    return a_row(11, status).model_copy(update={"phases": phases})


def written(status: str, at: str | None) -> CardNode:
    tree = a_tree((1, {11: status}))
    tree.children[0].children[0].written_at = at
    return tree


@pytest.mark.parametrize("row, tree, unmarked", [
    pytest.param(phased("done", explore=1, mark_done=9), written("todo", NOW.isoformat()), True,
                 id="not_written_since_before_the_run_marked_it"),
    pytest.param(phased("done", explore=1, mark_done=9), written("blocked", NOW.isoformat()), True,
                 id="shown_blocked_by_another_card"),
    pytest.param(phased("done", explore=1, mark_done=9), written("todo", (NOW + timedelta(minutes=10)).isoformat()), False,
                 id="written_after_the_run_marked_it"),
    pytest.param(phased("done", explore=1, mark_done=9), written("todo", (NOW + timedelta(minutes=9)).isoformat()), False,
                 id="written_at_the_very_time"),
    pytest.param(phased("done", explore=1, mark_done=9), written("canceled", NOW.isoformat()), False, id="canceled"),
    pytest.param(phased("started", explore=1, mark_done=9), written("todo", NOW.isoformat()), False, id="not_built"),
    pytest.param(phased("done"), written("todo", NOW.isoformat()), False, id="no_phase_recorded"),
    pytest.param(phased("done", mark_done=9), written("todo", None), False, id="no_write_time"),
    pytest.param(phased("done", mark_done=9), written("todo", "last week"), False, id="a_write_time_that_is_no_time"),
    pytest.param(phased("done", mark_done=9), written("todo", "2026-12-27T09:00:00"), False, id="a_write_time_with_no_zone"),
])
def test_a_built_card_whose_marks_never_reached_the_board_is_unmarked(row, tree, unmarked):
    assert recorded_work(a_run([rows(1, row)]), tree).unmarked == (ids(11) if unmarked else frozenset())


@pytest.mark.parametrize("row, completed", [
    pytest.param(phased("started", explore=1, verify=8, mark_done=9), True, id="its_last_phase_had_started"),
    pytest.param(phased("started", explore=1, verify=8), False, id="its_last_phase_had_not"),
    pytest.param(phased("started", explore=12, mark_done=9), False, id="it_was_being_built_again"),
    pytest.param(phased("started"), False, id="no_phase_recorded"),
    pytest.param(phased("done", explore=1, mark_done=9), False, id="a_built_card_is_not_begun"),
])
def test_a_begun_card_whose_work_the_run_had_finished_is_completed(row, completed):
    assert recorded_work(a_run([rows(1, row)]), written("done", None)).completed == (ids(11) if completed else frozenset())


def test_a_canceled_built_card_that_left_its_story_is_not_kept():
    run = a_run([rows(1, a_row(11)), rows(2, a_row(21))])

    assert recorded_work(run, a_tree((1, {}), (2, {21: "done", 11: "canceled"}))).kept == ids(21)


@pytest.mark.parametrize("statuses, lost, last", [
    pytest.param(("done", "canceled", "Archived"), (), (13,), id="the last of two out of play"),
    pytest.param(("done", "canceled", "archived"), (13,), (12,), id="the one before it once that one is out"),
    pytest.param(("done", "canceled", "todo"), (), (), id="a card in play after it"),
    pytest.param(("done", "done", "done"), (), (), id="every card in play"),
])
def test_last_kept_names_the_out_of_play_cards_nothing_in_play_stands_after(statuses, lost, last):
    story = a_card(a_plan_id(1), "in_progress", [
        a_card(a_plan_id(n), status).model_copy(update={"blocked_by": [a_plan_id(n - 1)]})
        for n, status in zip((11, 12, 13), statuses)
    ])
    root = a_card("m", "in_progress", [story])
    recorded = without_kept(
        RecordedWork(branches=branches(11, 12, 13), kept=ids(11, 12, 13), stories=ids(1)), ids(*lost),
    )

    assert last_kept(built_tree(root, recorded), root, recorded) == branches(*last)
