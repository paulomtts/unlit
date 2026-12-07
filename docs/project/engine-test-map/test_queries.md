# Test map: `am` `tests/store/test_queries.py`

Source: `am` at `74cc2a0`, `tests/store/test_queries.py`. Cards `4f9f6e54`, `301fb10c`, `957604eb`.

## Findings

1. `am`'s `tests/store/test_queries.py` proves the paging and scoping of `list_runs`, but not `progress`, `card_id`,
   `story_id`, `load_run`, `run_status`, `run_config` or most of `latest_run_id`: `am` proves those through `Store` in
   `tests/test_store.py`, which is not brought over. This card proves them directly (`Q`, the 14 added tests); the
   `test_store.py` rows belong to the card that brings over `store/writer.py` and its map. Flagged for the maintainer.
   The `test_store.py` rows are mapped in [test_store.md](test_store.md) by card `599ac420`. Closed by card `599ac420`.
2. `RunSummary.status` is typed by `RunStatus`, a copy of `runs`' `Status` in runstore's `domain/`, because `domain/`
   may not import another module's `contract/`. `Q::test_a_summary_reads_every_run_status_and_only_those` pins that the
   two hold the same values. Moving `Status` to `kernel/` (design §6 l. 148, l. 150-152) would remove the copy, and
   joins [test_replay.md](test_replay.md) Finding 2. Milestone 2, the maintainer's call.
3. No production code uses `RunQueries` yet (in `am` its callers are `cli.py`'s `runs`, `status`, `pause`, `resume`,
   `reset` and `orchestrate.py`); it has no port, and the card that first uses it adds one. `RunLease` is never filled
   here; `cli.runs_for` fills it, with the `runs` read side. Card `599ac420` made `DbRunStore`, an adapter, its first
   user; no application code uses it, so still no port. None, by design.
4. `SqliteClient` enforces `runs.project_id`'s foreign key, which `am`'s connections never did, so a run naming no
   `projects` row is reachable only with foreign keys off; the tests turn them off to pin that such a run is still
   listed with `project=None`. None, by design.
5. `RunQueries` takes the `SqliteClient` and joins the caller's `connect()` block, where `am` took a connection; a
   caller listing and loading over one connection opens one block
   (`Q::test_no_query_writes_or_leaves_a_transaction_open`). `load_run` runs on a `RunsDatabase` read connection
   through `DbRunStore.load_run` (`test_db_run_store.py::test_load_run_returns_the_tree_the_records_wrote`,
   `test_db_run_store.py::test_the_read_methods_do_not_use_the_writer` row `load_run`) and on any given connection
   (`Q::test_load_run_reads_through_a_given_connection`). Closed by card `599ac420`.
6. Five tests are left: three source scans, which `xarch check --strict` holds, and two patch seams of `Store`,
   `cli.py` and `orchestrate.py`, which go with those files. None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `RunLease`, `ProgressCount`, `ProgressCurrent`, `RunProgress`, `RunProject`, `RunSummary` | `unlit/modules/runstore/domain/run_summary.py` |
| `models.Status` (as `RunSummary.status` uses it) | `RunStatus` in `unlit/modules/runstore/domain/run_summary.py` (Finding 2) |
| `AllProjects`, `ALL_PROJECTS`, `RunCursor` | `unlit/modules/runstore/domain/run_cursor.py` |
| `list_runs`, `latest_run_id`, `load_run`, `run_status`, `run_config`, `run_project_id`, `run_known`, `run_cursor` | methods of `RunQueries(store)` in `unlit/modules/runstore/adapters/run_queries.py` |
| `_progress_count`, `_CURRENT_PHASE_SQL`, `_run_progress`, `_summary` | private to `unlit/modules/runstore/adapters/run_queries.py` |
| `models.Run`, `StoryRun`, `SubtaskRun`, `PhaseRun`, `Attempt`, `RunConfig` | `unlit.modules.runs.contract` |
| `models.canonical_status`, `models.LEGACY_CANCELED`, `models.CANCELED` | `unlit/kernel/logic/canceled.py` |
| the `conns`, `repo`, `project_id`, `other_project_id` fixtures, `_insert_run`, `_ids`, `_page_through`, `_insert_instants` | builders local to `Q` (`_client`, `_seed`, `_seeded`, `_projects`, `P`, `Q`, `_insert_run`, `_ids`, `_page_through`, `_instants`) |
| `_REPO`, `_PUBLIC_QUERY_NAMES`, `_QUERY_NAMES`, `_THROUGH_THE_PACKAGE` | left with their tests |

## Tests

`S` is `tests/modules/runstore/domain/test_run_summary.py`, `C` is `tests/modules/runstore/domain/test_run_cursor.py`,
`Q` is `tests/modules/runstore/adapters/test_run_queries.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_queries_is_a_leaf_module_of_the_store_package:55` | reshaped | `S::test_a_summary_reads_its_lease_and_project_as_their_models` | the lease is the `RunLease` model; the `__module__` half is placement, which `xarch check --strict` holds |
| `test_the_store_package_does_not_re_export_query_names:64` | left | | `unlit` has no `store` package; `xarch check --strict` holds what each part may import (Finding 6) |
| `test_queries_imports_only_the_stdlib_pydantic_and_models:71` | left | | a source scan; `xarch check --strict` holds the imports (no `pydantic` in the adapter, `runs` only through its `contract/`) (Finding 6) |
| `test_no_caller_reaches_a_query_name_through_the_store_package:108` | left | | a source scan of `am`'s callers; held by `xarch check --strict` (Findings 3, 6) |
| `test_store_load_run_reads_through_the_queries_module:139` | left | | `Store.load_run` is now `DbRunStore.load_run`, proved by behaviour in `test_db_run_store.py::test_load_run_returns_the_tree_the_records_wrote` and `test_db_run_store.py::test_rebuild_runs_on_the_writer_thread_and_load_run_on_the_caller`; a patch seam, `unlit` tests do not patch module names (Finding 6) |
| `test_callers_call_load_run_through_the_queries_module:159` | left | | guards `am`'s `cli.py`/`orchestrate.py` patch seam: milestones 2 (read side) and 5; `unlit` tests do not patch module names (Finding 6) |
| `test_list_runs_lists_only_the_given_projects_runs:200` | moved | `Q::test_list_runs_lists_only_the_given_projects_runs` | |
| `test_run_project_id_is_the_runs_project_or_none:218` | moved | `Q::test_run_project_id_is_the_runs_project_or_none` | |
| `test_run_known_is_true_for_an_events_row_or_a_runs_row:231` | moved | `Q::test_run_known_is_true_for_an_events_row_or_a_runs_row` | |
| `test_project_id_is_keyword_only_with_no_default:249` | reshaped | `Q::test_list_runs_and_latest_run_id_take_project_id_by_keyword_only` | calls, not signature inspection |
| `test_list_runs_rows_carry_their_project_beside_their_own_repo_dir:255` | moved | `Q::test_list_runs_rows_carry_their_project_beside_their_own_repo_dir` | |
| `test_list_runs_lists_a_run_with_no_project_row_with_a_null_project:269` | reshaped | `Q::test_list_runs_lists_a_run_with_no_project_row_with_a_null_project` | foreign keys off (Finding 4) |
| `test_run_summary_project_defaults_to_none:282` | reshaped | `S::test_a_summary_needs_only_its_identity`, `S::test_every_summary_model_refuses_an_unknown_key` | built and asked, not field introspection; every model, not only `RunProject` |
| `test_all_projects_lists_every_projects_runs_in_one_order:293` | moved | `Q::test_all_projects_lists_every_projects_runs_in_one_order` | |
| `test_all_projects_lists_a_run_with_no_project_row_with_a_null_project:313` | reshaped | `Q::test_all_projects_lists_a_run_with_no_project_row_with_a_null_project` | foreign keys off (Finding 4) |
| `test_all_projects_lists_a_legacy_cancelled_run_as_canceled:328` | moved | `Q::test_all_projects_lists_a_legacy_cancelled_run_as_canceled` | |
| `test_limit_returns_the_newest_rows:354` | moved | `Q::test_limit_returns_the_newest_rows` | |
| `test_paging_by_run_id_never_skips_or_repeats_a_run:391` | moved | `Q::test_paging_by_run_id_never_skips_or_repeats_a_run` | `limit` 1, 2, 3 |
| `test_a_dated_cursor_keeps_every_null_started_run:419` | moved | `Q::test_a_dated_cursor_keeps_every_null_started_run` | |
| `test_a_null_started_cursor_keeps_only_null_started_runs_with_a_smaller_id:434` | moved | `Q::test_a_null_started_cursor_keeps_only_null_started_runs_with_a_smaller_id` | |
| `test_the_last_row_as_cursor_is_an_empty_page:451` | moved | `Q::test_the_last_row_as_cursor_is_an_empty_page` | |
| `test_before_an_instant_is_strict_and_compared_in_utc:481` | moved | `Q::test_before_an_instant_is_strict_and_compared_in_utc` | rows `utc`, `offset`, `naive`, `z`, and `half-hour-offset` added |
| `test_before_an_instant_counts_fractional_seconds_and_drops_null_starts:490` | moved | `Q::test_before_an_instant_counts_fractional_seconds_and_drops_null_starts` | an offset fractional instant and `limit=1` added |
| `test_list_runs_pages_fractional_seconds_in_instant_order:509` | moved | `Q::test_list_runs_pages_fractional_seconds_in_instant_order` | |
| `test_run_cursor_is_the_stored_started_at_id_and_project:529` | moved | `Q::test_run_cursor_is_the_stored_started_at_id_and_project` | |
| `test_list_runs_paging_parameters_are_keyword_only_and_default_to_none:549` | reshaped | `Q::test_list_runs_takes_no_positional_argument` | calls, not signature inspection |
| `test_all_projects_is_the_one_sentinel_instance:555` | moved | `C::test_all_projects_is_the_one_sentinel_instance` | |

Tests 27, mapped 22, left 5. Added 18.

## Added

- `S::test_a_summary_status_is_one_of_seven_and_reads_the_legacy_spelling`: one table, the seven, `legacy-cancelled`,
  `bogus`.
- `S::test_progress_current_is_required`.
- `C::test_a_run_cursor_is_frozen_and_equal_by_fields`.
- `Q::test_a_summary_carries_the_runs_row_as_stored` (Finding 1).
- `Q::test_a_summarys_card_is_the_task_runs_first_subtask`: one table, `lowest-position`, `lowest-card-at-one-position`,
  `no-subtask`, `not-a-task-run`, `another-runs-subtask` (Finding 1).
- `Q::test_a_summarys_story_is_its_configs_story_id`: one table, `story-run`, `no-key`, `null`, `number`, `not-json`
  (Finding 1).
- `Q::test_a_summary_reads_every_run_status_and_only_those` (Finding 2).
- `Q::test_progress_counts_done_of_total_at_each_level`: one table, `no-tree-rows`, `only-done-counts-toward-done`
  (Finding 1).
- `Q::test_progress_current_is_the_started_phase_that_started_last`: one table, `started-last`,
  `null-start-sorts-last`, `smaller-story-wins-a-tie`, `smaller-card-wins-a-tie-before-position`,
  `smaller-position-wins-a-tie`, `a-done-phase-is-never-current`, `no-started-phase` (Finding 1).
- `Q::test_progress_current_attempt_is_the_highest_n_or_none`: one table, `highest-n`, `no-attempt-row`,
  `another-phase`, `other-run` (Finding 1).
- `Q::test_load_run_assembles_the_tree_in_position_order` (Finding 1).
- `Q::test_load_run_is_none_for_an_unknown_run`: a fresh store and an unknown id (Finding 1).
- `Q::test_load_run_refuses_a_drifted_projection`: one table, `story-status`, `dispatch-without-model`,
  `config-unknown-key`, `legacy-cancelled` (Finding 1).
- `Q::test_run_status_is_the_stored_status_with_the_legacy_spelling_read`: one table, `done`, `legacy-cancelled`,
  `unvalidated`, `unknown-run` (Finding 1).
- `Q::test_run_config_is_the_validated_config_or_none`: one table, `recorded`, `defaults`, `unknown-key`, `unknown-run`
  (Finding 1).
- `Q::test_latest_run_id_is_the_first_row_list_runs_lists`: a fresh store, a tie, a NULL start, `ALL_PROJECTS`, a
  project with no runs (Finding 1).
- `Q::test_no_query_writes_or_leaves_a_transaction_open`: inside a caller's block, outside any block, and joining an
  uncommitted write (Finding 5).
- `Q::test_run_cursor_reads_through_a_given_connection`: the cursor and project id from a given connection, which is
  left open and outside a transaction; the client's own file is never created (card `301fb10c`).
- `Q::test_run_known_reads_through_a_given_connection`: rows `known-in-b`, `in-neither`; from a given connection, which
  is left open and outside a transaction; the client's own file is never created (card `957604eb`).
