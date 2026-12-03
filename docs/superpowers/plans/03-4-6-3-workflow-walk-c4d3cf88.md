# 03.4.6.3 workflow: walk, the subtask context and binding arguments — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring the rest of the first half of `am`'s `runtime/walk.py` into `workflow` (`SubtaskFacts`,
`subtask_context`, `document_paths`, `SubtaskSummary`), move `slugify` and `task_stem` to `kernel/logic/` so
`workflow` can use `task_stem`, give every `evaluate_gates` test of `am` an `unlit` proof, and map `test_walk.py`.

**Architecture:** Everything is pure. `SubtaskFacts` (a `Protocol`) and `SubtaskSummary` (a mutable dataclass) are
`workflow/domain/` values; `subtask_context` and `document_paths` are `workflow/application/logic/` functions;
`slugify` and `task_stem` become `kernel/logic/` rules, `task_branch` stays in `runs`. No port, service, adapter or
fake; no caller outside tests yet.

**Tech Stack:** Python 3.13, stdlib `dataclasses`/`typing`, pydantic (`Card`), pytest, ruff, `xarch`.

**Spec:** `docs/superpowers/specs/03-4-6-3-workflow-walk-c4d3cf88.md` (prepended in full below, in "The spec").
Executors read both; where this plan and the spec differ, "Where this plan departs from the spec" says why.

<details>
<summary>The spec (verbatim)</summary>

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

</details>

## Where this plan departs from the spec, and why

The code below was written on this card's base and run against all three gates (green), then removed. The behaviour is
the spec's throughout; only these forms differ:

1. **A finding closed by a later card is written ``Closed by card `ce03275f` (03.4.6.4).``**, not "Closed by card
   03.4.6.4". `tests/architecture/test_findings_name_their_closing.py` accepts only an eight-hex card id in backticks.
   The `left` rows' notes use the same form (`card `ce03275f` (03.4.6.4)`) for consistency; they are not checked.
2. **The closing of `test_prompt.md` Finding 4 and README finding 36** is written ``Closed by card `c4d3cf88`: `tests/...`
   proves the stem is `task_stem(card)`.``, with backticks, for the same guard. Finding 4's first sentence is also
   updated, because it names `task_stem`'s old place (`runs/application/logic/task_branch.py`).
3. **`test_dag.md`'s "Where each name went" row for `_field`, `task_stem`, `task_branch` (l. 20) becomes two rows**:
   `_field`, `task_stem` → `unlit/kernel/logic/task_stem.py`; `task_branch` → stays in `runs`. The test rows that
   change are l. 35-43 (`slugify`, 9 rows) and l. 44, 45, 48 (the three `task_stem`-only tests); the spec's "l. 35-45
   and 48" counted the same rows.
4. **The `test_walk.md` "Where each name went" line for the second half** is a table row like the others, not prose.

## Global Constraints

- Gates, all green at the end of every task: `timeout 600 uv run pytest -q`, `uv run ruff check`,
  `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay).
- Docstrings state the contract only: no `am`, no card ids, no history, no `TASK` arguments.
- Run `uv run xarch where <path>` before creating any file (the plan's paths were checked; the command confirms them).
- `application/logic/` imports only its own module's `application/logic/` and `domain/`, `kernel/`, `kernel/logic/`;
  `workflow` never imports `runs`.
- Unit tier: no I/O, no clock, no fakes. No test imports a private name (`_DOCUMENT_INPUTS`, `_field`,
  `_writing_phase`). Nothing skipped or `xfail`. No existing assertion removed or loosened.
- `tests/scenario/` is frozen; `/home/mtts/Code/agent-manager-pin` is read, never edited.
- `docs/project/engine-deviations.md` is not edited (the spec's §5: no deviation).
- If `xarch check --strict` refuses a new public name that only tests use (dead-code guard), or the `no-twins` guard
  flags a new type, stop and report it; do not work around it. (On the dry run neither fired.)
- Process safety: never `pkill`/`killall`/`kill` by pattern; stop a stuck run with `timeout`.
- Never run `git stash`; commit at the end of each task as the steps say.

## Review Focus

1. **`card` in the context is the id string, never the `Card`.** Pinned in Task 2 by
   `test_the_cards_land_under_the_details_keys_and_leave_the_id_string_alone` (`context["card"] == "ed77a917"`,
   `card_details is CARD`).
2. **The order of checks and the sorted order in `document_paths`** (missing writing phase before missing card;
   `plan_path` before `spec_path`). Pinned in Task 2 by `test_document_paths_refuses`, rows "no card names the plan
   phase and plan_path first", "both declared with neither writer names plan_path first", "a missing writer is found
   before a missing card".
3. **A workflow declaring no document input must not need a card.** Pinned in Task 2 by
   `test_only_the_declared_document_inputs_are_computed[a workflow declaring neither needs no card]`.
4. **`commands` must be a new list per call.** Pinned in Task 2 by
   `test_commands_default_to_an_empty_list_of_the_tables_own` (appending to one table leaves the caller's list and a
   second table unchanged; a tuple comes back as a list).
5. **`SubtaskSummary`'s collections must be per instance.** Pinned in Task 2 by `test_each_summary_has_its_own_lists`.

---

### Task 1: Move `slugify` and `task_stem` to `kernel/logic/`

A pure refactor: no behaviour or docstring changes, no assertion changes, no re-export left in `runs`.

**Files:**
- Move: `unlit/modules/runs/application/logic/slugify.py` → `unlit/kernel/logic/slugify.py` (content unchanged)
- Create: `unlit/kernel/logic/task_stem.py` (`_field` and `task_stem`, moved out of `task_branch.py`)
- Modify: `unlit/modules/runs/application/logic/task_branch.py` (keeps only `task_branch`)
- Move: `tests/modules/runs/application/logic/test_slugify.py` → `tests/kernel/logic/test_slugify.py` (import line only)
- Create: `tests/kernel/logic/test_task_stem.py` (three tests moved from `test_task_branch.py`)
- Modify: `tests/modules/runs/application/logic/test_task_branch.py` (loses those three tests; imports `task_stem` from
  `kernel`)
- Modify: `docs/project/engine-test-map/test_dag.md` (l. 19-20 and the test rows l. 35-45, 48)

**Interfaces:**
- Consumes: `short_id(card_id: object) -> str` from `unlit.kernel.logic.short_id`.
- Produces: `slugify(title: object, max: int = 24) -> str` in `unlit.kernel.logic.slugify`;
  `task_stem(card: object) -> str` in `unlit.kernel.logic.task_stem` (Task 2's `document_paths` imports it);
  `task_branch(prefix: str, card: object) -> str` stays in `unlit.modules.runs.application.logic.task_branch`.

- [ ] **Step 1: Check the new places**

Run:
```bash
uv run xarch where unlit/kernel/logic/slugify.py
uv run xarch where unlit/kernel/logic/task_stem.py
```
Expected: `part: kernel/logic/`, `may import: kernel/logic/, kernel/`, tested by `tests/kernel/logic/test_slugify.py`
and `tests/kernel/logic/test_task_stem.py`.

- [ ] **Step 2: Move the tests first (RED)**

```bash
git mv tests/modules/runs/application/logic/test_slugify.py tests/kernel/logic/test_slugify.py
sed -i 's/from unlit.modules.runs.application.logic.slugify import slugify/from unlit.kernel.logic.slugify import slugify/' tests/kernel/logic/test_slugify.py
```

Create `tests/kernel/logic/test_task_stem.py`:

```python
from dataclasses import dataclass

from unlit.kernel.logic.task_stem import task_stem

CARD = {"id": "a32af745-15ef-45cd-b52c-64c19ae82c17", "title": "40.1 feat: write rows"}


@dataclass
class ACard:
    id: str
    title: str | None


def test_task_stem_is_slug_then_short_id_so_the_id_is_a_stable_suffix():
    assert task_stem(CARD) == "40-1-feat-write-rows-a32af745"


def test_task_stem_of_an_unslugifiable_title_is_the_bare_short_id():
    assert task_stem({"id": CARD["id"], "title": "???"}) == "a32af745"


def test_task_stem_of_a_card_with_no_title_field_at_all_is_the_bare_short_id():
    assert task_stem({"id": CARD["id"]}) == "a32af745"
    assert task_stem(ACard(CARD["id"], None)) == "a32af745"
```

Replace the whole of `tests/modules/runs/application/logic/test_task_branch.py` with (the three tests above are
removed, the other three are unchanged, `task_stem` now comes from `kernel`):

```python
from dataclasses import dataclass

import pytest

from unlit.kernel.logic.task_stem import task_stem
from unlit.modules.runs.application.logic.task_branch import task_branch

CARD = {"id": "a32af745-15ef-45cd-b52c-64c19ae82c17", "title": "40.1 feat: write rows"}


@dataclass
class ACard:
    id: str
    title: str | None


def test_task_branch_prefixes_the_stem():
    assert task_branch("m12", CARD) == "m12/task-40-1-feat-write-rows-a32af745"


def test_task_stem_accepts_an_attribute_bearing_card_as_well_as_a_mapping():
    obj = ACard(CARD["id"], CARD["title"])
    assert task_stem(obj) == task_stem(CARD) == "40-1-feat-write-rows-a32af745"
    assert task_branch("m12", obj) == "m12/task-40-1-feat-write-rows-a32af745"


def test_task_stem_propagates_the_short_id_error_for_a_missing_or_bad_id():
    with pytest.raises(ValueError, match="not a card id"):
        task_stem({"title": "no id here"})
    with pytest.raises(ValueError, match="not a card id"):
        task_branch("m12", {"id": "nope", "title": "bad id"})
```

- [ ] **Step 3: Run the moved tests to see them fail**

Run: `timeout 300 uv run pytest -q tests/kernel/logic tests/modules/runs/application/logic/test_task_branch.py`
Expected: collection errors, `ModuleNotFoundError: No module named 'unlit.kernel.logic.slugify'` and
`... 'unlit.kernel.logic.task_stem'`.

- [ ] **Step 4: Move the code**

```bash
git mv unlit/modules/runs/application/logic/slugify.py unlit/kernel/logic/slugify.py
```

Create `unlit/kernel/logic/task_stem.py` (the `_field` and `task_stem` of `task_branch.py`, unchanged, docstring
included):

```python
from collections.abc import Mapping

from unlit.kernel.logic.short_id import short_id
from unlit.kernel.logic.slugify import slugify


def _field(card: object, name: str) -> object:
    if isinstance(card, Mapping):
        return card.get(name)
    return getattr(card, name, None)


def task_stem(card: object) -> str:
    """Readable slug plus the short id, or the short id alone when the title gives no slug.

    `card` is read as a mapping or by attribute; a missing `title` reads as `None`, a missing or bad `id` raises
    `short_id`'s `ValueError`.
    """
    slug = slugify(_field(card, "title"))
    card_short_id = short_id(_field(card, "id"))
    return f"{slug}-{card_short_id}" if slug else card_short_id
```

Replace the whole of `unlit/modules/runs/application/logic/task_branch.py` with:

```python
from unlit.kernel.logic.task_stem import task_stem


def task_branch(prefix: str, card: object) -> str:
    """Branch name for one card's task worktree: `<prefix>/task-<task_stem(card)>`."""
    return f"{prefix}/task-{task_stem(card)}"
```

Then confirm nothing still imports the old places:

Run: `grep -rn "runs.application.logic.slugify\|task_branch import.*task_stem" unlit tests`
Expected: no output. (`stack_geometry.py` imports only `task_branch`, which is unchanged.)

- [ ] **Step 5: Run the moved tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/kernel tests/modules/runs`
Expected: all pass (468 on the dry run).

- [ ] **Step 6: Update `test_dag.md`**

In `docs/project/engine-test-map/test_dag.md`, replace line 19:

```
| `_NON_SLUG`, `slugify` (55-68) | `unlit/modules/runs/application/logic/slugify.py` | one file per rule; not `kernel/logic/`: no other module needs it yet |
```

with:

```
| `_NON_SLUG`, `slugify` (55-68) | `unlit/kernel/logic/slugify.py` | one file per rule; in `kernel/logic/` since `workflow` needs `task_stem` too (card `c4d3cf88`) |
```

and replace line 20:

```
| `_field`, `task_stem`, `task_branch` (71-87) | `unlit/modules/runs/application/logic/task_branch.py` | one rule, a card's task name; `_field` stays private there |
```

with these two rows:

```
| `_field`, `task_stem` (71-81) | `unlit/kernel/logic/task_stem.py` | one rule, a card's task stem; in `kernel/logic/` since `workflow` needs it too (card `c4d3cf88`); `_field` stays private there |
| `task_branch` (84-87) | `unlit/modules/runs/application/logic/task_branch.py` | one rule, a card's task branch; stays in `runs`, importing `task_stem` from `kernel/logic/` |
```

Then repoint the test rows:

```bash
sed -i 's#`tests/modules/runs/application/logic/test_slugify.py::#`tests/kernel/logic/test_slugify.py::#' docs/project/engine-test-map/test_dag.md
for name in test_task_stem_is_slug_then_short_id_so_the_id_is_a_stable_suffix \
            test_task_stem_of_an_unslugifiable_title_is_the_bare_short_id \
            test_task_stem_of_a_card_with_no_title_field_at_all_is_the_bare_short_id; do
  sed -i "s#\`tests/modules/runs/application/logic/test_task_branch.py::${name}\`#\`tests/kernel/logic/test_task_stem.py::${name}\`#" docs/project/engine-test-map/test_dag.md
done
grep -c "tests/kernel/logic/test_slugify.py::" docs/project/engine-test-map/test_dag.md
grep -c "tests/kernel/logic/test_task_stem.py::" docs/project/engine-test-map/test_dag.md
grep -c "application/logic/test_task_branch.py::" docs/project/engine-test-map/test_dag.md
```
Expected counts: `9`, `3`, `3` (the three rows that stay: `test_task_branch_prefixes_the_stem`,
`test_task_stem_accepts_an_attribute_bearing_card_as_well_as_a_mapping`,
`test_task_stem_propagates_the_short_id_error_for_a_missing_or_bad_id`).

- [ ] **Step 7: Run the three gates**

Run:
```bash
timeout 600 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all pass (the map meta-test `tests/architecture/test_map_rows_name_real_tests.py` resolves the moved rows);
`All checks passed!`; `OK: no violations`.

- [ ] **Step 8: Commit**

```bash
git add -A unlit/kernel/logic unlit/modules/runs/application/logic tests/kernel/logic tests/modules/runs/application/logic docs/project/engine-test-map/test_dag.md
git commit -m "refactor(kernel): move slugify and task_stem to kernel/logic, workflow needs task_stem too"
```

---

### Task 2: `SubtaskFacts`, `subtask_context`, `document_paths`, `SubtaskSummary`

**Files:**
- Create: `unlit/modules/workflow/domain/subtask.py`
- Create: `unlit/modules/workflow/domain/subtask_summary.py`
- Create: `unlit/modules/workflow/application/logic/subtask_context.py`
- Create: `unlit/modules/workflow/application/logic/document_paths.py`
- Modify: `unlit/modules/workflow/domain/gate_verdict.py` (the `RESERVED_CONTEXT_KEYS` docstring only)
- Test: `tests/modules/workflow/application/logic/test_subtask_context.py`
- Test: `tests/modules/workflow/application/logic/test_document_paths.py`
- Test: `tests/modules/workflow/domain/test_subtask_summary.py`

**Interfaces:**
- Consumes: `task_stem(card: object) -> str` from `unlit.kernel.logic.task_stem` (Task 1);
  `expand_writes(template: str, stem: str, *, phase: str, input_name: str) -> str` from
  `unlit.modules.workflow.application.logic.writes_path`; `EngineError(reason, *, phase=None, function=None,
  parameter=None)` (attributes `reason`, `phase`, `function`, `parameter`) from `unlit.modules.workflow.domain.errors`;
  `Card` from `unlit.modules.workflow.domain.board`; `AgentPhase(name, role, inputs, result, gates=(), retry=None,
  writes=None, ...)`, `Step(name, run, ...)`, `Workflow(name, phases)` with `.phase_names` from
  `unlit.modules.workflow.domain.phases`; `bind_arguments(fn, values, args=None, *, phase, function)` from
  `unlit.modules.workflow.application.logic.binding`; `RESERVED_CONTEXT_KEYS` from
  `unlit.modules.workflow.domain.gate_verdict`.
- Produces (for card 03.4.6.4 onwards): `SubtaskFacts` (Protocol: `card_id: str`, `branch: str`, `base_branch: str`,
  `worktree_path: Path | None`) in `unlit.modules.workflow.domain.subtask`;
  `subtask_context(subtask: SubtaskFacts, repo_dir: Path, commands: Sequence[str] = (), *, card: Card | None = None,
  parent_story: Card | None = None) -> dict[str, Any]`;
  `document_paths(workflow: Workflow, card: Card | None) -> dict[str, str]`;
  `SubtaskStatus = Literal["done", "escalated", "stopped"]` and `SubtaskSummary` in
  `unlit.modules.workflow.domain.subtask_summary`.

- [ ] **Step 1: Check the new places**

Run:
```bash
for p in unlit/modules/workflow/domain/subtask.py unlit/modules/workflow/domain/subtask_summary.py \
         unlit/modules/workflow/application/logic/subtask_context.py unlit/modules/workflow/application/logic/document_paths.py; do
  uv run xarch where "$p"
done
```
Expected: `domain/ in module 'workflow'` for the first two, `application/logic/ in module 'workflow'` for the last two,
each `tested by` the test path listed under **Files** (for `subtask.py` it names `test_subtask.py`; the Protocol is
exercised through `test_subtask_context.py`, and `xarch check --strict` is clean without a file of its own).

- [ ] **Step 2: Write the failing `subtask_context` tests**

Create `tests/modules/workflow/application/logic/test_subtask_context.py`:

```python
from dataclasses import dataclass
from pathlib import Path

from unlit.modules.workflow.application.logic.binding import bind_arguments
from unlit.modules.workflow.application.logic.subtask_context import subtask_context
from unlit.modules.workflow.domain.board import Card
from unlit.modules.workflow.domain.gate_verdict import RESERVED_CONTEXT_KEYS

REPO = Path("/repo")
WORKTREE = Path("/repo/.claude/worktrees/m1/task-ed77a917")
KEYS = ["card", "card_details", "parent_story_details", "branch", "base", "base_branch", "worktree", "repo_dir", "commands"]


@dataclass(frozen=True)
class Subtask:
    card_id: str
    branch: str
    base_branch: str
    worktree_path: Path | None


SUBTASK = Subtask(card_id="ed77a917", branch="m1/task-ed77a917", base_branch="m1/story-base", worktree_path=WORKTREE)
CARD = Card(
    id="968fba15-0971-456a-ae9f-57ff2210f0ce",
    title="Resolve phase inputs",
    status="todo",
    parent_id="2143808b-b236-4cf9-b172-53809bdbc1a1",
)
PARENT = Card(id="2143808b-b236-4cf9-b172-53809bdbc1a1", title="The workflow document and the engine", status="in_progress")


def ensure(branch, repo_dir):
    return None


def test_subtask_context_renames_the_record_fields_the_steps_ask_for():
    context = subtask_context(SUBTASK, REPO, ["uv run pytest"])

    assert context == {
        "card": "ed77a917",
        "card_details": None,
        "parent_story_details": None,
        "branch": "m1/task-ed77a917",
        "base": "m1/story-base",
        "base_branch": "m1/story-base",
        "worktree": WORKTREE,
        "repo_dir": REPO,
        "commands": ["uv run pytest"],
    }
    assert list(context) == KEYS


def test_the_cards_land_under_the_details_keys_and_leave_the_id_string_alone():
    context = subtask_context(SUBTASK, REPO, card=CARD, parent_story=PARENT)

    assert context["card"] == "ed77a917"
    assert context["card_details"] is CARD
    assert context["parent_story_details"] is PARENT


def test_the_base_branch_alias_is_the_same_string_the_steps_bind_as_base():
    context = subtask_context(SUBTASK, REPO)

    assert context["base_branch"] == context["base"] == "m1/story-base"


def test_a_subtask_with_no_worktree_yet_binds_none():
    subtask = Subtask(card_id="ed77a917", branch="m1/task-ed77a917", base_branch="m1/story-base", worktree_path=None)

    assert subtask_context(subtask, REPO)["worktree"] is None


def test_commands_default_to_an_empty_list_of_the_tables_own():
    given = ["uv run pytest"]
    first = subtask_context(SUBTASK, REPO, given)
    second = subtask_context(SUBTASK, REPO, given)

    first["commands"].append("uv run ruff check")

    assert subtask_context(SUBTASK, REPO)["commands"] == []
    assert subtask_context(SUBTASK, REPO, ("a", "b"))["commands"] == ["a", "b"]
    assert given == ["uv run pytest"]
    assert second["commands"] == ["uv run pytest"]


def test_every_key_the_engine_sets_is_reserved():
    keys = set(subtask_context(SUBTASK, REPO, ["uv run pytest"], card=CARD, parent_story=PARENT))

    assert keys | {"spec_path", "plan_path"} == set(RESERVED_CONTEXT_KEYS)
    assert keys.isdisjoint({"spec_path", "plan_path"})


def test_a_step_binds_only_its_own_parameters_out_of_the_context():
    context = subtask_context(SUBTASK, REPO, ["uv run pytest"])

    bound = bind_arguments(ensure, context, phase="worktree", function="worktree.ensure")

    assert bound == {"branch": "m1/task-ed77a917", "repo_dir": REPO}
```

- [ ] **Step 3: Write the failing `document_paths` tests**

Create `tests/modules/workflow/application/logic/test_document_paths.py`:

```python
import pytest

from unlit.modules.workflow.application.logic.document_paths import document_paths
from unlit.modules.workflow.domain.board import Card
from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.phases import AgentPhase, Step, Workflow

CARD = Card(
    id="968fba15-0971-456a-ae9f-57ff2210f0ce",
    title="Resolve phase inputs",
    status="todo",
    parent_id="2143808b-b236-4cf9-b172-53809bdbc1a1",
)
SPEC_PATH = "docs/superpowers/specs/resolve-phase-inputs-968fba15.md"
PLAN_PATH = "docs/superpowers/plans/resolve-phase-inputs-968fba15.md"
NO_PLAN_WRITER = (
    "is declared as an input, but this workflow has no agent phase named 'plan' with a `writes:` template to take the "
    "path from (phases: {phases})"
)
NO_SPEC_WRITER = (
    "is declared as an input, but this workflow has no agent phase named 'spec' with a `writes:` template to take the "
    "path from (phases: {phases})"
)
NO_CARD = (
    "is declared as an input, but no card was supplied to expand 'docs/superpowers/plans/{stem}.md' (the stem comes "
    "from the card's id and title)"
)


def after(spec_path, plan_path):
    return {}


SPEC = AgentPhase("spec", "specifier", (), None, writes="docs/superpowers/specs/{stem}.md")
PLAN = AgentPhase("plan", "planner", (), None, writes="docs/superpowers/plans/{stem}.md")
IMPLEMENT = AgentPhase("implement", "coder", ("spec_path", "plan_path"), None)
IMPLEMENT_SPEC = AgentPhase("implement", "coder", ("spec_path",), None)
IMPLEMENT_PLAN = AgentPhase("implement", "coder", ("plan_path",), None)
DOCUMENT_PATHS = Workflow("document-paths", (SPEC, PLAN, IMPLEMENT, Step("after", after)))
NO_DOCUMENTS = Workflow("no-documents", (SPEC, PLAN, AgentPhase("implement", "coder", ("card",), None), Step("after", after)))


def test_document_paths_are_expanded_from_the_writes_templates():
    assert document_paths(DOCUMENT_PATHS, CARD) == {"spec_path": SPEC_PATH, "plan_path": PLAN_PATH}


@pytest.mark.parametrize("workflow, card, then", [
    pytest.param(Workflow("spec-only", (SPEC, PLAN, IMPLEMENT_SPEC)), CARD, {"spec_path": SPEC_PATH},
                 id="a workflow declaring only spec_path gets only spec_path"),
    pytest.param(NO_DOCUMENTS, CARD, {}, id="a workflow declaring neither gets nothing"),
    pytest.param(NO_DOCUMENTS, None, {}, id="a workflow declaring neither needs no card"),
    pytest.param(Workflow("review-only", (SPEC, PLAN, AgentPhase("review", "reviewer", ("plan_path", "spec_path"), None))), CARD,
                 {"spec_path": SPEC_PATH, "plan_path": PLAN_PATH}, id="a phase with no writes declaring both still gets both"),
])
def test_only_the_declared_document_inputs_are_computed(workflow, card, then):
    assert document_paths(workflow, card) == then


@pytest.mark.parametrize("workflow, card, then", [
    pytest.param(Workflow("orphan", (IMPLEMENT_PLAN,)), CARD,
                 (None, None, "plan_path", NO_PLAN_WRITER.format(phases="implement")),
                 id="no phase named plan"),
    pytest.param(Workflow("step-plan", (Step("plan", after), IMPLEMENT_PLAN)), CARD,
                 (None, None, "plan_path", NO_PLAN_WRITER.format(phases="plan, implement")),
                 id="a plan that is a step"),
    pytest.param(Workflow("silent-plan", (AgentPhase("plan", "planner", (), None), IMPLEMENT_PLAN)), CARD,
                 (None, None, "plan_path", NO_PLAN_WRITER.format(phases="plan, implement")),
                 id="a plan agent phase with no writes"),
    pytest.param(DOCUMENT_PATHS, None, ("plan", None, "plan_path", NO_CARD),
                 id="no card names the plan phase and plan_path first"),
    pytest.param(Workflow("bare", (IMPLEMENT,)), CARD,
                 (None, None, "plan_path", NO_PLAN_WRITER.format(phases="implement")),
                 id="both declared with neither writer names plan_path first"),
    pytest.param(Workflow("spec-missing", (PLAN, IMPLEMENT_SPEC)), None,
                 (None, None, "spec_path", NO_SPEC_WRITER.format(phases="plan, implement")),
                 id="a missing writer is found before a missing card"),
])
def test_document_paths_refuses(workflow, card, then):
    with pytest.raises(EngineError) as caught:
        document_paths(workflow, card)

    assert (caught.value.phase, caught.value.function, caught.value.parameter, caught.value.reason) == then


def test_an_expand_writes_refusal_propagates():
    workflow = Workflow("absolute", (AgentPhase("spec", "specifier", (), None, writes="/abs/{stem}.md"), IMPLEMENT_SPEC))

    with pytest.raises(EngineError) as caught:
        document_paths(workflow, CARD)

    assert (caught.value.phase, caught.value.parameter) == ("spec", "spec_path")
    assert caught.value.reason.startswith("the writes template '/abs/{stem}.md' resolves to '/abs/resolve-phase-inputs-968fba15.md'")


def test_a_card_whose_id_is_not_a_card_id_raises_value_error():
    with pytest.raises(ValueError, match="not a card id"):
        document_paths(DOCUMENT_PATHS, Card(id="nope", title="x", status="todo"))
```

Note for the implementer: `NO_CARD` is a plain string whose `{stem}` is literal text; only `NO_PLAN_WRITER` and
`NO_SPEC_WRITER` go through `.format`.

- [ ] **Step 4: Write the failing `SubtaskSummary` tests**

Create `tests/modules/workflow/domain/test_subtask_summary.py`:

```python
import typing

from unlit.modules.workflow.domain.subtask_summary import SubtaskSummary


def test_a_new_summary_is_a_clean_done():
    summary = SubtaskSummary()

    assert (summary.status, summary.results, summary.skipped, summary.warnings) == ("done", {}, [], [])
    assert (summary.failed_phase, summary.detail, summary.before_phase, summary.resumed_at) == (None, None, None, None)


def test_each_summary_has_its_own_lists():
    first = SubtaskSummary()
    first.warnings.append("phase 'review' gate 'coverage' warned: dipped")
    first.skipped.append("plan")
    first.results["spec"] = {"summary": "written"}

    second = SubtaskSummary()

    assert (second.results, second.skipped, second.warnings) == ({}, [], [])


def test_a_subtask_summary_may_report_stopped():
    assert typing.get_args(typing.get_type_hints(SubtaskSummary)["status"]) == ("done", "escalated", "stopped")


def test_summaries_compare_by_value():
    stopped = SubtaskSummary(status="stopped", before_phase="review", results={"spec": {}})

    assert stopped == SubtaskSummary(status="stopped", before_phase="review", results={"spec": {}})
    assert stopped != SubtaskSummary(status="stopped", before_phase="implement", results={"spec": {}})
```

- [ ] **Step 5: Run the new tests to see them fail**

Run:
```bash
timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_subtask_context.py \
  tests/modules/workflow/application/logic/test_document_paths.py tests/modules/workflow/domain/test_subtask_summary.py
```
Expected: three collection errors, `ModuleNotFoundError: No module named
'unlit.modules.workflow.application.logic.subtask_context'` (and `...document_paths`,
`...domain.subtask_summary`).

- [ ] **Step 6: Write `SubtaskFacts`**

Create `unlit/modules/workflow/domain/subtask.py`:

```python
"""The facts of one subtask its phases' arguments are bound from."""

from pathlib import Path
from typing import Protocol


class SubtaskFacts(Protocol):
    """The facts of one subtask the walk binds its phases' arguments from: its card id, its branch, the branch it is
    based on, and its worktree, `None` before there is one."""

    @property
    def card_id(self) -> str: ...

    @property
    def branch(self) -> str: ...

    @property
    def base_branch(self) -> str: ...

    @property
    def worktree_path(self) -> Path | None: ...
```

- [ ] **Step 7: Write `SubtaskSummary`**

Create `unlit/modules/workflow/domain/subtask_summary.py`:

```python
"""What the walk did to one subtask."""

from dataclasses import dataclass, field
from typing import Any, Literal

SubtaskStatus = Literal["done", "escalated", "stopped"]
"""How the walk left a subtask."""


@dataclass
class SubtaskSummary:
    """What the walk did to one subtask, filled in place as it goes.

    It is returned, not raised, so a caller can tell a clean `done` from a `done` carrying warnings. Each summary has
    its own `results`, `skipped` and `warnings`; two summaries are equal when every field is.
    """

    status: SubtaskStatus = "done"
    results: dict[str, Any] = field(default_factory=dict)
    skipped: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    failed_phase: str | None = None
    detail: str | None = None
    before_phase: str | None = None
    """The phase a `stopped` subtask would have run next; `None` for any other status."""
    resumed_at: str | None = None
    """The phase a resumed walk continued at; `None` for a fresh walk, or for a resume that started over."""
```

- [ ] **Step 8: Write `subtask_context`**

Create `unlit/modules/workflow/application/logic/subtask_context.py`:

```python
"""The starting binding table for one subtask's phases."""

from collections.abc import Sequence
from pathlib import Path
from typing import Any

from unlit.modules.workflow.domain.board import Card
from unlit.modules.workflow.domain.subtask import SubtaskFacts


def subtask_context(
    subtask: SubtaskFacts,
    repo_dir: Path,
    commands: Sequence[str] = (),
    *,
    card: Card | None = None,
    parent_story: Card | None = None,
) -> dict[str, Any]:
    """A new binding table for one subtask's phases, keyed by the names the steps' parameters take.

    The keys, in order: `card` (the subtask's card id, never a `Card`), `card_details` and `parent_story_details` (the
    cards as given, or `None`), `branch`, `base` and `base_branch` (the same base branch under the two names steps and
    gates bind it by), `worktree` (the worktree path, `None` before there is one), `repo_dir`, and `commands` (a new
    list, the caller's sequence untouched). Every key is one of `RESERVED_CONTEXT_KEYS`; `spec_path` and `plan_path`
    are not set. Nothing is read and nothing is raised.
    """
    return {
        "card": subtask.card_id,
        "card_details": card,
        "parent_story_details": parent_story,
        "branch": subtask.branch,
        "base": subtask.base_branch,
        "base_branch": subtask.base_branch,
        "worktree": subtask.worktree_path,
        "repo_dir": repo_dir,
        "commands": list(commands),
    }
```

- [ ] **Step 9: Write `document_paths`**

Create `unlit/modules/workflow/application/logic/document_paths.py`:

```python
"""The document paths a subtask's phases read, from the workflow's `writes:` templates and the card."""

from unlit.kernel.logic.task_stem import task_stem
from unlit.modules.workflow.application.logic.writes_path import expand_writes
from unlit.modules.workflow.domain.board import Card
from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.phases import AgentPhase, Workflow

_DOCUMENT_INPUTS = {"spec_path": "spec", "plan_path": "plan"}
"""The phase, by name, whose `writes:` template each document-path input is taken from."""


def document_paths(workflow: Workflow, card: Card | None) -> dict[str, str]:
    """`spec_path` and `plan_path`, each only when an agent phase of `workflow` declares it as an input.

    A path is the `writes:` template of the agent phase named `spec` (for `spec_path`) or `plan` (for `plan_path`),
    expanded with the card's task stem. It is computed once for the whole subtask, whether or not that phase runs. A
    workflow declaring neither gives `{}` and does not read `card`. The inputs are resolved in sorted order. An input
    whose phase is missing, is a step, or has no `writes:` raises `EngineError` with its `parameter` and no `phase`;
    a `card` of `None` then raises `EngineError` with the writing `phase` and the `parameter`. The `EngineError` of a
    template that cannot be expanded, and the `ValueError` of a card whose id is not a card id, propagate.
    """
    declared = {
        name
        for phase in workflow.phases
        if isinstance(phase, AgentPhase)
        for name in phase.inputs
        if name in _DOCUMENT_INPUTS
    }
    paths: dict[str, str] = {}
    for name in sorted(declared):
        phase_name, writes = _writing_phase(workflow, _DOCUMENT_INPUTS[name], name)
        if card is None:
            raise EngineError(
                f"is declared as an input, but no card was supplied to expand {writes!r} "
                "(the stem comes from the card's id and title)",
                phase=phase_name,
                parameter=name,
            )
        paths[name] = expand_writes(writes, task_stem(card), phase=phase_name, input_name=name)
    return paths


def _writing_phase(workflow: Workflow, phase_name: str, input_name: str) -> tuple[str, str]:
    found = next((phase for phase in workflow.phases if phase.name == phase_name), None)
    if not isinstance(found, AgentPhase) or found.writes is None:
        raise EngineError(
            f"is declared as an input, but this workflow has no agent phase named {phase_name!r} with a `writes:` "
            f"template to take the path from (phases: {', '.join(workflow.phase_names)})",
            parameter=input_name,
        )
    return found.name, found.writes
```

- [ ] **Step 10: Update the `RESERVED_CONTEXT_KEYS` docstring**

In `unlit/modules/workflow/domain/gate_verdict.py`, replace (the tuple itself is unchanged):

```python
"""The context keys the engine owns: a phase named after one does not bind its result under its own name."""
```

with:

```python
"""The context keys the engine owns: `subtask_context` sets all but `spec_path` and `plan_path`, which `document_paths`
sets; a phase named after one does not bind its result under its own name."""
```

- [ ] **Step 11: Run the new tests to see them pass**

Run:
```bash
timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_subtask_context.py \
  tests/modules/workflow/application/logic/test_document_paths.py tests/modules/workflow/domain/test_subtask_summary.py -v
```
Expected: 7 + 13 (1 + 4 rows + 6 rows + 2) + 4 = 24 passed.

- [ ] **Step 12: Run the three gates**

Run:
```bash
timeout 600 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all pass; `All checks passed!`; `OK: no violations`.

- [ ] **Step 13: Commit**

```bash
git add unlit/modules/workflow/domain/subtask.py unlit/modules/workflow/domain/subtask_summary.py \
  unlit/modules/workflow/application/logic/subtask_context.py unlit/modules/workflow/application/logic/document_paths.py \
  unlit/modules/workflow/domain/gate_verdict.py \
  tests/modules/workflow/application/logic/test_subtask_context.py tests/modules/workflow/application/logic/test_document_paths.py \
  tests/modules/workflow/domain/test_subtask_summary.py
git commit -m "feat(workflow): subtask_context, document_paths, SubtaskFacts and SubtaskSummary"
```

---

### Task 3: The `evaluate_gates` proofs, `test_walk.md` and the map edits

The four gate tests characterize behaviour `GateEvaluationService` already has, so they pass on first run. The RED of
this task is the map: written first, it names tests that do not exist yet, and the map meta-test fails.

**Files:**
- Create: `docs/project/engine-test-map/test_walk.md`
- Modify: `tests/modules/workflow/application/services/test_gate_evaluation.py` (additions only)
- Modify: `docs/project/engine-test-map/test_prompt.md` (Finding 4)
- Modify: `docs/project/engine-test-map/README.md` (numbered finding 36, l. 187-188)

**Interfaces:**
- Consumes: `GateEvaluationService().evaluate(phase, values, warnings) -> GateVerdict` (`kind`, `detail`); the test
  file's existing helpers `explore(*gates) -> AgentPhase`, `shown(detail)`, `VALUES`; Task 2's test names.
- Produces: nothing code depends on.

- [ ] **Step 1: Write the map `test_walk.md` (RED)**

Create `docs/project/engine-test-map/test_walk.md` with exactly:

````markdown
# Test map: `am` `tests/runtime/test_walk.py`

Source: `am` at `74cc2a0`, `tests/runtime/test_walk.py`, which tests `src/agent_manager/runtime/walk.py`. Card
`c4d3cf88`; the rows of `run_one_step` are card `ce03275f`'s (03.4.6.4).

No seam case exists for this card: the launcher's `steps.json` has no `walk` call, so there is no `steps_seam_*.md`
for it.

## Findings

1. `run_one_step` and its attempt directory, `log_dir` and `run_id` binding are proved by no `unlit` test: the code is
   the second half of `walk.py`. Closed by card `ce03275f` (03.4.6.4).
2. "Importing the module loads no `pygents`" is held by `xarch check --strict`, whose `pygents-only-in-workflow` check
   refuses a `pygents` import outside `workflow/adapters/`, not by a test. None, by design.
3. `am`'s private alias `_gate_values` is not carried: no `unlit` code or test names a private name. None, by design.
4. `subtask_context` takes a `SubtaskFacts` Protocol, not `runs`' `SubtaskRun`: `application/logic/` may import no
   other module. That `SubtaskRun` satisfies it is proved by no test, since no `workflow` test may import `runs`.
   Milestone 5 (the `runs` caller passes its record).

## Where each name went

| `am` name (`am:runtime/walk.py`) | `unlit` place |
|---|---|
| `RESERVED_CONTEXT_KEYS`, `GateVerdict` | `unlit/modules/workflow/domain/gate_verdict.py` |
| `bind_arguments`, `gate_values` | `unlit/modules/workflow/application/logic/binding.py` |
| `subtask_context` | `unlit/modules/workflow/application/logic/subtask_context.py`; its `models.SubtaskRun` parameter is the `SubtaskFacts` Protocol, `unlit/modules/workflow/domain/subtask.py` |
| `_DOCUMENT_INPUTS`, `_document_paths`, `_writing_phase` | `unlit/modules/workflow/application/logic/document_paths.py`, public as `document_paths` |
| `SubtaskSummary` | `unlit/modules/workflow/domain/subtask_summary.py` |
| `evaluate_gates` | `GateEvaluationService.evaluate`, `unlit/modules/workflow/application/services/gate_evaluation.py` |
| `_gate_values` | not carried (Finding 3) |
| `_utcnow`, `Clock`, `AgentPhaseRunner`, `_Outcome`, `_GateFailed`, `_label`, `_skip_target`, `_with_log_dir`, `_with_run_id`, `run_one_step`, `_render_error`, `_record_phase`, `_record_subtask_status`, `_escalate`, `_stop` | card `ce03275f` (03.4.6.4), which replaces this row |

## Tests

`G` is `tests/modules/workflow/application/services/test_gate_evaluation.py`; `B` is
`tests/modules/workflow/application/logic/test_binding.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_importing_the_module_loads_no_pygents:41` | `left` | — | held by `xarch check --strict` (`pygents-only-in-workflow`), not a test (Finding 2) |
| `test_run_one_step_records_a_raising_gate_as_failed_with_the_error_text:107` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_run_one_step_lets_a_busy_store_error_from_the_step_propagate:128` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_run_one_step_records_a_non_mapping_gate_as_failed_engine_error:141` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_run_one_step_keeps_earlier_warnings_when_a_later_gate_breaks:159` | `left` | — | card `ce03275f` (03.4.6.4) |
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
| `test_run_one_step_records_a_fail_verdict_with_its_message:354` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_run_one_step_sends_a_broken_verdict_through_the_catch_all:371` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_a_reserved_key_is_not_overwritten_by_a_same_named_phase:390` | reshaped | `B::test_gate_values[a reserved phase name keeps the context's value]`, `tests/modules/workflow/application/logic/test_subtask_context.py::test_every_key_the_engine_sets_is_reserved` | |
| `test_a_callable_gate_without_a_name_is_named_by_its_repr:402` | reshaped | `G::test_evaluate_gates[a gate with no name is named by its repr]` | an instance with `__call__` instead of a `functools.partial` |
| `test_run_one_step_hands_a_declaring_step_a_fresh_attempt_dir_each_call:436` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_run_one_step_creates_no_attempt_dir_for_a_step_that_does_not_declare_log_dir:449` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_the_engines_log_dir_overrides_document_args_and_the_binding_table:458` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_run_one_step_never_overwrites_an_earlier_attempt_directory:467` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_a_store_with_no_run_id_leaves_the_steps_default:489` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_a_red_verify_through_run_one_step_leaves_its_logs_under_the_run_dir:506` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_run_one_step_hands_a_declaring_step_the_stores_run_id:548` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_the_engines_run_id_overrides_document_args_and_the_binding_table:558` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_a_store_with_no_run_id_leaves_the_steps_run_id_default:570` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_a_step_that_does_not_declare_run_id_is_called_without_it:587` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_the_real_verify_step_hands_its_runner_the_walks_run_and_card_ids:608` | `left` | — | card `ce03275f` (03.4.6.4) |

## Added

`S` is `tests/modules/workflow/application/logic/test_subtask_context.py`; `D` is
`tests/modules/workflow/application/logic/test_document_paths.py`; `U` is
`tests/modules/workflow/domain/test_subtask_summary.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| — | added | `S::test_subtask_context_renames_the_record_fields_the_steps_ask_for` | the whole nine-key table, keys in order |
| — | added | `S::test_the_cards_land_under_the_details_keys_and_leave_the_id_string_alone` | `card` stays the id string; the cards are the same objects |
| — | added | `S::test_the_base_branch_alias_is_the_same_string_the_steps_bind_as_base` | |
| — | added | `S::test_a_subtask_with_no_worktree_yet_binds_none` | |
| — | added | `S::test_commands_default_to_an_empty_list_of_the_tables_own` | a new list per call; the caller's sequence is untouched |
| — | added | `S::test_a_step_binds_only_its_own_parameters_out_of_the_context` | `bind_arguments` over the real context |
| — | added | `D::test_document_paths_are_expanded_from_the_writes_templates` | the stem is `task_stem(card)` |
| — | added | `D::test_only_the_declared_document_inputs_are_computed` | a table: one input, none (with and without a card), declared by a phase with no `writes:` |
| — | added | `D::test_document_paths_refuses` | a table: the missing writing phase, a step, no `writes:`, no card; sorted order; the order of checks |
| — | added | `D::test_an_expand_writes_refusal_propagates` | |
| — | added | `D::test_a_card_whose_id_is_not_a_card_id_raises_value_error` | |
| — | added | `U::test_a_new_summary_is_a_clean_done` | |
| — | added | `U::test_each_summary_has_its_own_lists` | |
| — | added | `U::test_a_subtask_summary_may_report_stopped` | the three statuses, read from the type |
| — | added | `U::test_summaries_compare_by_value` | |
````

- [ ] **Step 2: Run the map meta-test to see it fail**

Run: `timeout 300 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py`
Expected: FAIL for `test_walk.md`, naming `no function test_every_gate_runs_in_order_and_earlier_warnings_stay` and
`no function test_a_broken_verdict_carries_the_gates_own_exception` in
`tests/modules/workflow/application/services/test_gate_evaluation.py` (the parametrized ids are not resolved, only the
function names).

- [ ] **Step 3: Add the gate-evaluation tests**

In `tests/modules/workflow/application/services/test_gate_evaluation.py` (existing tests unchanged):

After the line `WARNED = "phase 'explore' gate 'warning' warned: coverage dipped"`, add:

```python
MIXED = "phase 'explore' gate 'mixed' warned: soft"
CAUTIOUS = "phase 'explore' gate 'cautious' warned: coverage dipped"
```

After the function `blocked`, add:

```python


def empty(result):
    return {}


def mixed(result):
    return {"warn": "soft", "blocked": "x"}
```

At the end of the `test_evaluate_gates` table, after the row with `id="a gate with no name is named by its repr"),`
and before `])`, add:

```python
    pytest.param((empty,),
                 ("fail", {"gate": "empty", "verdict": {}, "message": "phase 'explore' gate 'empty' failed: "}, []),
                 id="an empty mapping fails with an empty message"),
    pytest.param((mixed,), ("warn", {"warnings": [MIXED]}, [MIXED]), id="a warn key wins over the other keys"),
```

At the end of the file, add:

```python


def test_every_gate_runs_in_order_and_earlier_warnings_stay():
    calls: list[str] = []

    def first(result):
        calls.append("first")
        return None

    def cautious(result):
        calls.append("cautious")
        return {"warn": "coverage dipped"}

    def second(card):
        calls.append("second")
        return None

    warnings = ["earlier"]

    verdict = GateEvaluationService().evaluate(explore(first, cautious, second), {"result": {}, "card": "c1"}, warnings)

    assert calls == ["first", "cautious", "second"]
    assert (verdict.kind, verdict.detail) == ("warn", {"warnings": [CAUTIOUS]})
    assert warnings == ["earlier", CAUTIOUS]


def test_a_broken_verdict_carries_the_gates_own_exception():
    boom = ValueError("boom")

    def exploding(result):
        raise boom

    verdict = GateEvaluationService().evaluate(explore(exploding), VALUES, [])

    assert verdict.kind == "broken"
    assert verdict.detail is not None
    assert verdict.detail["error"] is boom
```

- [ ] **Step 4: Run the gate tests and the map meta-test to see them pass**

Run:
```bash
timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_gate_evaluation.py tests/architecture/test_map_rows_name_real_tests.py
```
Expected: all pass (`test_gate_evaluation.py`: 16, 12 table rows plus 4 functions).

- [ ] **Step 5: Close `test_prompt.md` Finding 4**

In `docs/project/engine-test-map/test_prompt.md`, replace:

```markdown
4. **`expand_writes` takes the stem.** No `unlit` test proves the stem a caller passes is `task_stem(card)`
   (`am:dag.py`); that function is `task_stem` in `unlit/modules/runs/application/logic/task_branch.py` (card
   `1608463b`), and no caller passes it yet. Milestone 1, the maintainer's call: the milestone that brings the caller
   proves it.
```

with:

```markdown
4. **`expand_writes` takes the stem.** `expand_writes` is handed the stem, so its own tests cannot prove the stem a
   caller passes is `task_stem(card)` (`am:dag.py`); that function is `task_stem` in `unlit/kernel/logic/task_stem.py`,
   and its caller is `document_paths`. Closed by card `c4d3cf88`:
   `tests/modules/workflow/application/logic/test_document_paths.py::test_document_paths_are_expanded_from_the_writes_templates`
   proves the stem is `task_stem(card)`.
```

- [ ] **Step 6: Close README finding 36**

In `docs/project/engine-test-map/README.md`, replace:

```markdown
36. No test proves that the stem a caller passes to `expand_writes` is `task_stem(card)`. Milestone 1, the
    maintainer's call: the milestone that brings the caller closes it. [test_prompt.md, Finding 4](test_prompt.md#findings)
```

with:

```markdown
36. No test proved that the stem a caller passes to `expand_writes` is `task_stem(card)`. Closed by card `c4d3cf88`:
    `tests/modules/workflow/application/logic/test_document_paths.py::test_document_paths_are_expanded_from_the_writes_templates`
    proves the stem is `task_stem(card)`. [test_prompt.md, Finding 4](test_prompt.md#findings)
```

`test_walk.md` is not added to any README table, and `test_dispatch.md` is not edited.

- [ ] **Step 7: Run the three gates**

Run:
```bash
timeout 600 uv run pytest -q
uv run ruff check
uv run xarch check --strict
git diff --stat HEAD -- docs/project/engine-deviations.md tests/scenario
```
Expected: all pass (the three meta-tests in `tests/architecture/` included); `All checks passed!`;
`OK: no violations`; the last command prints nothing.

- [ ] **Step 8: Commit**

```bash
git add docs/project/engine-test-map/test_walk.md docs/project/engine-test-map/test_prompt.md docs/project/engine-test-map/README.md \
  tests/modules/workflow/application/services/test_gate_evaluation.py
git commit -m "docs: map am's test_walk.py; pin the evaluate_gates cases it tests; close the task_stem finding"
```

---

## Self-review

**Spec coverage.** §4.1 → Task 2 Step 6; §4.2 → Step 8; §4.3 → Step 9; §4.4 → Task 1; §4.5 → Task 2 Step 10; §4.6 →
Task 2 Step 7; §5 (no deviation, `engine-deviations.md` untouched) → Global Constraints, Task 3 Step 7; §6.1 → Task 2
Step 2 (all seven tests); §6.2 → Step 3 (all five, the refusal table's six rows in the spec's order); §6.3 → Step 4
(all four); §6.4 → Task 3 Step 3 (two rows, two functions); §7.1 → Task 3 Step 1 (30 rows, the aliases, findings,
where-each-name-went, 15 added rows); §7.2 → Task 1 Step 6, Task 3 Steps 5-6; §9's three tasks are Tasks 1-3; §10's
gates close every task.

**Placeholders.** None: every code and map step carries its full text; the dry run applied exactly this text.

**Type consistency.** `task_stem(card: object) -> str` (Task 1) is what `document_paths` imports (Task 2);
`document_paths(workflow, card)` and `subtask_context(subtask, repo_dir, commands=(), *, card=None, parent_story=None)`
match the tests; the test names in `test_walk.md` match Tasks 2 and 3 exactly.

**Review Focus.** Each of the five lines is pinned by a named test in Task 2.

**Dry run.** All three tasks' code was applied on this card's base: `timeout 600 uv run pytest -q`,
`uv run ruff check` and `uv run xarch check --strict` were green, then the tree was restored.
<!-- task-pipeline: validated -->
