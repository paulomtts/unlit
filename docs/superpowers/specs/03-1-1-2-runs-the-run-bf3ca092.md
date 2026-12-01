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
