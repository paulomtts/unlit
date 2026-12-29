import pytest

from tests.modules.runs.builders import a_card_node, a_milestone_tree, an_id
from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.domain.census import Census, StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.errors import CensusOrderError


def test_flatten_produces_stories_with_ordered_subtasks():
    plan = flatten_milestone(a_milestone_tree())
    assert plan.milestone_title == "Milestone 12: CSV export"
    assert [story.title for story in plan.stories] == [
        "Story: CSV writer",
        "Story: Document it",
    ]
    assert [subtask.title for subtask in plan.stories[0].subtasks] == [
        "feat: write rows",
        "feat: quoting",
    ]


def test_story_blocked_by_carries_ids_through():
    assert flatten_milestone(a_milestone_tree()).stories[1].blocked_by == [an_id(2)]


def test_derived_blocked_reads_as_todo():
    plan = flatten_milestone(a_milestone_tree())
    assert plan.stories[1].status == "todo"
    assert plan.stories[1].subtasks[0].status == "todo"


def test_in_progress_and_done_pass_through():
    tree = a_card_node(
        1,
        "M",
        children=[
            a_card_node(2, "S", status="done", children=[a_card_node(3, "T", status="in_progress")])
        ],
    )
    story = flatten_milestone(tree).stories[0]
    assert story.status == "done"
    assert story.subtasks[0].status == "in_progress"


def test_flatten_builds_exactly_the_frozen_census_shape():
    assert flatten_milestone(a_milestone_tree()) == Census(
        milestone_title="Milestone 12: CSV export",
        stories=[
            StoryPlan(
                id=an_id(2),
                title="Story: CSV writer",
                status="todo",
                blocked_by=[],
                subtasks=[
                    SubtaskPlan(id=an_id(4), title="feat: write rows", status="todo"),
                    SubtaskPlan(id=an_id(5), title="feat: quoting", status="todo"),
                ],
            ),
            StoryPlan(
                id=an_id(3),
                title="Story: Document it",
                status="todo",
                blocked_by=[an_id(2)],
                subtasks=[
                    SubtaskPlan(id=an_id(6), title="docs: usage", status="todo"),
                ],
            ),
        ],
    )


def test_stories_are_ordered_by_blocked_by_not_by_tree_order():
    later_story = a_card_node(2, "Story: second", created_at="2026-01-01T00:00:00Z", blocked_by=[an_id(3)])
    first_story = a_card_node(3, "Story: first", created_at="2026-01-02T00:00:00Z")
    tree = a_card_node(1, "M", children=[later_story, first_story])
    assert [story.id for story in flatten_milestone(tree).stories] == [an_id(3), an_id(2)]


def test_story_blocked_by_keeps_ids_outside_the_milestone():
    foreign = "ffffffff-0000-4000-8000-000000000000"
    tree = a_card_node(1, "M", children=[a_card_node(2, "S", blocked_by=[foreign])])
    assert flatten_milestone(tree).stories[0].blocked_by == [foreign]


def test_story_blocked_by_is_a_copy_not_the_nodes_list():
    tree = a_milestone_tree()
    story_node = tree.children[1]
    plan = flatten_milestone(tree)
    assert plan.stories[1].blocked_by == story_node.blocked_by
    assert plan.stories[1].blocked_by is not story_node.blocked_by


def test_other_statuses_pass_through_unchanged():
    tree = a_card_node(1, "M", children=[a_card_node(2, "S", status="review")])
    assert flatten_milestone(tree).stories[0].status == "review"


def test_milestone_with_no_stories_is_an_empty_census():
    plan = flatten_milestone(a_card_node(1, "Milestone 0: empty"))
    assert plan == Census(milestone_title="Milestone 0: empty", stories=[])


def test_subtask_cycle_propagates_from_flatten_milestone():
    tree = a_card_node(
        1,
        "M",
        children=[
            a_card_node(
                2,
                "S",
                children=[
                    a_card_node(4, "a", blocked_by=[an_id(5)]),
                    a_card_node(5, "b", blocked_by=[an_id(4)]),
                ],
            )
        ],
    )
    with pytest.raises(CensusOrderError, match="could not be ordered") as caught:
        flatten_milestone(tree)
    assert isinstance(caught.value, ValueError)


def test_story_cycle_propagates_from_flatten_milestone():
    tree = a_card_node(
        1,
        "M",
        children=[
            a_card_node(2, "S1", blocked_by=[an_id(3)]),
            a_card_node(3, "S2", blocked_by=[an_id(2)]),
        ],
    )
    with pytest.raises(CensusOrderError, match="could not be ordered"):
        flatten_milestone(tree)


@pytest.mark.parametrize("status", [
    pytest.param("canceled", id="canceled cards and the edges to them are dropped"),
    pytest.param("archived", id="archived cards and the edges to them are dropped"),
    pytest.param("CANCELED", id="canceled in upper case is dropped too"),
    pytest.param("Archived", id="archived in mixed case is dropped too"),
])
def test_flatten_drops_out_of_play_stories_subtasks_and_edges_to_them(status):
    tree = a_card_node(
        1,
        "M",
        children=[
            a_card_node(2, "dead story", status=status, children=[a_card_node(6, "x")]),
            a_card_node(
                3,
                "live",
                blocked_by=[an_id(2)],
                children=[
                    a_card_node(4, "dead sub", status=status),
                    a_card_node(5, "live sub", blocked_by=[an_id(4)]),
                ],
            ),
        ],
    )
    stories = flatten_milestone(tree).stories
    assert [s.id for s in stories] == [an_id(3)]
    assert stories[0].blocked_by == []
    assert [t.id for t in stories[0].subtasks] == [an_id(5)]


def test_flatten_keeps_a_merged_card_with_its_status():
    tree = a_card_node(
        1, "M", children=[a_card_node(2, "s", status="merged", children=[a_card_node(3, "t", status="merged")])]
    )
    story = flatten_milestone(tree).stories[0]
    assert story.status == "merged"
    assert story.subtasks[0].status == "merged"


def test_a_milestone_whose_every_story_is_out_of_play_is_an_empty_census():
    tree = a_card_node(
        1,
        "M",
        children=[
            a_card_node(2, "dropped", status="canceled", children=[a_card_node(4, "live sub")]),
            a_card_node(3, "shelved", status="Archived", children=[a_card_node(5, "live sub too")]),
        ],
    )
    assert flatten_milestone(tree) == Census(milestone_title="M", stories=[])


def test_a_story_edge_to_an_out_of_play_subtask_of_another_story_is_dropped():
    tree = a_card_node(
        1,
        "M",
        children=[
            a_card_node(2, "S1", children=[a_card_node(4, "dead sub", status="canceled"), a_card_node(5, "live sub")]),
            a_card_node(3, "S2", blocked_by=[an_id(4)]),
        ],
    )
    census = flatten_milestone(tree)
    assert [story.id for story in census.stories] == [an_id(2), an_id(3)]
    assert census.stories[1].blocked_by == []
    assert [subtask.id for subtask in census.stories[0].subtasks] == [an_id(5)]


@pytest.mark.parametrize("status, stored", [
    pytest.param("blocked", "todo", id="a blocked subtask reads as todo"),
    pytest.param("Blocked", "Blocked", id="only the exact lowercase blocked reads as todo"),
    pytest.param("review", "review", id="a subtask in review keeps its status"),
])
def test_a_subtask_status_blocked_reads_as_todo_but_other_statuses_pass_through(status, stored):
    tree = a_card_node(1, "M", children=[a_card_node(2, "S", children=[a_card_node(3, "T", status=status)])])
    assert flatten_milestone(tree).stories[0].subtasks[0].status == stored


def test_branches_given():
    branches = {an_id(5): "m3/task-old-0005"}
    census = flatten_milestone(a_milestone_tree(), branches)
    by_subtask = {subtask.id: subtask.branch for story in census.stories for subtask in story.subtasks}
    assert by_subtask == {an_id(4): None, an_id(5): "m3/task-old-0005", an_id(6): None}
    assert branches == {an_id(5): "m3/task-old-0005"}


def test_a_branch_for_an_id_not_on_the_board_is_ignored():
    absent = "ffffffff-0000-4000-8000-000000000000"
    assert flatten_milestone(a_milestone_tree(), {absent: "m3/task-gone-ffffffff"}) == flatten_milestone(a_milestone_tree())


@pytest.mark.parametrize("key", [
    pytest.param(an_id(1), id="the root"),
    pytest.param(an_id(2), id="a story"),
    pytest.param(an_id(7), id="an out-of-play subtask"),
])
def test_a_branch_key_that_names_no_live_subtask_is_ignored(key):
    tree = a_card_node(
        1,
        "M",
        children=[
            a_card_node(2, "S", children=[a_card_node(4, "live sub"), a_card_node(7, "dead sub", status="canceled")]),
        ],
    )
    census = flatten_milestone(tree, {key: "m3/task-x"})
    assert census == flatten_milestone(tree)
    assert [subtask.id for subtask in census.stories[0].subtasks] == [an_id(4)]
    assert census.stories[0].subtasks[0].branch is None


def test_nothing_given_is_as_before():
    tree = a_milestone_tree()
    census = flatten_milestone(tree)
    assert census == flatten_milestone(tree, None) == flatten_milestone(tree, {})
    assert all(subtask.branch is None for story in census.stories for subtask in story.subtasks)
