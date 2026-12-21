import pytest

from tests.modules.runs.builders import a_card, a_plan_story, a_plan_subtask
from unlit.modules.runs.application.logic.outside_blockers import assert_no_open_outside_blockers
from unlit.modules.runs.domain.errors import StoryBlockedError
from unlit.modules.runs.domain.published import CardNode


def a_root(id: str, *, story_status: str = "todo", subtask_status: str = "todo") -> CardNode:
    """The milestone `id`, its story `<id>-s` of `story_status` and that story's subtask `<id>-t` of `subtask_status`."""
    return a_card(id, children=[a_card(f"{id}-s", story_status, [a_card(f"{id}-t", subtask_status)])])


def judged(milestone: CardNode, elsewhere: CardNode, blocked_by: list[str], *, subtask_status: str = "todo") -> None:
    stories = [a_plan_story(1, [a_plan_subtask(11, subtask_status)], blocked_by=blocked_by)]
    assert_no_open_outside_blockers([milestone, elsewhere], milestone, stories)


@pytest.mark.parametrize("status", ["todo", "blocked", "in_progress"])
def test_an_open_blocker_in_another_milestone_refuses_naming_it(status):
    milestone, elsewhere = a_root("m1"), a_root("m2", story_status=status)
    stories = [a_plan_story(1, [a_plan_subtask(11)], blocked_by=["m2-s", "m2-t", "m2-s"])]

    with pytest.raises(StoryBlockedError) as raised:
        assert_no_open_outside_blockers([milestone, elsewhere], milestone, stories)

    assert (raised.value.story_id, raised.value.blockers, str(raised.value)) == (
        stories[0].id,
        ("m2-s", "m2-t"),
        f'story "{stories[0].title}" ({stories[0].id}) is blocked by "card m2-s" (m2-s), "card m2-t" (m2-t)'
        " — they are in another milestone; run them first",
    )


@pytest.mark.parametrize("story_status, blocked_by, subtask_status", [
    pytest.param("done", ["m2-s"], "todo", id="a done blocker is satisfied"),
    pytest.param("Merged", ["m2-s"], "todo", id="a merged blocker in any case is satisfied"),
    pytest.param("canceled", ["m2-s"], "todo", id="a canceled blocker is satisfied"),
    pytest.param("archived", ["m2-s"], "todo", id="an archived blocker is satisfied"),
    pytest.param("todo", ["m1-s"], "todo", id="a blocker inside the milestone is not judged"),
    pytest.param("todo", ["no-such-card"], "todo", id="an id naming no card is not judged"),
    pytest.param("todo", ["m2-s"], "done", id="a story with nothing to run is not judged"),
])
def test_a_blocker_that_cannot_hold_the_run_back_passes(story_status, blocked_by, subtask_status):
    judged(a_root("m1"), a_root("m2", story_status=story_status), blocked_by, subtask_status=subtask_status)
