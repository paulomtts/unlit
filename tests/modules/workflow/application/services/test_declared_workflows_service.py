"""Integration: `DeclaredWorkflowsService` as `bootstrap/` builds it over a wired program, its role files the real
bundles that ship with `unlit`, seen through `Loads` where a test reads which roles were asked for."""

import copy
from dataclasses import replace
from datetime import timedelta

import pytest

from tests.modules.workflow.application.wired import Declared, declared_parts, wired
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
from unlit.modules.workflow.application.ports.role_files import RoleFiles
from unlit.modules.workflow.application.services.declared_workflows_service import DeclaredWorkflowsService
from unlit.modules.workflow.domain.declaration import DeclarationProblem, LeftOut, StepEntry
from unlit.modules.workflow.domain.errors import RoleBundleError, WorkflowDeclarationError, WorkflowError
from unlit.modules.workflow.domain.phases import AgentPhase, Goto, Step, Workflow
from unlit.modules.workflow.domain.results import CriticResult, FixResult, StepResult
from unlit.modules.workflow.domain.roles import RoleBundle

SHIPPED = ["coder", "explorer", "plan_critic", "planner", "resolver", "reviewer", "spec_author", "spec_critic"]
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


class Loads:
    """The real role files of a wired program as the service sees them: `loaded` holds each role name `load` was asked
    for, in order, `listed` how many times `names` was asked, and `raised` each `RoleBundleError` a load raised, the
    very instance, before it reaches the caller. It answers what the real role files answer."""

    def __init__(self, roles: RoleFiles) -> None:
        self.roles = roles
        self.loaded: list[str] = []
        self.listed = 0
        self.raised: list[RoleBundleError] = []

    def names(self) -> list[str]:
        self.listed += 1
        return self.roles.names()

    def load(self, name: str) -> RoleBundle:
        self.loaded.append(name)
        try:
            return self.roles.load(name)
        except RoleBundleError as error:
            self.raised.append(error)
            raise


def declared() -> Declared:
    """The declared workflows of a new wired program, with the services their steps and gates are bound to."""
    return declared_parts(wired())


def watched() -> tuple[DeclaredWorkflowsService, Loads]:
    """The declared workflows service of a new wired program over its real role files seen through `Loads`, and the
    `Loads`."""
    w = wired()
    parts = declared_parts(w)
    roles = Loads(w.app.ports.workflow.roles)
    service = DeclaredWorkflowsService(
        parts.worktree, parts.plan_check, parts.docs_commit, parts.rollup, parts.verify, parts.merge_gate, parts.checks,
        roles,
    )
    return service, roles


def agent_timeouts(workflow: Workflow) -> dict[str, timedelta]:
    return {phase.name: phase.timeout for phase in workflow.phases if isinstance(phase, AgentPhase)}


def probe(*inputs: str, timeout: timedelta = agent_timeout(20)) -> Workflow:
    """A one-phase workflow: an agent phase `probe` of the role `coder`, reading `inputs`, with `timeout`."""
    return Workflow("probe", (AgentPhase("probe", role="coder", inputs=inputs, result=None, timeout=timeout),))


def on_roles(*named: tuple[str, str]) -> Workflow:
    """A workflow of one agent phase per `(phase, role)` of `named`, in order, each reading nothing and with no prompt."""
    return Workflow("roles", tuple(
        AgentPhase(phase, role=role, inputs=(), result=None, timeout=agent_timeout(20)) for phase, role in named
    ))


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


@pytest.mark.parametrize("named, phase, role, reason", [
    pytest.param((("first", "zeta"), ("second", "alpha")), "first", "zeta", "no such role bundle",
                 id="of two roles that do not load the one of the earlier phase is named"),
])
def test_a_role_that_does_not_load_is_refused(named, phase, role, reason):
    service, roles = watched()
    with pytest.raises(WorkflowError) as caught:
        service.check(on_roles(*named))
    cause = caught.value.__cause__
    assert (caught.value.phase, type(cause), cause.role, cause.reason) == (phase, RoleBundleError, role, reason)
    assert roles.loaded == [each for _, each in named]


def test_a_held_bundle_error_is_the_refusals_cause_itself():
    service, roles = watched()
    with pytest.raises(WorkflowError) as caught:
        service.check(on_roles(("explore", "ghost")))
    assert len(roles.raised) == 1
    assert caught.value.__cause__ is roles.raised[0]


def test_each_distinct_role_is_loaded_once_in_declared_order():
    service, roles = watched()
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
        assert registry.steps["run_commands"] == StepEntry(
            built.verify.run_commands, texts=("step_commands",), heavy=True)
        assert {name for name, entry in registry.steps.items() if entry.heavy} == {"run_suite", "run_commands"}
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


OWN_PROMPT = "# Security\n\nLook for secrets in the diff.\n"


def own_step(name: str = "security", role: str = "security", prompt: str | None = OWN_PROMPT) -> AgentPhase:
    return AgentPhase(name, role=role, inputs=(), result=None, timeout=agent_timeout(20), prompt=prompt)


def test_check_does_not_load_an_own_step_with_a_prompt():
    service, roles = watched()

    assert service.check(Workflow("own", (own_step(), own_step("security_again")))) is None
    assert (roles.loaded, roles.listed) == ([], 1)


@pytest.mark.parametrize("phases", [
    pytest.param((own_step(prompt=None),), id="an own step with no prompt"),
    pytest.param((own_step(), own_step("security_again", prompt=None)), id="one of the role's phases has no prompt"),
])
def test_check_still_refuses_a_role_that_is_no_bundle_without_a_prompt(phases):
    service, roles = watched()

    with pytest.raises(WorkflowError) as caught:
        service.check(Workflow("own", phases))

    cause = caught.value.__cause__
    assert (caught.value.phase, type(cause), cause.role, cause.reason, roles.loaded) == (
        "security", RoleBundleError, "security", "no such role bundle", ["security"])


def test_check_loads_a_bundled_role_with_a_prompt():
    service, roles = watched()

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


def phase_of(workflow: Workflow, name: str) -> Step | AgentPhase:
    """The phase of `workflow` named `name`."""
    return workflow.phases[workflow.phase_names.index(name)]


@pytest.mark.parametrize("max_fixes", [None, 1, 2])
def test_no_flow_and_an_empty_flow_are_the_bundled_task(max_fixes):
    service = declared().service

    built = service.task(max_fixes, {})

    assert (built, built.digest()) == (service.task(max_fixes), service.task(max_fixes).digest())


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


def heavy_names(workflow: Workflow) -> set[str]:
    return {phase.name for phase in workflow.phases if isinstance(phase, Step) and phase.heavy}


def test_verify_and_a_command_step_are_heavy_and_no_other_step_is():
    service = declared().service
    edits = {"step": {"lint": {"run": ["ruff check", "ty check"], "after": "implement"}}}

    assert heavy_names(service.task()) == {"verify"}
    assert heavy_names(service.integrate()) == {"verify"}
    assert heavy_names(service.task(None, edits)) == {"lint", "verify"}
    assert heavy_names(service.task(1)) == {"verify"}
    assert heavy_names(service.repair(1)) == set()


@pytest.mark.parametrize("edits, problems", [
    pytest.param(
        {"steps": ["validate_plan"], "remove": ["spec"]},
        (DeclarationProblem("steps", "cannot be combined with remove: list the steps, or remove from the built-in ones"),),
        id="a form problem beside a composition one comes alone",
    ),
    pytest.param(
        {"steps": ["validate_plan"]},
        (DeclarationProblem("steps[0]", "'validate_plan' needs the step 'plan' before it"),),
        id="a composition problem comes alone",
    ),
])
def test_form_problems_come_alone_then_composition_then_the_whole_workflow(edits, problems):
    service = declared().service

    with pytest.raises(WorkflowDeclarationError) as caught:
        service.task(None, edits)

    assert caught.value.problems == problems
    assert str(caught.value) == "; ".join(
        f"{problem.key}: {problem.message}" if problem.key else problem.message for problem in problems
    )


@pytest.mark.parametrize("edits", [["steps"], "steps = []", 3])
def test_a_document_that_is_not_a_table_is_refused(edits):
    with pytest.raises(WorkflowDeclarationError) as caught:
        declared().service.task(None, edits)

    assert caught.value.problems == (DeclarationProblem("", "must be a table"),)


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


def test_repair_cuts_the_plan_hash_an_own_fix_prompt_reads_in_task():
    service = declared().service
    edits = {"step": {"fix": {"prompt": {"path": ".unlit/prompts/fix.md", "text": "Fix what the check found."}}}}

    task_fix = phase_of(service.task(2, edits), "fix")
    repair_fix = phase_of(service.repair(2, edits), "fix")

    assert ("plan_hash" in task_fix.inputs, "trailer" in task_fix.notes) == (True, True)
    assert repair_fix == replace(task_fix, inputs=tuple(each for each in task_fix.inputs if each != "plan_hash"),
                                 notes=tuple(each for each in task_fix.notes if each != "trailer"))


def test_repair_drops_an_on_fail_of_fix_that_names_no_phase_of_repair():
    service = declared().service
    edits = {"step": {"fix": {"on_fail": "review"}}}

    task_fix = phase_of(service.task(2, edits), "fix")
    repaired = service.repair(2, edits)

    assert (task_fix.on_fail, phase_of(repaired, "fix")) == (Goto("review"), replace(task_fix, on_fail=None))
    assert service.check(repaired) is None


@pytest.mark.parametrize("max_fixes", [1, 2])
def test_repair_of_the_empty_flow_is_the_bundled_repair(max_fixes):
    service = declared().service

    repaired = service.repair(max_fixes, {})

    assert (repaired, repaired.digest()) == (service.repair(max_fixes), service.repair(max_fixes).digest())


def test_a_cap_of_one_gives_a_flows_recheck_no_loop():
    service = declared().service

    assert phase_of(service.task(1, OWNERS), "recheck").on_fail is None
    assert phase_of(service.repair(1, OWNERS), "recheck").on_fail is None


@pytest.mark.parametrize("max_fixes", [None, 2])
def test_explain_with_no_edits_is_the_plan_of_the_empty_flow(max_fixes):
    service, roles = watched()

    workflow, plan = service.explain(max_fixes, None)

    assert (roles.loaded, roles.listed) == ([], 0)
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
