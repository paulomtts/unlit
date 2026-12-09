# 07.1.11 workflow: a built-in step adapts to its flow — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `compose_flow` fits every built-in step to the flow it is in (its inputs with `no_…` notes, its gates, the
`docs_commit` step word, `feedback` for an `on_fail` target, the `verification` gate's home) and refuses a written input
that nothing before the step produces.

**Architecture:** Seven rule constants go into the pure module `flow_rules.py`. `compose_flow.py` builds the composed
order before it judges the flow's tables (so written inputs can be judged against it), then fits each built-in table
after the written keys are laid over it, then appends `feedback` and places `verification` across all tables. The
private `_written` key 07.1.6 recorded is removed. Everything stays pure logic, unit-tested over the real `TASK` and
`CHECK_PHASES` tables.

**Tech Stack:** Python 3, pytest (unit tier), ruff, xarch.

**Spec:** `docs/superpowers/specs/07-1-11-workflow-a-351fc1e9.md` (prepended verbatim below).

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (the `xarch` guard `no-comments`); tool directives such as `# noqa` stay.
- Docstrings state the contract only (what a caller can rely on), not history or implementation.
- Nothing under `unlit/bootstrap/`, `unlit/modules/workflow/adapters/bundles/` or `tests/scenario/` changes. No file is created.
- No declaration, no difference: `compose_flow` of an empty flow gives the bundled tables as they are (with and without `checks`).
- Pure rules live in `unlit/modules/workflow/application/logic/`, unit-tested in `tests/modules/workflow/application/logic/`.
- No test asserts on the wall clock.
- Never loosen a guard, a gate or an existing test. The only existing test that changes is
  `test_a_built_in_table_is_laid_over_its_bundled_one` (spec 6.3). Any other red existing test means something is
  wrong: stop and say so.
- `compose_flow` never raises for a `Flow` that `read_flow` returns; the plan is `None` exactly when the problem tuple
  is not empty; no returned list or dict is shared with `bundled`, `checks` or `flow.tables`.
- Gates, every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` (with
  `export TMPDIR=/home/mtts/.cache/ur-tmp`).
- Commit subject of the card's last commit: `workflow: a built-in step adapts to its flow`, with the code-wins notes
  of spec section 3 in its body.

## Review Focus

1. **A written `inputs` on a table that is not a step of the flow** (removed step, unplaced `after`): it must give only
   the existing `step.<name>` / `.after` problem, never an input problem and never a `ValueError` from looking the step
   up in the order. Pinned by `test_the_inputs_of_a_table_not_in_the_flow_are_not_judged` (Task 2).
2. **A refused flow whose order is odd** (`steps = ("validate_plan",)`): the order is now built before the problems
   are returned, so `_bookkept` must not take `min` of nothing. Pinned by `test_a_refused_validator_alone_does_not_raise`
   (Task 2).
3. **Mutating a fitted table** (its new `inputs`, `gates`, `notes`, the `gates` given to `worktree`) must not change
   `TASK`. Pinned by `test_a_fitted_table_shares_nothing_with_the_bundled_one` (Task 3).
4. **A command step named by an `on_fail`** has no `role` and must not get `inputs: ["feedback"]`. Pinned by
   `test_a_step_table_an_on_fail_names_is_not_given_feedback` (Task 3).
5. **`fix` reading `findings`**, and written inputs on `fix`: `findings` is produced by `check`, which comes before
   `fix`, so it is accepted; `recheck`'s `on_fail` makes `fix` an `on_fail` target, so `feedback` is appended even to
   written inputs. Pinned by the `findings after check, …` case of `test_written_inputs_are_kept_as_written` (Task 3),
   and the refusal of `findings` on an own step with no checker by `test_written_inputs_are_judged_as_written` (Task 2).

---

# The spec (prepended verbatim)

# 07.1.11 workflow: a built-in step adapts to its flow

**Card:** `351fc1e9` (story S1 `0a652892`). Sits after 07.1.6, before 07.1.12 (plan, "Dependencies", lines 674-675).

**Parent spec** (the revised design, called **the spec** below):
`git show 041e8e1b:docs/superpowers/specs/2026-12-08-phase-07-revised-design.md`. **Parent plan**:
`git show 041e8e1b:docs/superpowers/plans/2026-12-08-phase-07-revised.md`, card 07.1.11 (plan lines 282-332).

## 1. Goal

`compose_flow` (landed by 07.1.6) orders a flow's work steps and places the bookkeeping, but each built-in step keeps
its bundled table whole. So `remove = ["explore"]` leaves `spec` reading an `explore` that never runs, the quick flow
leaves `review` held by a `plan_hash` gate with nothing to compare to, and `docs_commit` commits a plan that a flow
with no `plan` never wrote. This card makes each built-in step fit the flow it is in: its inputs, its gates and the
`docs_commit` step word follow what the flow actually runs before it, and the step is told (by a `no_…` note) what
it lost. It also judges the inputs a repository writes. Nothing calls `compose_flow` yet; card 07.1.7 does.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| An input whose producer is neither the step nor an earlier one is left out; the replacements of the table (`explore` → nothing, `spec_path` → `card`, `parent_story`; `plan_path` → `spec_path` when `spec` is earlier, else `card`, `parent_story`; `plan_hash` → nothing) | spec §7.2, lines 257-266 |
| The replacement stands where the input stood, no name is repeated; the step gets the `no_…` note of each input it lost; the quick flow's `implement` and `review` inputs | spec §7.2, lines 268-270 |
| The three gates that read another step (`plan_hash`, `review`, `verification`), and what each becomes | spec §7.2, lines 271-278 |
| `verification` is never lost while `verify` is there: `worktree` carries it when `explore` is not in the flow; no other gate of a present step changes | spec §7.2, lines 279-280; plan Review Focus 3 and 4, lines 65-68 |
| `docs_commit` uses `commit_documents`, `commit_plan` (no `spec`) or `commit_spec` (no `plan`) | spec §7.2, lines 281-284 |
| `on_fail` of `validate_spec` and `validate_plan` stays | spec §7.2, line 285 |
| A key the repository wrote is taken as written and judged: an input nothing before the step produces is refused | spec §7.2, line 287 |
| An input is a name of the engine's table, or the name of an earlier step | spec §3.2, line 113 |
| The documents are always on the branch; only a flow with neither `spec` nor `plan` has no `docs_commit` | spec §7.3, lines 291-293 |
| `no_explore`, `no_spec`, `no_plan`, `no_plan_hash` go to a step whose prompt is built-in and that lost the input | spec §6, line 222 |
| A step in the built-in flow with its built-in prompt gets no note | spec §6, lines 209-210 |
| `compose_flow` of an empty flow gives the bundled tables as they are | spec §11, line 378; plan Review Focus 1, lines 59-61 |
| The constants of `flow_rules.py`, the three moves, the written-inputs refusal and its messages, the test names | plan card 07.1.11, lines 282-332 |
| `_written` is a private key 07.1.6 records for this card, which this card removes | plan card 07.1.6, lines 263-265 |
| Pure rules in `application/logic/`, unit-tested in the mirroring folder | spec §9, line 335; spec §13, line 420 |
| No declaration, no difference; nothing under `workflow/adapters/bundles/`, `bootstrap/` or `tests/scenario/` changes; no `#` comments; docstrings state the contract; the three gates green | spec §11, lines 373-386; plan Global Constraints, lines 40-55; `CLAUDE.md` |

## 3. Where the card and the code differ (the code wins)

- **`registry_names.py`** is `unlit/modules/workflow/application/logic/registry_names.py` and holds only `GATES`,
  `PREDICATES` and `RESULTS`: no step word and no input name. Input names live in `prompt.INPUT_NAMES`
  (`application/logic/prompt.py:169`); the step words `commit_plan` and `commit_spec` are registered only by
  `DeclaredWorkflowsService.registry` (`services/declared_workflows_service.py:95-97`), which a logic unit test may
  not import. So `test_every_name_in_the_rules_is_a_bundled_name` checks inputs against `INPUT_NAMES`, gates against
  `GATES`, steps against the names of `TASK` and `CHECK_PHASES` (`findings` is produced by `check`, a name of
  `CHECK_PHASES`, not of `TASK`), and the two step words as the literal pair; that both are registered is already
  pinned by `tests/modules/workflow/application/services/test_docs_commit_service.py:360-374`.
- **`INPUT_PRODUCERS`** (`prompt.py:172`) is `{"plan_hash": "docs_commit", "findings": "check"}`; `explore` has no
  producer there, which is why `INPUT_SOURCES` names it explicitly. `DOCUMENT_INPUTS` is
  `document_paths.py:9`, `{"spec_path": "spec", "plan_path": "plan"}`. Both are logic modules, so `flow_rules.py`
  importing them keeps it pure.
- **`STEP_FALLBACKS`** is named in the card's bullet but not in its constant block; it is a seventh constant of
  `flow_rules.py`.
- **`notes`** is a key `read_phase` already accepts on an agent table (`read_phase.py:19-20`, `389-395`).

These go in the commit message and the report.

## 4. Observable behavior

### 4.1 The rule constants

`unlit/modules/workflow/application/logic/flow_rules.py` gains, each with a one-line docstring stating what it
holds:

| Constant | Value |
|---|---|
| `INPUT_SOURCES: Mapping[str, str]` | `{"explore": "explore", **DOCUMENT_INPUTS, **INPUT_PRODUCERS}`, which is `explore`→`explore`, `spec_path`→`spec`, `plan_path`→`plan`, `plan_hash`→`docs_commit`, `findings`→`check` |
| `INPUT_FALLBACKS: Mapping[str, tuple[str, ...]]` | `{"plan_path": ("spec_path",), "spec_path": ("card", "parent_story")}` |
| `ABSENT_NOTES: Mapping[str, str]` | `{"explore": "no_explore", "spec_path": "no_spec", "plan_path": "no_plan", "plan_hash": "no_plan_hash"}` |
| `GATE_NEEDS: Mapping[str, str]` | `{"plan_hash": "docs_commit", "review": "docs_commit", "verification": "verify"}` |
| `GATE_FALLBACKS: Mapping[str, str]` | `{"review": "review_commits"}` |
| `VERIFICATION_HOME: str` | `"worktree"` |
| `STEP_FALLBACKS: Mapping[str, Mapping[str, str]]` | `{"commit_documents": {"spec": "commit_plan", "plan": "commit_spec"}}`: keyed by the step word, then by the work step that is missing |

`STEP_NEEDS` is unchanged.

### 4.2 What `compose_flow` returns for an accepted flow

Below, **the order** is the list of names of the composed `task` (bookkeeping included, as 07.1.6 places it), and
"before `x`" means at a smaller index of the order. A **built-in table** is any table taken from `bundled` or
`checks`; an **own table** is one 07.1.6 builds from `flow.tables`. Every rule applies to the composed tables, after
the written keys are laid over (07.1.6). The steps run in this order: inputs, gates, step word (each on built-in
tables only), then feedback, then verification.

1. **Inputs of a built-in agent table whose `inputs` the repository did not write.** Walk the bundled `inputs` in
   order and resolve each name:
   - a name with no `INPUT_SOURCES` entry, or whose source is this step or a name before it in the order, is kept,
     unless it is already in the result;
   - otherwise it is left out, and each name of its `INPUT_FALLBACKS` (none for `explore` and `plan_hash`) is resolved
     the same way, in place, except a name already in the result or one that appears later in the bundled `inputs` of
     this step (it is resolved at its own turn).

   The table's `notes` is the list of `ABSENT_NOTES` names of the bundled inputs that were left out, in the bundled
   order. A name resolved away as a fallback earns no note of its own. The `notes` key is set only when the list is
   not empty, and only when the repository did not write `prompt` for the step (spec §6, line 222: those notes are
   for a built-in prompt; card 07.1.12 sets the notes of a step with the repository's prompt). A step whose `prompt`
   is the repository's still has its inputs adapted.
2. **Gates of a built-in table.** Each gate of `GATE_NEEDS` whose step is not in the order is replaced, in place, by
   its `GATE_FALLBACKS` gate, or dropped when it has none. No other gate of any table changes.
3. **The step word of a built-in table.** A table whose `step` is a key of `STEP_FALLBACKS` takes the word of the
   first missing work step in the order `spec`, `plan` (only one can be missing: `docs_commit` exists only when the
   flow has `spec` or `plan`).
4. **Feedback.** Every agent table (one with `role`) that the `on_fail` of some table names as its `phase`, and whose
   `inputs` do not hold `feedback`, gets `feedback` appended. This holds for written inputs too, as the card says
   ("then, for every table"): a step a failure sends work back to always reads why. A step table (no `role`) named
   by an `on_fail` is not changed.
5. **Verification.** When `verify` is in the order and no table's `gates` holds `verification`, the table named
   `VERIFICATION_HOME` (`worktree`, always first) gets it: appended to its `gates`, which is created as
   `["verification"]` when the table has none.
6. **`_written` is gone.** No returned table has a `_written` key; `_lay_over` no longer records one.

The tables stay fresh copies: no returned list or dict is shared with `bundled`, `checks` or `flow.tables`.

**Consequences an engineer can check by hand** (all asserted in section 6):

| Flow | Result |
|---|---|
| empty | the bundled tables, table for table, with and without `checks`; no `notes`; `explore` holds `verification` |
| `remove = ["explore"]` | `spec` inputs `card`, `spec_path`, `feedback`, notes `["no_explore"]`; `worktree` gates `["verification"]` |
| `remove = ["spec"]` | `plan` inputs `card`, `parent_story`, `plan_path`, `feedback`, notes `["no_spec"]`; `validate_plan` inputs `card`, `parent_story`, `plan_path`, notes `["no_spec"]`; `docs_commit` step `commit_plan`; `implement` inputs `plan_path`, `card`, `parent_story`, `branch`, `base_branch`, `plan_hash`, notes `["no_spec"]`; `review` unchanged |
| `remove = ["plan"]` | `docs_commit` directly before `implement`, step `commit_spec`; `implement` inputs `spec_path`, `branch`, `base_branch`, `plan_hash`, notes `["no_plan"]`; `review` inputs `branch`, `base_branch`, `spec_path`, `plan_hash`, notes `["no_plan"]`, gates `review_blockers`, `review`, `plan_hash` |
| `remove = ["spec", "validate_spec", "plan", "validate_plan"]` (quick) | names `worktree`, `explore`, `mark_in_progress`, `implement`, `review`, `verify`, `mark_done`; `implement` inputs `card`, `parent_story`, `branch`, `base_branch`, notes `["no_plan", "no_spec", "no_plan_hash"]`; `review` inputs `branch`, `base_branch`, `card`, `parent_story`, gates `review_blockers`, `review_commits`, notes `["no_plan", "no_plan_hash"]` |
| `verify = false` | `explore` gates `["exploration_output"]`; no table's gates hold `verification` |
| `steps = ("implement", "spec", "review")` | `implement` inputs `card`, `parent_story`, `branch`, `base_branch`, notes `["no_plan", "no_spec", "no_plan_hash"]`; `docs_commit` step `commit_spec`; `review` inputs `branch`, `base_branch`, `spec_path`, `plan_hash`, gates unchanged |
| the spec's section 1 flow (`steps = ("explore", "implement", "security_review")`, `security_review` blocking with `on_fail = "implement"`) | `implement` inputs end with `feedback` |

### 4.3 Inputs the repository wrote: the new refusal

For every table of `flow.tables` that writes `inputs` (a built-in step, or an own agent step) and that is a step of
the flow (it has no `after` or not-in-flow problem), each entry at index `n` is accepted when it is:

- a name of `INPUT_NAMES` with no `INPUT_SOURCES` entry, or whose source is the step itself or a name before the step
  in the order; or
- a name before the step in the order (an earlier step, whose answer the input gives).

Otherwise it is a `DeclarationProblem` with key `step.<name>.inputs[<n>]` (`n` from 0) and message:

- `'<input>' is produced by no step before '<name>'` when the entry is a name of `INPUT_NAMES` or a name of the order
  (it would be accepted were its producer earlier);
- `is no input; the inputs are: <names>` otherwise, `<names>` being `INPUT_NAMES` sorted, joined by `, `.

The written list is otherwise kept as written: no fallback, no `no_…` note (only the feedback of 4.2 point 4 may be
appended). The order used to judge is the full composed order, bookkeeping and check names included (`plan_hash` needs
`docs_commit`'s place, `findings` needs `check`'s), built from the work steps as found, so input problems are reported
alongside the other problems. So the order is now built before the problems are returned, for refused flows too.
`_bookkept` as landed raises `ValueError` on a work list with `validate_plan` and none of `spec`, `validate_spec`,
`plan` (`min` of nothing, as for `steps = ("validate_plan",)`); it must not raise there. With no such subject it
places no `plan_check`, and accepted flows are ordered as before. A table's input problems follow that table's other problems, in index order, inside the existing
table-by-table order of `flow.tables`; the plan is still `None` exactly when the problem tuple is not empty, and
`compose_flow` never raises for a `Flow` that `read_flow` returns. An own step that writes no `inputs` keeps 07.1.6's
default inputs, unjudged and unadapted.

Examples (quick flow): `step.implement.inputs = ["plan_path"]` gives the single problem
`("step.implement.inputs[0]", "'plan_path' is produced by no step before 'implement'")`; `["card"]` gives `implement`
inputs exactly `["card"]` and no `notes` key; `["nonsense"]` gives `is no input; the inputs are: <sorted INPUT_NAMES>`;
`["review"]` on `implement` gives `'review' is produced by no step before 'implement'`; `["explore"]` on `implement`
in the full flow is accepted.

### 4.4 The docstrings

`compose_flow`'s docstring states the adaptation of 4.2 and the problem of 4.3 in place of the `_written` sentence;
`_lay_over`'s no longer mentions `_written`. Every new private helper carries a contract docstring. No `#` comment.

## 5. Out of scope

- The engine notes' texts, `engine_notes`, `phase_role`, notes of a step with the repository's prompt, and the
  `plan_hash` input such a step gets after `docs_commit`: card 07.1.12.
- Reading the composed tables through `read_phase`, the service, digests, `explain`, `repair`: card 07.1.7.
- `DocsCommitService.commit_plan` / `commit_spec` and the gate `review_commits`: landed (07.1.10).
- The walk over the quick flow and the spec-with-no-plan flow: card 07.1.8 and the acceptance cards.
- `docs/project/engine-deviations.md` section "A built-in step adapts to the flow it is in": card 07.3.5 (plan lines
  639-660); this card's file list does not name it.
- `unlit workflow show` saying what was left out: card 07.3.7.
- Everything of the spec's sections 14 and 16.

## 6. Tests

All unit tier, in `tests/modules/workflow/application/logic/`: `compose_flow` and the constants are pure logic over
data (`xarch where` places `flow_rules.py`'s tests in the unit tier, `test_flow_rules.py`), run over the real `TASK`
and `CHECK_PHASES` tables with the existing helpers `a_flow`, `composed`, `names_of`, `table_of`, `BUNDLED`,
`CHECKED`, `SUBSETS`, `PROMPT` (`test_compose_flow.py:10-35`). No integration or scenario test: nothing calls
`compose_flow` outside logic yet. Tests are written first and fail for the right reason (a missing constant, a table
unchanged, no problem returned); none asserts on the wall clock.

### 6.1 `test_flow_rules.py` (unit)

- `test_every_name_in_the_rules_is_a_bundled_name`: the keys of `INPUT_SOURCES`, `INPUT_FALLBACKS`, `ABSENT_NOTES` and
  every name of `INPUT_FALLBACKS`' values are in `INPUT_NAMES`; the values of `INPUT_SOURCES` and `GATE_NEEDS`, and
  `VERIFICATION_HOME`, are names of `TASK` or `CHECK_PHASES`; the keys of `GATE_NEEDS` and the keys and values of
  `GATE_FALLBACKS` are in `GATES`; each key of `GATE_FALLBACKS` is a key of `GATE_NEEDS`; each key of `ABSENT_NOTES`
  is a key of `INPUT_SOURCES`; each key of `STEP_FALLBACKS` is the `step` of a `TASK` table; its inner keys are in
  `WORK_STEPS`; its inner values are `{"commit_plan", "commit_spec"}`. Plus the exact values of each constant.

### 6.2 `test_compose_flow.py` (unit), new

- `test_the_quick_flow`: the quick row of 4.2, names and `implement` and `review` exactly (inputs, gates, notes).
- `test_without_explore_spec_loses_the_input_and_is_told`
- `test_without_spec_the_plan_is_made_from_the_card` (also `validate_plan` and `implement` notes `["no_spec"]`)
- `test_without_plan_the_spec_is_committed_and_the_tags_stay`
- `test_without_verify_the_verification_gate_does_not_apply`
- `test_an_on_fail_target_reads_feedback`: the spec's section 1 flow.
- `test_a_spec_after_implement`: the `steps = ("implement", "spec", "review")` row of 4.2 (an input whose producer is
  in the flow but later is left out, and the fallback declared later by the step is resolved at its own turn).
- `test_a_step_with_its_own_prompt_is_adapted_and_not_told`: quick flow, `step.implement.prompt = PROMPT`:
  `implement` inputs `card`, `parent_story`, `branch`, `base_branch` and no `notes` key.
- `test_written_inputs_are_judged_as_written`: parametrized with an `id` per example of 4.3 (each refusal, exact
  problem pairs and `plan is None`; `["card"]` exactly `["card"]`, no `notes`).
- `test_a_refused_validator_alone_does_not_raise`: `steps=("validate_plan",)` gives `plan is None` and the single
  problem `("steps[0]", "'validate_plan' needs the step 'plan' before it")`.
- `test_an_input_problem_follows_the_tables_other_problems`: `tables={"implement": {"on_fail": "review", "inputs":
  ["nonsense"]}}` gives the `on_fail` problem, then the `inputs[0]` problem.
- `test_verification_is_carried_while_verify_is_there`: every subset of the seven as `remove`, with and without
  `CHECK_PHASES`: exactly one table holds `verification`, `explore` when it is in the flow, else `worktree`
  (review focus 3).
- `test_only_the_three_dependent_gates_ever_change`: every subset of the seven as `remove`, with `verify` true and
  false, with and without `CHECK_PHASES`: for every composed table, its gates (missing key = `[]`) equal its bundled
  table's except `review`'s `plan_hash` dropped and `review` → `review_commits` exactly when `docs_commit` is absent,
  `explore`'s `verification` dropped exactly when `verify` is absent, and `worktree` gaining `["verification"]`
  exactly when `explore` is absent and `verify` present (review focus 4).
- That no table carries `_written` is held by the existing assertion of `test_an_empty_flow_is_the_bundled_tables`
  (line 45, unchanged) and by the turned test below.

### 6.3 The existing test that turns

`test_a_built_in_table_is_laid_over_its_bundled_one` (`test_compose_flow.py:182-206`) is the only existing test that
changes, as the plan sanctions (07.1.6's text: "`_written` … which that card removes"):

- each expected table loses its `_written` entry; no other expected key changes;
- line 206 (finding the changed table by `_written`) is replaced by an assertion as strong: every other table equals
  the empty flow's table of that name, except an `on_fail` target that gains `feedback` (the case "review with
  instructions, inputs and on_fail" gives `implement` inputs ending with `feedback`; "fix may send a failure to any
  work step" gives `review` inputs ending with `feedback`); the test gains a column of those expected other tables.

No other existing test changes; every other test of `test_compose_flow.py` and `test_flow_rules.py`
(`test_every_need_is_a_work_step`) stays green as is. Any other red test means something is wrong: stop and say so.

## 7. Files

- Modify `unlit/modules/workflow/application/logic/flow_rules.py` (4.1).
- Modify `unlit/modules/workflow/application/logic/compose_flow.py` (4.2 to 4.4).
- Modify `tests/modules/workflow/application/logic/test_flow_rules.py`, `test_compose_flow.py` (section 6).

No file is created. Nothing under `unlit/bootstrap/`, `workflow/adapters/bundles/` or `tests/scenario/` changes.

Commit: `workflow: a built-in step adapts to its flow` (with the code-wins notes of section 3).

## 8. Gates

```
export TMPDIR=/home/mtts/.cache/ur-tmp
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

---

# Tasks

## File Structure

- `unlit/modules/workflow/application/logic/flow_rules.py` — the rule constants (Task 1). Imports `DOCUMENT_INPUTS` from `document_paths.py` and `INPUT_PRODUCERS`
  from `prompt.py`, both logic modules, so it stays pure.
- `unlit/modules/workflow/application/logic/compose_flow.py` — the order built before the problems, the written-inputs refusal (Task 2); the fitting of built-in tables,
  `feedback`, `verification`, `_written` removed (Task 3).
- `tests/modules/workflow/application/logic/test_flow_rules.py` — the constants' test (Task 1).
- `tests/modules/workflow/application/logic/test_compose_flow.py` — new tests appended at the end (Tasks 2 and 3); `test_a_built_in_table_is_laid_over_its_bundled_one`
  turned (Task 3).

Facts the engineer needs (all checked against the code):

- `TASK["phases"]` (from `bundled_workflows.py`) names, in order: `worktree`, `explore`, `mark_in_progress`,
  `plan_check`, `spec`, `validate_spec`, `plan`, `validate_plan`, `mark_validated`, `docs_commit`, `implement`,
  `review`, `verify`, `mark_done`; `CHECK_PHASES`: `check`, `fix`, `recheck`.
- Bundled inputs: `explore` `[card, parent_story, repo_docs, verification]`; `spec` `[card, explore, spec_path,
  feedback]`; `validate_spec` `[card, spec_path]`; `plan` `[spec_path, plan_path, feedback]`; `validate_plan`
  `[spec_path, plan_path]`; `implement` `[plan_path, spec_path, branch, base_branch, plan_hash]`; `review` `[branch,
  base_branch, plan_path, plan_hash]`; `fix` `[branch, base_branch, findings, checks, protected, verification,
  feedback]`.
- Bundled gates: `explore` `[exploration_output, verification]`; `review` `[review_blockers, review, plan_hash]`;
  `worktree` has no `gates` key. `docs_commit`'s `step` is `commit_documents`. `recheck` has `on_fail: {phase: fix,
  max_loops: 1}`; `validate_spec`/`validate_plan` send back to `spec`/`plan`, which already read `feedback`.
- `read_flow` only lets a repository write `prompt`, `run`, `instructions`, `model`, `inputs`, `blocks`, `on_fail`,
  `max_loops`, `timeout_minutes`, `after` (plus the flow keys); `gates` and `step` can never be written, `inputs` is
  always a list of strings.
- `INPUT_NAMES` sorted: `base_branch, branch, card, checks, conflict_files, explore, feedback, findings, merge_tip,
  parent_story, plan_hash, plan_path, protected, repo_docs, spec_path, verification`. `GATES` (in
  `registry_names.py`) is a dict keyed by gate name.

---

### Task 1: The rule constants

**Files:**
- Modify: `unlit/modules/workflow/application/logic/flow_rules.py` (whole file)
- Test: `tests/modules/workflow/application/logic/test_flow_rules.py` (whole file)

**Interfaces:**
- Consumes: `DOCUMENT_INPUTS` (`document_paths.py`), `INPUT_PRODUCERS`, `INPUT_NAMES` (`prompt.py`), `GATES`
  (`registry_names.py`), `TASK`, `CHECK_PHASES` (`bundled_workflows.py`), `WORK_STEPS` (`domain/declaration.py`).
- Produces (used by Tasks 2 and 3): `INPUT_SOURCES: Mapping[str, str]`, `INPUT_FALLBACKS: Mapping[str, tuple[str,
  ...]]`, `ABSENT_NOTES: Mapping[str, str]`, `GATE_NEEDS: Mapping[str, str]`, `GATE_FALLBACKS: Mapping[str, str]`,
  `VERIFICATION_HOME: str`, `STEP_FALLBACKS: Mapping[str, Mapping[str, str]]`; `STEP_NEEDS` unchanged.

- [ ] **Step 1: Write the failing test.** Replace the whole of `tests/modules/workflow/application/logic/test_flow_rules.py` with:

```python
from unlit.modules.workflow.application.logic.bundled_workflows import CHECK_PHASES, TASK
from unlit.modules.workflow.application.logic.flow_rules import (
    ABSENT_NOTES,
    GATE_FALLBACKS,
    GATE_NEEDS,
    INPUT_FALLBACKS,
    INPUT_SOURCES,
    STEP_FALLBACKS,
    STEP_NEEDS,
    VERIFICATION_HOME,
)
from unlit.modules.workflow.application.logic.prompt import INPUT_NAMES
from unlit.modules.workflow.application.logic.registry_names import GATES
from unlit.modules.workflow.domain.declaration import WORK_STEPS

TABLE_NAMES = {table["name"] for table in (*TASK["phases"], *CHECK_PHASES)}
STEP_WORDS = {table["step"] for table in TASK["phases"] if "step" in table}


def test_every_need_is_a_work_step():
    assert STEP_NEEDS == {"validate_spec": "spec", "validate_plan": "plan"}
    assert all(WORK_STEPS.index(need) < WORK_STEPS.index(step) for step, need in STEP_NEEDS.items())


def test_every_name_in_the_rules_is_a_bundled_name():
    assert INPUT_SOURCES == {"explore": "explore", "spec_path": "spec", "plan_path": "plan", "plan_hash": "docs_commit",
                             "findings": "check"}
    assert INPUT_FALLBACKS == {"plan_path": ("spec_path",), "spec_path": ("card", "parent_story")}
    assert ABSENT_NOTES == {"explore": "no_explore", "spec_path": "no_spec", "plan_path": "no_plan",
                            "plan_hash": "no_plan_hash"}
    assert GATE_NEEDS == {"plan_hash": "docs_commit", "review": "docs_commit", "verification": "verify"}
    assert GATE_FALLBACKS == {"review": "review_commits"}
    assert VERIFICATION_HOME == "worktree"
    assert STEP_FALLBACKS == {"commit_documents": {"spec": "commit_plan", "plan": "commit_spec"}}
    fallbacks = {name for names in INPUT_FALLBACKS.values() for name in names}
    assert {*INPUT_SOURCES, *INPUT_FALLBACKS, *ABSENT_NOTES, *fallbacks} <= INPUT_NAMES
    assert {*INPUT_SOURCES.values(), *GATE_NEEDS.values(), VERIFICATION_HOME} <= TABLE_NAMES
    assert {*GATE_NEEDS, *GATE_FALLBACKS, *GATE_FALLBACKS.values()} <= set(GATES)
    assert set(GATE_FALLBACKS) <= set(GATE_NEEDS)
    assert set(ABSENT_NOTES) <= set(INPUT_SOURCES)
    assert set(STEP_FALLBACKS) <= STEP_WORDS
    assert all(set(words) <= set(WORK_STEPS) for words in STEP_FALLBACKS.values())
    assert {word for words in STEP_FALLBACKS.values() for word in words.values()} == {"commit_plan", "commit_spec"}
```

`GATES` is a dict, hence `set(GATES)`. `findings`' producer `check` is a name of `CHECK_PHASES`, which is why
`TABLE_NAMES` takes both (spec section 3).

- [ ] **Step 2: Run it to make sure it fails**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_flow_rules.py`
Expected: collection error, `ImportError: cannot import name 'ABSENT_NOTES' from '...flow_rules'`.

- [ ] **Step 3: Write the constants.** Replace the whole of `unlit/modules/workflow/application/logic/flow_rules.py` with:

```python
"""The rules a flow's composition is judged by."""

from collections.abc import Mapping

from unlit.modules.workflow.application.logic.document_paths import DOCUMENT_INPUTS
from unlit.modules.workflow.application.logic.prompt import INPUT_PRODUCERS

STEP_NEEDS: Mapping[str, str] = {"validate_spec": "spec", "validate_plan": "plan"}
"""The built-in steps that need another step before them, and that step."""

INPUT_SOURCES: Mapping[str, str] = {"explore": "explore", **DOCUMENT_INPUTS, **INPUT_PRODUCERS}
"""The inputs a step of the flow produces, and that step."""

INPUT_FALLBACKS: Mapping[str, tuple[str, ...]] = {"plan_path": ("spec_path",), "spec_path": ("card", "parent_story")}
"""The inputs a built-in step reads in place of an input whose producer does not come before it."""

ABSENT_NOTES: Mapping[str, str] = {"explore": "no_explore", "spec_path": "no_spec", "plan_path": "no_plan",
                                   "plan_hash": "no_plan_hash"}
"""The note a built-in step gets for each input it lost."""

GATE_NEEDS: Mapping[str, str] = {"plan_hash": "docs_commit", "review": "docs_commit", "verification": "verify"}
"""The gates that read another step, and that step."""

GATE_FALLBACKS: Mapping[str, str] = {"review": "review_commits"}
"""The gate that stands for a gate of `GATE_NEEDS` whose step is not in the flow; a gate with none is dropped."""

VERIFICATION_HOME: str = "worktree"
"""The step that holds the `verification` gate when no other step does and the flow has `verify`."""

STEP_FALLBACKS: Mapping[str, Mapping[str, str]] = {"commit_documents": {"spec": "commit_plan", "plan": "commit_spec"}}
"""A step word, then by the work step missing from the flow, the word that stands for it."""
```

- [ ] **Step 4: Run the tests and make sure they pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_flow_rules.py tests/modules/workflow/application/logic/test_compose_flow.py`
Expected: all pass (316 at the time of writing). Then `uv run ruff check` and `uv run xarch check --strict`: clean.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/workflow/application/logic/flow_rules.py tests/modules/workflow/application/logic/test_flow_rules.py
git commit -m "workflow: the rules a built-in step adapts by"
```

---

### Task 2: The order before the problems, and written inputs judged

**Files:**
- Modify: `unlit/modules/workflow/application/logic/compose_flow.py` (imports, messages, `compose_flow` docstring and body, `_table_problems`, new `_input_problems` and
  `_produced`, `_bookkept`)
- Test: `tests/modules/workflow/application/logic/test_compose_flow.py` (append at the end)

**Interfaces:**
- Consumes: `INPUT_SOURCES` (Task 1), `INPUT_NAMES` (`prompt.py`).
- Produces (used by Task 3): `names` (the composed order, `list[str]`) computed in `compose_flow` before the tables are
  judged; `_produced(entry: str, name: str, before: Sequence[str]) -> bool` (the input `entry` has no `INPUT_SOURCES`
  step, or that step is `name` or in `before`); `_table_problems(name, written, work, names, unplaced, checked,
  by_name)`; module constants `_NOT_PRODUCED`, `_NO_INPUT`. Test constants `QUICK`, `NOT_PRODUCED`, `NO_INPUT`.

- [ ] **Step 1: Write the failing tests.** Append to the end of `tests/modules/workflow/application/logic/test_compose_flow.py` (it already defines `pairs`, `NOT_BEFORE`,
  `NOT_IN_FLOW`, `SECURITY`, `PROMPT`, `a_flow`, `composed`, `table_of`):

```python
QUICK = ["spec", "validate_spec", "plan", "validate_plan"]
NOT_PRODUCED = "'{input}' is produced by no step before '{name}'"
NO_INPUT = ("is no input; the inputs are: base_branch, branch, card, checks, conflict_files, explore, feedback, findings, "
            "merge_tip, parent_story, plan_hash, plan_path, protected, repo_docs, spec_path, verification")


@pytest.mark.parametrize("checks, flow, problems", [
    pytest.param((), a_flow(remove=QUICK, tables={"implement": {"inputs": ["plan_path"]}}),
                 [("step.implement.inputs[0]", NOT_PRODUCED.format(input="plan_path", name="implement"))],
                 id="a document no step writes"),
    pytest.param((), a_flow(remove=QUICK, tables={"implement": {"inputs": ["nonsense"]}}),
                 [("step.implement.inputs[0]", NO_INPUT)], id="no input at all"),
    pytest.param((), a_flow(remove=QUICK, tables={"implement": {"inputs": ["card", "review"]}}),
                 [("step.implement.inputs[1]", NOT_PRODUCED.format(input="review", name="implement"))],
                 id="a step after it"),
    pytest.param((), a_flow(remove=QUICK, tables={"implement": {"inputs": ["plan_hash", "spec_path"]}}),
                 [("step.implement.inputs[0]", NOT_PRODUCED.format(input="plan_hash", name="implement")),
                  ("step.implement.inputs[1]", NOT_PRODUCED.format(input="spec_path", name="implement"))],
                 id="each refused input by index"),
    pytest.param((), a_flow(tables={"security": {**SECURITY, "inputs": ["findings"]}}),
                 [("step.security.inputs[0]", NOT_PRODUCED.format(input="findings", name="security"))],
                 id="an own step reading findings with no checker"),
])
def test_written_inputs_are_judged_as_written(checks, flow, problems):
    plan, found = compose_flow(TASK["phases"], checks, flow)
    assert (plan, pairs(found)) == (None, problems)


def test_a_refused_validator_alone_does_not_raise():
    plan, found = compose_flow(TASK["phases"], (), a_flow(steps=("validate_plan",)))
    assert (plan, pairs(found)) == (None, [("steps[0]", "'validate_plan' needs the step 'plan' before it")])


def test_an_input_problem_follows_the_tables_other_problems():
    plan, found = compose_flow(TASK["phases"], (), a_flow(tables={"implement": {"on_fail": "review", "inputs": ["nonsense"]}}))
    assert (plan, pairs(found)) == (None, [("step.implement.on_fail", NOT_BEFORE.format(name="implement")),
                                           ("step.implement.inputs[0]", NO_INPUT)])


def test_the_inputs_of_a_table_not_in_the_flow_are_not_judged():
    plan, found = compose_flow(TASK["phases"], (), a_flow(remove=["review"], tables={"review": {"inputs": ["nonsense"]}}))
    assert (plan, pairs(found)) == (None, [("step.review", NOT_IN_FLOW)])
```

- [ ] **Step 2: Run them to make sure they fail**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_compose_flow.py -k "judged_as_written or refused_validator or input_problem_follows or not_judged"`
Expected: 6 failed — every case of `test_written_inputs_are_judged_as_written` and
`test_an_input_problem_follows_the_tables_other_problems`, each because a plan comes back where `None` and an
`inputs[n]` problem are expected. `test_a_refused_validator_alone_does_not_raise` and
`test_the_inputs_of_a_table_not_in_the_flow_are_not_judged` pass already: they are guards for Step 3, which builds the
order before returning the problems (without the `_bookkept` change below the first raises `ValueError: min() iterable
argument is empty`, and without the early returns of `_table_problems` the second raises `ValueError` from
`names.index`).

- [ ] **Step 3: Implement.** Apply each edit to `unlit/modules/workflow/application/logic/compose_flow.py` in turn (each `replace exactly` text occurs once in the file):

**Edit 1 — the import.** In `unlit/modules/workflow/application/logic/compose_flow.py`, replace exactly:

```python
from unlit.modules.workflow.application.logic.flow_rules import STEP_NEEDS
```

with:

```python
from unlit.modules.workflow.application.logic.flow_rules import INPUT_SOURCES, STEP_NEEDS
from unlit.modules.workflow.application.logic.prompt import INPUT_NAMES
```

**Edit 2 — the messages.** In `unlit/modules/workflow/application/logic/compose_flow.py`, replace exactly:

```python
_ADVISORY_ON_FAIL = "does nothing on a step with blocks = false"
```

with:

```python
_ADVISORY_ON_FAIL = "does nothing on a step with blocks = false"
_NOT_PRODUCED = "{input!r} is produced by no step before {name!r}"
_NO_INPUT = "is no input; the inputs are: " + ", ".join(sorted(INPUT_NAMES))
```

**Edit 3 — the problems paragraph of `compose_flow`'s docstring.** In `unlit/modules/workflow/application/logic/compose_flow.py`, replace exactly:

```python
    `fix`), and a `max_loops` with no `on_fail` written or bundled. None is reported twice.
```

with:

```python
    `fix`), and a `max_loops` with no `on_fail` written or bundled, then each written input, by index, that is neither
    a name of `INPUT_NAMES` whose `INPUT_SOURCES` step is the step or one before it, nor a step before it. None is
    reported twice.
```

**Edit 4 — the body of `compose_flow`: the order is built before the problems are judged.** In `unlit/modules/workflow/application/logic/compose_flow.py`, replace exactly:

```python
    by_name = {str(table["name"]): table for table in (*bundled, *checks)}
    for name, written in flow.tables.items():
        found.extend(_table_problems(name, written, work, unplaced, bool(checks), by_name))
    if found:
        return None, tuple(found)
    names = _bookkept(work, [str(table["name"]) for table in checks], flow.verify)
```

with:

```python
    by_name = {str(table["name"]): table for table in (*bundled, *checks)}
    names = _bookkept(work, [str(table["name"]) for table in checks], flow.verify)
    for name, written in flow.tables.items():
        found.extend(_table_problems(name, written, work, names, unplaced, bool(checks), by_name))
    if found:
        return None, tuple(found)
```

**Edit 5 — `_table_problems`' signature and docstring.** In `unlit/modules/workflow/application/logic/compose_flow.py`, replace exactly:

```python
    work: list[str],
    unplaced: Mapping[str, str],
    checked: bool,
    by_name: Mapping[str, Mapping[str, object]],
) -> list[DeclarationProblem]:
    """The problems of the flow's table of the step `name`, given the final `work` steps: its unplaced `after` alone, or
    else its not being a step of the flow alone (`fix` is one when `checked`), or else its `on_fail` problem and then
    its `max_loops` problem."""
```

with:

```python
    work: list[str],
    names: list[str],
    unplaced: Mapping[str, str],
    checked: bool,
    by_name: Mapping[str, Mapping[str, object]],
) -> list[DeclarationProblem]:
    """The problems of the flow's table of the step `name`, given the final `work` steps and the composed `names`: its
    unplaced `after` alone, or else its not being a step of the flow alone (`fix` is one when `checked`), or else its
    `on_fail` problem, then its `max_loops` problem, then its written inputs' problems."""
```

**Edit 6 — the end of `_table_problems`, and the two new helpers after it.** In `unlit/modules/workflow/application/logic/compose_flow.py`, replace exactly:

```python
        problems.append(DeclarationProblem(f"{path}.max_loops", _NO_ON_FAIL))
    return problems
```

with:

```python
        problems.append(DeclarationProblem(f"{path}.max_loops", _NO_ON_FAIL))
    problems.extend(_input_problems(name, written, names))
    return problems


def _input_problems(name: str, written: Mapping[str, Any], names: list[str]) -> list[DeclarationProblem]:
    """A problem for each written input of the step `name`, by index, that is neither available to it (see
    `_produced`) nor a name before it in `names`: not produced before it when the input is a name of `INPUT_NAMES` or
    of `names`, else no input at all."""
    before = names[:names.index(name)]
    problems: list[DeclarationProblem] = []
    for index, entry in enumerate(written.get("inputs", ())):
        if (entry in INPUT_NAMES and _produced(entry, name, before)) or entry in before:
            continue
        known = entry in INPUT_NAMES or entry in names
        message = _NOT_PRODUCED.format(input=entry, name=name) if known else _NO_INPUT
        problems.append(DeclarationProblem(f"step.{name}.inputs[{index}]", message))
    return problems


def _produced(entry: str, name: str, before: Sequence[str]) -> bool:
    """Whether the step `name` can read the input `entry`: it has no `INPUT_SOURCES` step, or that step is `name` or one
    of `before`."""
    source = INPUT_SOURCES.get(entry)
    return source is None or source == name or source in before
```

**Edit 7 — `_bookkept`: no `plan_check` with no subject, instead of `min` of nothing.** In `unlit/modules/workflow/application/logic/compose_flow.py`, replace exactly:

```python
def _bookkept(work: list[str], checked: list[str], verify: bool) -> list[str]:
    """The names of the composed `task` in order: `work` with each bookkeeping step placed around it, the `checked`
    names after it, then `verify` when `verify` is true, then `mark_done`."""
    names = ["worktree", *work]
    names.insert(names.index("explore") + 1 if "explore" in names else 1, "mark_in_progress")
    if "validate_plan" in names:
        names.insert(min(names.index(name) for name in _SUBJECTS if name in names), "plan_check")
        names.insert(names.index("validate_plan") + 1, "mark_validated")
```

with:

```python
def _bookkept(work: list[str], checked: list[str], verify: bool) -> list[str]:
    """The names of the composed `task` in order: `work` with each bookkeeping step placed around it, the `checked`
    names after it, then `verify` when `verify` is true, then `mark_done`. `plan_check` is placed only when `work` has
    one of `spec`, `validate_spec` and `plan`."""
    names = ["worktree", *work]
    names.insert(names.index("explore") + 1 if "explore" in names else 1, "mark_in_progress")
    if "validate_plan" in names:
        subjects = [names.index(name) for name in _SUBJECTS if name in names]
        if subjects:
            names.insert(min(subjects), "plan_check")
        names.insert(names.index("validate_plan") + 1, "mark_validated")
```

- [ ] **Step 4: Run the tests and make sure they pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_flow_rules.py tests/modules/workflow/application/logic/test_compose_flow.py`
Expected: all pass (324 at the time of writing). Then `uv run ruff check` and `uv run xarch check --strict`: clean.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/workflow/application/logic/compose_flow.py tests/modules/workflow/application/logic/test_compose_flow.py
git commit -m "workflow: an input a repository writes is judged against the steps before it"
```

---

### Task 3: A built-in step fits its flow; `_written` is gone

**Files:**
- Modify: `unlit/modules/workflow/application/logic/compose_flow.py` (import, `compose_flow` docstring and end, `_table`, new `_fit`, `_fitted_inputs`, `_resolve`,
  `_fitted_gate`, `_give_feedback`, `_carry_verification`, `_own`, `_default_inputs`, `_lay_over`)
- Test: `tests/modules/workflow/application/logic/test_compose_flow.py` (turn `test_a_built_in_table_is_laid_over_its_bundled_one`; append at the end)

**Interfaces:**
- Consumes: every constant of Task 1; `names`, `_produced`, `QUICK` (test) from Task 2.
- Produces: `_table(name: str, flow: Flow, names: list[str], by_name) -> dict[str, Any]`; `_fit(table, written,
  names) -> None`; `_fitted_inputs(name, inputs, before) -> tuple[list[str], list[str]]`; `_resolve(entry, name,
  before, kept, later) -> None`; `_fitted_gate(gate, names) -> str | None`; `_give_feedback(tables) -> None`;
  `_carry_verification(tables, names) -> None`; `_own(name, written, names)`, `_default_inputs(name, names)` (their
  `work` parameter renamed `names`: the composed order has the same `spec`/`plan` before a step as `work`, so the
  default inputs do not change). Card 07.1.7 calls `compose_flow`; card 07.1.12 reads `notes`.

The order of the rules (spec 4.2): inputs, gates, step word — each on a built-in table, in `_fit`, after `_lay_over`
— then `feedback` over every table, then `verification`. The input walk: for each bundled input in order, a name whose
`INPUT_SOURCES` step is the step itself or before it (or which has no source) is kept once; otherwise its
`ABSENT_NOTES` name is noted and each of its `INPUT_FALLBACKS` is resolved the same way in its place, skipping a name
already kept or one the step itself declares later (it is resolved at its own turn). Hand-check: quick flow,
`implement` `[plan_path, spec_path, branch, base_branch, plan_hash]` → `plan_path` lost (note `no_plan`), its fallback
`spec_path` comes later so is skipped; `spec_path` lost (note `no_spec`), fallbacks `card`, `parent_story` kept;
`branch`, `base_branch` kept; `plan_hash` lost (note `no_plan_hash`, no fallback) → `[card, parent_story, branch,
base_branch]`.

- [ ] **Step 1: Turn the existing test.** In `tests/modules/workflow/application/logic/test_compose_flow.py`, replace exactly:

```python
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
```

with:

```python
@pytest.mark.parametrize("checks, name, written, table, others", [
    pytest.param((), "implement", {"model": "claude-opus-5-5", "timeout_minutes": 120},
                 {**BUNDLED["implement"], "model": "claude-opus-5-5", "timeout_minutes": 120, "limit_minutes": 120}, {},
                 id="implement with model and timeout_minutes"),
    pytest.param((), "validate_plan", {"max_loops": 3},
                 {**BUNDLED["validate_plan"], "on_fail": {"phase": "plan", "max_loops": 3}}, {},
                 id="max_loops alone on validate_plan"),
    pytest.param((), "review", {"instructions": "Reject any new dependency.", "inputs": ["branch", "base_branch"],
                                "on_fail": "implement", "max_loops": 2},
                 {**BUNDLED["review"], "instructions": "Reject any new dependency.", "inputs": ["branch", "base_branch"],
                  "on_fail": {"phase": "implement", "max_loops": 2}},
                 {"implement": {**BUNDLED["implement"], "inputs": [*BUNDLED["implement"]["inputs"], "feedback"]}},
                 id="review with instructions, inputs and on_fail"),
    pytest.param((), "spec", {"prompt": PROMPT}, {**BUNDLED["spec"], "prompt": PROMPT}, {},
                 id="spec with its own prompt"),
    pytest.param(CHECK_PHASES, "fix", {"instructions": "Keep each fix to one file."},
                 {**CHECKED["fix"], "instructions": "Keep each fix to one file."}, {},
                 id="fix with instructions and a checker"),
    pytest.param(CHECK_PHASES, "fix", {"on_fail": "review"},
                 {**CHECKED["fix"], "on_fail": {"phase": "review"}},
                 {"review": {**BUNDLED["review"], "inputs": [*BUNDLED["review"]["inputs"], "feedback"]}},
                 id="fix may send a failure to any work step"),
])
def test_a_built_in_table_is_laid_over_its_bundled_one(checks, name, written, table, others):
    plan = composed(a_flow(tables={name: written}), checks)
    assert table_of(plan, name) == table
    empty = composed(a_flow(), checks)
    assert [other for other in plan.tables if other["name"] != name] == [
        others.get(other["name"], other) for other in empty.tables if other["name"] != name]
```

Each expected table loses its `_written` entry and nothing else; the old last line (finding the changed table by
`_written`) becomes the stronger assertion that every other table equals the empty flow's, except an `on_fail` target
that gains `feedback`.

- [ ] **Step 2: Write the new failing tests.** Append to the end of `tests/modules/workflow/application/logic/test_compose_flow.py`:

```python
FIRST = ["card", "parent_story", "branch", "base_branch"]
EVERY_GATE = {**BUNDLED, **CHECKED}


def test_the_quick_flow():
    plan = composed(a_flow(remove=QUICK))
    assert names_of(plan) == ["worktree", "explore", "mark_in_progress", "implement", "review", "verify", "mark_done"]
    assert table_of(plan, "implement") == {**BUNDLED["implement"], "inputs": FIRST,
                                           "notes": ["no_plan", "no_spec", "no_plan_hash"]}
    assert table_of(plan, "review") == {**BUNDLED["review"], "inputs": ["branch", "base_branch", "card", "parent_story"],
                                        "gates": ["review_blockers", "review_commits"], "notes": ["no_plan", "no_plan_hash"]}


def test_without_explore_spec_loses_the_input_and_is_told():
    plan = composed(a_flow(remove=["explore"]))
    assert table_of(plan, "spec") == {**BUNDLED["spec"], "inputs": ["card", "spec_path", "feedback"], "notes": ["no_explore"]}
    assert table_of(plan, "worktree") == {**BUNDLED["worktree"], "gates": ["verification"]}


def test_without_spec_the_plan_is_made_from_the_card():
    plan = composed(a_flow(remove=["spec"]))
    assert table_of(plan, "plan") == {**BUNDLED["plan"], "inputs": ["card", "parent_story", "plan_path", "feedback"],
                                      "notes": ["no_spec"]}
    assert table_of(plan, "validate_plan") == {**BUNDLED["validate_plan"], "inputs": ["card", "parent_story", "plan_path"],
                                               "notes": ["no_spec"]}
    assert table_of(plan, "docs_commit") == {**BUNDLED["docs_commit"], "step": "commit_plan"}
    assert table_of(plan, "implement") == {**BUNDLED["implement"], "notes": ["no_spec"],
                                           "inputs": ["plan_path", "card", "parent_story", "branch", "base_branch", "plan_hash"]}
    assert table_of(plan, "review") == BUNDLED["review"]


def test_without_plan_the_spec_is_committed_and_the_tags_stay():
    plan = composed(a_flow(remove=["plan"]))
    names = names_of(plan)
    assert names[names.index("docs_commit") + 1] == "implement"
    assert table_of(plan, "docs_commit") == {**BUNDLED["docs_commit"], "step": "commit_spec"}
    assert table_of(plan, "implement") == {**BUNDLED["implement"], "inputs": ["spec_path", "branch", "base_branch", "plan_hash"],
                                           "notes": ["no_plan"]}
    assert table_of(plan, "review") == {**BUNDLED["review"], "inputs": ["branch", "base_branch", "spec_path", "plan_hash"],
                                        "notes": ["no_plan"]}
    assert table_of(plan, "review")["gates"] == ["review_blockers", "review", "plan_hash"]


def test_without_verify_the_verification_gate_does_not_apply():
    plan = composed(a_flow(verify=False))
    assert table_of(plan, "explore")["gates"] == ["exploration_output"]
    assert not any("verification" in table.get("gates", ()) for table in plan.tables)


@pytest.mark.parametrize("tables, inputs", [
    pytest.param({}, [*FIRST, "feedback"], id="the bundled inputs"),
    pytest.param({"implement": {"inputs": ["card"]}}, ["card", "feedback"], id="written inputs"),
])
def test_an_on_fail_target_reads_feedback(tables, inputs):
    flow = a_flow(steps=("explore", "implement", "security_review"),
                  tables={**tables, "security_review": {"prompt": PROMPT, "on_fail": "implement"}})
    assert table_of(composed(flow), "implement")["inputs"] == inputs


def test_a_step_table_an_on_fail_names_is_not_given_feedback():
    flow = a_flow(tables={"lint": {**LINT, "after": "implement"}, "security": {**SECURITY, "on_fail": "lint"}})
    assert table_of(composed(flow), "lint") == {"name": "lint", "step": "run_commands",
                                                "args": {"step_commands": ["ruff check"]}, "gates": ["step_ok"]}


def test_a_spec_after_implement():
    plan = composed(a_flow(steps=("implement", "spec", "review")))
    assert table_of(plan, "implement") == {**BUNDLED["implement"], "inputs": FIRST,
                                           "notes": ["no_plan", "no_spec", "no_plan_hash"]}
    assert table_of(plan, "docs_commit") == {**BUNDLED["docs_commit"], "step": "commit_spec"}
    assert table_of(plan, "review") == {**BUNDLED["review"], "inputs": ["branch", "base_branch", "spec_path", "plan_hash"],
                                        "notes": ["no_plan"]}


def test_a_step_with_its_own_prompt_is_adapted_and_not_told():
    plan = composed(a_flow(remove=QUICK, tables={"implement": {"prompt": PROMPT}}))
    assert table_of(plan, "implement") == {**BUNDLED["implement"], "prompt": PROMPT, "inputs": FIRST}


def test_a_fitted_table_shares_nothing_with_the_bundled_one():
    before = copy.deepcopy(TASK)
    plan = composed(a_flow(remove=["explore", *QUICK]))
    table_of(plan, "review")["inputs"].append("extra")
    table_of(plan, "review")["gates"].append("extra")
    table_of(plan, "implement")["notes"].append("extra")
    table_of(plan, "worktree")["gates"].append("extra")
    assert TASK == before


@pytest.mark.parametrize("checks, flow, name, inputs", [
    pytest.param((), a_flow(remove=QUICK, tables={"implement": {"inputs": ["card"]}}), "implement", ["card"],
                 id="a name no step produces"),
    pytest.param((), a_flow(tables={"implement": {"inputs": ["explore", "plan_hash"]}}), "implement",
                 ["explore", "plan_hash"], id="inputs produced before the step"),
    pytest.param((), a_flow(tables={"security": {**SECURITY, "inputs": ["implement", "spec_path"]}}), "security",
                 ["implement", "spec_path"], id="an earlier step's answer"),
    pytest.param(CHECK_PHASES, a_flow(tables={"fix": {"inputs": ["findings", "branch"]}}), "fix",
                 ["findings", "branch", "feedback"], id="findings after check, and the feedback recheck sends back"),
])
def test_written_inputs_are_kept_as_written(checks, flow, name, inputs):
    table = table_of(composed(flow, checks), name)
    assert table["inputs"] == inputs
    assert "notes" not in table


@pytest.mark.parametrize("checks", [pytest.param((), id="no checker"), pytest.param(CHECK_PHASES, id="a checker")])
@pytest.mark.parametrize("remove", SUBSETS, ids=lambda subset: "remove " + (", ".join(subset) or "nothing"))
def test_verification_is_carried_while_verify_is_there(remove, checks):
    plan = composed(a_flow(remove=remove), checks)
    holders = [table["name"] for table in plan.tables if "verification" in table.get("gates", ())]
    assert holders == ["explore" if "explore" in names_of(plan) else "worktree"]


def expected_gates(name, names):
    gates = list(EVERY_GATE[name].get("gates", []))
    if name == "review" and "docs_commit" not in names:
        gates = ["review_commits" if gate == "review" else gate for gate in gates if gate != "plan_hash"]
    if name == "explore" and "verify" not in names:
        gates.remove("verification")
    if name == "worktree" and "explore" not in names and "verify" in names:
        gates.append("verification")
    return gates


@pytest.mark.parametrize("checks", [pytest.param((), id="no checker"), pytest.param(CHECK_PHASES, id="a checker")])
@pytest.mark.parametrize("verify", [pytest.param(True, id="verify"), pytest.param(False, id="no verify")])
@pytest.mark.parametrize("remove", SUBSETS, ids=lambda subset: "remove " + (", ".join(subset) or "nothing"))
def test_only_the_three_dependent_gates_ever_change(remove, verify, checks):
    plan = composed(a_flow(remove=remove, verify=verify), checks)
    names = names_of(plan)
    assert [table.get("gates", []) for table in plan.tables] == [expected_gates(name, names) for name in names]
```

- [ ] **Step 3: Run them to make sure they fail**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_compose_flow.py`
Expected: many failures, each for the right reason — the six turned cases (an unexpected `_written` key), the
fitting tests (a table still bundled: no `notes`, `review` still gated by `review`/`plan_hash`, `docs_commit` still
`commit_documents`, `explore` still gated by `verification` without `verify`), `test_verification_is_carried_…`
(`assert [] == ['worktree']` when `explore` is removed), `test_only_the_three_dependent_gates_ever_change`, and
`test_a_fitted_table_shares_nothing_with_the_bundled_one` (`KeyError: 'notes'`).
`test_a_step_table_an_on_fail_names_is_not_given_feedback` passes already: it is a guard for `_give_feedback`. No other
test fails.

- [ ] **Step 4: Implement.** Apply each edit to `unlit/modules/workflow/application/logic/compose_flow.py` in turn (each `replace exactly` text occurs once in the file):

**Edit 1 — the import.** In `unlit/modules/workflow/application/logic/compose_flow.py`, replace exactly:

```python
from unlit.modules.workflow.application.logic.flow_rules import INPUT_SOURCES, STEP_NEEDS
from unlit.modules.workflow.application.logic.prompt import INPUT_NAMES
```

with:

```python
from unlit.modules.workflow.application.logic.flow_rules import (
    ABSENT_NOTES,
    GATE_FALLBACKS,
    GATE_NEEDS,
    INPUT_FALLBACKS,
    INPUT_SOURCES,
    STEP_FALLBACKS,
    STEP_NEEDS,
    VERIFICATION_HOME,
)
from unlit.modules.workflow.application.logic.prompt import INPUT_NAMES
```

**Edit 2 — the `_written` sentence of `compose_flow`'s docstring, replaced by the adaptation.** In `unlit/modules/workflow/application/logic/compose_flow.py`, replace exactly:

```python
    bundled `on_fail`) and `_written`, the written keys in the document's order. An empty flow gives `bundled`, with
    `checks` before `verify`, table for table.
```

with:

```python
    bundled `on_fail`). An empty flow gives `bundled`, with `checks` before `verify`, table for table.

    A built-in step then fits the flow. When the repository wrote no `inputs` for it, each bundled input whose
    `INPUT_SOURCES` step is neither the step nor one before it is left out and its `INPUT_FALLBACKS` are resolved the
    same way in its place, none repeated and none the step reads later itself; `notes` lists the `ABSENT_NOTES` name of
    each input left out, in the bundled order, set only when not empty and the repository wrote no `prompt`. Each gate of
    `GATE_NEEDS` whose step is not in the flow becomes its `GATE_FALLBACKS` gate or is dropped; a `STEP_FALLBACKS` step
    word becomes the word of the first missing work step. Then every agent step an `on_fail` names reads `feedback`,
    appended when missing, and when the flow has `verify` and no table holds the gate `verification`, the
    `VERIFICATION_HOME` table gets it. Written `inputs` are kept as written.
```

**Edit 3 — the end of `compose_flow`.** In `unlit/modules/workflow/application/logic/compose_flow.py`, replace exactly:

```python
    tables = tuple(_table(name, flow, work, by_name) for name in names)
    return FlowPlan(tables, left_out, () if flow.verify else (_NO_VERIFY,)), ()
```

with:

```python
    tables = [_table(name, flow, names, by_name) for name in names]
    _give_feedback(tables)
    _carry_verification(tables, names)
    return FlowPlan(tuple(tables), left_out, () if flow.verify else (_NO_VERIFY,)), ()
```

**Edit 4 — `_table` and the start of `_own`; the fitting helpers between them.** In `unlit/modules/workflow/application/logic/compose_flow.py`, replace exactly:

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
```

with:

```python
def _table(name: str, flow: Flow, names: list[str], by_name: Mapping[str, Mapping[str, object]]) -> dict[str, Any]:
    """The phase table of the step `name`, given the composed `names`: an own step's in the engine's grammar; any other
    its bundled table as a new dict, `check` skipping to `mark_done` when the flow has no `verify`, with the flow's table
    of it laid over it, fitted to the flow."""
    if name not in by_name:
        return _own(name, flow.tables[name], names)
    table = _fresh(by_name[name])
    if name == "check" and not flow.verify:
        table["skip_to"] = "mark_done"
    written = flow.tables.get(name, {})
    _lay_over(table, written)
    _fit(table, written, names)
    return table


def _fit(table: dict[str, Any], written: Mapping[str, Any], names: list[str]) -> None:
    """Fit a built-in `table` to the composed `names`: its inputs, unless `written` has `inputs`, with the `notes` of
    the inputs it lost unless `written` has `prompt`; its gates; its step word."""
    name = str(table["name"])
    if "inputs" in table and "inputs" not in written:
        inputs, notes = _fitted_inputs(name, table["inputs"], names[:names.index(name)])
        table["inputs"] = inputs
        if notes and "prompt" not in written:
            table["notes"] = notes
    if "gates" in table:
        fitted = [_fitted_gate(gate, names) for gate in table["gates"]]
        table["gates"] = [gate for gate in fitted if gate is not None]
    words = STEP_FALLBACKS.get(str(table.get("step")), {})
    missing = next((step for step in words if step not in names), None)
    if missing is not None:
        table["step"] = words[missing]


def _fitted_inputs(name: str, inputs: Sequence[str], before: Sequence[str]) -> tuple[list[str], list[str]]:
    """The bundled `inputs` of the step `name` fitted to the steps `before` it, and the `ABSENT_NOTES` names of those
    left out, in the bundled order."""
    kept: list[str] = []
    notes: list[str] = []
    for at, entry in enumerate(inputs):
        if not _produced(entry, name, before) and entry in ABSENT_NOTES:
            notes.append(ABSENT_NOTES[entry])
        _resolve(entry, name, before, kept, inputs[at + 1:])
    return kept, notes


def _resolve(entry: str, name: str, before: Sequence[str], kept: list[str], later: Sequence[str]) -> None:
    """Append `entry` to `kept` when the step `name` can read it and it is not there yet; else resolve each of its
    `INPUT_FALLBACKS` the same way, in place, except one in `later`."""
    if entry in kept:
        return
    if _produced(entry, name, before):
        kept.append(entry)
        return
    for fallback in INPUT_FALLBACKS.get(entry, ()):
        if fallback not in later:
            _resolve(fallback, name, before, kept, later)


def _fitted_gate(gate: str, names: Sequence[str]) -> str | None:
    """`gate` when it reads no step of `GATE_NEEDS` or that step is in `names`; else its `GATE_FALLBACKS` gate, or
    `None` for a gate with none."""
    if gate not in GATE_NEEDS or GATE_NEEDS[gate] in names:
        return gate
    return GATE_FALLBACKS.get(gate)


def _give_feedback(tables: Sequence[dict[str, Any]]) -> None:
    """Append `feedback` to the inputs of each agent table (one with `role`) that an `on_fail` of `tables` names and
    that does not read it yet."""
    targets = {table["on_fail"]["phase"] for table in tables if "on_fail" in table}
    for table in tables:
        if "role" in table and table["name"] in targets and "feedback" not in table.get("inputs", ()):
            table["inputs"] = [*table.get("inputs", ()), "feedback"]


def _carry_verification(tables: Sequence[dict[str, Any]], names: Sequence[str]) -> None:
    """Give the `VERIFICATION_HOME` table the gate `verification` when `verify` is in `names` and no table holds it."""
    if "verify" not in names or any("verification" in table.get("gates", ()) for table in tables):
        return
    home = next(table for table in tables if table["name"] == VERIFICATION_HOME)
    home["gates"] = [*home.get("gates", ()), "verification"]


def _own(name: str, written: Mapping[str, Any], names: list[str]) -> dict[str, Any]:
```

**Edit 5 — `_own`'s call of `_default_inputs`.** In `unlit/modules/workflow/application/logic/compose_flow.py`, replace exactly:

```python
        inputs = list(written["inputs"]) if "inputs" in written else _default_inputs(name, work)
```

with:

```python
        inputs = list(written["inputs"]) if "inputs" in written else _default_inputs(name, names)
```

**Edit 6 — `_default_inputs`.** In `unlit/modules/workflow/application/logic/compose_flow.py`, replace exactly:

```python
def _default_inputs(name: str, work: list[str]) -> list[str]:
    """An own agent step's inputs when it writes none: `card`, `parent_story`, `branch`, `base_branch`, then `spec_path`
    and `plan_path` when `spec` and `plan` come before it in `work`, then `feedback`."""
    before = work[:work.index(name)]
```

with:

```python
def _default_inputs(name: str, names: list[str]) -> list[str]:
    """An own agent step's inputs when it writes none: `card`, `parent_story`, `branch`, `base_branch`, then `spec_path`
    and `plan_path` when `spec` and `plan` come before it in `names`, then `feedback`."""
    before = names[:names.index(name)]
```

**Edit 7 — `_lay_over`'s docstring.** In `unlit/modules/workflow/application/logic/compose_flow.py`, replace exactly:

```python
    the written value; then record the written keys, in order, as `_written`."""
```

with:

```python
    the written value."""
```

**Edit 8 — the last line of `_lay_over`, removed.** In `unlit/modules/workflow/application/logic/compose_flow.py`, replace exactly:

```python
        table["on_fail"] = {**table["on_fail"], "max_loops": written["max_loops"]}
    table["_written"] = tuple(written)
```

with:

```python
        table["on_fail"] = {**table["on_fail"], "max_loops": written["max_loops"]}
```

After these edits, `grep -n _written unlit/modules/workflow/application/logic/compose_flow.py` prints nothing.

- [ ] **Step 5: Run the tests and make sure they pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_flow_rules.py tests/modules/workflow/application/logic/test_compose_flow.py`
Expected: all pass (1107 at the time of writing).

- [ ] **Step 6: Run the three gates**

```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: all green (15288 passed at the time of writing; `pytest -q` takes about 2.5 minutes — run it with a
`timeout 900`).

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/application/logic/compose_flow.py tests/modules/workflow/application/logic/test_compose_flow.py
git commit -F - <<'EOF'
workflow: a built-in step adapts to its flow

Where the card and the code differ, the code wins:
- registry_names.py holds only GATES, PREDICATES and RESULTS, so the rules'
  test checks inputs against prompt.INPUT_NAMES, steps against the names of
  TASK and CHECK_PHASES (findings is produced by check), and the step words
  commit_plan and commit_spec as the literal pair (their registration is
  pinned by test_docs_commit_service.py).
- INPUT_PRODUCERS has no producer for explore, so INPUT_SOURCES names it;
  DOCUMENT_INPUTS lives in document_paths.py. Both are logic modules.
- STEP_FALLBACKS, named in the card's bullet, is a seventh constant of
  flow_rules.py.
- notes is a key read_phase already accepts on an agent table.
EOF
```

---

## Self-review against the spec

- **4.1 constants:** Task 1, exact values and the name checks of 6.1.
- **4.2 point 1 (inputs, notes, own prompt):** Task 3 `_fit`/`_fitted_inputs`/`_resolve`; tests the quick flow, no
  `explore`, no `spec`, no `plan`, spec after implement, own prompt.
- **4.2 point 2 (gates):** `_fitted_gate`; `test_only_the_three_dependent_gates_ever_change`, quick flow, no verify.
- **4.2 point 3 (step word):** `_fit`; no `spec` → `commit_plan`, no `plan` and spec after implement → `commit_spec`.
- **4.2 point 4 (feedback, written inputs too, not a step table):** `_give_feedback`; `test_an_on_fail_target_reads_feedback`
  (both cases), the turned test, `test_a_step_table_an_on_fail_names_is_not_given_feedback`, the `fix` case.
- **4.2 point 5 (verification):** `_carry_verification`; `test_verification_is_carried_while_verify_is_there`, no
  `explore`.
- **4.2 point 6 (`_written` gone), fresh copies:** Task 3 edits 7–8; the existing `test_an_empty_flow_is_the_bundled_tables`
  line, the turned test, `test_a_fitted_table_shares_nothing_with_the_bundled_one`.
- **4.2 table rows:** every row has an exact assertion (empty: the existing test; `verify = false`; spec section 1 flow).
- **4.3 refusal, messages, order of problems, `_bookkept` not raising, own step with no `inputs` unjudged:** Task 2;
  the own-step default is untouched (`_input_problems` reads `written.get("inputs", ())`).
- **4.4 docstrings:** Task 2 edit 3, Task 3 edits 2, 4, 7; every new helper has a contract docstring; no `#` comment.
- **6.3 / no other test changes:** only the turned test is edited; every other new test is appended. Four test names
  beyond the spec's list (`test_written_inputs_are_kept_as_written`, `test_the_inputs_of_a_table_not_in_the_flow_are_not_judged`,
  `test_a_step_table_an_on_fail_names_is_not_given_feedback`, `test_a_fitted_table_shares_nothing_with_the_bundled_one`)
  carry the accepted examples of 4.3 and the Review Focus; the accepted examples were split out of
  `test_written_inputs_are_judged_as_written` so neither test needs a branch.
- **Verified:** the code and tests of this plan were applied to the branch tip `9e038ee2` task by task in a scratch
  run; each RED and GREEN above was observed, `ruff` and `xarch check --strict` were clean, the full suite passed, and
  the scratch changes were reverted.
<!-- task-pipeline: validated -->
