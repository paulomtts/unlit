import copy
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
from unlit.modules.workflow.application.logic.check_gates import check_is_clean, no_findings_gate
from unlit.modules.workflow.application.logic.gates import (
    plan_hash_gate_adapter,
    review_blockers_gate,
    review_commits_gate,
    step_ok_gate,
)
from unlit.modules.workflow.application.logic.registry_names import GATES, PREDICATES, RESULTS
from unlit.modules.workflow.application.services.declared_workflows_service import DeclaredWorkflowsService
from unlit.modules.workflow.domain.declaration import DeclarationProblem, LeftOut, StepEntry
from unlit.modules.workflow.domain.errors import RoleBundleError, WorkflowDeclarationError, WorkflowError
from unlit.modules.workflow.domain.phases import AgentPhase, Goto, Step, Workflow
from unlit.modules.workflow.domain.results import CriticResult, FixResult, StepResult

SHIPPED = ["coder", "explorer", "plan_critic", "planner", "resolver", "reviewer", "spec_author", "spec_critic"]
BROKEN_EXPLORER = RoleBundleError("system.md is empty", role="explorer", path=Path("explorer/system.md"))
BROKEN_RESOLVER = RoleBundleError("system.md is empty", role="resolver", path=Path("resolver/system.md"))
BROKEN_CODER = RoleBundleError("policy.toml is missing", role="coder", path=Path("coder/policy.toml"))
CHECK_NAMES = {"run_check", "no_findings", "protected_untouched", "fix_committed", "check_is_clean", "fix"}
AGENT_RESULTS = {
    "explore": "explore",
    "spec": "spec",
    "validate_spec": "critic",
    "plan": "plan",
    "validate_plan": "critic",
    "implement": "implement",
    "review": "review",
}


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


def test_the_registry_names_exactly_these():
    registry = declared().service.registry()
    assert sorted(registry.steps) == [
        "commit_documents", "commit_plan", "commit_spec", "ensure_worktree", "find_validated_plan", "mark_validated",
        "run_commands", "run_suite", "set_card_status"]
    assert sorted(registry.gates) == [
        "critic_blockers", "exploration_output", "implement_blocked", "merge_completed", "plan_hash", "review",
        "review_blockers", "review_commits", "stale_branch", "step_ok", "verification", "verification_passed"]
    assert sorted(registry.predicates) == ["has_validated_plan"]
    assert sorted(registry.results) == ["critic", "explore", "implement", "plan", "resolve", "review", "spec", "step"]


def test_a_step_may_be_given_only_these_arguments():
    steps = declared().service.registry().steps
    assert {name: dict(entry.args) for name, entry in steps.items() if entry.args} == {
        "ensure_worktree": {"fast_forward": (True, False)},
        "set_card_status": {"status": ("in_progress", "done")},
    }


def test_every_entry_is_the_code_todays_task_and_integrate_use():
    service = declared().service
    registry = service.registry()
    task, integrate = service.task(), service.integrate()
    steps = registry.steps
    assert steps["ensure_worktree"].run == task.phase("worktree").run
    assert steps["run_suite"].run == task.phase("verify").run
    assert (steps["set_card_status"].run, steps["set_card_status"].run) == (
        task.phase("mark_in_progress").run, task.phase("mark_done").run)
    assert steps["find_validated_plan"].run == task.phase("plan_check").run
    assert steps["mark_validated"].run == task.phase("mark_validated").run
    assert steps["commit_documents"].run == task.phase("docs_commit").run
    assert registry.gates["plan_hash"] is plan_hash_gate_adapter
    assert registry.gates["merge_completed"] == integrate.phase("resolve").gates[0]
    assert registry.predicates["has_validated_plan"] is task.phase("plan_check").when
    assert registry.results["critic"] is CriticResult
    assert all(task.phase(phase).result is registry.results[name] for phase, name in AGENT_RESULTS.items())
    assert integrate.phase("resolve").result is registry.results["resolve"]


def test_with_a_checker_the_registry_also_names_the_check_phases():
    built = declared()
    unchecked, checked, task = built.service.registry(), built.service.registry(checked=True), built.service.task(1)
    assert checked.steps["run_check"] == StepEntry(task.phase("check").run)
    assert checked.steps["run_check"].run == task.phase("recheck").run
    assert checked.steps["run_check"].run == built.checks.run
    assert checked.gates["no_findings"] is no_findings_gate
    assert checked.gates["no_findings"] is task.phase("recheck").gates[0]
    assert (checked.gates["protected_untouched"], checked.gates["fix_committed"]) == task.phase("fix").gates
    assert checked.predicates["check_is_clean"] is check_is_clean
    assert checked.predicates["check_is_clean"] is task.phase("check").when
    assert checked.results["fix"] is FixResult
    assert checked.results["fix"] is task.phase("fix").result
    assert (
        {name: checked.steps[name] for name in unchecked.steps},
        {name: checked.gates[name] for name in unchecked.gates},
        {name: checked.predicates[name] for name in unchecked.predicates},
        {name: checked.results[name] for name in unchecked.results},
    ) == (dict(unchecked.steps), dict(unchecked.gates), dict(unchecked.predicates), dict(unchecked.results))
    assert (
        set(checked.steps) | set(checked.gates) | set(checked.predicates) | set(checked.results)
    ) - (set(unchecked.steps) | set(unchecked.gates) | set(unchecked.predicates) | set(unchecked.results)) == CHECK_NAMES
    assert CHECK_NAMES & (set(unchecked.steps) | set(unchecked.gates) | set(unchecked.predicates) | set(unchecked.results)) == set()


def test_the_registry_names_the_words_a_shortened_flow_needs_and_no_bundled_workflow_uses_them():
    built = declared()
    for registry in (built.service.registry(), built.service.registry(checked=True)):
        assert registry.steps["commit_plan"] == StepEntry(built.docs_commit.commit_plan)
        assert registry.steps["commit_spec"] == StepEntry(built.docs_commit.commit_spec)
        assert registry.steps["run_commands"] == StepEntry(built.verify.run_commands, texts=("step_commands",))
        assert registry.gates["review_commits"] is review_commits_gate
        assert {name: entry.texts for name, entry in registry.steps.items() if entry.texts} == {"run_commands": ("step_commands",)}
    new_runs = (built.docs_commit.commit_plan, built.docs_commit.commit_spec, built.verify.run_commands)
    phases = built.service.task(1).phases + built.service.integrate().phases + built.service.task().phases
    assert [phase.name for phase in phases if isinstance(phase, Step) and phase.run in new_runs] == []
    assert [phase.name for phase in phases if review_commits_gate in phase.gates] == []


def test_each_call_builds_a_new_equal_registry():
    service = declared().service
    first, second = service.registry(), service.registry()
    assert (first == second, first == service.registry(checked=True)) == (True, False)
    assert service.registry(checked=True) == service.registry(checked=True)
    firsts = (first.steps, first.gates, first.predicates, first.results)
    seconds = (second.steps, second.gates, second.predicates, second.results)
    assert [a is b for a, b in zip(firsts, seconds)] == [False, False, False, False]
    assert (first.gates is GATES, first.predicates is PREDICATES, first.results is RESULTS) == (False, False, False)


def test_a_changed_table_does_not_reach_the_next_registry():
    service = declared().service
    handed = service.registry()
    handed.steps["stray"] = StepEntry(check_is_clean)
    handed.gates["stray"] = no_findings_gate
    handed.predicates["stray"] = check_is_clean
    handed.results["stray"] = FixResult
    fresh = service.registry()
    assert [
        "stray" in table
        for table in (fresh.steps, fresh.gates, fresh.predicates, fresh.results, GATES, PREDICATES, RESULTS)
    ] == [False] * 7


def test_two_services_build_registries_apart():
    first, second = declared(), declared()
    theirs = second.service.registry()
    assert first.service.registry() != theirs
    assert theirs.steps["ensure_worktree"].run == second.worktree.ensure
    assert theirs.steps["ensure_worktree"].run != first.worktree.ensure
    assert theirs.gates["merge_completed"] == second.merge_gate.merge_completed_gate


def test_every_gate_predicate_and_result_todays_workflows_use_is_named():
    service = declared().service
    registry = service.registry(checked=True)
    phases = service.task(1).phases + service.integrate().phases
    gates = list(registry.gates.values())
    runs = [entry.run for entry in registry.steps.values()]
    predicates = list(registry.predicates.values())
    results = list(registry.results.values())
    assert [gate for phase in phases for gate in phase.gates if gate not in gates] == []
    assert [phase.name for phase in phases if isinstance(phase, Step) and phase.run not in runs] == []
    assert [phase.name for phase in phases if isinstance(phase, Step) and phase.when is not None and phase.when not in predicates] == []
    assert [phase.name for phase in phases if isinstance(phase, AgentPhase) and phase.result not in results] == []


TASK_DIGEST = "1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62"
INTEGRATE_DIGEST = "cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1"
TASK_1_DIGEST = "a44ba900f077e2b2171be5a802fbbf30bec791b3e0e7e0c2af01d21df3a8725b"
TASK_2_DIGEST = "cb1cd3fdab5f155740e4a183a6fa59c103647f6699e8cfbd418fe613bc40cefc"


def test_the_bundled_task_and_integrate_have_the_digests_they_had_as_literals():
    service = declared().service
    assert (service.task().digest(), service.integrate().digest()) == (TASK_DIGEST, INTEGRATE_DIGEST)


def test_the_checked_task_keeps_its_digests():
    service = declared().service
    assert (service.task(1).digest(), service.task(2).digest()) == (TASK_1_DIGEST, TASK_2_DIGEST)


OWN_PROMPT = "# Security\n\nLook for secrets in the diff.\n"


def own_step(name: str = "security", role: str = "security", prompt: str | None = OWN_PROMPT) -> AgentPhase:
    return AgentPhase(name, role=role, inputs=(), result=None, timeout=agent_timeout(20), prompt=prompt)


def test_check_does_not_load_an_own_step_with_a_prompt():
    roles = CountingRoleFiles()
    service = declared(roles).service

    assert service.check(Workflow("own", (own_step(), own_step("security_again")))) is None
    assert (roles.loaded, roles.listed) == ([], 1)


@pytest.mark.parametrize("phases", [
    pytest.param((own_step(prompt=None),), id="an own step with no prompt"),
    pytest.param((own_step(), own_step("security_again", prompt=None)), id="one of the role's phases has no prompt"),
])
def test_check_still_refuses_a_role_that_is_no_bundle_without_a_prompt(phases):
    roles = CountingRoleFiles()
    service = declared(roles).service

    with pytest.raises(WorkflowError) as caught:
        service.check(Workflow("own", phases))

    cause = caught.value.__cause__
    assert (caught.value.phase, type(cause), cause.role, cause.reason, roles.loaded) == (
        "security", RoleBundleError, "security", "no such role bundle", ["security"])


def test_check_loads_a_bundled_role_with_a_prompt():
    roles = CountingRoleFiles()
    service = declared(roles).service

    assert service.check(Workflow("own", (own_step("implement", role="coder"),))) is None
    assert (roles.loaded, roles.listed) == (["coder"], 1)


QUICK = {"remove": ["spec", "validate_spec", "plan", "validate_plan"]}
SECURITY_PROMPT = {"path": ".unlit/prompts/security_review.md", "text": "Look for secrets in the diff."}
OWNERS = {
    "steps": ["explore", "implement", "security_review"],
    "step": {"security_review": {"prompt": SECURITY_PROMPT, "blocks": True, "on_fail": "implement"}},
}
QUICK_NAMES = ("worktree", "explore", "mark_in_progress", "implement", "review", "verify", "mark_done")
OWNERS_NAMES = ("worktree", "explore", "mark_in_progress", "implement", "security_review", "verify", "mark_done")
PINNED_TASKS = {
    None: "1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62",
    1: "a44ba900f077e2b2171be5a802fbbf30bec791b3e0e7e0c2af01d21df3a8725b",
    2: "cb1cd3fdab5f155740e4a183a6fa59c103647f6699e8cfbd418fe613bc40cefc",
}


def phase_of(workflow: Workflow, name: str) -> Step | AgentPhase:
    """The phase of `workflow` named `name`."""
    return workflow.phases[workflow.phase_names.index(name)]


@pytest.mark.parametrize("max_fixes", [None, 1, 2])
def test_no_flow_and_an_empty_flow_are_the_bundled_task(max_fixes):
    service = declared().service

    built = service.task(max_fixes, {})

    assert built == service.task(max_fixes)
    assert built.digest() == PINNED_TASKS[max_fixes]


def test_the_quick_flow_is_seven_phases():
    built = declared().service.task(None, QUICK)

    assert built.phase_names == QUICK_NAMES
    assert phase_of(built, "review").gates == (review_blockers_gate, review_commits_gate)


def test_the_owners_flow():
    built = declared().service.task(None, OWNERS)

    security = phase_of(built, "security_review")
    assert built.phase_names == OWNERS_NAMES
    assert (security.result, security.gates, security.on_fail, security.prompt, security.notes) == (
        StepResult, (step_ok_gate,), Goto("implement", 1), "Look for secrets in the diff.", ("one_shot",))


def test_a_command_step_runs_its_own_commands():
    built = declared()
    edits = {"step": {"lint": {"run": ["ruff check", "ty check"], "after": "implement"}}}

    lint = phase_of(built.service.task(None, edits), "lint")

    assert (lint.run, lint.args) == (built.verify.run_commands, {"step_commands": ("ruff check", "ty check")})


@pytest.mark.parametrize("edits, roles, problems", [
    pytest.param(
        {"steps": ["validate_plan"], "remove": ["spec"]}, None,
        (DeclarationProblem("steps", "cannot be combined with remove: list the steps, or remove from the built-in ones"),),
        id="a form problem beside a composition one comes alone",
    ),
    pytest.param(
        {"steps": ["validate_plan"]}, None,
        (DeclarationProblem("steps[0]", "'validate_plan' needs the step 'plan' before it"),),
        id="a composition problem comes alone",
    ),
    pytest.param(
        {}, {"coder": BROKEN_CODER},
        (DeclarationProblem(
            "", "phase 'implement': role 'coder' does not load: role 'coder': policy.toml is missing (coder/policy.toml)"
        ),),
        id="the whole workflow's refusal is one problem with no key",
    ),
])
def test_form_problems_come_alone_then_composition_then_the_whole_workflow(edits, roles, problems):
    service = declared(None if roles is None else role_files(**roles)).service

    with pytest.raises(WorkflowDeclarationError) as caught:
        service.task(None, edits)

    assert caught.value.problems == problems
    assert str(caught.value) == "; ".join(
        f"{problem.key}: {problem.message}" if problem.key else problem.message for problem in problems
    )


def test_the_check_refusal_keeps_the_workflow_error_as_its_cause():
    service = declared(role_files(coder=BROKEN_CODER)).service

    with pytest.raises(WorkflowDeclarationError) as caught:
        service.task(None, {})

    assert isinstance(caught.value.__cause__, WorkflowError)
    assert str(caught.value) == str(caught.value.__cause__)


@pytest.mark.parametrize("edits", [["steps"], "steps = []", 3])
def test_a_document_that_is_not_a_table_is_refused(edits):
    with pytest.raises(WorkflowDeclarationError) as caught:
        declared().service.task(None, edits)

    assert caught.value.problems == (DeclarationProblem("", "must be a table"),)


def test_a_role_file_that_cannot_be_read_propagates_with_a_flow():
    with pytest.raises(PermissionError):
        declared(UnreadableRoleFiles()).service.task(None, {})


@pytest.mark.parametrize("name", ["quick", "task", "repair"])
def test_the_workflow_is_named_task_whatever_the_flows_name(name):
    assert declared().service.task(None, {"name": name, **QUICK}).name == "task"


def test_a_checked_run_places_the_check_after_the_last_work_step():
    edits = {"step": {"audit": {"prompt": {"path": ".unlit/prompts/audit.md", "text": "Audit."}, "after": "review"}}}

    built = declared().service.task(2, edits)

    assert built.phase_names[-8:] == ("implement", "review", "audit", "check", "fix", "recheck", "verify", "mark_done")
    assert phase_of(built, "recheck").on_fail == Goto("fix", 1)


def test_the_same_flow_twice_is_one_workflow_and_the_document_is_untouched():
    service = declared().service
    edits = copy.deepcopy(OWNERS)
    before = copy.deepcopy(edits)

    first, second = service.task(2, edits), service.task(2, edits)

    assert first == second
    assert first.digest() == second.digest()
    assert edits == before


def test_repair_takes_the_runs_fixer():
    service = declared().service
    edits = {"step": {"fix": {"model": "opus"}}}

    repaired = service.repair(2, edits)
    task = service.task(2, edits)

    assert repaired == Workflow("repair", (phase_of(task, "fix"), phase_of(task, "recheck")))
    assert phase_of(repaired, "fix").model == "opus"
    assert phase_of(repaired, "recheck").on_fail == Goto("fix", 1)


@pytest.mark.parametrize("max_fixes, digest", [
    (1, "1c15a10dd1f45ce8ffcc4cbb45e011f8e3fb148242bb4be0963e5c4c6eac2cbc"),
    (2, "17e83a271bc2d69e3be1dd4fec0df044c32dde92517448fb2742bceabe41c82c"),
])
def test_repair_of_the_empty_flow_is_the_bundled_repair(max_fixes, digest):
    service = declared().service

    repaired = service.repair(max_fixes, {})

    assert repaired == service.repair(max_fixes)
    assert repaired.digest() == digest


def test_a_cap_of_one_gives_a_flows_recheck_no_loop():
    service = declared().service

    assert phase_of(service.task(1, OWNERS), "recheck").on_fail is None
    assert phase_of(service.repair(1, OWNERS), "recheck").on_fail is None


@pytest.mark.parametrize("max_fixes", [None, 2])
def test_explain_with_no_edits_is_the_plan_of_the_empty_flow(max_fixes):
    service = declared(UnreadableRoleFiles()).service

    workflow, plan = service.explain(max_fixes, None)

    assert workflow == service.task(max_fixes)
    assert tuple(table["name"] for table in plan.tables) == workflow.phase_names
    assert (plan.left_out, plan.warnings) == ((), ())


def test_explain_with_a_flow_is_its_task_and_its_plan():
    service = declared().service

    workflow, plan = service.explain(2, OWNERS)

    assert workflow == service.task(2, OWNERS)
    assert tuple(table["name"] for table in plan.tables) == workflow.phase_names


def test_explain_answers_what_compose_flow_leaves_out_and_warns():
    service = declared().service

    _, left = service.explain(None, {"remove": ["spec", "plan"]})
    _, unverified = service.explain(None, {"verify": False})

    assert left.left_out == (LeftOut("validate_spec", "spec"), LeftOut("validate_plan", "plan"))
    assert unverified.warnings == ("no verification: this flow has no verify step, so no suite runs on a subtask",)


def test_explain_raises_what_task_raises():
    with pytest.raises(WorkflowDeclarationError) as caught:
        declared().service.explain(None, {"steps": ["validate_plan"]})

    assert caught.value.problems == (DeclarationProblem("steps[0]", "'validate_plan' needs the step 'plan' before it"),)


def test_describe_with_a_flow_describes_its_task_and_repair():
    service = declared().service

    described = service.describe(2, OWNERS)

    assert [(each.name, each.digest) for each in described] == [
        ("task", service.task(2, OWNERS).digest()),
        ("integrate", service.integrate().digest()),
        ("repair", service.repair(2, OWNERS).digest()),
    ]
    assert "security_review" in described[0].agent_phases


@pytest.mark.parametrize("max_fixes", [None, 2])
def test_describe_with_no_flow_is_todays(max_fixes):
    service = declared().service

    assert service.describe(max_fixes, None) == service.describe(max_fixes)


def test_describe_raises_what_task_raises():
    with pytest.raises(WorkflowDeclarationError) as caught:
        declared().service.describe(None, ["steps"])

    assert caught.value.problems == (DeclarationProblem("", "must be a table"),)
