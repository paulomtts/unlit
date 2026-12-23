# Test map: `am` `tests/store/test_db.py`

Source: `am` at `74cc2a0`, `tests/store/test_db.py`. Cards `37cf6efa` and `36516290`.

## Findings

1. `_ADDED_COLUMNS` and `_add_missing_columns` are not brought over: every `runs.db` is created by `unlit` with
   `phases.detail` and `runs.milestone_id` already last, and no `am.db` is ever opened (migration not brought over).
   A `runs.db` lacking them is refused with `StoreColumnsError` before anything is written, stamped or not (pinned by
   `test_opening_a_file_missing_a_column_is_refused_and_changes_nothing`). None, by design: commit `fix: refuse a
   runs.db that lacks columns` brought the refusal.
2. `open_db` has no `root`: `RunsDatabase` is given the file. None, by design.
3. The WAL retry's clock and sleep are injected into `RunsDatabase`, not read from module globals at call time; the
   WAL tests count pauses instead of timing them. None, by design.
4. `DbProjects` runs on a `SqliteClient` (with `Migration(1, RUN_PROJECTS)` in its tests), while `runs.db` is opened
   by `RunsDatabase`. Closed by card `0eefeca7`: `DbRunStore.open` registers through `DbProjects` on the file
   `RunsDatabase.open_db` created and stamped (`test_db_run_store.py::test_open_registers_the_project_once_per_repo`).
5. `_runstore` in `unlit/bootstrap/app.py:251-343` builds `RunsDatabase(StoreLayout(settings.data_dir).db_path,
   ids)`, in the folder where `unlit.db` is opened (`app.py:103`). `tests/acceptance/test_status.py::test_status` row
   `newer-runs-db` seeds `data/unlit/runs.db` and the built app refuses that file by name, so `runs.db` is proved to
   be opened beside `unlit.db`. Carries `test_paths.md` Finding 2 forward. Closed by card `67137ec6`.
6. `StoreBusyError` is raised by `BusyRetry.run` (`R::test_run_gives_up_after_the_attempt_budget`, soak
   `test_a_foreign_hold_ends_in_exactly_one_write[past-the-budget]`). Closed by card `36516290` (03.2.1.3).
7. `StoreSchemaError` takes the known version as an argument (`domain/` cannot import the adapter's
   `SCHEMA_VERSION`); the message is `am`'s with `am` → `unlit`. None, by design.
8. The retry budget (`attempts`, `deadline_seconds`, `first_pause`, `pause_cap`) and the clock, sleep and random draw
   are given to `BusyRetry`, not read from module globals at call time; `StoreBusyError` takes the budget it names
   (keyword arguments defaulting to `RETRY_ATTEMPTS` and `RETRY_DEADLINE_SECONDS`), so its message still names the
   budget in force. None, by design.
9. Closed by card `67ce9cf4` (03.2.2.3): `R::test_run_lets_base_exceptions_through` has the `LeaseLostError` row.
10. `iso` lives in `kernel/logic/`. Its production callers are `DbLeases` (card `67ce9cf4`), `DbCheckpoints` and
    `DbOutbox` (card `2e6e336b`); its other callers (`store/projects.py`, `store/writer.py`, the CLI's read side) come
    with later cards. None, by design.
11. `BusyRetry` and `immediate` are used by `DbRunStore` (card `0eefeca7`), which takes the `BusyRetry` it is given.
    `read_snapshot` is used by the read side's adapters (`unlit/modules/runstore/adapters/db_*_reader.py`). No
    `bootstrap/` code builds `BusyRetry` or `DbRunStore`: `_runstore` (`unlit/bootstrap/app.py:251-343`) builds the
    read side only, and their first application user is the write side (`run`, `resume`). Milestone 5.
12. `read_only_uri` picked `immutable=1` after checking that no `-wal` or `-shm` existed, so a writer that started
    right after the check checkpointed under a reader that took no lock, and the reader saw none of its commits.
    `open_read_only` now opens such a file `mode=rw` with `PRAGMA query_only=ON` when the file and its folder can be
    written, which locks as every connection does and removes the two files again on close; it reads `immutable` only
    where they cannot be written, so a reader needs no write access it did not have
    (`tests/modules/runstore/adapters/test_runs_database.py::test_a_reader_opened_before_a_writers_first_write_sees_it`,
    `::test_reading_a_settled_file_in_a_folder_that_cannot_be_written_creates_nothing`). Closed by the deviation in
    [engine-deviations.md](../engine-deviations.md#a-reader-of-a-settled-run-database-takes-sqlites-locks).

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `store/db.py`: the DDL of each table (`store/db.py:20-202`) | `unlit/infra/sql/tables/<table>.py`: `RUN_PROJECTS` (now `IF NOT EXISTS`), `RUNS`, `STORIES`, `SUBTASKS`, `PHASES`, `ATTEMPTS`, `CHECKPOINTS`, `CHECKPOINT_FLOORS`, `RUN_CONTROLS`, `RUN_LEASES`, `RUN_CLAIMS`, `BOARD_COMMENTS`, `META`, `EVENTS` |
| `_SCHEMA` | `unlit/modules/runstore/adapters/runs_database.py`: `SCHEMA`, one statement per string, `am`'s order |
| `_enable_wal`, `_WAL_RETRY_FIRST_PAUSE`, `_WAL_RETRY_PAUSE_CAP` | `unlit/infra/sql/opening.py`: `enable_wal` (clock and sleep injected), private pause constants |
| `_read_only_uri`; the `mode=ro` URI of `open_reader` | `unlit/infra/sql/opening.py`: `open_read_only`, `live_reader_uri` |
| `StoreSchemaError`, `StoreBusyError`, `RETRY_ATTEMPTS`, `RETRY_DEADLINE_SECONDS` | `unlit/modules/runstore/domain/errors.py` (`StoreSchemaError` gains `known`) |
| `BUSY_TIMEOUT_SECONDS`, `SCHEMA_VERSION`, `STORE_ID_KEY` | `unlit/modules/runstore/adapters/runs_database.py` |
| `open_db`, `open_db_for_migration`'s body | `RunsDatabase.open_db` |
| `store_id` | `RunsDatabase.store_id`, a static method (`adapters/` holds classes: `parts.adapters.holds`) |
| `_table_columns`, `_current_columns`, `_has_current_schema` | private in `runs_database.py` |
| `open_db_for_reading`, `open_reader` | `RunsDatabase.open_db_for_reading`, `RunsDatabase.open_reader` |
| `uuid4().hex` | `RandomIds().new().hex` (`unlit/infra/ids.py`) |
| `_ADDED_COLUMNS`, `_add_missing_columns` | replaced by a refusal: `StoreColumnsError` (Finding 1) |
| `MIGRATED_KEY`, `MigrationRequiredError`, `migration_marker`, `_refuse_unmigrated`, `open_db_for_migration` (as a name) | left: not brought over (design l. 100-101) |
| `immediate`, `read_snapshot`, `is_busy` | `unlit/infra/sql/transactions.py` |
| `run_with_retry`, `RETRY_FIRST_PAUSE`, `RETRY_PAUSE_CAP` | `unlit/modules/runstore/adapters/busy_retry.py`: `BusyRetry.run`, the budget, clock, sleep and draw given to `BusyRetry` (Finding 8); the two constants are its defaults |
| `iso` | `unlit/kernel/logic/iso.py` |

## Tests

`T` is `tests/modules/runstore/adapters/test_runs_database.py`; `E` is
`tests/modules/runstore/domain/test_errors.py`; `R` is `tests/modules/runstore/adapters/test_busy_retry.py`; `K` is
`tests/kernel/logic/test_iso.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_db_is_a_leaf_module_of_the_store_package:196` | left | | source scan; layout is held by `xarch check --strict` |
| `test_the_store_package_does_not_re_export_db_names:225` | left | | source scan; held by `xarch check --strict` |
| `test_iso_is_the_column_encoding_of_a_timestamp:229` | reshaped | `K::test_iso_is_the_column_encoding_of_a_timestamp` | the `__module__` and `_iso` source checks are held by `xarch check --strict` |
| `test_db_imports_only_the_stdlib_and_paths:238` | left | | source scan; imports are held by `xarch check --strict` |
| `test_the_wal_deadline_is_read_from_db_at_call_time:263` | left | | patches a module global; `unlit` injects the clock (`T::test_open_db_gives_up_at_the_deadline_with_the_lock_error` covers the deadline). Finding 3 |
| `test_no_caller_reaches_a_db_name_through_the_store_package:290` | left | | source scan; held by `xarch check --strict` |
| `test_open_db_creates_the_machine_file_in_wal_mode_and_no_projects_dir:306` | moved | `T::test_open_db_creates_runs_db_in_wal_mode_and_no_projects_folder` | |
| `test_two_roots_open_one_file:319` | reshaped | `T::test_two_openers_of_one_file_share_rows` | no `root` (Finding 2) |
| `test_open_db_connection_can_be_used_from_another_thread:336` | moved | `T::test_the_connection_works_from_another_thread_with_a_30_s_busy_timeout` | |
| `test_open_db_waits_out_a_writer_holding_a_fresh_db_before_wal:365` | reshaped | `T::test_open_db_waits_out_a_lock_held_before_wal` | injected clock, no `time.sleep(0.3)` |
| `test_open_db_reraises_database_is_locked_after_the_deadline:395` | reshaped | `T::test_open_db_gives_up_at_the_deadline_with_the_lock_error` | pauses counted, no elapsed time |
| `test_open_db_does_not_retry_an_error_other_than_database_is_locked:411` | reshaped | `T::test_a_file_that_is_not_sqlite_raises_at_once` | `pauses == []` instead of `< 2 s` |
| `test_enable_wal_does_not_retry_an_operational_error_other_than_locked:426` | reshaped | `T::test_enable_wal_does_not_retry_another_operational_error` | injected clock |
| `test_open_db_does_not_sleep_when_nothing_holds_a_lock:451` | moved | `T::test_open_db_does_not_pause_when_nothing_holds_a_lock` | |
| `test_open_db_creates_every_projection_table:465` | reshaped | `T::test_each_table_has_ams_columns_in_order` | every table, with its columns |
| `test_open_db_creates_the_projects_table:479` | reshaped | `T::test_each_table_has_ams_columns_in_order`, `T::test_the_projects_and_meta_columns_keep_their_types` | |
| `test_projects_repo_dir_is_unique:491` | moved | `T::test_projects_repo_dir_is_unique` | |
| `test_reopening_an_existing_db_keeps_its_rows:506` | moved | `T::test_reopening_keeps_the_rows` | |
| `test_immediate_holds_the_write_lock_from_begin:526` | moved | `T::test_immediate_holds_the_write_lock_from_begin` | |
| `test_every_project_table_has_a_not_null_project_id_first:543` | moved | `T::test_every_project_table_has_a_not_null_project_id_first` | |
| `test_a_row_without_project_id_is_refused:558` | moved | `T::test_a_row_without_project_id_is_refused` | |
| `test_claims_and_comments_are_keyed_by_project_and_key:576` | moved | `T::test_claims_and_comments_are_keyed_by_project_and_key` | |
| `test_added_columns_stay_last:598` | reshaped | `T::test_each_table_has_ams_columns_in_order[phases ends in detail]`, `[runs ends in milestone_id]` | no `_ADDED_COLUMNS` (Finding 1) |
| `test_open_db_for_reading_a_settled_db_creates_no_sidecars:610` | moved | `T::test_reading_a_settled_file_creates_no_sidecars` | |
| `test_a_new_db_is_stamped_with_the_schema_version_and_reopening_keeps_it:653` | moved | `T::test_a_new_file_is_stamped_and_reopening_keeps_the_stamp` | |
| `test_an_unstamped_db_with_the_current_tables_is_stamped_and_keeps_its_rows:661` | moved | `T::test_an_unstamped_file_with_the_current_tables_is_stamped_and_keeps_its_rows` | |
| `test_open_db_refuses_a_newer_db_and_leaves_it_untouched:683` | reshaped | `T::test_a_newer_file_is_refused_and_left_as_it_was[open_db refuses a newer file and leaves it as it was]`, `E::test_the_schema_error_names_the_file_both_versions_and_unlit` | the message is pinned whole in `E` |
| `test_open_db_for_reading_refuses_a_newer_db_and_creates_nothing:705` | reshaped | `T::test_a_newer_file_is_refused_and_left_as_it_was[open_db_for_reading refuses a newer file and creates nothing]` | |
| `test_open_db_creates_the_meta_table:715` | reshaped | `T::test_each_table_has_ams_columns_in_order`, `T::test_the_projects_and_meta_columns_keep_their_types` | |
| `test_open_db_mints_a_store_id:765` | reshaped | `T::test_open_db_mints_a_store_id_and_commits_it` | with `:921` |
| `test_store_id_is_stable_across_reopen:778` | moved | `T::test_the_store_id_is_stable_across_reopens` | |
| `test_store_id_differs_across_fresh_databases:788` | reshaped | `T::test_two_fresh_files_get_different_store_ids` | two paths, no environment |
| `test_racing_first_opens_agree_on_one_store_id:802` | moved | `T::test_racing_first_opens_agree_on_one_store_id` | `ThreadPoolExecutor` |
| `test_open_db_backfills_a_store_id_into_a_stamped_db_without_one:837` | moved | `T::test_open_db_backfills_a_store_id_into_a_stamped_file_without_one` | |
| `test_store_id_is_none_on_an_in_memory_read_projection:850` | reshaped | `T::test_reading_a_missing_file_gives_an_empty_projection_and_creates_nothing` | adds that every table is present and empty |
| `test_open_db_for_reading_reads_the_store_id_open_db_minted:858` | moved | `T::test_reading_reads_the_store_id_open_db_minted` | |
| `test_open_db_for_reading_does_not_mint_into_an_existing_db:864` | moved | `T::test_reading_a_current_file_never_mints_or_writes` | adds the refused write |
| `test_store_id_reads_the_same_with_a_tuple_row_factory:875` | moved | `T::test_store_id_reads_the_same_with_a_tuple_row_factory` | |
| `test_open_db_for_reading_mints_when_it_falls_through_to_open_db:888` | reshaped | `T::test_reading_an_unstamped_file_falls_through_to_open_db` | with `:930` |
| `test_open_db_never_changes_an_existing_store_id:906` | moved | `T::test_open_db_never_changes_an_existing_store_id` | |
| `test_the_minted_store_id_is_committed_before_open_db_returns:921` | reshaped | `T::test_open_db_mints_a_store_id_and_commits_it` | with `:765` |
| `test_open_db_for_reading_stamps_an_unstamped_db_and_reads_its_rows:930` | reshaped | `T::test_reading_an_unstamped_file_falls_through_to_open_db` | with `:888` |
| `test_legacy_dbs_and_no_am_db_refuse_and_change_nothing:979` | left | | the legacy refusal is not brought over (design l. 100-101) |
| `test_legacy_dbs_and_an_am_db_without_the_marker_refuse:998` | left | | as above |
| `test_legacy_dbs_and_an_am_db_without_a_meta_table_refuse:1010` | left | | as above |
| `test_legacy_dbs_and_the_marker_open_normally:1024` | left | | as above |
| `test_the_migrated_marker_and_the_store_id_coexist:1040` | left | | the migration marker is not brought over |
| `test_lock_files_sidecars_and_directories_under_projects_never_refuse:1058` | left | | as above |
| `test_the_refusal_is_checked_before_the_schema_version:1070` | left | | as above |
| `test_store_open_on_an_unmigrated_machine_refuses_before_any_run_directory:1078` | left | | as above |
| `test_the_refusal_check_does_not_wait_for_a_writer_holding_a_transaction:1090` | left | | as above |
| `test_migration_marker_is_none_and_creates_nothing_without_an_am_db:1113` | left | | `migration_marker` is not brought over |
| `test_migration_marker_is_none_without_a_meta_table_or_without_its_row:1118` | left | | as above |
| `test_migration_marker_reads_the_value_and_changes_nothing:1132` | left | | as above |
| `test_open_db_for_migration_creates_the_full_schema_on_an_unmigrated_machine:1142` | left | | `open_db_for_migration` is not brought over; its body is `RunsDatabase.open_db` |
| `test_open_db_for_migration_refuses_a_newer_db_and_leaves_it_untouched:1166` | left | | as above |
| `test_run_with_retry_returns_the_jobs_value_without_sleeping:1208` | moved | `R::test_run_returns_the_jobs_value_without_sleeping` | |
| `test_run_with_retry_retries_busy_then_returns:1221` | moved | `R::test_run_retries_busy_then_returns` | |
| `test_run_with_retry_retries_locked_and_extended_busy_codes:1242` | moved | `R::test_run_retries_locked_and_extended_busy_codes` | |
| `test_run_with_retry_gives_up_after_the_attempt_budget:1258` | moved | `R::test_run_gives_up_after_the_attempt_budget` | |
| `test_run_with_retry_stops_at_the_deadline_before_the_attempt_budget:1284` | moved | `R::test_run_stops_at_the_deadline_before_the_attempt_budget` | |
| `test_run_with_retry_clamps_the_pause_to_the_time_left:1303` | moved | `R::test_run_clamps_the_pause_to_the_time_left` | |
| `test_run_with_retry_backoff_doubles_is_jittered_and_capped:1321` | reshaped | `R::test_run_backoff_doubles_is_jittered_and_capped` | `attempts=8, deadline_seconds=100.0` given to `BusyRetry`, not patched (Finding 8) |
| `test_run_with_retry_reads_the_budget_at_call_time:1341` | reshaped | `R::test_run_uses_the_budget_it_was_given` | `attempts=2` given, not patched (Finding 8) |
| `test_run_with_retry_does_not_retry_other_errors:1420` | reshaped | `R::test_run_does_not_retry_other_errors` | `StoreSchemaError` takes `known` |
| `test_run_with_retry_lets_lease_lost_and_other_base_exceptions_through:1448` | reshaped | `R::test_run_lets_base_exceptions_through` | every row, `LeaseLostError` included (Finding 9) |
| `test_run_with_retry_lets_an_interrupt_during_a_pause_through:1466` | moved | `R::test_run_lets_an_interrupt_during_a_pause_through` | |
| `test_run_with_retry_with_no_time_left_raises_after_one_attempt_without_sleeping:1486` | reshaped | `R::test_run_with_no_time_left_raises_after_one_attempt_without_sleeping` | `deadline_seconds=0.0` given, not patched (Finding 8) |
| `test_run_with_retry_returns_a_falsy_value_unchanged:1506` | moved | `R::test_run_returns_a_falsy_value_unchanged` | |
| `test_run_with_retry_reruns_an_immediate_write_refused_by_a_real_lock:1519` | moved | `R::test_run_reruns_an_immediate_write_refused_by_a_real_lock` | |
| `test_open_reader_is_read_only_and_sees_committed_rows:1549` | moved | `T::test_open_reader_is_read_only_and_sees_only_committed_rows` | |
| `test_read_snapshot_leaves_no_transaction_open:1604` | reshaped | `T::test_read_snapshot_leaves_no_transaction_open` | `_head` on `events` instead of `store_events.head` |
| `test_read_snapshot_hides_a_commit_made_after_its_first_read:1621` | reshaped | `T::test_read_snapshot_hides_a_commit_made_after_its_first_read` | as above |
| `test_read_snapshot_sees_a_commit_made_before_its_first_read:1638` | reshaped | `T::test_read_snapshot_sees_a_commit_made_before_its_first_read` | as above |
| `test_without_read_snapshot_a_later_statement_sees_a_concurrent_commit:1650` | reshaped | `T::test_without_read_snapshot_a_later_statement_sees_a_concurrent_commit` | as above; the negative control |
| `test_read_snapshot_rolls_back_and_reraises_on_error:1665` | reshaped | `T::test_read_snapshot_rolls_back_and_reraises_on_error` | as above |
| `test_read_snapshot_refuses_an_open_transaction:1681` | reshaped | `T::test_read_snapshot_refuses_an_open_transaction` | as above |
| `test_read_snapshot_on_the_in_memory_projection:1708` | reshaped | `T::test_read_snapshot_on_the_in_memory_projection` | as above |
| `test_read_snapshot_on_an_immutable_connection:1720` | reshaped | `T::test_read_snapshot_on_an_immutable_connection` | as above |
| — | added | `E::test_the_busy_error_names_the_operation_and_the_budget` | pins Finding 6's message |
| — | added | `T::test_a_file_where_the_data_folder_must_be_raises_oserror` | |
| — | added | `T::test_events_are_append_only` | the two triggers |
| — | added | `T::test_the_event_indexes_exist` | |
| — | added | `T::test_the_events_have_an_index_by_kind` | the step-cost read's `events_kind_seq`, on a new file and on a stamped file made before it |
| — | added | `T::test_check_constraints_refuse_unknown_values` | the five `CHECK`s |
| — | added | `T::test_reading_a_missing_file_gives_an_empty_projection_and_creates_nothing` | the schema half |
| — | added | `T::test_reading_a_current_file_never_mints_or_writes` | the refused-write half |
| — | added | `T::test_open_reader_on_a_missing_file_raises_and_creates_nothing` | |
| — | added | `T::test_reading_a_file_that_is_not_sqlite_raises_and_changes_nothing` | |
| — | added | `T::test_reading_while_a_writer_is_open_sees_its_later_commits` | `mode=ro` while sidecars exist |
| — | added | `T::test_opening_a_file_missing_a_column_is_refused_and_changes_nothing` | pins Finding 1 |
| — | added | `T::test_writing_into_the_empty_projection_touches_no_file` | |
| — | added | `T::test_open_reader_does_not_check_the_schema_version` | carried `am` behaviour |
| — | added | `E::test_the_busy_error_names_the_budget_it_was_given` | the budget `StoreBusyError` is given (Finding 8) |
| — | added | `R::test_is_busy_reads_only_the_primary_code` | `am` proves it only through `run_with_retry` |
| — | added | `T::test_immediate_commits_an_open_implicit_transaction_first` | |
| — | added | `T::test_immediate_rolls_back_and_reraises_on_error` | |
| — | added | `T::test_a_connection_refused_by_immediate_is_left_ready_for_the_next_write` | what re-running a job on one connection relies on |
| — | added | `T::test_an_sqlite_error_inside_read_snapshot_leaves_the_connection_reading` | |
| — | added | `R::test_one_busy_retry_runs_each_write_on_a_fresh_budget` | one `BusyRetry` serves many writes |
| — | added | `R::test_a_single_attempt_budget_raises_on_the_first_busy_without_a_pause` | |
