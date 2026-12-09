"""Integration: the declared workflows, each with its name, current digest and agent phases, through the controller."""

import pytest

from tests.modules.workflow.application.helpers import declared, walk_parts
from unlit.modules.workflow.application.logic.agent_phase_names import agent_phase_names
from unlit.modules.workflow.contract import (
    DeclarationProblem,
    DescribeWorkflows,
    TaskEditsRefused,
    WorkflowDescription,
    WorkflowsDescribed,
)

TASK_AGENTS = ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review")


def test_the_task_then_the_integrate_workflow_with_their_digests_and_agent_phases() -> None:
    service = declared().service
    task, integrate = service.task(), service.integrate()
    described = walk_parts().controller.describe_workflows(DescribeWorkflows())
    assert described == WorkflowsDescribed((
        WorkflowDescription("task", task.digest(), TASK_AGENTS),
        WorkflowDescription("integrate", integrate.digest(), agent_phase_names(integrate)),
    ))


def test_the_integrate_workflow_dispatches_the_resolver() -> None:
    described = walk_parts().controller.describe_workflows(DescribeWorkflows())
    assert described.workflows[1].agent_phases == ("resolve",)


def test_with_a_cap_the_checked_task_integrate_then_repair() -> None:
    service = declared().service
    described = walk_parts().controller.describe_workflows(DescribeWorkflows(max_fixes=2))
    assert described == WorkflowsDescribed((
        WorkflowDescription("task", service.task(2).digest(), TASK_AGENTS + ("fix",)),
        WorkflowDescription("integrate", service.integrate().digest(), ("resolve",)),
        WorkflowDescription("repair", service.repair(2).digest(), ("fix",)),
    ))


def test_without_a_cap_the_command_is_today_s() -> None:
    assert DescribeWorkflows() == DescribeWorkflows(max_fixes=None)


QUICK = {"remove": ["spec", "validate_spec", "plan", "validate_plan"]}


def test_no_flow_is_today_s_answer() -> None:
    service = declared().service
    controller = walk_parts().controller

    assert DescribeWorkflows() == DescribeWorkflows(max_fixes=None, task_edits=None)
    assert controller.describe_workflows(DescribeWorkflows(task_edits=None)) == WorkflowsDescribed((
        WorkflowDescription("task", service.task().digest(), TASK_AGENTS),
        WorkflowDescription("integrate", service.integrate().digest(), ("resolve",)),
    ))
    assert controller.describe_workflows(DescribeWorkflows(2, None)) == controller.describe_workflows(
        DescribeWorkflows(max_fixes=2))


def test_a_flow_is_described_with_its_task() -> None:
    service = declared().service
    controller = walk_parts().controller

    plain = controller.describe_workflows(DescribeWorkflows(task_edits=QUICK))
    checked = controller.describe_workflows(DescribeWorkflows(max_fixes=2, task_edits=QUICK))

    assert plain == WorkflowsDescribed((
        WorkflowDescription("task", service.task(None, QUICK).digest(), ("explore", "implement", "review")),
        WorkflowDescription("integrate", service.integrate().digest(), ("resolve",)),
    ))
    assert checked == WorkflowsDescribed((
        WorkflowDescription("task", service.task(2, QUICK).digest(), ("explore", "implement", "review", "fix")),
        WorkflowDescription("integrate", service.integrate().digest(), ("resolve",)),
        WorkflowDescription("repair", service.repair(2, QUICK).digest(), ("fix",)),
    ))


def test_a_flow_with_an_own_agent_step_describes_it() -> None:
    edits = {"step": {"audit": {"prompt": {"path": ".unlit/prompts/audit.md", "text": "Audit."}, "after": "review"}}}

    described = walk_parts().controller.describe_workflows(DescribeWorkflows(task_edits=edits))

    assert described.workflows[0].agent_phases == TASK_AGENTS + ("audit",)


REFUSED = [
    pytest.param({"steps": ["worktree"]}, DescribeWorkflows(task_edits={"steps": ["worktree"]}),
                 TaskEditsRefused((DeclarationProblem("steps[0]", "'worktree' is placed by the engine and is not written"),)),
                 id="a flow writing an engine step is refused"),
    pytest.param({"steps": ["validate_plan"]}, DescribeWorkflows(2, {"steps": ["validate_plan"]}),
                 TaskEditsRefused((DeclarationProblem("steps[0]", "'validate_plan' needs the step 'plan' before it"),)),
                 id="a checked description of a flow missing a needed step is refused"),
]


@pytest.mark.parametrize("given, when, then", REFUSED)
def test_a_flow_that_does_not_resolve_is_refused(given, when, then) -> None:
    assert walk_parts().controller.describe_workflows(when) == then
