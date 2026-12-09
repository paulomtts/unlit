# The spec (prepended)

> Verbatim copy of `docs/superpowers/specs/07-1-6-workflow-the-16f5b6f9.md`; the plan follows the line below.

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

---

# 07.1.6 workflow: the work steps are ordered and the bookkeeping placed — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A pure rule, `compose_flow`, that turns the bundled `task` phase tables, the check phases (or none) and one
`Flow` into the phase tables of the run's `task` in order (`FlowPlan`), or into every problem of the flow's composition.

**Architecture:** Three new pieces, nothing wired: two frozen records (`LeftOut`, `FlowPlan`) in
`domain/declaration.py`; the constant `STEP_NEEDS` in a new rule file `application/logic/flow_rules.py`; the pure
function `compose_flow` in a new rule file `application/logic/compose_flow.py`. `compose_flow` (1) orders the work
steps, (2) places each own step's `after`, (3) judges each step table, (4) places the bookkeeping steps around the work
steps and (5) turns each step into a phase table: an own step into the engine's grammar, a built-in step as a fresh copy
of its bundled table with the flow's written keys laid over it. Nothing calls it in this card (card 07.1.7 does).

**Tech Stack:** Python 3.13, pytest, ruff, `xarch` (architecture checker). Standard library only (`copy`).

**Spec:** `docs/superpowers/specs/07-1-6-workflow-the-16f5b6f9.md` (prepended above). Its parent design is
`git show 041e8e1b:docs/superpowers/specs/2026-12-08-phase-07-revised-design.md`, section 7.

## Global Constraints

- Gates, all three green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay.
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- `tests/scenario/` is frozen; never edit it. `/home/mtts/Code/agent-manager-pin` is read, never edited.
- Never loosen the profile (`architecture/unlit/unlit.yaml`), a guard, a gate or an existing test. No existing test changes.
- No declaration, no difference: no file under `unlit/modules/workflow/adapters/bundles/` changes; nothing in
  `bootstrap/`; `TASK`, `INTEGRATE` and `CHECK_PHASES` in `bundled_workflows.py` do not change.
- `compose_flow` reads no file, clock or environment, never raises for a `Flow` that `read_flow` returns, and never
  changes an argument.
- Line length is 140 (`ruff.toml`). Imports absolute and sorted (`ruff check --fix` sorts them).
- Never run `unlit run` or `unlit resume` against the real board. Stop a stuck test with `timeout`, never `pkill`.

## Review Focus

1. **A validator removed together with its subject** (`remove = ["plan", "validate_plan"]`): nothing is "left out",
   because the user removed both; `left_out == ()`. Pinned in Task 2, `test_a_removed_subject_takes_its_validator_with_it`,
   row `a validator removed with its subject is not left out`.
2. **A `steps` flow of own steps only** (`steps = ["lint"]`): no `docs_commit`, `plan_check` or `mark_validated`,
   `mark_in_progress` right after `worktree`. Pinned in Task 2, `test_placement`, row `only an own step`.
3. **A document step listed after `implement`** (`steps = ["implement", "spec", "review"]`): `docs_commit` goes
   directly after `spec`, not before `implement`. Pinned in Task 2, `test_placement`, row `a spec after implement`.
4. **`fix` with an `on_fail`**: any work step counts as before `fix`, so `on_fail = "review"` is accepted; and a
   `max_loops` alone on `fix` is refused (its bundled table has no `on_fail`). Pinned in Task 3,
   `test_a_built_in_table_is_laid_over_its_bundled_one`, row `fix may send a failure to any work step`, and Task 4,
   `test_compose_flow_refuses`, row `max_loops alone on fix`.
5. **A returned table shares nothing with the flow's own tables** (an own step's `prompt` table, its `inputs`, a command
   step's `run` list, a built-in step's written `inputs`), so 07.1.11 may edit the tables in place. Pinned in Task 3,
   `test_compose_flow_changes_no_argument`.

---

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/workflow/application/logic/flow_rules.py` | create | `STEP_NEEDS`: which built-in step needs which step before it |
| `tests/modules/workflow/application/logic/test_flow_rules.py` | create | unit test of `STEP_NEEDS` (the mirror `xarch` expects) |
| `unlit/modules/workflow/domain/declaration.py` | modify (module docstring, append two records) | `LeftOut`, `FlowPlan` |
| `unlit/modules/workflow/application/logic/compose_flow.py` | create | `compose_flow` and its private helpers |
| `tests/modules/workflow/application/logic/test_compose_flow.py` | create | unit tests of `compose_flow` over the real `TASK["phases"]` and `CHECK_PHASES` |

Placement confirmed with `uv run xarch where unlit/modules/workflow/application/logic/compose_flow.py`: part
`application/logic/` of module `workflow`, unit tier, test `tests/modules/workflow/application/logic/test_compose_flow.py`.
It may import its own `application/logic/` and `domain/`, `kernel/`; it may never use the clock, `open`, `os.environ`,
`subprocess` and the like.

**Facts of the code you need** (read these files once before Task 2):

- `unlit/modules/workflow/domain/declaration.py`: `WORK_STEPS = ("explore", "spec", "validate_spec", "plan",
  "validate_plan", "implement", "review")`; `BUILT_IN_STEPS` = those seven and `"fix"`; `DeclarationProblem(key,
  message)`; `Flow(name, steps, remove, verify, tables)` where `steps` is a tuple or `None`, `remove` a tuple, `verify`
  a bool and `tables` a dict of step name to a dict of the written keys, in the document's order.
- `unlit/modules/workflow/application/logic/bundled_workflows.py`: `TASK["phases"]` is the list of fourteen phase
  tables `worktree, explore, mark_in_progress, plan_check, spec, validate_spec, plan, validate_plan, mark_validated,
  docs_commit, implement, review, verify, mark_done`; `CHECK_PHASES` is the list `check, fix, recheck`. Today's
  seventeen-phase `task` puts the three between `review` and `verify`
  (`declared_workflows_service.py`, `task()`).
- `unlit/modules/workflow/application/logic/read_flow.py` already refuses: a bookkeeping name anywhere, a name twice,
  `after` in a flow with `steps`, an own step with no `after` in a flow with no `steps`, `run`/`blocks`/`after` on a
  built-in step, `instructions` on an own step. `compose_flow` does not judge those again. An own step with `run` is a
  command step; with `prompt` an agent step.

---

### Task 1: the steps a built-in step needs

**Files:**
- Create: `unlit/modules/workflow/application/logic/flow_rules.py`
- Test: `tests/modules/workflow/application/logic/test_flow_rules.py`

**Interfaces:**
- Consumes: `WORK_STEPS` from `unlit.modules.workflow.domain.declaration`.
- Produces: `STEP_NEEDS: Mapping[str, str]` in `unlit.modules.workflow.application.logic.flow_rules`, equal to
  `{"validate_spec": "spec", "validate_plan": "plan"}`, keys in that order.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/workflow/application/logic/test_flow_rules.py`:

```python
from unlit.modules.workflow.application.logic.flow_rules import STEP_NEEDS
from unlit.modules.workflow.domain.declaration import WORK_STEPS


def test_every_need_is_a_work_step():
    assert STEP_NEEDS == {"validate_spec": "spec", "validate_plan": "plan"}
    assert all(WORK_STEPS.index(need) < WORK_STEPS.index(step) for step, need in STEP_NEEDS.items())
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest tests/modules/workflow/application/logic/test_flow_rules.py -q`
Expected: FAIL, `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.flow_rules'`.

- [ ] **Step 3: Write the rule file**

Create `unlit/modules/workflow/application/logic/flow_rules.py`:

```python
"""The rules a flow's composition is judged by."""

from collections.abc import Mapping

STEP_NEEDS: Mapping[str, str] = {"validate_spec": "spec", "validate_plan": "plan"}
"""The built-in steps that need another step before them, and that step."""
```

- [ ] **Step 4: Run it to see it pass**

Run: `uv run pytest tests/modules/workflow/application/logic/test_flow_rules.py -q`
Expected: `1 passed`.

- [ ] **Step 5: Gates**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: ruff `All checks passed!`; xarch `OK: no violations`.

- [ ] **Step 6: Commit**

```bash
HASH=$(git log -1 --format=%B -- docs/superpowers/plans/07-1-6-workflow-the-16f5b6f9.md | sed -n 's/^Plan-Hash: //p')
git add unlit/modules/workflow/application/logic/flow_rules.py tests/modules/workflow/application/logic/test_flow_rules.py
git commit -m "workflow: the steps a built-in step needs before it" -m "Plan-Hash: $HASH"
```

---

### Task 2: the work steps are ordered and the bookkeeping placed

**Files:**
- Modify: `unlit/modules/workflow/domain/declaration.py` (module docstring, lines 1-3; append two records at the end)
- Create: `unlit/modules/workflow/application/logic/compose_flow.py`
- Test: `tests/modules/workflow/application/logic/test_compose_flow.py`

**Interfaces:**
- Consumes: `STEP_NEEDS` (Task 1); `WORK_STEPS`, `BUILT_IN_STEPS`, `DeclarationProblem`, `Flow` (existing).
- Produces:
  - `LeftOut(step: str, needs: str)` and `FlowPlan(tables: tuple[Mapping[str, object], ...], left_out: tuple[LeftOut,
    ...], warnings: tuple[str, ...])` in `unlit.modules.workflow.domain.declaration`, both `@dataclass(frozen=True)`.
  - `compose_flow(bundled: Sequence[Mapping[str, object]], checks: Sequence[Mapping[str, object]], flow: Flow) ->
    tuple[FlowPlan | None, tuple[DeclarationProblem, ...]]` in
    `unlit.modules.workflow.application.logic.compose_flow`. After this task it always returns a plan and `()`;
    Task 4 adds the problems.
  - Private helpers Tasks 3 and 4 change: `_kept(flow)`, `_place(flow, work)`, `_bookkept(work, checked, verify)`,
    `_docs_commit_at(names, last)`, `_table(name, flow, by_name)`, `_fresh(table)`.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/workflow/application/logic/test_compose_flow.py`:

```python
import copy
from itertools import combinations

import pytest

from unlit.modules.workflow.application.logic.bundled_workflows import CHECK_PHASES, TASK
from unlit.modules.workflow.application.logic.compose_flow import compose_flow
from unlit.modules.workflow.domain.declaration import WORK_STEPS, Flow, LeftOut

PROMPT = {"path": ".unlit/prompts/security.md", "text": "Look for secrets."}
LINT = {"run": ["ruff check"]}
NO_VERIFY = "no verification: this flow has no verify step, so no suite runs on a subtask"
BUNDLED = {table["name"]: table for table in TASK["phases"]}
CHECKED = {table["name"]: table for table in CHECK_PHASES}
SUBSETS = [subset for size in range(len(WORK_STEPS) + 1) for subset in combinations(WORK_STEPS, size)]
NAMES = ["worktree", "explore", "mark_in_progress", "plan_check", "spec", "validate_spec", "plan", "validate_plan",
         "mark_validated", "docs_commit", "implement", "review", "verify", "mark_done"]


def a_flow(*, steps=None, remove=(), verify=True, tables=None):
    return Flow(None, steps, tuple(remove), verify, {} if tables is None else tables)


def composed(flow, checks=()):
    plan, problems = compose_flow(TASK["phases"], checks, flow)
    assert problems == ()
    return plan


def names_of(plan):
    return [table["name"] for table in plan.tables]


def table_of(plan, name):
    return next(table for table in plan.tables if table["name"] == name)


@pytest.mark.parametrize("checks", [pytest.param((), id="no checker"), pytest.param(CHECK_PHASES, id="a checker")])
def test_an_empty_flow_is_the_bundled_tables(checks):
    before = copy.deepcopy((TASK, CHECK_PHASES))
    at = NAMES.index("verify")
    plan = composed(a_flow(), checks)
    assert list(plan.tables) == [*TASK["phases"][:at], *checks, *TASK["phases"][at:]]
    assert (plan.left_out, plan.warnings) == ((), ())
    assert not any("_written" in table for table in plan.tables)
    table_of(plan, "explore")["inputs"].append("extra")
    table_of(plan, "worktree")["args"]["fast_forward"] = False
    assert (TASK, CHECK_PHASES) == before


@pytest.mark.parametrize("checks", [pytest.param((), id="no checker"), pytest.param(CHECK_PHASES, id="a checker")])
@pytest.mark.parametrize("remove", SUBSETS, ids=lambda subset: "remove " + (", ".join(subset) or "nothing"))
def test_every_flow_starts_with_worktree_and_ends_with_mark_done(remove, checks):
    names = names_of(composed(a_flow(remove=remove), checks))
    assert (names[0], names[-1]) == ("worktree", "mark_done")
    assert len(names) == len(set(names))


@pytest.mark.parametrize("checks, flow, names", [
    pytest.param((), a_flow(remove=["explore"]),
                 ["worktree", "mark_in_progress", "plan_check", "spec", "validate_spec", "plan", "validate_plan",
                  "mark_validated", "docs_commit", "implement", "review", "verify", "mark_done"], id="no explore"),
    pytest.param((), a_flow(remove=["validate_plan"]),
                 ["worktree", "explore", "mark_in_progress", "spec", "validate_spec", "plan", "docs_commit", "implement",
                  "review", "verify", "mark_done"], id="no validate_plan"),
    pytest.param((), a_flow(remove=["plan"]),
                 ["worktree", "explore", "mark_in_progress", "spec", "validate_spec", "docs_commit", "implement", "review",
                  "verify", "mark_done"], id="no plan"),
    pytest.param((), a_flow(remove=["spec", "plan"]),
                 ["worktree", "explore", "mark_in_progress", "implement", "review", "verify", "mark_done"],
                 id="neither spec nor plan"),
    pytest.param((), a_flow(remove=["implement"]),
                 ["worktree", "explore", "mark_in_progress", "plan_check", "spec", "validate_spec", "plan", "validate_plan",
                  "mark_validated", "docs_commit", "review", "verify", "mark_done"], id="no implement"),
    pytest.param((), a_flow(tables={"security": {"prompt": PROMPT, "after": "validate_plan"}}),
                 ["worktree", "explore", "mark_in_progress", "plan_check", "spec", "validate_spec", "plan", "validate_plan",
                  "mark_validated", "security", "docs_commit", "implement", "review", "verify", "mark_done"],
                 id="an own step between plan and implement"),
    pytest.param(CHECK_PHASES, a_flow(),
                 ["worktree", "explore", "mark_in_progress", "plan_check", "spec", "validate_spec", "plan", "validate_plan",
                  "mark_validated", "docs_commit", "implement", "review", "check", "fix", "recheck", "verify", "mark_done"],
                 id="a checker"),
    pytest.param((), a_flow(verify=False),
                 ["worktree", "explore", "mark_in_progress", "plan_check", "spec", "validate_spec", "plan", "validate_plan",
                  "mark_validated", "docs_commit", "implement", "review", "mark_done"], id="verify = false"),
    pytest.param((), a_flow(steps=("implement", "review")),
                 ["worktree", "mark_in_progress", "implement", "review", "verify", "mark_done"], id="steps = [implement, review]"),
    pytest.param((), a_flow(steps=("explore", "spec", "implement", "review")),
                 ["worktree", "explore", "mark_in_progress", "spec", "docs_commit", "implement", "review", "verify",
                  "mark_done"], id="a spec and no plan"),
    pytest.param((), a_flow(steps=("implement", "spec", "review")),
                 ["worktree", "mark_in_progress", "implement", "spec", "docs_commit", "review", "verify", "mark_done"],
                 id="a spec after implement"),
    pytest.param((), a_flow(steps=("lint",), tables={"lint": LINT}),
                 ["worktree", "mark_in_progress", "lint", "verify", "mark_done"], id="only an own step"),
])
def test_placement(checks, flow, names):
    assert names_of(composed(flow, checks)) == names


@pytest.mark.parametrize("remove, left_out", [
    pytest.param(["spec"], (LeftOut("validate_spec", "spec"),), id="no spec"),
    pytest.param(["plan"], (LeftOut("validate_plan", "plan"),), id="no plan"),
    pytest.param(["spec", "plan"], (LeftOut("validate_spec", "spec"), LeftOut("validate_plan", "plan")),
                 id="neither spec nor plan"),
    pytest.param(["plan", "validate_plan"], (), id="a validator removed with its subject is not left out"),
])
def test_a_removed_subject_takes_its_validator_with_it(remove, left_out):
    plan = composed(a_flow(remove=remove))
    assert plan.left_out == left_out
    assert set(names_of(plan)).isdisjoint({*remove, *(entry.step for entry in left_out)})


@pytest.mark.parametrize("tables, names", [
    pytest.param({"a": {"prompt": PROMPT, "after": "implement"}, "b": {"prompt": PROMPT, "after": "a"}},
                 ["implement", "a", "b", "review"], id="a second step after the first"),
    pytest.param({"a": {"prompt": PROMPT, "after": "implement"}, "b": {"prompt": PROMPT, "after": "implement"}},
                 ["implement", "a", "b", "review"], id="two steps on one anchor keep the document's order"),
    pytest.param({"a": {"prompt": PROMPT, "after": "implement"}, "b": {"prompt": PROMPT, "after": "a"},
                  "c": {"prompt": PROMPT, "after": "implement"}},
                 ["implement", "a", "c", "b", "review"], id="a later step on an anchor follows the earlier ones on it"),
    pytest.param({"a": {"prompt": PROMPT, "after": "explore"}}, ["explore", "mark_in_progress", "a", "plan_check"],
                 id="a step after explore comes after mark_in_progress"),
])
def test_after_places_a_step_and_a_second_one_after_the_first(tables, names):
    found = names_of(composed(a_flow(tables=tables)))
    at = found.index(names[0])
    assert found[at:at + len(names)] == names


def test_check_skips_to_mark_done_without_verify():
    plan = composed(a_flow(verify=False), CHECK_PHASES)
    assert table_of(plan, "check") == {**CHECKED["check"], "skip_to": "mark_done"}
    assert table_of(plan, "plan_check") == BUNDLED["plan_check"]
    assert plan.warnings == (NO_VERIFY,)
```

Notes for the reader of these tests:
- `a later step on an anchor follows the earlier ones on it` pins the spec's rule literally (section 3.3): `c` is
  placed directly after `implement` and after `a`, the own step placed on `implement` earlier; `b` hangs on `a`, not
  on `implement`, so `c` goes before it.
- `test_every_flow_starts_with_worktree_and_ends_with_mark_done` is 256 cases (128 subsets, with and without a checker).

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/modules/workflow/application/logic/test_compose_flow.py -q`
Expected: collection error, `ImportError: cannot import name 'LeftOut'` (or `ModuleNotFoundError` for
`compose_flow`).

- [ ] **Step 3: Add the records**

In `unlit/modules/workflow/domain/declaration.py`, replace the module docstring (lines 1-3) with:

```python
"""The vocabulary a workflow declaration is written in: the registry of named steps, gates, predicates and result
records, one problem found in a declaration, the phase names a declaration may not use, a bundled workflow as read, a
flow as read, and a flow's plan."""
```

and append at the end of the file:

```python


@dataclass(frozen=True)
class LeftOut:
    """A built-in `step` the flow does not run because the step it `needs` was removed."""

    step: str
    needs: str


@dataclass(frozen=True)
class FlowPlan:
    """A flow composed: the phase `tables` of the run's `task` in order, the built-in steps `left_out`, in `WORK_STEPS`
    order, and the flow's `warnings`, in a fixed order."""

    tables: tuple[Mapping[str, object], ...]
    left_out: tuple[LeftOut, ...]
    warnings: tuple[str, ...]
```

(`Mapping` and `dataclass` are already imported in that file.)

- [ ] **Step 4: Write `compose_flow`: the order and the placement**

Create `unlit/modules/workflow/application/logic/compose_flow.py`:

```python
"""Composing one flow into the phase tables of the run's `task`: its work steps in order, and the bookkeeping steps
placed around them."""

import copy
from collections.abc import Mapping, Sequence
from typing import Any

from unlit.modules.workflow.application.logic.flow_rules import STEP_NEEDS
from unlit.modules.workflow.domain.declaration import BUILT_IN_STEPS, WORK_STEPS, DeclarationProblem, Flow, FlowPlan, LeftOut

_DOCUMENT_STEPS = ("spec", "validate_spec", "plan", "validate_plan")
_SUBJECTS = ("spec", "validate_spec", "plan")
_NO_VERIFY = "no verification: this flow has no verify step, so no suite runs on a subtask"


def compose_flow(
    bundled: Sequence[Mapping[str, object]],
    checks: Sequence[Mapping[str, object]],
    flow: Flow,
) -> tuple[FlowPlan | None, tuple[DeclarationProblem, ...]]:
    """The phase tables of the run's `task` for `flow`, the built-in steps it leaves out and its warnings, with `()`.

    `bundled` is the `task` declaration's phase tables, `checks` the check phases' or `()` for a run with no checker.
    It reads no file, clock or environment and changes no argument: every returned table is a new dict that shares no
    list or dict with `bundled` or `checks`.

    The work steps are `flow.steps`, or `WORK_STEPS` less `flow.remove` and less each step of `STEP_NEEDS` whose subject
    is not kept (each a `LeftOut`, in `WORK_STEPS` order); then each own step's `after` is placed directly after its
    anchor and after the own steps placed on that anchor earlier, in the order of `flow.tables`. `worktree` comes first,
    `mark_in_progress` directly after `explore` (else after `worktree`), `plan_check` directly before the first of
    `spec`, `validate_spec`, `plan` and `mark_validated` directly after `validate_plan` when the flow has
    `validate_plan`, `docs_commit` when the flow has `spec` or `plan` (directly before `implement` when that follows the
    last document step, else after that step, or after `mark_validated` when that follows it), the check phases after
    the work steps, `verify` after them unless `flow.verify` is false, and `mark_done` last. Each is its bundled table;
    `check` skips to `mark_done` when there is no `verify`, and the warnings then hold the one about it. An empty flow
    gives `bundled`, with `checks` before `verify`, table for table.
    """
    work, left_out = _kept(flow) if flow.steps is None else (list(flow.steps), ())
    _place(flow, work)
    by_name = {str(table["name"]): table for table in (*bundled, *checks)}
    names = _bookkept(work, [str(table["name"]) for table in checks], flow.verify)
    tables = tuple(_table(name, flow, by_name) for name in names)
    return FlowPlan(tables, left_out, () if flow.verify else (_NO_VERIFY,)), ()


def _kept(flow: Flow) -> tuple[list[str], tuple[LeftOut, ...]]:
    """The work steps of a flow with no `steps` before any `after` is placed, and the steps of `STEP_NEEDS` dropped
    because their subject is not kept, in `WORK_STEPS` order."""
    kept = [name for name in WORK_STEPS if name not in flow.remove]
    left_out = tuple(LeftOut(name, STEP_NEEDS[name]) for name in kept if name in STEP_NEEDS and STEP_NEEDS[name] not in kept)
    dropped = {entry.step for entry in left_out}
    return [name for name in kept if name not in dropped], left_out


def _place(flow: Flow, work: list[str]) -> None:
    """Insert into `work`, for a flow with no `steps`, each own step whose `after` names a step of `work` at its turn, in
    the order of `flow.tables`: directly after that step and after the own steps placed on it earlier."""
    if flow.steps is not None:
        return
    anchors: dict[str, str] = {}
    for name, written in flow.tables.items():
        anchor = written.get("after")
        if name in BUILT_IN_STEPS or not isinstance(anchor, str) or anchor not in work:
            continue
        at = work.index(anchor) + 1
        while at < len(work) and anchors.get(work[at]) == anchor:
            at += 1
        work.insert(at, name)
        anchors[name] = anchor


def _bookkept(work: list[str], checked: list[str], verify: bool) -> list[str]:
    """The names of the composed `task` in order: `work` with each bookkeeping step placed around it, the `checked`
    names after it, then `verify` when `verify` is true, then `mark_done`."""
    names = ["worktree", *work]
    names.insert(names.index("explore") + 1 if "explore" in names else 1, "mark_in_progress")
    if "validate_plan" in names:
        names.insert(min(names.index(name) for name in _SUBJECTS if name in names), "plan_check")
        names.insert(names.index("validate_plan") + 1, "mark_validated")
    documents = [name for name in names if name in _DOCUMENT_STEPS]
    if documents:
        names.insert(_docs_commit_at(names, documents[-1]), "docs_commit")
    names.extend(checked)
    if verify:
        names.append("verify")
    names.append("mark_done")
    return names


def _docs_commit_at(names: list[str], last: str) -> int:
    """Where `docs_commit` goes in `names`: directly before `implement` when it comes after `last`, the last document
    step; else directly after `last`, or after `mark_validated` when that follows it."""
    if "implement" in names and names.index("implement") > names.index(last):
        return names.index("implement")
    at = names.index(last) + 1
    return at + 1 if names[at:at + 1] == ["mark_validated"] else at


def _table(name: str, flow: Flow, by_name: Mapping[str, Mapping[str, object]]) -> dict[str, Any]:
    """The phase table of the step `name`: its bundled table as a new dict, `check` skipping to `mark_done` when the flow
    has no `verify`; an own step's holds its name."""
    if name not in by_name:
        return {"name": name}
    table = _fresh(by_name[name])
    if name == "check" and not flow.verify:
        table["skip_to"] = "mark_done"
    return table


def _fresh(table: Mapping[str, object]) -> dict[str, Any]:
    """A new dict of `table` whose values share no mutable object with it."""
    return {key: copy.deepcopy(value) for key, value in table.items()}
```

Why `if documents:` and not "`spec` or `plan` in the flow": in an accepted flow `validate_spec` needs `spec` and
`validate_plan` needs `plan`, so a document step is present exactly when `spec` or `plan` is.

- [ ] **Step 5: Run the tests to see them pass**

Run: `uv run pytest tests/modules/workflow/application/logic/test_compose_flow.py -q`
Expected: `279 passed`.

- [ ] **Step 6: Gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green; xarch `OK: no violations`. If ruff reports the import line of `compose_flow.py` as unsorted or
too long, run `uv run ruff check --fix` and re-run.

- [ ] **Step 7: Commit**

```bash
HASH=$(git log -1 --format=%B -- docs/superpowers/plans/07-1-6-workflow-the-16f5b6f9.md | sed -n 's/^Plan-Hash: //p')
git add unlit/modules/workflow/domain/declaration.py unlit/modules/workflow/application/logic/compose_flow.py \
        tests/modules/workflow/application/logic/test_compose_flow.py
git commit -m "workflow: a flow's work steps are ordered and the bookkeeping placed" -m "Plan-Hash: $HASH"
```

---

### Task 3: each step becomes a phase table

**Files:**
- Modify: `unlit/modules/workflow/application/logic/compose_flow.py` (constants, `compose_flow`'s body and docstring,
  `_table`; add `_own`, `_default_inputs`, `_on_fail`, `_lay_over`)
- Test: `tests/modules/workflow/application/logic/test_compose_flow.py` (append)

**Interfaces:**
- Consumes: everything of Task 2.
- Produces: `_table(name: str, flow: Flow, work: list[str], by_name: Mapping[str, Mapping[str, object]]) ->
  dict[str, Any]` (new `work` argument); `_own(name, written, work)`, `_default_inputs(name, work)`,
  `_on_fail(written) -> dict[str, Any]`, `_lay_over(table, written) -> None`. Task 4 relies on `_on_fail` and on
  `_lay_over` reading `table["on_fail"]` for a `max_loops` written alone (Task 4 refuses that case for every step
  whose bundled table has no `on_fail`, so the lookup never fails).

- [ ] **Step 1: Write the failing tests**

Append to `tests/modules/workflow/application/logic/test_compose_flow.py`:

```python
SECURITY = {"prompt": PROMPT, "after": "implement"}
EVERY_INPUT = ["card", "parent_story", "branch", "base_branch", "spec_path", "plan_path", "feedback"]
AGENT = {"name": "security", "role": "security", "prompt": PROMPT, "result": "step", "blocks": True, "timeout_minutes": 30,
         "retry": {"max_attempts": 2, "on": ["schema_invalid"]}}


@pytest.mark.parametrize("flow, table", [
    pytest.param(a_flow(tables={"security": SECURITY}), {**AGENT, "inputs": EVERY_INPUT, "gates": ["step_ok"]},
                 id="blocking, after spec and plan"),
    pytest.param(a_flow(remove=["spec", "validate_spec", "plan", "validate_plan"], tables={"security": SECURITY}),
                 {**AGENT, "inputs": ["card", "parent_story", "branch", "base_branch", "feedback"], "gates": ["step_ok"]},
                 id="blocking, with no spec and no plan"),
    pytest.param(a_flow(steps=("explore", "plan", "security", "implement", "spec"), tables={"security": {"prompt": PROMPT}}),
                 {**AGENT, "inputs": ["card", "parent_story", "branch", "base_branch", "plan_path", "feedback"],
                  "gates": ["step_ok"]}, id="blocking, after plan and before spec"),
    pytest.param(a_flow(tables={"security": {**SECURITY, "blocks": False}}), {**AGENT, "blocks": False, "inputs": EVERY_INPUT},
                 id="advisory"),
    pytest.param(a_flow(tables={"security": {**SECURITY, "model": "claude-opus-5-5", "inputs": ["branch", "base_branch"],
                                             "on_fail": "implement", "max_loops": 2, "timeout_minutes": 45}}),
                 {**AGENT, "model": "claude-opus-5-5", "inputs": ["branch", "base_branch"], "gates": ["step_ok"],
                  "on_fail": {"phase": "implement", "max_loops": 2}, "timeout_minutes": 45, "limit_minutes": 45},
                 id="every optional key written"),
])
def test_an_own_agent_step_becomes_a_phase_table(flow, table):
    assert table_of(composed(flow), "security") == table


BUILD = {"name": "build", "step": "run_commands", "args": {"step_commands": ["cargo build --locked"]}}


@pytest.mark.parametrize("written, table", [
    pytest.param({"run": ["cargo build --locked"], "after": "implement", "on_fail": "implement"},
                 {**BUILD, "gates": ["step_ok"], "on_fail": {"phase": "implement"}}, id="blocking, with on_fail"),
    pytest.param({"run": ["cargo build --locked"], "after": "implement", "on_fail": "implement", "max_loops": 3},
                 {**BUILD, "gates": ["step_ok"], "on_fail": {"phase": "implement", "max_loops": 3}},
                 id="blocking, with on_fail and max_loops"),
    pytest.param({"run": ["cargo build --locked"], "after": "implement"}, {**BUILD, "gates": ["step_ok"]}, id="blocking"),
    pytest.param({"run": ["cargo build --locked"], "after": "review", "blocks": False}, {**BUILD, "best_effort": True},
                 id="advisory"),
])
def test_a_command_step_becomes_a_step_table(written, table):
    assert table_of(composed(a_flow(tables={"build": written})), "build") == table


@pytest.mark.parametrize("checks, name, written, table", [
    pytest.param((), "implement", {"model": "claude-opus-5-5", "timeout_minutes": 120},
                 {**BUNDLED["implement"], "model": "claude-opus-5-5", "timeout_minutes": 120, "limit_minutes": 120,
                  "_written": ("model", "timeout_minutes")}, id="implement with model and timeout_minutes"),
    pytest.param((), "validate_plan", {"max_loops": 3},
                 {**BUNDLED["validate_plan"], "on_fail": {"phase": "plan", "max_loops": 3}, "_written": ("max_loops",)},
                 id="max_loops alone on validate_plan"),
    pytest.param((), "review", {"instructions": "Reject any new dependency.", "inputs": ["branch", "base_branch"],
                                "on_fail": "implement", "max_loops": 2},
                 {**BUNDLED["review"], "instructions": "Reject any new dependency.", "inputs": ["branch", "base_branch"],
                  "on_fail": {"phase": "implement", "max_loops": 2}, "_written": ("instructions", "inputs", "on_fail", "max_loops")},
                 id="review with instructions, inputs and on_fail"),
    pytest.param((), "spec", {"prompt": PROMPT}, {**BUNDLED["spec"], "prompt": PROMPT, "_written": ("prompt",)},
                 id="spec with its own prompt"),
    pytest.param(CHECK_PHASES, "fix", {"instructions": "Keep each fix to one file."},
                 {**CHECKED["fix"], "instructions": "Keep each fix to one file.", "_written": ("instructions",)},
                 id="fix with instructions and a checker"),
    pytest.param(CHECK_PHASES, "fix", {"on_fail": "review"},
                 {**CHECKED["fix"], "on_fail": {"phase": "review"}, "_written": ("on_fail",)},
                 id="fix may send a failure to any work step"),
])
def test_a_built_in_table_is_laid_over_its_bundled_one(checks, name, written, table):
    plan = composed(a_flow(tables={name: written}), checks)
    assert table_of(plan, name) == table
    assert [other["name"] for other in plan.tables if "_written" in other] == [name]


def test_compose_flow_changes_no_argument():
    tables = {
        "implement": {"model": "claude-opus-5-5", "inputs": ["plan_path"]},
        "security": {"prompt": {"path": ".unlit/prompts/security.md", "text": "Look for secrets."}, "after": "implement",
                     "inputs": ["branch"]},
        "build": {"run": ["make"], "after": "security"},
    }
    before = copy.deepcopy((TASK, CHECK_PHASES, tables))
    plan = composed(a_flow(tables=tables), CHECK_PHASES)
    table_of(plan, "implement")["inputs"].append("extra")
    table_of(plan, "security")["prompt"]["text"] = "changed"
    table_of(plan, "security")["inputs"].append("extra")
    table_of(plan, "build")["args"]["step_commands"].append("extra")
    table_of(plan, "recheck")["on_fail"]["max_loops"] = 5
    assert (TASK, CHECK_PHASES, tables) == before
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/modules/workflow/application/logic/test_compose_flow.py -q -k "own_agent or command_step or laid_over or changes_no_argument"`
Expected: FAIL. The agent and command tests compare against `{"name": "security"}` / `{"name": "build"}`; the
laid-over test finds no `_written`; `test_compose_flow_changes_no_argument` raises `KeyError: 'prompt'`.

- [ ] **Step 3: Build the tables**

In `unlit/modules/workflow/application/logic/compose_flow.py`:

(a) Replace the module docstring with:

```python
"""Composing one flow into the phase tables of the run's `task`: its work steps in order, each step's table in the
engine's grammar, and the bookkeeping steps placed around them."""
```

(b) Replace the constants block (the three lines from `_DOCUMENT_STEPS` to `_NO_VERIFY`) with:

```python
_DOCUMENT_STEPS = ("spec", "validate_spec", "plan", "validate_plan")
_SUBJECTS = ("spec", "validate_spec", "plan")
_FIRST_INPUTS = ("card", "parent_story", "branch", "base_branch")
_OWN_MINUTES = 30
_OWN_RETRY = {"max_attempts": 2, "on": ["schema_invalid"]}
_STEP_OK = "step_ok"
_NO_VERIFY = "no verification: this flow has no verify step, so no suite runs on a subtask"
```

(c) In `compose_flow`, replace the line
`tables = tuple(_table(name, flow, by_name) for name in names)` with
`tables = tuple(_table(name, flow, work, by_name) for name in names)`, and replace the last paragraph of its
docstring (from "`worktree` comes first" to the end) with:

```text
    `worktree` comes first,
    `mark_in_progress` directly after `explore` (else after `worktree`), `plan_check` directly before the first of
    `spec`, `validate_spec`, `plan` and `mark_validated` directly after `validate_plan` when the flow has
    `validate_plan`, `docs_commit` when the flow has `spec` or `plan` (directly before `implement` when that follows the
    last document step, else after that step, or after `mark_validated` when that follows it), the check phases after
    the work steps, `verify` after them unless `flow.verify` is false, and `mark_done` last. Each is its bundled table;
    `check` skips to `mark_done` when there is no `verify`, and the warnings then hold the one about it.

    An own step's table is in the engine's grammar. An agent step runs the role of its name, answers `step`, reads its
    written `inputs` or `card`, `parent_story`, `branch`, `base_branch`, `spec_path` and `plan_path` when `spec` and
    `plan` come before it, and `feedback`; it has `timeout_minutes` (30 unless written), `limit_minutes` only when
    written, `model` when written, `blocks`, and a retry on a bad answer. A command step runs `run_commands` with its
    `run`, `best_effort` when it does not block. A step that blocks is held by `step_ok` and carries its `on_fail` as
    `{phase, max_loops?}`. A built-in step with a table is its bundled table with each written key laid over it
    (`timeout_minutes` also as `limit_minutes`, `on_fail` as `{phase, max_loops?}`, a `max_loops` alone set in the
    bundled `on_fail`) and `_written`, the written keys in the document's order. An empty flow gives `bundled`, with
    `checks` before `verify`, table for table.
```

and in its second paragraph replace "shares no list or dict with `bundled` or `checks`" with "shares no list or dict
with `bundled`, `checks` or `flow.tables`".

(d) Replace the whole `_table` function with these five functions (keep `_fresh` as it is, after them):

```python
def _table(name: str, flow: Flow, work: list[str], by_name: Mapping[str, Mapping[str, object]]) -> dict[str, Any]:
    """The phase table of the step `name`: an own step's in the engine's grammar; any other its bundled table as a new
    dict, `check` skipping to `mark_done` when the flow has no `verify`, with the flow's table of it laid over it."""
    if name not in by_name:
        return _own(name, flow.tables[name], work)
    table = _fresh(by_name[name])
    if name == "check" and not flow.verify:
        table["skip_to"] = "mark_done"
    if name in flow.tables:
        _lay_over(table, flow.tables[name])
    return table


def _own(name: str, written: Mapping[str, Any], work: list[str]) -> dict[str, Any]:
    """An own step's table in the engine's grammar: a command step runs `run_commands`, an agent step runs the role
    `name` and answers `step`; a step that blocks is held by `step_ok` and carries its `on_fail`, one that does not never
    stops the card."""
    blocks = written.get("blocks", True)
    if "run" in written:
        table: dict[str, Any] = {"name": name, "step": "run_commands", "args": {"step_commands": list(written["run"])}}
        if not blocks:
            table["best_effort"] = True
    else:
        minutes = written.get("timeout_minutes", _OWN_MINUTES)
        inputs = list(written["inputs"]) if "inputs" in written else _default_inputs(name, work)
        table = {"name": name, "role": name, "prompt": dict(written["prompt"]), "inputs": inputs, "result": "step",
                 "blocks": blocks, "timeout_minutes": minutes, "retry": copy.deepcopy(_OWN_RETRY)}
        if "model" in written:
            table["model"] = written["model"]
        if "timeout_minutes" in written:
            table["limit_minutes"] = minutes
    if blocks:
        table["gates"] = [_STEP_OK]
        if "on_fail" in written:
            table["on_fail"] = _on_fail(written)
    return table


def _default_inputs(name: str, work: list[str]) -> list[str]:
    """An own agent step's inputs when it writes none: `card`, `parent_story`, `branch`, `base_branch`, then `spec_path`
    and `plan_path` when `spec` and `plan` come before it in `work`, then `feedback`."""
    before = work[:work.index(name)]
    return [*_FIRST_INPUTS, *(f"{step}_path" for step in ("spec", "plan") if step in before), "feedback"]


def _on_fail(written: Mapping[str, Any]) -> dict[str, Any]:
    """The engine's `on_fail` of a step table that writes one: the step it names as `phase`, and `max_loops` when
    written."""
    target: dict[str, Any] = {"phase": written["on_fail"]}
    if "max_loops" in written:
        target["max_loops"] = written["max_loops"]
    return target


def _lay_over(table: dict[str, Any], written: Mapping[str, Any]) -> None:
    """Lay each key `written` for a built-in step over its bundled `table`: `timeout_minutes` also as `limit_minutes`,
    `on_fail` in the engine's form, a `max_loops` written alone into the bundled `on_fail`, any other key as a copy of
    the written value; then record the written keys, in order, as `_written`."""
    for key, value in written.items():
        if key == "timeout_minutes":
            table["timeout_minutes"] = table["limit_minutes"] = value
        elif key not in ("on_fail", "max_loops"):
            table[key] = copy.deepcopy(value)
    if "on_fail" in written:
        table["on_fail"] = _on_fail(written)
    elif "max_loops" in written:
        table["on_fail"] = {**table["on_fail"], "max_loops": written["max_loops"]}
    table["_written"] = tuple(written)
```

Why `limit_minutes` is only written from a written `timeout_minutes` on an own step: a step's limit overrides the run's
`--harness-timeout` (spec section 3.6, *Choice*); a limit nobody wrote must leave the run's default in force.

- [ ] **Step 4: Run the tests to see them pass**

Run: `uv run pytest tests/modules/workflow/application/logic/test_compose_flow.py -q`
Expected: `295 passed`.

- [ ] **Step 5: Gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green; xarch `OK: no violations`.

- [ ] **Step 6: Commit**

```bash
HASH=$(git log -1 --format=%B -- docs/superpowers/plans/07-1-6-workflow-the-16f5b6f9.md | sed -n 's/^Plan-Hash: //p')
git add unlit/modules/workflow/application/logic/compose_flow.py tests/modules/workflow/application/logic/test_compose_flow.py
git commit -m "workflow: each step of a flow becomes a phase table" -m "Plan-Hash: $HASH"
```

---

### Task 4: the problems of a flow's composition

**Files:**
- Modify: `unlit/modules/workflow/application/logic/compose_flow.py` (constants, `compose_flow`, `_place`; add
  `_listed`, `_table_problems`)
- Test: `tests/modules/workflow/application/logic/test_compose_flow.py` (append)

**Interfaces:**
- Consumes: everything of Tasks 2 and 3.
- Produces: the final `compose_flow`: a `None` plan with every problem, in the order of spec section 3.5, or a plan
  with `()`. `_place(flow, work) -> dict[str, str]` (now returns the `after` message of each own step it could not
  place, by name); `_listed(flow, steps, found)`; `_table_problems(name, written, work, unplaced, checked, by_name)`.

- [ ] **Step 1: Write the failing tests**

Append to `tests/modules/workflow/application/logic/test_compose_flow.py`:

```python
UNKNOWN = ("names no built-in step and has no [step.{name}] table; the built-in steps are: explore, spec, validate_spec, "
           "plan, validate_plan, implement, review")
NOT_IN_FLOW = "is not a step of this flow"
NO_ANCHOR = "names no step of this flow; the steps are: {names}"
NOT_BEFORE = "must name a step that comes before '{name}'"
NO_ON_FAIL = "needs on_fail: say which step a failure goes back to"
ADVISORY_ON_FAIL = "does nothing on a step with blocks = false"
SEVEN = "explore, spec, validate_spec, plan, validate_plan, implement, review"


def pairs(problems):
    return [(problem.key, problem.message) for problem in problems]


@pytest.mark.parametrize("steps, problems", [
    pytest.param(("validate_plan", "plan"), [("steps[0]", "'validate_plan' needs the step 'plan' before it")],
                 id="validate_plan before plan"),
    pytest.param(("implement", "validate_spec"), [("steps[1]", "'validate_spec' needs the step 'spec' before it")],
                 id="validate_spec with no spec"),
    pytest.param(("plan", "validate_plan"), [], id="plan then validate_plan"),
])
def test_a_listed_validator_needs_its_subject_before_it(steps, problems):
    plan, found = compose_flow(TASK["phases"], (), a_flow(steps=steps))
    assert pairs(found) == problems
    assert (plan is None) == bool(problems)


@pytest.mark.parametrize("checks, flow, problems", [
    pytest.param((), a_flow(steps=("implement", "lint")), [("steps[1]", UNKNOWN.format(name="lint"))],
                 id="a name of steps with no table"),
    pytest.param(CHECK_PHASES, a_flow(steps=("implement", "fix")), [("steps[1]", UNKNOWN.format(name="fix"))],
                 id="fix in steps"),
    pytest.param((), a_flow(steps=("validate_plan", "plan")), [("steps[0]", "'validate_plan' needs the step 'plan' before it")],
                 id="a validator before its subject"),
    pytest.param((), a_flow(remove=["review"], tables={"review": {"instructions": "Be strict."}}),
                 [("step.review", NOT_IN_FLOW)], id="a table of a removed step"),
    pytest.param((), a_flow(remove=["plan"], tables={"validate_plan": {"model": "claude-opus-5-5"}}),
                 [("step.validate_plan", NOT_IN_FLOW)], id="a table of a left-out validator"),
    pytest.param((), a_flow(steps=("implement",), tables={"lint": LINT}), [("step.lint", NOT_IN_FLOW)],
                 id="a table of an own step not listed"),
    pytest.param((), a_flow(tables={"fix": {"instructions": "Keep it small."}}), [("step.fix", NOT_IN_FLOW)],
                 id="a table of fix with no checker"),
    pytest.param((), a_flow(remove=["review"], tables={"lint": {**LINT, "after": "review"}}),
                 [("step.lint.after", NO_ANCHOR.format(names="explore, spec, validate_spec, plan, validate_plan, implement"))],
                 id="after on a removed step"),
    pytest.param((), a_flow(tables={"a": {**LINT, "after": "b"}, "b": {**LINT, "after": "implement"}}),
                 [("step.a.after", NO_ANCHOR.format(names=SEVEN))], id="after on an own step written later"),
    pytest.param((), a_flow(tables={"implement": {"on_fail": "review"}}), [("step.implement.on_fail", NOT_BEFORE.format(name="implement"))],
                 id="on_fail naming a later step"),
    pytest.param((), a_flow(tables={"lint": {**LINT, "after": "implement", "on_fail": "lint"}}),
                 [("step.lint.on_fail", NOT_BEFORE.format(name="lint"))], id="on_fail naming the step itself"),
    pytest.param((), a_flow(tables={"implement": {"max_loops": 2}}), [("step.implement.max_loops", NO_ON_FAIL)],
                 id="max_loops alone on implement"),
    pytest.param(CHECK_PHASES, a_flow(tables={"fix": {"max_loops": 2}}), [("step.fix.max_loops", NO_ON_FAIL)],
                 id="max_loops alone on fix"),
    pytest.param((), a_flow(tables={"lint": {**LINT, "after": "implement", "blocks": False, "on_fail": "review"}}),
                 [("step.lint.on_fail", ADVISORY_ON_FAIL)], id="on_fail on an advisory command step"),
    pytest.param((), a_flow(tables={"security": {**SECURITY, "blocks": False, "on_fail": "implement", "max_loops": 2}}),
                 [("step.security.on_fail", ADVISORY_ON_FAIL)], id="on_fail on an advisory agent step"),
    pytest.param((), a_flow(steps=("lint", "implement"), tables={"review": {"model": "claude-opus-5-5"},
                                                                "implement": {"on_fail": "review"}}),
                 [("steps[0]", UNKNOWN.format(name="lint")), ("step.review", NOT_IN_FLOW),
                  ("step.implement.on_fail", NOT_BEFORE.format(name="implement"))], id="problems in their order"),
])
def test_compose_flow_refuses(checks, flow, problems):
    plan, found = compose_flow(TASK["phases"], checks, flow)
    assert (plan, pairs(found)) == (None, problems)
```

What the rows pin beyond their names:
- `after on an own step written later`: `b` is placed (on `implement`) and gets no problem; `a`'s message lists the
  work steps at `a`'s turn, before `b` is placed.
- `on_fail on an advisory command step` points at `review`, a later step: still only the advisory problem.
- `on_fail on an advisory agent step` writes `max_loops` beside the `on_fail`: no `max_loops` problem.
- `problems in their order`: `steps[…]` first, then the tables in the order of `flow.tables`.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/modules/workflow/application/logic/test_compose_flow.py -q -k "refuses or listed_validator"`
Expected: FAIL. Every refusal row fails: most get a plan and `()`; `a name of steps with no table` raises
`KeyError: 'lint'` (a listed name with no table is built as an own step), and `max_loops alone on implement` / `on fix`
raise `KeyError: 'on_fail'` in `_lay_over`. `plan then validate_plan` passes.

- [ ] **Step 3: Write the problems**

In `unlit/modules/workflow/application/logic/compose_flow.py`:

(a) Append to the constants block, after `_NO_VERIFY`:

```python
_UNKNOWN = "names no built-in step and has no [step.{name}] table; the built-in steps are: " + ", ".join(WORK_STEPS)
_NEEDS = "{step!r} needs the step {need!r} before it"
_NOT_IN_FLOW = "is not a step of this flow"
_NO_ANCHOR = "names no step of this flow; the steps are: {names}"
_NOT_BEFORE = "must name a step that comes before {name!r}"
_NO_ON_FAIL = "needs on_fail: say which step a failure goes back to"
_ADVISORY_ON_FAIL = "does nothing on a step with blocks = false"
```

(`{step!r}` of a `str` gives it in single quotes: `'validate_plan'`.)

(b) Replace the whole `compose_flow` function (signature, docstring and body) with:

```python
def compose_flow(
    bundled: Sequence[Mapping[str, object]],
    checks: Sequence[Mapping[str, object]],
    flow: Flow,
) -> tuple[FlowPlan | None, tuple[DeclarationProblem, ...]]:
    """The phase tables of the run's `task` for `flow`, the built-in steps it leaves out and its warnings; or `None`
    with every problem of the flow's composition.

    `bundled` is the `task` declaration's phase tables, `checks` the check phases' or `()` for a run with no checker.
    The plan is `None` exactly when the problem tuple is not empty. It never raises for a `Flow` that `read_flow`
    returns, reads no file, clock or environment and changes no argument: every returned table is a new dict that shares
    no list or dict with `bundled`, `checks` or `flow.tables`.

    The work steps are `flow.steps`, or `WORK_STEPS` less `flow.remove` and less each step of `STEP_NEEDS` whose subject
    is not kept (each a `LeftOut`, in `WORK_STEPS` order); then each own step's `after` is placed directly after its
    anchor and after the own steps placed on that anchor earlier, in the order of `flow.tables`. `worktree` comes first,
    `mark_in_progress` directly after `explore` (else after `worktree`), `plan_check` directly before the first of
    `spec`, `validate_spec`, `plan` and `mark_validated` directly after `validate_plan` when the flow has
    `validate_plan`, `docs_commit` when the flow has `spec` or `plan` (directly before `implement` when that follows the
    last document step, else after that step, or after `mark_validated` when that follows it), the check phases after
    the work steps, `verify` after them unless `flow.verify` is false, and `mark_done` last. Each is its bundled table;
    `check` skips to `mark_done` when there is no `verify`, and the warnings then hold the one about it.

    An own step's table is in the engine's grammar. An agent step runs the role of its name, answers `step`, reads its
    written `inputs` or `card`, `parent_story`, `branch`, `base_branch`, `spec_path` and `plan_path` when `spec` and
    `plan` come before it, and `feedback`; it has `timeout_minutes` (30 unless written), `limit_minutes` only when
    written, `model` when written, `blocks`, and a retry on a bad answer. A command step runs `run_commands` with its
    `run`, `best_effort` when it does not block. A step that blocks is held by `step_ok` and carries its `on_fail` as
    `{phase, max_loops?}`. A built-in step with a table is its bundled table with each written key laid over it
    (`timeout_minutes` also as `limit_minutes`, `on_fail` as `{phase, max_loops?}`, a `max_loops` alone set in the
    bundled `on_fail`) and `_written`, the written keys in the document's order. An empty flow gives `bundled`, with
    `checks` before `verify`, table for table.

    The problems, each a `DeclarationProblem`: first, by index, a name of `steps` that is neither built-in nor an own
    step with a table, or a step of `STEP_NEEDS` listed with no subject before it; then, table by table in the order of
    `flow.tables`, a table of a step not in the flow, or else an `after` whose anchor is no work step at its turn, or
    else an `on_fail` on an own step that does not block, or one naming no work step before the step (any work step for
    `fix`), and a `max_loops` with no `on_fail` written or bundled. None is reported twice.
    """
    found: list[DeclarationProblem] = []
    work, left_out = _kept(flow) if flow.steps is None else _listed(flow, flow.steps, found)
    unplaced = _place(flow, work)
    by_name = {str(table["name"]): table for table in (*bundled, *checks)}
    for name, written in flow.tables.items():
        found.extend(_table_problems(name, written, work, unplaced, bool(checks), by_name))
    if found:
        return None, tuple(found)
    names = _bookkept(work, [str(table["name"]) for table in checks], flow.verify)
    tables = tuple(_table(name, flow, work, by_name) for name in names)
    return FlowPlan(tables, left_out, () if flow.verify else (_NO_VERIFY,)), ()
```

(c) Insert directly after `_kept`:

```python
def _listed(flow: Flow, steps: tuple[str, ...], found: list[DeclarationProblem]) -> tuple[list[str], tuple[LeftOut, ...]]:
    """The work steps of a flow with `steps`: each listed name that is built-in or an own step with a table, in order,
    and no step left out; a name that is neither, and a step of `STEP_NEEDS` whose subject is not listed before it,
    added to `found` by index."""
    work: list[str] = []
    for index, name in enumerate(steps):
        if name not in WORK_STEPS and (name in BUILT_IN_STEPS or name not in flow.tables):
            found.append(DeclarationProblem(f"steps[{index}]", _UNKNOWN.format(name=name)))
            continue
        need = STEP_NEEDS.get(name)
        if need is not None and need not in steps[:index]:
            found.append(DeclarationProblem(f"steps[{index}]", _NEEDS.format(step=name, need=need)))
        work.append(name)
    return work, ()
```

(d) Replace the whole `_place` function with:

```python
def _place(flow: Flow, work: list[str]) -> dict[str, str]:
    """Insert into `work`, for a flow with no `steps`, each own step whose `after` names a step of `work` at its turn, in
    the order of `flow.tables`: directly after that step and after the own steps placed on it earlier. The `after`
    problem of each own step not placed, by its name."""
    unplaced: dict[str, str] = {}
    if flow.steps is not None:
        return unplaced
    anchors: dict[str, str] = {}
    for name, written in flow.tables.items():
        anchor = written.get("after")
        if name in BUILT_IN_STEPS or not isinstance(anchor, str):
            continue
        if anchor not in work:
            unplaced[name] = _NO_ANCHOR.format(names=", ".join(work))
            continue
        at = work.index(anchor) + 1
        while at < len(work) and anchors.get(work[at]) == anchor:
            at += 1
        work.insert(at, name)
        anchors[name] = anchor
    return unplaced
```

(e) Insert directly after `_place`:

```python
def _table_problems(
    name: str,
    written: Mapping[str, Any],
    work: list[str],
    unplaced: Mapping[str, str],
    checked: bool,
    by_name: Mapping[str, Mapping[str, object]],
) -> list[DeclarationProblem]:
    """The problems of the flow's table of the step `name`, given the final `work` steps: its unplaced `after` alone, or
    else its not being a step of the flow alone (`fix` is one when `checked`), or else its `on_fail` problem and then
    its `max_loops` problem."""
    path = f"step.{name}"
    if name in unplaced:
        return [DeclarationProblem(f"{path}.after", unplaced[name])]
    if name not in work and not (name == "fix" and checked):
        return [DeclarationProblem(path, _NOT_IN_FLOW)]
    problems: list[DeclarationProblem] = []
    if "on_fail" in written:
        before = work[:work.index(name)] if name in work else work
        if name not in BUILT_IN_STEPS and written.get("blocks", True) is False:
            problems.append(DeclarationProblem(f"{path}.on_fail", _ADVISORY_ON_FAIL))
        elif written["on_fail"] not in before:
            problems.append(DeclarationProblem(f"{path}.on_fail", _NOT_BEFORE.format(name=name)))
    if "max_loops" in written and "on_fail" not in written and "on_fail" not in by_name.get(name, {}):
        problems.append(DeclarationProblem(f"{path}.max_loops", _NO_ON_FAIL))
    return problems
```

How the spec's rules map onto this code, for the reviewer:
- `fix` in `steps` is unknown because `fix` is in `BUILT_IN_STEPS` but not in `WORK_STEPS`.
- An own step in a flow with `steps` has no `after` (read_flow refuses it), so `_place` returns at once.
- A table whose `after` could not be placed gets only that problem; a table not in the flow gets only `step.<name>`.
- `fix` is never in `work`; with a checker any work step counts as before it.
- A built-in step's `max_loops` is refused unless its bundled table has an `on_fail` (`validate_spec`,
  `validate_plan`); so `_lay_over` reads `table["on_fail"]` only when it exists.

- [ ] **Step 4: Run the tests to see them pass**

Run: `uv run pytest tests/modules/workflow/application/logic/test_compose_flow.py -q`
Expected: `314 passed`.

- [ ] **Step 5: All three gates, and nothing else calls the new code**

Run:

```bash
uv run pytest -q
uv run ruff check
uv run xarch check --strict
grep -rn "compose_flow\|flow_rules\|FlowPlan\|LeftOut" unlit/ tests/ --include=*.py
git status --short
```

Expected: all green; xarch `OK: no violations`. The grep lists only `compose_flow.py`, `flow_rules.py`,
`declaration.py`, `test_compose_flow.py` and `test_flow_rules.py`. `git status` shows no change under
`unlit/modules/workflow/adapters/bundles/`, `bootstrap/`, `tests/scenario/` or `bundled_workflows.py`. A red existing
test is a defect of this card's code: fix the code, never the test. `grep -rn "^\s*#" unlit/modules/workflow/application/logic/compose_flow.py unlit/modules/workflow/application/logic/flow_rules.py tests/modules/workflow/application/logic/test_compose_flow.py tests/modules/workflow/application/logic/test_flow_rules.py` prints nothing.

- [ ] **Step 6: Commit**

```bash
HASH=$(git log -1 --format=%B -- docs/superpowers/plans/07-1-6-workflow-the-16f5b6f9.md | sed -n 's/^Plan-Hash: //p')
git add unlit/modules/workflow/application/logic/compose_flow.py tests/modules/workflow/application/logic/test_compose_flow.py
git commit -m "workflow: the work steps are ordered and the bookkeeping placed" \
  -m "compose_flow judges a flow's composition: an unknown or unsupported name in steps, a table of a step not in the flow, an after with no anchor, an on_fail with no earlier step or on a step that does not block, a max_loops with no on_fail. Nothing calls it yet." \
  -m "Plan-Hash: $HASH"
```

- [ ] **Step 7: Report the open point**

In the card's report (the implement phase's result), say: `plan_check` keeps its bundled `skip_to = "docs_commit"`,
so on a run whose plan is already validated, an own step placed between `validate_plan` (or `spec`) and `docs_commit`
is skipped with the document steps (spec section 7). This card does not change it.

---

## Self-review against the spec

**1. Coverage.**

| Spec | Where |
|---|---|
| §3.1 `LeftOut`, `FlowPlan`, module docstring, `STEP_NEEDS` with docstring | Task 2 Step 3; Task 1 Step 3 |
| §3.2 signature; `None` exactly with problems; pure; no argument changed | Task 4 Step 3(b); `test_an_empty_flow_is_the_bundled_tables`, `test_compose_flow_changes_no_argument` |
| §3.3.1 `steps` as given, built-in vs own | Task 4 `_listed`; `test_placement` (`steps = …` rows) |
| §3.3.2 `remove` and `LeftOut` | Task 2 `_kept`; `test_a_removed_subject_takes_its_validator_with_it` |
| §3.3.3 `after`, shared anchors in document order, anchor at that moment | Task 2/4 `_place`; `test_after_places_a_step_and_a_second_one_after_the_first`; refusal rows `after on …` |
| §3.4 table of bookkeeping placement, "stays directly after" | Task 2 `_bookkept`, `_docs_commit_at`; `test_placement`, the `after explore` row |
| §3.4 `check`'s `skip_to`, `plan_check` unchanged, `fixed` kept, warning | Task 2 `_table`; `test_check_skips_to_mark_done_without_verify`; empty-flow test |
| §3.5 every message, keys, order, one problem per kind | Task 4; `test_compose_flow_refuses`, `test_a_listed_validator_needs_its_subject_before_it` |
| §3.6 own agent table, defaults, `limit_minutes` only when written | Task 3 `_own`, `_default_inputs`; `test_an_own_agent_step_becomes_a_phase_table` |
| §3.6 own command table, `best_effort`, no `on_fail` when advisory | Task 3 `_own`; `test_a_command_step_becomes_a_step_table` |
| §3.6 built-in lay-over, `_written`, `max_loops` alone | Task 3 `_lay_over`; `test_a_built_in_table_is_laid_over_its_bundled_one` |
| §4 problems returned, never raised | Task 4; refusal rows |
| §5 all twelve named tests, and `test_flow_rules.py` | Tasks 1-4 |
| §7 the open point reported | Task 4 Step 7 |

**2. Placeholders.** None: every code step shows the code; every run step shows the command and what it prints.

**3. Names and types.** `compose_flow`, `STEP_NEEDS`, `LeftOut(step, needs)`, `FlowPlan(tables, left_out, warnings)`,
`_table(name, flow, work, by_name)` (three arguments in Task 2, four from Task 3 on, call site changed in Task 3 (c) and
again in Task 4 (b)), `_place` returning `None` in Tasks 2-3 and `dict[str, str]` in Task 4, used the same way in every
task.

**4. Review Focus.** Each of the five lines has its test in the owning task (named there). The rest of the spec's inputs
are exercised by the named tests; the whole test file was run against a scratch copy of the final code before this plan
was written (314 cases green).
<!-- task-pipeline: validated -->
