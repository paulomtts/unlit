import pytest

from tests.modules.runs.builders import a_story_plan, a_subtask_plan
from unlit.modules.runs.application.logic.lane_slot import takes_a_slot
from unlit.modules.runs.domain.stack import RootPlan
from unlit.modules.runs.domain.supervisor_plan import PlannedStory, SupervisorPlan

TIP = RootPlan(kind="tip", branch="m7/a1", blockers=("a",))
MERGED = RootPlan(kind="merged", branch="m7/base-j", blockers=("a", "b"))
PLANNED = a_story_plan("S", ["a"], "todo", [a_subtask_plan("s1")])
OPEN_ALONE = a_story_plan("J", ["a", "b"], "todo", [])
DONE = a_story_plan("D", ["a"], "done", [a_subtask_plan("d1", "done")])
CLOSED_ALONE = a_story_plan("C", ["a", "b"], "done", [])
TIP_ALONE = a_story_plan("T", ["a"], "todo", [])
MISSING = a_story_plan("M", ["a"], "todo", [])
PLAN = SupervisorPlan(
    stories=(PLANNED, OPEN_ALONE, DONE, CLOSED_ALONE, TIP_ALONE, MISSING),
    levels=((PlannedStory(story=PLANNED, level=1, bases={"s1": "m7/a1"}, tip="m7/s1"),),),
    roots={"S": TIP, "J": MERGED, "D": TIP, "C": MERGED, "T": TIP},
    tips={},
    rows={},
)


@pytest.mark.parametrize("story, takes", [
    pytest.param(PLANNED, True, id="a planned story"),
    pytest.param(OPEN_ALONE, True, id="an open subtask-less story on a merged root"),
    pytest.param(DONE, False, id="a done story"),
    pytest.param(CLOSED_ALONE, False, id="a closed subtask-less story on a merged root"),
    pytest.param(TIP_ALONE, False, id="an open subtask-less story on a tip root"),
])
def test_takes_a_slot(story, takes):
    assert takes_a_slot(story, PLAN) is takes


def test_a_story_missing_from_the_roots_raises_key_error():
    with pytest.raises(KeyError):
        takes_a_slot(MISSING, PLAN)
