# RC.48 tests(workflow): declared_workflows_service runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `tests/modules/workflow/application/services/test_declared_workflows_service.py` builds `DeclaredWorkflowsService` as `bootstrap/` does, over a `wired(...)` program and the real role bundles that ship with `unlit`, in place of `services/declared_workflows.py`'s `declared()` over fakes and `FakeRoleFiles`; 60 of its 68 ids are kept, 8 are dropped by name.

**Architecture:** Each test reads the declared workflows through `declared()` = `declared_parts(wired())` (from `tests/modules/workflow/application/wired.py`, landed in RC.38). A test that reads which roles the service asked for builds the same service over the wired program's real role files seen through `Loads`, a pass-through that notes each `load`, each `names` and each `RoleBundleError` raised (the pattern of `Seen` in `services/test_check_service.py`, RC.47). A role that does not load is a real one: a role name with no shipped bundle (`ghost`, `zeta`, `alpha`). A missing or broken *shipped* bundle and a role-files failure that is no `RoleBundleError` cannot be produced over the real code, so those rows are dropped by name.

**Tech Stack:** Python 3.13, pytest, `uv`, `ruff`, `xarch`.

**Spec:** this flow has no spec file. The card is the brief; the milestone spec and plan live on the local branch `docs/real-code-tests-spec` (commit `f649c345`):
`git show docs/real-code-tests-spec:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (sections 4, 5, 7, 8) and
`git show docs/real-code-tests-spec:docs/superpowers/plans/2026-12-09-real-code-tests.md` (Story F, Task 48, "The migration recipe").

### The card's work (prepended as the spec of this plan)

- Files (`tests/modules/workflow/application/`): `services/test_declared_workflows_service.py` (608 lines).
- Deliverable: the file runs the real code over `wired(...)`, with its ids kept or named under `Dropped:`; a fake or
  helper with no user left is deleted with its port test and its `LEGACY_WORKFLOW` entry.
- Story F keeps `FakeGitPort`, `FakeCommandRunner`, `FakeSleeper` and `FakeClock`; `FakeRoleFiles` goes when nothing
  names it any more. Spec section 4.4: `FakeRoleFiles` → `PackagedRoleFiles(files)`, or `PackagedRoleFiles(files, root)`
  over a bundle folder the test writes.
- Recipe: record the ids; read; swap the wiring to `wired`; see each test fail for the right reason with its outcome
  flipped; move assertions from own-code fakes to the result, real reads, or edge fakes; inject failures at the edge or
  as a real sandbox condition, else drop the case by name (`Dropped: <id>: fake-only` / `moved to <test id>`); delete
  what nothing names; check ids and durations; gates; commit.
- A row of `docs/project/engine-test-map/` that names a test this card renames or removes is updated in this card.
- Out of scope: the other Story F files, `tests/fakes/*`, `tests/scenario/`, `tests/soak/`, any change in `unlit/`.

### What the code says (code wins over the card)

- `uv run xarch where tests/modules/workflow/application/services/test_declared_workflows_service.py`: integration
  tier; may import its module's `application/services/`, `application/logic/`, `domain/`, `application/ports/`,
  `contract/`, `kernel/`, `bootstrap/`, `tests/fakes/` and test code from `tests/modules/workflow/`. It may **not**
  import `adapters/`, so the spec's `PackagedRoleFiles(files, root)` over a bundle folder the test writes cannot be
  built here, and `wired(...)` has no keyword for a role-bundle root (`bootstrap/` builds `PackagedRoleFiles(files)`
  over the shipped `bundles/`, and the card may not change `bootstrap/`). The role files a test can reach are the real
  shipped ones, `w.app.ports.workflow.roles`, whose `names()` are the nine shipped roles. This is the same reading RC.38
  made (commit `ca80d259`: the missing-fixer rows were moved to the domain and adapter tests).
- `wired.declared_parts(w) -> Declared` (fields `service`, `worktree`, `plan_check`, `docs_commit`, `rollup`, `verify`,
  `merge_gate`, `checks`) builds the service exactly as `bootstrap/` does over `w.app.ports.workflow`; `Declared` is the
  same shape as the old helper's `Declared`, so every registry test reads unchanged. Two `wired()` calls in one test
  give two independent services (checked: the two-service tests pass).
- `DeclaredWorkflowsService.check` turns every `RoleBundleError` of a load into a refusal and lets any other exception
  propagate. The real `PackagedRoleFiles.load` raises `RoleBundleError` for every failure (an unknown role, a bad name,
  an unreadable or missing file all become `RoleBundleError`), so "a failure that is no bundle error" and "a
  `PermissionError` propagates" cannot happen over the real code: fake-only.
- A flow (`task(None, edits)`) cannot reach the whole-workflow `check` stage over the shipped bundles: a flow may not
  set `role` (`step.<name>.role: is not a key of a step`), an own step with a prompt whose role is not shipped is not
  loaded, every shipped role loads, and every other fault `Workflow.validate` checks is refused earlier by `read_flow`,
  `compose_flow` or `read_phase` (checked: unknown input, later input, `on_fail` forwards or to itself, duplicate
  step, `blocks = false` with `on_fail`; a low `timeout_minutes` is floored). So the row "the whole workflow's refusal
  is one problem with no key" and `test_the_check_refusal_keeps_the_workflow_error_as_its_cause` are fake-only.
- `docs/project/engine-test-map/test_declared.md` row 51 names
  `S::test_a_role_files_failure_that_is_no_bundle_error_propagates_unchanged` (deleted here) and the four dropped
  `test_a_role_that_does_not_load_is_refused` rows; its Finding 2 says no single test checks the declared workflows
  against the shipped bundles, which this card makes untrue (`S::test_both_workflows_pass_the_check` now runs over
  them). `docs/project/engine-test-map/test_phases.md` Finding 1 says `test_a_role_that_does_not_load_is_refused`
  "proves that a missing or broken bundle is refused". All three are updated. `test_cli.md` line 1115 names
  `test_the_agent_phase_names_are_the_declared_workflows_agent_phases`, kept.
- `services/declared_workflows.py` keeps users (`helpers.py` imports `declared`, `role_files`; it is deleted in Task 51),
  so it stays; its `CountingRoleFiles` and `UnreadableRoleFiles` have no user after this card and are deleted.
  `FakeRoleFiles` is still named by `services/declared_workflows.py`, `services/test_agent_runner.py` and
  `ports/test_role_files.py`, so it, its port test and its `LEGACY_WORKFLOW` entry stay.

## Global Constraints

- Tests run real code and fake only the edges (the ten edge fakes of spec section 4.1 plus `Mock(spec=Reexec)`); disk and SQLite are real, in the sandbox. No fake is added for `unlit`'s own code.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- A test keeps its path, its function name and its row ids; an id that goes is named in the commit body under `Dropped:` as `<id>: fake-only` or `<id>: moved to <test id>`.
- Never loosen the profile, a guard, a gate or an existing test's strength; `tests/architecture/test_rules.py` is not edited; `guards.dead-code.known` is not extended.
- `tests/scenario/` and `tests/soak/` are not edited.
- No test outside `tests/scenario/` reads or asserts on the wall clock.
- Where the card, the spec or the plan and the code disagree, the code wins; say so in the commit message.
- The repository is public: no private name, personal path or personal detail in code, tests or docs.
- The card starts no run, pushes nothing.
- Gates, all green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.

## Review Focus

1. **A role refusal that no longer proves the load happened.** The old rows held the error in `FakeRoleFiles`; over the real files a refusal could come from `Workflow.validate` without the service ever loading. Expected: the refused role was really asked for. Pinned in Step 3: `test_a_role_that_does_not_load_is_refused` asserts `roles.loaded == ["zeta", "alpha"]`, and `test_a_held_bundle_error_is_the_refusals_cause_itself` asserts the cause `is` the very error `Loads` saw the real load raise.
2. **`explain` with no edits loading roles.** `UnreadableRoleFiles` made any load raise; with real, loadable bundles a load would pass silently. Expected: no role loaded and `names()` never asked. Pinned in Step 3: `(roles.loaded, roles.listed) == ([], 0)`.
3. **Declared order of two failing roles.** Expected: the earlier phase is named even when the later role sorts first. Pinned in Step 3: `zeta` (earlier) and `alpha` (later), the refusal at `first`.
4. **The shipped bundles drifting from the declared workflows.** Expected: a bundled workflow whose role does not ship fails a test. Pinned: `test_both_workflows_pass_the_check` and `test_the_declared_roles_are_the_eight_shipped_roles` now run over the real `PackagedRoleFiles` (the closing of `test_declared.md` Finding 2).
5. **A dropped id kept alive by a new fake.** Expected: the eight unreachable ids are named under `Dropped:`, and `Loads` only passes through to the real role files (no answer of its own). Pinned by Step 8's id diff and by `Loads` returning `self.roles.names()` / `self.roles.load(name)`.

---

### Task 1: `services/test_declared_workflows_service.py` runs the real code

**Files:**
- Modify (rewrite): `tests/modules/workflow/application/services/test_declared_workflows_service.py`
- Modify: `tests/modules/workflow/application/services/declared_workflows.py` (delete `CountingRoleFiles`, `UnreadableRoleFiles`)
- Modify: `docs/project/engine-test-map/test_declared.md` (Finding 2, row of `the role half of am's validate`)
- Modify: `docs/project/engine-test-map/test_phases.md` (Finding 1)
- Test: `tests/modules/workflow/application/services/test_declared_workflows_service.py`

**Interfaces:**
- Consumes: `wired() -> Wired`, `declared_parts(w: Wired) -> Declared`, `Declared` (fields `service: DeclaredWorkflowsService`, `worktree`, `plan_check`, `docs_commit`, `rollup`, `verify`, `merge_gate`, `checks`) from `tests/modules/workflow/application/wired.py`; `Wired.app.ports.workflow.roles: RoleFiles`.
- Produces (inside the test file only): `Loads(roles: RoleFiles)` with `loaded: list[str]`, `listed: int`, `raised: list[RoleBundleError]`; `declared() -> Declared`; `watched() -> tuple[DeclaredWorkflowsService, Loads]`; `on_roles(*named: tuple[str, str]) -> Workflow`.

- [ ] **Step 1: Record the ids**

Run:
```bash
uv run pytest --collect-only -q tests/modules/workflow/application/services/test_declared_workflows_service.py > /tmp/before.txt; tail -1 /tmp/before.txt
uv run xarch where tests/modules/workflow/application/services/test_declared_workflows_service.py
```
Expected: `68 tests collected`; `xarch where` lists `bootstrap/` and `tests/fakes/` but no `adapters/`.

- [ ] **Step 2: Read**

The file reaches, through `services/declared_workflows.py`'s `declared()`, `FakeGitPort`, `FakeCommandRunner`, `FakeClock` (edges) and `FakeFiles`, `FakeRepositoryLock`, `FakeScratch`, `FakeBoardPort`, `FakeSuiteLogs` (own code, never read by any assertion) and, directly, `FakeRoleFiles` (`role_files(...)`, `CountingRoleFiles`) and `UnreadableRoleFiles`. The assertions that read an own-code fake: `roles.loaded` and `roles.listed` of `CountingRoleFiles`, `caught.value.__cause__ is BROKEN_EXPLORER` (identity with an error the fake held). The `given`s that are not real state: `role_files(explorer=None)` / `(resolver=None)` (a shipped role missing), `role_files(explorer=BROKEN_EXPLORER)` / `(resolver=BROKEN_RESOLVER)` / `(coder=BROKEN_CODER)` (a shipped bundle broken), `UnreadableRoleFiles()` (a load raising `PermissionError`). None can be written as sandbox state (see "What the code says"); a role with no shipped bundle can.

- [ ] **Step 3: Rewrite the test file over `wired(...)`**

Replace the whole of `tests/modules/workflow/application/services/test_declared_workflows_service.py` with the file below. Every kept test keeps its name and its row ids. What changes: the wiring (`declared()` and `watched()` over `wired()`), the role files (the real shipped bundles, seen through `Loads` where the test reads what was loaded), the two role tests (a role with no shipped bundle in place of a held error), and the eight unreachable ids go (Step 6).

```python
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
```

Then remove the two classes nothing names any more from `tests/modules/workflow/application/services/declared_workflows.py`: delete the whole `class CountingRoleFiles(FakeRoleFiles): ...` (from `class CountingRoleFiles` through its `load` method, `return super().load(name)`) and the whole `class UnreadableRoleFiles: ...` (through `raise PermissionError(13, "Permission denied", name)`), with the blank lines that separated them. Leave `bundle`, `role_files`, `Declared`, `declared`, `bind` and every import still used (`FakeRoleFiles` stays: `role_files` returns one). Check:

```bash
grep -rnw "CountingRoleFiles\|UnreadableRoleFiles" tests
```
Expected: no output.

- [ ] **Step 4: See each kind of test fail for the right reason, then put it back**

For each flip: edit, run the one test, read the failure, undo the edit (`git diff` on the file shows only the rewrite afterwards).

| Flip (in the new file) | Run | Expected failure |
|---|---|---|
| in the row of `test_a_role_that_does_not_load_is_refused`, `"first", "zeta", "no such role bundle"` → `"second", "alpha", "no such role bundle"` | `uv run pytest -q "tests/modules/workflow/application/services/test_declared_workflows_service.py::test_a_role_that_does_not_load_is_refused"` | `At index 0 diff: 'first' != 'second'` (the real refusal names the earlier phase) |
| in `test_a_held_bundle_error_is_the_refusals_cause_itself`, `is roles.raised[0]` → `is not roles.raised[0]` | `...::test_a_held_bundle_error_is_the_refusals_cause_itself` | `RoleBundleError("role 'ghost': no such role bundle (.../unlit/modules/workflow/adapters/bundles/ghost)") is not RoleBundleError(...)` — the real adapter's error |
| in `test_explain_with_no_edits_is_the_plan_of_the_empty_flow`, `([], 0)` → `(["explorer"], 1)` | `...::test_explain_with_no_edits_is_the_plan_of_the_empty_flow` | two failures `assert ([], 0) == (['explorer'], 1)` |
| in `test_each_distinct_role_is_loaded_once_in_declared_order`, the last `"coder"` of the expected list → `"reviewer"` | `...::test_each_distinct_role_is_loaded_once_in_declared_order` | the list differs at index 7: `'coder' != 'reviewer'` |
| in `test_check_does_not_load_an_own_step_with_a_prompt`, `([], 1)` → `([], 0)` | `...::test_check_does_not_load_an_own_step_with_a_prompt` | `At index 1 diff: 1 != 0` (the real `names()` was asked once) |
| in `test_both_workflows_pass_the_check`, the first `is None` → `is not None` | `...::test_both_workflows_pass_the_check` | `assert None is not None` (the shipped bundles load) |
| in `test_form_problems_come_alone_then_composition_then_the_whole_workflow`, the composition row's message `'validate_plan' needs the step 'plan' before it` → `x` | `...::test_form_problems_come_alone_then_composition_then_the_whole_workflow` | one failure, the real composition problem shown |

A flipped row that still passes does not reach its path: fix its `given` before going on.

- [ ] **Step 5: Move the assertions (check)**

Confirm no assertion reads an own-code fake any more:
```bash
grep -n "FakeRoleFiles\|role_files(\|CountingRoleFiles\|UnreadableRoleFiles\|BROKEN_" tests/modules/workflow/application/services/test_declared_workflows_service.py
```
Expected: no output. `roles.loaded`, `roles.listed` and `roles.raised` are `Loads`'s notes of calls that went to the real role files.

- [ ] **Step 6: Failures and cases that do not survive**

The eight ids that go, for the commit body (Step 9):

```
Dropped: test_a_role_that_does_not_load_is_refused[an explorer missing from the role files is refused at explore]: moved to tests/modules/workflow/adapters/test_packaged_role_files.py::test_an_unknown_role_raises_naming_the_role, tests/modules/workflow/domain/test_phases.py::test_a_role_that_does_not_load_is_refused_with_its_error_chained
Dropped: test_a_role_that_does_not_load_is_refused[a resolver missing from the role files is refused at resolve]: moved to tests/modules/workflow/adapters/test_packaged_role_files.py::test_an_unknown_role_raises_naming_the_role, tests/modules/workflow/domain/test_phases.py::test_a_role_that_does_not_load_is_refused_with_its_error_chained
Dropped: test_a_role_that_does_not_load_is_refused[an explorer whose bundle does not load is refused at explore]: moved to tests/modules/workflow/adapters/test_packaged_role_files.py::test_an_empty_system_file_raises[an empty system file raises], tests/modules/workflow/domain/test_phases.py::test_a_role_that_does_not_load_is_refused_with_its_error_chained
Dropped: test_a_role_that_does_not_load_is_refused[a resolver whose bundle does not load is refused at resolve]: moved to tests/modules/workflow/adapters/test_packaged_role_files.py::test_an_empty_system_file_raises[an empty system file raises], tests/modules/workflow/domain/test_phases.py::test_a_role_that_does_not_load_is_refused_with_its_error_chained
Dropped: test_a_role_files_failure_that_is_no_bundle_error_propagates_unchanged: fake-only
Dropped: test_a_role_file_that_cannot_be_read_propagates_with_a_flow: fake-only
Dropped: test_form_problems_come_alone_then_composition_then_the_whole_workflow[the whole workflow's refusal is one problem with no key]: fake-only
Dropped: test_the_check_refusal_keeps_the_workflow_error_as_its_cause: fake-only
```

- [ ] **Step 7: Delete what nothing names; update the test map**

```bash
grep -rlw "FakeRoleFiles" tests
grep -rlw "FakeFiles\|FakeRepositoryLock\|FakeScratch\|FakeSuiteLogs" tests | grep -v "^tests/fakes/"
```
Expected: `FakeRoleFiles` still in `tests/fakes/fake_role_files.py`, `tests/architecture/test_fakes_are_edges.py`, `tests/modules/workflow/application/ports/test_role_files.py`, `tests/modules/workflow/application/services/declared_workflows.py`, `tests/modules/workflow/application/services/test_agent_runner.py`; the others still have users too. Nothing is deleted from `tests/fakes/`, no port test goes, `LEGACY_WORKFLOW` is unchanged. `services/declared_workflows.py` stays (`helpers.py` imports it).

In `docs/project/engine-test-map/test_declared.md`, replace Finding 2 (the numbered entry starting `2. **No single test checks the declared workflows against the shipped bundles.**`, through `command's acceptance tests.`) with:

```markdown
2. **One test checks the declared workflows against the shipped bundles.** `S` builds the service as `bootstrap/` does,
   over the `PackagedRoleFiles` of the shipped `bundles/`: `S::test_both_workflows_pass_the_check` loads every role of
   `task()` and `integrate()`, and `S::test_the_declared_roles_are_the_eight_shipped_roles` names them. Closed by card
   `facfc1db`.
```

and in the same file replace the row whose note is `the role half of `am`'s `validate`, now `check`'s` with:

```markdown
| — | added | `S::test_a_role_that_does_not_load_is_refused[of two roles that do not load the one of the earlier phase is named]`, `S::test_a_held_bundle_error_is_the_refusals_cause_itself` and `S::test_each_distinct_role_is_loaded_once_in_declared_order` | the role half of `am`'s `validate`, now `check`'s; a missing or broken shipped bundle: `tests/modules/workflow/adapters/test_packaged_role_files.py::test_an_unknown_role_raises_naming_the_role`, `tests/modules/workflow/adapters/test_packaged_role_files.py::test_an_empty_system_file_raises` and `tests/modules/workflow/domain/test_phases.py::test_a_role_that_does_not_load_is_refused_with_its_error_chained` |
```

In `docs/project/engine-test-map/test_phases.md` Finding 1 (line 12), replace the words
`proves that a missing or broken bundle is refused.` with
`proves that a role with no bundle is refused at the earliest phase that names it.`, rewrapping the paragraph at 120
columns with its three-space indent (the rest of the Finding, ending `Closed by card `6eaf7a21`.`, stays).

- [ ] **Step 8: Check**

```bash
uv run pytest -q --durations=10 tests/modules/workflow/application/services/test_declared_workflows_service.py
uv run pytest --collect-only -q tests/modules/workflow/application/services/test_declared_workflows_service.py > /tmp/after.txt; diff /tmp/before.txt /tmp/after.txt
uv run pytest -q tests/architecture
```
Expected: `60 passed`, no test over 1 s (each is about 0.01 s); the diff removes exactly the eight ids of Step 6 and changes the count line `68` → `60`; `tests/architecture` passes (the map rows name real tests, every Finding ends with its closing, the fakes guard).

- [ ] **Step 9: Gates and commit**

```bash
uv run pytest -q && uv run ruff check && uv run xarch check --strict
git add -A tests docs/project/engine-test-map
git commit -F - <<'MSG'
tests(workflow): declared_workflows_service runs the real code

test_declared_workflows_service reads the declared workflows of a new wired program through wired.declared_parts, as bootstrap/ builds them, over the real role bundles that ship with unlit, in place of services/declared_workflows.py's declared() over fakes and FakeRoleFiles. A test that reads which roles were asked for builds the same service over the real role files seen through Loads, a pass-through that notes each load, each names() and each RoleBundleError raised. CountingRoleFiles and UnreadableRoleFiles, no user left, are deleted from services/declared_workflows.py.

Code wins: the integration tier may not import adapters/, and bootstrap/ builds PackagedRoleFiles over the shipped bundles only, so a missing or broken shipped bundle cannot be written in the sandbox; a role that does not load is a role with no shipped bundle (ghost, zeta, alpha). The real role files raise RoleBundleError for every failed load, and no flow over the shipped bundles passes its form, composition and tables yet fails the whole-workflow check. test_declared.md Finding 2 is closed: one test now checks the declared workflows against the shipped bundles.

Dropped: test_a_role_that_does_not_load_is_refused[an explorer missing from the role files is refused at explore]: moved to tests/modules/workflow/adapters/test_packaged_role_files.py::test_an_unknown_role_raises_naming_the_role, tests/modules/workflow/domain/test_phases.py::test_a_role_that_does_not_load_is_refused_with_its_error_chained
Dropped: test_a_role_that_does_not_load_is_refused[a resolver missing from the role files is refused at resolve]: moved to tests/modules/workflow/adapters/test_packaged_role_files.py::test_an_unknown_role_raises_naming_the_role, tests/modules/workflow/domain/test_phases.py::test_a_role_that_does_not_load_is_refused_with_its_error_chained
Dropped: test_a_role_that_does_not_load_is_refused[an explorer whose bundle does not load is refused at explore]: moved to tests/modules/workflow/adapters/test_packaged_role_files.py::test_an_empty_system_file_raises[an empty system file raises], tests/modules/workflow/domain/test_phases.py::test_a_role_that_does_not_load_is_refused_with_its_error_chained
Dropped: test_a_role_that_does_not_load_is_refused[a resolver whose bundle does not load is refused at resolve]: moved to tests/modules/workflow/adapters/test_packaged_role_files.py::test_an_empty_system_file_raises[an empty system file raises], tests/modules/workflow/domain/test_phases.py::test_a_role_that_does_not_load_is_refused_with_its_error_chained
Dropped: test_a_role_files_failure_that_is_no_bundle_error_propagates_unchanged: fake-only
Dropped: test_a_role_file_that_cannot_be_read_propagates_with_a_flow: fake-only
Dropped: test_form_problems_come_alone_then_composition_then_the_whole_workflow[the whole workflow's refusal is one problem with no key]: fake-only
Dropped: test_the_check_refusal_keeps_the_workflow_error_as_its_cause: fake-only

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
MSG
```
Expected: all three gates green; one commit.

## Self-review

- **Card coverage:** the card's one file is migrated (Step 3); ids recorded and compared (Steps 1, 8); fail for the right reason per kind of assertion — role refusal, held cause, no load in `explain`, load order, `names()` count, the shipped bundles passing, a flow problem (Step 4); assertions on own-code fakes moved to `Loads`'s notes of real calls (Step 5); the eight unreachable ids dropped by name (Step 6); the deletion check, the two dead helper classes deleted, three test-map passages updated (Step 7); durations and the architecture tests (Step 8); gates and commit (Step 9).
- **Placeholders:** none; every code step carries its code, every doc step its text.
- **Names:** `Loads`, `declared`, `watched`, `on_roles`, `probe`, `refusal`, `agent_timeouts`, `phase_of`, `own_step` are defined once in the test file; `wired`, `declared_parts` and `Declared` (with `service`, `worktree`, `docs_commit`, `verify`, `merge_gate`, `checks`) match `tests/modules/workflow/application/wired.py`; `w.app.ports.workflow.roles` matches `unlit/bootstrap/ports.py`.
- **Verified before writing:** the file of Step 3 was run once in this worktree and put back: 60 passed in 0.28 s, `ruff check` clean, the id diff exactly the eight of Step 6, and the first three flips of Step 4 failed as the table says.
- **Review Focus:** each line has its assertion in Step 3 (`roles.loaded == ["zeta", "alpha"]` and the `is` on `roles.raised[0]`; `([], 0)` in the `explain` test; `zeta` before `alpha`; the two shipped-bundle tests; `Loads` only passes through).
