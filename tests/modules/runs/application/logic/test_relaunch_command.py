import pytest

from tests.modules.runs.builders import a_milestone_run
from unlit.modules.runs.application.logic.relaunch_command import (
    flow_name,
    no_suite_advice,
    relaunch_command,
    relaunch_with_a_suite,
    with_run_flags,
)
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


@pytest.mark.parametrize("workflow, command", [
    pytest.param("fast", "unlit run --card c1 --branch-prefix m9 --base-branch main --workflow fast", id="a-named-flow"),
    pytest.param("task", "unlit run --card c1 --branch-prefix m9 --base-branch main", id="task-is-no-flag"),
    pytest.param(None, "unlit run --card c1 --branch-prefix m9 --base-branch main", id="no-flow-is-no-flag"),
    pytest.param("a b", "unlit run --card c1 --branch-prefix m9 --base-branch main --workflow 'a b'",
                 id="a-name-the-shell-would-split"),
])
def test_with_run_flags_names_the_workflow(workflow, command):
    assert with_run_flags("unlit run --card c1", "m9", "main", workflow) == command


@pytest.mark.parametrize("task_edits, name", [
    pytest.param(None, None, id="no-document"),
    pytest.param({"name": "fast"}, "fast", id="named"),
    pytest.param({}, None, id="no-name"),
    pytest.param({"name": 3}, None, id="a-name-that-is-not-text"),
])
def test_flow_name(task_edits, name):
    assert flow_name(task_edits) == name


def test_the_suite_relaunch_names_the_workflow_before_the_verify():
    assert (relaunch_with_a_suite("c1", "m9", "main", "fast"), no_suite_advice("c1", "m9", "main", "fast")) == (
        "unlit run --card c1 --branch-prefix m9 --base-branch main --workflow fast --verify <command>",
        "it has no verification suite, and a resume cannot add one to the walk it continues: start it again with"
        " `unlit run --card c1 --branch-prefix m9 --base-branch main --workflow fast --verify <command>`",
    )
