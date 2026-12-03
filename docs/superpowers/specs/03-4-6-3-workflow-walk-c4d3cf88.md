# 03.4.6.3 workflow: walk, the subtask context and binding arguments

Card `c4d3cf88`, story S6 (the runtime) of phase 03 milestone 4. The third of the story's eight cards; it follows
`da7f6748` (03.4.6.2, the thread bridge) and precedes `ce03275f` (03.4.6.4, walk: gates and one step).

Parent designs, read first:

- `docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` (the **milestone design**). Sections 3
  to 7 (l. 50-136) bind this card. In particular: §2, l. 35 (`runtime/... walk ...` is brought over); §3, l. 55-57
  ("binding a phase's arguments" is a pure rule, `application/logic/` or `domain/`); §3, l. 69-72 (what lives below
  `pygents`, "binding arguments, evaluating gates, running one step, recording a phase", is `application/`); §3,
  l. 74-75 (a port lands in the card whose code first uses it); §6, l. 123-124 (a defect is fixed and recorded);
  §7, l. 126-136 (how the tests come over; one map per `am` test file; findings end with their closing).
- `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (the **phase design**): §5, l. 95-120 (the engine
  speaks as `unlit`); §6, l. 121-163, and its row for the shared `kernel/` (l. 148: "only what two or more modules
  need"); §7, l. 164 onwards.
- `CLAUDE.md`, `AGENTS.md`, `docs/project/testing.md`, `docs/project/engine-test-map/README.md` (l. 1-30, the map
  format), `docs/project/engine-test-map/test_dag.md` (l. 13-49, where `slugify` and `task_stem` live today),
  `docs/project/engine-test-map/test_prompt.md` (Finding 4, l. 19-22).

The `am` source is the pinned checkout `/home/mtts/Code/agent-manager-pin` (commit `74cc2a0`):
`src/agent_manager/runtime/walk.py` lines 1-330, and the test file `tests/runtime/test_walk.py` (30 test functions).
Read them; never edit them, never import them.

## 1. What this card delivers

Much of `walk.py` l. 1-330 is already in `unlit` (§2). What is still missing, and what this card brings:

1. `subtask_context`: the starting binding table for one subtask's phases
   (`unlit/modules/workflow/application/logic/subtask_context.py`), with the read-only record it reads,
   `SubtaskFacts` (`unlit/modules/workflow/domain/subtask.py`).
2. `document_paths`: `spec_path` / `plan_path` for a whole subtask, computed from the workflow's `writes:` templates
   and the card (`unlit/modules/workflow/application/logic/document_paths.py`); `am`'s private `_document_paths`,
   `_writing_phase` and `_DOCUMENT_INPUTS`.
3. `SubtaskSummary`: what the walk did to one subtask (`unlit/modules/workflow/domain/subtask_summary.py`).
4. `slugify` and `task_stem` move from `runs` to `kernel/logic/`, because `workflow` now needs `task_stem` too (§4.4).
5. Test additions to `test_gate_evaluation.py` so every `evaluate_gates` test of `test_walk.py` has an `unlit` proof
   (§6.4).
6. The map `docs/project/engine-test-map/test_walk.md` for the whole `am` file (§7), and the map edits of §7.2.

## 2. Already in `unlit` (reused, not redone)

| `am` (`walk.py` line) | `unlit` place | brought by |
|---|---|---|
| `RESERVED_CONTEXT_KEYS` (41-53) | `unlit/modules/workflow/domain/gate_verdict.py` | card `d0d50a8e` (the agent runner needed it) |
| `bind_arguments` (169-218), `gate_values` (304-321) | `unlit/modules/workflow/application/logic/binding.py`, tests `tests/modules/workflow/application/logic/test_binding.py` | same |
| `GateVerdict` (283-301) | `unlit/modules/workflow/domain/gate_verdict.py` | same |
| `evaluate_gates` (333-395, just past this card's half) | `GateEvaluationService.evaluate`, `unlit/modules/workflow/application/services/gate_evaluation.py`, tests `tests/modules/workflow/application/services/test_gate_evaluation.py` | same |
| `EngineError` (`runtime/errors.py`) | `unlit/modules/workflow/domain/errors.py:29` | milestone 1 |
| `prompt.expand_writes` | `expand_writes(template, stem, *, phase, input_name)`, `unlit/modules/workflow/application/logic/writes_path.py` | card `d461183c` |
| `Workflow`, `Step`, `AgentPhase` | `unlit/modules/workflow/domain/phases.py` | milestone 1 |
| `models.Card` | `Card`, `unlit/modules/workflow/domain/board.py:6` | card of S3 |

None of these change, except the docstring of `RESERVED_CONTEXT_KEYS` (§4.5).

## 3. Out of scope

- **The rest of `walk.py`**: `_utcnow`, `Clock`, `AgentPhaseRunner` (l. 221-238), `_Outcome`, `_GateFailed`
  (l. 264-280), and from l. 328 on `_label`, `_skip_target`, `_with_log_dir`, `_with_run_id`, `run_one_step`,
  `_render_error`, `_record_phase`, `_record_subtask_status`, `_escalate`, `_stop`. Card `ce03275f` (03.4.6.4) brings them and replaces the `left` rows this card writes for
  their tests (§7.1).
- **The engine** that calls `subtask_context` and `document_paths` and fills a `SubtaskSummary`
  (`run_subtask`, card `e12a99f9`, 03.4.6.7; its loop, card `6215a331`, 03.4.6.8), the checkpoint hooks (03.4.6.5)
  and compile (03.4.6.6). After this card `subtask_context`, `document_paths` and `SubtaskSummary` have no caller
  outside tests.
- **`am`'s `tests/test_engine.py`** tests of `subtask_context`, `_document_paths` and `SubtaskSummary`
  (`test_subtask_context_renames_the_model_fields_the_steps_ask_for:73`,
  `test_the_cards_land_under_the_details_keys_and_leave_the_id_string_alone:89`,
  `test_the_new_context_keys_are_reserved_against_a_same_named_phase:104`,
  `test_the_base_branch_alias_is_the_same_string_the_steps_bind_as_base:115`,
  `test_bind_arguments_passes_only_the_parameters_the_callable_declares:121`,
  `test_document_paths_are_bound_from_the_writes_templates:1481`,
  `test_a_document_path_input_with_no_writing_phase_is_a_named_error:1499`,
  `test_a_document_path_input_with_no_card_is_a_named_error:1520`, `test_a_subtask_summary_may_report_stopped:2327`).
  `test_engine.py` has no map yet; the card that writes `test_engine.md` maps those rows onto this card's tests
  (§6 names which `unlit` test proves each). This card writes no `test_engine.md`. The tests of §6 are written so
  they can be named there: same data as `am` (`CARD`, `PARENT`, `SPEC_PATH`, `PLAN_PATH` of `am`
  `tests/test_engine.py:45-70`).
- **No port, no service, no adapter, no fake.** Everything here is pure; no Protocol is added to
  `application/ports/` (milestone design l. 74-75). `SubtaskFacts` is a `domain/` Protocol describing a value, as
  `PromptPhase` and `ResultSchema` in `unlit/modules/workflow/domain/prompt.py` are; it is not a port.
- **No controller or `contract/` change**; nothing is wired into `cli/`.
- **No step seam replay**: this card brings no step (`steps.json` has no `walk` call), so no `steps_seam_*.md`.
- **Milestone 4's section of the map README** is story S7's (`b71967cd`); `test_walk.md` is not added to any README
  table. The README's numbered finding 36 is edited (§7.2) because this card closes it.

## 4. Behaviour

### 4.1 `SubtaskFacts` (`unlit/modules/workflow/domain/subtask.py`)

A `typing.Protocol` with four read-only properties: `card_id: str`, `branch: str`, `base_branch: str`,
`worktree_path: Path | None`. Docstring (contract only): the facts of one subtask the walk binds from. `runs`'
`SubtaskRun` (`unlit/modules/runs/domain/models.py:86`) satisfies it structurally; `workflow` never imports it
(a module reaches another only through its `contract/`, and `application/logic/` may import no other module at all).

### 4.2 `subtask_context` (`unlit/modules/workflow/application/logic/subtask_context.py`)

```python
def subtask_context(
    subtask: SubtaskFacts,
    repo_dir: Path,
    commands: Sequence[str] = (),
    *,
    card: Card | None = None,
    parent_story: Card | None = None,
) -> dict[str, Any]
```

Returns a new dict with exactly these nine keys, in this order:

| key | value |
|---|---|
| `card` | `subtask.card_id` (the bare id string, never the `Card`) |
| `card_details` | `card`, the same object, or `None` |
| `parent_story_details` | `parent_story`, the same object, or `None` |
| `branch` | `subtask.branch` |
| `base` | `subtask.base_branch` |
| `base_branch` | `subtask.base_branch` (the same string under a second key) |
| `worktree` | `subtask.worktree_path` (may be `None`) |
| `repo_dir` | `repo_dir` |
| `commands` | `list(commands)`: a new list, so changing it changes neither the caller's sequence nor a second call's table |

It sets neither `spec_path` nor `plan_path`, reads nothing and raises nothing. Every key is one of
`RESERVED_CONTEXT_KEYS`. Docstring: the keys are the step parameters' names (`base`, `worktree`), not the record's
field names; `base_branch` duplicates `base` for gates that bind that name; the full cards sit under the `_details`
keys, the id under `card`. No mention of `am`, `TASK` arguments or history.

### 4.3 `document_paths` (`unlit/modules/workflow/application/logic/document_paths.py`)

```python
def document_paths(workflow: Workflow, card: Card | None) -> dict[str, str]
```

A private table `_DOCUMENT_INPUTS = {"spec_path": "spec", "plan_path": "plan"}`: which phase's `writes:` template
each document-path input comes from, keyed on the phase **name**.

1. `declared` is the set of input names, over every `AgentPhase` of `workflow.phases` (a `Step` has no inputs), that
   are keys of `_DOCUMENT_INPUTS`. When it is empty, the result is `{}` and `card` is not read (a `None` card is
   fine).
2. For each declared name **in sorted order** (`plan_path` before `spec_path`):
   1. The writing phase is the first phase of `workflow.phases` whose name is `_DOCUMENT_INPUTS[name]`. When there is
      none, or it is a `Step`, or it is an `AgentPhase` whose `writes` is `None`, raise
      `EngineError(reason, parameter=name)` with **no** `phase`, the reason exactly:
      `f"is declared as an input, but this workflow has no agent phase named {phase_name!r} with a `writes:` template to take the path from (phases: {', '.join(workflow.phase_names)})"`
      (with literal backticks around `writes:`, as `am` `walk.py:159-165`).
   2. When `card` is `None`, raise `EngineError(reason, phase=<writing phase name>, parameter=name)`, the reason
      exactly:
      `f"is declared as an input, but no card was supplied to expand {source.writes!r} (the stem comes from the card's id and title)"`
      (`am` `walk.py:141-148`).
   3. Otherwise the path is `expand_writes(source.writes, task_stem(card), phase=source.name, input_name=name)`.
      `expand_writes`' own `EngineError`s (an unknown placeholder, a path leaving the worktree) and `task_stem`'s
      `ValueError("not a card id: ...")` for a card whose id is not a card id propagate unchanged.
3. Returns `{name: path}` for the declared names only (a workflow declaring only `spec_path` gets only `spec_path`).

Order of checks matters and is pinned: the missing writing phase is found before the missing card, and the names are
processed in sorted order, so a workflow that declares both with neither writing phase fails naming `plan_path`.

Docstring (contract only): the paths are computed once for the whole subtask from the workflow and the card, not
when the writing phase runs; the errors above.

### 4.4 `slugify` and `task_stem` move to `kernel/logic/`

`workflow` must compute `task_stem(card)` and may not import `runs`' logic; `kernel/logic/` is the place for "a rule
two modules need" (`uv run xarch where unlit/kernel/logic/task_stem.py`; phase design l. 148). The precedent is
`short_id` (commit `d652632`, card `b0619ec5`). A move, nothing changes in behaviour or docstring:

- `unlit/modules/runs/application/logic/slugify.py` → `unlit/kernel/logic/slugify.py` (whole file).
- `_field` and `task_stem` leave `unlit/modules/runs/application/logic/task_branch.py` for
  `unlit/kernel/logic/task_stem.py` (`_field` stays private there). `task_branch` stays in `runs` and imports
  `task_stem` from `unlit.kernel.logic.task_stem`. Every importer is updated (`grep -rn "slugify\|task_stem" unlit
  tests`); no re-export is left behind in `runs`.
- Tests: `tests/modules/runs/application/logic/test_slugify.py` → `tests/kernel/logic/test_slugify.py` (only its
  import changes). From `tests/modules/runs/application/logic/test_task_branch.py`, the three tests that call only
  `task_stem` (`test_task_stem_is_slug_then_short_id_so_the_id_is_a_stable_suffix`,
  `test_task_stem_of_an_unslugifiable_title_is_the_bare_short_id`,
  `test_task_stem_of_a_card_with_no_title_field_at_all_is_the_bare_short_id`) move unchanged to
  `tests/kernel/logic/test_task_stem.py` (with the `CARD` and `ACard` they need). The two that also call
  `task_branch` (`test_task_stem_accepts_an_attribute_bearing_card_as_well_as_a_mapping`,
  `test_task_stem_propagates_the_short_id_error_for_a_missing_or_bad_id`) and `test_task_branch_prefixes_the_stem`
  stay in `test_task_branch.py`, importing `task_stem` from `kernel`. No assertion changes.
- `docs/project/engine-test-map/test_dag.md`: the "Where each name went" rows for `slugify` (l. 19) and `task_stem`
  (l. 20) name the new places (the reason: in `kernel/logic/` since `workflow` needs `task_stem` too, card
  `c4d3cf88`; `task_branch` stays in `runs`); the test rows l. 35-45 and 48 name the moved files.

### 4.5 `RESERVED_CONTEXT_KEYS` docstring

Becomes: the context keys the engine owns; `subtask_context` sets all but `spec_path` and `plan_path`, which
`document_paths` sets; a phase named after one does not bind its result under its own name. The tuple is unchanged.

### 4.6 `SubtaskSummary` (`unlit/modules/workflow/domain/subtask_summary.py`)

```python
SubtaskStatus = Literal["done", "escalated", "stopped"]

@dataclass
class SubtaskSummary:
    status: SubtaskStatus = "done"
    results: dict[str, Any] = field(default_factory=dict)
    skipped: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    failed_phase: str | None = None
    detail: str | None = None
    before_phase: str | None = None
    resumed_at: str | None = None
```

Mutable (not frozen): the walk fills it in place. Each instance gets its own new `results`, `skipped` and `warnings`.
Equality is field by field (dataclass default). Docstrings (contract only): the summary is returned, not raised, so a
caller can tell a clean `done` from one carrying warnings; `before_phase` is the phase a `stopped` subtask would have
run next, else `None`; `resumed_at` is the phase a resumed walk continued at, `None` for a fresh walk or a resume that
started over. No mention of `runtime.engine` or `_stop`.

## 5. Deviations

None. Nothing `am` does changes: the layout changes (a Protocol for the subtask record, `task_stem` in `kernel/logic/`,
the stem computed by the caller of `expand_writes`), the behaviour does not. Two things looked at and kept:

- `_writing_phase`'s `EngineError` carries no `phase`: the phase it would name does not exist. Kept.
- A card whose id is not a card id fails with `task_stem`'s `ValueError`, not an `EngineError`, as in `am`. Kept.

`docs/project/engine-deviations.md` is not edited.

## 6. Tests

All unit tier (`docs/project/testing.md`: no I/O, no clock, no fakes). Names are suggestions; the meaning is fixed.
Shared data, copied from `am` `tests/test_engine.py:45-70`: `REPO = Path("/repo")`; a frozen dataclass `Subtask`
(fields `card_id`, `branch`, `base_branch`, `worktree_path`) built as `card_id="ed77a917"`,
`branch="m1/task-ed77a917"`, `base_branch="m1/story-base"`,
`worktree_path=Path("/repo/.claude/worktrees/m1/task-ed77a917")`; `CARD = Card(id="968fba15-0971-456a-ae9f-57ff2210f0ce",
title="Resolve phase inputs", status="todo", parent_id="2143808b-b236-4cf9-b172-53809bdbc1a1")`;
`PARENT = Card(id="2143808b-b236-4cf9-b172-53809bdbc1a1", title="The workflow document and the engine",
status="in_progress")`; `SPEC_PATH = "docs/superpowers/specs/resolve-phase-inputs-968fba15.md"`,
`PLAN_PATH = "docs/superpowers/plans/resolve-phase-inputs-968fba15.md"`.

### 6.1 `tests/modules/workflow/application/logic/test_subtask_context.py`

- `test_subtask_context_renames_the_record_fields_the_steps_ask_for`: with `["uv run pytest"]`, the whole dict equals
  the nine-key table of §4.2 (`card == "ed77a917"`, the `_details` keys `None`, `worktree` the path, `commands ==
  ["uv run pytest"]`), and its keys in order are the nine of §4.2.
- `test_the_cards_land_under_the_details_keys_and_leave_the_id_string_alone`: with `card=CARD, parent_story=PARENT`,
  `context["card"] == "ed77a917"`, `context["card_details"] is CARD`, `context["parent_story_details"] is PARENT`.
- `test_the_base_branch_alias_is_the_same_string_the_steps_bind_as_base`: `context["base_branch"] ==
  context["base"] == "m1/story-base"`.
- `test_a_subtask_with_no_worktree_yet_binds_none` (added): `worktree_path=None` gives `context["worktree"] is None`.
- `test_commands_default_to_an_empty_list_of_the_tables_own` (added): no `commands` gives `[]`; given a tuple
  `("a", "b")` the value is the list `["a", "b"]`; appending to one table's `commands` leaves the caller's list and a
  second call's table unchanged.
- `test_every_key_the_engine_sets_is_reserved` (added): the keys of `subtask_context(...)` plus `"spec_path"` and
  `"plan_path"` equal `set(RESERVED_CONTEXT_KEYS)` exactly; this pins that the two lists cannot drift (and proves
  `am`'s `test_the_new_context_keys_are_reserved_against_a_same_named_phase`).
- `test_a_step_binds_only_its_own_parameters_out_of_the_context` (added, proves `am`'s
  `test_bind_arguments_passes_only_the_parameters_the_callable_declares`): `bind_arguments(step, subtask_context(...),
  phase="worktree", function="worktree.ensure")` for `def step(branch, repo_dir)` is
  `{"branch": "m1/task-ed77a917", "repo_dir": REPO}`.

### 6.2 `tests/modules/workflow/application/logic/test_document_paths.py`

Workflows built in the test from `AgentPhase` and `Step` (`AgentPhase(name, role, inputs, None, writes=...)`), as
`am`'s `DOCUMENT_PATHS` does: `spec` (writes `docs/superpowers/specs/{stem}.md`), `plan` (writes
`docs/superpowers/plans/{stem}.md`), `implement` (inputs `("spec_path", "plan_path")`), a `Step("after", ...)`.

- `test_document_paths_are_expanded_from_the_writes_templates`: `== {"spec_path": SPEC_PATH, "plan_path": PLAN_PATH}`
  (this is the proof that the stem is `task_stem(card)`; it closes `test_prompt.md` Finding 4).
- `test_only_the_declared_document_inputs_are_computed` (table): a workflow whose agent phases declare only
  `spec_path` gives only `spec_path`; one declaring neither gives `{}`, also with `card=None`; one where only a phase
  that has no `writes` declares them still computes them (the declaring phase is not the writing phase).
- `test_document_paths_refuses` (table, each asserting `(phase, function, parameter, reason)` of the `EngineError`
  exactly, `function` always `None`):
  - no phase named `plan` and `plan_path` declared → `(None, None, "plan_path", "is declared as an input, but this
    workflow has no agent phase named 'plan' with a `writes:` template to take the path from (phases: implement)")`;
  - `plan` is a `Step` → same reason with that workflow's phase list;
  - `plan` is an `AgentPhase` with `writes=None` → same;
  - the writing phases exist and `card=None` → `("plan", None, "plan_path", "is declared as an input, but no card
    was supplied to expand 'docs/superpowers/plans/{stem}.md' (the stem comes from the card's id and title)")`
    (sorted order: `plan_path` first);
  - both declared, neither writing phase present → names `plan_path` (sorted order);
  - `spec` missing and `card=None` → the missing-phase reason, not the missing-card one (order of checks).
- `test_an_expand_writes_refusal_propagates` (added): `spec` writes `/abs/{stem}.md` → `EngineError` with
  `phase == "spec"`, `parameter == "spec_path"` (from `expand_writes`).
- `test_a_card_whose_id_is_not_a_card_id_raises_value_error` (added): `Card(id="nope", title="x", status="todo")` →
  `ValueError` matching `"not a card id"`.

### 6.3 `tests/modules/workflow/domain/test_subtask_summary.py`

- `test_a_new_summary_is_a_clean_done` (added): defaults are `"done"`, `{}`, `[]`, `[]`, and four `None`s.
- `test_each_summary_has_its_own_lists` (added): appending to one summary's `warnings`/`skipped` and setting a key in
  its `results` leaves a second new summary empty.
- `test_a_subtask_summary_may_report_stopped` (proves `am`'s `test_engine.py:2327`):
  `typing.get_args(typing.get_type_hints(SubtaskSummary)["status"]) == ("done", "escalated", "stopped")`.
- `test_summaries_compare_by_value` (added): two summaries built with the same fields are equal; differing
  `before_phase` makes them unequal.

### 6.4 `tests/modules/workflow/application/services/test_gate_evaluation.py` (additions only)

The existing tests stay as they are. Added, so that every `evaluate_gates` test of `am` `test_walk.py` has a proof:

- Two new `pytest.param` rows of `test_evaluate_gates`:
  - `id="an empty mapping fails with an empty message"`: a gate `empty(result)` returning `{}` →
    `("fail", {"gate": "empty", "verdict": {}, "message": "phase 'explore' gate 'empty' failed: "}, [])`.
  - `id="a warn key wins over the other keys"`: a gate `mixed(result)` returning `{"warn": "soft", "blocked": "x"}` →
    `("warn", {"warnings": ["phase 'explore' gate 'mixed' warned: soft"]}, ["phase 'explore' gate 'mixed' warned: soft"])`.
- `test_every_gate_runs_in_order_and_earlier_warnings_stay`: gates `first(result)` (records, returns `None`),
  `cautious(result)` (records, returns `{"warn": "coverage dipped"}`) and `second(card)` (records, returns `None`),
  values `{"result": {}, "card": "c1"}`, `warnings = ["earlier"]`: the calls were `["first", "cautious", "second"]`,
  the verdict is `warn` with only this pass's message, and `warnings == ["earlier", "phase 'explore' gate 'cautious'
  warned: coverage dipped"]`.
- `test_a_broken_verdict_carries_the_gates_own_exception`: a gate raising a `ValueError` object `boom` gives a
  `broken` verdict whose `detail["error"] is boom`.

## 7. Test maps

### 7.1 New: `docs/project/engine-test-map/test_walk.md`

In the style of `test_bridge.md` / `test_state.md`: `Source:` line (`am` at `74cc2a0`, `tests/runtime/test_walk.py`,
which tests `src/agent_manager/runtime/walk.py`; card `c4d3cf88`; rows of `run_one_step` are card `ce03275f`'s),
`## Findings`, `## Where each name went`, `## Tests` (columns `am test | verdict | unlit test | note`, the `am` test as
`name:line`, aliases declared as `` `X` is `tests/...py` ``), `## Added`. One row per test function (30). Aliases:
`G` is `tests/modules/workflow/application/services/test_gate_evaluation.py`; `B` is
`tests/modules/workflow/application/logic/test_binding.py`.

**Where each name went** (all of `walk.py`): `RESERVED_CONTEXT_KEYS`, `GateVerdict` → `domain/gate_verdict.py`;
`bind_arguments`, `gate_values` → `application/logic/binding.py`; `subtask_context` →
`application/logic/subtask_context.py`, its `models.SubtaskRun` parameter → the `SubtaskFacts` Protocol,
`domain/subtask.py`; `_DOCUMENT_INPUTS`, `_document_paths`, `_writing_phase` → `application/logic/document_paths.py`
(public `document_paths`); `SubtaskSummary` → `domain/subtask_summary.py`; `evaluate_gates` →
`GateEvaluationService.evaluate`; `_gate_values` → not carried (Finding 3); the second half's names
(`_utcnow`, `Clock`, `AgentPhaseRunner`, `_Outcome`, `_GateFailed`, `_label`, `_skip_target`, `_with_log_dir`,
`_with_run_id`, `run_one_step`, `_render_error`, `_record_phase`, `_record_subtask_status`, `_escalate`, `_stop`) →
card 03.4.6.4, which replaces this line.

**Rows:**

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_importing_the_module_loads_no_pygents:41` | `left` | — | held by `xarch check --strict` (`pygents-only-in-workflow`), not a test (Finding 2) |
| `test_run_one_step_records_a_raising_gate_as_failed_with_the_error_text:107` | `left` | — | card 03.4.6.4 |
| `test_run_one_step_lets_a_busy_store_error_from_the_step_propagate:128` | `left` | — | card 03.4.6.4 |
| `test_run_one_step_records_a_non_mapping_gate_as_failed_engine_error:141` | `left` | — | card 03.4.6.4 |
| `test_run_one_step_keeps_earlier_warnings_when_a_later_gate_breaks:159` | `left` | — | card 03.4.6.4 |
| `test_gate_values_is_public_and_the_private_name_still_resolves:185` | reshaped | `B::test_gate_values[the result is under result and the phase name]` | the private alias is not carried (Finding 3) |
| `test_evaluate_gates_passes_when_every_gate_returns_none:194` | reshaped | `G::test_evaluate_gates[a gate returning None passes]`, `G::test_every_gate_runs_in_order_and_earlier_warnings_stay` | |
| `test_evaluate_gates_warns_and_keeps_going_after_a_warning_gate:214` | reshaped | `G::test_evaluate_gates[a warning is appended once and warns]`, `G::test_every_gate_runs_in_order_and_earlier_warnings_stay` | |
| `test_evaluate_gates_fails_at_the_first_failing_mapping_and_stops:235` | reshaped | `G::test_evaluate_gates[a failing mapping fails with its sorted message]`, `G::test_evaluate_gates[a failure stops the later gates]` | driven through an `AgentPhase` in both |
| `test_evaluate_gates_reports_a_raising_gate_as_broken:258` | reshaped | `G::test_evaluate_gates[a raising gate is broken]`, `G::test_a_broken_verdict_carries_the_gates_own_exception` | |
| `test_evaluate_gates_reports_a_non_mapping_gate_as_broken:277` | reshaped | `G::test_evaluate_gates[a str is broken as not a mapping]`, `G::test_evaluate_gates[an empty list is broken as not a mapping]` | a `str` and a `list` instead of an `int`; the whole message is compared |
| `test_evaluate_gates_lets_a_binding_failure_propagate:301` | moved | `G::test_an_unbindable_gate_propagates` | |
| `test_evaluate_gates_fails_an_empty_mapping:315` | reshaped | `G::test_evaluate_gates[an empty mapping fails with an empty message]` | |
| `test_evaluate_gates_lets_warn_win_over_other_keys:327` | reshaped | `G::test_evaluate_gates[a warn key wins over the other keys]` | |
| `test_evaluate_gates_does_not_swallow_a_base_exception:341` | moved | `G::test_a_control_flow_signal_is_not_caught` | |
| `test_run_one_step_records_a_fail_verdict_with_its_message:354` | `left` | — | card 03.4.6.4 |
| `test_run_one_step_sends_a_broken_verdict_through_the_catch_all:371` | `left` | — | card 03.4.6.4 |
| `test_a_reserved_key_is_not_overwritten_by_a_same_named_phase:390` | reshaped | `B::test_gate_values[a reserved phase name keeps the context's value]`, `tests/modules/workflow/application/logic/test_subtask_context.py::test_every_key_the_engine_sets_is_reserved` | |
| `test_a_callable_gate_without_a_name_is_named_by_its_repr:402` | reshaped | `G::test_evaluate_gates[a gate with no name is named by its repr]` | an instance with `__call__` instead of a `functools.partial` |
| `test_run_one_step_hands_a_declaring_step_a_fresh_attempt_dir_each_call:436` | `left` | — | card 03.4.6.4 |
| `test_run_one_step_creates_no_attempt_dir_for_a_step_that_does_not_declare_log_dir:449` | `left` | — | card 03.4.6.4 |
| `test_the_engines_log_dir_overrides_document_args_and_the_binding_table:458` | `left` | — | card 03.4.6.4 |
| `test_run_one_step_never_overwrites_an_earlier_attempt_directory:467` | `left` | — | card 03.4.6.4 |
| `test_a_store_with_no_run_id_leaves_the_steps_default:489` | `left` | — | card 03.4.6.4 |
| `test_a_red_verify_through_run_one_step_leaves_its_logs_under_the_run_dir:506` | `left` | — | card 03.4.6.4 |
| `test_run_one_step_hands_a_declaring_step_the_stores_run_id:548` | `left` | — | card 03.4.6.4 |
| `test_the_engines_run_id_overrides_document_args_and_the_binding_table:558` | `left` | — | card 03.4.6.4 |
| `test_a_store_with_no_run_id_leaves_the_steps_run_id_default:570` | `left` | — | card 03.4.6.4 |
| `test_a_step_that_does_not_declare_run_id_is_called_without_it:587` | `left` | — | card 03.4.6.4 |
| `test_the_real_verify_step_hands_its_runner_the_walks_run_and_card_ids:608` | `left` | — | card 03.4.6.4 |

`tests/architecture/test_map_rows_name_real_tests.py` resolves `X::name` (aliases included) and ignores a trailing
`[id]`, so a parametrized case is written `name[id]`, as `test_prompt.md` l. 89 does; a `left` row is not checked.

**Findings** (each ends with its closing):

1. `run_one_step` and its attempt directory, `log_dir` and `run_id` binding are proved by no `unlit` test: the code
   is the second half of `walk.py`. Closed by card 03.4.6.4.
2. "Importing the module loads no `pygents`" is held by `xarch check --strict`, whose `pygents-only-in-workflow`
   check refuses a `pygents` import outside `workflow/adapters/`, not by a test. None, by design.
3. `am`'s private alias `_gate_values` is not carried: no `unlit` code or test names a private name. None, by design.
4. `subtask_context` takes a `SubtaskFacts` Protocol, not `runs`' `SubtaskRun`: `application/logic/` may import no
   other module. That `SubtaskRun` satisfies it is proved by no test, since no `workflow` test may import `runs`.
   Milestone 5 (the `runs` caller passes its record).

**Added** (one row each, verdict `added`, `am test` cell `—`): the tests of §6.1-§6.3 that no row above names
(with `S` is `tests/modules/workflow/application/logic/test_subtask_context.py`, `D` is
`tests/modules/workflow/application/logic/test_document_paths.py`, `U` is
`tests/modules/workflow/domain/test_subtask_summary.py`): every `S::`, `D::` and `U::` test except
`S::test_every_key_the_engine_sets_is_reserved`. The §6.4 additions are all named in rows above and are not repeated.
The moved `tests/kernel/logic/test_slugify.py` and `test_task_stem.py` are `test_dag.md`'s, not listed here.

### 7.2 Edits to existing maps

- `test_dag.md`: as §4.4 says.
- `test_prompt.md` Finding 4: ends `Closed by card c4d3cf88:
  tests/modules/workflow/application/logic/test_document_paths.py::test_document_paths_are_expanded_from_the_writes_templates
  proves the stem is task_stem(card).` (the existing "Milestone 1, the maintainer's call" closing is replaced, so the
  entry ends with exactly one closing).
- `README.md` numbered finding 36 (l. 187-188): same closing, same link.
- `test_dispatch.md` l. 252 ("card `c4d3cf88` maps `test_walk.py` onto them") stays true; no edit.

## 8. Review focus (inputs the spec implies that are easy to get wrong)

1. `card` in the context is the id string, never the `Card`; putting the `Card` there breaks every step that binds
   `card` (§6.1, second test).
2. The sorted order and the order of checks in `document_paths` (missing writing phase before missing card;
   `plan_path` before `spec_path`) (§6.2, the refusal table).
3. A workflow declaring no document input must not need a card (§6.2, `card=None` gives `{}`).
4. `commands` must be a fresh list each call; sharing it lets one subtask's table change another's (§6.1).
5. `SubtaskSummary`'s lists and dict must be per instance (`field(default_factory=...)`), never shared (§6.3).

## 9. For the planner

Three tasks, each with its own test cycle; each runs `uv run xarch where <path>` before it creates a file and ends
with the three gates green (`timeout 600 uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`).

1. The move of `slugify` and `task_stem` to `kernel/logic/` with their tests and `test_dag.md` (§4.4). Pure
   refactor: the full suite stays green and no assertion changes.
2. `SubtaskFacts`, `subtask_context`, `document_paths`, `SubtaskSummary`, the `RESERVED_CONTEXT_KEYS` docstring
   (§4.1-§4.6) with the tests of §6.1-§6.3.
3. The `test_gate_evaluation.py` additions (§6.4), `test_walk.md` (§7.1) and the map edits of §7.2; the
   meta-tests under `tests/architecture/` pass.

Rules that apply to every task: no `#` comments in `unlit/` or `tests/`; docstrings state the contract only (no `am`,
no card ids, no history); no test reaches a private name (`_DOCUMENT_INPUTS`, `_field` are never imported by a test);
no test is skipped or `xfail`; nothing under `tests/scenario/` is touched; `/home/mtts/Code/agent-manager-pin` is
read only. If the dead-code guard of `xarch check --strict` refuses a new public name that only tests use, stop and
say so rather than working around it.

## 10. Done when

- `subtask_context`, `document_paths`, `SubtaskFacts` and `SubtaskSummary` behave as §4 says, and `slugify` and
  `task_stem` live in `unlit/kernel/logic/` with no copy left in `runs`.
- The tests of §6 exist and pass; no existing test lost an assertion.
- `test_walk.md` exists as §7.1 says with one row per `am` test function; `test_dag.md`, `test_prompt.md` and the
  README finding 36 are edited as §4.4 and §7.2 say; `docs/project/engine-deviations.md` is unchanged.
- `timeout 600 uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green.
