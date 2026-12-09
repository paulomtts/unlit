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
