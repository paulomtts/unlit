# 03.4.5.1 workflow: the task and integrate workflows as declared data — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `agent_timeout` as a pure rule and `DeclaredWorkflowsService`, which builds the fourteen-phase `task` workflow
and the two-phase `integrate` workflow from the bound step methods of the services it holds and checks a workflow
against the role files and the real prompt resolver table, with `am`'s 56 declared-workflow tests reshaped and the four
test maps written.

**Architecture:** `unlit/modules/workflow/application/logic/agent_timeout.py` holds `LAUNCHER_TIMEOUT`,
`AGENT_TIMEOUT_FLOOR` (`LAUNCHER_TIMEOUT + LAUNCHER_MARGIN`) and `agent_timeout(minutes)`.
`unlit/modules/workflow/application/services/declared_workflows_service.py` holds `DeclaredWorkflowsService`, built over
`WorktreeService`, `PlanCheckService`, `DocsCommitService`, `RollupService`, `VerifyService`, `MergeGateService` and the
`RoleFiles` port: `task()` and `integrate()` return `Workflow` records whose `Step.run` and the `resolve` gate are the
held services' bound methods, and `check(workflow)` loads each distinct role once and calls
`Workflow.validate(launcher_timeout=LAUNCHER_TIMEOUT, input_names=INPUT_NAMES, role_errors=...)`. Tests build the
service over the existing fakes through one test-support module.

**Tech Stack:** Python 3.13, pytest, ruff, xarch (`uv run ...`).

**Spec:** `docs/superpowers/specs/03-4-5-1-workflow-the-6eaf7a21.md` (card `6eaf7a21`). Read it first; this plan argues
from it. Parent designs it names: `docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` §3-§7 and
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` §5-§7; also `CLAUDE.md`, `AGENTS.md`,
`docs/project/testing.md`, `docs/project/engine-test-map/README.md`. The `am` source it ports is the pinned checkout
`/home/mtts/Code/agent-manager-pin` (commit `74cc2a0`): `src/agent_manager/workflow/task.py`,
`src/agent_manager/workflow/integrate.py`, `tests/workflow/test_declared.py`, `tests/workflow/test_task.py`,
`tests/workflow/test_integrate.py`, `tests/test_integrate_workflow.py`. Read them; never edit or import them.

## Global Constraints

- Gates, all green at the end of every task: `timeout 600 uv run pytest -q`, `uv run ruff check`,
  `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay).
- Docstrings state the contract only (what a caller can rely on): no `am`, no history, no "spec G2/G4".
- Placement by the profile: run `uv run xarch where <path>` before creating any file. The declared workflows live in
  `application/services/`; do not create `application/workflows/`.
- `pygents` is not used; `pydantic` is not needed in `unlit/` code here.
- Code is brought over as it is: the layout changes (services instead of module constants), never what the workflows
  declare. A defect fixed gets a section in `docs/project/engine-deviations.md`; none is expected, and this plan
  makes none.
- Tests: each in its folder's tier, no private names imported, nothing skipped or `xfail`, no wall clock; every table
  row is a `pytest.param(..., id="<outcome sentence>")` and a table test's body has no `if`, `for`, `while`, `try` or
  `match`.
- Services tests import only `application/services/`, `application/logic/`, `domain/`, `application/ports/`,
  `kernel/` and `tests/fakes/` (through the support module); never an adapter.
- `tests/scenario/` is frozen; the `am` checkout is read, never edited.
- Untouched: `unlit/modules/workflow/application/controller.py`, `unlit/modules/workflow/contract/__init__.py`,
  `unlit/bootstrap/app.py`. No new port, adapter or fake. `test_integrate_workflow.md` is added to no README table.
- Run pytest as `timeout 600 uv run pytest -q` (process safety: never `pkill`/`killall`; stop a stuck run by `timeout`).

## Review Focus

1. **Two calls of `task()` (or `integrate()`) on one service** — a caller expects equal workflows (the spec says so, §4.2),
   and workflows of two services over different ports unequal but with equal digests. Pinned in Task 3 by
   `test_two_builds_are_equal_and_the_digest_does_not_depend_on_the_instances`.
2. **A role file that fails with something other than `RoleBundleError`** (a `PermissionError` from the disk) — a
   caller expects it to propagate unchanged, not be turned into a `WorkflowError` refusal. Pinned in Task 3 by
   `test_a_role_files_failure_that_is_no_bundle_error_propagates_unchanged`.
3. **Two phases sharing one role, and a workflow with no agent phase** — each distinct role is loaded once, in declared
   order, and a steps-only workflow loads nothing. Pinned in Task 3 by
   `test_each_distinct_role_is_loaded_once_in_declared_order`.
4. **Two roles that both fail to load** — the refusal names the first phase in declared order (`explore`), not the
   later broken role's phase. Pinned in Task 3 as the row "of two roles that do not load the one of the earlier phase is
   named" of `test_a_role_that_does_not_load_is_refused`.
5. **A timeout just above the launcher timeout** — one second above `LAUNCHER_TIMEOUT` must pass while equal is refused
   (the bound is strict, not off by one). Pinned in Task 3 as the second row of
   `test_a_timeout_at_the_launcher_timeout_is_refused`.

---

## File structure

| File | Part (`xarch where`) | Task | Responsibility |
|---|---|---|---|
| `unlit/modules/workflow/application/logic/agent_timeout.py` (new) | logic | 1 | `LAUNCHER_TIMEOUT`, `AGENT_TIMEOUT_FLOOR`, `agent_timeout` |
| `tests/modules/workflow/application/logic/test_agent_timeout.py` (new) | unit | 1 | the rule |
| `unlit/modules/workflow/application/services/declared_workflows_service.py` (new) | services | 2, 3 | `task()`, `integrate()` (Task 2), `check()` (Task 3) |
| `tests/modules/workflow/application/services/declared_workflows.py` (new) | test support | 2, 3 | builds the service over fakes; `bind`; role-file stand-ins (Task 3) |
| `tests/modules/workflow/application/services/test_task_declared.py` (new) | integration | 2 | `task()`'s shape, its gates' verdicts, the review brief's `plan_hash` |
| `tests/modules/workflow/application/services/test_integrate_declared.py` (new) | integration | 2 | `integrate()`'s shape, its gates, its brief |
| `tests/modules/workflow/application/services/test_declared_workflows_service.py` (new) | integration | 3 | `check`, timeouts, loops, roles, digest |
| `tests/modules/workflow/adapters/test_critic_briefs.py` (modify) | unit | 4 | the brief half of `am`'s critic-brief test |
| `docs/project/engine-test-map/test_declared.md`, `test_task.md`, `test_integrate.md` (rewrite) | | 5 | maps |
| `docs/project/engine-test-map/test_integrate_workflow.md` (new) | | 5 | map of `am` `tests/test_integrate_workflow.py` |
| `docs/project/engine-test-map/README.md`, `test_phases.md`, `test_prompt.md`, `test_loader.md` (modify) | | 5 | closings, counts, new findings |

Facts the code relies on (checked against the tree):

- `Workflow`, `Step`, `AgentPhase`, `Goto`, `Retry`, `LAUNCHER_MARGIN` are in `unlit/modules/workflow/domain/phases.py`;
  `Workflow.validate(*, launcher_timeout, input_names, role_errors)` raises `WorkflowError` (`.phase`) and chains a
  `role_errors` value as `__cause__`; `Workflow.digest()` names a callable by `module.qualname`, and a bound method
  reports its function's.
- A bound method compares equal (`==`) to another bound method of the same function on the same instance, never with
  `is` (each attribute access makes a new method object). So the tests compare a step's `run` with `==`.
- `INPUT_NAMES`, `INPUT_PRODUCERS`, `render_prompt` are in `application/logic/prompt.py`; `render_prompt` reads the
  context keys `branch`, `base` (for `base_branch`), `plan_path`, `docs_commit` (for `plan_hash`), `merge_tip`,
  `conflict_files`, `commands` (for `verification`).
- The gates are module functions of `application/logic/gates.py`; `has_validated_plan` is in
  `application/logic/plan_check.py`; the result models and `RESULT_MODELS` are in `domain/results.py`.
- Service constructors: `WorktreeService(git, files, lock, stale_base)`, `StaleBaseService(git, lock)`,
  `PlanCheckService(files)`, `DocsCommitService(git, files, backfill)`, `DocsBackfillService(git, scratch, clock)`,
  `RollupService(board)`, `VerifyService(runner, logs)`, `MergeGateService(git, files)`.
- Fakes: `FakeGitPort()`, `FakeFiles()`, `FakeRepositoryLock()`, `FakeScratch()`, `FakeClock(now)`, `FakeBoardPort()`,
  `FakeCommandRunner()`, `FakeSuiteLogs()`, `FakeRoleFiles(bundles)` (raises `RoleBundleError("no such role bundle")`
  for an absent role and raises a held `RoleBundleError` itself).
- The shipped role names are the literal `SHIPPED` of `tests/modules/workflow/adapters/test_packaged_role_files.py`
  (`coder, explorer, plan_critic, planner, resolver, reviewer, spec_author, spec_critic`). The shipped `spec_critic`
  brief names `` `## spec_path` `` and `` `## card` ``; `plan_critic` names `` `## plan_path` `` and `` `## spec_path` ``.

---

### Task 1: The agent timeout rule

**Files:**
- Create: `unlit/modules/workflow/application/logic/agent_timeout.py`
- Test: `tests/modules/workflow/application/logic/test_agent_timeout.py`

**Interfaces:**
- Consumes: `LAUNCHER_MARGIN: timedelta` from `unlit/modules/workflow/domain/phases.py` (five minutes).
- Produces: `LAUNCHER_TIMEOUT: timedelta` (1800 s), `AGENT_TIMEOUT_FLOOR: timedelta` (2100 s),
  `agent_timeout(minutes: int) -> timedelta`, all in `unlit.modules.workflow.application.logic.agent_timeout`.

- [ ] **Step 1: Check the placement**

Run: `uv run xarch where unlit/modules/workflow/application/logic/agent_timeout.py`
Expected: `part: application/logic/ in module 'workflow'`, `tested by: unit tier: tests/modules/workflow/application/logic/test_agent_timeout.py`.

- [ ] **Step 2: Write the failing test**

Create `tests/modules/workflow/application/logic/test_agent_timeout.py`:

```python
from datetime import timedelta

import pytest

from unlit.modules.workflow.application.logic.agent_timeout import AGENT_TIMEOUT_FLOOR, LAUNCHER_TIMEOUT, agent_timeout
from unlit.modules.workflow.domain.phases import LAUNCHER_MARGIN


def test_the_launcher_timeout_is_thirty_minutes():
    assert LAUNCHER_TIMEOUT == timedelta(minutes=30)


def test_the_floor_is_the_launcher_timeout_plus_the_one_margin():
    assert LAUNCHER_MARGIN == timedelta(minutes=5)
    assert AGENT_TIMEOUT_FLOOR == LAUNCHER_TIMEOUT + LAUNCHER_MARGIN
    assert AGENT_TIMEOUT_FLOOR == timedelta(seconds=2100)


@pytest.mark.parametrize("minutes, timeout", [
    pytest.param(20, AGENT_TIMEOUT_FLOOR, id="twenty minutes is raised to the floor"),
    pytest.param(35, AGENT_TIMEOUT_FLOOR, id="thirty-five minutes is the floor itself"),
    pytest.param(36, timedelta(minutes=36), id="thirty-six minutes is above the floor and kept"),
    pytest.param(90, timedelta(minutes=90), id="ninety minutes is kept"),
])
def test_agent_timeout(minutes, timeout):
    assert agent_timeout(minutes) == timeout
```

- [ ] **Step 3: Run it to verify it fails**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/logic/test_agent_timeout.py`
Expected: FAIL, collection error `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.agent_timeout'`.

- [ ] **Step 4: Write the rule**

Create `unlit/modules/workflow/application/logic/agent_timeout.py`:

```python
"""How long an agent phase may run: never less than a floor strictly above the launcher's own timeout."""

from datetime import timedelta

from unlit.modules.workflow.domain.phases import LAUNCHER_MARGIN

LAUNCHER_TIMEOUT: timedelta = timedelta(seconds=1800)
"""How long the launcher lets one agent process run."""

AGENT_TIMEOUT_FLOOR: timedelta = LAUNCHER_TIMEOUT + LAUNCHER_MARGIN
"""The lowest agent-phase timeout, strictly above `LAUNCHER_TIMEOUT`."""


def agent_timeout(minutes: int) -> timedelta:
    """`minutes` as a timeout, raised to `AGENT_TIMEOUT_FLOOR` when it is not above it."""
    return max(timedelta(minutes=minutes), AGENT_TIMEOUT_FLOOR)
```

The margin is `LAUNCHER_MARGIN`, imported; the five minutes are not written a second time.

- [ ] **Step 5: Run the test to verify it passes**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/logic/test_agent_timeout.py`
Expected: `6 passed`.

- [ ] **Step 6: Run the gates**

Run: `uv run ruff check && uv run xarch check --strict && timeout 600 uv run pytest -q`
Expected: `All checks passed!`, `OK: no violations`, every test passes.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/application/logic/agent_timeout.py tests/modules/workflow/application/logic/test_agent_timeout.py
git commit -m "feat(workflow): agent_timeout raises a chosen timeout to a floor above the launcher's"
```

---

### Task 2: `DeclaredWorkflowsService.task()` and `.integrate()`

**Files:**
- Create: `unlit/modules/workflow/application/services/declared_workflows_service.py`
- Create: `tests/modules/workflow/application/services/declared_workflows.py` (test support, like `worktree_answers.py`)
- Test: `tests/modules/workflow/application/services/test_task_declared.py`
- Test: `tests/modules/workflow/application/services/test_integrate_declared.py`

**Interfaces:**
- Consumes: `agent_timeout` (Task 1); the services listed under "Facts"; the gates of `application/logic/gates.py`;
  `has_validated_plan`; the result models of `domain/results.py`; `Workflow`, `Step`, `AgentPhase`, `Goto`, `Retry`.
- Produces:
  - `DeclaredWorkflowsService(worktree: WorktreeService, plan_check: PlanCheckService, docs_commit: DocsCommitService,
    rollup: RollupService, verify: VerifyService, merge_gate: MergeGateService, roles: RoleFiles)`, with
    `task() -> Workflow` and `integrate() -> Workflow`.
  - In `tests/modules/workflow/application/services/declared_workflows.py`: `ROLES: tuple[str, ...]`, `POLICY`, `NOW`,
    `bundle(role: str) -> RoleBundle`, `role_files(**held: RoleBundle | RoleBundleError | None) -> FakeRoleFiles`,
    the frozen dataclass `Declared(service, worktree, plan_check, docs_commit, rollup, verify, merge_gate)`,
    `declared(roles: RoleFiles | None = None) -> Declared`, and
    `bind(gate: Callable[..., object], values: Mapping[str, object]) -> dict[str, object]`.

- [ ] **Step 1: Check the placements**

Run:
```bash
uv run xarch where unlit/modules/workflow/application/services/declared_workflows_service.py
uv run xarch where tests/modules/workflow/application/services/declared_workflows.py
uv run xarch where tests/modules/workflow/application/services/test_task_declared.py
```
Expected: `application/services/ in module 'workflow'`; the support file `kind: support, integration tier`; the test
`kind: test, integration tier`.

- [ ] **Step 2: Write the test support module**

Create `tests/modules/workflow/application/services/declared_workflows.py`:

```python
"""A `DeclaredWorkflowsService` built over fakes, with the services it holds; the role files it reads, holding one valid
bundle per role of both workflows unless told otherwise; and the binding of a gate's arguments by parameter name."""

import inspect
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime

from tests.fakes.fake_board_port import FakeBoardPort
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_files import FakeFiles
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.fake_repository_lock import FakeRepositoryLock
from tests.fakes.fake_role_files import FakeRoleFiles
from tests.fakes.fake_scratch import FakeScratch
from tests.fakes.fake_suite_logs import FakeSuiteLogs
from unlit.modules.workflow.application.ports.role_files import RoleFiles
from unlit.modules.workflow.application.services.declared_workflows_service import DeclaredWorkflowsService
from unlit.modules.workflow.application.services.docs_backfill_service import DocsBackfillService
from unlit.modules.workflow.application.services.docs_commit_service import DocsCommitService
from unlit.modules.workflow.application.services.merge_gate_service import MergeGateService
from unlit.modules.workflow.application.services.plan_check_service import PlanCheckService
from unlit.modules.workflow.application.services.rollup import RollupService
from unlit.modules.workflow.application.services.stale_base_service import StaleBaseService
from unlit.modules.workflow.application.services.verify import VerifyService
from unlit.modules.workflow.application.services.worktree_service import WorktreeService
from unlit.modules.workflow.domain.errors import RoleBundleError
from unlit.modules.workflow.domain.roles import Policy, RoleBundle

ROLES = ("coder", "explorer", "plan_critic", "planner", "resolver", "reviewer", "spec_author", "spec_critic")
POLICY = Policy(allowed_tools=["Read"], default_model={"claude": "sonnet"}, max_attempts=1)
NOW = datetime(2026, 12, 3, tzinfo=UTC)


def bundle(role: str) -> RoleBundle:
    """A valid bundle of the role `role`."""
    return RoleBundle(name=role, system=f"Standing instructions for the {role} role.\n", policy=POLICY)


def role_files(**held: RoleBundle | RoleBundleError | None) -> FakeRoleFiles:
    """`FakeRoleFiles` holding `bundle(role)` for every role of `ROLES`; a keyword holds its value for that role
    instead, and `None` leaves the role out."""
    entries: dict[str, RoleBundle | RoleBundleError | None] = {role: bundle(role) for role in ROLES} | held
    return FakeRoleFiles({role: entry for role, entry in entries.items() if entry is not None})


@dataclass(frozen=True)
class Declared:
    """The service, and the very service instances whose bound methods its workflows hold."""

    service: DeclaredWorkflowsService
    worktree: WorktreeService
    plan_check: PlanCheckService
    docs_commit: DocsCommitService
    rollup: RollupService
    verify: VerifyService
    merge_gate: MergeGateService


def declared(roles: RoleFiles | None = None) -> Declared:
    """A `DeclaredWorkflowsService` over fresh fakes, reading `roles`, else `role_files()`."""
    git = FakeGitPort()
    files = FakeFiles()
    lock = FakeRepositoryLock()
    worktree = WorktreeService(git, files, lock, StaleBaseService(git, lock))
    plan_check = PlanCheckService(files)
    docs_commit = DocsCommitService(git, files, DocsBackfillService(git, FakeScratch(), FakeClock(NOW)))
    rollup = RollupService(FakeBoardPort())
    verify = VerifyService(FakeCommandRunner(), FakeSuiteLogs())
    merge_gate = MergeGateService(git, files)
    service = DeclaredWorkflowsService(
        worktree, plan_check, docs_commit, rollup, verify, merge_gate, role_files() if roles is None else roles
    )
    return Declared(service, worktree, plan_check, docs_commit, rollup, verify, merge_gate)


def bind(gate: Callable[..., object], values: Mapping[str, object]) -> dict[str, object]:
    """The keyword arguments `gate` takes from `values`, by parameter name: a parameter with no default must be a key of
    `values` (`KeyError` otherwise); one with a default is taken only when it is."""
    parameters = inspect.signature(gate).parameters.values()
    return {p.name: values[p.name] for p in parameters if p.name in values or p.default is inspect.Parameter.empty}
```

- [ ] **Step 3: Write the failing `task()` tests**

Create `tests/modules/workflow/application/services/test_task_declared.py`. The shape tests are `am`'s
`tests/workflow/test_task.py:59-449` with `is` → `==` for a step's `run`; the verdict tests call the gate the declared
phase holds (`held_gate`, or the parametrisation built from `TASK` itself) with the arguments `bind` takes by parameter
name from `values_for`'s table; the expected verdicts are `am`'s, verbatim.

```python
from typing import Any

import pytest

from tests.modules.workflow.application.services.declared_workflows import bind, declared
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
from unlit.modules.workflow.domain.phases import AgentPhase, Retry, Step
from unlit.modules.workflow.domain.results import (
    RESULT_MODELS,
    CriticResult,
    ExploreResult,
    ImplementResult,
    PlanResult,
    ReviewResult,
    SpecResult,
    Verification,
)

BUILT = declared()
TASK = BUILT.service.task()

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
    names = TASK.phase_names
    earlier = {name: results[name] for name in names[: names.index(phase_name)] if name in results}
    return {**CONTEXT, **earlier, "result": own, phase_name: own}


def held_gate(phase_name: str, name: str):
    """The gate named `name` that the declared phase `phase_name` holds."""
    return next(gate for gate in TASK.phase(phase_name).gates if gate.__name__ == name)


GATED_PHASES = [(phase.name, gate) for phase in TASK.phases for gate in phase.gates]
HEALTHY = [pytest.param(name, gate, id=f"{gate.__name__} passes on {name}") for name, gate in GATED_PHASES]


def test_task_has_the_fourteen_phases_in_order():
    assert TASK.name == "task"
    assert tuple((phase.name, type(phase)) for phase in TASK.phases) == EXPECTED_PHASES


def test_the_worktree_phase_is_the_real_worktree_step():
    phase = TASK.phase("worktree")
    assert isinstance(phase, Step)
    assert phase.run == BUILT.worktree.ensure
    assert dict(phase.args) == {"fast_forward": True}


def test_no_agent_phase_precedes_the_worktree_phase():
    names = list(TASK.phase_names)
    agent_indexes = [index for index, phase in enumerate(TASK.phases) if isinstance(phase, AgentPhase)]
    assert "worktree" in names
    assert len(agent_indexes) == 7
    assert names.index("worktree") < min(agent_indexes)


def test_plan_check_skips_forward_to_docs_commit_when_a_plan_exists():
    phase = TASK.phase("plan_check")
    assert isinstance(phase, Step)
    assert phase.run == BUILT.plan_check.find_validated_plan
    assert phase.when is has_validated_plan
    assert phase.skip_to == "docs_commit"


def test_docs_commit_sits_between_the_marker_and_the_coder():
    phase = TASK.phase("docs_commit")
    assert isinstance(phase, Step)
    assert phase.run == BUILT.docs_commit.commit_documents
    assert dict(phase.args) == {}
    assert phase.gates == (stale_branch_gate,)
    assert phase.best_effort is False
    assert phase.when is None
    assert phase.skip_to is None
    names = TASK.phase_names
    assert names.index("mark_validated") < names.index("docs_commit") < names.index("implement")


def test_mark_validated_stamps_the_plan_between_validation_and_implement():
    phase = TASK.phase("mark_validated")
    assert isinstance(phase, Step)
    assert phase.run == BUILT.plan_check.mark_validated
    assert dict(phase.args) == {}
    assert phase.gates == ()
    assert phase.best_effort is False
    assert phase.when is None
    assert phase.skip_to is None
    names = TASK.phase_names
    assert names.index("validate_plan") < names.index("mark_validated") < names.index("implement")


@pytest.mark.parametrize("phase_name, status", [
    pytest.param("mark_in_progress", "in_progress", id="mark_in_progress sets in_progress at best effort"),
    pytest.param("mark_done", "done", id="mark_done sets done at best effort"),
])
def test_the_rollup_phases_are_best_effort_with_their_status(phase_name, status):
    phase = TASK.phase(phase_name)
    assert isinstance(phase, Step)
    assert (phase.run, dict(phase.args), phase.best_effort) == (BUILT.rollup.set_status, {"status": status}, True)


def test_verify_runs_the_suite_and_gates_on_it_passing():
    phase = TASK.phase("verify")
    assert isinstance(phase, Step)
    assert phase.run == BUILT.verify.run_suite
    assert phase.gates == (verification_passed_gate,)
    assert dict(phase.args) == {}
    assert phase.best_effort is False


def test_explore_carries_both_gates_and_its_retry_policy():
    phase = TASK.phase("explore")
    assert isinstance(phase, AgentPhase)
    assert phase.role == "explorer"
    assert phase.inputs == ("card", "parent_story", "repo_docs", "verification")
    assert phase.result is ExploreResult
    assert phase.gates == (exploration_output_gate, verification_gate)
    assert phase.retry == Retry(2, ("schema_invalid", "gate_failed"))


def test_spec_declares_the_spec_result_and_still_writes_the_specs_document():
    phase = TASK.phase("spec")
    assert isinstance(phase, AgentPhase)
    assert phase.role == "spec_author"
    assert phase.inputs == ("card", "explore", "spec_path", "feedback")
    assert phase.result is SpecResult
    assert phase.writes == "docs/superpowers/specs/{stem}.md"
    assert phase.gates == ()
    assert phase.retry is None


def test_plan_declares_the_plan_result_and_writes_the_plans_document():
    phase = TASK.phase("plan")
    assert isinstance(phase, AgentPhase)
    assert phase.role == "planner"
    assert phase.result is PlanResult
    assert phase.writes == "docs/superpowers/plans/{stem}.md"
    assert phase.gates == ()
    assert phase.retry is None


def test_every_agent_phase_declares_a_result():
    agent_phases = [phase for phase in TASK.phases if isinstance(phase, AgentPhase)]
    assert len(agent_phases) == 7
    assert [phase.name for phase in agent_phases if phase.result is None] == []


def test_review_carries_its_three_gates_blockers_first():
    phase = TASK.phase("review")
    assert isinstance(phase, AgentPhase)
    assert phase.role == "reviewer"
    assert phase.result is ReviewResult
    assert phase.gates == (review_blockers_gate, review_gate, plan_hash_gate_adapter)
    assert phase.inputs == ("branch", "base_branch", "plan_path", "plan_hash")


def test_the_plan_hash_gate_is_the_adapter_not_the_bare_gate():
    gates = TASK.phase("review").gates
    assert plan_hash_gate_adapter in gates
    assert plan_hash_gate not in gates
    assert plan_hash_gate_adapter is not plan_hash_gate


def test_implement_is_handed_the_plan_hash_last_after_the_documents():
    phase = TASK.phase("implement")
    assert isinstance(phase, AgentPhase)
    assert phase.role == "coder"
    assert phase.result is ImplementResult
    assert phase.inputs == ("plan_path", "spec_path", "branch", "base_branch", "plan_hash")
    assert phase.gates == (implement_blocked_gate,)
    assert phase.retry is None


def test_no_phase_declares_plan_hash_before_docs_commit_runs():
    names = TASK.phase_names
    declaring = [phase.name for phase in TASK.phases if isinstance(phase, AgentPhase) and "plan_hash" in phase.inputs]
    assert declaring == ["implement", "review"]
    assert all(names.index("docs_commit") < names.index(name) for name in declaring)


def test_every_declared_result_model_is_in_the_shipped_table():
    models = [phase.result for phase in TASK.phases if isinstance(phase, AgentPhase) and phase.result is not None]
    assert len(models) == 7
    assert [RESULT_MODELS[model.__name__] for model in models] == models


def test_both_validation_phases_declare_the_same_critic_model():
    spec_phase = TASK.phase("validate_spec")
    plan_phase = TASK.phase("validate_plan")
    assert isinstance(spec_phase, AgentPhase) and isinstance(plan_phase, AgentPhase)
    assert spec_phase.result is plan_phase.result is CriticResult


@pytest.mark.parametrize("phase_name, inputs", [
    pytest.param("validate_spec", ("card", "spec_path"), id="validate_spec reads the card and the spec"),
    pytest.param("validate_plan", ("spec_path", "plan_path"), id="validate_plan reads the spec and the plan"),
])
def test_each_critic_phase_declares_the_inputs_its_brief_may_name(phase_name, inputs):
    assert TASK.phase(phase_name).inputs == inputs


def test_the_workflow_still_holds_exactly_the_gates_this_suite_covers():
    assert GATED_PHASES == [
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


@pytest.mark.parametrize("phase_name, gate", HEALTHY)
def test_every_gate_passes_on_a_healthy_run(phase_name, gate):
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
    rendered = render_prompt(TASK.phase("review"), context)
    assert dict(rendered.sections)["plan_hash"] == PLAN_HASH
```

- [ ] **Step 4: Write the failing `integrate()` tests**

Create `tests/modules/workflow/application/services/test_integrate_declared.py`:

```python
import json

from tests.modules.workflow.application.services.declared_workflows import bind, declared
from unlit.modules.workflow.application.logic.gates import verification_passed_gate
from unlit.modules.workflow.application.logic.prompt import INPUT_PRODUCERS, render_prompt
from unlit.modules.workflow.domain.phases import AgentPhase, Retry, Step
from unlit.modules.workflow.domain.results import RESULT_MODELS, ResolveResult

BUILT = declared()
INTEGRATE = BUILT.service.integrate()

RESOLVE_INPUTS = ("branch", "base_branch", "merge_tip", "conflict_files", "verification")
SUITE = ["uv run pytest"]
INTEGRATION_BRANCH = "m5-integrate"
BASE_BRANCH = "main"
MERGE_TIP = "m5/story-the-resolver-5216cbee"
CONFLICT_FILES = ["unlit/modules/workflow/application/logic/prompt.py", "docs/notes with space.md"]
GREEN = {"passed": True, "verified": [], "detail": ""}


def test_integrate_is_resolve_then_verify_with_no_worktree_phase():
    assert INTEGRATE.name == "integrate"
    assert tuple((phase.name, type(phase)) for phase in INTEGRATE.phases) == (("resolve", AgentPhase), ("verify", Step))
    assert INTEGRATE.phase_names == ("resolve", "verify")
    assert "worktree" not in INTEGRATE.phase_names


def test_resolve_is_the_resolver_judged_by_the_merge_gate_with_two_attempts():
    phase = INTEGRATE.phase("resolve")
    assert isinstance(phase, AgentPhase)
    assert phase.role == "resolver"
    assert phase.inputs == RESOLVE_INPUTS
    assert phase.result is ResolveResult
    assert RESULT_MODELS["ResolveResult"] is ResolveResult
    assert phase.gates == (BUILT.merge_gate.merge_completed_gate,)
    assert phase.writes is None
    assert phase.retry == Retry(2, ("gate_failed", "schema_invalid"))


def test_verify_is_shaped_exactly_like_the_task_workflows_verify():
    phase = INTEGRATE.phase("verify")
    assert isinstance(phase, Step)
    assert phase.run == BUILT.verify.run_suite
    assert phase.gates == (verification_passed_gate,)
    assert dict(phase.args) == {}
    assert phase.best_effort is False
    assert phase.when is None
    assert phase.skip_to is None
    assert phase == BUILT.service.task().phase("verify")


def test_no_resolve_input_is_produced_by_another_phase():
    assert INTEGRATE.phase("resolve").inputs == RESOLVE_INPUTS
    assert not set(RESOLVE_INPUTS) & set(INPUT_PRODUCERS)


def test_the_workflow_still_holds_exactly_the_gates_this_suite_covers():
    assert [(phase.name, gate) for phase in INTEGRATE.phases for gate in phase.gates] == [
        ("resolve", BUILT.merge_gate.merge_completed_gate),
        ("verify", verification_passed_gate),
    ]


def test_the_verification_gate_passes_a_green_suite_on_the_verify_phase():
    gate = INTEGRATE.phase("verify").gates[0]
    resolved = ResolveResult(resolved=True, summary="kept both stories' edits in both files").model_dump(mode="json")
    values = {"resolve": resolved, "result": GREEN, "verify": GREEN}
    assert gate(**bind(gate, values)) is None


def test_every_resolve_input_renders_through_the_shipped_table():
    context = {
        "branch": INTEGRATION_BRANCH,
        "base": BASE_BRANCH,
        "merge_tip": MERGE_TIP,
        "conflict_files": list(CONFLICT_FILES),
        "commands": list(SUITE),
    }
    rendered = render_prompt(INTEGRATE.phase("resolve"), context)
    assert rendered.inputs == RESOLVE_INPUTS
    assert rendered.text.startswith("# phase: resolve\n# role: resolver\n")
    bodies = dict(rendered.sections)
    assert bodies["branch"] == INTEGRATION_BRANCH
    assert bodies["base_branch"] == BASE_BRANCH
    assert bodies["merge_tip"] == MERGE_TIP
    assert json.loads(bodies["conflict_files"]) == CONFLICT_FILES
    assert json.loads(bodies["verification"]) == SUITE
```

- [ ] **Step 5: Run them to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/services/test_task_declared.py tests/modules/workflow/application/services/test_integrate_declared.py`
Expected: FAIL, collection errors `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.services.declared_workflows_service'`.

- [ ] **Step 6: Write the service**

Create `unlit/modules/workflow/application/services/declared_workflows_service.py`. Every field is `am`'s
`workflow/task.py:43-119` and `workflow/integrate.py:20-31`, a field not listed keeps its default; `_verify_phase`
builds the one `verify` step both workflows hold, so `integrate().phase("verify") == task().phase("verify")`.

```python
"""The `task` and `integrate` workflows, built from the steps of the services they are given, and the check that a
workflow may run."""

from unlit.modules.workflow.application.logic.agent_timeout import agent_timeout
from unlit.modules.workflow.application.logic.gates import (
    critic_blockers_gate,
    exploration_output_gate,
    implement_blocked_gate,
    plan_hash_gate_adapter,
    review_blockers_gate,
    review_gate,
    stale_branch_gate,
    verification_gate,
    verification_passed_gate,
)
from unlit.modules.workflow.application.logic.plan_check import has_validated_plan
from unlit.modules.workflow.application.ports.role_files import RoleFiles
from unlit.modules.workflow.application.services.docs_commit_service import DocsCommitService
from unlit.modules.workflow.application.services.merge_gate_service import MergeGateService
from unlit.modules.workflow.application.services.plan_check_service import PlanCheckService
from unlit.modules.workflow.application.services.rollup import RollupService
from unlit.modules.workflow.application.services.verify import VerifyService
from unlit.modules.workflow.application.services.worktree_service import WorktreeService
from unlit.modules.workflow.domain.phases import AgentPhase, Goto, Retry, Step, Workflow
from unlit.modules.workflow.domain.results import (
    CriticResult,
    ExploreResult,
    ImplementResult,
    PlanResult,
    ResolveResult,
    ReviewResult,
    SpecResult,
)


class DeclaredWorkflowsService:
    """Builds the declared workflows over the services it holds, and refuses a workflow that must not run."""

    def __init__(
        self,
        worktree: WorktreeService,
        plan_check: PlanCheckService,
        docs_commit: DocsCommitService,
        rollup: RollupService,
        verify: VerifyService,
        merge_gate: MergeGateService,
        roles: RoleFiles,
    ) -> None:
        self._worktree = worktree
        self._plan_check = plan_check
        self._docs_commit = docs_commit
        self._rollup = rollup
        self._verify = verify
        self._merge_gate = merge_gate
        self._roles = roles

    def task(self) -> Workflow:
        """The fourteen-phase `task` workflow, its steps the bound methods of the held services; two calls give equal
        workflows."""
        return Workflow("task", (
            Step("worktree", self._worktree.ensure, args={"fast_forward": True}),
            AgentPhase(
                "explore",
                role="explorer",
                inputs=("card", "parent_story", "repo_docs", "verification"),
                result=ExploreResult,
                gates=(exploration_output_gate, verification_gate),
                retry=Retry(2, ("schema_invalid", "gate_failed")),
                timeout=agent_timeout(20),
            ),
            Step("mark_in_progress", self._rollup.set_status, args={"status": "in_progress"}, best_effort=True),
            Step("plan_check", self._plan_check.find_validated_plan, when=has_validated_plan, skip_to="docs_commit"),
            AgentPhase(
                "spec",
                role="spec_author",
                inputs=("card", "explore", "spec_path", "feedback"),
                result=SpecResult,
                writes="docs/superpowers/specs/{stem}.md",
                timeout=agent_timeout(30),
            ),
            AgentPhase(
                "validate_spec",
                role="spec_critic",
                inputs=("card", "spec_path"),
                result=CriticResult,
                gates=(critic_blockers_gate,),
                timeout=agent_timeout(20),
                on_fail=Goto("spec"),
            ),
            AgentPhase(
                "plan",
                role="planner",
                inputs=("spec_path", "plan_path", "feedback"),
                result=PlanResult,
                writes="docs/superpowers/plans/{stem}.md",
                timeout=agent_timeout(30),
            ),
            AgentPhase(
                "validate_plan",
                role="plan_critic",
                inputs=("spec_path", "plan_path"),
                result=CriticResult,
                gates=(critic_blockers_gate,),
                timeout=agent_timeout(20),
                on_fail=Goto("plan"),
            ),
            Step("mark_validated", self._plan_check.mark_validated),
            Step("docs_commit", self._docs_commit.commit_documents, gates=(stale_branch_gate,)),
            AgentPhase(
                "implement",
                role="coder",
                inputs=("plan_path", "spec_path", "branch", "base_branch", "plan_hash"),
                result=ImplementResult,
                gates=(implement_blocked_gate,),
                timeout=agent_timeout(90),
            ),
            AgentPhase(
                "review",
                role="reviewer",
                inputs=("branch", "base_branch", "plan_path", "plan_hash"),
                result=ReviewResult,
                gates=(review_blockers_gate, review_gate, plan_hash_gate_adapter),
                timeout=agent_timeout(45),
            ),
            self._verify_phase(),
            Step("mark_done", self._rollup.set_status, args={"status": "done"}, best_effort=True),
        ))

    def integrate(self) -> Workflow:
        """The `integrate` workflow: `resolve`, judged by the held merge gate, then the `task` workflow's `verify`; two
        calls give equal workflows."""
        return Workflow("integrate", (
            AgentPhase(
                "resolve",
                role="resolver",
                inputs=("branch", "base_branch", "merge_tip", "conflict_files", "verification"),
                result=ResolveResult,
                gates=(self._merge_gate.merge_completed_gate,),
                retry=Retry(2, ("gate_failed", "schema_invalid")),
                timeout=agent_timeout(30),
            ),
            self._verify_phase(),
        ))

    def _verify_phase(self) -> Step:
        return Step("verify", self._verify.run_suite, gates=(verification_passed_gate,))
```

- [ ] **Step 7: Run the tests to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/services/test_task_declared.py tests/modules/workflow/application/services/test_integrate_declared.py`
Expected: `49 passed` (42 in `test_task_declared.py`, 7 in `test_integrate_declared.py`).

- [ ] **Step 8: Run the gates**

Run: `uv run ruff check && uv run xarch check --strict && timeout 600 uv run pytest -q`
Expected: `All checks passed!`, `OK: no violations`, every test passes. (`xarch` must not report
`declared_workflows_service.py` as a file no integration test reaches: the two test files reach it.)

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/workflow/application/services/declared_workflows_service.py tests/modules/workflow/application/services/declared_workflows.py tests/modules/workflow/application/services/test_task_declared.py tests/modules/workflow/application/services/test_integrate_declared.py
git commit -m "feat(workflow): DeclaredWorkflowsService builds the task and integrate workflows from its services' steps"
```

---

### Task 3: `DeclaredWorkflowsService.check()`

**Files:**
- Modify: `unlit/modules/workflow/application/services/declared_workflows_service.py` (imports; add `check` before `_verify_phase`)
- Modify: `tests/modules/workflow/application/services/declared_workflows.py` (add two role-file stand-ins)
- Test: `tests/modules/workflow/application/services/test_declared_workflows_service.py`

**Interfaces:**
- Consumes: `LAUNCHER_TIMEOUT`, `agent_timeout` (Task 1); `INPUT_NAMES` from `application/logic/prompt.py`;
  `RoleBundleError` from `domain/errors.py`; `RoleFiles.load(name) -> RoleBundle`; `declared`, `role_files` (Task 2).
- Produces: `DeclaredWorkflowsService.check(workflow: Workflow) -> None`; in the support module
  `CountingRoleFiles()` (a `FakeRoleFiles` over `role_files()`'s bundles with `loaded: list[str]`) and
  `UnreadableRoleFiles()` (`load` raises `PermissionError(13, "Permission denied", name)`).

- [ ] **Step 1: Add the role-file stand-ins to the support module**

In `tests/modules/workflow/application/services/declared_workflows.py`, insert these two classes between
`role_files` and `@dataclass(frozen=True)` / `class Declared`:

```python
class CountingRoleFiles(FakeRoleFiles):
    """`role_files()`, recording in `loaded` every role name `load` was asked for, in order."""

    def __init__(self) -> None:
        super().__init__(role_files().bundles)
        self.loaded: list[str] = []

    def load(self, name: str) -> RoleBundle:
        self.loaded.append(name)
        return super().load(name)


class UnreadableRoleFiles:
    """Role files whose every `load` raises `PermissionError` naming the role as its `filename`."""

    def names(self) -> list[str]:
        return list(ROLES)

    def load(self, name: str) -> RoleBundle:
        raise PermissionError(13, "Permission denied", name)
```

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/workflow/application/services/test_declared_workflows_service.py`:

```python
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
```

`test_both_workflows_pass_the_check` through `test_integrate_declares_no_loop_and_no_feedback` are `am`'s
`tests/workflow/test_declared.py:29-104`; the rest are added (spec §6.2 and the Review Focus).

- [ ] **Step 3: Run them to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/services/test_declared_workflows_service.py`
Expected: `13 failed, 7 passed`: every test calling `check` fails with
`AttributeError: 'DeclaredWorkflowsService' object has no attribute 'check'`; the timeout, critic, loop, shipped-roles
and digest tests pass already, since they read `task()` and `integrate()` from Task 2.

- [ ] **Step 4: Write `check`**

In `unlit/modules/workflow/application/services/declared_workflows_service.py`, change the imports:

```python
from unlit.modules.workflow.application.logic.agent_timeout import LAUNCHER_TIMEOUT, agent_timeout
```

(replacing `from unlit.modules.workflow.application.logic.agent_timeout import agent_timeout`), add after the
`has_validated_plan` import:

```python
from unlit.modules.workflow.application.logic.prompt import INPUT_NAMES
```

add after the `worktree_service` import:

```python
from unlit.modules.workflow.domain.errors import RoleBundleError
```

and insert this method between `integrate` and `_verify_phase`:

```python
    def check(self, workflow: Workflow) -> None:
        """Refuse `workflow` with a `WorkflowError` naming the first phase at fault, or return `None`.

        Each distinct role of its agent phases is loaded once, in declared order; a role whose load raises
        `RoleBundleError` is refused, that error the refusal's `__cause__`, and any other exception of the load
        propagates as it is. The inputs are checked against `INPUT_NAMES` and every timeout against `LAUNCHER_TIMEOUT`.
        """
        role_errors: dict[str, Exception] = {}
        for role in dict.fromkeys(phase.role for phase in workflow.phases if isinstance(phase, AgentPhase)):
            try:
                self._roles.load(role)
            except RoleBundleError as error:
                role_errors[role] = error
        workflow.validate(launcher_timeout=LAUNCHER_TIMEOUT, input_names=INPUT_NAMES, role_errors=role_errors)

```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/services/`
Expected: every test passes; `test_declared_workflows_service.py` gives `20 passed`.

- [ ] **Step 6: Run the gates**

Run: `uv run ruff check && uv run xarch check --strict && timeout 600 uv run pytest -q`
Expected: `All checks passed!`, `OK: no violations`, every test passes.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/application/services/declared_workflows_service.py tests/modules/workflow/application/services/declared_workflows.py tests/modules/workflow/application/services/test_declared_workflows_service.py
git commit -m "feat(workflow): DeclaredWorkflowsService.check loads every role and validates against the real resolver table"
```

---

### Task 4: The critic brief half

**Files:**
- Modify: `tests/modules/workflow/adapters/test_critic_briefs.py`

**Interfaces:**
- Consumes: the file's existing `shipped(role: str) -> RoleBundle`.
- Produces: `test_each_critic_brief_names_only_its_phases_inputs`, parametrised over the two tuples
  `("card", "spec_path")` and `("spec_path", "plan_path")` that Task 2's
  `test_each_critic_phase_declares_the_inputs_its_brief_may_name` pins on the phases.

This half pins text the role files already ship, so it passes as soon as it is written; to see it fail, change the
`plan_critic` tuple to `("spec_path",)` once, run it (FAIL: `assert {'plan_path', 'spec_path'} <= {'spec_path'}`), and
put it back.

- [ ] **Step 1: Write the test**

Add `import re` as the first line of `tests/modules/workflow/adapters/test_critic_briefs.py`, followed by a blank line
(so the file starts `import re`, blank line, `import pytest`), and append at the end of the file:

```python


@pytest.mark.parametrize("role, inputs", [
    pytest.param("spec_critic", ("card", "spec_path"), id="the spec_critic brief names only the card and the spec"),
    pytest.param("plan_critic", ("spec_path", "plan_path"), id="the plan_critic brief names only the spec and the plan"),
])
def test_each_critic_brief_names_only_its_phases_inputs(role, inputs):
    named = set(re.findall(r"`## (\w+)`", shipped(role).system))
    assert named
    assert named <= set(inputs)
```

- [ ] **Step 2: Run it**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/adapters/test_critic_briefs.py -k names_only`
Expected: `2 passed`.

- [ ] **Step 3: Run the gates**

Run: `uv run ruff check && uv run xarch check --strict && timeout 600 uv run pytest -q`
Expected: all green.

- [ ] **Step 4: Commit**

```bash
git add tests/modules/workflow/adapters/test_critic_briefs.py
git commit -m "test(workflow): each critic brief names only the inputs its phase declares"
```

---

### Task 5: The test maps and their findings

**Files:**
- Rewrite: `docs/project/engine-test-map/test_declared.md`, `test_task.md`, `test_integrate.md`
- Create: `docs/project/engine-test-map/test_integrate_workflow.md`
- Modify: `docs/project/engine-test-map/README.md`, `test_phases.md`, `test_prompt.md`, `test_loader.md`

**Interfaces:**
- Consumes: the test names of Tasks 1-4, exactly as written there (the meta-test
  `tests/architecture/test_map_rows_name_real_tests.py` checks every non-`left` row names a defined function).
- Produces: maps whose every Findings entry ends with a closing `tests/architecture/test_findings_name_their_closing.py`
  accepts ("Closed by card `6eaf7a21`.", "Milestone 4, …", "Milestone 5: …", "None, by design.").

Counts (spec §6.6, §7): `test_declared.md` 10 tests, 7 mapped, 3 left, 5 added; `test_task.md` 30 / 29 / 1 / 0;
`test_integrate.md` 10 / 6 / 4 / 0 (row 84 is `left` naming its test, a part-proof); `test_integrate_workflow.md`
6 / 0 / 6 / 0; `test_prompt.md` 87 / 83 / 4 / 0; milestone 1 total 652 / 629 / 23 / 45.

- [ ] **Step 1: Rewrite `test_declared.md`**

Replace the whole content of `docs/project/engine-test-map/test_declared.md` with:

````markdown
# Test map: `am` `tests/workflow/test_declared.py`

Source: `am` at `74cc2a0`, `tests/workflow/test_declared.py`, which tests `src/agent_manager/workflow/task.py` and
`src/agent_manager/workflow/integrate.py`. Cards `a7d41c09`, `6eaf7a21`.

## Findings

1. **`LAUNCHER_TIMEOUT` is declared, not derived.** It is `timedelta(seconds=1800)` in
   `unlit/modules/workflow/application/logic/agent_timeout.py`, not `timedelta(seconds=dispatch.DEFAULT_TIMEOUT)`:
   dispatch's `DEFAULT_TIMEOUT` is not in this card's base, and no test proves the two agree (row 34). Milestone 4: the
   first card whose base holds both, at the latest card `b71967cd` (03.4.7.1).
2. **No single test checks the declared workflows against the shipped bundles.** No tier may import both a service and
   an adapter, so the check is two halves sharing a literal: `S::test_the_declared_roles_are_the_eight_shipped_roles`
   (the roles of `task()` and `integrate()` are the eight names of `SHIPPED`) and
   `tests/modules/workflow/adapters/test_packaged_role_files.py::test_every_shipped_bundle_loads` (each of those
   bundles loads). Milestone 5: the wiring of `bootstrap/` that hands the service `PackagedRoleFiles`, and the `run`
   command's acceptance tests.
3. **The workflows are built by a service, from bound methods.** Every step is a method of a service that holds ports,
   so `TASK` and `INTEGRATE` are `DeclaredWorkflowsService.task()` and `.integrate()`, not module constants. The
   digest names a step `<module>.<Class>.<method>`, so it differs from `am`'s; it does not depend on the service
   instances (`S::test_two_builds_are_equal_and_the_digest_does_not_depend_on_the_instances`), and no recording stores
   a workflow digest. None, by design.

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `LAUNCHER_TIMEOUT`, `AGENT_TIMEOUT_FLOOR`, `agent_timeout` (`workflow/task.py`) | `unlit/modules/workflow/application/logic/agent_timeout.py` |
| `TASK` (`workflow/task.py`) | `DeclaredWorkflowsService.task` in `unlit/modules/workflow/application/services/declared_workflows_service.py` |
| `INTEGRATE` (`workflow/integrate.py`) | `DeclaredWorkflowsService.integrate`, same file |
| the role loading of `am`'s `Workflow.validate` | `DeclaredWorkflowsService.check`, same file |

## Tests

`S` is `tests/modules/workflow/application/services/test_declared_workflows_service.py`; `L` is
`tests/modules/workflow/application/logic/test_agent_timeout.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_both_validate:29` | moved | `S::test_both_workflows_pass_the_check` | `check` loads the roles through `RoleFiles` and passes `INPUT_NAMES` and `LAUNCHER_TIMEOUT` |
| `test_launcher_timeout_is_the_dispatch_default:34` | left | `L::test_the_launcher_timeout_is_thirty_minutes` | the thirty minutes are proved; the dispatch half is not in this card's base (Finding 1) |
| `test_task_timeouts_are_the_chosen_values_floored_above_the_launcher:39` | reshaped | `S::test_the_task_agent_timeouts_are_the_chosen_values_floored_above_the_launcher` and `L::test_agent_timeout[twenty minutes is raised to the floor, thirty-five minutes is the floor itself, thirty-six minutes is above the floor and kept, ninety minutes is kept]` | the rule's assertions are a table of its own |
| `test_the_floor_is_the_launcher_timeout_plus_the_one_margin:55` | moved | `L::test_the_floor_is_the_launcher_timeout_plus_the_one_margin` | the source scan for `minutes=5` is not carried: the floor is `LAUNCHER_TIMEOUT + LAUNCHER_MARGIN` and the value is pinned |
| `test_integrate_timeout_is_floored_above_the_launcher:64` | moved | `S::test_the_integrate_agent_timeout_is_floored_above_the_launcher` | |
| `test_integrate_reuses_the_task_timeout_floor:69` | left | — | a source scan; one `agent_timeout` serves both workflows by construction |
| `test_declared_modules_never_import_pygents:77` | left | — | held by `xarch check --strict`: `application/services/` may import no library, and the profile's check `pygents-only-in-workflow` keeps `pygents` in `workflow/adapters/` |
| `test_each_validation_phase_names_its_own_critic:83` | moved | `S::test_each_validation_phase_names_its_own_critic` | |
| `test_task_critics_loop_back_once:88` | moved | `S::test_task_critics_loop_back_once` | |
| `test_integrate_declares_no_loop_and_no_feedback:104` | moved | `S::test_integrate_declares_no_loop_and_no_feedback` | |
| — | added | `S::test_a_role_that_does_not_load_is_refused[an explorer missing from the role files is refused at explore, a resolver missing from the role files is refused at resolve, an explorer whose bundle does not load is refused at explore, a resolver whose bundle does not load is refused at resolve, of two roles that do not load the one of the earlier phase is named]`, `S::test_a_held_bundle_error_is_the_refusals_cause_itself`, `S::test_a_role_files_failure_that_is_no_bundle_error_propagates_unchanged` and `S::test_each_distinct_role_is_loaded_once_in_declared_order` | the role half of `am`'s `validate`, now `check`'s |
| — | added | `S::test_the_real_resolver_table_is_checked[an input the resolver table does not hold is refused naming the phase, merge_tip which only the real resolver table holds passes]` | `merge_tip` is outside `test_phases.py`'s stand-in set |
| — | added | `S::test_a_timeout_at_the_launcher_timeout_is_refused[a timeout equal to the launcher timeout is refused, a timeout one second above the launcher timeout passes]` | `check` passes `LAUNCHER_TIMEOUT` |
| — | added | `S::test_the_declared_roles_are_the_eight_shipped_roles` | one half of Finding 2 |
| — | added | `S::test_two_builds_are_equal_and_the_digest_does_not_depend_on_the_instances` | Finding 3 |
````

- [ ] **Step 2: Rewrite `test_task.md`**

Replace the whole content of `docs/project/engine-test-map/test_task.md` with:

````markdown
# Test map: `am` `tests/workflow/test_task.py`

Source: `am` at `74cc2a0`, `tests/workflow/test_task.py`, which tests `src/agent_manager/workflow/task.py`. Cards
`a7d41c09`, `6eaf7a21`.

## Findings

1. **Binding is not proved.** The verdict rows (479 to 575) call each gate with the arguments a table the test writes
   out holds, by parameter name; row 467 is left. No test proves that the runtime's table holds every parameter
   `task()`'s gates take. Milestone 4, cards `c4d3cf88` (03.4.6.3) and `ce03275f` (03.4.6.4).
2. **The critic-brief check is split in two tests, one per tier** (row 295): the phase's inputs are pinned by
   `T::test_each_critic_phase_declares_the_inputs_its_brief_may_name` and the brief's sections by
   `C::test_each_critic_brief_names_only_its_phases_inputs`, both against the same two tuples, because a test may not
   import a service and an adapter. None, by design.

## Where each class went

`workflow/task.py`'s `TASK` is `DeclaredWorkflowsService.task` in
`unlit/modules/workflow/application/services/declared_workflows_service.py`, and its timeout rule is
`unlit/modules/workflow/application/logic/agent_timeout.py` ([test_declared.md](test_declared.md)).

## Tests

`T` is `tests/modules/workflow/application/services/test_task_declared.py`; `C` is
`tests/modules/workflow/adapters/test_critic_briefs.py`. Each step is the bound method of the service the test built
the workflow over, so `is` becomes `==` for a step's `run`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_task_has_the_fourteen_phases_in_spec_order:59` | moved | `T::test_task_has_the_fourteen_phases_in_order` | |
| `test_the_worktree_phase_is_the_real_worktree_step:64` | moved | `T::test_the_worktree_phase_is_the_real_worktree_step` | |
| `test_no_agent_phase_precedes_the_worktree_phase:71` | moved | `T::test_no_agent_phase_precedes_the_worktree_phase` | |
| `test_plan_check_skips_forward_to_docs_commit_when_a_plan_exists:88` | moved | `T::test_plan_check_skips_forward_to_docs_commit_when_a_plan_exists` | |
| `test_docs_commit_sits_between_the_marker_and_the_coder:96` | moved | `T::test_docs_commit_sits_between_the_marker_and_the_coder` | |
| `test_mark_validated_stamps_the_plan_between_validation_and_implement:120` | moved | `T::test_mark_validated_stamps_the_plan_between_validation_and_implement` | |
| `test_the_rollup_phases_are_best_effort_with_their_status:146` | moved | `T::test_the_rollup_phases_are_best_effort_with_their_status[mark_in_progress sets in_progress at best effort, mark_done sets done at best effort]` | |
| `test_verify_runs_the_suite_and_gates_on_it_passing:156` | moved | `T::test_verify_runs_the_suite_and_gates_on_it_passing` | |
| `test_explore_carries_both_gates_and_its_retry_policy:165` | moved | `T::test_explore_carries_both_gates_and_its_retry_policy` | |
| `test_spec_declares_the_spec_result_and_still_writes_the_specs_document:175` | moved | `T::test_spec_declares_the_spec_result_and_still_writes_the_specs_document` | |
| `test_plan_declares_the_plan_result_and_writes_the_plans_document:191` | moved | `T::test_plan_declares_the_plan_result_and_writes_the_plans_document` | |
| `test_every_agent_phase_declares_a_result:201` | moved | `T::test_every_agent_phase_declares_a_result` | |
| `test_review_carries_its_three_gates_blockers_first:210` | moved | `T::test_review_carries_its_three_gates_blockers_first` | |
| `test_the_plan_hash_gate_is_the_adapter_not_the_bare_reducer:225` | moved | `T::test_the_plan_hash_gate_is_the_adapter_not_the_bare_gate` | renamed: the gates live in `application/logic/gates.py` |
| `test_implement_is_handed_the_plan_hash_last_after_the_documents:235` | moved | `T::test_implement_is_handed_the_plan_hash_last_after_the_documents` | |
| `test_no_phase_declares_plan_hash_before_docs_commit_runs:256` | moved | `T::test_no_phase_declares_plan_hash_before_docs_commit_runs` | |
| `test_every_declared_result_model_is_in_the_shipped_table:272` | moved | `T::test_every_declared_result_model_is_in_the_shipped_table` | |
| `test_both_validation_phases_declare_the_same_critic_model:287` | moved | `T::test_both_validation_phases_declare_the_same_critic_model` | |
| `test_each_critic_brief_names_only_its_phases_inputs:295` | reshaped | `T::test_each_critic_phase_declares_the_inputs_its_brief_may_name[validate_spec reads the card and the spec, validate_plan reads the spec and the plan]` and `C::test_each_critic_brief_names_only_its_phases_inputs[the spec_critic brief names only the card and the spec, the plan_critic brief names only the spec and the plan]` | split by tier (Finding 2) |
| `test_the_workflow_still_holds_exactly_the_gates_this_suite_covers:449` | moved | `T::test_the_workflow_still_holds_exactly_the_gates_this_suite_covers` | |
| `test_every_gate_binds_every_parameter_against_real_results:467` | left | — | needs the runtime's binding (Finding 1) |
| `test_every_gate_passes_on_a_healthy_run:479` | reshaped | `T::test_every_gate_passes_on_a_healthy_run` (10 rows, one per gate and phase) | bound from the test's table (Finding 1) |
| `test_review_gate_reads_a_real_dumped_zero_commit_count_and_blocks:486` | reshaped | `T::test_review_gate_reads_a_real_dumped_zero_commit_count_and_blocks` | bound from the test's table (Finding 1) |
| `test_review_gate_reads_a_real_dumped_untagged_count_and_blocks:498` | reshaped | `T::test_review_gate_reads_a_real_dumped_untagged_count_and_blocks` | bound from the test's table (Finding 1) |
| `test_the_plan_hash_gate_compares_the_recorded_hash_to_the_review_hash:508` | reshaped | `T::test_the_plan_hash_gate_compares_the_recorded_hash_to_the_review_hash` | bound from the test's table (Finding 1) |
| `test_exploration_output_gate_matches_a_caller_provided_suite:530` | reshaped | `T::test_exploration_output_gate_matches_a_caller_provided_suite` | bound from the test's table (Finding 1) |
| `test_exploration_output_gate_still_catches_an_implausible_dumped_suite:543` | reshaped | `T::test_exploration_output_gate_still_catches_an_implausible_dumped_suite` | bound from the test's table (Finding 1) |
| `test_critic_blockers_gate_fires_on_both_validation_phases:553` | reshaped | `T::test_critic_blockers_gate_fires_on_both_validation_phases[critic_blockers_gate blocks on validate_spec, critic_blockers_gate blocks on validate_plan]` | bound from the test's table (Finding 1) |
| `test_verification_passed_gate_blocks_a_red_suite_on_the_verify_phase:566` | reshaped | `T::test_verification_passed_gate_blocks_a_red_suite_on_the_verify_phase` | bound from the test's table (Finding 1) |
| `test_implement_blocked_gate_reads_a_real_dumped_blocked_result_and_blocks:575` | reshaped | `T::test_implement_blocked_gate_reads_a_real_dumped_blocked_result_and_blocks` | bound from the test's table (Finding 1) |
````

- [ ] **Step 3: Rewrite `test_integrate.md`**

Replace the whole content of `docs/project/engine-test-map/test_integrate.md` with:

````markdown
# Test map: `am` `tests/workflow/test_integrate.py`

Source: `am` at `74cc2a0`, `tests/workflow/test_integrate.py`, which tests `src/agent_manager/workflow/integrate.py`.
Cards `a7d41c09`, `6eaf7a21`. `am`'s `tests/steps/test_integrate.py` is mapped in
[test_integrate_step.md](test_integrate_step.md).

## Findings

1. **Binding is not proved** (rows 84, 153, 162, 195): that `resolve`'s inputs are no context key the engine reserves,
   that every gate binds every required parameter, that the merge gate binds the integration worktree, and that
   `verify` binds the synthetic subtask's `card` need the runtime's `RESERVED_CONTEXT_KEYS`, `bind_arguments`,
   `gate_values` and `subtask_context`. Milestone 4, cards `c4d3cf88` (03.4.6.3) and `ce03275f` (03.4.6.4).

## Where each class went

`workflow/integrate.py`'s `INTEGRATE` is `DeclaredWorkflowsService.integrate` in
`unlit/modules/workflow/application/services/declared_workflows_service.py`; its timeout is the one
`agent_timeout` of `unlit/modules/workflow/application/logic/agent_timeout.py` ([test_declared.md](test_declared.md)).

## Tests

`I` is `tests/modules/workflow/application/services/test_integrate_declared.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_integrate_is_resolve_then_verify_with_no_worktree_phase:47` | moved | `I::test_integrate_is_resolve_then_verify_with_no_worktree_phase` | |
| `test_resolve_is_the_resolver_judged_by_the_merge_gate_with_two_attempts:60` | moved | `I::test_resolve_is_the_resolver_judged_by_the_merge_gate_with_two_attempts` | the gate is the bound `merge_completed_gate` of the service's `MergeGateService` |
| `test_verify_is_shaped_exactly_like_the_task_workflows_verify:72` | moved | `I::test_verify_is_shaped_exactly_like_the_task_workflows_verify` | |
| `test_no_resolve_input_is_produced_by_another_phase_or_reserved:84` | left | `I::test_no_resolve_input_is_produced_by_another_phase` | the producer half is proved; the reserved-key half needs the runtime (Finding 1) |
| `test_the_workflow_still_holds_exactly_the_gates_this_suite_covers:137` | moved | `I::test_the_workflow_still_holds_exactly_the_gates_this_suite_covers` | |
| `test_every_gate_binds_every_required_parameter_against_real_results:153` | left | — | needs the runtime's binding (Finding 1) |
| `test_the_merge_gate_binds_the_integration_worktree_and_never_the_git_runner:162` | left | — | needs the runtime's binding (Finding 1) |
| `test_the_verification_gate_passes_a_green_suite_on_the_verify_phase:172` | reshaped | `I::test_the_verification_gate_passes_a_green_suite_on_the_verify_phase` | bound from the test's own table, not the runtime's (Finding 1) |
| `test_every_resolve_input_renders_through_the_shipped_table:180` | reshaped | `I::test_every_resolve_input_renders_through_the_shipped_table` | the context is written by hand, not built by `subtask_context` (Finding 1) |
| `test_integrates_verify_binds_the_synthetic_subtasks_card_id:195` | left | — | needs the runtime's binding (Finding 1) |
````

- [ ] **Step 4: Create `test_integrate_workflow.md`**

Create `docs/project/engine-test-map/test_integrate_workflow.md`:

````markdown
# Test map: `am` `tests/test_integrate_workflow.py`

Source: `am` at `74cc2a0`, `tests/test_integrate_workflow.py`, which runs `src/agent_manager/workflow/integrate.py`'s
`INTEGRATE` end to end through `runtime.engine.run_subtask`, over a real git conflict. Card `6eaf7a21`.

## Findings

1. **The integrate workflow end to end is not proved**: a resolver that finishes the merge, leftover markers retried
   once with the gate's feedback, a resolved claim without a finished merge, a schema failure twice, a red suite after
   resolve, and an extra context without `merge_tip` each need `run_subtask` and an agent phase's runner. Milestone 4,
   card `e12a99f9` (03.4.6.7).

## Where each class went

The file declares no class of the app. The workflow it runs is `DeclaredWorkflowsService.integrate` in
`unlit/modules/workflow/application/services/declared_workflows_service.py` ([test_integrate.md](test_integrate.md)).

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_a_resolver_that_finishes_the_merge_ends_done_and_verify_runs_in_the_worktree:334` | left | — | needs `run_subtask` (Finding 1) |
| `test_leftover_markers_are_retried_once_with_the_gates_feedback_then_escalate:364` | left | — | needs `run_subtask` (Finding 1) |
| `test_a_resolved_flag_without_a_finished_merge_is_rejected_by_git:388` | left | — | needs `run_subtask` (Finding 1) |
| `test_a_result_that_fails_the_schema_twice_escalates_at_resolve:409` | left | — | needs `run_subtask` (Finding 1) |
| `test_a_clean_resolve_followed_by_a_red_suite_escalates_at_verify:423` | left | — | needs `run_subtask` (Finding 1) |
| `test_an_extra_context_without_merge_tip_fails_before_any_dispatch:436` | left | — | needs `run_subtask` (Finding 1) |
````

- [ ] **Step 5: Close the findings in `test_phases.md`, `test_loader.md`, `test_prompt.md` and update the README**

Apply exactly these changes (each `-` block is the current text, each `+` block its replacement; run
`git apply` on the diff below saved to a file, or make the edits by hand):

```diff
diff --git a/docs/project/engine-test-map/README.md b/docs/project/engine-test-map/README.md
index 232f37f..ff52655 100644
--- a/docs/project/engine-test-map/README.md
+++ b/docs/project/engine-test-map/README.md
@@ -37,9 +37,9 @@ five rows of `test_reducers.md`'s `## Carried from test_results.py` count once,
 | [test_census.md](test_census.md) | `tests/test_census.py` | `18f9fc75` | 77 | 74 | 3 | 4 |
 | [test_dag.md](test_dag.md) | `tests/test_dag.py` | `1608463b` | 101 | 101 | 0 | 8 |
 | [test_phases.md](test_phases.md) | `tests/workflow/test_phases.py` | `a7d41c09` | 21 | 20 | 1 | 3 |
-| [test_declared.md](test_declared.md) | `tests/workflow/test_declared.py` | `a7d41c09` | 10 | 0 | 10 | 0 |
-| [test_integrate.md](test_integrate.md) | `tests/workflow/test_integrate.py` | `a7d41c09` | 10 | 0 | 10 | 0 |
-| [test_task.md](test_task.md) | `tests/workflow/test_task.py` | `a7d41c09` | 30 | 0 | 30 | 0 |
+| [test_declared.md](test_declared.md) | `tests/workflow/test_declared.py` | `a7d41c09`, `6eaf7a21` | 10 | 7 | 3 | 5 |
+| [test_integrate.md](test_integrate.md) | `tests/workflow/test_integrate.py` | `a7d41c09`, `6eaf7a21` | 10 | 6 | 4 | 0 |
+| [test_task.md](test_task.md) | `tests/workflow/test_task.py` | `a7d41c09`, `6eaf7a21` | 30 | 29 | 1 | 0 |
 | [test_results.md](test_results.md) | `tests/test_results.py` | `c21cfc5c` | 55 | 55 | 0 | 4 |
 | [test_reducers.md](test_reducers.md) | `tests/steps/test_reducers.py` | `c386b8bf` | 100 | 98 | 2 | 9 |
 | [test_loader.md](test_loader.md) | `tests/roles/test_loader.py` | `364e862b` | 37 | 37 | 0 | 0 |
@@ -47,11 +47,13 @@ five rows of `test_reducers.md`'s `## Carried from test_results.py` count once,
 | [test_document_briefs.md](test_document_briefs.md) | `tests/roles/test_document_briefs.py` | `999747c8` | 4 | 4 | 0 | 0 |
 | [test_one_shot_briefs.md](test_one_shot_briefs.md) | `tests/roles/test_one_shot_briefs.py` | `999747c8` | 6 | 6 | 0 | 0 |
 | [test_reviewer_brief.md](test_reviewer_brief.md) | `tests/roles/test_reviewer_brief.py` | `999747c8` | 6 | 6 | 0 | 0 |
-| [test_prompt.md](test_prompt.md) | `tests/test_prompt.py` | `d461183c` | 87 | 82 | 5 | 0 |
-| **Total** | | | 652 | 586 | 66 | 40 |
+| [test_prompt.md](test_prompt.md) | `tests/test_prompt.py` | `d461183c`, `6eaf7a21` | 87 | 83 | 4 | 0 |
+| **Total** | | | 652 | 629 | 23 | 45 |
 
-`test_declared.md`, `test_integrate.md` and `test_task.md` are `left` as a whole, for milestone 4. The code they test,
-`workflow/task.py` and `workflow/integrate.py`, comes over with the steps and the runtime.
+`test_declared.md`, `test_integrate.md` and `test_task.md` are mapped by card `6eaf7a21`, which builds the declared
+workflows in `DeclaredWorkflowsService`. What they leave is the binding of gates, steps and context keys by the
+runtime, which milestone 4's story S6 brings; the dispatch half of the launcher timeout; and two source scans, one held
+by `xarch check --strict` and one made moot by construction.
 
 The brief maps (`test_critic_briefs.md`, `test_document_briefs.md`, `test_one_shot_briefs.md` and
 `test_reviewer_brief.md`) prove text that the role files carry.
@@ -88,11 +90,12 @@ by design" means the finding records a choice and leaves nothing to close.
 
 **test_phases.md**
 
-5. `Workflow.validate()` takes `role_errors` from its caller and no longer loads roles. No test proves that a real
-   missing or broken bundle is refused, or that a `role_root` is honoured. Milestone 4.
-   [test_phases.md, Finding 1](test_phases.md#findings)
-6. `Workflow.validate()` takes `input_names` from its caller. `INPUT_NAMES` now exists, but no caller passes it yet,
-   so no test proves that the real resolver table is the one checked. Milestone 4.
+5. `Workflow.validate()` takes `role_errors` from its caller and no longer loads roles. `DeclaredWorkflowsService.check`
+   loads every role through `RoleFiles` and passes the errors as `role_errors`, so a missing or broken bundle is
+   refused; `PackagedRoleFiles` raising `RoleBundleError` and honouring a root is proved by
+   `test_packaged_role_files.py`. Closed by card `6eaf7a21`. [test_phases.md, Finding 1](test_phases.md#findings)
+6. `Workflow.validate()` takes `input_names` from its caller. `DeclaredWorkflowsService.check` passes `INPUT_NAMES`,
+   and an input only the real table holds (`merge_tip`) passes. Closed by card `6eaf7a21`.
    [test_phases.md, Finding 2](test_phases.md#findings)
 
 **test_results.md**
@@ -126,9 +129,8 @@ by design" means the finding records a choice and leaves nothing to close.
     finding 1). [test_loader.md, Finding 1](test_loader.md#findings)
 16. The entry points are renamed to methods of `PackagedRoleFiles`. None, by design.
     [test_loader.md, Finding 2](test_loader.md#findings)
-17. `RoleFiles` has no use case yet, so its port test proves the fake and not the adapter. Milestone 1, the
-    maintainer's call: whichever milestone first gives `RoleFiles` a use case closes it.
-    [test_loader.md, Finding 3](test_loader.md#findings)
+17. `RoleFiles`' port test proves the fake and not the adapter; `RoleFiles` has its first user,
+    `DeclaredWorkflowsService.check`. Closed by card `6eaf7a21`. [test_loader.md, Finding 3](test_loader.md#findings)
 18. Packaging and byte identity are proved by a command (`uv build --wheel`, `diff -r`), not by a test. None, by
     design. [test_loader.md, Finding 4](test_loader.md#findings)
 19. The loader's callers in `am` are not rows of this map. `prompt.py` and the brief tests came over with `d461183c`
@@ -186,8 +188,8 @@ by design" means the finding records a choice and leaves nothing to close.
     maintainer's call: the milestone that brings the caller closes it. [test_prompt.md, Finding 4](test_prompt.md#findings)
 37. `dispatch`'s reuse of `FEEDBACK_HEADING` and its `_append_feedback` are left. Milestone 4.
     [test_prompt.md, Finding 5](test_prompt.md#findings)
-38. That the real `review` phase declares `plan_hash` is left, together with `TASK`. Milestone 4.
-    [test_prompt.md, Finding 6](test_prompt.md#findings)
+38. That the real `review` phase declares `plan_hash` is proved by rendering `DeclaredWorkflowsService.task()`'s
+    `review` phase. Closed by card `6eaf7a21`. [test_prompt.md, Finding 6](test_prompt.md#findings)
 39. "Composing a contract creates no file" is not a test. A reviewer reads `brief.py` to check it. None, by design.
     [test_prompt.md, Finding 7](test_prompt.md#findings)
 40. No `pygents` import is held by `xarch check --strict`, not by a test. None, by design.
@@ -202,7 +204,34 @@ by design" means the finding records a choice and leaves nothing to close.
     `test_phases.md` Finding 2, `test_loader.md` Finding 5 and `test_results.md` Finding 2 were waiting for. None, by
     design: this records a fact. [test_prompt.md, closing paragraph of Findings](test_prompt.md#findings)
 
-`test_errors.md`, `test_stop.md`, `test_declared.md`, `test_integrate.md` and `test_task.md` have no findings.
+**test_declared.md**
+
+46. `LAUNCHER_TIMEOUT` is declared as 1800 s, not derived from dispatch's `DEFAULT_TIMEOUT`, which is not in card
+    `6eaf7a21`'s base, and no test proves the two agree. Milestone 4: the first card whose base holds both, at the
+    latest card `b71967cd` (03.4.7.1). [test_declared.md, Finding 1](test_declared.md#findings)
+47. No single test checks `task()` and `integrate()` against the shipped bundles through `PackagedRoleFiles`, because no
+    tier may import both a service and an adapter; two tests sharing a literal are its halves. Milestone 5: the wiring
+    of `bootstrap/` that hands the service `PackagedRoleFiles`, and the `run` command's acceptance tests.
+    [test_declared.md, Finding 2](test_declared.md#findings)
+48. The workflows are built by a service from bound methods, not declared as module constants, so the digest names
+    `<module>.<Class>.<method>` and differs from `am`'s; no recording stores a workflow digest. None, by design.
+    [test_declared.md, Finding 3](test_declared.md#findings)
+
+**test_task.md**
+
+49. No test proves that the runtime's table holds every parameter `task()`'s gates take: the verdict tests bind from
+    the test's own table. Milestone 4, cards `c4d3cf88` (03.4.6.3) and `ce03275f` (03.4.6.4).
+    [test_task.md, Finding 1](test_task.md#findings)
+50. The critic-brief check is split in two tests, one per tier. None, by design.
+    [test_task.md, Finding 2](test_task.md#findings)
+
+**test_integrate.md**
+
+51. Reserved context keys, the merge gate binding the integration worktree, and `verify` binding the synthetic
+    subtask's `card` are not proved. Milestone 4, cards `c4d3cf88` (03.4.6.3) and `ce03275f` (03.4.6.4).
+    [test_integrate.md, Finding 1](test_integrate.md#findings)
+
+`test_errors.md` and `test_stop.md` have no findings.
 
 ### Milestone-wide findings
 
diff --git a/docs/project/engine-test-map/test_loader.md b/docs/project/engine-test-map/test_loader.md
index ed11b48..82598c7 100644
--- a/docs/project/engine-test-map/test_loader.md
+++ b/docs/project/engine-test-map/test_loader.md
@@ -14,10 +14,10 @@ files under `src/agent_manager/roles/bundles/`. Card `364e862b`.
    (guard `holds`): `bundles_dir()` → `PackagedRoleFiles.BUNDLES`, `list_roles(root)` →
    `PackagedRoleFiles(files, root).names()`, `load_role(name, root=)` → `PackagedRoleFiles(files, root).load(name)`.
    None, by design.
-3. **The port's test proves the fake, not the adapter.** `RoleFiles` has no use case yet; its integration-tier test
-   (`tests/modules/workflow/application/ports/test_role_files.py`) exists so `FakeRoleFiles` is named (`dead-code`)
-   and answers as the port promises. The adapter's behaviour is proved by `A` below. Milestone 1, the maintainer's
-   call.
+3. **The port's test proves the fake, not the adapter.** Its integration-tier test
+   (`tests/modules/workflow/application/ports/test_role_files.py`) proves that `FakeRoleFiles` answers as the port
+   promises; the adapter's behaviour is proved by `A` below. `RoleFiles` has its first user,
+   `DeclaredWorkflowsService.check`, whose tests read the roles through `FakeRoleFiles`. Closed by card `6eaf7a21`.
 4. **Packaging and byte identity are proved by a command, not a test**: `uv build --wheel` lists the 27 files under
    `unlit/modules/workflow/adapters/bundles/`, and `diff -r` against `am`'s `roles/bundles/` prints nothing. Building a
    wheel is no tier's subject, and no test may read the `am` checkout. `A::test_the_packaged_bundles_are_the_twenty_seven_files_of_am`
diff --git a/docs/project/engine-test-map/test_phases.md b/docs/project/engine-test-map/test_phases.md
index f41bb97..d61a9b3 100644
--- a/docs/project/engine-test-map/test_phases.md
+++ b/docs/project/engine-test-map/test_phases.md
@@ -6,16 +6,18 @@ Source: `am` at `74cc2a0`, `tests/workflow/test_phases.py`, which tests `src/age
 ## Findings
 
 1. `Workflow.validate()` no longer loads roles. The caller passes `role_errors`, one entry per role that failed to
-   load. Until milestone 4 brings the callers (the declared workflows and the runtime) and they load each role through
-   the loader that story S5 (`849b7224`) brought over (`PackagedRoleFiles`, `test_loader.md`), no `unlit` test proves
-   that a real missing or broken bundle is refused, or that a `role_root` is honoured. A caller that passes `{}`
-   without loading would let a broken role through. Milestone 4.
+   load. `DeclaredWorkflowsService.check` is that caller: it loads each role through `RoleFiles` and passes every
+   `RoleBundleError` as `role_errors`, and
+   `tests/modules/workflow/application/services/test_declared_workflows_service.py::test_a_role_that_does_not_load_is_refused`
+   proves that a missing or broken bundle is refused. That `PackagedRoleFiles` raises `RoleBundleError` and honours a
+   root is proved by `tests/modules/workflow/adapters/test_packaged_role_files.py`. Closed by card `6eaf7a21`.
 2. `Workflow.validate()` no longer reads `prompt.INPUT_NAMES`. The caller passes `input_names`. The tests use a
    stand-in set (`card`, `explore`, `branch`). The real set is the keys of `am:prompt.py:326-340` (`card`,
    `parent_story`, `repo_docs`, `explore`, `verification`, `spec_path`, `plan_path`, `branch`, `base_branch`,
    `plan_hash`, `merge_tip`, `conflict_files`, `feedback`), and it is now `INPUT_NAMES` in
-   `unlit/modules/workflow/application/logic/prompt.py` (card `d461183c`). Until a caller passes it, no
-   `unlit` test proves the real resolver table is the one checked. Milestone 4.
+   `unlit/modules/workflow/application/logic/prompt.py` (card `d461183c`). `DeclaredWorkflowsService.check` passes it,
+   and `tests/modules/workflow/application/services/test_declared_workflows_service.py::test_the_real_resolver_table_is_checked`
+   proves that an input only the real table holds (`merge_tip`) passes. Closed by card `6eaf7a21`.
 
 ## Where each class went
 
diff --git a/docs/project/engine-test-map/test_prompt.md b/docs/project/engine-test-map/test_prompt.md
index 923c716..efe0ea9 100644
--- a/docs/project/engine-test-map/test_prompt.md
+++ b/docs/project/engine-test-map/test_prompt.md
@@ -22,7 +22,8 @@ fixed table of thirteen input resolvers, `compose_brief`, `expand_writes` and `R
    proves it.
 5. **`dispatch`'s reuse of `FEEDBACK_HEADING` and its `_append_feedback`** (rows 43, 78) are left for milestone 4.
    Milestone 4.
-6. **The real `review` phase declares `plan_hash`** (row 87) is left for milestone 4, with `TASK`. Milestone 4.
+6. **The real `review` phase declares `plan_hash`** (row 87): `DeclaredWorkflowsService.task()`'s `review` phase is
+   rendered by `tests/modules/workflow/application/services/test_task_declared.py`. Closed by card `6eaf7a21`.
 7. **"Composing a contract creates no file"** (row 72) is not a test: a unit test may touch no file. `brief.py` is in
    `application/logic/`, whose `uses.never` list bars `open`, `shutil` and the rest by name; it does not bar
    `Path.write_text`, so the proof is weaker than `am`'s: a reviewer reads `brief.py` for any write. None, by design.
@@ -63,7 +64,7 @@ fixed table of thirteen input resolvers, `compose_brief`, `expand_writes` and `R
 `D` is `tests/modules/workflow/domain/test_prompt.py`, `L` `tests/modules/workflow/application/logic/test_prompt.py`,
 `B` `tests/modules/workflow/application/logic/test_brief.py`, `W` `tests/modules/workflow/application/logic/test_writes_path.py`,
 `A` `tests/modules/workflow/adapters/test_local_repo_doc_reader.py`, `S` `tests/modules/workflow/adapters/test_shipped_brief_parts.py`,
-`P` `tests/modules/workflow/application/ports/test_repo_doc_reader.py`. Five rows are `left` (40, 41, 42, 72, 87).
+`P` `tests/modules/workflow/application/ports/test_repo_doc_reader.py`. Four rows are `left` (40, 41, 42, 72).
 
 | `am` test | verdict | `unlit` test | note |
 |---|---|---|---|
@@ -153,7 +154,7 @@ fixed table of thirteen input resolvers, `compose_brief`, `expand_writes` and `R
 | `test_an_omitted_feedback_section_leaves_its_neighbours_untouched:1185` | carried | `L::test_an_omitted_feedback_section_leaves_its_neighbours_untouched` | |
 | `test_a_feedback_item_without_from_or_detail_is_refused[3]:1202` | carried | `L::test_a_feedback_item_without_from_or_detail_is_refused` (3 rows) | the whole reason |
 | `test_feedback_is_not_a_producer_input_and_prompt_imports_no_pygents:1212` | reshaped | `L::test_feedback_is_an_input_name_but_not_a_producer_input` | the import half is held by `xarch check --strict` (Finding 8) |
-| `test_the_real_review_brief_carries_the_hash_docs_commit_recorded:1223` | left | — | needs `workflow/task.py`'s `TASK`, milestone 4 (Finding 6) |
+| `test_the_real_review_brief_carries_the_hash_docs_commit_recorded:1223` | moved | `tests/modules/workflow/application/services/test_task_declared.py::test_the_real_review_brief_carries_the_hash_docs_commit_recorded` | `TASK` is `DeclaredWorkflowsService.task()` over fakes (Finding 6) |
 
 ## New tests that carry no `am` row
 
```

What changes, in words: `test_phases.md` Findings 1 and 2, `test_loader.md` Finding 3 and `test_prompt.md` Finding 6
end "Closed by card `6eaf7a21`." with what closes them; `test_prompt.md`'s row
`test_the_real_review_brief_carries_the_hash_docs_commit_recorded:1223` turns `moved` and its abbreviations paragraph
says four rows are `left`; the README's milestone-1 table carries the new counts and cards, the paragraph about the
three maps says what is left and why, Findings 5, 6, 17 and 38 are closed, Findings 46 to 51 are added under
`**test_declared.md**`, `**test_task.md**` and `**test_integrate.md**`, and only `test_errors.md` and `test_stop.md`
are said to have no findings. `test_integrate_workflow.md` is in no README table (story S7's card `b71967cd` adds it).

- [ ] **Step 6: Run the meta-tests**

Run: `timeout 600 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py tests/architecture/test_no_wall_clock.py`
Expected: all pass. A failure line names the map, its line and the reference or entry at fault: fix the map text, not
the meta-test.

- [ ] **Step 7: Check the counts**

Run:
```bash
for f in test_declared test_task test_integrate test_integrate_workflow; do
  m=docs/project/engine-test-map/$f.md
  echo "$f: rows=$(grep -c '^| `test_' $m) left=$(grep -c '^| `test_[^|]*| left |' $m) added=$(grep -c '^| — | added |' $m)"
done
```
Expected: `test_declared: rows=10 left=3 added=5`, `test_task: rows=30 left=1 added=0`,
`test_integrate: rows=10 left=4 added=0`, `test_integrate_workflow: rows=6 left=6 added=0`.

- [ ] **Step 8: Commit**

```bash
git add docs/project/engine-test-map/
git commit -m "docs(test-map): map am's declared-workflow tests and close the findings the declared workflows close"
```

---

### Task 6: The whole suite

**Files:** none.

- [ ] **Step 1: Run every gate**

Run:
```bash
timeout 600 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: every test passes; `All checks passed!`; `OK: no violations` with no `strict:` finding.

- [ ] **Step 2: Check what the card must not touch**

Run: `git diff --stat m034/base-6c3f4400...HEAD -- unlit/bootstrap unlit/modules/workflow/application/controller.py unlit/modules/workflow/contract tests/scenario tests/fakes docs/project/engine-deviations.md`
Expected: no output.

- [ ] **Step 3: Check the comment rule**

Run: `git diff m034/base-6c3f4400...HEAD -- unlit tests | grep -nE '^\+.*(^|\s)#( |$)' | grep -vE '# (noqa|type: ignore|pragma:)'`
Expected: no output.

No commit: nothing changed.

---

## Self-review against the spec

- §1.1 rule → Task 1. §1.2 service (`task`, `integrate`) → Task 2; `check` → Task 3. §1.3 tests → Tasks 1-4 (§6.1 Task 1;
  §6.2 Task 3; §6.3, §6.4 Task 2; §6.5 Task 4; the `test_prompt.md` waiting test is the last test of
  `test_task_declared.py`). §1.4 maps and findings → Task 5.
- §2 out of scope: no runtime, dispatch, controller, `contract/`, bootstrap, port, adapter or fake change (Task 6 Step 2);
  no README table row for `test_integrate_workflow.md`; `test_critic_briefs.md` Finding 2 and `test_prompt.md`
  Findings 1, 3, 5 untouched.
- §4.1: `LAUNCHER_TIMEOUT == timedelta(seconds=1800)`, `AGENT_TIMEOUT_FLOOR == LAUNCHER_TIMEOUT + LAUNCHER_MARGIN`,
  `agent_timeout` = `max(...)`; the four table values of §4.1 are the four rows of `test_agent_timeout`.
- §4.2 table: each of the fourteen phases and both `integrate` phases is written field for field in Task 2 Step 6 and
  pinned by Task 2's shape tests; `on_fail=Goto("spec")`/`Goto("plan")` and the timeouts by Task 3's tests.
- §4.2 identity: Task 3's digest test. §4.2 `check` steps 1-3: Task 3's method and its role, resolver-table and
  timeout tests; `__cause__` identity for a held error by `test_a_held_bundle_error_is_the_refusals_cause_itself`.
- §6.6 left rows and §7 findings: Task 5, with the counts of §6.6 and the README totals 652 / 629 / 23 / 45.
- Names used across tasks: `declared`, `Declared`, `role_files`, `bundle`, `bind`, `CountingRoleFiles`,
  `UnreadableRoleFiles`, `agent_timeout`, `LAUNCHER_TIMEOUT`, `AGENT_TIMEOUT_FLOOR`, `DeclaredWorkflowsService.task`,
  `.integrate`, `.check` are defined once and used with the same signatures; every test name in Task 5's maps is a
  function defined in Tasks 1-4.
- Verified before writing: the code of Tasks 1-4 and the maps of Task 5 were run in this worktree (all three gates
  green, 9324 tests) and then removed, so only the plan is delivered.
<!-- task-pipeline: validated -->
