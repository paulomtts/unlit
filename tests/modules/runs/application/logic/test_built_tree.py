from copy import deepcopy
from dataclasses import replace

import pytest

from tests.modules.runs.builders import a_card, a_story_plan
from unlit.modules.runs.application.logic.built_tree import built_tree, missed_marks, planned_branches, reopened_stories
from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.domain.census import Census, RecordedWork
from unlit.modules.runs.domain.published import CardNode


def a_tree(*stories: CardNode, status: str = "in_progress") -> CardNode:
    return a_card("m", status, list(stories))


def a_recorded(branches: tuple[str, ...] = (), kept: tuple[str, ...] = (), stories: tuple[str, ...] = ()) -> RecordedWork:
    return RecordedWork(
        branches={card_id: f"m1/task-{card_id}" for card_id in branches}, kept=frozenset(kept), stories=frozenset(stories),
    )


def statuses(root: CardNode) -> dict[str, str]:
    found: dict[str, str] = {}
    for story in root.children:
        found[story.id] = story.status
        found.update({subtask.id: subtask.status for subtask in story.children})
    return found


@pytest.mark.parametrize("root, recorded, expected", [
    pytest.param(
        a_tree(a_card("s1", "in_progress", [a_card("t1", "canceled")])),
        a_recorded(branches=("t1",), kept=("t1",)),
        {"s1": "in_progress", "t1": "done"},
        id="a_kept_card_canceled_since_reads_done",
    ),
    pytest.param(
        a_tree(a_card("s1", "in_progress", [a_card("t1", "Archived")])),
        a_recorded(branches=("t1",), kept=("t1",)),
        {"s1": "in_progress", "t1": "done"},
        id="archived_too",
    ),
    pytest.param(
        a_tree(a_card("s1", "in_progress", [a_card("t1", "todo")])),
        a_recorded(branches=("t1",), kept=("t1",)),
        {"s1": "in_progress", "t1": "todo"},
        id="a_built_card_set_back_to_todo_stays_todo",
    ),
    pytest.param(
        a_tree(a_card("s1", "in_progress", [a_card("t1", "in_progress")])),
        a_recorded(branches=("t1",)),
        {"s1": "in_progress", "t1": "done"},
        id="a_built_card_whose_done_mark_was_missed_reads_done",
    ),
    pytest.param(
        a_tree(a_card("s1", "in_progress", [a_card("t1", "in_progress")])),
        a_recorded(),
        {"s1": "in_progress", "t1": "in_progress"},
        id="a_card_in_progress_with_no_done_row_stays_so",
    ),
    pytest.param(
        a_tree(a_card("s1", "in_progress", [a_card("t1", "canceled")])),
        a_recorded(branches=("t1",)),
        {"s1": "in_progress", "t1": "canceled"},
        id="a_canceled_card_that_is_not_kept_stays_out",
    ),
    pytest.param(
        a_tree(a_card("s1", "done", [a_card("t1", "done"), a_card("t2", "todo")])),
        a_recorded(branches=("t1",), kept=("t1",), stories=("s1",)),
        {"s1": "in_progress", "t1": "done", "t2": "todo"},
        id="a_done_story_with_a_new_card_reads_in_progress",
    ),
    pytest.param(
        a_tree(a_card("s1", "done", [a_card("t1", "todo")])),
        a_recorded(),
        {"s1": "in_progress", "t1": "todo"},
        id="whatever_closed_it",
    ),
    pytest.param(
        a_tree(a_card("s1", "merged", [a_card("t1", "todo")])),
        a_recorded(),
        {"s1": "merged", "t1": "todo"},
        id="a_merged_story_stays_merged",
    ),
    pytest.param(
        a_tree(a_card("s1", "done", [a_card("t1", "done"), a_card("t2", "canceled")])),
        a_recorded(),
        {"s1": "done", "t1": "done", "t2": "canceled"},
        id="a_done_story_with_only_canceled_cards_open_stays_done",
    ),
    pytest.param(
        a_tree(a_card("s1", "Done", [a_card("t1", "todo"), a_card("t2", "IN_PROGRESS")])),
        a_recorded(branches=("t2",)),
        {"s1": "in_progress", "t1": "todo", "t2": "done"},
        id="a_done_story_in_mixed_case_reads_in_progress",
    ),
    pytest.param(
        a_tree(a_card("s1", "done", [a_card("t1", "done"), a_card("t2", "blocked")])),
        a_recorded(),
        {"s1": "in_progress", "t1": "done", "t2": "blocked"},
        id="a_done_story_with_a_blocked_card_reads_in_progress",
    ),
    pytest.param(
        a_tree(a_card("s1", "in_progress", [a_card("t1", "done")])),
        a_recorded(branches=("t1",), kept=("t1",)),
        {"s1": "in_progress", "t1": "done"},
        id="a_kept_card_already_done_stays_done",
    ),
    pytest.param(
        a_tree(a_card("s1", "canceled", [a_card("t1", "done")]), a_card("s2", "in_progress", [a_card("t2", "todo")]),
               status="archived"),
        a_recorded(branches=("m", "s1", "s2"), kept=("m", "s1"), stories=("s1", "s2")),
        {"s1": "canceled", "t1": "done", "s2": "in_progress", "t2": "todo"},
        id="a_story_or_root_id_in_recorded_changes_nothing",
    ),
    pytest.param(
        a_tree(a_card("s1", "done")),
        a_recorded(branches=("x",), kept=("x",)),
        {"s1": "done"},
        id="a_story_with_no_subtasks_keeps_its_status",
    ),
])
def test_built_tree_sets_the_statuses_a_run_plans_from(root, recorded, expected):
    result = built_tree(root, recorded)

    assert statuses(result) == expected
    assert list(statuses(result)) == list(statuses(root))
    assert result.status == root.status


def test_the_given_tree_is_not_changed():
    s1 = a_card("s1", "in_progress", [a_card("t1", "canceled", [a_card("g1")]), a_card("t2", "in_progress")])
    s2 = a_card("s2", "done", [a_card("t3", "done"), a_card("t4", "todo")]).model_copy(update={"blocked_by": ["s1"]})
    root = a_tree(s1, s2).model_copy(update={"blocked_by": ["m0"]})
    recorded = a_recorded(branches=("t1", "t2", "t3"), kept=("t1", "t3"), stories=("s1", "s2"))
    before = root.model_copy(deep=True)
    recorded_before = deepcopy(recorded)

    result = built_tree(root, recorded)

    assert statuses(result) == {"s1": "in_progress", "t1": "done", "t2": "done", "s2": "in_progress", "t3": "done",
                                "t4": "todo"}
    assert result.children[0].children[0].children == root.children[0].children[0].children
    assert result.children[1].blocked_by == ["s1"]
    assert root == before
    assert recorded == recorded_before

    result.status = "done"
    result.blocked_by.append("m9")
    result.children[0].status = "merged"
    result.children[0].children[0].children[0].status = "done"
    result.children[0].children[0].children.append(a_card("g2"))
    result.children[1].blocked_by.append("s9")
    result.children[1].children.append(a_card("t5"))
    result.children.append(a_card("s3"))

    assert root == before


@pytest.mark.parametrize("root, recorded, expected", [
    pytest.param(
        a_tree(a_card("s1", "todo", [a_card("t1", "todo")]), a_card("s2", "in_progress", [a_card("t2", "in_progress")]),
               a_card("s3", "done", [a_card("t3", "done"), a_card("t4", "merged"), a_card("t5", "canceled")])),
        a_recorded(),
        [],
        id="none",
    ),
    pytest.param(
        a_tree(a_card("s1", "done", [a_card("t1", "done"), a_card("t2", "todo")]).model_copy(update={"blocked_by": ["s3"]}),
               a_card("s2", "done", [a_card("t3", "done")]),
               a_card("s3", "done", [a_card("t4", "todo")])),
        a_recorded(),
        ["s1", "s3"],
        id="two_in_board_order",
    ),
    pytest.param(
        a_tree(a_card("s1", "done", [a_card("t1", "done"), a_card("t2", "in_progress")])),
        a_recorded(branches=("t1", "t2"), kept=("t1",), stories=("s1",)),
        [],
        id="a_done_story_whose_one_card_missed_its_mark_is_not_opened",
    ),
    pytest.param(
        a_tree(a_card("s1", "DONE", [a_card("t1", "todo")])),
        a_recorded(),
        ["s1"],
        id="a_done_story_in_mixed_case_is_answered",
    ),
    pytest.param(
        a_tree(a_card("s1", "merged", [a_card("t1", "todo")])),
        a_recorded(),
        [],
        id="a_merged_story_is_not_answered",
    ),
])
def test_reopened_stories_names_the_done_stories_a_run_opens(root, recorded, expected):
    plan = flatten_milestone(built_tree(root, recorded), recorded.branches)
    root_before = root.model_copy(deep=True)
    plan_before = deepcopy(plan)

    result = reopened_stories(root, plan)

    assert result == expected
    assert root == root_before
    assert plan == plan_before


def test_a_done_story_missing_from_the_plan_is_not_answered():
    root = a_tree(a_card("s1", "done", [a_card("t1", "todo")]), a_card("s2", "done", [a_card("t2", "todo")]))
    plan = Census(milestone_title="card m", stories=[a_story_plan("s2", status="in_progress")])

    assert reopened_stories(root, plan) == ["s2"]


@pytest.mark.parametrize("root, recorded, expected", [
    pytest.param(
        a_tree(a_card("s1", "in_progress", [a_card("t1", "in_progress"), a_card("t2", "In_Progress"), a_card("t3", "done")]),
               a_card("s2", "todo", [a_card("t4", "todo")]),
               a_card("s3", "in_progress", [a_card("t5", "in_progress")])),
        a_recorded(branches=("t1", "t2", "t3", "t5")),
        [("s1", ["t1", "t2"]), ("s3", ["t5"])],
        id="every_built_card_shown_in_progress_by_story",
    ),
    pytest.param(
        a_tree(a_card("s1", "in_progress", [a_card("t1", "in_progress")])),
        a_recorded(),
        [],
        id="a_card_the_run_did_not_build_is_left",
    ),
    pytest.param(
        a_tree(a_card("s1", "in_progress", [a_card("t1", "canceled"), a_card("t2", "archived"), a_card("t3", "merged"),
                                            a_card("t4", "todo")])),
        a_recorded(branches=("t1", "t2", "t3", "t4"), kept=("t1", "t2", "t3", "t4")),
        [],
        id="a_status_a_person_set_is_left",
    ),
    pytest.param(
        a_tree(a_card("s1", "canceled", [a_card("t1", "in_progress")])),
        a_recorded(branches=("t1",)),
        [],
        id="a_canceled_story_is_left",
    ),
])
def test_missed_marks_names_the_built_cards_the_board_does_not_show_finished(root, recorded, expected):
    plan = flatten_milestone(built_tree(root, recorded), recorded.branches)

    assert missed_marks(root, plan) == expected


@pytest.mark.parametrize("status, planned", [
    pytest.param("in_progress", {"t1": "m1/task-t1", "t2": "m1/old-t2"}, id="an_open_begun_card_keeps_its_branch"),
    pytest.param("done", {"t1": "m1/task-t1"}, id="a_begun_card_finished_outside_the_run_does_not"),
])
def test_planned_branches(status, planned):
    root = a_tree(a_card("s1", "in_progress", [a_card("t1", "done"), a_card("t2", status)]))

    assert planned_branches(root, replace(a_recorded(branches=("t1",)), begun={"t2": "m1/old-t2"}), {}) == planned


def test_a_begun_card_the_run_had_finished_keeps_its_branch():
    root = a_tree(a_card("s1", "in_progress", [a_card("t2", "done")]))
    recorded = replace(a_recorded(), begun={"t2": "m1/old-t2"}, completed=frozenset({"t2"}))

    assert planned_branches(root, recorded, {}) == {"t2": "m1/old-t2"}


@pytest.mark.parametrize("status", ["todo", "blocked"])
def test_an_unmarked_card_reads_done_and_is_a_missed_mark(status):
    root = a_tree(a_card("s1", "todo", [a_card("t1", status), a_card("t2", status)]))
    recorded = replace(a_recorded(branches=("t1", "t2")), unmarked=frozenset({"t1"}))

    tree = built_tree(root, recorded)

    assert statuses(tree) == {"s1": "todo", "t1": "done", "t2": status}
    assert missed_marks(root, flatten_milestone(tree)) == [("s1", ["t1"])]


def test_a_card_finished_outside_the_run_stays_on_the_branch_an_earlier_plan_found_it_on():
    root = a_card("m", "in_progress", [a_card("s", "in_progress", [a_card("t1", "done"), a_card("t2", "done"), a_card("t3")])])
    known = {"t1": "m1/known-t1", "t2": "m1/known-t2", "t3": "m1/known-t3"}

    assert planned_branches(root, replace(a_recorded(branches=()), branches={"t1": "m1/built-t1"}), known) == {
        "t1": "m1/built-t1", "t2": "m1/known-t2",
    }
