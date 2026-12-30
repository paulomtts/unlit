from collections.abc import Collection

import pytest

from tests.modules.runs.builders import a_card, a_story_plan, a_subtask_plan
from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.application.logic.pending_work import (
    PendingWork,
    drifted,
    misplaced,
    pending_work,
    plan_changes,
    vanished,
)
from unlit.modules.runs.domain.census import Census, StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.published import CardNode


def a_board(*stories: CardNode) -> Census:
    return flatten_milestone(a_card("m", "in_progress", list(stories)))


def the_base(t2: str = "todo", s2: str = "todo", t3: str = "todo") -> Census:
    return a_board(
        a_card("s1", "in_progress", [a_card("t1", "done"), a_card("t2", t2)]),
        a_card("s2", s2, [a_card("t3", t3)]),
    )


def a_direct_board(s2_blocked_by: list[str], s2_subtasks: list[str]) -> Census:
    return Census(
        milestone_title="m",
        stories=[
            a_story_plan("s1", status="in_progress", subtasks=[a_subtask_plan("t1", "done"), a_subtask_plan("t2")]),
            a_story_plan("s2", s2_blocked_by, subtasks=[a_subtask_plan(card_id) for card_id in s2_subtasks]),
        ],
    )


def the_base_retitled() -> Census:
    t2 = a_card("t2", "todo").model_copy(update={"title": "renamed t2", "description": "new text"})
    s1 = a_card("s1", "in_progress", [a_card("t1", "done"), t2]).model_copy(
        update={"title": "renamed s1", "description": "new text"},
    )
    root = a_card("m", "in_progress", [s1, a_card("s2", "todo", [a_card("t3")])]).model_copy(
        update={"title": "renamed milestone", "description": "new text"},
    )
    return flatten_milestone(root)


DRIFT_ROWS = [
    pytest.param(the_base(), the_base(), {"t1"}, False, id="the_same_board"),
    pytest.param(
        the_base(),
        a_board(
            a_card("s1", "in_progress", [a_card("t1", "done"), a_card("t2")]),
            a_card("s2", "todo", [a_card("t3"), a_card("t4")]),
        ),
        {"t1"},
        True,
        id="a_card_added",
    ),
    pytest.param(
        the_base(),
        a_board(
            a_card("s1", "in_progress", [a_card("t1", "done"), a_card("t2")]),
            a_card("s2", "todo", [a_card("t3"), a_card("t4", "done")]),
        ),
        {"t1"},
        True,
        id="a_card_added_already_finished_differs",
    ),
    pytest.param(the_base(), the_base(t3="canceled"), {"t1"}, True, id="a_card_canceled"),
    pytest.param(the_base(), the_base(t2="done"), {"t1"}, True, id="a_card_set_done_by_hand"),
    pytest.param(
        a_direct_board(["s1"], ["t3", "t4"]), a_direct_board(["s1"], ["t4", "t3"]), {"t1"}, True, id="two_cards_swapped",
    ),
    pytest.param(
        the_base(),
        a_board(
            a_card("s1", "in_progress", [a_card("t1", "done"), a_card("t2"), a_card("t3")]),
            a_card("s2", "todo"),
        ),
        {"t1"},
        True,
        id="a_card_moved_to_another_story",
    ),
    pytest.param(a_direct_board([], ["t3"]), a_direct_board(["s1"], ["t3"]), {"t1"}, True, id="a_story_edge_added"),
    pytest.param(the_base(), the_base_retitled(), {"t1"}, False, id="a_title_changed_is_the_same"),
    pytest.param(
        the_base(t2="in_progress"), the_base(t2="done"), {"t1", "t2"}, False, id="a_settled_card_set_done_is_the_same",
    ),
    pytest.param(the_base(), the_base(t2="canceled"), {"t1", "t2"}, False, id="a_settled_card_canceled_is_the_same"),
    pytest.param(
        a_board(
            a_card("s1", "in_progress", [a_card("t1", "done"), a_card("t2", "done")]),
            a_card("s2", "todo", [a_card("t3")]),
        ),
        a_board(
            a_card("s1", "done", [a_card("t1", "done"), a_card("t2", "done")]),
            a_card("s2", "todo", [a_card("t3")]),
        ),
        {"t1", "t2"},
        False,
        id="a_story_rolled_up_to_done_is_the_same",
    ),
    pytest.param(the_base(), the_base(s2="in_progress"), {"t1"}, False, id="a_story_set_in_progress_is_the_same"),
    pytest.param(
        a_board(
            a_card("s1", "done", [a_card("t1", "done"), a_card("t2", "done")]),
            a_card("s2", "todo", [a_card("t3")]),
        ),
        a_board(
            a_card("s1", "done", [a_card("t1", "done"), a_card("t2", "done"), a_card("t5")]),
            a_card("s2", "todo", [a_card("t3")]),
        ),
        {"t1", "t2"},
        True,
        id="a_done_story_with_a_new_card_differs",
    ),
    pytest.param(the_base(t2="done"), the_base(t2="canceled"), {"t1"}, True, id="a_finished_card_canceled_since_differs"),
    pytest.param(
        the_base(),
        a_board(
            a_card("s1", "canceled", [a_card("t1", "done"), a_card("t2")]),
            a_card("s2", "todo", [a_card("t3")]),
        ),
        {"t1", "t2"},
        True,
        id="a_story_canceled_whose_cards_are_all_settled_differs",
    ),
    pytest.param(
        the_base(),
        a_board(
            a_card("s1", "in_progress", [a_card("t1", "done"), a_card("t2")]),
            a_card("s2", "todo", [a_card("t3")]),
            a_card("s3", "todo"),
        ),
        {"t1"},
        True,
        id="a_story_added_with_no_card_differs",
    ),
    pytest.param(the_base(t2="done"), the_base(t2="Merged"), {"t1"}, False, id="a_card_finished_in_both_is_left_out"),
    pytest.param(
        the_base(),
        a_board(
            a_card("s1", "in_progress", [a_card("t1", "done")]),
            a_card("s2", "todo", [a_card("t2", "Merged"), a_card("t3")]),
        ),
        {"t1"},
        True,
        id="a_card_finished_in_one_and_moved_differs",
    ),
    pytest.param(
        the_base(t2="done"),
        a_board(
            a_card("s1", "in_progress", [a_card("t1", "done")]),
            a_card("s2", "todo", [a_card("t2", "Merged"), a_card("t3")]),
        ),
        {"t1"},
        False,
        id="a_card_finished_in_both_and_moved_is_left_out",
    ),
    pytest.param(
        the_base(t2="in_progress"),
        the_base(t2="done"),
        ["t1", "t2", "gone"],
        False,
        id="the_settled_ids_may_be_a_list_with_unknown_ids",
    ),
]


@pytest.mark.parametrize("before, after, settled, expected", DRIFT_ROWS)
def test_drifted(before: Census, after: Census, settled: Collection[str], expected: bool) -> None:
    assert drifted(before, after, settled) is expected


@pytest.mark.parametrize("before, after, settled, expected", DRIFT_ROWS)
def test_drifted_is_symmetric(before: Census, after: Census, settled: Collection[str], expected: bool) -> None:
    assert drifted(after, before, settled) is expected


@pytest.mark.parametrize("census, settled, expected", [
    pytest.param(
        a_board(a_card("s1", "in_progress", [a_card("t1", "done"), a_card("t2")]), a_card("s2", "todo")),
        {"t1", "t2"},
        (("s1", (), ()), ("s2", (), ())),
        id="a_story_with_no_card_left_is_still_listed",
    ),
    pytest.param(
        Census(
            milestone_title="m",
            stories=[
                a_story_plan(
                    "s2", ["x", "s1"], subtasks=[a_subtask_plan("b", "Merged"), a_subtask_plan("a", "in_progress")],
                ),
                a_story_plan("s1", subtasks=[a_subtask_plan("c", "DONE")]),
            ],
        ),
        (),
        (("s2", ("x", "s1"), (("b", True), ("a", False))), ("s1", (), (("c", True),))),
        id="the_order_is_the_censuss",
    ),
])
def test_pending_work(census: Census, settled: Collection[str], expected: PendingWork) -> None:
    assert pending_work(census, settled) == expected


def test_pending_work_ignores_text_and_story_status() -> None:
    one = Census(
        milestone_title="first",
        stories=[
            StoryPlan(
                id="s1", title="story one", status="todo", blocked_by=[],
                subtasks=[SubtaskPlan(id="t1", title="task one", status="todo", branch=None)],
            ),
        ],
    )
    other = Census(
        milestone_title="second",
        stories=[
            StoryPlan(
                id="s1", title="story renamed", status="done", blocked_by=[],
                subtasks=[SubtaskPlan(id="t1", title="task renamed", status="todo", branch="m1/task-t1")],
            ),
        ],
    )

    assert pending_work(one, {"t9"}) == pending_work(other, {"t9"})


PLAN_CHANGE_ROWS = [
    pytest.param(the_base(), the_base(), set(), {"added": [], "removed": []}, id="none"),
    pytest.param(
        the_base(),
        a_board(
            a_card("s1", "in_progress", [a_card("t1", "done"), a_card("t2")]),
            a_card("s2", "todo", [a_card("t3")]),
            a_card("s3", "todo", [a_card("t5"), a_card("t4")]),
        ),
        set(),
        {"added": ["t4", "t5"], "removed": []},
        id="added",
    ),
    pytest.param(the_base(), the_base(t3="canceled"), set(), {"added": [], "removed": ["t3"]}, id="removed"),
    pytest.param(
        the_base(),
        a_board(
            a_card("s1", "in_progress", [a_card("t1", "done"), a_card("t2"), a_card("t3")]),
            a_card("s2", "todo"),
        ),
        set(),
        {"added": [], "removed": []},
        id="moved_is_neither",
    ),
    pytest.param(
        the_base(),
        a_board(
            a_card("s1", "in_progress", [a_card("t1", "done"), a_card("t2")]),
            a_card("s2", "todo", [a_card("t3")]),
            a_card("s3", "done", [a_card("t5")]),
        ),
        set(),
        {"added": [], "removed": []},
        id="a_card_under_a_story_the_plan_keeps_closed_is_not_added",
    ),
    pytest.param(
        the_base(), the_base(t3="canceled"), ["t3", "gone"], {"added": [], "removed": []}, id="a_taken_card_is_not_removed",
    ),
    pytest.param(
        the_base(t2="done"), the_base(), set(), {"added": [], "removed": []}, id="a_finished_card_set_back_to_todo_is_not_added",
    ),
    pytest.param(
        Census(
            milestone_title="m",
            stories=[
                a_story_plan("s1", status="in_progress", subtasks=[a_subtask_plan("t1", "done"), a_subtask_plan("t2", "canceled")]),
            ],
        ),
        Census(
            milestone_title="m",
            stories=[
                a_story_plan("s1", status="in_progress", subtasks=[a_subtask_plan("t1", "done"), a_subtask_plan("t2")]),
            ],
        ),
        set(),
        {"added": [], "removed": []},
        id="a_card_held_out_of_play_is_not_added",
    ),
    pytest.param(
        the_base(s2="done"), the_base(), set(), {"added": [], "removed": []}, id="a_card_held_under_a_closed_story_is_not_added",
    ),
    pytest.param(
        the_base(), the_base(s2="done"), set(), {"added": [], "removed": ["t3"]}, id="a_remaining_card_whose_story_closes_is_removed",
    ),
    pytest.param(
        the_base(),
        the_base(t2="DONE", t3="Merged"),
        set(),
        {"added": [], "removed": ["t2", "t3"]},
        id="statuses_in_another_case_read_as_finished",
    ),
    pytest.param(
        the_base(),
        a_board(
            a_card("s1", "in_progress", [a_card("t1", "done"), a_card("t2")]),
            a_card("s2", "todo", [a_card("t3"), a_card("t4")]),
        ),
        frozenset({"t4"}),
        {"added": ["t4"], "removed": []},
        id="taken_never_narrows_added",
    ),
    pytest.param(
        the_base(),
        Census(
            milestone_title="m",
            stories=[
                a_story_plan(
                    "s1", status="in_progress", subtasks=[a_subtask_plan("t1", "done"), a_subtask_plan("t2"), a_subtask_plan("t4")],
                ),
                a_story_plan("s2", subtasks=[a_subtask_plan("t3"), a_subtask_plan("t4")]),
            ],
        ),
        set(),
        {"added": ["t4"], "removed": []},
        id="a_card_listed_twice_is_named_once",
    ),
    pytest.param(the_base(), the_base_retitled(), set(), {"added": [], "removed": []}, id="titles_are_never_read"),
]


@pytest.mark.parametrize("before, after, taken, expected", PLAN_CHANGE_ROWS)
def test_plan_changes(before: Census, after: Census, taken: Collection[str], expected: dict[str, list[str]]) -> None:
    assert plan_changes(before, after, taken) == expected
    assert list(plan_changes(before, after, taken)) == ["added", "removed"]


def an_open_card_below_a_subtask() -> CardNode:
    return a_card("m", "in_progress", [
        a_card("s1", "todo", [a_card("t1", "todo", [a_card("x", "todo", [a_card("y")])])]),
        a_card("s2", "done", [a_card("t3", "todo", [a_card("z", "in_progress")])]),
    ])


def every_text_changed(node: CardNode) -> CardNode:
    return node.model_copy(
        update={
            "title": f"renamed {node.id}",
            "description": "new text",
            "children": [every_text_changed(child) for child in node.children],
        },
    )


@pytest.mark.parametrize("root, expected", [
    pytest.param(
        a_card("m", "in_progress", [
            a_card("s1", "todo", [a_card("t1", "done"), a_card("t2")]),
            a_card("s2", "todo", [a_card("t3")]),
        ]),
        (),
        id="none",
    ),
    pytest.param(an_open_card_below_a_subtask(), ("x", "y", "z"), id="an_open_card_below_a_subtask"),
    pytest.param(
        a_card("m", "in_progress", [
            a_card("s1", "todo", [
                a_card("t1", "done", [a_card("x", "done", [a_card("y")])]),
                a_card("t2", "todo", [a_card("w", "merged")]),
            ]),
        ]),
        ("y",),
        id="a_finished_one_is_not_named_but_the_cards_below_it_are",
    ),
    pytest.param(
        a_card("m", "in_progress", [
            a_card("s1", "todo", [
                a_card("t1", "todo", [a_card("x", "canceled", [a_card("y")])]),
                a_card("t2", "archived", [a_card("z")]),
            ]),
            a_card("s2", "canceled", [a_card("t3", "todo", [a_card("w")])]),
        ]),
        (),
        id="below_a_canceled_card_nothing_is_named",
    ),
    pytest.param(
        every_text_changed(an_open_card_below_a_subtask()), ("x", "y", "z"), id="a_retitled_card_gives_the_same_ids",
    ),
])
def test_misplaced(root: CardNode, expected: tuple[str, ...]) -> None:
    assert misplaced(root) == expected


def a_tree(*stories: CardNode) -> CardNode:
    return a_card("m", "in_progress", list(stories))


A_TREE = a_tree(a_card("s1", "in_progress", [a_card("t1", "done"), a_card("t2")]), a_card("s2", "todo", [a_card("t3")]))


@pytest.mark.parametrize("after, settled, expected", [
    pytest.param(A_TREE, {"t1", "t2", "t3"}, (), id="nothing changed"),
    pytest.param(a_tree(a_card("s1", "in_progress", [a_card("t2")]), a_card("s2")), {"t1", "t3"}, ("t1", "t3"), id="two gone, sorted"),
    pytest.param(a_tree(a_card("s1", "in_progress", [a_card("t2")]), a_card("s2")), {"t1"}, ("t1",), id="one not settled"),
    pytest.param(a_tree(a_card("s2", "todo", [a_card("t3")])), {"t1"}, ("t1",), id="gone with its story"),
    pytest.param(
        a_tree(a_card("s1", "in_progress", [a_card("t1", "canceled"), a_card("t2")]), a_card("s2", "todo", [a_card("t3")])),
        {"t1"}, (), id="canceled is not gone",
    ),
    pytest.param(
        a_tree(a_card("s1", "in_progress", [a_card("t2")]), a_card("s2", "todo", [a_card("t3"), a_card("t1", "done")])),
        {"t1"}, (), id="under another story is not gone",
    ),
    pytest.param(A_TREE, {"elsewhere"}, (), id="on neither tree"),
])
def test_vanished(after: CardNode, settled: Collection[str], expected: tuple[str, ...]) -> None:
    assert vanished(A_TREE, after, settled) == expected
