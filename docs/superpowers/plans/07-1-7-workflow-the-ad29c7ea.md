# 07.1.7 workflow: the service builds the run's task from a flow — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `DeclaredWorkflowsService.task`, `repair`, `describe` take an optional flow document (`edits`), and a new `explain` answers the built `task` with the `FlowPlan` it came from; with no flow nothing changes.

**Architecture:** One private method `_compose(max_fixes, edits)` runs the four stages (`read_flow` → `compose_flow` → `read_phase` per table → `Workflow("task", ...)` + `check`), raising one `WorkflowDeclarationError` for the first stage with problems. `task`, `explain`, `repair` and `describe` branch on `edits is None`: `None` keeps today's exact code path, a document goes through `_compose`. The recheck cap moves into one helper `_capped` shared by `_check_phases` and `_compose`.

**Tech Stack:** Python 3.13, pytest, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/07-1-7-workflow-the-ad29c7ea.md` (prepended below, verbatim).

---

## The spec

### 07.1.7 workflow: the service builds the run's task from a flow

Card `ad29c7ea-b5ce-4d92-82e2-e42e38353a1b`, subtask of story S1 (`0a652892`). Plan: card 07.1.7 (plan
`docs/superpowers/plans/2026-12-08-phase-07-revised.md`, lines 381-406, on `docs/repository-roles-spec`, commit
`2820681f`). Parent design: `docs/superpowers/specs/2026-12-08-phase-07-revised-design.md` (**the parent spec**, same
branch), sections 7 (lines 230-303) and 9 (lines 318-356).

#### 1. What it delivers

`DeclaredWorkflowsService` turns one flow's document (the `edits` a run carries, section 3 of the parent spec) into the
run's `task` workflow, its `repair` workflow, and their description, and explains the flow it built. Every piece it
composes exists (`read_flow`, `compose_flow`, `read_phase`, the bundled tables, the registry, `check`); this card only
wires them in the service. With no flow, nothing changes.

The only source file that changes is `unlit/modules/workflow/application/services/declared_workflows_service.py`.

#### 2. Observable behavior

##### 2.1 `task(max_fixes: int | None = None, edits: Mapping[str, object] | None = None) -> Workflow`

- **No flow.** `edits=None`: the workflow is exactly what `task(max_fixes)` returns today, by the same path. Every
  existing caller (`controller.py` `describe(cmd.max_fixes)`, `walk_service.py` `task(...)`, `repair(...)`) keeps
  working without a change (positional `max_fixes`, new parameters keyword-defaulted to `None`).
- **A flow.** `edits` is given (any object; the service never assumes it is a mapping). The service builds the
  workflow in four stages; the first stage with a problem ends the build, and only that stage's problems are raised,
  all of them, as one `WorkflowDeclarationError` (in the order the stage gives them):
  1. **Form.** `read_flow(edits)`. Its problems keep the keys `read_flow` gives (`steps[3]`, `step.build.run`, `""`).
  2. **Composition.** `compose_flow(TASK["phases"], CHECK_PHASES if max_fixes is not None else (), flow)`. Its
     problems keep `compose_flow`'s keys.
  3. **Each phase.** Every table of `plan.tables`, in order, through
     `read_phase(table, self.registry(checked=max_fixes is not None), key=f"step.{name}", bundled=True)`, where `name`
     is the table's `name`. The problems of all tables are collected before raising.
  4. **The whole workflow.** The phases form `Workflow("task", phases)` (the workflow is always named `task`; a flow's
     own `name` never reaches it). With a `max_fixes`, the phase `recheck` gets `on_fail=Goto("fix", max_fixes - 1)`
     when `max_fixes > 1`, else `on_fail=None`, exactly as `_check_phases` sets it today (the cap of 06 as 07.1.4 left
     it). Then `self.check(workflow)`; a `WorkflowError` it raises becomes
     `WorkflowDeclarationError([DeclarationProblem("", str(error))])`, whose text is the bare message, with the
     original error as `__cause__`. Any other exception of `check` (a role-files failure that is not a
     `RoleBundleError`) propagates unchanged, as it does today.
- **Equal in, equal out.** Two calls with equal `max_fixes` and equal `edits` give equal workflows with one digest.
  The service never changes `edits` or anything inside it.
- **The empty flow is the bundled task.** `task(m, {})` equals `task(m)` for `m` in `None, 1, 2`, with the pinned
  digests (`task()` `1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62`; `task(1)`
  `25bc765e…17ddea`, `task(2)` `9beadbbb…975020` as `test_checked_declared.py` pins them). Parent spec section 11
  (line 375) and section 7.1 (line 249); review focus 1 of the plan.
- **What a flow composes into**, as the parent spec's section 7 fixes it and `compose_flow` already builds it:
  - `remove = ["spec", "validate_spec", "plan", "validate_plan"]` (parent spec 3.3, line 121) gives seven phases:
    `worktree, explore, mark_in_progress, implement, review, verify, mark_done`; `review.gates` are
    `(review_blockers_gate, review_commits_gate)` (section 7.2, the `review` gate row, no `plan_hash`).
  - the owner's flow of the parent spec's section 1 (lines 27-35): `steps = ["explore", "implement",
    "security_review"]` with `[step.security_review]` `prompt`, `blocks = true`, `on_fail = "implement"` gives seven
    phases: `worktree, explore, mark_in_progress, implement, security_review, verify, mark_done`. `security_review`
    is an `AgentPhase` with `result=StepResult`, `gates=(step_ok_gate,)`, `on_fail=Goto("implement", 1)`,
    `prompt` the prompt's text, `notes=("one_shot",)` (the flow has no `docs_commit`, so no other note applies).
  - an own command step (`run = [...]`) is a `Step` running `VerifyService.run_commands` with
    `args == {"step_commands": (<the commands, in order, as a tuple>)}`.
  - with a `max_fixes`, `check`, `fix`, `recheck` come directly after the last work step (an own step placed after
    `review` included) and before `verify`.
  In a flow document the `prompt` of a step is the table `{"path": ..., "text": ...}` that `profile` hands on (card
  07.2.5); the tests write it that way.

##### 2.2 `explain(max_fixes: int | None, edits: Mapping[str, object] | None) -> tuple[Workflow, FlowPlan]`

- The workflow `task(max_fixes, edits)` returns, and the `FlowPlan` `compose_flow` gave for it (its `tables`,
  `left_out`, `warnings`). It raises exactly what `task(max_fixes, edits)` raises.
- With `edits=None`: the workflow is `task(max_fixes)` and the plan is that of the empty flow
  `Flow(None, None, (), True, {})`: the bundled tables (with the check tables before `verify` when `max_fixes` is
  set), `left_out == ()`, `warnings == ()`.
- `remove` that takes `spec` and `plan` but not `validate_spec`/`validate_plan` shows each left-out step in
  `left_out`; `verify = false` shows the no-verification warning. These are `compose_flow`'s values, passed through.

##### 2.3 `repair(max_fixes: int, edits: Mapping[str, object] | None = None) -> Workflow`

- `edits=None`: today's `repair(max_fixes)`, unchanged.
- With `edits`: the service builds `task(max_fixes, edits)` (raising what it raises); when that workflow holds both
  `fix` and `recheck`, the answer is `Workflow("repair", (fix, recheck))`, those two very phases (so a `fix` table's
  `model`, `instructions`, `prompt` or `timeout_minutes` reaches `repair`, and `recheck`'s `on_fail` is the cap's);
  otherwise today's `repair(max_fixes)`.
- `repair(m, {})` equals `repair(m)` for `m` in `1, 2` (digests `repair(1)` `1bb811e1…e9d380`, `repair(2)`
  `90202a22…43e2be`, as `test_checked_declared.py` pins them).

##### 2.4 `describe(max_fixes: int | None = None, task_edits: Mapping[str, object] | None = None)`

- `task_edits=None`: today's output, byte for byte.
- With `task_edits`: the same shape (`task`, `integrate`, then `repair` when `max_fixes` is set), with `task` being
  `task(max_fixes, task_edits)` and `repair` being `repair(max_fixes, task_edits)`; `integrate` is unchanged. Each
  `WorkflowDescription` carries that workflow's name, digest and agent phase names (an own agent step's name among
  them). It raises the `WorkflowDeclarationError` `task` raises.

##### 2.5 The digest of a flow

`Workflow.digest()` is unchanged (it hashes the workflow's name and every phase, the six repository fields of an
agent phase included). So, for the built `task`:

- each of these, changed one at a time from a base flow, gives a different digest from the base and from each other:
  an own agent step's `prompt` text, a built-in step's `instructions`, a step's `model`, `timeout_minutes`, an own
  step's `blocks`, `on_fail`, `inputs`, an own command step's `run`; a step removed; `verify = false`;
- one flow written two ways has one digest: `remove = ["spec", "validate_spec", "plan", "validate_plan"]` and
  `steps = ["explore", "implement", "review"]`;
- the flow's `name` is not in the digest: the same flow with `name = "quick"`, with another name, and with none, has
  one digest.

#### 3. Error paths

| Input | Raised | Problems |
|---|---|---|
| `edits` not a table, or with a form problem (`steps` beside `remove`, a bookkeeping name, a key not of a flow) | `WorkflowDeclarationError` | `read_flow`'s, alone, even when composition would also fail |
| a flow that reads but does not compose (`steps` naming `validate_plan` without `plan`; an `on_fail` naming no earlier step; a `fix` table with no `max_fixes`) | `WorkflowDeclarationError` | `compose_flow`'s, alone |
| a composed table `read_phase` refuses | `WorkflowDeclarationError` | every table's, keys `step.<name>.<path>` |
| a workflow `check` refuses (a built-in role whose bundle does not load) | `WorkflowDeclarationError` | one: `DeclarationProblem("", str(WorkflowError))` |
| `check` raising anything but `WorkflowError` | that exception, unchanged | none |

`repair`, `explain` and `describe` with edits raise exactly what `task` raises for the same `max_fixes` and edits.

#### 4. Tests

All new tests are in the integration tier as `uv run xarch where` gives it for `tests/modules/workflow/application/
services/`: they drive `DeclaredWorkflowsService` over the fakes of `tests/fakes/` (through `declared()`,
`role_files()` of `tests/modules/workflow/application/services/declared_workflows.py`), because the service is the
unit that wires the logic to the registry and the role files; the pure pieces each already have their unit tests in
`tests/modules/workflow/application/logic/`. No test asserts on the wall clock. No existing test changes.

In `tests/modules/workflow/application/services/test_declared_workflows_service.py` (written first):

| Test | Proves |
|---|---|
| `test_no_flow_and_an_empty_flow_are_the_bundled_task` (parametrized over `max_fixes` `None`, `1`, `2`) | `task(m, {}) == task(m)`, and the pinned digest of each; written first, passes once `edits` exists. Review focus 1 |
| `test_the_quick_flow_is_seven_phases` | phase names; `review.gates == (review_blockers_gate, review_commits_gate)` |
| `test_the_owners_flow` | seven phase names; `security_review`'s `result`, `gates`, `on_fail`, `prompt` text, `notes` |
| `test_a_command_step_runs_its_own_commands` | the step's `run` is `run_commands` of the held `VerifyService`, `args == {"step_commands": (...)}` |
| `test_form_problems_come_alone_then_composition_then_the_whole_workflow` | three cases (parametrized, one `id` each): a form problem beside a composition one raises only the form one; a composition problem raises only that; an empty flow over `role_files(coder=RoleBundleError(...))` raises one problem with key `""` and the `check` refusal's text |
| `test_a_checked_run_places_the_check_after_the_last_work_step` | with `max_fixes=2` and an own step `after = "review"`: `..., review, <own>, check, fix, recheck, verify, mark_done`; `recheck.on_fail == Goto("fix", 1)` |
| `test_repair_takes_the_runs_fixer` | with a `[step.fix]` `model`, `repair(2, edits)` is `fix, recheck` of `task(2, edits)`, its `fix.model` the written one; `repair(2, {})` equals `repair(2)` |
| `test_explain_with_no_edits_is_the_plan_of_the_empty_flow` | the workflow equals `task(m)`; plan tables are the bundled ones; `left_out == ()`, `warnings == ()` |
| `test_explain_answers_what_compose_flow_leaves_out_and_warns` | `remove = ["spec", "plan"]` lists `validate_spec`, `validate_plan` in `left_out`; `verify = false` gives the warning |
| `test_describe_with_a_flow_describes_its_task_and_repair` | `describe(2, edits)` digests equal `task(2, edits)`, `integrate()`, `repair(2, edits)`; an own agent step's name is among the agent phase names; `describe(m, None) == describe(m)` |
| `test_the_same_flow_twice_is_one_workflow_and_the_document_is_untouched` | two calls equal; `edits` equal to a deep copy taken before |

In `tests/modules/workflow/application/services/test_declared_digest.py` (new; same tier and reason):

| Test | Proves |
|---|---|
| `test_each_key_of_a_step_changes_the_digest` (parametrized, one `id` per key: `prompt` text, `instructions`, `model`, `timeout_minutes`, `blocks`, `on_fail`, `inputs`, `run`) | the changed flow's digest differs from the base flow's |
| `test_a_removed_step_changes_the_digest`, `test_verify_false_changes_the_digest` | each differs from the base |
| `test_every_change_has_its_own_digest` | the base and all ten changed flows give eleven distinct digests |
| `test_one_flow_written_two_ways_has_one_digest` | `remove` and the matching `steps` |
| `test_the_flows_name_is_not_in_the_digest` | `name = "quick"`, another name and none: one digest |

#### 5. For the planner

**Global constraints** (copied from the card and the plan's Global Constraints, lines 40-56):

- Gates green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract only.
- `tests/scenario/` frozen; nothing under `unlit/modules/workflow/adapters/bundles/` changes; nothing in
  `unlit/bootstrap/`.
- The digests `task` `1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62` and `integrate`
  `cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1`, and 06's checked ones, never change.
- `export TMPDIR=/home/mtts/.cache/ur-tmp` before a test run; never `unlit run` or `unlit resume`.
- Tests first; a pin of today's value passes on the untouched code; no existing test changes.
- Commit: `workflow: the service builds the run's task from a flow`.

**Review focus**:

1. The empty flow `{}` is the bundled task and repair, with and without a cap, digest for digest.
2. A flow's problems surface one stage at a time: no composition problem beside a form problem.
3. The cap of 06 on `recheck` holds for a flow's task and its repair, and a `fix` table reaches `repair`.
4. The workflow is named `task` whatever the flow's `name`.
5. `edits` is never mutated, and a non-mapping `edits` is a refusal, not a crash.

#### 6. Out of scope

- The contract (`DescribeWorkflows.task_edits`, `TaskEditsRefused`, `ExplainTask`), the controller and `WalkService`:
  card 07.1.8.
- `profile` (reading the flows and their prompt files): cards 07.2.4, 07.2.5. `runs` and the command line: story 3.
- `integrate` and `repair` as flows; everything of the parent spec's sections 14 and 16 (lines 430-465).
- Any change to `read_flow`, `compose_flow`, `read_phase`, the registry, `check`, or `Workflow.digest`.

---

## Global Constraints

- Gates green on every commit: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- `export TMPDIR=/home/mtts/.cache/ur-tmp` before a test run; never `unlit run` or `unlit resume`.
- No `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract only.
- `tests/scenario/` frozen; nothing under `unlit/modules/workflow/adapters/bundles/` changes; nothing in `unlit/bootstrap/`.
- The only source file that changes is `unlit/modules/workflow/application/services/declared_workflows_service.py`.
- No change to `read_flow`, `compose_flow`, `read_phase`, the registry, `check`, or `Workflow.digest`.
- The digests `task` `1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62` and `integrate`
  `cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1`, and 06's checked ones (`task(1)`
  `25bc765ebe08eb61301acc101955ed2de022782946f2e59827a2f2b94817ddea`, `task(2)`
  `9beadbbbf271478044d3861d26b96d05b4caac3d4f8bbeadefa03d1568975020`, `repair(1)`
  `1bb811e1e8070097bd30978496a4d026c588ffe2ccba0bc3cc097a1f31e9d380`, `repair(2)`
  `90202a225c0c83f1e1ab09e7d32b3af707fff7297f04d2b548f2f2146343e2be`), never change.
- Tests first; a pin of today's value passes on the untouched code; no existing test changes (new tests are appended).
- Commit subject of the card: `workflow: the service builds the run's task from a flow` (Task 1); Tasks 2 and 3 use the
  subjects given in their commit steps.
- Never use `pkill`/`killall`; stop a stuck run with `timeout`.

## Review Focus

1. A non-table `edits` (a list, a string): expected one `WorkflowDeclarationError` with the problem
   `DeclarationProblem("", "must be a table")`, never a `TypeError`/`AttributeError` — pinned in Task 1
   (`test_a_document_that_is_not_a_table_is_refused`).
2. A cap of 1 with a flow: `recheck.on_fail` is `None` in both the flow's `task(1, edits)` and `repair(1, edits)`, as in
   06 — pinned in Task 2 (`test_a_cap_of_one_gives_a_flows_recheck_no_loop`).
3. A flow's `name` leaking into the workflow's name: expected always `task` — pinned in Task 1
   (`test_the_workflow_is_named_task_whatever_the_flows_name`) and by digest in Task 3.
4. A role-files failure that is not a `RoleBundleError` under a flow: expected to propagate as-is (not wrapped) — pinned in
   Task 1 (`test_a_role_file_that_cannot_be_read_propagates_with_a_flow`).
5. `explain(m, None)` must not load role files (today's `task(m)` does not): pinned in Task 2 by
   `test_explain_with_no_edits_is_the_plan_of_the_empty_flow` running over `UnreadableRoleFiles`.

---

## File Structure

- Modify: `unlit/modules/workflow/application/services/declared_workflows_service.py` — new parameters on `task`,
  `repair`, `describe`; new `explain`; private `_compose`, `_plan`, `_capped`.
- Modify (append only): `tests/modules/workflow/application/services/test_declared_workflows_service.py` — the flow
  tests of spec section 4's first table, plus the Review Focus pins.
- Create: `tests/modules/workflow/application/services/test_declared_digest.py` — the digest tests of spec section 4's
  second table.

Facts the engineer can rely on (each was checked against the current code while writing this plan):

- `read_flow(document) -> tuple[Flow | None, tuple[DeclarationProblem, ...]]`
  (`unlit/modules/workflow/application/logic/read_flow.py`), never raises.
- `compose_flow(bundled, checks, flow) -> tuple[FlowPlan | None, tuple[DeclarationProblem, ...]]`
  (`unlit/modules/workflow/application/logic/compose_flow.py`).
- `read_phase(table, registry, *, key, bundled=False) -> tuple[Step | AgentPhase | None, tuple[DeclarationProblem, ...]]`
  (`unlit/modules/workflow/application/logic/read_phase.py`).
- `TASK`, `CHECK_PHASES` in `unlit/modules/workflow/application/logic/bundled_workflows.py`.
- `Flow`, `FlowPlan`, `LeftOut`, `DeclarationProblem` in `unlit/modules/workflow/domain/declaration.py`.
- `WorkflowDeclarationError(problems)` and `WorkflowError` in `unlit/modules/workflow/domain/errors.py`.
- `step_ok_gate`, `review_blockers_gate`, `review_commits_gate` in `unlit/modules/workflow/application/logic/gates.py`;
  `StepResult` in `unlit/modules/workflow/domain/results.py`.
- Composing `{}` through the four stages gives exactly `task(m)` for `m` in `None, 1, 2` (same digest).
- `read_flow({"steps": ["validate_plan"], "remove": ["spec"]})` problems:
  `(DeclarationProblem("steps", "cannot be combined with remove: list the steps, or remove from the built-in ones"),)`.
- `compose_flow` for `{"steps": ["validate_plan"]}` problems:
  `(DeclarationProblem("steps[0]", "'validate_plan' needs the step 'plan' before it"),)`.
- `read_flow(["x"])` problems: `(DeclarationProblem("", "must be a table"),)`.
- `check` of the bundled task over `role_files(coder=BROKEN_CODER)` raises `WorkflowError` with text
  `"phase 'implement': role 'coder' does not load: role 'coder': policy.toml is missing (coder/policy.toml)"`.

---

### Task 1: `task(max_fixes, edits)` builds the run's task from a flow

**Files:**
- Modify: `unlit/modules/workflow/application/services/declared_workflows_service.py` (imports at lines 3-25; `task` at
  lines 59-70; `_check_phases` at lines 139-143)
- Test: `tests/modules/workflow/application/services/test_declared_workflows_service.py` (imports at lines 1-21; append
  at end of file)

**Interfaces:**
- Consumes: `read_flow`, `compose_flow`, `read_phase`, `TASK`, `CHECK_PHASES`, `self.registry(checked=...)`,
  `self.check(workflow)` — all existing.
- Produces:
  - `DeclaredWorkflowsService.task(self, max_fixes: int | None = None, edits: Mapping[str, object] | None = None) -> Workflow`
  - `DeclaredWorkflowsService._compose(self, max_fixes: int | None, edits: object) -> tuple[Workflow, FlowPlan]`
  - `DeclaredWorkflowsService._plan(self, max_fixes: int | None, flow: Flow) -> FlowPlan`
  - module function `_capped(phase: Step | AgentPhase, max_fixes: int) -> Step | AgentPhase`
  - test constants in `test_declared_workflows_service.py`: `QUICK`, `SECURITY_PROMPT`, `OWNERS`, `QUICK_NAMES`,
    `OWNERS_NAMES` (Task 2 uses `OWNERS` and `SECURITY_PROMPT`).

- [ ] **Step 1: Write the pin of the empty flow (passes once `edits` exists)**

Replace the import block at the top of `tests/modules/workflow/application/services/test_declared_workflows_service.py`
(lines 1-21, ending at `from unlit.modules.workflow.domain.results import CriticResult, FixResult`) with:

```python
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
```

(`copy`, `DeclarationProblem`, `LeftOut`, `WorkflowDeclarationError`, `StepResult`, `review_blockers_gate`,
`step_ok_gate` are new; every other line is unchanged. Before replacing, open the file and confirm lines 1-21 are exactly
the old block with these names removed; if the existing block differs, keep it and add only the new names.)

Append at the end of the file:

```python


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
    1: "25bc765ebe08eb61301acc101955ed2de022782946f2e59827a2f2b94817ddea",
    2: "9beadbbbf271478044d3861d26b96d05b4caac3d4f8bbeadefa03d1568975020",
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
```

- [ ] **Step 2: Run it to see it fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_declared_workflows_service.py -k empty_flow`
Expected: 3 FAIL with `TypeError: DeclaredWorkflowsService.task() takes from 1 to 2 positional arguments but 3 were given`.

- [ ] **Step 3: Write the remaining failing tests of Task 1**

Append to the same file:

```python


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
```

Note: `BROKEN_CODER` is already a module constant of this file (line 26); `role_files(**{"coder": BROKEN_CODER})` holds
the broken bundle for `coder` only.

- [ ] **Step 4: Run them to see them fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_declared_workflows_service.py`
Expected: every new test FAILS with the `TypeError` of Step 2 (too many positional arguments to `task`); every existing
test passes.

- [ ] **Step 5: Implement `task` with a flow**

In `unlit/modules/workflow/application/services/declared_workflows_service.py`:

Replace the import lines

```python
from dataclasses import replace

from unlit.modules.workflow.application.logic.agent_phase_names import agent_phase_names
from unlit.modules.workflow.application.logic.agent_timeout import LAUNCHER_TIMEOUT
from unlit.modules.workflow.application.logic.bundled_workflows import CHECK_PHASES, INTEGRATE, TASK, read_bundled
from unlit.modules.workflow.application.logic.check_gates import check_is_clean, no_findings_gate
from unlit.modules.workflow.application.logic.prompt import INPUT_NAMES
```

with

```python
from collections.abc import Mapping
from dataclasses import replace

from unlit.modules.workflow.application.logic.agent_phase_names import agent_phase_names
from unlit.modules.workflow.application.logic.agent_timeout import LAUNCHER_TIMEOUT
from unlit.modules.workflow.application.logic.bundled_workflows import CHECK_PHASES, INTEGRATE, TASK, read_bundled
from unlit.modules.workflow.application.logic.check_gates import check_is_clean, no_findings_gate
from unlit.modules.workflow.application.logic.compose_flow import compose_flow
from unlit.modules.workflow.application.logic.prompt import INPUT_NAMES
from unlit.modules.workflow.application.logic.read_flow import read_flow
from unlit.modules.workflow.application.logic.read_phase import read_phase
```

and replace

```python
from unlit.modules.workflow.domain.declaration import Registry, StepEntry
from unlit.modules.workflow.domain.errors import RoleBundleError
```

with

```python
from unlit.modules.workflow.domain.declaration import DeclarationProblem, Flow, FlowPlan, Registry, StepEntry
from unlit.modules.workflow.domain.errors import RoleBundleError, WorkflowDeclarationError, WorkflowError
```

Replace the whole `task` method (lines 59-70) with:

```python
    def task(self, max_fixes: int | None = None, edits: Mapping[str, object] | None = None) -> Workflow:
        """The `task` workflow, its steps the bound methods of the held services; two calls with equal `max_fixes` and
        equal `edits` give equal workflows. `edits` is never changed.

        With no `edits` and no `max_fixes`, the fourteen phases from `worktree` to `mark_done`. With a `max_fixes` of
        at least 1, seventeen: `check`, `fix` and `recheck` between `review` and `verify`, `check` skipping to `verify`
        on a clean report, and the fixer running at most `max_fixes` times.

        With `edits`, one flow's document of any type, the workflow named `task` that the flow composes into, the check
        phases directly after its last work step when `max_fixes` is given, `recheck` capped as above; `{}` gives the
        workflow of no `edits`. The first of these stages with problems raises one `WorkflowDeclarationError` holding
        that stage's problems only, in its order: the flow's form (`read_flow`), its composition (`compose_flow`), each
        composed table (`read_phase`, keys `step.<name>.<path>`, every table's problems together), and the whole
        workflow (`check`: its `WorkflowError` becomes the one problem `("", <its text>)`, that error the `__cause__`).
        Any other exception of `check` propagates unchanged."""
        if edits is not None:
            return self._compose(max_fixes, edits)[0]
        workflow = read_bundled(TASK, self.registry()).workflow
        if max_fixes is None:
            return workflow
        at = workflow.phase_names.index("verify")
        return Workflow(workflow.name, workflow.phases[:at] + self._check_phases(max_fixes) + workflow.phases[at:])
```

Replace `_check_phases` (lines 139-143) with these, keeping them the last members of the class, then add the module
function `_capped` after the class:

```python
    def _check_phases(self, max_fixes: int) -> tuple[Step | AgentPhase, ...]:
        check, fix, recheck = read_bundled(
            {"name": "check", "phases": CHECK_PHASES}, self.registry(checked=True)
        ).workflow.phases
        return check, fix, _capped(recheck, max_fixes)

    def _compose(self, max_fixes: int | None, edits: object) -> tuple[Workflow, FlowPlan]:
        """The `task` workflow `edits` composes into and its plan, as `task` describes; raises what `task` raises."""
        flow, problems = read_flow(edits)
        if flow is None:
            raise WorkflowDeclarationError(problems)
        plan = self._plan(max_fixes, flow)
        registry = self.registry(checked=max_fixes is not None)
        phases: list[Step | AgentPhase] = []
        found: list[DeclarationProblem] = []
        for table in plan.tables:
            phase, problems = read_phase(table, registry, key=f"step.{table['name']}", bundled=True)
            found.extend(problems)
            if phase is not None:
                phases.append(phase if max_fixes is None or phase.name != "recheck" else _capped(phase, max_fixes))
        if found:
            raise WorkflowDeclarationError(found)
        workflow = Workflow("task", tuple(phases))
        try:
            self.check(workflow)
        except WorkflowError as error:
            raise WorkflowDeclarationError([DeclarationProblem("", str(error))]) from error
        return workflow, plan

    def _plan(self, max_fixes: int | None, flow: Flow) -> FlowPlan:
        """The plan `compose_flow` gives for `flow` over the bundled `task` tables, with the check tables when
        `max_fixes` is given; a `WorkflowDeclarationError` with its problems when it gives none."""
        plan, problems = compose_flow(TASK["phases"], CHECK_PHASES if max_fixes is not None else (), flow)
        if plan is None:
            raise WorkflowDeclarationError(problems)
        return plan


def _capped(phase: Step | AgentPhase, max_fixes: int) -> Step | AgentPhase:
    """`phase` going back to `fix` at most `max_fixes - 1` times on a failure, or not at all for a `max_fixes` of 1."""
    return replace(phase, on_fail=Goto("fix", max_fixes - 1) if max_fixes > 1 else None)
```

(`replace` keeps its import; `Flow` is used in `_plan`'s signature.)

- [ ] **Step 6: Run the tests to see them pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; timeout 300 uv run pytest -q tests/modules/workflow/application/services/`
Expected: all PASS (the new tests and every existing one, including `test_checked_declared.py`'s pinned digests).

- [ ] **Step 7: Run the gates**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all three green. If ruff reports `E501` on a test line, wrap that line (do not add `# noqa`). If mypy-style
type checks run inside `xarch` and complain that `phase.name` / `replace` on the union is untyped, keep the annotation
`Step | AgentPhase` as written — both dataclasses have `name` and `on_fail`.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/workflow/application/services/declared_workflows_service.py tests/modules/workflow/application/services/test_declared_workflows_service.py
git commit -m "workflow: the service builds the run's task from a flow"
```

---

### Task 2: `repair`, `explain` and `describe` take the flow

**Files:**
- Modify: `unlit/modules/workflow/application/services/declared_workflows_service.py` (`describe`, `repair`; new
  `explain` after `task`)
- Test: `tests/modules/workflow/application/services/test_declared_workflows_service.py` (append)

**Interfaces:**
- Consumes (Task 1): `_compose(max_fixes, edits) -> tuple[Workflow, FlowPlan]`, `_plan(max_fixes, flow: Flow) -> FlowPlan`;
  test constants `OWNERS`, `SECURITY_PROMPT`, `phase_of`.
- Produces:
  - `explain(self, max_fixes: int | None, edits: Mapping[str, object] | None) -> tuple[Workflow, FlowPlan]`
  - `repair(self, max_fixes: int, edits: Mapping[str, object] | None = None) -> Workflow`
  - `describe(self, max_fixes: int | None = None, task_edits: Mapping[str, object] | None = None) -> tuple[WorkflowDescription, ...]`
  (card 07.1.8 calls these.)

- [ ] **Step 1: Write the failing tests**

Append to `tests/modules/workflow/application/services/test_declared_workflows_service.py`:

```python


def test_repair_takes_the_runs_fixer():
    service = declared().service
    edits = {"step": {"fix": {"model": "opus"}}}

    repaired = service.repair(2, edits)
    task = service.task(2, edits)

    assert repaired == Workflow("repair", (phase_of(task, "fix"), phase_of(task, "recheck")))
    assert phase_of(repaired, "fix").model == "opus"
    assert phase_of(repaired, "recheck").on_fail == Goto("fix", 1)


@pytest.mark.parametrize("max_fixes, digest", [
    (1, "1bb811e1e8070097bd30978496a4d026c588ffe2ccba0bc3cc097a1f31e9d380"),
    (2, "90202a225c0c83f1e1ab09e7d32b3af707fff7297f04d2b548f2f2146343e2be"),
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
```

- [ ] **Step 2: Run them to see them fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_declared_workflows_service.py`
Expected: the new `repair` tests FAIL with `TypeError: DeclaredWorkflowsService.repair() takes 2 positional arguments
but 3 were given`; the `explain` tests with `AttributeError: 'DeclaredWorkflowsService' object has no attribute
'explain'`; the `describe` tests with `TypeError` (too many positional arguments). Task 1's tests pass.

- [ ] **Step 3: Implement**

In `declared_workflows_service.py`, replace the whole `describe` method with:

```python
    def describe(
        self, max_fixes: int | None = None, task_edits: Mapping[str, object] | None = None
    ) -> tuple[WorkflowDescription, ...]:
        """Each declared workflow with its name, its digest and its agent phase names: with no `max_fixes`, `task` then
        `integrate`; with a `max_fixes` of at least 1, `task(max_fixes)`, `integrate`, then `repair(max_fixes)`. With
        `task_edits`, `task` and `repair` are those of `task(max_fixes, task_edits)` and
        `repair(max_fixes, task_edits)`, and it raises what `task` raises for them. Builds the workflows and nothing
        else."""
        if max_fixes is None:
            workflows: tuple[Workflow, ...] = (self.task(None, task_edits), self.integrate())
        else:
            workflows = (
                self.task(max_fixes, task_edits), self.integrate(), self.repair(max_fixes, task_edits)
            )
        return tuple(WorkflowDescription(each.name, each.digest(), agent_phase_names(each)) for each in workflows)
```

Directly after `task`, add:

```python
    def explain(
        self, max_fixes: int | None, edits: Mapping[str, object] | None
    ) -> tuple[Workflow, FlowPlan]:
        """`task(max_fixes, edits)` and the `FlowPlan` it was composed from: its tables, the built-in steps it leaves
        out and its warnings. With no `edits`, the plan of the empty flow, which leaves nothing out and warns of
        nothing; it then loads no role file. It raises what `task(max_fixes, edits)` raises."""
        if edits is not None:
            return self._compose(max_fixes, edits)
        return self.task(max_fixes), self._plan(max_fixes, Flow(None, None, (), True, {}))
```

Replace the whole `repair` method with:

```python
    def repair(self, max_fixes: int, edits: Mapping[str, object] | None = None) -> Workflow:
        """The `repair` workflow: the checked `task`'s `fix` then `recheck` for a `max_fixes` of at least 1, equal to
        those of `task(max_fixes, edits)`; its caller seeds the context key `check`. With `edits`, it raises what
        `task(max_fixes, edits)` raises. Two calls with equal `max_fixes` and equal `edits` give equal workflows."""
        if edits is not None:
            phases = {phase.name: phase for phase in self.task(max_fixes, edits).phases}
            if "fix" in phases and "recheck" in phases:
                return Workflow("repair", (phases["fix"], phases["recheck"]))
        return Workflow("repair", self._check_phases(max_fixes)[1:])
```

- [ ] **Step 4: Run the tests to see them pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; timeout 300 uv run pytest -q tests/modules/workflow/application/services/`
Expected: all PASS.

- [ ] **Step 5: Run the gates**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all three green (the controller's `describe(cmd.max_fixes)` and `WalkService`'s `task(...)`/`repair(...)`
calls are unchanged and keep passing).

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/application/services/declared_workflows_service.py tests/modules/workflow/application/services/test_declared_workflows_service.py
git commit -m "workflow: repair, explain and describe take the run's flow"
```

---

### Task 3: the digest of a flow

These tests pin `Workflow.digest()` over flows; they need no source change and pass on the code of Tasks 1-2. Each was
checked while writing the plan: the base and the ten changes give eleven distinct digests.

**Files:**
- Create: `tests/modules/workflow/application/services/test_declared_digest.py`

**Interfaces:**
- Consumes (Task 1): `DeclaredWorkflowsService.task(max_fixes, edits)`; `declared()` from
  `tests/modules/workflow/application/services/declared_workflows.py`.
- Produces: nothing other tasks use.

- [ ] **Step 1: Write the tests**

Create `tests/modules/workflow/application/services/test_declared_digest.py`:

```python
"""Integration: the digest of the `task` a flow builds tells every key of a step apart, and only the flow's steps,
not how it is written or named, reach it."""

import copy

import pytest

from tests.modules.workflow.application.services.declared_workflows import declared

BASE = {
    "step": {
        "implement": {"instructions": "Keep each commit small.", "model": "sonnet", "timeout_minutes": 60},
        "security_review": {
            "prompt": {"path": ".unlit/prompts/security_review.md", "text": "Look for secrets."},
            "after": "implement",
            "blocks": True,
            "on_fail": "implement",
            "inputs": ["card", "branch"],
        },
        "lint": {"run": ["ruff check"], "after": "security_review"},
    },
}
SERVICE = declared().service


def changed(step: str, key: str, value: object) -> dict[str, object]:
    """A deep copy of `BASE` with `value` under `key` of the table of `step`; `key` `prompt` sets the prompt's text."""
    edits = copy.deepcopy(BASE)
    table = edits["step"][step]
    if key == "prompt":
        table["prompt"]["text"] = value
    else:
        table[key] = value
    return edits


def digest(edits: object) -> str:
    """The digest of the unchecked `task` that `edits` builds."""
    return SERVICE.task(None, edits).digest()


KEY_CHANGES = {
    "prompt": changed("security_review", "prompt", "Look for leaked keys."),
    "instructions": changed("implement", "instructions", "Keep each commit tiny."),
    "model": changed("implement", "model", "opus"),
    "timeout_minutes": changed("implement", "timeout_minutes", 70),
    "blocks": changed("lint", "blocks", False),
    "on_fail": changed("security_review", "on_fail", "explore"),
    "inputs": changed("security_review", "inputs", ["card", "base_branch"]),
    "run": changed("lint", "run", ["ruff check", "ty check"]),
}
REMOVED = {**copy.deepcopy(BASE), "remove": ["review"]}
UNVERIFIED = {**copy.deepcopy(BASE), "verify": False}


@pytest.mark.parametrize("edits", [pytest.param(edits, id=key) for key, edits in KEY_CHANGES.items()])
def test_each_key_of_a_step_changes_the_digest(edits):
    assert digest(edits) != digest(BASE)


def test_a_removed_step_changes_the_digest():
    assert digest(REMOVED) != digest(BASE)


def test_verify_false_changes_the_digest():
    assert digest(UNVERIFIED) != digest(BASE)


def test_every_change_has_its_own_digest():
    flows = [BASE, *KEY_CHANGES.values(), REMOVED, UNVERIFIED]

    assert len({digest(edits) for edits in flows}) == 11


def test_one_flow_written_two_ways_has_one_digest():
    removed = {"remove": ["spec", "validate_spec", "plan", "validate_plan"]}
    listed = {"steps": ["explore", "implement", "review"]}

    assert digest(removed) == digest(listed)


def test_the_flows_name_is_not_in_the_digest():
    assert len({digest({**BASE, "name": "quick"}), digest({**BASE, "name": "careful"}), digest(BASE)}) == 1
```

- [ ] **Step 2: Run them**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_declared_digest.py -v`
Expected: 13 PASS. (They pin behavior the code of Tasks 1-2 already gives; to see one fail, temporarily change
`Workflow("task", ...)` in `_compose` to `Workflow(str(flow.name or "task"), ...)` and watch
`test_the_flows_name_is_not_in_the_digest` fail, then revert.)

- [ ] **Step 3: Run the gates**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all three green; `git diff --stat main...HEAD -- tests/scenario unlit/bootstrap unlit/modules/workflow/adapters/bundles` is empty.

- [ ] **Step 4: Commit**

```bash
git add tests/modules/workflow/application/services/test_declared_digest.py
git commit -m "test: the digest of a flow's task tells each key of a step apart"
```

---

## Self-review against the spec

- 2.1 no flow / a flow / four stages / equal in, equal out / empty flow pinned / what a flow composes into → Task 1
  (`test_no_flow_and_an_empty_flow_are_the_bundled_task`, `test_the_quick_flow_is_seven_phases`, `test_the_owners_flow`,
  `test_a_command_step_runs_its_own_commands`, `test_a_checked_run_places_the_check_after_the_last_work_step`,
  `test_form_problems_come_alone_then_composition_then_the_whole_workflow`,
  `test_the_check_refusal_keeps_the_workflow_error_as_its_cause`,
  `test_the_same_flow_twice_is_one_workflow_and_the_document_is_untouched`). The `read_phase` stage has no test: no
  document that passes `read_flow` and `compose_flow` was found that `read_phase` refuses, and the spec's test table
  names none.
- 2.2 `explain` → Task 2 (three explain tests plus `test_explain_raises_what_task_raises`).
- 2.3 `repair` → Task 2 (`test_repair_takes_the_runs_fixer`, `test_repair_of_the_empty_flow_is_the_bundled_repair`).
- 2.4 `describe` → Task 2 (`test_describe_with_a_flow_describes_its_task_and_repair`, `test_describe_with_no_flow_is_todays`,
  `test_describe_raises_what_task_raises`).
- 2.5 digests → Task 3.
- Section 3 error table: form, composition, check refusal, non-`WorkflowError` propagation → Task 1; "repair, explain,
  describe raise what task raises" → Task 2.
- Spec review focus 1-5 → Task 1 / Task 2 tests named above, plus this plan's Review Focus pins.
<!-- task-pipeline: validated -->
