import pytest

from tests.modules.runs.builders import a_milestone_run
from unlit.modules.runs.application.logic.relaunch_command import relaunch_command, with_run_flags
from unlit.modules.runs.domain.models import RunConfig


@pytest.mark.parametrize("workflow, story_id, command", [
    pytest.param("task", None, "unlit run --card", id="task"),
    pytest.param("milestone", None, "unlit run --milestone", id="milestone"),
    pytest.param("milestone", "s1", "unlit run --story", id="story"),
])
def test_relaunch_command(workflow, story_id, command):
    run = a_milestone_run("r1", workflow=workflow).model_copy(update={"config": RunConfig(story_id=story_id)})

    assert relaunch_command(run) == command


@pytest.mark.parametrize("prefix, base, command", [
    pytest.param("m9", "main", "unlit run --card c1 --branch-prefix m9 --base-branch main", id="both"),
    pytest.param("m9", None, "unlit run --card c1 --branch-prefix m9", id="no base"),
    pytest.param(None, None, "unlit run --card c1", id="neither"),
    pytest.param("m9", "a;b", "unlit run --card c1 --branch-prefix m9 --base-branch 'a;b'", id="a name the shell would split"),
])
def test_with_run_flags(prefix, base, command):
    assert with_run_flags("unlit run --card c1", prefix, base) == command
