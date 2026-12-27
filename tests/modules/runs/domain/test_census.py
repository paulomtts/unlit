import pytest

from tests.modules.runs.builders import a_card_node
from unlit.modules.runs.domain.census import Census, RecordedWork, StackLink, StoryMatch, StoryPlan, SubtaskPlan


@pytest.mark.parametrize("record, field", [
    pytest.param(Census(milestone_title="M", stories=[]), "milestone_title",
                 id="a census's milestone title cannot be reassigned"),
    pytest.param(StoryPlan(id="s", title="S", status="todo", blocked_by=[], subtasks=[]), "status",
                 id="a story plan's status cannot be reassigned"),
    pytest.param(SubtaskPlan(id="t", title="T", status="todo"), "title",
                 id="a subtask plan's title cannot be reassigned"),
])
def test_census_values_are_frozen(record, field):
    with pytest.raises(AttributeError):
        setattr(record, field, "other")


def test_a_story_match_is_frozen():
    match = StoryMatch(milestone=a_card_node(1, "M"), story=a_card_node(2, "S"))
    with pytest.raises(AttributeError):
        match.story = a_card_node(3, "T")


def test_a_subtask_plan_with_no_branch_given_has_none():
    assert SubtaskPlan(id="t", title="T", status="todo").branch is None
    assert SubtaskPlan("t", "T", "todo").branch is None


def test_subtask_plans_that_differ_only_in_branch_are_not_equal():
    recorded = SubtaskPlan(id="t", title="T", status="done", branch="m3/task-old-aaaa0001")
    assert recorded != SubtaskPlan(id="t", title="T", status="done")
    assert recorded != SubtaskPlan(id="t", title="T", status="done", branch="m3/task-new-aaaa0001")
    assert recorded == SubtaskPlan(id="t", title="T", status="done", branch="m3/task-old-aaaa0001")


def test_recorded_work_holds_its_values_and_is_frozen():
    work = RecordedWork(branches={"t1": "m1/task-t1"}, kept=frozenset({"t1"}), stories=frozenset({"s1"}))

    assert work.branches == {"t1": "m1/task-t1"}
    assert work.kept == frozenset({"t1"})
    assert work.stories == frozenset({"s1"})
    with pytest.raises(AttributeError):
        work.kept = frozenset()


def test_a_stack_link_holds_its_values_compares_by_value_and_is_frozen():
    card = SubtaskPlan(id="t2", title="T2", status="done")
    first = SubtaskPlan(id="t1", title="T1", status="todo")
    link = StackLink(card=card, before=(first,), needed=True)

    assert link.card == card
    assert link.before == (first,)
    assert link.needed is True
    assert link == StackLink(card=card, before=(first,), needed=True)
    assert link != StackLink(card=card, before=(first,), needed=False)
    with pytest.raises(AttributeError):
        link.needed = False
