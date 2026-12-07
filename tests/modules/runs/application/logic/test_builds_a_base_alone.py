import pytest

from tests.modules.runs.builders import a_story_plan, a_subtask_plan
from unlit.modules.runs.application.logic.builds_a_base_alone import builds_a_base_alone
from unlit.modules.runs.domain.stack import RootPlan

MERGED = RootPlan(kind="merged", branch="m7/base-j", blockers=("a", "b"))
TIP = RootPlan(kind="tip", branch="m7/a-tip", blockers=("a",))
BASE = RootPlan(kind="base", branch="main", blockers=())


def a_subtask_less(status: str = "todo"):
    return a_story_plan("j", ["a", "b"], status, [])


@pytest.mark.parametrize("story, root_plan, expected", [
    pytest.param(a_subtask_less(), MERGED, True, id="an open subtask-less story on a merged root"),
    pytest.param(a_subtask_less("done"), MERGED, False, id="a done one"),
    pytest.param(a_subtask_less("Done"), MERGED, False, id="a Done one, any case"),
    pytest.param(a_subtask_less("merged"), MERGED, False, id="a merged one"),
    pytest.param(a_subtask_less("canceled"), MERGED, True, id="a canceled one still builds"),
    pytest.param(a_story_plan("j", ["a", "b"], "todo", [a_subtask_plan("j1")]), MERGED, False, id="one with a subtask"),
    pytest.param(a_story_plan("j", ["a", "b"], "todo", [a_subtask_plan("j1", "done"), a_subtask_plan("j2", "done")]),
                 MERGED, False, id="one whose every subtask is done"),
    pytest.param(a_subtask_less(), TIP, False, id="one on a tip root"),
    pytest.param(a_subtask_less(), BASE, False, id="one on a base root"),
])
def test_builds_a_base_alone(story, root_plan, expected):
    assert builds_a_base_alone(story, root_plan) is expected
