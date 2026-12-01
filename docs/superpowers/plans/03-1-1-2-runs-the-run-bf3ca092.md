# 03.1.1.2 runs: the run and card records — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am`'s `models.py` (the cancel helpers, the run-state tree and the board-card records) and its 87 tests into `unlit`, along the profile's parts, with behaviour unchanged except for the one context variable the spec leaves out.

**Architecture:** The cancel helpers go to `unlit/kernel/logic/canceled.py` (pure functions two modules need). The run-state records (`Status` … `Run`) go to `unlit/modules/runs/domain/models.py`, built on a private pydantic base with `extra="forbid"`. The board-card records `Card` and `CardNode` are defined in `unlit/modules/runs/domain/published.py`, which also re-exports the ten run names other modules will use; `unlit/modules/runs/contract/__init__.py` re-exports the same twelve names. Every test is unit tier. The test map `docs/project/engine-test-map/test_models.md` records where each `am` test went.

**Tech Stack:** Python 3.13, pydantic `>=2.9` (2.14.4 is already in `uv.lock` through `typer`), pytest, ruff (line length 140; its `PT` rules want `parametrize` names as one comma-separated string and rows as a list), xarch (`uv run xarch`). The `am` source is the read-only checkout `/home/mtts/Code/agent-manager-pin`: never edit, import or install it. You do not need to open it: every line you need is in this plan.

**Spec:** `docs/superpowers/specs/03-1-1-2-runs-the-run-bf3ca092.md` (prepended in full below, under "The spec").

**How this plan was made:** every file below was written and run before it was put here, in a scratch copy of this worktree at `ef3c9c0`. With all six tasks applied, `uv run pytest -q` gave `3550 passed`, `uv run ruff check` gave `All checks passed!`, `uv run xarch check --strict` gave `OK: no violations`, and the contract import printed the twelve names. Each task's intermediate state was also checked on its own: its RED step fails with `ImportError`, and its GREEN step leaves the three gates green.

Two things the scratch run taught, which the code below already follows:

- The guard test (`tests/architecture/test_rules.py`, run by `uv run pytest`) reports `getattr(<module>, name)` in a test as a **dynamic import** under `strict:`, and fails. So no test looks a name up on a module: the identity table holds the record class itself, and the re-export test lists each `published.X` / `models.X` pair as a row. `getattr` on a record *instance* (in `test_a_run_config_payload_without_a_key_loads_its_default`) is not reported.
- ruff's `DTZ001` rejects `datetime(2026, 9, 23, 10, 0)` with no `tzinfo`. The naive datetime that `test_round_trip_survives_a_naive_started_at` needs is built with `datetime.fromisoformat("2026-09-23T10:00:00")`, which no `DTZ` rule reports.

## The spec (prepended verbatim)

The whole spec follows, unchanged, between the two rules. The plan does not depart from it, except where it says so under "Departures" below.

---

# 03.1.1.2 runs: the run and card records — spec

Card `bf3ca092`, milestone 1 (inner rings) of phase 03, second subtask of its first story. Built on `ef3c9c0`.
Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited as *design*, by line). Board
records: `docs/project/board-contract.md` section 2 (cited as *contract*, by line). Source: `am` at `74cc2a0`, the
read-only checkout `/home/mtts/Code/agent-manager-pin`, cited as `am:<path>:<line>` with paths under
`src/agent_manager/` and `tests/`. Never edit, import or install it.

## Intent

`am:models.py` (310 lines) comes over with its 87 tests (`am:tests/test_models.py`). That file holds:

- the run-cancel status helpers;
- the run-state tree `Run → StoryRun → SubtaskRun → PhaseRun → Attempt → Dispatch`, with `RunConfig` and
  `HarnessAssignment`;
- the engine's view of a board card, `Card` and `CardNode`.

The behaviour stays the same: the same fields, defaults, bounds, validation and normalisation. Only the layout
changes, along the profile's parts. Each part was confirmed with `uv run xarch where` and by a trial on a scratch
copy, which left all three gates green.

The one thing not brought over is the `max_limit_wait_default` context variable (`am:models.py:182-193`).
`RunConfig.max_limit_wait_hours` read it at construction. The card says a context variable is not a record rule.
Without it, a new `RunConfig` records `0.0` unless it is given a value, and the CLI that set the variable comes
with milestone 5. The test map records this as a finding.

## Inherited constraints

| Constraint | Source |
|---|---|
| Pure code goes to `domain/` or `application/logic/`; code that touches the outside goes behind a port in `adapters/` | design l. 138-140 |
| The run and card records go to `kernel/` only if more than one module names them **and** they pass the profile's own test ("carries no module's meaning") | design l. 148, 152-154 |
| `pydantic` only where records are validated on the way in or out, at the bound `am` uses (`pydantic>=2.9`, `am:pyproject.toml:22`); `pygents` and `grafo` not used in this milestone | design l. 57-59, 152-153; card |
| The engine speaks as `unlit`: where `am` writes `am`/`brd`/`AM_`/`am-key:` in text a person, an agent or a repository sees, write `unlit`/`UNLIT_`/`unlit-key:`. No other word changes | design l. 112-119 |
| No `#` comments, contract-only docstrings, every guard on | design l. 60 |
| A move may change layout, never behaviour | design l. 161-162; card |
| Tests are reshaped into this repository's tiers and shapes: no private names, no exemption, no new tier | design l. 177-181, 89-93 |
| The test map: every `am` test is listed against the `unlit` test that proves the same thing, or as `left` with the reason. A behaviour no `unlit` test proves is a finding | design l. 186-191 |
| Milestone 0's recordings (`tests/scenario/`) are frozen | design l. 192 |
| `Card`: `id` is a non-empty string, `title` a string, `status` a non-empty free string. `parent_id` and `description` may be `None`. `blocked_by` defaults to `[]`. `created_at` is a string or `None`, kept as printed. Unknown fields are ignored | contract l. 13-27 |
| A tree node has the card's fields minus `parent_id`, plus `children` (default `[]`) | contract l. 29-34 |
| Nothing is wired into `unlit/cli/` or `unlit/bootstrap/`; no command is added | card |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of this card | design l. 54-56; card |

## Placement (verified with `uv run xarch where` and a scratch-copy trial)

| `am` name | Goes to | Why |
|---|---|---|
| `CANCELED`, `LEGACY_CANCELED`, `CANCELED_STATUSES`, `is_canceled`, `canonical_status` (`am:models.py:26-47`) | `unlit/kernel/logic/canceled.py` | These are top-level functions, and a `domain/` holds classes: the trial reported a `weak` `parts.domain.holds` finding for each, which fails `--strict`. Two or more modules need them (`runs`: `orchestrate`, `comments`; `runstore`: `store/checkpoints`, `store/queries`), which is the `kernel/logic/` litmus. The three constants travel with the functions that read them. `Status` in `runs/domain/` imports `canonical_status` from here, which a `domain/` may do. |
| `Status`, `PhaseKind`, `AttemptStatus`, `Launcher`, `HarnessSeconds`, the private shared base (`_Model`), `Dispatch`, `Attempt`, `PhaseRun`, `SubtaskRun`, `StoryRun`, `HarnessAssignment`, `RunConfig`, `Run` | `unlit/modules/runs/domain/models.py` | They are validation invariants of the run's records, with no database and no clock. `kernel/` fails its own litmus here: a run record is not "a primitive with no business meaning". So the profile overrides design l. 148, which design l. 153-154 allows (flagged below). |
| `Card`, `CardNode` | `unlit/modules/runs/domain/published.py` (defined there) | The engine hands the board's card to other modules as it is (`workflow`'s walk and prompt), with nothing to reshape: that is the `published.py` litmus. |
| The names other modules will use: `Attempt`, `Dispatch`, `HarnessAssignment`, `Launcher`, `PhaseRun`, `Run`, `RunConfig`, `Status`, `StoryRun`, `SubtaskRun` | re-exported, not redefined, by `unlit/modules/runs/domain/published.py`, listed in its `__all__` | In `am` they are named by `harness` (`harness/base.py`, `harness/launcher.py`), `workflow` (`dispatch.py`, `runtime/walk.py`) and `runstore` (`store/*`). `PhaseKind`, `AttemptStatus` and `HarnessSeconds` are field types only, so they stay unpublished. |
| Everything `published.py` lists | re-exported by `unlit/modules/runs/contract/__init__.py`, with the same `__all__` | The `contract/` may import only `domain/published` (it may not import `domain/models`). |
| `DEFAULT_MAX_LIMIT_WAIT_HOURS`, `max_limit_wait_default`, `_default_max_limit_wait` (`am:models.py:182-193`) | **left** for milestone 5 (`runs`: the `run` command, design l. 175) | It is a context variable that the CLI sets from `--max-limit-wait`. It is not a record rule (card). |

The trial showed:

- A unit test may import `pydantic.ValidationError`, and doing so is needed. A bare `pytest.raises(ValueError)` trips
  ruff's `PT011`.
- The no-twins guard does not fire against the board module's `Card` dataclass.
- A `contract/__init__.py` with re-exports, and no test of its own, raises no strict finding.

### Files

| File | Action |
|---|---|
| `pyproject.toml` | `dependencies = ["pydantic>=2.9", "typer"]` |
| `uv.lock` | `uv lock` (not `--upgrade`). The only change is `pydantic` (`>=2.9`) in `unlit`'s `dependencies` and `requires-dist`. pydantic 2.14.4 is already locked through `typer` |
| `unlit/kernel/logic/canceled.py` | new |
| `unlit/modules/runs/domain/models.py` | new |
| `unlit/modules/runs/domain/published.py` | new |
| `unlit/modules/runs/contract/__init__.py` | now holds the re-exports (it is empty today) |
| `tests/kernel/logic/__init__.py` | new, empty |
| `tests/kernel/logic/test_canceled.py` | new, unit |
| `tests/modules/runs/domain/test_models.py` | new, unit |
| `tests/modules/runs/domain/test_published.py` | new, unit |
| `docs/project/engine-test-map/test_models.md` | new |

## Behaviour

Unless a row below says otherwise, each record behaves exactly as `am:models.py` at the cited line.

### B1. `unlit.kernel.logic.canceled`

- `CANCELED == "canceled"` and `LEGACY_CANCELED == "cancelled"`, both exact `str`. `CANCELED_STATUSES` is the
  `frozenset` of the two.
- `is_canceled(status: str | None) -> bool` is `True` only for an exact member of `CANCELED_STATUSES`. There is no
  case folding and no stripping, and `None` gives `False`.
- `canonical_status(status: Any) -> Any` returns `CANCELED` for a value equal to `"cancelled"`. It returns every
  other value **itself** (the same object), whatever its type, unhashable values included.

### B2. The run-state records, `unlit.modules.runs.domain.models`

- All of them share a base with `extra="forbid"`: an unknown key is a validation error naming that key, at every
  level of the tree. The base stays private, and no test names it.
- `Status`: the literal `pending, started, done, failed, escalated, stopped, canceled`, in that order. A before-
  validator runs `canonical_status` on it, so exactly `"cancelled"` loads, and dumps, as `"canceled"`. Near misses
  are rejected: `"Cancelled"`, `"CANCELLED"`, padded spellings, `None`, `1`, `["cancelled"]` and `{}`. The rejection
  message lists every canonical status quoted, and does not list `'cancelled'`.
- `PhaseKind` is `agent | deterministic`. `AttemptStatus` is `started, ok, schema_invalid, gate_failed,
  harness_error`, in that order, with no `stopped` and no cancel spelling. `Launcher` is `direct, bwrap, unshare,
  container`. `HarnessSeconds` is a finite float `> 0`, with no other bound.
- `Dispatch` has `harness`, `model` and `role` (each non-empty), `cwd`, `prompt_path` and `result_path` (`Path`),
  and `timeout` (default `1800.0`, finite, `> 0`). Its fields are listed at `am:models.py:100-109`.
- `Attempt` has these fields, `am:models.py:120-130`, exactly eight of them:
  - `n`: a strict `int > 0`. A `bool` or a string is rejected.
  - `dispatch`.
  - `status`: an `AttemptStatus`, default `started`.
  - `exit_code`: `int | None`. A negative signal code is kept.
  - `duration`: `float | None`, finite and `>= 0`.
  - `prompt_path`, `result_path` and `stdout_path`: each `Path | None`.

  A retired key (`tokens_in`, `tokens_out` or `cost`) is rejected.
- `PhaseRun` (`am:models.py:133-150`) has:
  - `name`, non-empty.
  - `kind`.
  - `status`, default `pending`.
  - `started_at` and `ended_at`, each `datetime | None`. A naive datetime round-trips unchanged.
  - `detail`, `str | None`.
  - `attempts`, a list, empty by default and separate for each instance.
- `SubtaskRun` has `card_id`, `branch` and `base_branch` (each non-empty), `status`, `worktree_path` (`Path | None`)
  and `phases`. Its fields are at `am:models.py:153-161`.
- `StoryRun` has `card_id` (non-empty), `title` (any string), `level` (`int >= 0`), `status`, `tip_branch` and
  `subtasks`. Its fields are at `am:models.py:164-172`.
- `HarnessAssignment` has `harness` and `model`, each non-empty.
- `RunConfig` (`am:models.py:196-244`) has these fields:
  - `max_concurrent_stories`: default `4`, `> 0`.
  - `dry_run`: default `False`.
  - `launcher`: default `direct`.
  - `harness_map`: a dict of `HarnessAssignment`, which also accepts plain dicts.
  - `story_id`: `str | None`.
  - `verify`: a `list[str]`, kept verbatim with order, duplicates, whitespace and `""` intact. Default `[]`.
  - `allow_no_verification`: default `False`.
  - `isolation_warning`: `str | None`.
  - `harness_timeout`: `HarnessSeconds | None`.
  - `harness_timeouts`: a dict from a non-empty phase name to `HarnessSeconds`, default `{}`.
  - `max_limit_wait_hours`: **a plain default of `0.0`**, `>= 0`, finite.

  Every field has a default. A payload that lacks any of them loads with that default.
- `Run` (`am:models.py:247-267`) has:
  - `id`, `workflow`, `base_branch` and `branch_prefix`, each non-empty.
  - `repo_dir`, a `Path`.
  - `status`.
  - `started_at`.
  - `config`: a fresh `RunConfig` for each instance.
  - `milestone_id`: `str | None`.
  - `stories`.

  A full tree round-trips through `model_dump(mode="json")` and `model_validate` to an equal `Run`.
- Every identity string listed in `am:tests/test_models.py:535-550` rejects `""`, with the error located on that
  field alone.

### B3. The board-card records, `unlit.modules.runs.domain.published`

- `Card` and `CardNode` are pydantic models with `extra="ignore"`, which is not the shared run-record base.
  Unknown keys such as `updated_at` and `assignee` are dropped, not kept and not dumped. Their fields:
  - `Card`: `id` (non-empty), `title` (any string), `status` (non-empty free string, any board vocabulary,
    `on_hold` included), `parent_id` (`None` by default), `description` (`None` by default), `blocked_by` (`[]`,
    separate for each instance) and `created_at` (a `str | None` kept as printed, never parsed into a datetime).
  - `CardNode`: the same fields minus `parent_id`, plus `children: list[CardNode]` (`[]` for each instance), and it
    parses nesting to any depth.
- `published.__all__` lists exactly `Attempt`, `Card`, `CardNode`, `Dispatch`, `HarnessAssignment`, `Launcher`,
  `PhaseRun`, `Run`, `RunConfig`, `Status`, `StoryRun` and `SubtaskRun`. Each re-exported name **is** the object
  defined in `models.py`, not a copy or a subclass.
- `unlit.modules.runs.contract` re-exports the same names, with the same `__all__`.

### B4. Text and docstrings

- Docstrings state the contract only, so the following go: spec section marks (`§9`, `D5`), card numbers
  (`33dc5549`), the `pydantic`-rather-than-dataclass rationale, and "journal lines written before this field".
  Where `am` explains a default by older payloads, the docstring says "a payload without this key loads with the
  default" instead.
- Wording changes, per design l. 112-119:
  - `RunConfig.isolation_warning` (`am:models.py:220`): `am status` and `am resume` become `unlit status` and
    `unlit resume`.
  - `Card`'s docstring describes a card as the board's `show` returns it (`unlit show`), and points to
    `docs/project/board-contract.md` section 2.
  - `CardNode`'s docstring describes a node of the board's `tree` (`unlit tree`).
  - No other word of text changes.
- `RunConfig.max_limit_wait_hours`'s docstring says: "The longest wait for a usage-limit reset before the phase
  escalates; 0 never waits."

### Error paths

Every refusal is a `pydantic.ValidationError` (a `ValueError`), raised on construction or on `model_validate`. Its
`errors()` locate the offending field, and its message names the allowed literals where the field is a literal. Each
refusal in `am:tests/test_models.py` stays a refusal, and each acceptance stays an acceptance. `is_canceled` and
`canonical_status` never raise.

## Tests

Every test is **unit tier**. Each lives under `tests/kernel/logic/` or `tests/modules/runs/domain/`, which
`xarch where` gives the unit tier. Each builds a record (or calls a pure function) and asks it, with no I/O, no
clock and no fakes (`docs/project/testing.md` l. 37, 179). A test imports only from its part's allowed list, plus
`pydantic.ValidationError` and `typing`.

Reshaping rules:

- Every `#` comment of `am`'s test file is dropped.
- A `for bad in (...)` loop becomes a `parametrize` table. Every row is a `pytest.param(..., id="<a sentence stating
  the outcome>")` (`testing.md` l. 190-198), including the rows of `am`'s existing parametrized tests.
- `from agent_manager import models` and `models.X` become direct imports of the names.
- Builder helpers stay plain module-level functions of the test file. Examples are `_dispatch` and `_full_run`, which
  may be renamed to `a_dispatch` and `a_full_run`. They are not fakes.
- In test literals and test names, `brd` becomes `unlit`, or `board` in a test name:
  - `"Add the brd board adapter"` becomes `"Add the unlit board adapter"`.
  - `"the only caller of brd"` becomes `"the only caller of unlit"`.
  - `test_brd_models_*` becomes `test_board_card_models_*`.
  - `..._brd_show_payload...` becomes `..._show_payload...`.
- `"/home/dev/agent-manager"` and every other literal stay as they are.

### `tests/kernel/logic/test_canceled.py`

1. `test_canceled_constants`: from `am`, with the same assertions.
2. `test_is_canceled`: one table that merges `am`'s `test_is_canceled_true` and `test_is_canceled_false` (2 + 12
   rows).
3. `test_canonical_status_maps_the_legacy_spelling`: `"cancelled"` gives `"canceled"`.
4. `test_canonical_status_returns_any_other_value_itself`: one row per value, asserting `is`. The rows are
   `"canceled"`, `"started"`, `"Cancelled"`, `None`, `1`, `["cancelled"]` and `{"status": "cancelled"}`.

Tests 3 and 4 together are `am`'s `test_canonical_status_maps_only_the_legacy_spelling`.

### `tests/modules/runs/domain/test_models.py`

Every `am` test below keeps its name and its assertions, unless the note says otherwise. Where `am` asserts on
`str(excinfo.value)` or `errors()[...]["loc"]`, so does `unlit`.

Dispatch (`am` l. 39-102):

- `test_dispatch_carries_the_six_launch_coordinates`
- `test_dispatch_requires_harness_and_role`
- `test_dispatch_carries_an_explicit_timeout`
- `test_dispatch_defaults_its_timeout_so_older_journal_lines_still_load`
- `test_dispatch_rejects_a_useless_timeout`: a table with the rows `0`, `-1.0`, `inf` and `nan`, each with
  `loc == [("timeout",)]`.

Attempt (`am` l. 105-213):

- `test_attempt_in_flight_has_no_terminal_fields`
- `test_attempt_records_a_finished_outcome`
- `test_attempt_requires_n_and_dispatch`
- `test_attempt_rejects_a_non_numeric_n`
- `test_attempt_rejects_a_bool_n`
- `test_attempt_numbers_start_at_one`: a table with the rows `0` and `-1`.
- `test_attempt_rejects_a_negative_duration`
- `test_attempt_rejects_a_nan_or_infinite_duration`: a table with the rows `nan` and `inf`.
- `test_attempt_keeps_a_signal_exit_code`
- `test_attempt_rejects_an_unknown_status_naming_the_allowed_set`
- `test_attempt_carries_exactly_eight_fields_and_no_usage`
- `test_attempt_itself_still_forbids_a_retired_usage_key`: a table with the rows `tokens_in`, `tokens_out` and
  `cost`.

PhaseRun and SubtaskRun (`am` l. 216-302, 878-885):

- `test_phase_in_flight_has_no_end_time`
- `test_phase_defaults_to_pending_with_no_attempts`
- `test_phase_rejects_an_unknown_status_naming_the_allowed_set`
- `test_phase_rejects_an_unknown_kind`
- `test_phase_requires_a_name`
- `test_phase_carries_the_reason_it_failed`
- `test_subtask_holds_its_phases_in_order`
- `test_subtask_defaults_to_pending_with_no_worktree_yet`
- `test_subtask_requires_a_card_id`
- `test_subtask_rejects_an_empty_card_id`

Run, RunConfig and StoryRun (`am` l. 305-510):

- `test_minimal_run_needs_only_its_identity_fields`
- `test_a_run_without_a_milestone_id_defaults_to_none_and_a_given_one_round_trips`
- `test_run_requires_an_id`
- `test_run_rejects_an_empty_id`
- `test_run_rejects_a_non_list_stories`
- `test_run_config_accepts_a_populated_harness_map`
- `test_run_config_rejects_zero_concurrency`
- `test_run_config_rejects_an_unknown_launcher`
- `test_run_config_accepts_and_round_trips_the_unshare_launcher`
- `test_run_config_rejects_a_harness_map_entry_missing_its_model`
- `test_run_config_story_id_defaults_to_none`
- `test_run_config_accepts_a_story_id`
- `test_run_config_rejects_a_non_string_story_id`: a table with the rows `123` and `["2aeb8b6e"]`.
- `test_run_config_verify_defaults_to_an_empty_list_and_the_opt_out_to_false`
- `test_run_config_keeps_a_verify_list_verbatim`
- `test_run_config_rejects_a_non_list_verify`: a table with the rows `"true"`, `[1]` and `None`.
- `test_run_config_accepts_allow_no_verification_true`
- `test_run_config_isolation_warning_defaults_to_none_and_round_trips`
- `test_story_rejects_a_negative_level`
- `test_empty_identity_strings_are_rejected_everywhere`: the 14-row table. The row ids are `Model.field` sentences.
  The test builds the record class from a table column that holds the class itself, not from `getattr` on a module.

The whole tree (`am` l. 569-748):

- `test_full_tree_preserves_nesting_and_subtask_order`
- `test_full_run_round_trips_through_json`
- `test_round_trip_survives_a_naive_started_at`
- `test_round_trip_keeps_an_in_flight_attempt_in_flight`
- `test_journal_coordinates_are_reachable_from_the_tree`
- `test_unknown_fields_are_rejected_at_every_level`
- `test_nested_collection_defaults_are_per_instance`

Status (`am` l. 984-1157):

- `test_every_status_carrying_model_accepts_stopped`
- `test_status_literal_is_canonical`
- `test_attempt_status_does_not_pick_up_stopped`
- `test_status_normalises_legacy_cancelled`: a table with the rows `CANCELED` and `LEGACY_CANCELED`. Its values
  are imported from `unlit.kernel.logic.canceled`.
- `test_status_normalises_legacy_cancelled_from_a_raw_payload`
- `test_status_does_not_normalise_near_misses`: the 8 rows.
- `test_attempt_status_does_not_pick_up_cancelled`: the 2 rows.

Harness timeouts and the limit wait (`am` l. 1161-1270):

- `test_run_config_harness_timeouts_default_to_none_and_empty`
- `test_run_config_accepts_a_harness_timeout_and_per_phase_map`
- `test_run_config_accepts_a_harness_timeout_below_the_cli_floor`
- `test_run_config_rejects_a_non_finite_or_non_positive_harness_timeout`: 4 rows.
- `test_run_config_rejects_an_empty_phase_key`
- `test_run_config_loads_a_payload_written_before_harness_timeouts`
- `test_run_config_max_limit_wait_defaults_to_never_waiting_and_is_bounded_below`: `am`'s three assertions. Added
  rows reject `nan` and `inf`, which `am` declares (`allow_inf_nan=False`) but does not test.

Added:

- `test_a_recorded_run_config_keeps_its_own_max_limit_wait`: `RunConfig(max_limit_wait_hours=1)` gives `1`.
  `RunConfig.model_validate({"max_limit_wait_hours": 6})` gives `6`. `RunConfig.model_validate({})` gives `0.0`.
  This is the part of `am`'s l. 1260 test that does not use the context variable.
- `test_a_run_config_payload_without_a_key_loads_its_default`: a table with one row per `RunConfig` field. Each row
  deletes that key from `RunConfig().model_dump(mode="json")`, validates the payload, and asserts the field's
  default. `am` proves this only for `isolation_warning` and the two timeout keys. The rows `verify`,
  `allow_no_verification`, `story_id` and `max_limit_wait_hours` are new.

### `tests/modules/runs/domain/test_published.py`

From `am`, with the names changed as in the reshaping rules above:

- `test_card_parses_a_show_payload_and_ignores_unknown_fields`
- `test_card_status_is_an_open_string_not_the_run_lifecycle_literal`: a table with 5 rows.
- `test_card_defaults_a_top_level_card_to_no_parent`
- `test_card_requires_id_title_and_status`
- `test_card_rejects_empty_id_and_status`: a table with the rows `id` and `status`.
- `test_card_node_nests_milestone_story_subtask_depth`
- `test_card_node_has_no_parent_id_field`
- `test_card_node_children_default_is_per_instance`
- `test_board_card_models_default_blocked_by_to_empty_and_created_at_to_none`: the rows `Card` and `CardNode`.
- `test_board_card_models_blocked_by_default_is_per_instance`: the rows `Card` and `CardNode`.
- `test_card_parses_blocked_by_and_created_at_from_a_show_payload`
- `test_card_node_parses_blocked_by_and_created_at_at_every_depth`
- `test_board_card_models_still_ignore_unknown_keys_alongside_the_new_fields`: the rows `Card` and `CardNode`.

Added:

- `test_published_hands_out_the_run_records_themselves`: `published.__all__` equals the B3 list as a set. Each
  re-exported name is the object of the same name in `models` (`is`). This is the unit-tier proof of the
  re-export. The `contract/` adds no test, because its tier is integration and holds `Result` tables only
  (`xarch where tests/modules/runs/contract/...`). Verification below imports it instead.

## The test map, `docs/project/engine-test-map/test_models.md`

It follows the shape of `test_limits.md`:

1. A title and a source line.
2. A `Findings` heading at the top.
3. A "Where each class went" table (the Placement table above).
4. A `Tests` table with the columns `am` test (`name:line`), verdict (`moved` / `added` / `left`), `unlit` test
   (`path::name`) and note. It has one row for each of the 87 `am` test functions, in `am`'s order, plus one row for
   each added test.

The rows that are not a plain `moved`:

- `test_is_canceled_true:1048` and `test_is_canceled_false:1069` are both `moved` to
  `tests/kernel/logic/test_canceled.py::test_is_canceled`, a merged table.
- `test_canonical_status_maps_only_the_legacy_spelling:1135` is `moved` and split into the two `canonical_status`
  tests.
- `test_importing_models_needs_no_environment_and_no_disk:751` is `left`. Its rule ("no environment, no disk at
  import") is now the `uses.never` list that `xarch check --strict` holds `domain/` and `kernel/logic/` to (no
  `os.environ`, no `os.getenv`, no `open`). The guard test `tests/architecture/test_rules.py` runs that check.
  The test itself patches `os.environ` and juggles `sys.modules`, which a unit test may not do.
- `test_a_new_run_config_records_the_cli_default_but_a_recorded_one_keeps_its_own:1260` is `left` in part. The
  context-variable half is left for milestone 5 (the `run` command, design l. 175). The recorded-value half is
  `moved` to `test_a_recorded_run_config_keeps_its_own_max_limit_wait`.

`Findings`:

- "A new `RunConfig` no longer picks up the CLI's `--max-limit-wait` by itself. `am` read it from the
  `max_limit_wait_default` context variable (`am:models.py:185`), which is not brought over. Until milestone 5, a
  `RunConfig` built without a value records `0.0`. Milestone 5 must pass the flag's value when it builds the config
  (or restore the variable outside `domain/`). No `unlit` test proves the CLI default reaching a new run until
  then."
- No other finding, provided the tests above land.

## Out of scope

- Every caller of these records: the store, replay and queries (milestone 2); the launcher and harness adapters
  (milestone 3); dispatch, walk and prompt (milestone 4); census, dag, orchestrate, bases, integration, comments and
  the CLI (milestone 5, or sibling cards of milestone 1).
- The board interface, its six operations, its in-memory fake and `BoardComment` (roadmap item 3.7, a sibling card).
  This card only defines the `Card` and `CardNode` records that interface returns.
- The `max_limit_wait_default` context variable and `--max-limit-wait` (milestone 5).
- `am:paths.py`, which `am:models.py`'s docstring mentions, and any path derivation.
- Anything in `unlit/cli/` or `unlit/bootstrap/`, `tests/scenario/`, the profile, the guard test, and any existing
  test.

## Calls flagged for the maintainer

1. **Records in `runs/domain/`, not `kernel/`.** Design l. 148 sends "the run and card records that more than one
   module names" to `kernel/`. The profile's kernel litmus ("a primitive with no business meaning") refuses them,
   and the card's default placement agrees. So they live in `runs/domain/models.py`, and other modules reach them
   through `runs/domain/published.py` and `runs/contract/`. As a result, `harness`, `workflow` and `runstore` will
   name `runs`' contract, even though design l. 123-131 draws `runs` above them. Their adapters may do that ("any
   module's `contract/`"), but it is worth a look before milestone 2.
2. **The cancel helpers in `kernel/logic/canceled.py`.** A `domain/` may not hold top-level functions, and two
   modules use them. The three constants go with the functions rather than into a separate `kernel/` file, and
   `xarch check --strict` accepts that.
3. **The context variable left out** (Findings above).

## Review Focus

1. A raw JSON journal payload with `"status": "cancelled"` must load as `canceled` at every depth, and dump back as
   `canceled`. Proved by `test_status_normalises_legacy_cancelled` and its raw-payload sibling.
2. An older `RunConfig` payload missing any later key must load with that key's default. Proved by the added table
   `test_a_run_config_payload_without_a_key_loads_its_default`.
3. `max_limit_wait_hours` must refuse `nan` and `inf`, as well as negatives. Proved by the added rows.
4. A run-state payload with an unknown key must fail, while a board card with one must load and drop it. Proved by
   `test_unknown_fields_are_rejected_at_every_level` and `test_board_card_models_still_ignore_...`.
5. Each name re-exported by `published` and `contract` must be the same class, not a copy. A copy would make
   `isinstance` checks fail across modules. Proved by `test_published_hands_out_the_run_records_themselves`, plus the
   contract import in Verification.

## Verification

```
uv run pytest -q
uv run ruff check
uv run xarch check --strict
uv run python -c "import unlit.modules.runs.contract as c; print(sorted(c.__all__))"
```

The first three must pass. `xarch check --strict` must report no `strict:` finding, in particular no
`parts.domain.holds` finding and no untested file. The last command must print the twelve B3 names.

---

## Departures from the spec

1. `test_published_hands_out_the_run_records_themselves` is a table (one row per re-exported run name, the row holding `published.X` and `models.X`) rather than one test that loops with `getattr` over `__all__`. The spec's wording ("each re-exported name is the object of the same name in `models` (`is`)") is kept; the shape changes because the guard test fails on `getattr` on a module (see "How this plan was made"). It proves the same thing.
2. The test-map row for `test_a_new_run_config_records_the_cli_default_but_a_recorded_one_keeps_its_own:1260` has the verdict `left`, with its note opening "left in part", and names the `unlit` test that takes the recorded-value half. The spec's three verdicts (`moved` / `added` / `left`) are kept.

## Global Constraints

- No `#` comments in any file you write (this includes `# noqa` and `# type: ignore`). Docstrings state the contract only: no spec section marks (`§9`, `D5`), no card numbers, no pydantic-versus-dataclass rationale, no "journal lines written before this field" (say "a payload without this key loads with the default" instead).
- Wording, design l. 112-119: in `RunConfig.isolation_warning`'s docstring, `am status` / `am resume` become `unlit status` / `unlit resume`; `Card`'s docstring names the board's `show` (`unlit show`) and points to `docs/project/board-contract.md` section 2; `CardNode`'s names the board's `tree` (`unlit tree`). No other word changes. In test literals and names, `brd` becomes `unlit` (or `board` in a test name); `"/home/dev/agent-manager"` and every other literal stay.
- `pyproject.toml`: `dependencies = ["pydantic>=2.9", "typer"]`. `uv lock` (never `--upgrade`); the only `uv.lock` change is `pydantic` in `unlit`'s `dependencies` and `requires-dist`.
- `RunConfig.max_limit_wait_hours` is a plain `default=0.0`, `ge=0`, `allow_inf_nan=False`. No context variable, no `DEFAULT_MAX_LIMIT_WAIT_HOURS`.
- `_Model` (the shared `extra="forbid"` base) stays private, and no test names it. `Card` and `CardNode` are plain `BaseModel`s with `extra="ignore"`.
- Tests are unit tier only: build a record or call a pure function and ask it; no I/O, no clock, no fakes. A test imports only its part's allowed list (`tests/kernel/logic/`: `unlit.kernel.logic` and `unlit.kernel`; `tests/modules/runs/domain/`: `unlit.modules.runs.domain`, `unlit.kernel`, `unlit.kernel.logic`), plus `pydantic.ValidationError`, `typing`, `json`, `datetime`, `pathlib` and `pytest`.
- Every table row is `pytest.param(..., id="<a sentence stating the outcome>")`. No `getattr` on a module in a test. Builders are plain module-level functions of the test file (`a_dispatch`, `a_full_run`, `a_bare_run`), not fakes.
- Do not touch `tests/scenario/`, the profile (`architecture/unlit/unlit.yaml`), `tests/architecture/test_rules.py`, `unlit/cli/`, `unlit/bootstrap/`, or any existing test. Add no command.
- New empty files (`tests/kernel/logic/__init__.py`) are zero bytes.
- Gates, green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`. Stop a stuck run with `timeout` (for example `timeout 600 uv run pytest -q`), never with `pkill`/`killall`.

## Review Focus

The spec's own Review Focus names the five inputs most likely to bite. Each one is pinned by a test in the task that owns the code:

1. A raw JSON journal payload with `"status": "cancelled"` must load as `canceled` at every depth and dump back as `canceled` — `test_status_normalises_legacy_cancelled` (both rows) and `test_status_normalises_legacy_cancelled_from_a_raw_payload` (Task 4).
2. An older `RunConfig` payload missing any later key must load with that key's default — the added table `test_a_run_config_payload_without_a_key_loads_its_default`, one row per field (Task 4).
3. `max_limit_wait_hours` must refuse `nan` and `inf` as well as negatives — the added rows of `test_run_config_max_limit_wait_defaults_to_never_waiting_and_is_bounded_below` (Task 4).
4. A run-state payload with an unknown key must fail, while a board card with one must load and drop it — `test_unknown_fields_are_rejected_at_every_level` (Task 4) and `test_board_card_models_still_ignore_unknown_keys_alongside_the_new_fields` (Task 5).
5. Each name re-exported by `published` and `contract` must be the same object, not a copy, or `isinstance` fails across modules — `test_published_hands_out_the_run_records_themselves` (Task 5) and the contract import in Task 6's verification.

## File structure

| File | Task | Responsibility |
|---|---|---|
| `unlit/kernel/logic/canceled.py` | 1 | `CANCELED`, `LEGACY_CANCELED`, `CANCELED_STATUSES`, `is_canceled`, `canonical_status` |
| `tests/kernel/logic/__init__.py` | 1 | empty package marker |
| `tests/kernel/logic/test_canceled.py` | 1 | 4 unit tests (am's 5, two merged, one split) |
| `pyproject.toml`, `uv.lock` | 2 | `pydantic>=2.9` in `dependencies` |
| `unlit/modules/runs/domain/models.py` | 2, 3, 4 | the literals and `HarnessSeconds`, `_Model`, `Dispatch`, `Attempt` (2); `PhaseRun`, `SubtaskRun`, `StoryRun` (3); `HarnessAssignment`, `RunConfig`, `Run` (4) |
| `tests/modules/runs/domain/test_models.py` | 2, 3, 4 | Dispatch and Attempt tests (2); phase, subtask, story and status tests (3); run, config, tree, cancel and timeout tests (4) |
| `unlit/modules/runs/domain/published.py` | 5 | `Card`, `CardNode`; re-exports the ten run names; `__all__` of twelve |
| `unlit/modules/runs/contract/__init__.py` | 5 | re-exports the same twelve names (it is an empty file today) |
| `tests/modules/runs/domain/test_published.py` | 5 | the board-card tests and the re-export test |
| `docs/project/engine-test-map/test_models.md` | 6 | test map for `am:tests/test_models.py` |

---

### Task 1: The cancel helpers in `kernel/logic/`

**Files:**
- Create: `unlit/kernel/logic/canceled.py`
- Create: `tests/kernel/logic/__init__.py` (empty)
- Test: `tests/kernel/logic/test_canceled.py`

**Interfaces:**
- Consumes: nothing (`unlit/kernel/logic/__init__.py` already exists, empty).
- Produces: `unlit.kernel.logic.canceled` with `CANCELED: str = "canceled"`, `LEGACY_CANCELED: str = "cancelled"`, `CANCELED_STATUSES: frozenset[str]`, `is_canceled(status: str | None) -> bool`, `canonical_status(status: Any) -> Any`. Task 2 imports `canonical_status`; Task 4's tests import `CANCELED` and `LEGACY_CANCELED`.

- [ ] **Step 1: Write the failing test**

Create the empty package marker:

```bash
mkdir -p tests/kernel/logic && : > tests/kernel/logic/__init__.py
```

Create `tests/kernel/logic/test_canceled.py`:


```python
import pytest

from unlit.kernel.logic.canceled import CANCELED, CANCELED_STATUSES, LEGACY_CANCELED, canonical_status, is_canceled


def test_canceled_constants():
    assert CANCELED == "canceled"
    assert LEGACY_CANCELED == "cancelled"
    assert type(CANCELED) is str
    assert type(LEGACY_CANCELED) is str
    assert CANCELED_STATUSES == frozenset({"canceled", "cancelled"})
    assert type(CANCELED_STATUSES) is frozenset


@pytest.mark.parametrize("status, expected", [
    pytest.param("canceled", True, id="the canonical spelling is canceled"),
    pytest.param("cancelled", True, id="the legacy spelling is canceled"),
    pytest.param(None, False, id="none is not canceled"),
    pytest.param("", False, id="an empty status is not canceled"),
    pytest.param("pending", False, id="pending is not canceled"),
    pytest.param("started", False, id="started is not canceled"),
    pytest.param("done", False, id="done is not canceled"),
    pytest.param("failed", False, id="failed is not canceled"),
    pytest.param("escalated", False, id="escalated is not canceled"),
    pytest.param("stopped", False, id="stopped is not canceled"),
    pytest.param("Canceled", False, id="a title-case spelling is not canceled"),
    pytest.param("CANCELLED", False, id="an upper-case spelling is not canceled"),
    pytest.param(" canceled", False, id="a leading space is not stripped"),
    pytest.param("canceled ", False, id="a trailing space is not stripped"),
])
def test_is_canceled(status, expected):
    assert is_canceled(status) is expected


def test_canonical_status_maps_the_legacy_spelling():
    assert canonical_status("cancelled") == "canceled"


@pytest.mark.parametrize("value", [
    pytest.param("canceled", id="the canonical spelling comes back itself"),
    pytest.param("started", id="another status comes back itself"),
    pytest.param("Cancelled", id="a title-case legacy spelling comes back itself"),
    pytest.param(None, id="none comes back itself"),
    pytest.param(1, id="an int comes back itself"),
    pytest.param(["cancelled"], id="an unhashable list comes back itself"),
    pytest.param({"status": "cancelled"}, id="an unhashable dict comes back itself"),
])
def test_canonical_status_returns_any_other_value_itself(value):
    assert canonical_status(value) is value
```

- [ ] **Step 2: Run it to make sure it fails**

Run: `uv run pytest -q tests/kernel/logic/test_canceled.py`
Expected: FAIL, `ImportError while importing test module` (`No module named 'unlit.kernel.logic.canceled'`).

- [ ] **Step 3: Write the implementation**

Create `unlit/kernel/logic/canceled.py`:


```python
from typing import Any

CANCELED = "canceled"
"""The run-cancel status."""

LEGACY_CANCELED = "cancelled"
"""The legacy spelling of `CANCELED`, still accepted wherever a status is read."""

CANCELED_STATUSES: frozenset[str] = frozenset({CANCELED, LEGACY_CANCELED})
"""Every spelling of the run-cancel status."""


def is_canceled(status: str | None) -> bool:
    """Whether `status` is a run-cancel status, in either spelling.

    Exact match only: no case folding or stripping. `None` is not canceled.
    """
    return status in CANCELED_STATUSES


def canonical_status(status: Any) -> Any:
    """`CANCELED` for exactly `LEGACY_CANCELED`; any other value, of any type, is returned unchanged."""
    return CANCELED if status == LEGACY_CANCELED else status
```

- [ ] **Step 4: Run the tests and the gates**

Run: `uv run pytest -q tests/kernel/logic/test_canceled.py`
Expected: `23 passed`.

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: pytest ends `N passed` with no failure (the guard test `tests/architecture/test_rules.py` included), ruff prints `All checks passed!`, xarch prints `OK: no violations` with no `strict:` line.

- [ ] **Step 5: Commit**

```bash
git add unlit/kernel/logic/canceled.py tests/kernel/logic/__init__.py tests/kernel/logic/test_canceled.py
git commit -m "kernel: the run-cancel status helpers, from am's models.py"
```

---

### Task 2: pydantic, the run literals, `Dispatch` and `Attempt`

**Files:**
- Modify: `pyproject.toml:8` (`dependencies`)
- Modify: `uv.lock` (by `uv lock`)
- Create: `unlit/modules/runs/domain/models.py`
- Test: `tests/modules/runs/domain/test_models.py`

**Interfaces:**
- Consumes: `unlit.kernel.logic.canceled.canonical_status` (Task 1).
- Produces, in `unlit.modules.runs.domain.models`: `Status` (an `Annotated[Literal[...7 statuses...], BeforeValidator(canonical_status)]`), `PhaseKind`, `AttemptStatus`, `Launcher` (each a `Literal`), `HarnessSeconds` (`Annotated[float, Field(gt=0, allow_inf_nan=False)]`), the private base `_Model`, `Dispatch(harness, model, role, cwd, prompt_path, result_path, timeout=1800.0)`, `Attempt(n, dispatch, status="started", exit_code=None, duration=None, prompt_path=None, result_path=None, stdout_path=None)`. In the test file: the builder `a_dispatch() -> Dispatch`, which Tasks 3 and 4 reuse.

- [ ] **Step 1: Add pydantic to the project**

In `pyproject.toml`, change line 8 from `dependencies = ["typer"]` to:

```toml
dependencies = ["pydantic>=2.9", "typer"]
```

Run: `uv lock`
Expected: `Resolved 21 packages`. Then `git diff uv.lock` shows only this, in the `unlit` package entry: `{ name = "pydantic" },` added to `dependencies`, and `requires-dist` becoming a list with `{ name = "pydantic", specifier = ">=2.9" }` and `{ name = "typer" }`. No version changes. If anything else changed, run `git checkout uv.lock` and run `uv lock` again (never `--upgrade`).

- [ ] **Step 2: Write the failing test**

Create `tests/modules/runs/domain/test_models.py`:


```python
from pathlib import Path

import pytest
from pydantic import ValidationError

from unlit.modules.runs.domain.models import Attempt, Dispatch


def a_dispatch() -> Dispatch:
    return Dispatch(
        harness="claude",
        model="opus",
        role="coder",
        cwd=Path("/repo/.claude/worktrees/m1/task-add-the-run-state-models-1535b285"),
        prompt_path=Path("/runs/run-1/1535b285/implement.1/prompt.txt"),
        result_path=Path("/runs/run-1/1535b285/implement.1/result.json"),
    )


def test_dispatch_carries_the_six_launch_coordinates():
    dispatch = a_dispatch()
    assert dispatch.harness == "claude"
    assert dispatch.model == "opus"
    assert dispatch.role == "coder"
    assert dispatch.cwd.name == "task-add-the-run-state-models-1535b285"
    assert dispatch.prompt_path.name == "prompt.txt"
    assert dispatch.result_path.name == "result.json"


def test_dispatch_requires_harness_and_role():
    with pytest.raises(ValidationError) as excinfo:
        Dispatch(
            model="opus",
            cwd=Path("/repo/wt"),
            prompt_path=Path("/runs/run-1/1535b285/implement.1/prompt.txt"),
            result_path=Path("/runs/run-1/1535b285/implement.1/result.json"),
        )
    message = str(excinfo.value)
    assert "harness" in message
    assert "role" in message


def test_dispatch_carries_an_explicit_timeout():
    dispatch = Dispatch(
        harness="claude",
        model="opus",
        role="coder",
        cwd=Path("/repo/wt"),
        prompt_path=Path("/runs/run-1/1535b285/implement.1/prompt.txt"),
        result_path=Path("/runs/run-1/1535b285/implement.1/result.json"),
        timeout=90.0,
    )
    assert dispatch.timeout == 90.0


def test_dispatch_defaults_its_timeout_so_older_journal_lines_still_load():
    payload = a_dispatch().model_dump(mode="json")
    del payload["timeout"]
    restored = Dispatch.model_validate(payload)
    assert restored.timeout == 1800.0


@pytest.mark.parametrize("bad", [
    pytest.param(0, id="a zero timeout is rejected"),
    pytest.param(-1.0, id="a negative timeout is rejected"),
    pytest.param(float("inf"), id="an infinite timeout is rejected"),
    pytest.param(float("nan"), id="a nan timeout is rejected"),
])
def test_dispatch_rejects_a_useless_timeout(bad):
    with pytest.raises(ValidationError) as excinfo:
        Dispatch(
            harness="claude",
            model="opus",
            role="coder",
            cwd=Path("/repo/wt"),
            prompt_path=Path("/runs/run-1/1535b285/implement.1/prompt.txt"),
            result_path=Path("/runs/run-1/1535b285/implement.1/result.json"),
            timeout=bad,
        )
    assert [error["loc"] for error in excinfo.value.errors()] == [("timeout",)]


def test_attempt_in_flight_has_no_terminal_fields():
    attempt = Attempt(n=1, dispatch=a_dispatch())
    assert attempt.status == "started"
    assert attempt.exit_code is None
    assert attempt.duration is None
    assert attempt.stdout_path is None


def test_attempt_records_a_finished_outcome():
    attempt = Attempt(
        n=2,
        dispatch=a_dispatch(),
        status="ok",
        exit_code=0,
        duration=12.5,
        prompt_path=Path("/runs/run-1/1535b285/implement.2/prompt.txt"),
        result_path=Path("/runs/run-1/1535b285/implement.2/result.json"),
        stdout_path=Path("/runs/run-1/1535b285/implement.2/stdout.log"),
    )
    assert attempt.n == 2
    assert attempt.status == "ok"
    assert attempt.stdout_path.name == "stdout.log"


def test_attempt_requires_n_and_dispatch():
    with pytest.raises(ValidationError) as excinfo:
        Attempt()
    assert {error["loc"] for error in excinfo.value.errors()} == {("n",), ("dispatch",)}


def test_attempt_rejects_a_non_numeric_n():
    with pytest.raises(ValidationError) as excinfo:
        Attempt(n="first", dispatch=a_dispatch())
    assert [error["loc"] for error in excinfo.value.errors()] == [("n",)]


def test_attempt_rejects_a_bool_n():
    with pytest.raises(ValidationError):
        Attempt(n=True, dispatch=a_dispatch())


@pytest.mark.parametrize("bad", [
    pytest.param(0, id="attempt zero is rejected"),
    pytest.param(-1, id="a negative attempt number is rejected"),
])
def test_attempt_numbers_start_at_one(bad):
    with pytest.raises(ValidationError):
        Attempt(n=bad, dispatch=a_dispatch())


def test_attempt_rejects_a_negative_duration():
    with pytest.raises(ValidationError) as excinfo:
        Attempt(n=1, dispatch=a_dispatch(), duration=-5.0)
    assert [error["loc"] for error in excinfo.value.errors()] == [("duration",)]


@pytest.mark.parametrize("bad", [
    pytest.param(float("nan"), id="a nan duration is rejected"),
    pytest.param(float("inf"), id="an infinite duration is rejected"),
])
def test_attempt_rejects_a_nan_or_infinite_duration(bad):
    with pytest.raises(ValidationError):
        Attempt(n=1, dispatch=a_dispatch(), duration=bad)


def test_attempt_keeps_a_signal_exit_code():
    attempt = Attempt(n=1, dispatch=a_dispatch(), status="harness_error", exit_code=-9)
    assert attempt.exit_code == -9


def test_attempt_rejects_an_unknown_status_naming_the_allowed_set():
    with pytest.raises(ValidationError) as excinfo:
        Attempt(n=1, dispatch=a_dispatch(), status="finished")
    message = str(excinfo.value)
    for allowed in ("started", "ok", "schema_invalid", "gate_failed", "harness_error"):
        assert allowed in message


def test_attempt_carries_exactly_eight_fields_and_no_usage():
    assert set(Attempt.model_fields) == {
        "n",
        "dispatch",
        "status",
        "exit_code",
        "duration",
        "prompt_path",
        "result_path",
        "stdout_path",
    }


@pytest.mark.parametrize("retired", [
    pytest.param("tokens_in", id="a tokens_in key is rejected"),
    pytest.param("tokens_out", id="a tokens_out key is rejected"),
    pytest.param("cost", id="a cost key is rejected"),
])
def test_attempt_itself_still_forbids_a_retired_usage_key(retired):
    payload = Attempt(n=1, dispatch=a_dispatch()).model_dump(mode="json")
    payload[retired] = None

    with pytest.raises(ValidationError) as excinfo:
        Attempt.model_validate(payload)

    assert [error["loc"] for error in excinfo.value.errors()] == [(retired,)]
```

- [ ] **Step 3: Run it to make sure it fails**

Run: `uv run pytest -q tests/modules/runs/domain/test_models.py`
Expected: FAIL, `ImportError while importing test module` (`No module named 'unlit.modules.runs.domain.models'`).

- [ ] **Step 4: Write the implementation**

Create `unlit/modules/runs/domain/models.py`. `datetime` is not imported yet: Task 3 adds it with the first record that uses it.


```python
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

from unlit.kernel.logic.canceled import canonical_status

Status = Annotated[
    Literal[
        "pending",
        "started",
        "done",
        "failed",
        "escalated",
        "stopped",
        "canceled",
    ],
    BeforeValidator(canonical_status),
]
"""Lifecycle of a run, story, subtask or phase. `started` is the non-terminal state resume keys off. `stopped` is a
clean stop on request between phases: it is not `failed`, and relaunching the same command continues it. `canceled` is
a run closed for good: its checkpoints are never continued and it is never resumed. The legacy spelling `cancelled` is
read as `canceled`."""

PhaseKind = Literal["agent", "deterministic"]
"""A phase either dispatches a harness or runs a registered function."""

AttemptStatus = Literal["started", "ok", "schema_invalid", "gate_failed", "harness_error"]
"""`started` (no terminal event yet) plus the four recorded outcomes of an attempt."""

Launcher = Literal["direct", "bwrap", "unshare", "container"]
"""How a harness process is contained when it runs."""

HarnessSeconds = Annotated[float, Field(gt=0, allow_inf_nan=False)]
"""A recorded harness timeout in seconds: finite and positive, nothing more."""


class _Model(BaseModel):
    """Shared config for every run-state record: an unknown key is a validation error, never a silent drop."""

    model_config = ConfigDict(extra="forbid")


class Dispatch(_Model):
    """Everything needed to launch one harness process for one attempt."""

    harness: str = Field(min_length=1)
    model: str = Field(min_length=1)
    role: str = Field(min_length=1)
    cwd: Path
    prompt_path: Path
    result_path: Path
    timeout: float = Field(default=1800.0, gt=0, allow_inf_nan=False)
    """Wall-clock seconds the harness gets before it is killed. A payload without this key loads with the default."""


class Attempt(_Model):
    """One dispatch of one phase, numbered from 1 within its phase. Everything terminal is optional: an attempt in
    flight is `started`, with no exit code and no duration."""

    n: int = Field(gt=0, strict=True)
    dispatch: Dispatch
    status: AttemptStatus = "started"
    exit_code: int | None = None
    duration: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    prompt_path: Path | None = None
    result_path: Path | None = None
    stdout_path: Path | None = None
```

- [ ] **Step 5: Run the tests and the gates**

Run: `uv run pytest -q tests/modules/runs/domain/test_models.py`
Expected: `24 passed` (counting each table row).

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: pytest ends `N passed` with no failure (the guard test `tests/architecture/test_rules.py` included), ruff prints `All checks passed!`, xarch prints `OK: no violations` with no `strict:` line.

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml uv.lock unlit/modules/runs/domain/models.py tests/modules/runs/domain/test_models.py
git commit -m "runs: the run literals, Dispatch and Attempt, from am's models.py"
```

---

### Task 3: `PhaseRun`, `SubtaskRun`, `StoryRun` and the `Status` literal

**Files:**
- Modify: `unlit/modules/runs/domain/models.py` (add one import; append three classes)
- Test: `tests/modules/runs/domain/test_models.py` (replace the import block; append tests)

**Interfaces:**
- Consumes: `Status`, `PhaseKind`, `AttemptStatus`, `_Model`, `Attempt`, `Dispatch` (Task 2); `a_dispatch()` in the test file (Task 2).
- Produces: `PhaseRun(name, kind, status="pending", started_at=None, ended_at=None, detail=None, attempts=[])`, `SubtaskRun(card_id, branch, base_branch, status="pending", worktree_path=None, phases=[])`, `StoryRun(card_id, title, level, status="pending", tip_branch=None, subtasks=[])`. Task 4 nests them under `Run`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/domain/test_models.py`, replace everything above `def a_dispatch() -> Dispatch:` (the import block and the two blank lines after it) with:


```python
import typing
from datetime import UTC, datetime
from pathlib import Path

import pytest
from pydantic import ValidationError

from unlit.modules.runs.domain.models import Attempt, AttemptStatus, Dispatch, PhaseRun, Status, StoryRun, SubtaskRun
```

Then append to the end of the file (two blank lines before the first new `def`):


```python
def test_phase_in_flight_has_no_end_time():
    phase = PhaseRun(
        name="implement",
        kind="agent",
        status="started",
        started_at=datetime(2026, 9, 23, 10, 0, tzinfo=UTC),
        attempts=[Attempt(n=1, dispatch=a_dispatch())],
    )
    assert phase.ended_at is None
    assert phase.attempts[0].status == "started"
    assert phase.attempts[0].exit_code is None


def test_phase_defaults_to_pending_with_no_attempts():
    phase = PhaseRun(name="verify", kind="deterministic")
    assert phase.status == "pending"
    assert phase.started_at is None
    assert phase.ended_at is None
    assert phase.attempts == []


def test_phase_rejects_an_unknown_status_naming_the_allowed_set():
    with pytest.raises(ValidationError) as excinfo:
        PhaseRun(name="implement", kind="agent", status="in_flight")
    message = str(excinfo.value)
    for allowed in ("pending", "started", "done", "failed", "escalated"):
        assert allowed in message


def test_phase_rejects_an_unknown_kind():
    with pytest.raises(ValidationError) as excinfo:
        PhaseRun(name="implement", kind="wizard")
    message = str(excinfo.value)
    assert "agent" in message
    assert "deterministic" in message


def test_phase_requires_a_name():
    with pytest.raises(ValidationError) as excinfo:
        PhaseRun(kind="agent")
    assert "name" in str(excinfo.value)


def test_phase_carries_the_reason_it_failed():
    assert PhaseRun(name="verify", kind="deterministic").detail is None
    failed = PhaseRun(name="verify", kind="deterministic", status="failed", detail="OSError: gone")
    assert failed.detail == "OSError: gone"
    assert failed.model_dump(mode="json")["detail"] == "OSError: gone"


def test_subtask_holds_its_phases_in_order():
    subtask = SubtaskRun(
        card_id="1535b285",
        branch="m1/task-add-the-run-state-models-1535b285",
        base_branch="m1/task-add-paths-and-the-run-fdebc746",
        worktree_path=Path("/repo/.claude/worktrees/m1/task-add-the-run-state-models-1535b285"),
        status="started",
        phases=[
            PhaseRun(name="explore", kind="agent", status="done"),
            PhaseRun(name="implement", kind="agent", status="started"),
            PhaseRun(name="verify", kind="deterministic"),
        ],
    )
    assert [phase.name for phase in subtask.phases] == ["explore", "implement", "verify"]
    assert subtask.base_branch == "m1/task-add-paths-and-the-run-fdebc746"


def test_subtask_defaults_to_pending_with_no_worktree_yet():
    subtask = SubtaskRun(card_id="1535b285", branch="m1/task-add-the-run-state-models-1535b285", base_branch="main")
    assert subtask.status == "pending"
    assert subtask.worktree_path is None
    assert subtask.phases == []


def test_subtask_requires_a_card_id():
    with pytest.raises(ValidationError) as excinfo:
        SubtaskRun(branch="m1/x-1535b285", base_branch="main")
    assert "card_id" in str(excinfo.value)


def test_subtask_rejects_an_empty_card_id():
    with pytest.raises(ValidationError) as excinfo:
        SubtaskRun(card_id="", branch="m1/x-1535b285", base_branch="main")
    assert "card_id" in str(excinfo.value)


def test_story_rejects_a_negative_level():
    with pytest.raises(ValidationError) as excinfo:
        StoryRun(card_id="8831189b", title="Foundations", level=-1)
    assert "level" in str(excinfo.value)


CANONICAL_STATUSES = (
    "pending",
    "started",
    "done",
    "failed",
    "escalated",
    "stopped",
    "canceled",
)


def test_status_literal_is_canonical():
    (literal, *_) = typing.get_args(Status)
    assert typing.get_args(literal) == CANONICAL_STATUSES
    with pytest.raises(ValidationError) as excinfo:
        SubtaskRun(card_id="a3dd82f4", branch="m4/x-a3dd82f4", base_branch="main", status="halted")
    message = str(excinfo.value)
    for allowed in CANONICAL_STATUSES:
        assert f"'{allowed}'" in message
    assert "'cancelled'" not in message


def test_attempt_status_does_not_pick_up_stopped():
    with pytest.raises(ValidationError):
        Attempt(n=1, dispatch=a_dispatch(), status="stopped")


@pytest.mark.parametrize("status", [
    pytest.param("canceled", id="the canonical spelling is not an attempt status"),
    pytest.param("cancelled", id="the legacy spelling is not an attempt status"),
])
def test_attempt_status_does_not_pick_up_cancelled(status):
    assert typing.get_args(AttemptStatus) == (
        "started",
        "ok",
        "schema_invalid",
        "gate_failed",
        "harness_error",
    )
    with pytest.raises(ValidationError):
        Attempt(n=1, dispatch=a_dispatch(), status=status)


@pytest.mark.parametrize("status", [
    pytest.param("Cancelled", id="a title-case spelling is rejected"),
    pytest.param("CANCELLED", id="an upper-case spelling is rejected"),
    pytest.param(" cancelled", id="a leading space is rejected"),
    pytest.param("cancelled ", id="a trailing space is rejected"),
    pytest.param(None, id="none is rejected"),
    pytest.param(1, id="an int is rejected"),
    pytest.param(["cancelled"], id="a list is rejected"),
    pytest.param({}, id="a dict is rejected"),
])
def test_status_does_not_normalise_near_misses(status):
    with pytest.raises(ValidationError):
        SubtaskRun(card_id="a3dd82f4", branch="m9/x-a3dd82f4", base_branch="main", status=status)
```

- [ ] **Step 2: Run them to make sure they fail**

Run: `uv run pytest -q tests/modules/runs/domain/test_models.py`
Expected: FAIL, `ImportError while importing test module` (`cannot import name 'PhaseRun'`).

- [ ] **Step 3: Write the implementation**

In `unlit/modules/runs/domain/models.py`, add this line as the new first line of the file (above `from pathlib import Path`):

```python
from datetime import datetime
```

Then append to the end of the file, after `Attempt` (two blank lines before `class PhaseRun`):


```python
class PhaseRun(_Model):
    """One phase of one subtask, with every attempt made at it."""

    name: str = Field(min_length=1)
    kind: PhaseKind
    status: Status = "pending"
    started_at: datetime | None = None
    ended_at: datetime | None = None
    detail: str | None = None
    """Why a `failed` phase failed. Empty for every other status."""

    attempts: list[Attempt] = Field(default_factory=list)


class SubtaskRun(_Model):
    """One subtask card, driven on its own branch in its own worktree."""

    card_id: str = Field(min_length=1)
    branch: str = Field(min_length=1)
    base_branch: str = Field(min_length=1)
    status: Status = "pending"
    worktree_path: Path | None = None
    phases: list[PhaseRun] = Field(default_factory=list)


class StoryRun(_Model):
    """One story card. Its subtasks run sequentially, stacked on each other."""

    card_id: str = Field(min_length=1)
    title: str
    level: int = Field(ge=0)
    status: Status = "pending"
    tip_branch: str | None = None
    subtasks: list[SubtaskRun] = Field(default_factory=list)
```

- [ ] **Step 4: Run the tests and the gates**

Run: `uv run pytest -q tests/modules/runs/domain/test_models.py`
Expected: `47 passed` (counting each table row).

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: pytest ends `N passed` with no failure (the guard test `tests/architecture/test_rules.py` included), ruff prints `All checks passed!`, xarch prints `OK: no violations` with no `strict:` line.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/domain/models.py tests/modules/runs/domain/test_models.py
git commit -m "runs: PhaseRun, SubtaskRun and StoryRun, and the canonical Status literal"
```

---

### Task 4: `HarnessAssignment`, `RunConfig`, `Run` and the whole tree

**Files:**
- Modify: `unlit/modules/runs/domain/models.py` (append three classes)
- Test: `tests/modules/runs/domain/test_models.py` (replace the import block; append tests)

**Interfaces:**
- Consumes: everything Tasks 2-3 put in `models.py`; `HarnessSeconds`, `Launcher`; `CANCELED`, `LEGACY_CANCELED` from `unlit.kernel.logic.canceled` (Task 1); `a_dispatch()` in the test file.
- Produces: `HarnessAssignment(harness, model)`; `RunConfig` with the eleven defaulted fields `max_concurrent_stories=4`, `dry_run=False`, `launcher="direct"`, `harness_map={}`, `story_id=None`, `verify=[]`, `allow_no_verification=False`, `isolation_warning=None`, `harness_timeout=None`, `harness_timeouts={}`, `max_limit_wait_hours=0.0`; `Run(id, workflow, repo_dir, base_branch, branch_prefix, status="pending", started_at=None, config=RunConfig(), milestone_id=None, stories=[])`. Task 5 re-exports them.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/domain/test_models.py`, replace everything above `def a_dispatch() -> Dispatch:` with this import block, followed by two blank lines:


```python
import json
import typing
from datetime import UTC, datetime
from pathlib import Path

import pytest
from pydantic import ValidationError

from unlit.kernel.logic.canceled import CANCELED, LEGACY_CANCELED
from unlit.modules.runs.domain.models import (
    Attempt,
    AttemptStatus,
    Dispatch,
    HarnessAssignment,
    PhaseRun,
    Run,
    RunConfig,
    Status,
    StoryRun,
    SubtaskRun,
)
```

Then append to the end of the file (two blank lines before the first new `def`):


```python
def test_minimal_run_needs_only_its_identity_fields():
    run = Run(
        id="run-2026-09-23-01",
        workflow="task",
        repo_dir=Path("/home/dev/agent-manager"),
        base_branch="main",
        branch_prefix="m1/",
    )
    assert run.status == "pending"
    assert run.started_at is None
    assert run.stories == []
    assert run.config.max_concurrent_stories == 4
    assert run.config.dry_run is False
    assert run.config.launcher == "direct"
    assert run.config.harness_map == {}


MILESTONE_ID = "9c44c2fb-0000-4000-8000-000000000000"


def test_a_run_without_a_milestone_id_defaults_to_none_and_a_given_one_round_trips():
    identity = dict(
        id="20260924T120000Z-9c44c2fb",
        workflow="milestone",
        repo_dir=Path("/home/dev/agent-manager"),
        base_branch="main",
        branch_prefix="m1/",
    )
    assert Run(**identity).milestone_id is None

    stamped = Run(**identity, milestone_id=MILESTONE_ID)
    restored = Run.model_validate(stamped.model_dump(mode="json"))
    assert restored.milestone_id == MILESTONE_ID
    assert restored == stamped

    old_line = stamped.model_dump(mode="json", exclude={"stories", "milestone_id"})
    assert "milestone_id" not in old_line
    assert Run.model_validate(old_line).milestone_id is None


def test_run_requires_an_id():
    with pytest.raises(ValidationError) as excinfo:
        Run(
            workflow="task",
            repo_dir=Path("/home/dev/agent-manager"),
            base_branch="main",
            branch_prefix="m1/",
        )
    assert [error["loc"] for error in excinfo.value.errors()] == [("id",)]


def test_run_rejects_an_empty_id():
    with pytest.raises(ValidationError) as excinfo:
        Run(
            id="",
            workflow="task",
            repo_dir=Path("/home/dev/agent-manager"),
            base_branch="main",
            branch_prefix="m1/",
        )
    assert [error["loc"] for error in excinfo.value.errors()] == [("id",)]


def test_run_rejects_a_non_list_stories():
    with pytest.raises(ValidationError) as excinfo:
        Run(
            id="run-2026-09-23-01",
            workflow="task",
            repo_dir=Path("/home/dev/agent-manager"),
            base_branch="main",
            branch_prefix="m1/",
            stories="8831189b",
        )
    assert "stories" in str(excinfo.value)


def test_run_config_accepts_a_populated_harness_map():
    config = RunConfig(
        max_concurrent_stories=3,
        dry_run=True,
        launcher="bwrap",
        harness_map={
            "coder": HarnessAssignment(harness="claude", model="sonnet"),
            "reviewer": {"harness": "claude", "model": "opus"},
        },
    )
    assert config.max_concurrent_stories == 3
    assert config.dry_run is True
    assert config.launcher == "bwrap"
    assert config.harness_map["coder"].model == "sonnet"
    assert config.harness_map["reviewer"].harness == "claude"


def test_run_config_rejects_zero_concurrency():
    with pytest.raises(ValidationError) as excinfo:
        RunConfig(max_concurrent_stories=0)
    assert "max_concurrent_stories" in str(excinfo.value)


def test_run_config_rejects_an_unknown_launcher():
    with pytest.raises(ValidationError) as excinfo:
        RunConfig(launcher="docker")
    message = str(excinfo.value)
    for allowed in ("direct", "bwrap", "unshare", "container"):
        assert allowed in message


def test_run_config_accepts_and_round_trips_the_unshare_launcher():
    config = RunConfig(launcher="unshare")
    assert config.launcher == "unshare"
    restored = RunConfig.model_validate_json(config.model_dump_json())
    assert restored.launcher == "unshare"
    assert restored == config


def test_run_config_rejects_a_harness_map_entry_missing_its_model():
    with pytest.raises(ValidationError) as excinfo:
        RunConfig(harness_map={"coder": {"harness": "claude"}})
    assert "model" in str(excinfo.value)


def test_run_config_story_id_defaults_to_none():
    assert RunConfig().story_id is None
    run = Run(
        id="run-2026-09-23-01",
        workflow="task",
        repo_dir=Path("/home/dev/agent-manager"),
        base_branch="main",
        branch_prefix="m1/",
    )
    assert run.config.story_id is None


def test_run_config_accepts_a_story_id():
    config = RunConfig(story_id="2aeb8b6e-b24f-4d4e-ab81-138f8d7dfbae")
    assert config.story_id == "2aeb8b6e-b24f-4d4e-ab81-138f8d7dfbae"
    assert config.model_dump(mode="json")["story_id"] == "2aeb8b6e-b24f-4d4e-ab81-138f8d7dfbae"
    assert RunConfig().model_dump(mode="json")["story_id"] is None


@pytest.mark.parametrize("value", [
    pytest.param(123, id="an int story id is rejected"),
    pytest.param(["2aeb8b6e"], id="a list story id is rejected"),
])
def test_run_config_rejects_a_non_string_story_id(value):
    with pytest.raises(ValidationError) as excinfo:
        RunConfig(story_id=value)
    assert "story_id" in str(excinfo.value)


def test_run_config_verify_defaults_to_an_empty_list_and_the_opt_out_to_false():
    first, second = RunConfig(), RunConfig()

    assert first.verify == []
    assert first.allow_no_verification is False
    first.verify.append("uv run pytest")
    assert second.verify == []


def test_run_config_keeps_a_verify_list_verbatim():
    suite = ["b", "a", "a", " x ", ""]

    dumped = RunConfig(verify=suite).model_dump(mode="json")

    assert dumped["verify"] == suite
    assert RunConfig.model_validate(dumped).verify == suite


@pytest.mark.parametrize("value", [
    pytest.param("true", id="a string verify is rejected"),
    pytest.param([1], id="a list of ints verify is rejected"),
    pytest.param(None, id="a none verify is rejected"),
])
def test_run_config_rejects_a_non_list_verify(value):
    with pytest.raises(ValidationError) as excinfo:
        RunConfig(verify=value)
    assert "verify" in str(excinfo.value)


def test_run_config_accepts_allow_no_verification_true():
    dumped = RunConfig(allow_no_verification=True).model_dump(mode="json")

    assert dumped["allow_no_verification"] is True
    assert RunConfig.model_validate(dumped).allow_no_verification is True


FALLBACK_WARNING = "isolation: none (bwrap and unshare are unavailable): agents can signal the engine"


def test_run_config_isolation_warning_defaults_to_none_and_round_trips():
    assert RunConfig().isolation_warning is None
    legacy = RunConfig().model_dump(mode="json")
    del legacy["isolation_warning"]
    assert RunConfig.model_validate(legacy).isolation_warning is None

    dumped = RunConfig(isolation_warning=FALLBACK_WARNING).model_dump(mode="json")

    assert dumped["isolation_warning"] == FALLBACK_WARNING
    assert RunConfig.model_validate(dumped).isolation_warning == FALLBACK_WARNING


IDENTITY_BASELINES = {
    Dispatch: dict(
        harness="claude",
        model="opus",
        role="coder",
        cwd=Path("/repo/wt"),
        prompt_path=Path("/runs/run-1/1535b285/implement.1/prompt.txt"),
        result_path=Path("/runs/run-1/1535b285/implement.1/result.json"),
    ),
    PhaseRun: dict(name="implement", kind="agent"),
    SubtaskRun: dict(card_id="1535b285", branch="m1/x-1535b285", base_branch="main"),
    StoryRun: dict(card_id="8831189b", title="Foundations", level=0),
    HarnessAssignment: dict(harness="claude", model="sonnet"),
    Run: dict(
        id="run-2026-09-23-01",
        workflow="task",
        repo_dir=Path("/home/dev/agent-manager"),
        base_branch="main",
        branch_prefix="m1/",
    ),
}


@pytest.mark.parametrize("record, field", [
    pytest.param(Dispatch, "harness", id="Dispatch.harness rejects an empty string"),
    pytest.param(Dispatch, "model", id="Dispatch.model rejects an empty string"),
    pytest.param(Dispatch, "role", id="Dispatch.role rejects an empty string"),
    pytest.param(PhaseRun, "name", id="PhaseRun.name rejects an empty string"),
    pytest.param(SubtaskRun, "card_id", id="SubtaskRun.card_id rejects an empty string"),
    pytest.param(SubtaskRun, "branch", id="SubtaskRun.branch rejects an empty string"),
    pytest.param(SubtaskRun, "base_branch", id="SubtaskRun.base_branch rejects an empty string"),
    pytest.param(StoryRun, "card_id", id="StoryRun.card_id rejects an empty string"),
    pytest.param(HarnessAssignment, "harness", id="HarnessAssignment.harness rejects an empty string"),
    pytest.param(HarnessAssignment, "model", id="HarnessAssignment.model rejects an empty string"),
    pytest.param(Run, "id", id="Run.id rejects an empty string"),
    pytest.param(Run, "workflow", id="Run.workflow rejects an empty string"),
    pytest.param(Run, "base_branch", id="Run.base_branch rejects an empty string"),
    pytest.param(Run, "branch_prefix", id="Run.branch_prefix rejects an empty string"),
])
def test_empty_identity_strings_are_rejected_everywhere(record, field):
    with pytest.raises(ValidationError) as excinfo:
        record(**{**IDENTITY_BASELINES[record], field: ""})
    assert [error["loc"] for error in excinfo.value.errors()] == [(field,)]


def a_full_run() -> Run:
    return Run(
        id="run-2026-09-23-01",
        workflow="milestone",
        repo_dir=Path("/home/dev/agent-manager"),
        base_branch="main",
        branch_prefix="m1/",
        status="started",
        started_at=datetime(2026, 9, 23, 10, 0, tzinfo=UTC),
        config=RunConfig(
            max_concurrent_stories=2,
            harness_map={"coder": HarnessAssignment(harness="claude", model="sonnet")},
        ),
        stories=[
            StoryRun(
                card_id="8831189b",
                title="Foundations: paths, run store and journal",
                level=0,
                status="started",
                tip_branch="m1/task-add-paths-and-the-run-fdebc746",
                subtasks=[
                    SubtaskRun(
                        card_id="fdebc746",
                        branch="m1/task-add-paths-and-the-run-fdebc746",
                        base_branch="main",
                        worktree_path=Path("/repo/.claude/worktrees/m1/task-add-paths-and-the-run-fdebc746"),
                        status="done",
                        phases=[
                            PhaseRun(
                                name="verify",
                                kind="deterministic",
                                status="done",
                                started_at=datetime(2026, 9, 23, 10, 5, tzinfo=UTC),
                                ended_at=datetime(2026, 9, 23, 10, 6, tzinfo=UTC),
                            )
                        ],
                    ),
                    SubtaskRun(
                        card_id="1535b285",
                        branch="m1/task-add-the-run-state-models-1535b285",
                        base_branch="m1/task-add-paths-and-the-run-fdebc746",
                        worktree_path=Path("/repo/.claude/worktrees/m1/task-add-the-run-state-models-1535b285"),
                        status="started",
                        phases=[
                            PhaseRun(
                                name="explore",
                                kind="agent",
                                status="done",
                                started_at=datetime(2026, 9, 23, 10, 10, tzinfo=UTC),
                                ended_at=datetime(2026, 9, 23, 10, 12, tzinfo=UTC),
                                attempts=[
                                    Attempt(
                                        n=1,
                                        dispatch=a_dispatch(),
                                        status="ok",
                                        exit_code=0,
                                        duration=31.25,
                                        prompt_path=Path("/runs/run-1/1535b285/explore.1/prompt.txt"),
                                        result_path=Path("/runs/run-1/1535b285/explore.1/result.json"),
                                        stdout_path=Path("/runs/run-1/1535b285/explore.1/stdout.log"),
                                    )
                                ],
                            ),
                            PhaseRun(
                                name="implement",
                                kind="agent",
                                status="started",
                                started_at=datetime(2026, 9, 23, 10, 13, tzinfo=UTC),
                                attempts=[Attempt(n=1, dispatch=a_dispatch())],
                            ),
                        ],
                    ),
                ],
            )
        ],
    )


def test_full_tree_preserves_nesting_and_subtask_order():
    run = a_full_run()
    assert [story.card_id for story in run.stories] == ["8831189b"]
    story = run.stories[0]
    assert story.level == 0
    assert [subtask.card_id for subtask in story.subtasks] == ["fdebc746", "1535b285"]
    in_progress = story.subtasks[1]
    assert [phase.name for phase in in_progress.phases] == ["explore", "implement"]
    assert in_progress.phases[1].attempts[0].dispatch.role == "coder"
    assert in_progress.phases[1].ended_at is None


def test_full_run_round_trips_through_json():
    run = a_full_run()
    assert Run.model_validate(run.model_dump(mode="json")) == run


def test_round_trip_survives_a_naive_started_at():
    naive = datetime.fromisoformat("2026-09-23T10:00:00")
    run = a_full_run().model_copy(update={"started_at": naive})
    restored = Run.model_validate(run.model_dump(mode="json"))
    assert restored.started_at == naive
    assert restored == run


def test_round_trip_keeps_an_in_flight_attempt_in_flight():
    run = a_full_run()
    restored = Run.model_validate(run.model_dump(mode="json"))
    attempt = restored.stories[0].subtasks[1].phases[1].attempts[0]
    assert attempt.status == "started"
    assert attempt.exit_code is None
    assert attempt.duration is None


def test_journal_coordinates_are_reachable_from_the_tree():
    run = a_full_run()
    subtask = run.stories[0].subtasks[1]
    phase = subtask.phases[1]
    attempt = phase.attempts[0]
    assert (run.id, subtask.card_id, phase.name, attempt.n) == ("run-2026-09-23-01", "1535b285", "implement", 1)


def test_unknown_fields_are_rejected_at_every_level():
    with pytest.raises(ValidationError) as excinfo:
        Run(
            id="run-2026-09-23-01",
            workflow="task",
            repo_dir=Path("/home/dev/agent-manager"),
            base_branch="main",
            branch_prefix="m1/",
            sequence=7,
        )
    assert "sequence" in str(excinfo.value)

    with pytest.raises(ValidationError) as excinfo:
        Attempt(n=1, dispatch=a_dispatch(), tokens=10)
    assert "tokens" in str(excinfo.value)

    with pytest.raises(ValidationError) as excinfo:
        PhaseRun(name="verify", kind="deterministic", finished_at=None)
    assert "finished_at" in str(excinfo.value)


def test_nested_collection_defaults_are_per_instance():
    first = Run(
        id="run-1",
        workflow="task",
        repo_dir=Path("/home/dev/agent-manager"),
        base_branch="main",
        branch_prefix="m1/",
    )
    second = Run(
        id="run-2",
        workflow="task",
        repo_dir=Path("/home/dev/agent-manager"),
        base_branch="main",
        branch_prefix="m1/",
    )
    first.stories.append(StoryRun(card_id="8831189b", title="Foundations", level=0))
    first.config.harness_map["coder"] = HarnessAssignment(harness="claude", model="sonnet")
    assert second.stories == []
    assert second.config.harness_map == {}
    assert first.config is not second.config


def test_every_status_carrying_model_accepts_stopped():
    assert PhaseRun(name="implement", kind="agent", status="stopped").status == "stopped"
    assert SubtaskRun(card_id="a3dd82f4", branch="m4/x-a3dd82f4", base_branch="main", status="stopped").status == "stopped"
    assert StoryRun(card_id="9bfb5ac2", title="Stop cleanly", level=0, status="stopped").status == "stopped"
    assert (
        Run(
            id="run-2026-09-24-01",
            workflow="task",
            repo_dir=Path("/home/dev/agent-manager"),
            base_branch="main",
            branch_prefix="m4/",
            status="stopped",
        ).status
        == "stopped"
    )


@pytest.mark.parametrize("status", [
    pytest.param(CANCELED, id="the canonical spelling loads and dumps as canceled at every depth"),
    pytest.param(LEGACY_CANCELED, id="the legacy spelling loads and dumps as canceled at every depth"),
])
def test_status_normalises_legacy_cancelled(status):
    phase = PhaseRun(name="implement", kind="agent", status=status)
    subtask = SubtaskRun(card_id="a3dd82f4", branch="m9/x-a3dd82f4", base_branch="main", status=status, phases=[phase])
    story = StoryRun(card_id="9bfb5ac2", title="Cancel", level=0, status=status, subtasks=[subtask])
    run = Run(
        id="run-2026-09-29-01",
        workflow="milestone",
        repo_dir=Path("/home/dev/agent-manager"),
        base_branch="main",
        branch_prefix="m9/",
        status=status,
        stories=[story],
    )
    assert phase.status == CANCELED
    assert subtask.status == CANCELED
    assert story.status == CANCELED
    assert run.status == CANCELED
    assert run.model_dump()["status"] == "canceled"
    assert run.model_dump()["stories"][0]["subtasks"][0]["phases"][0]["status"] == "canceled"

    reloaded = Run.model_validate_json(run.model_dump_json())
    assert reloaded.status == CANCELED
    assert reloaded.stories[0].status == CANCELED
    assert reloaded.stories[0].subtasks[0].status == CANCELED
    assert reloaded.stories[0].subtasks[0].phases[0].status == CANCELED


def test_status_normalises_legacy_cancelled_from_a_raw_payload():
    payload = {
        "id": "run-2026-09-29-01",
        "workflow": "milestone",
        "repo_dir": "/home/dev/agent-manager",
        "base_branch": "main",
        "branch_prefix": "m9/",
        "status": "cancelled",
    }
    assert Run.model_validate(payload).status == CANCELED
    assert Run.model_validate_json(json.dumps(payload)).status == CANCELED


def a_bare_run(**overrides) -> Run:
    fields = {
        "id": "run-2026-10-06-01",
        "workflow": "milestone",
        "repo_dir": Path("/home/dev/agent-manager"),
        "base_branch": "main",
        "branch_prefix": "m1",
    }
    fields.update(overrides)
    return Run(**fields)


def test_run_config_harness_timeouts_default_to_none_and_empty():
    config = RunConfig()
    assert config.harness_timeout is None
    assert config.harness_timeouts == {}
    run = a_bare_run()
    assert run.config.harness_timeout is None
    assert run.config.harness_timeouts == {}
    dumped = config.model_dump(mode="json")
    assert dumped["harness_timeout"] is None
    assert dumped["harness_timeouts"] == {}
    run_dumped = run.model_dump(mode="json")["config"]
    assert run_dumped["harness_timeout"] is None
    assert run_dumped["harness_timeouts"] == {}


def test_run_config_accepts_a_harness_timeout_and_per_phase_map():
    config = RunConfig(harness_timeout=900.0, harness_timeouts={"implement": 3600.0, "resolve": 600.0})
    assert config.harness_timeout == 900.0
    assert config.harness_timeouts == {"implement": 3600.0, "resolve": 600.0}
    dumped = config.model_dump(mode="json")
    assert dumped["harness_timeout"] == 900.0
    assert dumped["harness_timeouts"] == {"implement": 3600.0, "resolve": 600.0}
    assert RunConfig.model_validate(dumped) == config
    run = a_bare_run(config=config)
    assert Run.model_validate(run.model_dump(mode="json")) == run


def test_run_config_accepts_a_harness_timeout_below_the_cli_floor():
    config = RunConfig(harness_timeout=2.0, harness_timeouts={"implement": 2.0})
    assert config.harness_timeout == 2.0
    assert config.harness_timeouts == {"implement": 2.0}
    above = RunConfig(harness_timeout=86401.0)
    assert above.harness_timeout == 86401.0


@pytest.mark.parametrize("value", [
    pytest.param(float("nan"), id="a nan harness timeout is rejected"),
    pytest.param(float("inf"), id="an infinite harness timeout is rejected"),
    pytest.param(0, id="a zero harness timeout is rejected"),
    pytest.param(-1, id="a negative harness timeout is rejected"),
])
def test_run_config_rejects_a_non_finite_or_non_positive_harness_timeout(value):
    with pytest.raises(ValidationError) as excinfo:
        RunConfig(harness_timeout=value)
    assert "harness_timeout" in str(excinfo.value)

    with pytest.raises(ValidationError) as excinfo:
        RunConfig(harness_timeouts={"implement": value})
    assert "harness_timeouts" in str(excinfo.value)


def test_run_config_rejects_an_empty_phase_key():
    with pytest.raises(ValidationError) as excinfo:
        RunConfig(harness_timeouts={"": 600.0})
    assert "harness_timeouts" in str(excinfo.value)


def test_run_config_loads_a_payload_written_before_harness_timeouts():
    old_config = {
        "max_concurrent_stories": 2,
        "dry_run": False,
        "launcher": "direct",
        "harness_map": {},
        "story_id": None,
    }
    config = RunConfig.model_validate(old_config)
    assert config.harness_timeout is None
    assert config.harness_timeouts == {}
    old_run = {
        "id": "run-2026-10-06-01",
        "workflow": "milestone",
        "repo_dir": "/home/dev/agent-manager",
        "base_branch": "main",
        "branch_prefix": "m1",
        "status": "started",
        "config": old_config,
    }
    run = Run.model_validate(old_run)
    assert run.config.harness_timeout is None
    assert run.config.harness_timeouts == {}


@pytest.mark.parametrize("bad", [
    pytest.param(-1, id="a negative limit wait is rejected"),
    pytest.param(float("nan"), id="a nan limit wait is rejected"),
    pytest.param(float("inf"), id="an infinite limit wait is rejected"),
])
def test_run_config_max_limit_wait_defaults_to_never_waiting_and_is_bounded_below(bad):
    assert RunConfig().max_limit_wait_hours == 0.0
    assert RunConfig(max_limit_wait_hours=0).max_limit_wait_hours == 0
    with pytest.raises(ValidationError):
        RunConfig(max_limit_wait_hours=bad)


def test_a_recorded_run_config_keeps_its_own_max_limit_wait():
    assert RunConfig(max_limit_wait_hours=1).max_limit_wait_hours == 1
    assert RunConfig.model_validate({"max_limit_wait_hours": 6}).max_limit_wait_hours == 6
    assert RunConfig.model_validate({}).max_limit_wait_hours == 0.0


@pytest.mark.parametrize("key, default", [
    pytest.param("max_concurrent_stories", 4, id="a payload without max_concurrent_stories loads 4"),
    pytest.param("dry_run", False, id="a payload without dry_run loads false"),
    pytest.param("launcher", "direct", id="a payload without launcher loads direct"),
    pytest.param("harness_map", {}, id="a payload without harness_map loads an empty map"),
    pytest.param("story_id", None, id="a payload without story_id loads none"),
    pytest.param("verify", [], id="a payload without verify loads an empty suite"),
    pytest.param("allow_no_verification", False, id="a payload without allow_no_verification loads false"),
    pytest.param("isolation_warning", None, id="a payload without isolation_warning loads none"),
    pytest.param("harness_timeout", None, id="a payload without harness_timeout loads none"),
    pytest.param("harness_timeouts", {}, id="a payload without harness_timeouts loads an empty map"),
    pytest.param("max_limit_wait_hours", 0.0, id="a payload without max_limit_wait_hours loads zero"),
])
def test_a_run_config_payload_without_a_key_loads_its_default(key, default):
    payload = RunConfig().model_dump(mode="json")
    del payload[key]
    assert getattr(RunConfig.model_validate(payload), key) == default
```

- [ ] **Step 2: Run them to make sure they fail**

Run: `uv run pytest -q tests/modules/runs/domain/test_models.py`
Expected: FAIL, `ImportError while importing test module` (`cannot import name 'HarnessAssignment'`).

- [ ] **Step 3: Write the implementation**

Append to the end of `unlit/modules/runs/domain/models.py`, after `StoryRun` (two blank lines before `class HarnessAssignment`). `max_limit_wait_hours` is a plain `default=0.0`: there is no context variable.


```python
class HarnessAssignment(_Model):
    """One entry of `RunConfig.harness_map`: which harness and model a role gets."""

    harness: str = Field(min_length=1)
    model: str = Field(min_length=1)


class RunConfig(_Model):
    """The knobs a run was started with, recorded so resume reuses them. A payload without any one key loads with that
    key's default."""

    max_concurrent_stories: int = Field(default=4, gt=0)
    dry_run: bool = False
    launcher: Launcher = "direct"
    harness_map: dict[str, HarnessAssignment] = Field(default_factory=dict)
    story_id: str | None = None
    """The story card a run is restricted to; `None` when the run is not a story run."""
    verify: list[str] = Field(default_factory=list)
    """The verification suite the run was started with, verbatim; `[]` when none. Resume reads it when `--verify` is
    omitted."""
    allow_no_verification: bool = False
    """Whether the run was started opted out of verification. Resume reads it, and a resume's flag can only add it."""
    isolation_warning: str | None = None
    """The warning `--isolation auto` gave when it fell back to `direct`; else `None`. `unlit status` and `unlit resume`
    show it, so a detached run whose envelope is gone still says it is un-isolated."""

    harness_timeout: HarnessSeconds | None = None
    """The run's default harness timeout in seconds, as `--harness-timeout` gave it. `None` means the 1800 s default. It
    is stored as `None` and never resolved here."""

    harness_timeouts: dict[Annotated[str, Field(min_length=1)], HarnessSeconds] = Field(default_factory=dict)
    """Per-agent-phase overrides of `harness_timeout`, keyed by phase name. The keys are not checked against any
    workflow."""

    max_limit_wait_hours: float = Field(default=0.0, ge=0, allow_inf_nan=False)
    """The longest wait for a usage-limit reset before the phase escalates; 0 never waits."""


class Run(_Model):
    """The root of the state tree: one invocation of one workflow."""

    id: str = Field(min_length=1)
    workflow: str = Field(min_length=1)
    repo_dir: Path
    base_branch: str = Field(min_length=1)
    branch_prefix: str = Field(min_length=1)
    status: Status = "pending"
    started_at: datetime | None = None
    config: RunConfig = Field(default_factory=RunConfig)
    milestone_id: str | None = None
    """The full id of the milestone card a `milestone` run drives; resume finds its milestone by this id. `None` for a
    task run. A payload without this key loads with the default."""

    stories: list[StoryRun] = Field(default_factory=list)
```

- [ ] **Step 4: Run the tests and the gates**

Run: `uv run pytest -q tests/modules/runs/domain/test_models.py`
Expected: `117 passed` (70 test functions, counting each table row).

Run: `uv run ruff check tests/modules/runs/domain/test_models.py`
Expected: `All checks passed!` If it reports `I001` on the import block, the block has the wrong number of blank lines after it: there must be exactly two blank lines between the closing `)` of the import and `def a_dispatch()`. Fix by hand (do not add a `noqa`).

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: pytest ends `N passed` with no failure (the guard test `tests/architecture/test_rules.py` included), ruff prints `All checks passed!`, xarch prints `OK: no violations` with no `strict:` line.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/domain/models.py tests/modules/runs/domain/test_models.py
git commit -m "runs: HarnessAssignment, RunConfig and Run; RunConfig's limit wait defaults to 0.0"
```

---

### Task 5: `Card`, `CardNode`, `published.py` and the `contract/`

**Files:**
- Create: `unlit/modules/runs/domain/published.py`
- Modify: `unlit/modules/runs/contract/__init__.py` (empty today; it gets the re-exports)
- Test: `tests/modules/runs/domain/test_published.py`

**Interfaces:**
- Consumes: `Attempt`, `Dispatch`, `HarnessAssignment`, `Launcher`, `PhaseRun`, `Run`, `RunConfig`, `Status`, `StoryRun`, `SubtaskRun` from `unlit.modules.runs.domain.models` (Tasks 2-4).
- Produces: `unlit.modules.runs.domain.published` with `Card(id, title, status, parent_id=None, description=None, blocked_by=[], created_at=None)` and `CardNode(id, title, status, description=None, blocked_by=[], created_at=None, children=[])`, both `extra="ignore"`, and `__all__` = the twelve names. `unlit.modules.runs.contract` with the same twelve names and the same `__all__`. Later milestones (`workflow`, `harness`, `runstore`) import from `unlit.modules.runs.contract`.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/runs/domain/test_published.py`:


```python
import pytest
from pydantic import ValidationError

from unlit.modules.runs.domain import models, published
from unlit.modules.runs.domain.published import Card, CardNode


def test_card_parses_a_show_payload_and_ignores_unknown_fields():
    card = Card.model_validate(
        {
            "id": "141c96e6-4a08-4905-b7a6-c0c993d1c20d",
            "title": "Add the unlit board adapter",
            "description": "the only caller of unlit",
            "status": "todo",
            "parent_id": "492ac463-8d23-4699-847c-31dc0aebd80f",
            "created_at": "2026-09-23T10:00:00+00:00",
            "updated_at": "2026-09-23T10:00:00+00:00",
            "blocked_by": [],
            "children": [],
        }
    )
    assert card.id == "141c96e6-4a08-4905-b7a6-c0c993d1c20d"
    assert card.title == "Add the unlit board adapter"
    assert card.status == "todo"
    assert card.parent_id == "492ac463-8d23-4699-847c-31dc0aebd80f"
    assert card.description == "the only caller of unlit"


@pytest.mark.parametrize("board_status", [
    pytest.param("todo", id="todo is kept as given"),
    pytest.param("in_progress", id="in_progress is kept as given"),
    pytest.param("done", id="done is kept as given"),
    pytest.param("blocked", id="blocked is kept as given"),
    pytest.param("on_hold", id="a status outside the run lifecycle is kept as given"),
])
def test_card_status_is_an_open_string_not_the_run_lifecycle_literal(board_status):
    assert Card(id="c1", title="t", status=board_status).status == board_status


def test_card_defaults_a_top_level_card_to_no_parent():
    card = Card(id="352e955b", title="Milestone 1", status="todo")
    assert card.parent_id is None
    assert card.description is None


def test_card_requires_id_title_and_status():
    with pytest.raises(ValidationError) as excinfo:
        Card.model_validate({"description": "no identity at all"})
    assert {error["loc"] for error in excinfo.value.errors()} == {("id",), ("title",), ("status",)}


@pytest.mark.parametrize("field", [
    pytest.param("id", id="an empty id is rejected"),
    pytest.param("status", id="an empty status is rejected"),
])
def test_card_rejects_empty_id_and_status(field):
    with pytest.raises(ValidationError) as excinfo:
        Card(**{"id": "c1", "title": "t", "status": "todo", field: ""})
    assert [error["loc"] for error in excinfo.value.errors()] == [(field,)]


def test_card_node_nests_milestone_story_subtask_depth():
    node = CardNode.model_validate(
        {
            "id": "352e955b",
            "title": "Milestone 1",
            "description": None,
            "status": "in_progress",
            "blocked_by": [],
            "created_at": "2026-09-23T10:00:00+00:00",
            "updated_at": "2026-09-23T10:00:00+00:00",
            "children": [
                {
                    "id": "492ac463",
                    "title": "Naming and the unlit board adapter",
                    "description": None,
                    "status": "in_progress",
                    "blocked_by": [],
                    "children": [
                        {
                            "id": "141c96e6",
                            "title": "Add the unlit board adapter",
                            "description": None,
                            "status": "todo",
                            "blocked_by": [],
                            "children": [],
                        }
                    ],
                }
            ],
        }
    )
    assert node.id == "352e955b"
    assert [child.id for child in node.children] == ["492ac463"]
    assert [grandchild.id for grandchild in node.children[0].children] == ["141c96e6"]
    assert node.children[0].children[0].title == "Add the unlit board adapter"


def test_card_node_has_no_parent_id_field():
    assert "parent_id" not in CardNode.model_fields
    assert CardNode(id="c1", title="t", status="todo").children == []


def test_card_node_children_default_is_per_instance():
    first = CardNode(id="c1", title="t", status="todo")
    second = CardNode(id="c2", title="t", status="todo")
    first.children.append(CardNode(id="c3", title="t", status="todo"))
    assert second.children == []


@pytest.mark.parametrize("record", [
    pytest.param(Card, id="a card defaults to no blockers and no creation time"),
    pytest.param(CardNode, id="a card node defaults to no blockers and no creation time"),
])
def test_board_card_models_default_blocked_by_to_empty_and_created_at_to_none(record):
    instance = record(id="c1", title="t", status="todo")
    assert instance.blocked_by == []
    assert instance.created_at is None


@pytest.mark.parametrize("record", [
    pytest.param(Card, id="each card gets its own blockers list"),
    pytest.param(CardNode, id="each card node gets its own blockers list"),
])
def test_board_card_models_blocked_by_default_is_per_instance(record):
    first = record(id="c1", title="t", status="todo")
    second = record(id="c2", title="t", status="todo")
    first.blocked_by.append("c9")
    assert second.blocked_by == []


def test_card_parses_blocked_by_and_created_at_from_a_show_payload():
    card = Card.model_validate(
        {
            "id": "c1",
            "title": "t",
            "status": "blocked",
            "parent_id": "p1",
            "description": None,
            "blocked_by": ["b1", "b2"],
            "created_at": "2026-09-23T10:00:00+00:00",
            "updated_at": "2026-09-23T11:00:00+00:00",
        }
    )
    assert card.blocked_by == ["b1", "b2"]
    assert card.created_at == "2026-09-23T10:00:00+00:00"
    assert isinstance(card.created_at, str)


def test_card_node_parses_blocked_by_and_created_at_at_every_depth():
    node = CardNode.model_validate(
        {
            "id": "m1",
            "title": "Milestone 1",
            "status": "todo",
            "blocked_by": [],
            "created_at": "2026-09-23T10:00:00+00:00",
            "children": [
                {
                    "id": "s1",
                    "title": "story",
                    "status": "blocked",
                    "blocked_by": ["s0"],
                    "created_at": "2026-09-23T10:01:00+00:00",
                    "children": [
                        {
                            "id": "t1",
                            "title": "subtask",
                            "status": "blocked",
                            "blocked_by": ["t0", "x9"],
                            "created_at": "2026-09-23T10:02:00+00:00",
                            "children": [],
                        }
                    ],
                }
            ],
        }
    )
    assert node.blocked_by == []
    assert node.created_at == "2026-09-23T10:00:00+00:00"
    story = node.children[0]
    assert story.blocked_by == ["s0"]
    assert story.created_at == "2026-09-23T10:01:00+00:00"
    subtask = story.children[0]
    assert subtask.blocked_by == ["t0", "x9"]
    assert subtask.created_at == "2026-09-23T10:02:00+00:00"


@pytest.mark.parametrize("record", [
    pytest.param(Card, id="a card drops unknown keys and keeps the new fields"),
    pytest.param(CardNode, id="a card node drops unknown keys and keeps the new fields"),
])
def test_board_card_models_still_ignore_unknown_keys_alongside_the_new_fields(record):
    instance = record.model_validate(
        {
            "id": "c1",
            "title": "t",
            "status": "todo",
            "blocked_by": ["b1"],
            "created_at": "2026-09-23T10:00:00+00:00",
            "updated_at": "2026-09-23T11:00:00+00:00",
            "assignee": "paulo",
        }
    )
    assert instance.blocked_by == ["b1"]
    assert instance.created_at == "2026-09-23T10:00:00+00:00"
    assert not hasattr(instance, "assignee")
    assert "updated_at" not in instance.model_dump()
    assert "assignee" not in instance.model_dump()


PUBLISHED_NAMES = {
    "Attempt",
    "Card",
    "CardNode",
    "Dispatch",
    "HarnessAssignment",
    "Launcher",
    "PhaseRun",
    "Run",
    "RunConfig",
    "Status",
    "StoryRun",
    "SubtaskRun",
}


@pytest.mark.parametrize("handed_out, defined", [
    pytest.param(published.Attempt, models.Attempt, id="Attempt is the run record itself, not a copy"),
    pytest.param(published.Dispatch, models.Dispatch, id="Dispatch is the run record itself, not a copy"),
    pytest.param(published.HarnessAssignment, models.HarnessAssignment, id="HarnessAssignment is the run record itself, not a copy"),
    pytest.param(published.Launcher, models.Launcher, id="Launcher is the run record itself, not a copy"),
    pytest.param(published.PhaseRun, models.PhaseRun, id="PhaseRun is the run record itself, not a copy"),
    pytest.param(published.Run, models.Run, id="Run is the run record itself, not a copy"),
    pytest.param(published.RunConfig, models.RunConfig, id="RunConfig is the run record itself, not a copy"),
    pytest.param(published.Status, models.Status, id="Status is the run record itself, not a copy"),
    pytest.param(published.StoryRun, models.StoryRun, id="StoryRun is the run record itself, not a copy"),
    pytest.param(published.SubtaskRun, models.SubtaskRun, id="SubtaskRun is the run record itself, not a copy"),
])
def test_published_hands_out_the_run_records_themselves(handed_out, defined):
    assert set(published.__all__) == PUBLISHED_NAMES
    assert handed_out is defined
```

- [ ] **Step 2: Run it to make sure it fails**

Run: `uv run pytest -q tests/modules/runs/domain/test_published.py`
Expected: FAIL, `ImportError while importing test module` (`cannot import name 'published'`).

- [ ] **Step 3: Write `published.py`**

Create `unlit/modules/runs/domain/published.py`:


```python
from pydantic import BaseModel, ConfigDict, Field

from unlit.modules.runs.domain.models import (
    Attempt,
    Dispatch,
    HarnessAssignment,
    Launcher,
    PhaseRun,
    Run,
    RunConfig,
    Status,
    StoryRun,
    SubtaskRun,
)

__all__ = [
    "Attempt",
    "Card",
    "CardNode",
    "Dispatch",
    "HarnessAssignment",
    "Launcher",
    "PhaseRun",
    "Run",
    "RunConfig",
    "Status",
    "StoryRun",
    "SubtaskRun",
]


class Card(BaseModel):
    """One card as the board's `show` reports it (`unlit show`; `docs/project/board-contract.md`, section 2).

    Unknown keys are ignored, not kept and not dumped. `status` is any non-empty string of the board's vocabulary, not
    the run lifecycle `Status`. `blocked_by` holds the ids this card waits on; `created_at` is the board's ISO string,
    kept as printed.
    """

    model_config = ConfigDict(extra="ignore")

    id: str = Field(min_length=1)
    title: str
    status: str = Field(min_length=1)
    parent_id: str | None = None
    description: str | None = None
    blocked_by: list[str] = Field(default_factory=list)
    created_at: str | None = None


class CardNode(BaseModel):
    """One node of the board's `tree` (`unlit tree`): a card plus its nested descendants.

    A node carries no `parent_id` of its own: the nesting under `children` is what keeps milestone, story and subtask
    depth. Unknown keys are ignored, as for `Card`.
    """

    model_config = ConfigDict(extra="ignore")

    id: str = Field(min_length=1)
    title: str
    status: str = Field(min_length=1)
    description: str | None = None
    blocked_by: list[str] = Field(default_factory=list)
    created_at: str | None = None
    children: list["CardNode"] = Field(default_factory=list)
```

- [ ] **Step 4: Write the contract's re-exports**

Replace the (empty) contents of `unlit/modules/runs/contract/__init__.py` with:


```python
from unlit.modules.runs.domain.published import (
    Attempt,
    Card,
    CardNode,
    Dispatch,
    HarnessAssignment,
    Launcher,
    PhaseRun,
    Run,
    RunConfig,
    Status,
    StoryRun,
    SubtaskRun,
)

__all__ = [
    "Attempt",
    "Card",
    "CardNode",
    "Dispatch",
    "HarnessAssignment",
    "Launcher",
    "PhaseRun",
    "Run",
    "RunConfig",
    "Status",
    "StoryRun",
    "SubtaskRun",
]
```

The `contract/` imports only `domain/published`, never `domain/models`: `xarch check` refuses the latter.

- [ ] **Step 5: Run the tests and the gates**

Run: `uv run pytest -q tests/modules/runs/domain/test_published.py`
Expected: `31 passed`.

Run: `uv run python -c "import unlit.modules.runs.contract as c; print(sorted(c.__all__))"`
Expected: `['Attempt', 'Card', 'CardNode', 'Dispatch', 'HarnessAssignment', 'Launcher', 'PhaseRun', 'Run', 'RunConfig', 'Status', 'StoryRun', 'SubtaskRun']`

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: pytest ends `N passed` with no failure (the guard test `tests/architecture/test_rules.py` included), ruff prints `All checks passed!`, xarch prints `OK: no violations` with no `strict:` line.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/domain/published.py unlit/modules/runs/contract/__init__.py tests/modules/runs/domain/test_published.py
git commit -m "runs: the board-card records, published and re-exported by the contract"
```

---

### Task 6: The test map, and the card's verification

**Files:**
- Create: `docs/project/engine-test-map/test_models.md`

**Interfaces:**
- Consumes: the names of every test written in Tasks 1, 2, 3, 4 and 5.
- Produces: the test map. Nothing imports it.

- [ ] **Step 1: Write the test map**

Create `docs/project/engine-test-map/test_models.md` with exactly this content. It has one `Tests` row per `am` test function (87, in `am`'s order) plus three `added` rows.

````markdown
# Test map: `am` `tests/test_models.py`

Source: `am` at `74cc2a0`, `tests/test_models.py`, which tests `src/agent_manager/models.py`. Card `bf3ca092`.

## Findings

- A new `RunConfig` no longer picks up the CLI's `--max-limit-wait` by itself. `am` read it from the
  `max_limit_wait_default` context variable (`am:models.py:185`), which is not brought over. Until milestone 5, a
  `RunConfig` built without a value records `0.0`. Milestone 5 must pass the flag's value when it builds the config
  (or restore the variable outside `domain/`). No `unlit` test proves the CLI default reaching a new run until then.

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `models.py`: `CANCELED`, `LEGACY_CANCELED`, `CANCELED_STATUSES`, `is_canceled`, `canonical_status` | `unlit/kernel/logic/canceled.py`: top-level functions two modules need (`runs` and `runstore`), which a `domain/` may not hold; the constants travel with the functions that read them |
| `models.py`: `Status`, `PhaseKind`, `AttemptStatus`, `Launcher`, `HarnessSeconds`, `_Model`, `Dispatch`, `Attempt`, `PhaseRun`, `SubtaskRun`, `StoryRun`, `HarnessAssignment`, `RunConfig`, `Run` | `unlit/modules/runs/domain/models.py`: validation invariants of the run's records; a run record is not a `kernel/` primitive with no business meaning |
| `models.py`: `Card`, `CardNode` | `unlit/modules/runs/domain/published.py`: the board's card, handed to other modules as it is |
| `Attempt`, `Dispatch`, `HarnessAssignment`, `Launcher`, `PhaseRun`, `Run`, `RunConfig`, `Status`, `StoryRun`, `SubtaskRun` | re-exported, not redefined, by `unlit/modules/runs/domain/published.py`, and with `Card` and `CardNode` by `unlit/modules/runs/contract/__init__.py` |
| `models.py`: `DEFAULT_MAX_LIMIT_WAIT_HOURS`, `max_limit_wait_default`, `_default_max_limit_wait` | left for milestone 5 (`runs`: the `run` command): a context variable the CLI sets from `--max-limit-wait`, not a record rule |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_dispatch_carries_the_six_launch_coordinates:39` | moved | `tests/modules/runs/domain/test_models.py::test_dispatch_carries_the_six_launch_coordinates` |  |
| `test_dispatch_requires_harness_and_role:49` | moved | `tests/modules/runs/domain/test_models.py::test_dispatch_requires_harness_and_role` |  |
| `test_dispatch_carries_an_explicit_timeout:62` | moved | `tests/modules/runs/domain/test_models.py::test_dispatch_carries_an_explicit_timeout` |  |
| `test_dispatch_defaults_its_timeout_so_older_journal_lines_still_load:78` | moved | `tests/modules/runs/domain/test_models.py::test_dispatch_defaults_its_timeout_so_older_journal_lines_still_load` |  |
| `test_dispatch_rejects_a_useless_timeout:88` | moved | `tests/modules/runs/domain/test_models.py::test_dispatch_rejects_a_useless_timeout` | the loop is a table: rows `0`, `-1.0`, `inf`, `nan` |
| `test_attempt_in_flight_has_no_terminal_fields:105` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_in_flight_has_no_terminal_fields` |  |
| `test_attempt_records_a_finished_outcome:115` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_records_a_finished_outcome` |  |
| `test_attempt_requires_n_and_dispatch:131` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_requires_n_and_dispatch` |  |
| `test_attempt_rejects_a_non_numeric_n:139` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_rejects_a_non_numeric_n` |  |
| `test_attempt_rejects_a_bool_n:145` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_rejects_a_bool_n` |  |
| `test_attempt_numbers_start_at_one:152` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_numbers_start_at_one` | the loop is a table: rows `0`, `-1` |
| `test_attempt_rejects_a_negative_duration:158` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_rejects_a_negative_duration` |  |
| `test_attempt_rejects_a_nan_or_infinite_duration:164` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_rejects_a_nan_or_infinite_duration` | the loop is a table: rows `nan`, `inf` |
| `test_attempt_keeps_a_signal_exit_code:172` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_keeps_a_signal_exit_code` |  |
| `test_attempt_rejects_an_unknown_status_naming_the_allowed_set:180` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_rejects_an_unknown_status_naming_the_allowed_set` |  |
| `test_attempt_carries_exactly_eight_fields_and_no_usage:188` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_carries_exactly_eight_fields_and_no_usage` |  |
| `test_attempt_itself_still_forbids_a_retired_usage_key:204` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_itself_still_forbids_a_retired_usage_key` |  |
| `test_phase_in_flight_has_no_end_time:216` | moved | `tests/modules/runs/domain/test_models.py::test_phase_in_flight_has_no_end_time` |  |
| `test_phase_defaults_to_pending_with_no_attempts:229` | moved | `tests/modules/runs/domain/test_models.py::test_phase_defaults_to_pending_with_no_attempts` |  |
| `test_phase_rejects_an_unknown_status_naming_the_allowed_set:237` | moved | `tests/modules/runs/domain/test_models.py::test_phase_rejects_an_unknown_status_naming_the_allowed_set` |  |
| `test_phase_rejects_an_unknown_kind:245` | moved | `tests/modules/runs/domain/test_models.py::test_phase_rejects_an_unknown_kind` |  |
| `test_phase_requires_a_name:253` | moved | `tests/modules/runs/domain/test_models.py::test_phase_requires_a_name` |  |
| `test_subtask_holds_its_phases_in_order:259` | moved | `tests/modules/runs/domain/test_models.py::test_subtask_holds_its_phases_in_order` |  |
| `test_subtask_defaults_to_pending_with_no_worktree_yet:280` | moved | `tests/modules/runs/domain/test_models.py::test_subtask_defaults_to_pending_with_no_worktree_yet` |  |
| `test_subtask_requires_a_card_id:291` | moved | `tests/modules/runs/domain/test_models.py::test_subtask_requires_a_card_id` |  |
| `test_subtask_rejects_an_empty_card_id:297` | moved | `tests/modules/runs/domain/test_models.py::test_subtask_rejects_an_empty_card_id` |  |
| `test_minimal_run_needs_only_its_identity_fields:305` | moved | `tests/modules/runs/domain/test_models.py::test_minimal_run_needs_only_its_identity_fields` |  |
| `test_a_run_without_a_milestone_id_defaults_to_none_and_a_given_one_round_trips:325` | moved | `tests/modules/runs/domain/test_models.py::test_a_run_without_a_milestone_id_defaults_to_none_and_a_given_one_round_trips` |  |
| `test_run_requires_an_id:348` | moved | `tests/modules/runs/domain/test_models.py::test_run_requires_an_id` |  |
| `test_run_rejects_an_empty_id:360` | moved | `tests/modules/runs/domain/test_models.py::test_run_rejects_an_empty_id` |  |
| `test_run_rejects_a_non_list_stories:373` | moved | `tests/modules/runs/domain/test_models.py::test_run_rejects_a_non_list_stories` |  |
| `test_run_config_accepts_a_populated_harness_map:386` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_accepts_a_populated_harness_map` |  |
| `test_run_config_rejects_zero_concurrency:403` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_rejects_zero_concurrency` |  |
| `test_run_config_rejects_an_unknown_launcher:409` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_rejects_an_unknown_launcher` |  |
| `test_run_config_accepts_and_round_trips_the_unshare_launcher:417` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_accepts_and_round_trips_the_unshare_launcher` |  |
| `test_run_config_rejects_a_harness_map_entry_missing_its_model:425` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_rejects_a_harness_map_entry_missing_its_model` |  |
| `test_run_config_story_id_defaults_to_none:431` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_story_id_defaults_to_none` |  |
| `test_run_config_accepts_a_story_id:443` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_accepts_a_story_id` |  |
| `test_run_config_rejects_a_non_string_story_id:451` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_rejects_a_non_string_story_id` |  |
| `test_run_config_verify_defaults_to_an_empty_list_and_the_opt_out_to_false:457` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_verify_defaults_to_an_empty_list_and_the_opt_out_to_false` |  |
| `test_run_config_keeps_a_verify_list_verbatim:466` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_keeps_a_verify_list_verbatim` |  |
| `test_run_config_rejects_a_non_list_verify:476` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_rejects_a_non_list_verify` |  |
| `test_run_config_accepts_allow_no_verification_true:482` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_accepts_allow_no_verification_true` |  |
| `test_run_config_isolation_warning_defaults_to_none_and_round_trips:494` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_isolation_warning_defaults_to_none_and_round_trips` |  |
| `test_story_rejects_a_negative_level:507` | moved | `tests/modules/runs/domain/test_models.py::test_story_rejects_a_negative_level` |  |
| `test_empty_identity_strings_are_rejected_everywhere:558` | moved | `tests/modules/runs/domain/test_models.py::test_empty_identity_strings_are_rejected_everywhere` | 14 rows; the table holds the record class itself, not a name looked up on the module |
| `test_full_tree_preserves_nesting_and_subtask_order:650` | moved | `tests/modules/runs/domain/test_models.py::test_full_tree_preserves_nesting_and_subtask_order` |  |
| `test_full_run_round_trips_through_json:662` | moved | `tests/modules/runs/domain/test_models.py::test_full_run_round_trips_through_json` |  |
| `test_round_trip_survives_a_naive_started_at:669` | moved | `tests/modules/runs/domain/test_models.py::test_round_trip_survives_a_naive_started_at` | the naive datetime is built with `datetime.fromisoformat`, which ruff's `DTZ` rules allow |
| `test_round_trip_keeps_an_in_flight_attempt_in_flight:679` | moved | `tests/modules/runs/domain/test_models.py::test_round_trip_keeps_an_in_flight_attempt_in_flight` |  |
| `test_journal_coordinates_are_reachable_from_the_tree:688` | moved | `tests/modules/runs/domain/test_models.py::test_journal_coordinates_are_reachable_from_the_tree` |  |
| `test_unknown_fields_are_rejected_at_every_level:704` | moved | `tests/modules/runs/domain/test_models.py::test_unknown_fields_are_rejected_at_every_level` |  |
| `test_nested_collection_defaults_are_per_instance:725` | moved | `tests/modules/runs/domain/test_models.py::test_nested_collection_defaults_are_per_instance` |  |
| `test_importing_models_needs_no_environment_and_no_disk:751` | left | — | its rule (no environment, no disk at import) is now the `uses.never` list that `xarch check --strict` holds `domain/` and `kernel/logic/` to (no `os.environ`, no `os.getenv`, no `open`), and the guard test `tests/architecture/test_rules.py` runs that check; the test patches `os.environ` and juggles `sys.modules`, which a unit test may not do |
| `test_card_parses_a_brd_show_payload_and_ignores_unknown_fields:767` | moved | `tests/modules/runs/domain/test_published.py::test_card_parses_a_show_payload_and_ignores_unknown_fields` | renamed: `brd` becomes `board` or is dropped from the name; literals say `unlit` |
| `test_card_status_is_an_open_string_not_the_run_lifecycle_literal:791` | moved | `tests/modules/runs/domain/test_published.py::test_card_status_is_an_open_string_not_the_run_lifecycle_literal` | the loop is a table of 5 rows |
| `test_card_defaults_a_top_level_card_to_no_parent:801` | moved | `tests/modules/runs/domain/test_published.py::test_card_defaults_a_top_level_card_to_no_parent` |  |
| `test_card_requires_id_title_and_status:807` | moved | `tests/modules/runs/domain/test_published.py::test_card_requires_id_title_and_status` |  |
| `test_card_rejects_empty_id_and_status:817` | moved | `tests/modules/runs/domain/test_published.py::test_card_rejects_empty_id_and_status` | the two blocks are a table: rows `id`, `status` |
| `test_card_node_nests_milestone_story_subtask_depth:827` | moved | `tests/modules/runs/domain/test_published.py::test_card_node_nests_milestone_story_subtask_depth` |  |
| `test_card_node_has_no_parent_id_field:864` | moved | `tests/modules/runs/domain/test_published.py::test_card_node_has_no_parent_id_field` |  |
| `test_card_node_children_default_is_per_instance:871` | moved | `tests/modules/runs/domain/test_published.py::test_card_node_children_default_is_per_instance` |  |
| `test_phase_carries_the_reason_it_failed:878` | moved | `tests/modules/runs/domain/test_models.py::test_phase_carries_the_reason_it_failed` |  |
| `test_brd_models_default_blocked_by_to_empty_and_created_at_to_none:891` | moved | `tests/modules/runs/domain/test_published.py::test_board_card_models_default_blocked_by_to_empty_and_created_at_to_none` | renamed: `brd` becomes `board` or is dropped from the name; literals say `unlit` |
| `test_brd_models_blocked_by_default_is_per_instance:899` | moved | `tests/modules/runs/domain/test_published.py::test_board_card_models_blocked_by_default_is_per_instance` | renamed: `brd` becomes `board` or is dropped from the name; literals say `unlit` |
| `test_card_parses_blocked_by_and_created_at_from_a_brd_show_payload:906` | moved | `tests/modules/runs/domain/test_published.py::test_card_parses_blocked_by_and_created_at_from_a_show_payload` | renamed: `brd` becomes `board` or is dropped from the name; literals say `unlit` |
| `test_card_node_parses_blocked_by_and_created_at_at_every_depth:925` | moved | `tests/modules/runs/domain/test_published.py::test_card_node_parses_blocked_by_and_created_at_at_every_depth` |  |
| `test_brd_models_still_ignore_unknown_keys_alongside_the_new_fields:965` | moved | `tests/modules/runs/domain/test_published.py::test_board_card_models_still_ignore_unknown_keys_alongside_the_new_fields` | renamed: `brd` becomes `board` or is dropped from the name; literals say `unlit` |
| `test_every_status_carrying_model_accepts_stopped:984` | moved | `tests/modules/runs/domain/test_models.py::test_every_status_carrying_model_accepts_stopped` |  |
| `test_status_literal_is_canonical:1020` | moved | `tests/modules/runs/domain/test_models.py::test_status_literal_is_canonical` |  |
| `test_attempt_status_does_not_pick_up_stopped:1033` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_status_does_not_pick_up_stopped` |  |
| `test_canceled_constants:1038` | moved | `tests/kernel/logic/test_canceled.py::test_canceled_constants` |  |
| `test_is_canceled_true:1048` | moved | `tests/kernel/logic/test_canceled.py::test_is_canceled` | merged with `test_is_canceled_false` into one table; its 2 rows |
| `test_is_canceled_false:1069` | moved | `tests/kernel/logic/test_canceled.py::test_is_canceled` | merged with `test_is_canceled_true` into one table; its 12 rows |
| `test_status_normalises_legacy_cancelled:1074` | moved | `tests/modules/runs/domain/test_models.py::test_status_normalises_legacy_cancelled` | rows hold the values of `CANCELED` and `LEGACY_CANCELED` from `unlit.kernel.logic.canceled` |
| `test_status_normalises_legacy_cancelled_from_a_raw_payload:1110` | moved | `tests/modules/runs/domain/test_models.py::test_status_normalises_legacy_cancelled_from_a_raw_payload` |  |
| `test_status_does_not_normalise_near_misses:1128` | moved | `tests/modules/runs/domain/test_models.py::test_status_does_not_normalise_near_misses` |  |
| `test_canonical_status_maps_only_the_legacy_spelling:1135` | moved | `tests/kernel/logic/test_canceled.py::test_canonical_status_maps_the_legacy_spelling` and `tests/kernel/logic/test_canceled.py::test_canonical_status_returns_any_other_value_itself` | split in two; the second is a table, one row per value, asserting `is` |
| `test_attempt_status_does_not_pick_up_cancelled:1146` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_status_does_not_pick_up_cancelled` |  |
| `test_run_config_harness_timeouts_default_to_none_and_empty:1173` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_harness_timeouts_default_to_none_and_empty` |  |
| `test_run_config_accepts_a_harness_timeout_and_per_phase_map:1188` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_accepts_a_harness_timeout_and_per_phase_map` |  |
| `test_run_config_accepts_a_harness_timeout_below_the_cli_floor:1202` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_accepts_a_harness_timeout_below_the_cli_floor` |  |
| `test_run_config_rejects_a_non_finite_or_non_positive_harness_timeout:1212` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_rejects_a_non_finite_or_non_positive_harness_timeout` |  |
| `test_run_config_rejects_an_empty_phase_key:1222` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_rejects_an_empty_phase_key` |  |
| `test_run_config_loads_a_payload_written_before_harness_timeouts:1228` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_loads_a_payload_written_before_harness_timeouts` |  |
| `test_run_config_max_limit_wait_defaults_to_never_waiting_and_is_bounded_below:1253` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_max_limit_wait_defaults_to_never_waiting_and_is_bounded_below` | a table: the `-1` row, plus added rows `nan` and `inf` |
| `test_a_new_run_config_records_the_cli_default_but_a_recorded_one_keeps_its_own:1260` | left | `tests/modules/runs/domain/test_models.py::test_a_recorded_run_config_keeps_its_own_max_limit_wait` | left in part: the context-variable half is left for milestone 5 (`runs`: the `run` command), with the variable; the recorded-value half is moved (see Findings) |
| — | added | `tests/modules/runs/domain/test_models.py::test_a_recorded_run_config_keeps_its_own_max_limit_wait` | the recorded-value half of `am`'s l. 1260 test |
| — | added | `tests/modules/runs/domain/test_models.py::test_a_run_config_payload_without_a_key_loads_its_default` | one row per `RunConfig` field; `am` proves this only for `isolation_warning` and the two timeout keys |
| — | added | `tests/modules/runs/domain/test_published.py::test_published_hands_out_the_run_records_themselves` | `published.__all__` is the twelve names, and each run record it re-exports is the object `models` defines |
````

- [ ] **Step 2: Check every `unlit` test the map names exists**

Run:

```bash
grep -o '`tests/[^`]*::test_[a-z_0-9]*`' docs/project/engine-test-map/test_models.md | tr -d '`' | sort -u | while IFS= read -r ref; do f=${ref%%::*}; n=${ref##*::}; grep -q "^def $n(" "$f" || echo "MISSING $ref"; done; echo checked
```

Expected: only `checked` is printed.

Run: `grep -c '^| `test_' docs/project/engine-test-map/test_models.md`
Expected: `87`.

- [ ] **Step 3: Run the card's verification**

Run: `timeout 600 uv run pytest -q`
Expected: `3550 passed` (the count at `ef3c9c0` plus 171 new), no failure.

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: `OK: no violations`, and no `strict:` line (in particular no `parts.domain.holds` finding and no untested file).

Run: `uv run python -c "import unlit.modules.runs.contract as c; print(sorted(c.__all__))"`
Expected: the twelve names, as in Task 5 Step 5.

- [ ] **Step 4: Commit**

```bash
git add docs/project/engine-test-map/test_models.md
git commit -m "docs: the test map for am's test_models.py"
```

---

## Self-review against the spec

- **Placement:** `canceled.py` → Task 1; `Status` … `Run` with `_Model` in `runs/domain/models.py` → Tasks 2-4; `Card`, `CardNode` defined in `published.py`, the ten run names re-exported there and the twelve in `contract/__init__.py` → Task 5; the context variable left → Task 4 (plain `0.0` default), recorded as a finding in Task 6.
- **Files table:** `pyproject.toml` and `uv.lock` (Task 2), the three new source files and the contract (Tasks 1, 2, 5), the `__init__.py` and three test files (Tasks 1, 2, 5), the test map (Task 6). No other file is touched.
- **B1:** constants, `is_canceled` and `canonical_status` exactly as `am` → Task 1, with the 14-row `test_is_canceled` table and the 7-row `is` table.
- **B2:** every field, default and bound at the cited `am` lines → Tasks 2-4; `max_limit_wait_hours` a plain `0.0` default with `ge=0` and `allow_inf_nan=False`, its `nan`/`inf` rows added; every `RunConfig` field defaulted, proved by the added 11-row table; the full-tree round trip; the 14-row identity table built from the class itself.
- **B3:** `extra="ignore"`, fields, per-instance defaults and depth → Task 5; `__all__` and the `is` identity of each re-export → Task 5's table; the contract's `__all__` → Task 5 Step 5 and Task 6 Step 3.
- **B4:** docstrings rewritten to the contract only; `unlit status`/`unlit resume`, `unlit show`/`board-contract.md` section 2, `unlit tree`; `max_limit_wait_hours`'s docstring word for word → Tasks 2-5 code.
- **Tests section:** every named test exists under the named file (checked mechanically in Task 6 Step 2); the reshaping rules (no `#` comments, loops as tables, every row with a sentence `id`, direct imports, builders renamed `a_dispatch`/`a_full_run`/`a_bare_run`, `brd` → `unlit`/`board`) are followed in the code shown.
- **Test map:** title, source line, `Findings` first, the placement table, 87 `am` rows in order plus 3 `added` rows; the four non-plain rows as the spec says → Task 6.
- **Verification:** the four commands → Task 6 Step 3.
- **Placeholders:** none; every step carries its code or command.
- **Type consistency:** `a_dispatch`, `a_full_run`, `a_bare_run`, `IDENTITY_BASELINES`, `CANONICAL_STATUSES`, `PUBLISHED_NAMES` are each defined once and used with the same name; the twelve names are the same in `published.__all__`, `contract.__all__`, `PUBLISHED_NAMES` and the expected print.
- **Departures:** two, listed under "Departures from the spec", both forced by the guard test or the verdict vocabulary; neither changes behaviour.

<!-- task-pipeline: validated -->
