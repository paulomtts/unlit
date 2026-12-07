from datetime import timedelta
from operator import methodcaller
from pathlib import Path

import pytest

from tests.modules.workflow.application.services.declared_workflows import (
    CountingRoleFiles,
    UnreadableRoleFiles,
    declared,
    role_files,
)
from unlit.modules.workflow.application.logic.agent_phase_names import agent_phase_names
from unlit.modules.workflow.application.logic.agent_timeout import LAUNCHER_TIMEOUT, agent_timeout
from unlit.modules.workflow.application.services.declared_workflows_service import DeclaredWorkflowsService
from unlit.modules.workflow.domain.errors import RoleBundleError, WorkflowError
from unlit.modules.workflow.domain.phases import AgentPhase, Goto, Workflow

SHIPPED = ["coder", "explorer", "plan_critic", "planner", "resolver", "reviewer", "spec_author", "spec_critic"]
BROKEN_EXPLORER = RoleBundleError("system.md is empty", role="explorer", path=Path("explorer/system.md"))
BROKEN_RESOLVER = RoleBundleError("system.md is empty", role="resolver", path=Path("resolver/system.md"))
BROKEN_CODER = RoleBundleError("policy.toml is missing", role="coder", path=Path("coder/policy.toml"))


def agent_timeouts(workflow: Workflow) -> dict[str, timedelta]:
    return {phase.name: phase.timeout for phase in workflow.phases if isinstance(phase, AgentPhase)}


def probe(*inputs: str, timeout: timedelta = agent_timeout(20)) -> Workflow:
    """A one-phase workflow: an agent phase `probe` of the role `coder`, reading `inputs`, with `timeout`."""
    return Workflow("probe", (AgentPhase("probe", role="coder", inputs=inputs, result=None, timeout=timeout),))


def refusal(service: DeclaredWorkflowsService, workflow: Workflow) -> str | None:
    """The text of the `WorkflowError` `service.check(workflow)` raises, or `None` when it passes."""
    try:
        service.check(workflow)
    except WorkflowError as error:
        return str(error)
    return None


def test_both_workflows_pass_the_check():
    service = declared().service
    assert service.check(service.task()) is None
    assert service.check(service.integrate()) is None


def test_the_task_agent_timeouts_are_the_chosen_values_floored_above_the_launcher():
    assert agent_timeouts(declared().service.task()) == {
        "explore": timedelta(minutes=35),
        "spec": timedelta(minutes=35),
        "validate_spec": timedelta(minutes=35),
        "plan": timedelta(minutes=35),
        "validate_plan": timedelta(minutes=35),
        "implement": timedelta(minutes=90),
        "review": timedelta(minutes=45),
    }


def test_the_integrate_agent_timeout_is_floored_above_the_launcher():
    assert agent_timeouts(declared().service.integrate()) == {"resolve": timedelta(minutes=35)}


def test_each_validation_phase_names_its_own_critic():
    task = declared().service.task()
    assert task.phase("validate_spec").role == "spec_critic"
    assert task.phase("validate_plan").role == "plan_critic"


def test_task_critics_loop_back_once():
    task = declared().service.task()
    agents = [phase for phase in task.phases if isinstance(phase, AgentPhase)]
    assert task.phase("validate_spec").on_fail == Goto("spec", 1)
    assert task.phase("validate_plan").on_fail == Goto("plan", 1)
    assert task.phase("review").on_fail is None
    assert {phase.name for phase in agents if phase.on_fail is not None} == {"validate_spec", "validate_plan"}
    assert {phase.name for phase in agents if "feedback" in phase.inputs} == {"spec", "plan"}
    assert task.phase("spec").inputs == ("card", "explore", "spec_path", "feedback")
    assert task.phase("plan").inputs == ("spec_path", "plan_path", "feedback")


def test_integrate_declares_no_loop_and_no_feedback():
    agents = [phase for phase in declared().service.integrate().phases if isinstance(phase, AgentPhase)]
    assert [phase.on_fail for phase in agents] == [None]
    assert ["feedback" in phase.inputs for phase in agents] == [False]


@pytest.mark.parametrize("held, build, phase, role, reason", [
    pytest.param(dict(explorer=None), methodcaller("task"), "explore", "explorer", "no such role bundle",
                 id="an explorer missing from the role files is refused at explore"),
    pytest.param(dict(resolver=None), methodcaller("integrate"), "resolve", "resolver", "no such role bundle",
                 id="a resolver missing from the role files is refused at resolve"),
    pytest.param(dict(explorer=BROKEN_EXPLORER), methodcaller("task"), "explore", "explorer", "system.md is empty",
                 id="an explorer whose bundle does not load is refused at explore"),
    pytest.param(dict(resolver=BROKEN_RESOLVER), methodcaller("integrate"), "resolve", "resolver", "system.md is empty",
                 id="a resolver whose bundle does not load is refused at resolve"),
    pytest.param(dict(coder=BROKEN_CODER, explorer=None), methodcaller("task"), "explore", "explorer", "no such role bundle",
                 id="of two roles that do not load the one of the earlier phase is named"),
])
def test_a_role_that_does_not_load_is_refused(held, build, phase, role, reason):
    service = declared(role_files(**held)).service
    with pytest.raises(WorkflowError) as caught:
        service.check(build(service))
    cause = caught.value.__cause__
    assert (caught.value.phase, type(cause), cause.role, cause.reason) == (phase, RoleBundleError, role, reason)


def test_a_held_bundle_error_is_the_refusals_cause_itself():
    service = declared(role_files(explorer=BROKEN_EXPLORER)).service
    with pytest.raises(WorkflowError) as caught:
        service.check(service.task())
    assert caught.value.__cause__ is BROKEN_EXPLORER


def test_a_role_files_failure_that_is_no_bundle_error_propagates_unchanged():
    service = declared(UnreadableRoleFiles()).service
    with pytest.raises(PermissionError) as caught:
        service.check(service.task())
    assert caught.value.filename == "explorer"


def test_each_distinct_role_is_loaded_once_in_declared_order():
    roles = CountingRoleFiles()
    service = declared(roles).service
    service.check(service.task())
    service.check(Workflow("shared", (AgentPhase("a", role="coder", inputs=(), result=None, timeout=agent_timeout(20)),
                                      AgentPhase("b", role="coder", inputs=(), result=None, timeout=agent_timeout(20)))))
    service.check(Workflow("steps only", (service.task().phase("verify"),)))
    assert roles.loaded == ["explorer", "spec_author", "spec_critic", "planner", "plan_critic", "coder", "reviewer", "coder"]


@pytest.mark.parametrize("inputs, refused", [
    pytest.param(("nonsense",), "phase 'probe': input 'nonsense' has no resolver and no earlier phase",
                 id="an input the resolver table does not hold is refused naming the phase"),
    pytest.param(("merge_tip",), None, id="merge_tip which only the real resolver table holds passes"),
])
def test_the_real_resolver_table_is_checked(inputs, refused):
    assert refusal(declared().service, probe(*inputs)) == refused


@pytest.mark.parametrize("timeout, refused", [
    pytest.param(LAUNCHER_TIMEOUT, "phase 'probe': timeout 0:30:00 must exceed the launcher timeout 0:30:00",
                 id="a timeout equal to the launcher timeout is refused"),
    pytest.param(LAUNCHER_TIMEOUT + timedelta(seconds=1), None, id="a timeout one second above the launcher timeout passes"),
])
def test_a_timeout_at_the_launcher_timeout_is_refused(timeout, refused):
    assert refusal(declared().service, probe("card", timeout=timeout)) == refused


def test_the_declared_roles_are_the_eight_shipped_roles():
    service = declared().service
    phases = service.task().phases + service.integrate().phases
    assert sorted({phase.role for phase in phases if isinstance(phase, AgentPhase)}) == SHIPPED


def test_two_builds_are_equal_and_the_digest_does_not_depend_on_the_instances():
    first, second = declared().service, declared().service
    assert first.task() == first.task()
    assert first.integrate() == first.integrate()
    assert first.task() != second.task()
    assert first.task().digest() == second.task().digest()
    assert first.integrate().digest() == second.integrate().digest()
    assert first.task().digest() != first.integrate().digest()


def test_the_agent_phase_names_are_the_declared_workflows_agent_phases():
    service = declared().service
    task = ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review")

    assert (
        agent_phase_names(service.task()),
        agent_phase_names(service.task(), service.integrate()),
        agent_phase_names(service.task(), service.task()),
        "worktree" in service.task().phase_names,
    ) == (task, (*task, "resolve"), task, True)
