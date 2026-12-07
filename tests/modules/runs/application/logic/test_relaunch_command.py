import pytest

from tests.modules.runs.builders import a_milestone_run
from unlit.modules.runs.application.logic.relaunch_command import relaunch_command
from unlit.modules.runs.domain.models import RunConfig


@pytest.mark.parametrize("workflow, story_id, command", [
    pytest.param("task", None, "unlit run --card", id="task"),
    pytest.param("milestone", None, "unlit run --milestone", id="milestone"),
    pytest.param("milestone", "s1", "unlit run --story", id="story"),
])
def test_relaunch_command(workflow, story_id, command):
    run = a_milestone_run("r1", workflow=workflow).model_copy(update={"config": RunConfig(story_id=story_id)})

    assert relaunch_command(run) == command
