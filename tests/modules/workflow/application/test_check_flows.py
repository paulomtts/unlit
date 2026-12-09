"""Integration: a repository profile's flows judged, through the controller over the fakes."""

import pytest

from tests.modules.workflow.application.helpers import walk_parts
from unlit.modules.workflow.contract import CheckFlows, DeclarationProblem, FlowsChecked, FlowsRefused

TASK = {"name": "task", "remove": ["validate_plan"]}
QUICK = {"name": "quick", "remove": ["nonsense"]}
FAST = {"name": "fast", "steps": ["validate_plan"]}
FIXED = {"task": {"name": "task", "step": {"fix": {"model": "claude-opus-5-5"}}}}
REFUSED = {"quick": QUICK, "task": TASK, "fast": FAST}
NO_STEP = "names no built-in step; they are: explore, spec, validate_spec, plan, validate_plan, implement, review"


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"task": TASK}, CheckFlows({"task": TASK}), FlowsChecked(), id="a flow that resolves"),
    pytest.param(REFUSED, CheckFlows(REFUSED), FlowsRefused((
        DeclarationProblem("workflow.quick.remove[0]", NO_STEP),
        DeclarationProblem("workflow.fast.steps[0]", "'validate_plan' needs the step 'plan' before it"),
    )), id="every refused flow, in the profile's order, keyed as the profile names it"),
    pytest.param(FIXED, CheckFlows(FIXED), FlowsRefused((
        DeclarationProblem("workflow.task.step.fix", "is not a step of this flow"),
    )), id="with no fix cap, fix is no step"),
    pytest.param(FIXED, CheckFlows(FIXED, max_fixes=2), FlowsChecked(), id="with a fix cap, the checked flow has fix"),
])
def test_check_flows(given, when, then):
    assert when.flows == given
    assert walk_parts().controller.check_flows(when) == then
