from collections.abc import Callable

import pytest

from tests.modules.runs.builders import a_milestone_run
from unlit.modules.runs.application.logic.resume_refusals import (
    refuse_canceled,
    refuse_ended_task_run,
    refuse_unresumable_workflow,
    unresolved_workflow,
)
from unlit.modules.runs.domain.errors import CheckpointMismatchError, InvalidWorkflowError, NotResumableError
from unlit.modules.runs.domain.models import Run, RunConfig

CANCELED = "run r1 was canceled; start new work with `unlit run --milestone`"
CANCELED_CARD = "run r1 was canceled; start new work with `unlit run --card`"
CANCELED_STORY = "run r1 was canceled; start new work with `unlit run --story`"


def refusal(rule: Callable[[Run], None], run: Run) -> str | None:
    try:
        rule(run)
    except NotResumableError as error:
        return str(error)
    return None


@pytest.mark.parametrize("run, answer", [
    pytest.param(a_milestone_run("r1", status="canceled"), CANCELED, id="canceled"),
    pytest.param(a_milestone_run("r1", status="stopped").model_copy(update={"status": "cancelled"}), CANCELED,
                 id="cancelled"),
    pytest.param(a_milestone_run("r1", status="canceled", workflow="task"), CANCELED_CARD, id="task-run"),
    pytest.param(a_milestone_run("r1", status="canceled").model_copy(update={"config": RunConfig(story_id="s1")}),
                 CANCELED_STORY, id="story-run"),
    pytest.param(a_milestone_run("r1", status="stopped"), None, id="stopped"),
])
def test_refuse_canceled(run, answer):
    assert refusal(refuse_canceled, run) == answer


@pytest.mark.parametrize("workflow, answer", [
    pytest.param("task", None, id="task"),
    pytest.param("milestone", None, id="milestone"),
    pytest.param(
        "integrate", "run 'r1' records workflow 'integrate', and `resume` continues only 'task' and 'milestone' runs",
        id="integrate",
    ),
])
def test_refuse_unresumable_workflow(workflow, answer):
    assert refusal(refuse_unresumable_workflow, a_milestone_run("r1", status="stopped", workflow=workflow)) == answer


@pytest.mark.parametrize("run, answer", [
    pytest.param(a_milestone_run("r1", status="canceled", workflow="task"), CANCELED_CARD, id="canceled"),
    pytest.param(
        a_milestone_run("r1", status="done", workflow="task"),
        "run r1 finished; start new work with `unlit run --card`",
        id="done",
    ),
    pytest.param(a_milestone_run("r1", status="stopped", workflow="task"), None, id="stopped"),
])
def test_refuse_ended_task_run(run, answer):
    assert refusal(refuse_ended_task_run, run) == answer



@pytest.mark.parametrize("workflow, story_id, command", [
    pytest.param("task", None, "unlit run --card", id="task"),
    pytest.param("milestone", None, "unlit run --milestone", id="milestone"),
    pytest.param("milestone", "s1", "unlit run --story", id="story"),
])
def test_unresolved_workflow(workflow, story_id, command):
    run = a_milestone_run("r1", workflow=workflow).model_copy(update={"config": RunConfig(story_id=story_id)})
    error = InvalidWorkflowError((("add[0].step", "names no step"), ("", "phase 'x': bad")))

    refusal = unresolved_workflow(run, error)

    assert (type(refusal), str(refusal)) == (
        CheckpointMismatchError,
        "the workflow run 'r1' recorded no longer resolves (add[0].step: names no step; phase 'x': bad); start new"
        f" work with {command}",
    )
