# 07.1.7 workflow: the service builds the run's task from a flow

Card `ad29c7ea-b5ce-4d92-82e2-e42e38353a1b`, subtask of story S1 (`0a652892`). Plan: card 07.1.7 (plan
`docs/superpowers/plans/2026-12-08-phase-07-revised.md`, lines 381-406, on `docs/repository-roles-spec`, commit
`2820681f`). Parent design: `docs/superpowers/specs/2026-12-08-phase-07-revised-design.md` (**the parent spec**, same
branch), sections 7 (lines 230-303) and 9 (lines 318-356).

## 1. What it delivers

`DeclaredWorkflowsService` turns one flow's document (the `edits` a run carries, section 3 of the parent spec) into the
run's `task` workflow, its `repair` workflow, and their description, and explains the flow it built. Every piece it
composes exists (`read_flow`, `compose_flow`, `read_phase`, the bundled tables, the registry, `check`); this card only
wires them in the service. With no flow, nothing changes.

The only source file that changes is `unlit/modules/workflow/application/services/declared_workflows_service.py`.

## 2. Observable behavior

### 2.1 `task(max_fixes: int | None = None, edits: Mapping[str, object] | None = None) -> Workflow`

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

### 2.2 `explain(max_fixes: int | None, edits: Mapping[str, object] | None) -> tuple[Workflow, FlowPlan]`

- The workflow `task(max_fixes, edits)` returns, and the `FlowPlan` `compose_flow` gave for it (its `tables`,
  `left_out`, `warnings`). It raises exactly what `task(max_fixes, edits)` raises.
- With `edits=None`: the workflow is `task(max_fixes)` and the plan is that of the empty flow
  `Flow(None, None, (), True, {})`: the bundled tables (with the check tables before `verify` when `max_fixes` is
  set), `left_out == ()`, `warnings == ()`.
- `remove` that takes `spec` and `plan` but not `validate_spec`/`validate_plan` shows each left-out step in
  `left_out`; `verify = false` shows the no-verification warning. These are `compose_flow`'s values, passed through.

### 2.3 `repair(max_fixes: int, edits: Mapping[str, object] | None = None) -> Workflow`

- `edits=None`: today's `repair(max_fixes)`, unchanged.
- With `edits`: the service builds `task(max_fixes, edits)` (raising what it raises); when that workflow holds both
  `fix` and `recheck`, the answer is `Workflow("repair", (fix, recheck))`, those two very phases (so a `fix` table's
  `model`, `instructions`, `prompt` or `timeout_minutes` reaches `repair`, and `recheck`'s `on_fail` is the cap's);
  otherwise today's `repair(max_fixes)`.
- `repair(m, {})` equals `repair(m)` for `m` in `1, 2` (digests `repair(1)` `1bb811e1…e9d380`, `repair(2)`
  `90202a22…43e2be`, as `test_checked_declared.py` pins them).

### 2.4 `describe(max_fixes: int | None = None, task_edits: Mapping[str, object] | None = None)`

- `task_edits=None`: today's output, byte for byte.
- With `task_edits`: the same shape (`task`, `integrate`, then `repair` when `max_fixes` is set), with `task` being
  `task(max_fixes, task_edits)` and `repair` being `repair(max_fixes, task_edits)`; `integrate` is unchanged. Each
  `WorkflowDescription` carries that workflow's name, digest and agent phase names (an own agent step's name among
  them). It raises the `WorkflowDeclarationError` `task` raises.

### 2.5 The digest of a flow

`Workflow.digest()` is unchanged (it hashes the workflow's name and every phase, the six repository fields of an
agent phase included). So, for the built `task`:

- each of these, changed one at a time from a base flow, gives a different digest from the base and from each other:
  an own agent step's `prompt` text, a built-in step's `instructions`, a step's `model`, `timeout_minutes`, an own
  step's `blocks`, `on_fail`, `inputs`, an own command step's `run`; a step removed; `verify = false`;
- one flow written two ways has one digest: `remove = ["spec", "validate_spec", "plan", "validate_plan"]` and
  `steps = ["explore", "implement", "review"]`;
- the flow's `name` is not in the digest: the same flow with `name = "quick"`, with another name, and with none, has
  one digest.

## 3. Error paths

| Input | Raised | Problems |
|---|---|---|
| `edits` not a table, or with a form problem (`steps` beside `remove`, a bookkeeping name, a key not of a flow) | `WorkflowDeclarationError` | `read_flow`'s, alone, even when composition would also fail |
| a flow that reads but does not compose (`steps` naming `validate_plan` without `plan`; an `on_fail` naming no earlier step; a `fix` table with no `max_fixes`) | `WorkflowDeclarationError` | `compose_flow`'s, alone |
| a composed table `read_phase` refuses | `WorkflowDeclarationError` | every table's, keys `step.<name>.<path>` |
| a workflow `check` refuses (a built-in role whose bundle does not load) | `WorkflowDeclarationError` | one: `DeclarationProblem("", str(WorkflowError))` |
| `check` raising anything but `WorkflowError` | that exception, unchanged | none |

`repair`, `explain` and `describe` with edits raise exactly what `task` raises for the same `max_fixes` and edits.

## 4. Tests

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

## 5. For the planner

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

## 6. Out of scope

- The contract (`DescribeWorkflows.task_edits`, `TaskEditsRefused`, `ExplainTask`), the controller and `WalkService`:
  card 07.1.8.
- `profile` (reading the flows and their prompt files): cards 07.2.4, 07.2.5. `runs` and the command line: story 3.
- `integrate` and `repair` as flows; everything of the parent spec's sections 14 and 16 (lines 430-465).
- Any change to `read_flow`, `compose_flow`, `read_phase`, the registry, `check`, or `Workflow.digest`.
