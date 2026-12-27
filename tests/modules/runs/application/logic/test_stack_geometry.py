import pytest

from tests.modules.runs.builders import a_card_uuid, a_story_plan, a_subtask_plan
from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.assert_no_blocker_cycles import assert_no_blocker_cycles
from unlit.modules.runs.application.logic.stack_geometry import base_branch_name, stack_bases, story_root, story_tip, subtask_branch
from unlit.modules.runs.application.logic.task_branch import task_branch
from unlit.modules.runs.domain.census import StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.errors import DependencyCycleError
from unlit.modules.runs.domain.stack import RootPlan

PREFIX = "m3"
BASE = "main"


def by_id(*stories: StoryPlan) -> dict[str, StoryPlan]:
    return {story.id: story for story in stories}


def test_base_branch_name_is_the_prefix_then_base_then_the_short_id():
    c = a_story_plan(a_card_uuid("0000000c"), subtasks=[])
    assert base_branch_name(PREFIX, c) == "m3/base-0000000c"
    assert base_branch_name(PREFIX, c) == f"{PREFIX}/base-{short_id(c.id)}"


def test_base_branch_name_refuses_a_story_whose_id_is_not_a_card_id():
    with pytest.raises(ValueError, match="not a card id"):
        base_branch_name(PREFIX, a_story_plan("c", subtasks=[]))


def test_subtask_branch_is_task_branch_so_names_have_one_source():
    sub = a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")
    assert subtask_branch(PREFIX, sub) == task_branch(PREFIX, sub) == "m3/task-a1-aaaa0001"


def test_subtask_branch_passes_task_branchs_bad_id_error_through():
    with pytest.raises(ValueError, match="not a card id"):
        subtask_branch(PREFIX, SubtaskPlan(id="nope", title="bad", status="todo"))


def test_a_story_with_no_blockers_roots_on_the_base_branch():
    a = a_story_plan("a", subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")])
    assert story_root(a, by_id(a), PREFIX, BASE) == RootPlan("base", "main", ())


def test_a_story_blocked_only_outside_the_milestone_roots_on_the_base_branch():
    a = a_story_plan("a", ["not-in-this-milestone"], subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")])
    assert story_root(a, by_id(a), PREFIX, BASE) == RootPlan("base", "main", ())


def test_a_missing_blocked_by_is_read_as_no_blockers():
    a = StoryPlan(id="a", title="a", status="todo", blocked_by=None, subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")])
    assert story_root(a, by_id(a), PREFIX, BASE) == RootPlan("base", "main", ())


def test_a_story_tip_is_the_branch_of_its_last_subtask():
    a1 = a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")
    a2 = a_subtask_plan(a_card_uuid("aaaa0002"), title="a2")
    a = a_story_plan("a", subtasks=[a1, a2])
    assert story_tip(a, by_id(a), PREFIX, BASE) == "m3/task-a2-aaaa0002"


def test_one_in_milestone_blocker_roots_on_that_blockers_last_subtask():
    a1 = a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")
    a2 = a_subtask_plan(a_card_uuid("aaaa0002"), title="a2")
    a = a_story_plan("a", subtasks=[a1, a2])
    b = a_story_plan("b", ["a"], subtasks=[a_subtask_plan(a_card_uuid("bbbb0001"), title="b1")])
    assert story_root(b, by_id(a, b), PREFIX, BASE) == RootPlan("tip", "m3/task-a2-aaaa0002", ("a",))


def test_external_blockers_beside_one_in_milestone_blocker_are_ignored():
    a = a_story_plan("a", subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")])
    b = a_story_plan("b", ["outside-1", "a", "outside-2"], subtasks=[a_subtask_plan(a_card_uuid("bbbb0001"), title="b1")])
    assert story_root(b, by_id(a, b), PREFIX, BASE) == RootPlan("tip", "m3/task-a1-aaaa0001", ("a",))


def test_a_done_blocker_still_yields_its_tip_because_done_is_not_landed():
    a1 = a_subtask_plan(a_card_uuid("aaaa0001"), "done", "a1")
    a2 = a_subtask_plan(a_card_uuid("aaaa0002"), "done", "a2")
    a = a_story_plan("a", status="done", subtasks=[a1, a2])
    b = a_story_plan("b", ["a"], subtasks=[a_subtask_plan(a_card_uuid("bbbb0001"), title="b1")])
    assert story_tip(a, by_id(a, b), PREFIX, BASE) == "m3/task-a2-aaaa0002"
    assert story_root(b, by_id(a, b), PREFIX, BASE).branch == "m3/task-a2-aaaa0002"


def test_a_subtask_less_blocker_falls_through_to_its_own_root():
    a1 = a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")
    a2 = a_subtask_plan(a_card_uuid("aaaa0002"), title="a2")
    a = a_story_plan("a", subtasks=[a1, a2])
    b = a_story_plan("b", ["a"], subtasks=[])
    c = a_story_plan("c", ["b"], subtasks=[a_subtask_plan(a_card_uuid("cccc0001"), title="c1")])
    stories = by_id(a, b, c)
    assert story_tip(b, stories, PREFIX, BASE) == "m3/task-a2-aaaa0002"
    assert story_root(c, stories, PREFIX, BASE) == RootPlan("tip", "m3/task-a2-aaaa0002", ("b",))


def test_a_subtask_less_story_with_no_blockers_has_the_base_as_its_tip():
    d = a_story_plan("d", subtasks=[])
    assert story_tip(d, by_id(d), PREFIX, BASE) == "main"


def test_the_seen_guard_stops_a_cycle_between_subtask_less_stories():
    a = a_story_plan("a", ["b"], subtasks=[])
    b = a_story_plan("b", ["a"], subtasks=[])
    with pytest.raises(DependencyCycleError, match="dependency cycle reached story #a while computing its stack root"):
        story_root(a, by_id(a, b), PREFIX, BASE)


def test_a_pre_populated_seen_containing_the_story_raises():
    a = a_story_plan("a", subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")])
    with pytest.raises(DependencyCycleError, match="#a"):
        story_root(a, by_id(a), PREFIX, BASE, seen={"a"})


def test_repeated_top_level_calls_each_get_a_fresh_seen():
    a = a_story_plan("a", subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")])
    b = a_story_plan("b", ["a"], subtasks=[])
    c = a_story_plan("c", ["b"], subtasks=[a_subtask_plan(a_card_uuid("cccc0001"), title="c1")])
    stories = by_id(a, b, c)
    assert story_root(c, stories, PREFIX, BASE).branch == "m3/task-a1-aaaa0001"
    assert story_tip(b, stories, PREFIX, BASE) == "m3/task-a1-aaaa0001"
    assert story_root(c, stories, PREFIX, BASE).branch == "m3/task-a1-aaaa0001"
    assert story_tip(b, stories, PREFIX, BASE) == "m3/task-a1-aaaa0001"


def test_two_in_milestone_blockers_root_on_a_merged_base_in_blocked_by_order():
    a = a_story_plan("a", subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")])
    b = a_story_plan("b", subtasks=[a_subtask_plan(a_card_uuid("bbbb0001"), title="b1")])
    c = a_story_plan(a_card_uuid("0000000c"), ["b", "outside", "a"], subtasks=[a_subtask_plan(a_card_uuid("cccc0001"), title="c1")])
    root = story_root(c, by_id(a, b, c), PREFIX, BASE)
    assert root == RootPlan("merged", "m3/base-0000000c", ("b", "a"))


def test_two_blockers_give_a_merged_root():
    a = a_story_plan("a", subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")])
    b = a_story_plan("b", subtasks=[a_subtask_plan(a_card_uuid("bbbb0001"), title="b1")])
    c = a_story_plan(a_card_uuid("0000000c"), ["a", "outside", "b"], subtasks=[a_subtask_plan(a_card_uuid("cccc0001"), title="c1")])
    assert story_root(c, by_id(a, b, c), PREFIX, BASE) == RootPlan(
        kind="merged", branch=f"{PREFIX}/base-{short_id(c.id)}", blockers=("a", "b")
    )


def test_a_duplicated_blocker_in_a_merged_root_is_listed_once():
    a = a_story_plan("a", subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")])
    b = a_story_plan("b", subtasks=[a_subtask_plan(a_card_uuid("bbbb0001"), title="b1")])
    c = a_story_plan(a_card_uuid("0000000c"), ["a", "b", "a"], subtasks=[a_subtask_plan(a_card_uuid("cccc0001"), title="c1")])
    assert story_root(c, by_id(a, b, c), PREFIX, BASE).blockers == ("a", "b")


def test_three_blockers_one_done_all_count_toward_the_merged_root():
    a = a_story_plan("a", status="done", subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), "done", "a1")])
    b = a_story_plan("b", subtasks=[a_subtask_plan(a_card_uuid("bbbb0001"), title="b1")])
    d = a_story_plan("d", subtasks=[a_subtask_plan(a_card_uuid("dddd0001"), title="d1")])
    c = a_story_plan(a_card_uuid("0000000c"), ["a", "b", "d"], subtasks=[a_subtask_plan(a_card_uuid("cccc0001"), title="c1")])
    assert story_root(c, by_id(a, b, d, c), PREFIX, BASE) == RootPlan("merged", "m3/base-0000000c", ("a", "b", "d"))


def test_a_blocker_listed_twice_counts_once():
    a = a_story_plan("a", subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")])
    b = a_story_plan("b", ["a", "a"], subtasks=[a_subtask_plan(a_card_uuid("bbbb0001"), title="b1")])
    assert story_root(b, by_id(a, b), PREFIX, BASE) == RootPlan("tip", "m3/task-a1-aaaa0001", ("a",))


def test_stack_bases_anchor_on_the_full_list_even_past_a_done_first_subtask():
    a1 = a_subtask_plan(a_card_uuid("aaaa0001"), "done", "a1")
    a2 = a_subtask_plan(a_card_uuid("aaaa0002"), title="a2")
    a3 = a_subtask_plan(a_card_uuid("aaaa0003"), title="a3")
    a = a_story_plan("a", subtasks=[a1, a2, a3])
    bases = stack_bases(a, by_id(a), PREFIX, BASE)
    assert bases == {
        a1.id: "main",
        a2.id: "m3/task-a1-aaaa0001",
        a3.id: "m3/task-a2-aaaa0002",
    }
    assert list(bases) == [a1.id, a2.id, a3.id]


def test_stack_bases_of_a_closed_story_still_maps_every_subtask():
    a1 = a_subtask_plan(a_card_uuid("aaaa0001"), "done", "a1")
    a2 = a_subtask_plan(a_card_uuid("aaaa0002"), "done", "a2")
    a = a_story_plan("a", status="done", subtasks=[a1, a2])
    assert stack_bases(a, by_id(a), PREFIX, BASE) == {
        a1.id: "main",
        a2.id: "m3/task-a1-aaaa0001",
    }


def test_stack_bases_of_a_story_with_no_subtasks_is_empty():
    a = a_story_plan("a", subtasks=[])
    assert stack_bases(a, by_id(a), PREFIX, BASE) == {}


def test_a_subtask_less_story_on_two_blockers_has_no_bases_and_its_merged_base_as_tip():
    a = a_story_plan("a", subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")])
    b = a_story_plan("b", subtasks=[a_subtask_plan(a_card_uuid("bbbb0001"), title="b1")])
    c = a_story_plan(a_card_uuid("0000000c"), ["a", "b"], subtasks=[])
    stories = by_id(a, b, c)
    assert stack_bases(c, stories, PREFIX, BASE) == {}
    assert story_root(c, stories, PREFIX, BASE).kind == "merged"
    assert story_tip(c, stories, PREFIX, BASE) == "m3/base-0000000c"


def test_stack_bases_of_a_two_blocker_story_root_its_first_subtask_on_the_merged_base():
    a = a_story_plan("a", subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")])
    b = a_story_plan("b", subtasks=[a_subtask_plan(a_card_uuid("bbbb0001"), title="b1")])
    c1 = a_subtask_plan(a_card_uuid("cccc0001"), title="c1")
    c2 = a_subtask_plan(a_card_uuid("cccc0002"), title="c2")
    c = a_story_plan(a_card_uuid("0000000c"), ["a", "b"], subtasks=[c1, c2])
    assert stack_bases(c, by_id(a, b, c), PREFIX, BASE) == {
        c1.id: "m3/base-0000000c",
        c2.id: "m3/task-c1-cccc0001",
    }


def test_stack_bases_surfaces_a_malformed_subtask_id():
    a = a_story_plan(
        "a",
        subtasks=[SubtaskPlan(id="nope", title="bad", status="todo"), a_subtask_plan(a_card_uuid("aaaa0002"), title="a2")],
    )
    with pytest.raises(ValueError, match="not a card id"):
        stack_bases(a, by_id(a), PREFIX, BASE)


def test_the_milestone_two_board_stacks_each_story_on_the_previous_ones_tip():
    s1a = a_subtask_plan(a_card_uuid("11110001"), title="s1a")
    s1b = a_subtask_plan(a_card_uuid("11110002"), title="s1b")
    s2a = a_subtask_plan(a_card_uuid("22220001"), title="s2a")
    s2b = a_subtask_plan(a_card_uuid("22220002"), title="s2b")
    s2c = a_subtask_plan(a_card_uuid("22220003"), title="s2c")
    s3a = a_subtask_plan(a_card_uuid("33330001"), title="s3a")
    s3b = a_subtask_plan(a_card_uuid("33330002"), title="s3b")
    s1 = a_story_plan("s1", subtasks=[s1a, s1b])
    s2 = a_story_plan("s2", ["s1"], subtasks=[s2a, s2b, s2c])
    s3 = a_story_plan("s3", ["s2"], subtasks=[s3a, s3b])
    stories = by_id(s1, s2, s3)
    assert_no_blocker_cycles([s1, s2, s3])

    assert stack_bases(s1, stories, PREFIX, BASE) == {
        s1a.id: "main",
        s1b.id: "m3/task-s1a-11110001",
    }
    assert stack_bases(s2, stories, PREFIX, BASE) == {
        s2a.id: "m3/task-s1b-11110002",
        s2b.id: "m3/task-s2a-22220001",
        s2c.id: "m3/task-s2b-22220002",
    }
    assert stack_bases(s3, stories, PREFIX, BASE) == {
        s3a.id: "m3/task-s2c-22220003",
        s3b.id: "m3/task-s3a-33330001",
    }


def test_the_stack_root_cycle_message_is_exact():
    a = a_story_plan("a", ["b"], subtasks=[])
    b = a_story_plan("b", ["a"], subtasks=[])
    with pytest.raises(DependencyCycleError) as caught:
        story_root(a, by_id(a, b), PREFIX, BASE)
    assert str(caught.value) == "dag: dependency cycle reached story #a while computing its stack root"


def test_a_story_blocked_by_a_subtask_less_merged_story_roots_on_that_merged_base():
    a = a_story_plan("a", subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")])
    b = a_story_plan("b", subtasks=[a_subtask_plan(a_card_uuid("bbbb0001"), title="b1")])
    c = a_story_plan(a_card_uuid("0000000c"), ["a", "b"], subtasks=[])
    d1 = a_subtask_plan(a_card_uuid("dddd0001"), title="d1")
    d = a_story_plan("d", [c.id], subtasks=[d1])
    stories = by_id(a, b, c, d)
    assert story_root(d, stories, PREFIX, BASE) == RootPlan("tip", "m3/base-0000000c", (c.id,))
    assert stack_bases(d, stories, PREFIX, BASE) == {d1.id: "m3/base-0000000c"}


def test_a_set_branch_wins_over_the_title():
    sub = a_subtask_plan(a_card_uuid("aaaa0001"), title="a1", branch="m3/task-old-aaaa0001")
    assert subtask_branch(PREFIX, sub) == "m3/task-old-aaaa0001"
    assert subtask_branch(PREFIX, sub) != task_branch(PREFIX, sub)


def test_no_branch_derives_from_the_title():
    sub = a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")
    assert subtask_branch(PREFIX, sub) == task_branch(PREFIX, sub) == "m3/task-a1-aaaa0001"


def test_a_set_branch_is_answered_even_for_an_id_that_is_not_a_card_id():
    sub = SubtaskPlan(id="nope", title="bad", status="done", branch="m3/task-kept")
    assert subtask_branch(PREFIX, sub) == "m3/task-kept"


def test_a_base_and_a_tip_follow_a_recorded_branch():
    a1 = a_subtask_plan(a_card_uuid("aaaa0001"), "done", "a1", branch="m3/task-renamed-aaaa0001")
    a2 = a_subtask_plan(a_card_uuid("aaaa0002"), "done", "a2", branch="m3/task-old-aaaa0002")
    a = a_story_plan("a", subtasks=[a1, a2])
    b1 = a_subtask_plan(a_card_uuid("bbbb0001"), title="b1")
    b = a_story_plan("b", ["a"], subtasks=[b1])
    stories = by_id(a, b)
    assert stack_bases(a, stories, PREFIX, BASE) == {a1.id: "main", a2.id: "m3/task-renamed-aaaa0001"}
    assert story_tip(a, stories, PREFIX, BASE) == "m3/task-old-aaaa0002"
    assert story_root(b, stories, PREFIX, BASE) == RootPlan("tip", "m3/task-old-aaaa0002", ("a",))
    assert stack_bases(b, stories, PREFIX, BASE) == {b1.id: "m3/task-old-aaaa0002"}
