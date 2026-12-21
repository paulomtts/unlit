# RC.44 tests(workflow): task_declared runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `tests/modules/workflow/application/services/test_task_declared.py` reads the `task` workflow of a new `wired(...)` program (through `wired.declared_parts`) in place of `services/declared_workflows.py`'s `declared()` over fakes, with all 42 ids kept.

**Architecture:** The file stops importing `tests/modules/workflow/application/services/declared_workflows.py` (`declared`, `bind`). Each test builds the declared workflows of a new wired program with a local `built()` = `declared_parts(wired())`, exactly as `services/test_integrate_declared.py` and `services/test_checked_declared.py` do since RC.38; `bind` moves into the file as a local copy (the same copy `test_integrate_declared.py` holds). No wiring happens at import time: the module-level `BUILT`/`TASK` go, and the two collection-time lists (`GATED_PHASES` for the `HEALTHY` ids, the phase names for `values_for`) become literals that a test compares against the real workflow.

**Tech Stack:** Python 3.13, pytest, `uv`, `ruff`, `xarch`.

**Spec:** this flow has no spec file. The card is the brief; the milestone spec and plan live on the local branch `docs/real-code-tests-spec` (commit `f649c345`):
`git show docs/real-code-tests-spec:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (sections 4, 5, 7, 8) and
`git show docs/real-code-tests-spec:docs/superpowers/plans/2026-12-09-real-code-tests.md` (Story F, Task 44, "The migration recipe").

### The card's work (prepended as the spec of this plan)

- Files (`tests/modules/workflow/application/`): `services/test_task_declared.py` (396 lines).
- Deliverable: the file runs the real code over `wired(...)`, ids kept or named under `Dropped:`; a fake or helper with no user left is deleted with its port test and its `LEGACY_WORKFLOW` entry.
- The migration recipe, steps 1–9: record the ids; read; swap the wiring (`wired`, paths under `SANDBOX`); see each test fail for the right reason (flip one row per outcome); move assertions off own-code fakes onto the result, a real read, or an edge fake; inject failures at the edge or as a real sandbox condition, drop by name what cannot survive; delete what nothing names; check (`--durations=10`, collect-only diff, `tests/architecture`); gates and commit.
- "A service test builds its service from `Wired.app.ports.workflow` and the services of the workflow module it needs." `wired.declared_parts(w)` does exactly that for the declared workflows.

### What the code says (code wins over the card)

- The ids before: 42. After: 42, the same text (checked by the planner with a draft of the file below: `diff` empty, 42 passed in 0.13 s).
- **No id is dropped.** The file asserts on the shape of the declared `task` workflow, on which bound service methods its steps hold, and on the pure gates over dumped results; none of it reads what a fake recorded. The only fakes it reached were the construction arguments of `declared()` (`FakeGitPort`, `FakeFiles`, `FakeRepositoryLock`, `FakeScratch`, `FakeClock`, `FakeBoardPort`, `FakeCommandRunner`, `FakeSuiteLogs`, `FakeRoleFiles`); over `declared_parts(wired())` they are the real adapters, the packaged role files and the wired edge fakes.
- The digests stay: over the wired program `task().digest()` is `1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62` and `integrate().digest()` is `cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1`, the values the file pins today (the planner ran it).
- `wired.py` already has `declared_parts`, `Declared` and `wired`; nothing is added to it.
- `services/declared_workflows.py` keeps users after this card (`helpers.py`, `services/test_declared_workflows_service.py`, RC.48), and every fake it builds keeps other users (`grep -rlw` lists `helpers.py`, `test_ensure_worktree.py`, `test_merge_tip.py`, `test_docs_commit_service.py`, `test_check_service.py`, `test_agent_runner.py`, `test_step_runner.py` and the port tests). **Nothing is deleted**; `tests/architecture/test_fakes_are_edges.py` is not touched.
- `docs/project/engine-test-map/test_prompt.md` line 162 notes "`TASK` is `DeclaredWorkflowsService.task()` over fakes (Finding 6)"; that note becomes "over the wired program". The row still names the same test id, so the meta-test is unaffected.

## Global Constraints

- Tests run real code and fake only the edges (spec 4.1: `FakeClock`, `FakeIdSource`, `FakeSleeper`, `FakePolls`, `FakeGitPort`, `FakeCommandRunner`, `FakeProcessLauncher`, `FakeProbeRunner`, `FakeDetacher`, `FakeProcesses`, plus `Mock(spec=Reexec)`). Disk and SQLite are real, in the sandbox. No fake is added for `unlit`'s own code, disk or SQLite.
- No `#` comments in `unlit/` or `tests/`; tool directives stay. Docstrings state the contract only: no history, no implementation, no comparison with `am`.
- A test keeps its path, its function name and its row ids. An id that goes is named in the commit body under `Dropped:` (none expected here).
- A row of `docs/project/engine-test-map/` that names a test this card renames or removes is updated in this card.
- No test reads or asserts on the wall clock.
- `tests/scenario/`, `tests/soak/`, `architecture/unlit/unlit.yaml`, `tests/architecture/test_rules.py`, `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`, `tests/fakes/fake_board_port.py` are not edited.
- Run `uv run xarch where <path>` before creating any file (this card creates none).
- The repository is public: no personal path or detail in tests or docs.
- Gates, all green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Never loosen a guard, a gate or an existing test's strength.

## Review Focus

1. **Wiring at import time.** A module-level `wired()` (as `BUILT = declared()` was) would write `REPO` and its data before the autouse `fresh_sandbox()` runs and leak a program across tests. Expected: no `wired(...)` call outside a test function. Pinned in Task 1 Step 6 by a grep and by every test calling `task()`/`built()` itself.
2. **A literal gate list that drifts from the real workflow.** `GATED_PHASES` is now a literal (it feeds the `HEALTHY` ids at collection). Expected: a gate added to or removed from `task()` fails a test. Pinned by `test_the_workflow_still_holds_exactly_the_gates_this_suite_covers` (compares the real `task()` gates to the literal) and by `test_every_gate_passes_on_a_healthy_run`, which also asserts the gate is held by the real phase.
3. **A literal phase-name tuple that drifts.** `values_for` reads `PHASE_NAMES` (from `EXPECTED_PHASES`), not the real workflow. Expected: a reordered phase fails a test. Pinned by `test_task_without_a_cap_is_the_fourteen_phases_with_the_digest_it_had` (`workflow.phase_names == PHASE_NAMES`).
4. **A step bound to a different service instance.** `phase.run == parts.worktree.ensure` must compare against the very instances `declared_parts` built the service with. Expected: each step test builds `parts` once and reads both the workflow and the service from it. Pinned by the five step tests (worktree, plan_check, docs_commit, mark_validated, rollup, verify) each using one `parts = built()`.
5. **The suite growing slow.** A `wired()` per test (42 of them). Expected: under 1 s per test. Pinned in Task 1 Step 7 by `--durations=10` (the planner measured 0.13 s for the whole file).

---

### Task 1: `services/test_task_declared.py` reads the task workflow of the wired program

**Files:**
- Modify: `tests/modules/workflow/application/services/test_task_declared.py` (whole file, 396 lines)
- Modify: `docs/project/engine-test-map/test_prompt.md:162` (the note only)
- Test: the same file

**Interfaces:**
- Consumes: `tests.modules.workflow.application.wired.wired() -> Wired`; `declared_parts(w: Wired) -> Declared`; `Declared` (fields `service: DeclaredWorkflowsService`, `worktree`, `plan_check`, `docs_commit`, `rollup`, `verify`, `merge_gate`, `checks`); `DeclaredWorkflowsService.task(max_fixes: int | None = None) -> Workflow`, `.integrate() -> Workflow`; `unlit.modules.workflow.domain.phases.Workflow`.
- Produces: nothing other tasks use.

- [ ] **Step 1: Record the ids**

Run: `uv run pytest --collect-only -q tests/modules/workflow/application/services/test_task_declared.py > /tmp/before.txt; tail -1 /tmp/before.txt`
Expected: `42 tests collected`.

- [ ] **Step 2: Read**

Read `tests/modules/workflow/application/services/test_task_declared.py`, `tests/modules/workflow/application/services/declared_workflows.py` (what `declared()` built: the services over fakes, `role_files()`), `tests/modules/workflow/application/wired.py:200-234` (`Declared`, `declared_parts`) and `tests/modules/workflow/application/services/test_integrate_declared.py:1-30` (the `built()` + local `bind` pattern). Run `uv run xarch where tests/modules/workflow/application/services/test_task_declared.py`: it may import `tests/modules/workflow/` and `tests/fakes/`, `bootstrap/` and its own module's layers. No assertion in the file reads a fake (`.calls`, `.journal`, `.writes`): the only change is the wiring.

- [ ] **Step 3: Swap the wiring — write the whole file**

Replace the whole content of `tests/modules/workflow/application/services/test_task_declared.py` with:

```python
"""Integration: the `task` workflow the wired program declares, its fourteen phases, the steps they are bound to, their
gates over real dumped results, and the review brief it renders."""

import inspect
from collections.abc import Callable, Mapping
from typing import Any

import pytest

from tests.modules.workflow.application.wired import Declared, declared_parts, wired
from unlit.modules.workflow.application.logic.gates import (
    critic_blockers_gate,
    exploration_output_gate,
    implement_blocked_gate,
    plan_hash_gate,
    plan_hash_gate_adapter,
    review_blockers_gate,
    review_gate,
    stale_branch_gate,
    verification_gate,
    verification_passed_gate,
)
from unlit.modules.workflow.application.logic.plan_check import has_validated_plan
from unlit.modules.workflow.application.logic.prompt import render_prompt
from unlit.modules.workflow.domain.phases import AgentPhase, Retry, Step, Workflow
from unlit.modules.workflow.domain.results import (
    CriticResult,
    ExploreResult,
    ImplementResult,
    PlanResult,
    ReviewResult,
    SpecResult,
    Verification,
)

EXPECTED_PHASES = (
    ("worktree", Step),
    ("explore", AgentPhase),
    ("mark_in_progress", Step),
    ("plan_check", Step),
    ("spec", AgentPhase),
    ("validate_spec", AgentPhase),
    ("plan", AgentPhase),
    ("validate_plan", AgentPhase),
    ("mark_validated", Step),
    ("docs_commit", Step),
    ("implement", AgentPhase),
    ("review", AgentPhase),
    ("verify", Step),
    ("mark_done", Step),
)
PHASE_NAMES = tuple(name for name, _ in EXPECTED_PHASES)

GATED_PHASES = [
    ("explore", exploration_output_gate),
    ("explore", verification_gate),
    ("validate_spec", critic_blockers_gate),
    ("validate_plan", critic_blockers_gate),
    ("docs_commit", stale_branch_gate),
    ("implement", implement_blocked_gate),
    ("review", review_blockers_gate),
    ("review", review_gate),
    ("review", plan_hash_gate_adapter),
    ("verify", verification_passed_gate),
]

SUITE = ["uv run pytest"]
PLAN_HASH = "a1b2c3d4"
BRANCH = "m2/task-implement-critic-e5c05fd2"
BASE_BRANCH = "m2/story-result-contract"
SPEC_PATH = "docs/superpowers/specs/implement-critic-e5c05fd2.md"
PLAN_PATH = "docs/superpowers/plans/implement-critic-e5c05fd2.md"
REAL_SUMMARY = (
    "walk.bind_arguments binds gate parameters by name out of the table "
    "walk._gate_values builds, so every gate in TASK has to name keys that "
    "table actually holds."
)
CONTEXT: dict[str, Any] = {
    "branch": BRANCH,
    "base_branch": BASE_BRANCH,
    "suite_cmds": list(SUITE),
    "allow_no_verification": False,
    "caller_provided": False,
    "provided_verification": None,
}


def built() -> Declared:
    """The declared workflows of a new wired program, with the services they are bound to."""
    return declared_parts(wired())


def task() -> Workflow:
    """The `task` workflow, with no cap on fixes, of a new wired program."""
    return built().service.task()


def bind(gate: Callable[..., object], values: Mapping[str, object]) -> dict[str, object]:
    """The keyword arguments `gate` takes from `values`, by parameter name: a parameter with no default must be a key of
    `values` (`KeyError` otherwise); one with a default is taken only when it is."""
    parameters = inspect.signature(gate).parameters.values()
    return {p.name: values[p.name] for p in parameters if p.name in values or p.default is inspect.Parameter.empty}


def explore_result(full_suite: list[str] | None = None) -> dict[str, Any]:
    return ExploreResult(
        refused=False,
        reason=None,
        summary=REAL_SUMMARY,
        verification=Verification(full_suite=list(SUITE if full_suite is None else full_suite), typecheck="", lint=[]),
    ).model_dump(mode="json")


def critic_result(blockers: bool = False) -> dict[str, Any]:
    return CriticResult(
        blockers=blockers, reason="the plan skips the read shim" if blockers else None, summary=REAL_SUMMARY
    ).model_dump(mode="json")


def implement_result(blocked: bool = False) -> dict[str, Any]:
    return ImplementResult(
        blocked=blocked,
        blocked_reason="the baseline suite was already red: 3 failed" if blocked else None,
        resumed=False,
        plan_hash=PLAN_HASH,
        report=REAL_SUMMARY,
    ).model_dump(mode="json")


def review_result(commit_count: int = 3, tagged_count: int = 3, plan_hash: str = PLAN_HASH) -> dict[str, Any]:
    return ReviewResult(
        findings=[],
        unresolved_blockers=[],
        fix_summary="nothing needed fixing",
        porcelain="",
        commit_count=commit_count,
        tagged_count=tagged_count,
        plan_hash=plan_hash,
    ).model_dump(mode="json")


def phase_results() -> dict[str, Any]:
    """What each phase leaves on a healthy run: an agent phase its result model's JSON dump, a step the mapping it
    returns; `worktree` and `mark_validated` leave nothing a gate reads."""
    return {
        "explore": explore_result(),
        "mark_in_progress": {"status": "in_progress"},
        "plan_check": {"found": False},
        "spec": SpecResult(path=SPEC_PATH, note=None).model_dump(mode="json"),
        "validate_spec": critic_result(),
        "plan": PlanResult(path=PLAN_PATH, self_reviewed=True, note=None).model_dump(mode="json"),
        "validate_plan": critic_result(),
        "docs_commit": {"plan_hash": PLAN_HASH},
        "implement": implement_result(),
        "review": review_result(),
        "verify": {"passed": True, "detail": ""},
    }


def values_for(phase_name: str, result: Any = None) -> dict[str, Any]:
    """The table a gate of `phase_name` binds from: `CONTEXT`, every earlier phase's result under its name, then the
    phase's own result, `result` when given, under `result` and under the phase's name."""
    results = phase_results()
    own = results[phase_name] if result is None else result
    earlier = {name: results[name] for name in PHASE_NAMES[: PHASE_NAMES.index(phase_name)] if name in results}
    return {**CONTEXT, **earlier, "result": own, phase_name: own}


def held_gate(phase_name: str, name: str) -> Callable[..., Any]:
    """The gate named `name` that the declared phase `phase_name` of a new wired program's `task` holds."""
    return next(gate for gate in task().phase(phase_name).gates if gate.__name__ == name)


HEALTHY = [pytest.param(name, gate, id=f"{gate.__name__} passes on {name}") for name, gate in GATED_PHASES]


def test_task_has_the_fourteen_phases_in_order():
    workflow = task()
    assert workflow.name == "task"
    assert tuple((phase.name, type(phase)) for phase in workflow.phases) == EXPECTED_PHASES


TASK_DIGEST = "1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62"
INTEGRATE_DIGEST = "cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1"


def test_task_without_a_cap_is_the_fourteen_phases_with_the_digest_it_had():
    service = built().service
    workflow = service.task()
    assert workflow.phase_names == PHASE_NAMES
    assert service.task() == workflow
    assert service.task(None) == workflow
    assert workflow.digest() == TASK_DIGEST
    assert service.integrate().digest() == INTEGRATE_DIGEST


def test_the_worktree_phase_is_the_real_worktree_step():
    parts = built()
    phase = parts.service.task().phase("worktree")
    assert isinstance(phase, Step)
    assert phase.run == parts.worktree.ensure
    assert dict(phase.args) == {"fast_forward": True}


def test_no_agent_phase_precedes_the_worktree_phase():
    workflow = task()
    names = list(workflow.phase_names)
    agent_indexes = [index for index, phase in enumerate(workflow.phases) if isinstance(phase, AgentPhase)]
    assert "worktree" in names
    assert len(agent_indexes) == 7
    assert names.index("worktree") < min(agent_indexes)


def test_plan_check_skips_forward_to_docs_commit_when_a_plan_exists():
    parts = built()
    phase = parts.service.task().phase("plan_check")
    assert isinstance(phase, Step)
    assert phase.run == parts.plan_check.find_validated_plan
    assert phase.when is has_validated_plan
    assert phase.skip_to == "docs_commit"


def test_docs_commit_sits_between_the_marker_and_the_coder():
    parts = built()
    workflow = parts.service.task()
    phase = workflow.phase("docs_commit")
    assert isinstance(phase, Step)
    assert phase.run == parts.docs_commit.commit_documents
    assert dict(phase.args) == {}
    assert phase.gates == (stale_branch_gate,)
    assert phase.best_effort is False
    assert phase.when is None
    assert phase.skip_to is None
    names = workflow.phase_names
    assert names.index("mark_validated") < names.index("docs_commit") < names.index("implement")


def test_mark_validated_stamps_the_plan_between_validation_and_implement():
    parts = built()
    workflow = parts.service.task()
    phase = workflow.phase("mark_validated")
    assert isinstance(phase, Step)
    assert phase.run == parts.plan_check.mark_validated
    assert dict(phase.args) == {}
    assert phase.gates == ()
    assert phase.best_effort is False
    assert phase.when is None
    assert phase.skip_to is None
    names = workflow.phase_names
    assert names.index("validate_plan") < names.index("mark_validated") < names.index("implement")


@pytest.mark.parametrize("phase_name, status", [
    pytest.param("mark_in_progress", "in_progress", id="mark_in_progress sets in_progress at best effort"),
    pytest.param("mark_done", "done", id="mark_done sets done at best effort"),
])
def test_the_rollup_phases_are_best_effort_with_their_status(phase_name, status):
    parts = built()
    phase = parts.service.task().phase(phase_name)
    assert isinstance(phase, Step)
    assert (phase.run, dict(phase.args), phase.best_effort) == (parts.rollup.set_status, {"status": status}, True)


def test_verify_runs_the_suite_and_gates_on_it_passing():
    parts = built()
    phase = parts.service.task().phase("verify")
    assert isinstance(phase, Step)
    assert phase.run == parts.verify.run_suite
    assert phase.gates == (verification_passed_gate,)
    assert dict(phase.args) == {}
    assert phase.best_effort is False


def test_explore_carries_both_gates_and_its_retry_policy():
    phase = task().phase("explore")
    assert isinstance(phase, AgentPhase)
    assert phase.role == "explorer"
    assert phase.inputs == ("card", "parent_story", "repo_docs", "verification")
    assert phase.result is ExploreResult
    assert phase.gates == (exploration_output_gate, verification_gate)
    assert phase.retry == Retry(2, ("schema_invalid", "gate_failed"))


def test_spec_declares_the_spec_result_and_still_writes_the_specs_document():
    phase = task().phase("spec")
    assert isinstance(phase, AgentPhase)
    assert phase.role == "spec_author"
    assert phase.inputs == ("card", "explore", "spec_path", "feedback")
    assert phase.result is SpecResult
    assert phase.writes == "docs/superpowers/specs/{stem}.md"
    assert phase.gates == ()
    assert phase.retry is None


def test_plan_declares_the_plan_result_and_writes_the_plans_document():
    phase = task().phase("plan")
    assert isinstance(phase, AgentPhase)
    assert phase.role == "planner"
    assert phase.result is PlanResult
    assert phase.writes == "docs/superpowers/plans/{stem}.md"
    assert phase.gates == ()
    assert phase.retry is None


def test_every_agent_phase_declares_a_result():
    agent_phases = [phase for phase in task().phases if isinstance(phase, AgentPhase)]
    assert len(agent_phases) == 7
    assert [phase.name for phase in agent_phases if phase.result is None] == []


def test_review_carries_its_three_gates_blockers_first():
    phase = task().phase("review")
    assert isinstance(phase, AgentPhase)
    assert phase.role == "reviewer"
    assert phase.result is ReviewResult
    assert phase.gates == (review_blockers_gate, review_gate, plan_hash_gate_adapter)
    assert phase.inputs == ("branch", "base_branch", "plan_path", "plan_hash")


def test_the_plan_hash_gate_is_the_adapter_not_the_bare_gate():
    gates = task().phase("review").gates
    assert plan_hash_gate_adapter in gates
    assert plan_hash_gate not in gates
    assert plan_hash_gate_adapter is not plan_hash_gate


def test_implement_is_handed_the_plan_hash_last_after_the_documents():
    phase = task().phase("implement")
    assert isinstance(phase, AgentPhase)
    assert phase.role == "coder"
    assert phase.result is ImplementResult
    assert phase.inputs == ("plan_path", "spec_path", "branch", "base_branch", "plan_hash")
    assert phase.gates == (implement_blocked_gate,)
    assert phase.retry is None


def test_no_phase_declares_plan_hash_before_docs_commit_runs():
    workflow = task()
    names = workflow.phase_names
    declaring = [phase.name for phase in workflow.phases if isinstance(phase, AgentPhase) and "plan_hash" in phase.inputs]
    assert declaring == ["implement", "review"]
    assert all(names.index("docs_commit") < names.index(name) for name in declaring)


def test_both_validation_phases_declare_the_same_critic_model():
    workflow = task()
    spec_phase = workflow.phase("validate_spec")
    plan_phase = workflow.phase("validate_plan")
    assert isinstance(spec_phase, AgentPhase) and isinstance(plan_phase, AgentPhase)
    assert spec_phase.result is plan_phase.result is CriticResult


@pytest.mark.parametrize("phase_name, inputs", [
    pytest.param("validate_spec", ("card", "spec_path"), id="validate_spec reads the card and the spec"),
    pytest.param("validate_plan", ("spec_path", "plan_path"), id="validate_plan reads the spec and the plan"),
])
def test_each_critic_phase_declares_the_inputs_its_brief_may_name(phase_name, inputs):
    assert task().phase(phase_name).inputs == inputs


def test_the_workflow_still_holds_exactly_the_gates_this_suite_covers():
    assert [(phase.name, gate) for phase in task().phases for gate in phase.gates] == GATED_PHASES


@pytest.mark.parametrize("phase_name, gate", HEALTHY)
def test_every_gate_passes_on_a_healthy_run(phase_name, gate):
    assert gate in task().phase(phase_name).gates
    assert gate(**bind(gate, values_for(phase_name))) is None


def test_review_gate_reads_a_real_dumped_zero_commit_count_and_blocks():
    gate = held_gate("review", "review_gate")
    verdict = gate(**bind(gate, values_for("review", review_result(commit_count=0, tagged_count=0))))
    assert verdict["blocked"] == "implement"
    assert "no commits on top of m2/story-result-contract" in verdict["detail"]


def test_review_gate_reads_a_real_dumped_untagged_count_and_blocks():
    gate = held_gate("review", "review_gate")
    verdict = gate(**bind(gate, values_for("review", review_result(commit_count=3, tagged_count=1))))
    assert verdict["blocked"] == "implement"
    assert "only 1 of 3 commits" in verdict["detail"]


def test_the_plan_hash_gate_compares_the_recorded_hash_to_the_review_hash():
    gate = held_gate("review", "plan_hash_gate_adapter")
    values = values_for("review", review_result(commit_count=1, tagged_count=1, plan_hash="0badcafe"))
    assert values["docs_commit"] == {"plan_hash": PLAN_HASH}
    verdict = gate(**bind(gate, values))
    assert set(verdict) == {"warn"}
    assert PLAN_HASH in verdict["warn"] and "0badcafe" in verdict["warn"]


def test_exploration_output_gate_matches_a_caller_provided_suite():
    gate = held_gate("explore", "exploration_output_gate")
    values = values_for("explore") | {"provided_verification": {"fullSuite": list(SUITE)}}
    assert gate(**bind(gate, values)) is None


def test_exploration_output_gate_still_catches_an_implausible_dumped_suite():
    gate = held_gate("explore", "exploration_output_gate")
    verdict = gate(**bind(gate, values_for("explore", explore_result(full_suite=["a"]))))
    assert "implausible command" in verdict["detail"]


@pytest.mark.parametrize("phase_name", [
    pytest.param("validate_spec", id="critic_blockers_gate blocks on validate_spec"),
    pytest.param("validate_plan", id="critic_blockers_gate blocks on validate_plan"),
])
def test_critic_blockers_gate_fires_on_both_validation_phases(phase_name):
    gate = held_gate(phase_name, "critic_blockers_gate")
    verdict = gate(**bind(gate, values_for(phase_name, critic_result(blockers=True))))
    assert verdict == {"blocked": "validation", "detail": "the plan skips the read shim"}


def test_verification_passed_gate_blocks_a_red_suite_on_the_verify_phase():
    gate = held_gate("verify", "verification_passed_gate")
    verdict = gate(**bind(gate, values_for("verify", {"passed": False, "detail": "2 failed, 0 passed"})))
    assert verdict == {"blocked": "verification", "detail": "2 failed, 0 passed"}


def test_implement_blocked_gate_reads_a_real_dumped_blocked_result_and_blocks():
    gate = held_gate("implement", "implement_blocked_gate")
    verdict = gate(**bind(gate, values_for("implement", implement_result(blocked=True))))
    assert verdict == {"blocked": "implement", "detail": "the baseline suite was already red: 3 failed"}


def test_the_real_review_brief_carries_the_hash_docs_commit_recorded():
    context = {"branch": BRANCH, "base": BASE_BRANCH, "plan_path": PLAN_PATH, "docs_commit": {"plan_hash": PLAN_HASH}}
    rendered = render_prompt(task().phase("review"), context)
    assert dict(rendered.sections)["plan_hash"] == PLAN_HASH
```

Run: `uv run pytest -q tests/modules/workflow/application/services/test_task_declared.py`
Expected: `42 passed`.

- [ ] **Step 4: See each test fail for the right reason (RED by flipping)**

Flip one expectation per kind of assertion, run, read the failure, put it back. Each must FAIL, showing the real value from the wired program:

1. Digest: change `TASK_DIGEST = "1c951e88...` to `TASK_DIGEST = "0c951e88...`.
   Run: `uv run pytest -q tests/modules/workflow/application/services/test_task_declared.py -k digest_it_had`
   Expected: FAIL, `assert '1c951e88bc6d…' == '0c951e88bc6d…'`. Put it back.
2. A bound step: in `test_the_worktree_phase_is_the_real_worktree_step` change `parts.worktree.ensure` to `declared_parts(wired()).worktree.ensure` (another program's instance).
   Run: `uv run pytest -q tests/modules/workflow/application/services/test_task_declared.py -k real_worktree_step`
   Expected: FAIL on `phase.run == ...` (two bound methods of different `WorktreeService` instances). Put it back.
3. The literal gate list: delete the line `("verify", verification_passed_gate),` from `GATED_PHASES`.
   Run: `uv run pytest -q tests/modules/workflow/application/services/test_task_declared.py -k "exactly_the_gates"`
   Expected: FAIL, the right side lacks `('verify', <function verification_passed_gate …>)`. Put it back.
4. A healthy row: in `phase_results()` change `"verify": {"passed": True, "detail": ""}` to `"verify": {"passed": False, "detail": "red"}`.
   Run: `uv run pytest -q tests/modules/workflow/application/services/test_task_declared.py -k "verification_passed_gate passes on verify"`
   Expected: FAIL, `assert {'blocked': 'verification', 'detail': 'red'} is None`. Put it back.
5. A blocking gate: in `test_implement_blocked_gate_reads_a_real_dumped_blocked_result_and_blocks` change `implement_result(blocked=True)` to `implement_result()`.
   Run: `uv run pytest -q tests/modules/workflow/application/services/test_task_declared.py -k implement_blocked_gate_reads`
   Expected: FAIL, `assert None == {'blocked': 'implement', ...}`. Put it back.

Then run the whole file again. Expected: `42 passed`.

- [ ] **Step 5: Move the assertions**

Nothing to move: no assertion of this file reads what a fake recorded. Confirm:
Run: `grep -nE "\.calls|\.journal|\.writes|Fake" tests/modules/workflow/application/services/test_task_declared.py`
Expected: no output.

- [ ] **Step 6: Failures and cases that do not survive; no wiring at import**

No case is dropped (no row was produced by a fake's failure). Confirm no `wired(` runs at import time (Review Focus 1):
Run: `grep -nE "^[A-Z_]+ *=.*(wired|built|task|declared)\(" tests/modules/workflow/application/services/test_task_declared.py`
Expected: no output.

Update the test-map note. In `docs/project/engine-test-map/test_prompt.md` line 162 replace

```
| `TASK` is `DeclaredWorkflowsService.task()` over fakes (Finding 6) |
```

with

```
| `TASK` is `DeclaredWorkflowsService.task()` of the wired program (Finding 6) |
```

(only the note column changes; the row's test id is unchanged.)

- [ ] **Step 7: Delete what nothing names; check**

Run: `for f in FakeFiles FakeRepositoryLock FakeScratch FakeSuiteLogs FakeRoleFiles FakeBoardPort; do echo "$f: $(grep -rlw $f tests | grep -v tests/fakes/ | wc -l)"; done; grep -rln "services.declared_workflows import" tests`
Expected: every count above 0, and `declared_workflows` still imported by `helpers.py` and `services/test_declared_workflows_service.py`: nothing is deleted, `tests/architecture/test_fakes_are_edges.py` is untouched.

Run: `uv run pytest -q --durations=10 tests/modules/workflow/application/services/test_task_declared.py`
Expected: `42 passed`, no test over 1 s.

Run: `uv run pytest --collect-only -q tests/modules/workflow/application/services/test_task_declared.py > /tmp/after.txt; diff /tmp/before.txt /tmp/after.txt`
Expected: no lines (`Dropped:` list empty).

Run: `uv run pytest -q tests/architecture`
Expected: all pass.

- [ ] **Step 8: Gates and commit**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

```bash
git add tests/modules/workflow/application/services/test_task_declared.py docs/project/engine-test-map/test_prompt.md
git commit -m "tests(workflow): task_declared runs the real code" -m "test_task_declared reads the task workflow of a new wired program through wired.declared_parts, in place of services/declared_workflows.py's declared() over fakes; bind moved into the file as in test_integrate_declared. Nothing is wired at import: GATED_PHASES and the phase names are literals, compared against the real workflow by test_the_workflow_still_holds_exactly_the_gates_this_suite_covers and the digest test. The digests are unchanged over the real program.

Dropped: none."
```

---

## Self-review

- Spec coverage: recipe steps 1–9 map to Task 1 Steps 1–8 (step 9's gates and commit are Step 8). Deliverable: file runs over `wired(...)` (Step 3), ids kept (Step 7 diff), nothing to delete (Step 7 greps). Test-map row note updated (Step 6).
- Placeholders: none; the full file is given.
- Type consistency: `built() -> Declared`, `task() -> Workflow`, `held_gate(...) -> Callable[..., Any]`, `declared_parts`, `Declared` fields as in `wired.py:200-229`.
- Review Focus: each of the five lines is pinned by a named test or a named check step.
