<!-- The spec this plan implements, prepended verbatim. -->

# 06.1.5 workflow: the checked task and the repair workflow

Card `5c3b950c`, story S1 (`4dbd9e76`) of milestone M06, blocked by 06.1.4 (`f52d59c5`, done). Parent design:
`git show m06-spec:docs/superpowers/specs/2026-12-08-phase-06-checker-loop-design.md` (cited below as **D**, with line
numbers from that file). Parent plan: `git show m06-spec:docs/superpowers/plans/2026-12-08-phase-06-checker-loop.md`,
section `## 06.1.5` (lines 129-151, cited as **P**).

## 1. What this card delivers

The checked workflows as declared data, and the question that describes them; nothing that walks them.

1. `DeclaredWorkflowsService` holds a `CheckService` (D 141-148, built by 06.1.3).
2. `task(max_fixes=None)`: today's `task` with no cap; with a cap, the three phases `check`, `fix`, `recheck` between
   `review` and `verify` (D 170-192).
3. `repair(max_fixes)`: a third workflow, named `repair`, of `fix` then `recheck` (D 194-198).
4. `describe(max_fixes=None)` and `DescribeWorkflows(max_fixes=None)` (D 207-208).
5. The wiring that builds `CheckService` and hands it to the service, in `unlit/bootstrap/app.py` (`_workflow`) and in
   the test helpers that construct the service.

No walk asks for a cap after this card (06.1.6 does, P 153-170). A run, with or without a checker, behaves exactly as
today: every workflow a walk can reach, every digest, event, run row and binding is what it was (D 30-31, D 320-322).

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| With no cap, `task()` is today's workflow, equal to it and with its digest | D 172-173, D 320 |
| The three phases' declarations, verbatim (section 3.2 below) | D 175-183 |
| `recheck` loops to `fix` with `max_loops = max_fixes - 1` when `max_fixes > 1`, and has no `on_fail` when it is 1; the fixer runs at most `max_fixes` times | D 182, D 189-190 |
| `check` skips to `verify` on a clean report; the summary's `skipped` then names `fix` and `recheck` | D 185-186 |
| `repair` is `fix` and `recheck` "exactly as above"; its caller seeds the context key `check` | D 196-197 |
| `DescribeWorkflows(max_fixes: int \| None = None)`: `None` is today's answer (`task` then `integrate`); a number is the checked `task`, `integrate`, then `repair` | D 207-208 |
| A step's digest record ends with `repr(on_fail)` only when `on_fail` is set | D 129-130 |
| `Step.validate`: `when` and `skip_to` together, `skip_to` later; a step's `on_fail` names an earlier phase and loops at least once | D 125-127 |
| The engine names no checker: `xarch` is not written under `unlit/` | D 27-28 |
| `bootstrap/` gets no new file and no new class; `app.py` builds `CheckService` | D 303-307 |
| Tests turned by this milestone are only the pins of a growing table; `ROLES` already grew in 06.1.4 | D 326-331 |
| Fixed code is not reviewed again: `recheck` goes to `verify`, never back to `review` | D 187-188, D 388 (Q8) |
| The cap's range, 1 to 5, is the profile's rule (card 06.2.1) | D 384 (Q4) |

## 3. Observable behaviour

### 3.1 The constructor

`DeclaredWorkflowsService(worktree, plan_check, docs_commit, rollup, verify, merge_gate, checks, roles)`:
`checks: CheckService` is a new positional parameter placed **after `merge_gate` and before `roles`** (D fixes no
position; this one keeps the services together and the role files last). Every caller is updated in this card:
`unlit/bootstrap/app.py`, `tests/modules/workflow/application/services/declared_workflows.py` and
`tests/modules/workflow/walk_rig.py`.

### 3.2 `task(max_fixes: int | None = None)`

- **`None` (the default).** The same fourteen phases, in the same order, field for field, as today. Its digest is
  `1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62`, and `integrate()`'s stays
  `cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1` (both computed on this checkout before any change
  of this card, over `declared()` of the test helpers; the digest covers phase shapes and callable names, not fake
  instances).
- **A number `n >= 1`.** Seventeen phases: today's fourteen with, between `review` (index 11) and `verify`, exactly:

  ```python
  Step("check", self._checks.run, when=check_is_clean, skip_to="verify"),
  AgentPhase("fix", role="fixer",
             inputs=("branch", "base_branch", "findings", "checks", "protected", "verification", "feedback"),
             result=FixResult, gates=(self._checks.protected_untouched_gate, self._checks.fix_committed_gate),
             retry=Retry(2, ("schema_invalid",)), timeout=agent_timeout(30)),
  Step("recheck", self._checks.run, gates=(no_findings_gate,),
       on_fail=Goto("fix", n - 1) if n > 1 else None),
  ```

  So the names are `worktree, explore, mark_in_progress, plan_check, spec, validate_spec, plan, validate_plan,
  mark_validated, docs_commit, implement, review, check, fix, recheck, verify, mark_done`. Every other phase is equal to
  its unchecked counterpart. The other fields of the three phases keep their record defaults (`check`: no gates, not
  `best_effort`, no `args`, no `on_fail`; `fix`: no `writes`, no `on_fail`; `recheck`: no `when`/`skip_to`, not
  `best_effort`, no `args`).
- `check` and `recheck` hold the **same** bound method `CheckService.run` of the held service; the two gates of `fix`
  are that service's bound methods. Two calls with the same argument give equal workflows (bound methods of one
  instance compare equal).
- **A number below 1** is outside the contract: this service adds no guard, no refusal and no test for it. The cap's
  range is the rule of the settings that carry it (D 384; cards 06.2.1 and later), and D pins no refusal here. The
  docstrings of `task`, `repair` and `describe` state that the cap is at least 1.

### 3.3 `repair(max_fixes: int)`

`Workflow("repair", (fix, recheck))`, the two phases equal, field for field, to the `fix` and `recheck` of
`task(max_fixes)`; no `check` step, no `verify`. One private builder makes the pair for both workflows (it does real
work: it builds two phases from the cap, so the `xarch` rule against forwarding-only methods is not hit).

### 3.4 `describe(max_fixes: int | None = None)`

- `None`: today's answer, unchanged: `(task(), integrate())` described as `WorkflowDescription(name, digest(),
  agent_phase_names(...))`.
- A number `n`: three descriptions, in order: `task(n)` (agent phases `explore, spec, validate_spec, plan,
  validate_plan, implement, review, fix`), `integrate()` (`resolve`), `repair(n)` (`fix`), each with its own digest.
- It reads no file and compiles nothing, as today.

### 3.5 The contract and the controller

- `DescribeWorkflows` in `unlit/modules/workflow/contract/commands.py` gains `max_fixes: int | None = None`. `DescribeWorkflows()` is equal to what it was, so
  `unlit/bootstrap/app.py:655`'s call stays unchanged and reads the unchecked digests.
- `WorkflowController.describe_workflows(cmd)` answers `WorkflowsDescribed(self._workflows.describe(cmd.max_fixes))`;
  its docstring states both answers.

### 3.6 The wiring

- `unlit/bootstrap/app.py`, `_workflow` only: the `SubprocessCommandRunner(...)` and `LocalSuiteLogs(files)` that are
  built inline for `VerifyService` are named once and shared; `CheckService(runner, logs, disk, git)` is built (the
  `Files` port there is `disk`, the `DiskFiles`, not `files`, the `LocalFiles`) and passed to
  `DeclaredWorkflowsService`. One import is added. Nothing else in `bootstrap/` changes; no new file or class.
- `tests/modules/workflow/application/services/declared_workflows.py`: `declared()` builds
  `CheckService(FakeCommandRunner(), FakeSuiteLogs(), files, git)` over the same `files` and `git` it already holds,
  passes it, and `Declared` gains a field `checks: CheckService` so tests can compare bound methods.
- `tests/modules/workflow/walk_rig.py`: `declared_over` builds `CheckService(runner, logs, files, git)` from its own
  arguments.
- `tests/modules/workflow/application/helpers.py` is **not** changed: it does not construct the service, it uses
  `declared().service` (lines 60, 156). P 138-139 names it; the code wins.

## 4. Where the card and the code disagree

- The card and P list `helpers.py` among the files that build the service. It does not build one; it needs no change.

## 5. Tests

All are integration tier: the folders mirror `application/services/` and `application/`, they build the real service
over fakes (`tests/fakes/`, `tests/modules/workflow/application/services/declared_workflows.py`), and the tier
(`docs/project/testing.md`) is the one their folder gives. `uv run xarch where` is run on the new file's path before it
is created. Each new test file starts with a one-line `"""Integration: ..."""` docstring. No test reaches a private name.

### 5.1 First, before any code change

`tests/modules/workflow/application/services/test_task_declared.py`:

- `test_task_without_a_cap_is_the_fourteen_phases_with_the_digest_it_had`: `TASK` has the names of `EXPECTED_PHASES`,
  `BUILT.service.task(None) == TASK`, `TASK.digest()` equals the literal `1c951e88…de62` of 3.2 and
  `BUILT.service.integrate().digest()` equals `cb44e780…c4d1`. Written and run green on today's code (it uses
  `task(None)` only after the parameter exists; before the change it is written with `task()` and the `task(None)`
  assertion is added with the parameter in the same task). It stays green when the card is done.

### 5.2 `tests/modules/workflow/application/services/test_checked_declared.py` (new)

Over `BUILT = declared()`; `CHECKED = BUILT.service.task(2)`.

- `test_the_checked_task_has_the_three_phases_between_review_and_verify`: the seventeen names of 3.2 in order; every
  phase other than the three equals the phase of the same name in `task()`.
- `test_the_check_step_skips_to_verify_when_clean`: `check` is a `Step` with `run == BUILT.checks.run`,
  `when is check_is_clean`, `skip_to == "verify"`, no gates, `on_fail is None`, not `best_effort`; and
  `CHECKED.skipped_between("check", "verify") == ("fix", "recheck")`.
- `test_the_fix_phase_is_the_fixer_judged_by_the_two_gates`: `fix` is an `AgentPhase` with `role == "fixer"`, the seven
  inputs in order, `result is FixResult`, `gates == (BUILT.checks.protected_untouched_gate,
  BUILT.checks.fix_committed_gate)`, `retry == Retry(2, ("schema_invalid",))`, `timeout == agent_timeout(30)`,
  `on_fail is None`, `writes is None`.
- `test_the_recheck_step_loops_back_to_fix_below_the_cap`: `recheck` is a `Step` with `run == BUILT.checks.run`,
  `gates == (no_findings_gate,)`, `on_fail == Goto("fix", 1)` for cap 2 and `Goto("fix", 4)` for cap 5, no `when`.
- `test_a_cap_of_one_gives_recheck_no_loop`: `task(1)`'s and `repair(1)`'s `recheck` have `on_fail is None`.
- `test_repair_is_fix_then_recheck`: `repair(3).name == "repair"`, its phases are exactly `(task(3)'s fix, task(3)'s
  recheck)`.
- `test_the_checked_workflows_pass_the_check`: `BUILT.service.check(w)` returns `None` for `task(1)`, `task(2)`,
  `task(5)`, `repair(1)`, `repair(2)` (the `fixer` bundle is in `role_files()`; the three inputs are in `INPUT_NAMES`;
  the step `on_fail` and `skip_to` validate).
- `test_each_cap_has_its_own_digest`: the digests of `task()`, `task(1)`, `task(2)`, `task(3)` are four distinct
  values, and those of `repair(1)`, `repair(2)` two distinct values not among the task digests; two calls with the same
  cap give equal workflows and equal digests.

### 5.3 `tests/modules/workflow/application/test_describe_workflows.py`

- The two existing tests stay as they are, byte for byte.
- New: `test_with_a_cap_the_checked_task_integrate_then_repair`:
  `walk_parts().controller.describe_workflows(DescribeWorkflows(max_fixes=2))` equals
  `WorkflowsDescribed((WorkflowDescription("task", task(2).digest(), TASK_AGENTS + ("fix",)),
  WorkflowDescription("integrate", integrate().digest(), ("resolve",)), WorkflowDescription("repair",
  repair(2).digest(), ("fix",))))`, the expected digests taken from `declared().service`.
- New: `test_without_a_cap_the_command_is_today_s`: `DescribeWorkflows() == DescribeWorkflows(max_fixes=None)`.

### 5.4 Tests that stay green untouched

Every other test, in particular `test_task_declared.py`'s existing tests, `tests/modules/workflow/walk_rig.py`'s users,
`tests/acceptance/` and the scenarios: no walk reaches a checked workflow. A red test outside this list means something
is wrong: stop and say so (D 331).

## 6. Error paths

| Input | Behaviour |
|---|---|
| `task(None)`, `describe(None)`, `DescribeWorkflows()` | Today's answer, today's digests |
| `check()` on a checked workflow whose `fixer` bundle is missing or broken | The existing refusal, a `WorkflowError` naming phase `fix`, its text unchanged |
| A cap above 5 | Built as declared; the range is the profile's rule (D 384), not this service's |

## 7. Out of scope

- `WalkSubtask`, `CheckSettings`, the workflow name `repair` in a walk, the binding keys `checks` and `protected`,
  `CheckWorktree`, and `WalkService` asking for a cap: card 06.1.6 (P 153-170). `walk_service.py` keeps calling
  `task()` and `integrate()` with no cap.
- The profile's `check` table and the cap's range: 06.2.1. `runs`, the digests by cap (D 309-316), Integrate: S2/S3.
- `docs/project/engine-deviations.md`'s section on the check loop: the card the plan names for it (P 294), not this one.
- Any edit under `tests/scenario/`; any `xarch` under `unlit/`; any new file or class in `bootstrap/`; any new command,
  flag, exit code, event kind or refusal text visible through the envelope.

## 8. Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green on this card alone.

---

# 06.1.5 workflow: the checked task and the repair workflow Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Declare the checked `task(max_fixes)` workflow and the `repair(max_fixes)` workflow as data in
`DeclaredWorkflowsService`, describe them through `DescribeWorkflows(max_fixes=...)`, and wire a `CheckService` into the
service; nothing walks them yet.

**Architecture:** `DeclaredWorkflowsService` gains a `checks: CheckService` constructor parameter (after `merge_gate`,
before `roles`). One private builder `_fix_and_recheck(max_fixes)` makes the `fix` agent phase and the `recheck` step;
`task(max_fixes)` inserts `check` plus that pair between `review` and `verify`, `repair(max_fixes)` is that pair alone.
`describe(max_fixes)` and the controller forward the cap from the `DescribeWorkflows` command. With no cap every
workflow, digest and description is exactly today's.

**Tech Stack:** Python 3.13, frozen dataclasses, pytest, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/06-1-5-workflow-the-5c3b950c.md` (prepended below; read it in full before Task 1).

## Global Constraints

- With no cap, `task()` is today's workflow, equal to it and with digest `1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62`; `integrate()`'s digest stays `cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1`.
- The three phases' declarations are verbatim those of spec 3.2.
- `recheck` loops to `fix` with `max_loops = max_fixes - 1` when `max_fixes > 1`, and has no `on_fail` when it is 1.
- A cap below 1 is outside the contract: no guard, no refusal, no test. Docstrings of `task`, `repair`, `describe` state the cap is at least 1.
- `DescribeWorkflows()` stays equal to what it was; `unlit/bootstrap/app.py:655` is not changed.
- `bootstrap/` gets no new file and no new class; only `_workflow` in `unlit/bootstrap/app.py` changes, plus one import.
- `xarch` is not written under `unlit/`.
- No `#` comments in `unlit/` or `tests/`. Docstrings state the contract only.
- `tests/scenario/` is never edited. No existing test is loosened; the two tests of `test_describe_workflows.py` stay byte for byte.
- `tests/modules/workflow/application/helpers.py` is not changed.
- `walk_service.py` is not changed: it keeps calling `task()` and `integrate()` with no cap.
- Each new test file starts with a one-line `"""Integration: ..."""` docstring; no test reaches a private name.
- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Never use `pkill`/`killall`; wrap long runs as `timeout 900 uv run pytest -q`.

## Review Focus

1. **The unchecked workflows drift.** A refactor that touches `task()` while adding the cap could reorder or alter a field of today's fourteen phases; every recorded checkpoint would then be refused as a changed workflow. Pinned by the literal digests in Task 1 and the `task(None) == task()` assertion in Task 2.
2. **A cap of 1 produces `Goto("fix", 0)`.** That would fail `Workflow.validate` ("max_loops must be at least 1") and a run with one fix would refuse to start. Pinned by `test_a_cap_of_one_gives_recheck_no_loop` (Tasks 2 and 3) and `test_the_checked_workflows_pass_the_check`.
3. **The `fixer` bundle missing or broken.** A user whose installed bundles lack `fixer` must get the existing refusal naming phase `fix`, not a crash. Pinned by `test_a_missing_fixer_bundle_refuses_the_checked_task_at_fix` in Task 2 (and for `repair` in Task 3).
4. **`check`, `recheck` and the gates bound to a different `CheckService` instance than the one the app built** (e.g. a fresh one built inside the service): the digest would not show it, but the runtime would use unwired ports. Pinned by comparing against `BUILT.checks`'s bound methods in Task 2.
5. **`describe()` with no cap gaining a `repair` row**, which would change what `app.py:655` reads (its `milestone` tuple of agent phases). Pinned by the unchanged existing `test_describe_workflows.py` tests and `test_without_a_cap_the_command_is_today_s` in Task 4.

---

## File Structure

- Modify `unlit/modules/workflow/application/services/declared_workflows_service.py`: the `checks` parameter, `task(max_fixes)`, `repair(max_fixes)`, `describe(max_fixes)`, private `_fix_and_recheck(max_fixes)`.
- Modify `unlit/modules/workflow/contract/commands.py`: `DescribeWorkflows.max_fixes`.
- Modify `unlit/modules/workflow/application/controller.py`: `describe_workflows` forwards `cmd.max_fixes`.
- Modify `unlit/bootstrap/app.py`: `_workflow` builds `CheckService` and passes it.
- Modify `tests/modules/workflow/application/services/declared_workflows.py`: `declared()` builds `CheckService`; `Declared.checks`.
- Modify `tests/modules/workflow/walk_rig.py`: `declared_over` builds `CheckService`.
- Modify `tests/modules/workflow/application/services/test_task_declared.py`: the digest pin test.
- Create `tests/modules/workflow/application/services/test_checked_declared.py`: the checked task and repair.
- Modify `tests/modules/workflow/application/test_describe_workflows.py`: two new tests appended.

---

### Task 1: Pin today's unchecked digests

**Files:**
- Modify: `tests/modules/workflow/application/services/test_task_declared.py` (append one test after `test_task_has_the_fourteen_phases_in_order`)

**Interfaces:**
- Consumes: `BUILT`, `TASK`, `EXPECTED_PHASES` already in the file.
- Produces: the test `test_task_without_a_cap_is_the_fourteen_phases_with_the_digest_it_had`, extended in Task 2.

- [ ] **Step 1: Write the pin test**

Add to `tests/modules/workflow/application/services/test_task_declared.py`, directly after
`test_task_has_the_fourteen_phases_in_order`:

```python
TASK_DIGEST = "1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62"
INTEGRATE_DIGEST = "cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1"


def test_task_without_a_cap_is_the_fourteen_phases_with_the_digest_it_had():
    assert TASK.phase_names == tuple(name for name, _ in EXPECTED_PHASES)
    assert BUILT.service.task() == TASK
    assert TASK.digest() == TASK_DIGEST
    assert BUILT.service.integrate().digest() == INTEGRATE_DIGEST
```

- [ ] **Step 2: Run it; it must PASS on today's code**

This test pins existing behaviour, so it is green before any change (it is the guard the later tasks must keep green).

Run: `timeout 300 uv run pytest tests/modules/workflow/application/services/test_task_declared.py -q`
Expected: all pass. If the digest assertion fails, stop: the checkout is not the one the spec was written on.

- [ ] **Step 3: Gates**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 4: Commit**

```bash
git add tests/modules/workflow/application/services/test_task_declared.py
git commit -m "workflow: pin the unchecked task and integrate digests"
```

---

### Task 2: The service holds a `CheckService`, and `task(max_fixes)` declares the checked task

**Files:**
- Modify: `unlit/modules/workflow/application/services/declared_workflows_service.py`
- Modify: `unlit/bootstrap/app.py:573-598` (`_workflow`) and its imports (around line 194)
- Modify: `tests/modules/workflow/application/services/declared_workflows.py`
- Modify: `tests/modules/workflow/walk_rig.py:131-144` (`declared_over`) and its imports
- Modify: `tests/modules/workflow/application/services/test_task_declared.py` (the Task 1 test)
- Create: `tests/modules/workflow/application/services/test_checked_declared.py`

**Interfaces:**
- Consumes: `CheckService(runner: CommandRunner, logs: SuiteLogs, files: Files, git: GitPort)` from
  `unlit/modules/workflow/application/services/check_service.py`, with bound methods `run`,
  `protected_untouched_gate`, `fix_committed_gate`; `check_is_clean`, `no_findings_gate` from
  `unlit/modules/workflow/application/logic/check_gates.py`; `FixResult` from `unlit/modules/workflow/domain/results.py`.
- Produces:
  - `DeclaredWorkflowsService(worktree, plan_check, docs_commit, rollup, verify, merge_gate, checks: CheckService, roles: RoleFiles)`
  - `DeclaredWorkflowsService.task(self, max_fixes: int | None = None) -> Workflow`
  - private `DeclaredWorkflowsService._fix_and_recheck(self, max_fixes: int) -> tuple[AgentPhase, Step]` (Task 3 reuses it)
  - test helper `Declared.checks: CheckService` (field after `merge_gate`)

- [ ] **Step 1: Check where the new test file goes**

Run: `uv run xarch where tests/modules/workflow/application/services/test_checked_declared.py`
Expected: `kind: test, integration tier`, mirrors `application/services/` in module `workflow`.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/workflow/application/services/test_checked_declared.py`:

```python
"""Integration: the checked `task` workflow, its `check`, `fix` and `recheck` phases between `review` and `verify`."""

import pytest

from tests.modules.workflow.application.services.declared_workflows import declared, role_files
from unlit.modules.workflow.application.logic.agent_timeout import agent_timeout
from unlit.modules.workflow.application.logic.check_gates import check_is_clean, no_findings_gate
from unlit.modules.workflow.domain.errors import WorkflowError
from unlit.modules.workflow.domain.phases import AgentPhase, Goto, Retry, Step
from unlit.modules.workflow.domain.results import FixResult

BUILT = declared()
TASK = BUILT.service.task()
CHECKED = BUILT.service.task(2)
CHECKED_NAMES = (
    "worktree", "explore", "mark_in_progress", "plan_check", "spec", "validate_spec", "plan", "validate_plan",
    "mark_validated", "docs_commit", "implement", "review", "check", "fix", "recheck", "verify", "mark_done",
)
FIX_INPUTS = ("branch", "base_branch", "findings", "checks", "protected", "verification", "feedback")


def test_the_checked_task_has_the_three_phases_between_review_and_verify():
    assert CHECKED.name == "task"
    assert CHECKED.phase_names == CHECKED_NAMES
    for phase in CHECKED.phases:
        if phase.name not in ("check", "fix", "recheck"):
            assert phase == TASK.phase(phase.name)


def test_the_check_step_skips_to_verify_when_clean():
    phase = CHECKED.phase("check")
    assert isinstance(phase, Step)
    assert phase.run == BUILT.checks.run
    assert phase.when is check_is_clean
    assert phase.skip_to == "verify"
    assert phase.gates == ()
    assert dict(phase.args) == {}
    assert phase.on_fail is None
    assert phase.best_effort is False
    assert CHECKED.skipped_between("check", "verify") == ("fix", "recheck")


def test_the_fix_phase_is_the_fixer_judged_by_the_two_gates():
    phase = CHECKED.phase("fix")
    assert isinstance(phase, AgentPhase)
    assert phase.role == "fixer"
    assert phase.inputs == FIX_INPUTS
    assert phase.result is FixResult
    assert phase.gates == (BUILT.checks.protected_untouched_gate, BUILT.checks.fix_committed_gate)
    assert phase.retry == Retry(2, ("schema_invalid",))
    assert phase.timeout == agent_timeout(30)
    assert phase.on_fail is None
    assert phase.writes is None


@pytest.mark.parametrize("cap, goto", [
    pytest.param(2, Goto("fix", 1), id="a cap of 2 loops back once"),
    pytest.param(5, Goto("fix", 4), id="a cap of 5 loops back four times"),
])
def test_the_recheck_step_loops_back_to_fix_below_the_cap(cap, goto):
    phase = BUILT.service.task(cap).phase("recheck")
    assert isinstance(phase, Step)
    assert phase.run == BUILT.checks.run
    assert phase.gates == (no_findings_gate,)
    assert phase.on_fail == goto
    assert phase.when is None
    assert phase.skip_to is None
    assert phase.best_effort is False
    assert dict(phase.args) == {}


def test_a_cap_of_one_gives_recheck_no_loop():
    assert BUILT.service.task(1).phase("recheck").on_fail is None


@pytest.mark.parametrize("cap", [
    pytest.param(1, id="cap 1"),
    pytest.param(2, id="cap 2"),
    pytest.param(5, id="cap 5"),
])
def test_the_checked_workflows_pass_the_check(cap):
    assert BUILT.service.check(BUILT.service.task(cap)) is None


def test_a_missing_fixer_bundle_refuses_the_checked_task_at_fix():
    service = declared(role_files(fixer=None)).service
    assert service.check(service.task()) is None
    with pytest.raises(WorkflowError) as refused:
        service.check(service.task(2))
    assert refused.value.phase == "fix"


def test_each_cap_has_its_own_digest():
    digests = [BUILT.service.task(cap).digest() for cap in (None, 1, 2, 3)]
    assert len(set(digests)) == 4
    assert BUILT.service.task(2) == CHECKED
    assert BUILT.service.task(2).digest() == CHECKED.digest()
```

Then extend the Task 1 test in `tests/modules/workflow/application/services/test_task_declared.py` with one line,
`assert BUILT.service.task(None) == TASK`, so it reads:

```python
def test_task_without_a_cap_is_the_fourteen_phases_with_the_digest_it_had():
    assert TASK.phase_names == tuple(name for name, _ in EXPECTED_PHASES)
    assert BUILT.service.task() == TASK
    assert BUILT.service.task(None) == TASK
    assert TASK.digest() == TASK_DIGEST
    assert BUILT.service.integrate().digest() == INTEGRATE_DIGEST
```

- [ ] **Step 3: Run them to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/workflow/application/services/test_checked_declared.py tests/modules/workflow/application/services/test_task_declared.py -q`
Expected: FAIL; collection of `test_checked_declared.py` errors with `TypeError: DeclaredWorkflowsService.task() takes 1 positional argument but 2 were given`, and the pin test fails the same way on `task(None)`.

- [ ] **Step 4: Add `checks` to the test helper `declared()`**

In `tests/modules/workflow/application/services/declared_workflows.py`, add the import directly before the
`declared_workflows_service` import (the block is sorted alphabetically):

```python
from unlit.modules.workflow.application.services.check_service import CheckService
```

Replace the `Declared` dataclass and `declared()` with:

```python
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
    checks: CheckService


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
    checks = CheckService(FakeCommandRunner(), FakeSuiteLogs(), files, git)
    service = DeclaredWorkflowsService(
        worktree, plan_check, docs_commit, rollup, verify, merge_gate, checks, role_files() if roles is None else roles
    )
    return Declared(service, worktree, plan_check, docs_commit, rollup, verify, merge_gate, checks)
```

- [ ] **Step 5: Add `checks` to `declared_over` in the walk rig**

In `tests/modules/workflow/walk_rig.py` add the import, sorted among the
`unlit.modules.workflow.application.services.*` imports (before `checkpoint_service`):

```python
from unlit.modules.workflow.application.services.check_service import CheckService
```

Replace `declared_over` (lines 131-144) with:

```python
def declared_over(
    git: FakeGitPort, files: FakeFiles, board: FakeBoardPort, runner: FakeCommandRunner, logs: FakeSuiteLogs
) -> DeclaredWorkflowsService:
    """The declared workflows, their steps bound to services over the given fakes."""
    lock = FakeRepositoryLock()
    return DeclaredWorkflowsService(
        WorktreeService(git, files, lock, StaleBaseService(git, lock)),
        PlanCheckService(files),
        DocsCommitService(git, files, DocsBackfillService(git, FakeScratch(), FakeClock(NOW))),
        RollupService(board),
        VerifyService(runner, logs),
        MergeGateService(git, files),
        CheckService(runner, logs, files, git),
        role_files(),
    )
```

- [ ] **Step 6: Wire `CheckService` in `unlit/bootstrap/app.py`**

Add the import among the `unlit.modules.workflow.application.services.*` imports, before
`checkpoint_service` (line 194):

```python
from unlit.modules.workflow.application.services.check_service import CheckService
```

In `_workflow`, replace the line

```python
    verify = VerifyService(SubprocessCommandRunner(ChildProcesses(), dict(os.environ), files), LocalSuiteLogs(files))
```

with

```python
    runner = SubprocessCommandRunner(ChildProcesses(), dict(os.environ), files)
    logs = LocalSuiteLogs(files)
    verify = VerifyService(runner, logs)
    checks = CheckService(runner, logs, disk, git)
```

and the `DeclaredWorkflowsService(...)` call with

```python
    declared = DeclaredWorkflowsService(
        worktree,
        PlanCheckService(disk),
        DocsCommitService(git, disk, DocsBackfillService(git, TempScratch(), clock)),
        rollup,
        verify,
        merge_gate,
        checks,
        roles,
    )
```

Note: `CheckService`'s `Files` port is `disk` (the `DiskFiles`), not `files` (the `LocalFiles`). Nothing else in
`bootstrap/` changes. If `runner` or `logs` already names something in `_workflow`'s scope, stop and report it; as of
this plan neither does.

- [ ] **Step 7: Implement `checks`, `task(max_fixes)` and `_fix_and_recheck` in the service**

In `unlit/modules/workflow/application/services/declared_workflows_service.py`:

Update the module docstring's first line to name the third workflow:

```python
"""The `task`, `integrate` and `repair` workflows, built from the steps of the services they are given, and the check
that a workflow may run."""
```

Add imports (sorted into the existing blocks):

```python
from unlit.modules.workflow.application.logic.check_gates import check_is_clean, no_findings_gate
from unlit.modules.workflow.application.services.check_service import CheckService
```

and add `FixResult` to the `unlit.modules.workflow.domain.results` import list (alphabetical: after `ExploreResult`).

Replace `__init__` with:

```python
    def __init__(
        self,
        worktree: WorktreeService,
        plan_check: PlanCheckService,
        docs_commit: DocsCommitService,
        rollup: RollupService,
        verify: VerifyService,
        merge_gate: MergeGateService,
        checks: CheckService,
        roles: RoleFiles,
    ) -> None:
        self._worktree = worktree
        self._plan_check = plan_check
        self._docs_commit = docs_commit
        self._rollup = rollup
        self._verify = verify
        self._merge_gate = merge_gate
        self._checks = checks
        self._roles = roles
```

Replace the `task` method's signature, docstring and tail. The method becomes:

```python
    def task(self, max_fixes: int | None = None) -> Workflow:
        """The `task` workflow, its steps the bound methods of the held services; two calls with the same `max_fixes`
        give equal workflows.

        With no `max_fixes`, the fourteen phases from `worktree` to `mark_done`. With a `max_fixes` of at least 1,
        seventeen: `check`, `fix` and `recheck` between `review` and `verify`, `check` skipping to `verify` on a clean
        report, and the fixer running at most `max_fixes` times."""
        checked = () if max_fixes is None else (
            Step("check", self._checks.run, when=check_is_clean, skip_to="verify"),
            *self._fix_and_recheck(max_fixes),
        )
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
            *checked,
            self._verify_phase(),
            Step("mark_done", self._rollup.set_status, args={"status": "done"}, best_effort=True),
        ))
```

(The only differences from today's body are the signature, the docstring, the `checked` local and the `*checked,`
line; every other phase stays exactly as it is, which the Task 1 digest pin proves.)

Add the private builder after `_verify_phase` at the bottom of the class:

```python
    def _fix_and_recheck(self, max_fixes: int) -> tuple[AgentPhase, Step]:
        fix = AgentPhase(
            "fix",
            role="fixer",
            inputs=("branch", "base_branch", "findings", "checks", "protected", "verification", "feedback"),
            result=FixResult,
            gates=(self._checks.protected_untouched_gate, self._checks.fix_committed_gate),
            retry=Retry(2, ("schema_invalid",)),
            timeout=agent_timeout(30),
        )
        recheck = Step(
            "recheck",
            self._checks.run,
            gates=(no_findings_gate,),
            on_fail=Goto("fix", max_fixes - 1) if max_fixes > 1 else None,
        )
        return fix, recheck
```

- [ ] **Step 8: Run the new and pin tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/workflow/application/services/test_checked_declared.py tests/modules/workflow/application/services/test_task_declared.py -q`
Expected: all PASS.

- [ ] **Step 9: Run the three gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. `uv run ruff check --fix` may be used only to re-sort imports. Any red test outside the two files
above means the unchecked workflows changed: stop and report it; do not edit that test.

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/workflow/application/services/declared_workflows_service.py unlit/bootstrap/app.py \
  tests/modules/workflow/application/services/declared_workflows.py tests/modules/workflow/walk_rig.py \
  tests/modules/workflow/application/services/test_task_declared.py \
  tests/modules/workflow/application/services/test_checked_declared.py
git commit -m "workflow: the checked task, with check, fix and recheck between review and verify"
```

---

### Task 3: `repair(max_fixes)`

**Files:**
- Modify: `unlit/modules/workflow/application/services/declared_workflows_service.py`
- Modify: `tests/modules/workflow/application/services/test_checked_declared.py`

**Interfaces:**
- Consumes: `DeclaredWorkflowsService._fix_and_recheck(max_fixes: int) -> tuple[AgentPhase, Step]` (Task 2).
- Produces: `DeclaredWorkflowsService.repair(self, max_fixes: int) -> Workflow` (Task 4 uses it).

- [ ] **Step 1: Write the failing tests**

Append to `tests/modules/workflow/application/services/test_checked_declared.py`:

```python
def test_repair_is_fix_then_recheck():
    repair = BUILT.service.repair(3)
    task = BUILT.service.task(3)
    assert repair.name == "repair"
    assert repair.phases == (task.phase("fix"), task.phase("recheck"))


def test_a_cap_of_one_gives_repair_s_recheck_no_loop():
    assert BUILT.service.repair(1).phase("recheck").on_fail is None
    assert BUILT.service.repair(2).phase("recheck").on_fail == Goto("fix", 1)


@pytest.mark.parametrize("cap", [
    pytest.param(1, id="repair with cap 1"),
    pytest.param(2, id="repair with cap 2"),
])
def test_the_repair_workflow_passes_the_check(cap):
    assert BUILT.service.check(BUILT.service.repair(cap)) is None


def test_a_missing_fixer_bundle_refuses_repair_at_fix():
    service = declared(role_files(fixer=None)).service
    with pytest.raises(WorkflowError) as refused:
        service.check(service.repair(2))
    assert refused.value.phase == "fix"


def test_each_repair_cap_has_its_own_digest_apart_from_the_task_s():
    task_digests = {BUILT.service.task(cap).digest() for cap in (None, 1, 2, 3)}
    repair_digests = {BUILT.service.repair(cap).digest() for cap in (1, 2)}
    assert len(repair_digests) == 2
    assert repair_digests.isdisjoint(task_digests)
    assert BUILT.service.repair(2) == BUILT.service.repair(2)
    assert BUILT.service.repair(2).digest() == BUILT.service.repair(2).digest()
```

- [ ] **Step 2: Run them to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/workflow/application/services/test_checked_declared.py -q`
Expected: the five new tests FAIL with `AttributeError: 'DeclaredWorkflowsService' object has no attribute 'repair'`;
the Task 2 tests still pass.

- [ ] **Step 3: Implement `repair`**

In `unlit/modules/workflow/application/services/declared_workflows_service.py`, add after `integrate`:

```python
    def repair(self, max_fixes: int) -> Workflow:
        """The `repair` workflow: the checked `task`'s `fix` then `recheck` for a `max_fixes` of at least 1, equal to
        those of `task(max_fixes)`; its caller seeds the context key `check`. Two calls with the same `max_fixes` give
        equal workflows."""
        return Workflow("repair", self._fix_and_recheck(max_fixes))
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/workflow/application/services/test_checked_declared.py -q`
Expected: all PASS.

- [ ] **Step 5: Run the three gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/application/services/declared_workflows_service.py \
  tests/modules/workflow/application/services/test_checked_declared.py
git commit -m "workflow: the repair workflow, fix then recheck"
```

---

### Task 4: `describe(max_fixes)`, `DescribeWorkflows(max_fixes)` and the controller

**Files:**
- Modify: `unlit/modules/workflow/contract/commands.py:125-127` (`DescribeWorkflows`)
- Modify: `unlit/modules/workflow/application/controller.py:87-90` (`describe_workflows`)
- Modify: `unlit/modules/workflow/application/services/declared_workflows_service.py` (`describe`)
- Modify: `tests/modules/workflow/application/test_describe_workflows.py` (append two tests; the two existing ones stay byte for byte)

**Interfaces:**
- Consumes: `task(max_fixes)`, `integrate()`, `repair(max_fixes)` (Tasks 2-3).
- Produces: `DescribeWorkflows(max_fixes: int | None = None)`;
  `DeclaredWorkflowsService.describe(self, max_fixes: int | None = None) -> tuple[WorkflowDescription, ...]`.

- [ ] **Step 1: Write the failing tests**

Append to `tests/modules/workflow/application/test_describe_workflows.py` (leave its imports and two existing tests
exactly as they are; the names used below are all already imported there):

```python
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
```

- [ ] **Step 2: Run them to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/workflow/application/test_describe_workflows.py -q`
Expected: both new tests FAIL with `TypeError: DescribeWorkflows.__init__() got an unexpected keyword argument 'max_fixes'`; the two existing tests pass.

- [ ] **Step 3: Add `max_fixes` to the command**

In `unlit/modules/workflow/contract/commands.py`, replace the `DescribeWorkflows` class with:

```python
@dataclass(frozen=True)
class DescribeWorkflows:
    """Describe each declared workflow: its name, its current digest and the agent phases it dispatches. With no
    `max_fixes`, `task` then `integrate`; with a `max_fixes` of at least 1, the checked `task` for that cap, `integrate`,
    then `repair` for that cap."""

    max_fixes: int | None = None
```

- [ ] **Step 4: Add `max_fixes` to `describe`**

In `unlit/modules/workflow/application/services/declared_workflows_service.py`, replace `describe` with:

```python
    def describe(self, max_fixes: int | None = None) -> tuple[WorkflowDescription, ...]:
        """Each declared workflow with its name, its digest and its agent phase names: with no `max_fixes`, `task` then
        `integrate`; with a `max_fixes` of at least 1, `task(max_fixes)`, `integrate`, then `repair(max_fixes)`. Builds
        the workflows and nothing else."""
        workflows = (self.task(), self.integrate()) if max_fixes is None else (
            self.task(max_fixes), self.integrate(), self.repair(max_fixes)
        )
        return tuple(WorkflowDescription(each.name, each.digest(), agent_phase_names(each)) for each in workflows)
```

- [ ] **Step 5: Forward the cap in the controller**

In `unlit/modules/workflow/application/controller.py`, replace `describe_workflows` with:

```python
    def describe_workflows(self, cmd: DescribeWorkflows) -> WorkflowsDescribed:
        """Every declared workflow with its name, current digest and agent phase names: with no `cmd.max_fixes`, `task`
        then `integrate`; with a `cmd.max_fixes` of at least 1, the checked `task` for that cap, `integrate`, then
        `repair` for that cap. Reads no file and compiles nothing."""
        return WorkflowsDescribed(self._workflows.describe(cmd.max_fixes))
```

`unlit/bootstrap/app.py:655` (`DescribeWorkflows()`) is not touched.

- [ ] **Step 6: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/workflow/application/test_describe_workflows.py -q`
Expected: all four PASS.

- [ ] **Step 7: Run the three gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. Then confirm this card wrote no `xarch` under `unlit/`:
`git diff HEAD~3 -- unlit | grep -i xarch` (HEAD~3 is the commit before Task 1). Expected: no output.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/workflow/contract/commands.py unlit/modules/workflow/application/controller.py \
  unlit/modules/workflow/application/services/declared_workflows_service.py \
  tests/modules/workflow/application/test_describe_workflows.py
git commit -m "workflow: describe the checked task, integrate and repair for a cap"
```

---

## Self-review against the spec

- 1.1 / 3.1 constructor + 3.6 wiring (app.py, `declared()`, `declared_over`, helpers.py untouched): Task 2, Steps 4-7.
- 1.2 / 3.2 `task(max_fixes)`, verbatim phases, same bound method, equal on two calls: Task 2.
- 1.3 / 3.3 `repair`, one private builder: Tasks 2 (builder) and 3.
- 1.4 / 3.4 / 3.5 `describe`, `DescribeWorkflows`, controller: Task 4.
- 5.1 pin test: Task 1, extended with `task(None)` in Task 2.
- 5.2 tests: Task 2 (layout, check, fix, recheck, cap 1 for task, check passes, digests) and Task 3 (repair, cap 1 for repair, repair passes check, repair digests).
- 5.3 tests: Task 4; existing two tests untouched.
- 6 error paths: `task(None)`/`describe(None)`/`DescribeWorkflows()` (Tasks 1, 2, 4); missing `fixer` refused at `fix` (Tasks 2, 3); a cap above 5 built as declared (`task(5)` in Task 2).
- 7 out of scope: no change to `walk_service.py`, `tests/scenario/`, `engine-deviations.md`, or new bootstrap files.
<!-- task-pipeline: validated -->
