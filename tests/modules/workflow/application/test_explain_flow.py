"""Integration: one flow of a repository profile explained, through the controller over the fakes."""

import pytest

from tests.modules.workflow.application.helpers import walk_parts
from unlit.modules.workflow.contract import DeclarationProblem, ExplainFlow, ExplainTask, FlowsRefused, TaskExplained, UnknownFlow

TASK = {"name": "task", "remove": ["validate_plan"]}
QUICK = {"name": "quick", "remove": ["plan"]}
FIXED = {"name": "task", "step": {"fix": {"model": "claude-opus-5-5"}}}
FLOWS = {"task": TASK, "quick": QUICK, "fast": {"name": "fast", "remove": ["spec"]}}


def test_a_named_flow_is_task_explained_as_its_task():
    controller = walk_parts().controller

    answer = controller.explain_flow(ExplainFlow("quick", FLOWS))

    assert (isinstance(answer, TaskExplained), answer) == (True, controller.explain_task(ExplainTask(task_edits=QUICK)))


@pytest.mark.parametrize("flows, asked, same_as", [
    pytest.param({}, ExplainFlow("task", {}), ExplainTask(), id="task the profile does not write is the bundled task"),
    pytest.param(FLOWS, ExplainFlow("task", FLOWS, max_fixes=3), ExplainTask(max_fixes=3, task_edits=TASK),
                 id="the fix cap checks the flow"),
    pytest.param({"task": FIXED}, ExplainFlow("task", {"task": FIXED}, max_fixes=2),
                 ExplainTask(max_fixes=2, task_edits=FIXED), id="a flow only a checked task accepts"),
])
def test_a_flow_is_explained_as_its_task(flows, asked, same_as):
    controller = walk_parts().controller

    assert asked.flows == flows
    assert controller.explain_flow(asked) == controller.explain_task(same_as)


@pytest.mark.parametrize("given, when, then", [
    pytest.param(FLOWS, ExplainFlow("nope", FLOWS), UnknownFlow("nope", ("fast", "quick", "task")),
                 id="an unknown flow names the profile's flows, sorted"),
    pytest.param({}, ExplainFlow("nope", {}), UnknownFlow("nope", ()), id="an unknown flow of a profile with none"),
    pytest.param({"task": FIXED}, ExplainFlow("task", {"task": FIXED}), FlowsRefused((
        DeclarationProblem("workflow.task.step.fix", "is not a step of this flow"),
    )), id="a refused flow keys its problems as the profile names them"),
])
def test_explain_flow_refuses(given, when, then):
    assert when.flows == given
    assert walk_parts().controller.explain_flow(when) == then
