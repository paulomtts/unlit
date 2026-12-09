"""Integration: the declared workflows, each with its name, current digest and agent phases, through the controller."""

from tests.modules.workflow.application.helpers import declared, walk_parts
from unlit.modules.workflow.application.logic.agent_phase_names import agent_phase_names
from unlit.modules.workflow.contract import DescribeWorkflows, WorkflowDescription, WorkflowsDescribed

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
