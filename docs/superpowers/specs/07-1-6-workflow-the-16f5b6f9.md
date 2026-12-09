# 07.1.6 workflow: the work steps are ordered and the bookkeeping placed

**Card:** `16f5b6f9` (story S1 `0a652892`). Sits after 07.1.5, before 07.1.11 (plan, "Dependencies", lines 673-674).

**Parent spec** (the revised design, called **the spec** below):
`git show 041e8e1b:docs/superpowers/specs/2026-12-08-phase-07-revised-design.md`. **Parent plan**:
`git show 041e8e1b:docs/superpowers/plans/2026-12-08-phase-07-revised.md`, card 07.1.6 (plan lines 231-280).

## 1. Goal

A pure rule, `compose_flow`, that takes the bundled `task` phase tables, the checker's phase tables (or none) and one
`Flow` as `read_flow` gives it, and returns the phase tables of the run's `task` in order: the work steps the flow
names, each own step turned into the engine's grammar, each built-in step's written keys laid over its bundled table,
and every bookkeeping step placed by the spec's table 7.1. Or it returns every problem of the flow's composition. An
empty flow gives the bundled tables as they are. Nothing calls it in this card; card 07.1.7 does.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| The work steps are `steps`, or the seven less `remove`, with each `after` step placed | spec §7.1, line 236 |
| The placement of each bookkeeping step (the table) | spec §7.1, lines 238-247 |
| With no `[workflow]` table: the fourteen (or seventeen) phases of today, in today's order, table for table | spec §7.1, line 249; spec §11, line 378; plan Review Focus 1, lines 59-61 |
| `validate_spec` needs `spec`, `validate_plan` needs `plan`; with `remove` the step is left out with its subject; with `steps` it is refused: `'validate_plan' needs the step 'plan' before it` | spec §7.1, lines 251-253 |
| The shape is judged, not the sense: a flow with no `review` or no `implement` is accepted | spec §7.4, lines 300-303 |
| `worktree` first, `mark_done` last for every flow accepted | plan Review Focus 2, lines 62-64 |
| A table may name the seven, and `fix` only when there is a checker | spec §3.2, line 110 |
| An own agent step's default inputs: `card`, `parent_story`, `branch`, `base_branch`, then `spec_path` and `plan_path` when those steps come before it, then `feedback` | spec §3.2, lines 111-112 |
| `after`: directly after the named step of the flow as `remove` leaves it | spec §3.2, lines 114-115 |
| An own step's `blocks` defaults to `true`; its `timeout_minutes` defaults to 30; `max_loops` 1 to 5, default 1 | spec §3.2 table, lines 98-108 |
| An own step answers `{ok, feedback}`; `step_ok` stops a blocking step; a non-blocking one never stops the card | spec §4, lines 140-158 |
| `timeout_minutes` is the step's launcher limit; order: per-phase flag or profile key, then the step's `timeout_minutes`, then the run's default | spec §5 point 10, lines 195-197 |
| `LeftOut(step, needs)`, `FlowPlan(tables, left_out, warnings)` in `domain/declaration.py`; `flow_rules.py` and `compose_flow.py` in `application/logic/` | spec §9, lines 328 and 335 |
| `compose_flow` is unit-tested in `tests/modules/workflow/application/logic/` | spec §13, line 419 |
| Signature, steps 1-5, exact messages, the test names | plan card 07.1.6, lines 235-277 |
| No declaration, no difference; no file under `workflow/adapters/bundles/` changes; nothing in `bootstrap/`; nothing under `tests/scenario/`; no `#` comments; docstrings state the contract; the three gates | spec §11, lines 373-386; plan Global Constraints, lines 40-55; `CLAUDE.md` |

**Where the code and the card differ.** Nothing the card names is missing: `WORK_STEPS`, `BUILT_IN_STEPS`,
`BOOKKEEPING`, `Flow`, `DeclarationProblem` (`domain/declaration.py`), `TASK` and `CHECK_PHASES`
(`application/logic/bundled_workflows.py`), the step `run_commands` with its text argument `step_commands`, the result
`step` and the gate `step_ok` (07.1.9, 07.1.10) are landed. Three facts of the code shape this card (section 3.6):

- `Workflow.validate` (`domain/phases.py`, the `Step` branch) raises on a `Step` with both `best_effort` and
  `on_fail`, so a non-blocking command step cannot carry an `on_fail`;
- `read_flow` keeps `on_fail` as a string and `max_loops` as a separate key, and does not refuse a `max_loops` with no
  `on_fail`; the engine's grammar has one key, `on_fail: {phase, max_loops?}`;
- `read_phase` refuses an unknown key, so `_written` is a key 07.1.11 must remove before any table is read (as the card
  says).

## 3. Observable behavior

### 3.1 The records and the rule constant

`unlit/modules/workflow/domain/declaration.py` gains two frozen dataclasses (module docstring gains "a flow's plan"):

| Name | Shape | Contract |
|---|---|---|
| `LeftOut` | `(step: str, needs: str)` | a built-in step the flow does not run because the step it `needs` was removed |
| `FlowPlan` | `(tables: tuple[Mapping[str, object], ...], left_out: tuple[LeftOut, ...], warnings: tuple[str, ...])` | the phase tables of the composed `task` in order; the steps left out, in `WORK_STEPS` order; the warnings, in a fixed order |

`unlit/modules/workflow/application/logic/flow_rules.py` (new) holds
`STEP_NEEDS: Mapping[str, str] = {"validate_spec": "spec", "validate_plan": "plan"}` with a one-line docstring
("the built-in steps that need another step before them, and that step"). Card 07.1.11 adds to this file.

### 3.2 `compose_flow` (`unlit/modules/workflow/application/logic/compose_flow.py`, new)

```python
def compose_flow(
    bundled: Sequence[Mapping[str, object]],
    checks: Sequence[Mapping[str, object]],
    flow: Flow,
) -> tuple[FlowPlan | None, tuple[DeclarationProblem, ...]]
```

- `bundled` is `TASK["phases"]`; `checks` is `CHECK_PHASES`, or `()` for a run with no checker.
- The plan is `None` exactly when the problem tuple is not empty. It never raises for any `Flow` that `read_flow`
  returns. It reads no file, clock or environment.
- It never changes an argument: every returned table is a new dict that shares no mutable object (list, dict) with
  `bundled`, `checks` or `flow.tables`; changing a returned table changes neither `TASK` nor `CHECK_PHASES`.
- It judges only what section 3.5 lists. What `read_flow` judges (form, bookkeeping names, a name written twice,
  `after` beside `steps`, an own step with no `after` in a flow with no `steps`) is not judged again, and the inputs
  of a step are not judged (card 07.1.11).

### 3.3 The work steps

1. **With `steps`:** the work steps are `flow.steps` in their order. A name is built-in when it is in `WORK_STEPS`,
   own when it is a key of `flow.tables` not in `BUILT_IN_STEPS`.
2. **With no `steps`:** the work steps are `WORK_STEPS` less `flow.remove`, in `WORK_STEPS` order; then each step of
   `STEP_NEEDS` whose subject is not among them is dropped and recorded as `LeftOut(step, needs)`
   (`remove = ["plan"]` gives `left_out == (LeftOut("validate_plan", "plan"),)`).
3. **`after`.** Then each own step with `after`, in the order of `flow.tables`, is placed into the work steps:
   directly after its anchor, and after any own step placed there earlier on the same anchor, so steps sharing an
   anchor keep the document's order. The anchor must be a work step at that moment: a built-in work step still in
   the flow, or an own step already placed. An own step whose anchor is not is not placed.

`fix` is never a work step: it comes with the checker (section 3.4).

### 3.4 The bookkeeping

Placed around the final work steps, each as its bundled table (a new dict equal to it), by the spec's table 7.1.
"Document steps" are `spec`, `validate_spec`, `plan`, `validate_plan`.

| Step | Present | Position |
|---|---|---|
| `worktree` | always | first |
| `mark_in_progress` | always | directly after `explore`; with no `explore`, directly after `worktree` |
| `plan_check` | only with `validate_plan` | directly before the first of `spec`, `validate_spec`, `plan` |
| `mark_validated` | only with `validate_plan` | directly after `validate_plan` |
| `docs_commit` | only with `spec` or `plan` | directly before `implement` when `implement` comes after the last document step; else directly after the last document step, or after `mark_validated` when that follows it |
| `check`, `fix`, `recheck` | only when `checks` is not empty | after the last work step, in that order |
| `verify` | unless `flow.verify` is false | after them |
| `mark_done` | always | last |

- A bookkeeping step placed "directly after" a work step stays directly after it: an own step anchored on `explore`
  comes after `mark_in_progress`, one anchored on `validate_plan` after `mark_validated`.
- `check`'s `skip_to` is `verify`, or `mark_done` when `verify` is left out; every other key of `check` is bundled.
  `plan_check`'s `skip_to` stays `docs_commit` (always present with it).
- `verify` keeps its `"fixed": True`, as `worktree` does.
- `warnings` is `("no verification: this flow has no verify step, so no suite runs on a subtask",)` when
  `flow.verify` is false, else `()`.

### 3.5 The problems

Each is a `DeclarationProblem(key, message)`, exact. Every `<…>` in a key or a message is replaced by its value; in the
first row's `[step.<name>]`, `<name>` is the unknown name itself (`has no [step.lint] table`).

| Key | Message | When |
|---|---|---|
| `steps[<n>]` | `names no built-in step and has no [step.<name>] table; the built-in steps are: explore, spec, validate_spec, plan, validate_plan, implement, review` | a name of `steps` is neither in `WORK_STEPS` nor a key of `flow.tables` outside `BUILT_IN_STEPS` (`fix` in `steps` is this problem) |
| `steps[<n>]` | `'<step>' needs the step '<need>' before it` | a name of `STEP_NEEDS` whose subject is not listed before it |
| `step.<name>` | `is not a step of this flow` | a key of `flow.tables` that names no work step of the flow: a built-in step removed, left out or not listed; an own step not listed; `fix` when `checks` is empty |
| `step.<name>.after` | `names no step of this flow; the steps are: <names>` | the anchor is not a work step at that moment; `<names>` are the work steps at that moment, in order, joined by `", "` |
| `step.<name>.on_fail` | `must name a step that comes before '<name>'` | a written `on_fail` that is not a work step before `<name>` in the final order (for `fix`, any work step counts as before it) |
| `step.<name>.max_loops` | `needs on_fail: say which step a failure goes back to` | `max_loops` written on a table that has no `on_fail`, neither written nor bundled (new, section 3.6) |
| `step.<name>.on_fail` | `does nothing on a step with blocks = false` | an own step with `blocks = false` and a written `on_fail` (new, section 3.6) |

Order: the `steps[<n>]` problems in index order (for one index, at most one); then, for each table in the order of
`flow.tables`: its `step.<name>` problem, or else its `.after`, `.on_fail`, `.max_loops` problems in that order. A
table that has `step.<name>` or an unplaced `after` gets no other problem. A table gets at most one `.on_fail` problem:
an own step with `blocks = false` and a written `on_fail` gets only `does nothing on a step with blocks = false`,
wherever the `on_fail` points. None is reported twice.

### 3.6 The tables

**Own agent step** (an own table with `prompt`) becomes:

```python
{"name": n, "role": n, "prompt": <a copy of the written {path, text} table>, "inputs": <inputs>, "result": "step",
 "blocks": <blocks, default True>, "timeout_minutes": <timeout_minutes, default 30>,
 "retry": {"max_attempts": 2, "on": ["schema_invalid"]}}
```

plus `"gates": ["step_ok"]` when it blocks; `"model"` when written; `"on_fail": {"phase": <on_fail>}` when written,
with `"max_loops"` inside it when written; `"limit_minutes": <timeout_minutes>` only when `timeout_minutes` is
written. `inputs` is the written list (a new list), or the default of spec §3.2: `card`, `parent_story`, `branch`,
`base_branch`, then `spec_path` when `spec` is a work step before it, `plan_path` when `plan` is, then `feedback`.

*Choice:* `limit_minutes` is not written from the default 30, because by spec §5 point 10 a step's limit overrides the
run's `--harness-timeout`; a limit nobody wrote must leave the run's default in force.

**Own command step** (an own table with `run`) becomes
`{"name": n, "step": "run_commands", "args": {"step_commands": <run, a new list>}}`, plus `"gates": ["step_ok"]` and
the `on_fail` as above when it blocks, `"best_effort": True` when it does not.

*Choice:* an `on_fail` on a step with `blocks = false` is refused (section 3.5), not dropped: on a command step it
would make `Workflow.validate` raise (`best_effort` and `on_fail` do not go together), and on an agent step it can
never fire. A `max_loops` with no `on_fail` anywhere is refused for the same reason: the grammar has nowhere to put it.

**Built-in step with a table** (one of the seven in the flow, or `fix` with a checker): a new dict of its bundled
table with each written key laid over it:

| Written | Becomes |
|---|---|
| `prompt`, `instructions`, `model`, `inputs` | the same key, the written value (a list or the `prompt` table copied) |
| `timeout_minutes` | `timeout_minutes` and `limit_minutes`, both the written value |
| `on_fail` | `on_fail: {"phase": <on_fail>}`, with `max_loops` when written, replacing the bundled one |
| `max_loops` alone | the bundled `on_fail` with its `max_loops` set; only `validate_spec` and `validate_plan` have one, any other step is refused (section 3.5) |

and the private key `"_written"`: a tuple of the flow table's keys as written, in the document's order (for card
07.1.11, which removes it). A built-in step with no table in the flow has no `_written` and equals its bundled table.

## 4. Error paths

- Every refusal is a returned problem, never an exception; the plan is then `None` (section 3.5).
- A table of a step not in the flow is a problem, never silently ignored.
- An `after` or `on_fail` that names a bookkeeping step never reaches `compose_flow` (refused by `read_flow`).

## 5. Tests

All in **unit** tier, `tests/modules/workflow/application/logic/test_compose_flow.py` (confirmed by
`uv run xarch where`): `compose_flow` is a pure rule in `application/logic/`, proven by calling it with no port and
no fake. They run over the real `TASK["phases"]` and `CHECK_PHASES`; flows are built as `Flow(...)` directly. Names
are compared as `[t["name"] for t in plan.tables]`, exact. Written first; each refusal's test fails before its code.

| Test | What it proves |
|---|---|
| `test_an_empty_flow_is_the_bundled_tables` | parametrized with and without `checks`: `Flow(None, None, (), True, {})` gives `TASK["phases"]` table for table (with `check`, `fix`, `recheck` between `review` and `verify` when `checks` is given), `left_out == ()`, `warnings == ()`, no table has `_written`; `TASK` and `CHECK_PHASES` equal a deep copy taken before; changing a nested list of a returned table leaves `TASK` unchanged (review focus 1) |
| `test_every_flow_starts_with_worktree_and_ends_with_mark_done` | for every subset of `WORK_STEPS` as `remove` (128), with and without `checks`: a plan, `worktree` first, `mark_done` last, every name once (review focus 2) |
| `test_placement` | an `id` per row, each the exact list of names: `no explore`; `no validate_plan`; `no plan` (`validate_plan` left out, `docs_commit` directly before `implement`); `neither spec nor plan` (no `docs_commit`, `plan_check`, `mark_validated`); `no implement` (`docs_commit` after `mark_validated`, then `review`); `an own step between plan and implement` (`after = "validate_plan"`: `…validate_plan, mark_validated, <own>, docs_commit, implement…`); `a checker`; `verify = false`; `steps = [implement, review]` |
| `test_a_removed_subject_takes_its_validator_with_it` | `remove = ["spec"]` gives `LeftOut("validate_spec", "spec")`, `remove = ["spec", "plan"]` both, in `WORK_STEPS` order |
| `test_a_listed_validator_needs_its_subject_before_it` | `steps = ["validate_plan", "plan"]` and `["implement", "validate_spec"]`: the exact `steps[<n>]` problem; `["plan", "validate_plan"]` accepted |
| `test_after_places_a_step_and_a_second_one_after_the_first` | `a` after `implement`, then `b` after `a`: `…implement, a, b, review…`; `a` and `b` both after `implement`: `…implement, a, b, review…` (document order); an own step after `explore` comes after `mark_in_progress` |
| `test_an_own_agent_step_becomes_a_phase_table` | blocking with nothing optional written (default inputs with and without `spec`/`plan` before it, `timeout_minutes` 30, no `limit_minutes`, no `model`); advisory (`blocks` false, no `gates`); with `model`, `inputs`, `on_fail` + `max_loops`, `timeout_minutes` (then `limit_minutes` too): each table exact |
| `test_a_command_step_becomes_a_step_table` | blocking with `on_fail`; advisory (`best_effort: True`, no `gates`, no `on_fail`): each exact |
| `test_a_built_in_table_is_laid_over_its_bundled_one` | `implement` with `model` and `timeout_minutes`: the bundled table plus `model`, both minutes, `_written`; `validate_plan` with `max_loops = 3` only: `on_fail == {"phase": "plan", "max_loops": 3}`; `fix` with `instructions` and a checker |
| `test_check_skips_to_mark_done_without_verify` | a checker and `verify = false`: `check`'s `skip_to` is `mark_done`, the warning is there |
| `test_compose_flow_refuses` | an `id` per message of section 3.5, each the exact `(key, message)` tuple and a `None` plan: unknown name in `steps`; `fix` in `steps`; validator before its subject; a table of a removed step, of a left-out validator, of an unlisted own step, of `fix` with no checker; an `after` on a removed step and on a later-written own step; an `on_fail` naming a later step and the step itself; `max_loops` alone on `implement`; `on_fail` on an advisory step; two problems in the order of section 3.5 |
| `test_compose_flow_changes_no_argument` | a flow with built-in and own tables: `flow.tables`, `TASK`, `CHECK_PHASES` equal deep copies taken before |

If `uv run xarch check --strict` asks for the mirror of `flow_rules.py`, `tests/modules/workflow/application/logic/
test_flow_rules.py` (unit) gets `test_every_need_is_a_work_step` (each key and value of `STEP_NEEDS` is in
`WORK_STEPS`, the subject before its step). No existing test changes.

## 6. Out of scope

- The inputs, gates and notes of a built-in step, `docs_commit`'s step word, the `feedback` input for an `on_fail`
  target, `verification` carried by `worktree`, judging written `inputs`, removing `_written` (card 07.1.11).
- Engine notes, a step's role file, `model`'s default for an own step, the launcher limit's resolution (card 07.1.12).
- Calling `compose_flow`, building a `Workflow` from its tables, `recheck`'s `max_loops` from `max_fixes`, the digest
  (card 07.1.7); `ExplainTask`, the walk (07.1.8); the profile and runs cards; `unlit workflow show` (07.3.7).
- Everything of spec §14 and §16.

## 7. Open point to report, not to build

`plan_check` skips to `docs_commit` on an already validated plan. An own step placed between `validate_plan` and
`docs_commit` (or between `spec` and `docs_commit`) is skipped with it on such a run. The spec is silent; this card
keeps the bundled `skip_to` and the implementer says so in the report.
