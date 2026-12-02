# Test map: `am` `tests/store/test_writer.py`

Source: `am` at `74cc2a0`, `tests/store/test_writer.py`. Card `0eefeca7`.

## Findings

1. No application code uses `DbRunStore`, so it has no port; the card whose application code first uses it adds
   `RunStore`. None, by design.
2. `submit`, `read`, `waiting` and `inherit_across_fork` are public (`am`: `_submit`, `_read`, `_jobs.qsize()`,
   `_inherit_across_fork`), so tests reach no private name; later cards' methods call `submit` and `read`. Flagged
   for the maintainer.
3. `bind_lease` comes with this card, because the fence cannot be proved without a bound token; card 03.2.4.4 brings
   the other lease methods. Flagged for the maintainer.
4. The writing connection is the store's `SqliteClient` connection on the writer thread, so a `Db*` adapter called in
   a job joins its transaction (`S::test_a_db_adapter_called_in_a_job_joins_its_transaction`); `am`'s `connection`
   property is not brought over, because that connection may not leave its thread. Its busy wait is set to
   `RunsDatabase`'s 30 s (`S::test_the_writer_waits_as_long_for_a_lock_as_runs_database`); `SqliteClient` turns
   foreign keys on, which `am`'s connection did not (`test_leases.md` and `test_events.md` Finding 3). Flagged for the
   maintainer.
5. `read_connection` opens `RunsDatabase.open_reader()` on the store's file; a store over an in-memory database cannot
   be built, so `am:851`'s `ValueError` has nothing to prove, and `_main_file` is not brought over. Flagged for the
   maintainer.
6. A `COMMIT` that fails leaves the transaction open, because `immediate` commits outside its `try`, in `am` and here:
   the next job's `immediate` then commits that transaction first.
   `S::test_a_failure_outside_every_savepoint_fails_the_whole_batch` proves a failure outside every savepoint at
   `RELEASE` (a body runs `ROLLBACK`, so `RELEASE job_1` raises `no such savepoint`); no test pins the `COMMIT` case.
   Flagged for the maintainer.
7. The at-fork hook is proved by `S::test_a_forked_child_never_waits_on_the_parents_writer`, which forks a real child
   inside the default gate (`uv run pytest -q`); `am` kept it opt-in (`e2e_fake`). It is not a soak test: the soak
   tier may import only `adapters/` and `bootstrap/`, a `DbRunStore` needs `SqliteClient` from `infra/`, and the
   soak litmus sends a one-pass test elsewhere. `inherit_across_fork` and weak tracking are proved without a fork
   (`S::test_a_store_inherited_across_a_fork_is_inert`, `S::test_a_store_is_held_weakly`). `am:2513`'s
   `time.monotonic()` bound on `close` is dropped (no wall-clock assertion). Flagged for the maintainer.
8. `_text`, `_log`, `_node_lines`, `_insert_event` and `_record` sit in `am:35-505` but have no caller until cards
   03.2.4.2, 03.2.4.4 and 03.2.5.1. Those cards.
9. The writer thread is named `unlit-store-writer-<run_id>`. None, by design.
10. `open` takes `now` (the `projects` row's `created_at`) and `projects` (a `DbProjects` over the store's client)
    instead of reading the clock and resolving the path itself. None, by design.
11. Seven source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
12. 38 rows are `left` for cards 03.2.4.2, 03.2.4.4 and 03.2.5.1. Card 03.2.5.1.
13. `DbRunStore` takes `leases` (`DbLeases`), `retry` (`BusyRetry`) and, in `open`, `projects` (`DbProjects`) as
    parameters, because `xarch` lets only `bootstrap/` build an adapter (`parts.adapters.holds.classes.built_by`);
    `retry` has no default. Both must work over the store's `client`. The first card whose application code opens the
    store builds them in `bootstrap/`. Flagged for the maintainer.
14. A child forked while the parent's writer is inside a transaction can never write the parent's `runs.db`: SQLite's
    per-process lock table is copied into the child and never updated there, so the child's `BEGIN IMMEDIATE` waits
    out its busy timeout and fails `database is locked`, even after the parent commits. The same holds in `am`. The
    forked-child test writes the child's own store to a second file. Flagged for the maintainer.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `Store` | `DbRunStore` in `unlit/modules/runstore/adapters/db_run_store.py` |
| `Store.__init__(conn, run_id, project_id)` | `DbRunStore(client, database, leases, retry, run_id, project_id)` (Findings 4, 13) |
| `Store.open(root, run_id)` | `DbRunStore.open(client, database, projects, leases, retry, repo_dir, run_id, now)` (Findings 10, 13) |
| `store_db.open_db` | `RunsDatabase.open_db` |
| `store_projects.resolve` | `DbProjects.register` |
| `store_db.run_with_retry` | `BusyRetry.run` |
| `store_db.immediate`, `store_db.is_busy` | `immediate`, `is_busy` in `unlit/infra/sql/transactions.py` |
| `store_leases.read_lease` | `DbLeases.read_lease` |
| `store_db.open_reader` | `RunsDatabase.open_reader` |
| `_submit`, `_read`, `_jobs.qsize()`, `_inherit_across_fork` | `submit`, `read`, `waiting`, `inherit_across_fork` (Finding 2) |
| `_Job`, `_drain`, `_run_alone`, `_run_batch`, `_transact`, `_transact_batch`, `_check_fence`, `_open_reader`, `_STORES`, `_after_fork_in_child`, `_CLOSED`, `_FORKED` | private, in the same file |
| `connection`, `_main_file` | not brought over (Findings 4, 5) |
| `_text`, `_log`, `_node_lines`, `_insert_event`, `_record` | their cards (Finding 8) |
| the `repo` fixture | `_store` and `_parts` in `S` |
| `_Caller`, `_Gate`, `_wait_enqueued`, `_traced`, `_begins`, `_savepoints`, `_inserting`, `_coalesced`, `_enqueue_in_order`, `_wait_all`, `_busy`, `_insert_meta`, `_meta_keys`, `_writer_threads`, `_main_file_of` | test-local helpers of `S` (`_main_file_of` is `_main_file`) |
| `RETRY_FIRST_PAUSE` monkeypatching | `_retry` in `S`: a `BusyRetry` whose clock never moves and whose sleep records the pause |
| `_STORE_LEAVES`, `_WRITER_MAY_IMPORT`, `_imported_modules`, `_hits`, `_record_tree`, `_project_ids`, `_run`, `_attempt`, `_count`, `_events`, `_take_t1`, `_raise_*` | left with their tests, or reshaped into `S` (`_raise_*` kept as they are) |
| `_in_forked_child`, `FORK_DEADLINE` | `_in_forked_child`, `_fork` and `_exit_code` in `S`, bounded by `TIMEOUT` |

## Tests

`S` is `tests/modules/runstore/adapters/test_db_run_store.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_store_is_defined_in_the_writer_module:77` | left | | source scan of `am`'s package; `xarch check --strict` holds placement and imports (Finding 11) |
| `test_the_store_package_holds_no_code_and_re_exports_nothing:84` | left | | source scan; `xarch check --strict` (Finding 11) |
| `test_writer_imports_only_models_and_the_store_leaves:122` | left | | source scan; `xarch check --strict` (Finding 11) |
| `test_no_store_leaf_imports_the_writer:134` | left | | source scan; `xarch check --strict` (Finding 11) |
| `test_no_caller_reaches_store_through_the_store_package:164` | left | | source scan; `xarch check --strict` (Finding 11) |
| `test_writer_module_docstring_states_a_contract:192` | left | | source scan; `xarch check --strict` (Finding 11) |
| `test_every_source_caller_binds_the_one_store_class:198` | left | | source scan; `xarch check --strict` (Finding 11) |
| `test_store_open_resolves_the_project_once_per_repo:211` | reshaped | `S::test_open_registers_the_project_once_per_repo` | observed through a second client; also the store id and `user_version` (closes `test_db.md` Finding 4) |
| `test_store_open_through_a_symlink_is_the_same_project:231` | reshaped | `S::test_open_through_a_symlink_is_the_same_project` | the count is read through a second client, not `Store.connection` |
| `test_store_project_id_is_read_only_and_set_by_the_constructor:248` | moved | `S::test_project_id_and_run_id_are_set_by_the_constructor_and_read_only` | `run_id` too |
| `test_every_row_the_store_writes_carries_its_project_id:317` | left | | needs every write method and `rebuild_from_events`: card 03.2.5.1 |
| `test_every_job_runs_on_the_one_writer_thread:440` | reshaped | `S::test_every_job_runs_on_the_one_writer_thread` | `submit` for `_submit`; the thread is `unlit-store-writer-…` |
| `test_jobs_run_in_the_order_they_were_enqueued:458` | reshaped | `S::test_jobs_run_in_the_order_they_were_submitted` | `waiting` for `_jobs.qsize()`; keys read with `read` |
| `test_a_failing_job_fails_only_its_own_caller:482` | moved | `S::test_a_failing_job_fails_only_its_own_caller` | |
| `test_a_base_exception_from_a_job_reaches_its_caller_unchanged:516` | moved | `S::test_a_base_exception_from_a_job_reaches_its_caller_unchanged` | rows `lease-lost`, `keyboard-interrupt` |
| `test_a_busy_job_is_rolled_back_and_re_run_from_its_start:532` | reshaped | `S::test_a_busy_job_is_rolled_back_and_re_run_from_its_start` | an injected `_retry` for `RETRY_FIRST_PAUSE`; the one pause is counted |
| `test_a_job_busy_past_the_budget_raises_store_busy_error:555` | reshaped | `S::test_a_job_busy_past_the_budget_raises_store_busy_error` | an injected `_retry` |
| `test_an_integrity_error_is_not_retried:585` | reshaped | `S::test_an_integrity_error_is_not_retried` | an injected `_retry` |
| `test_a_submit_from_inside_a_job_raises_instead_of_deadlocking:603` | reshaped | `S::test_a_submit_from_inside_a_job_raises_instead_of_deadlocking` | the message starts with the inner operation |
| `test_close_without_a_write_and_twice_is_safe:618` | reshaped | `S::test_close_without_a_write_and_twice_is_safe` | `submit` after `close` raises, for `connection.execute` |
| `test_close_lets_already_enqueued_jobs_finish:628` | reshaped | `S::test_close_lets_already_submitted_jobs_finish` | `waiting` for `_jobs.qsize()` |
| `test_close_from_inside_a_job_raises:659` | reshaped | `S::test_close_from_inside_a_job_raises` | `submit` for `_submit` |
| `test_a_write_racing_close_either_lands_or_raises_programming_error:671` | reshaped | `S::test_a_write_racing_close_either_lands_or_raises_programming_error` | `submit` for `_submit` |
| `test_a_read_does_not_wait_for_a_running_write:709` | reshaped | `S::test_a_read_does_not_wait_for_a_running_write` | `read` of `meta` keys for `latest_checkpoint` and `pending_comments` (cards 03.2.4.3) |
| `test_a_read_sees_the_callers_own_completed_write:758` | reshaped | `S::test_a_read_sees_the_callers_own_completed_write` | `submit` and `read` for `save_checkpoint` and `latest_checkpoint` |
| `test_reads_use_the_read_connection_and_writes_the_writing_connection:775` | reshaped | `S::test_the_read_connection_is_a_kept_read_only_connection_on_the_same_file` | the writing connection is read inside a job, for `Store.connection` |
| `test_the_writer_is_not_used_by_reads:806` | left | | `S::test_a_read_does_not_use_the_writer` proves the `read` half; the seven read methods: cards 03.2.4.3, 03.2.4.4, 03.2.5.1 (card 03.2.5.1) |
| `test_close_joins_the_writer_and_closes_both_connections:817` | reshaped | `S::test_close_stops_the_writer_and_closes_both_connections` | the writing connection, taken from a job, reports closed after `close` |
| `test_a_write_or_read_after_close_raises_programming_error:840` | reshaped | `S::test_a_write_or_a_read_after_close_raises_programming_error` | rows `submit`, `read`, `read-connection`; the exact message; `_reader` is not read |
| `test_the_first_read_of_a_store_over_an_in_memory_connection_raises_value_error:851` | left | | no in-memory store can be built (Finding 5) |
| `test_no_writer_thread_exists_until_the_first_write:897` | reshaped | `S::test_no_writer_thread_exists_until_the_first_write` | `read` and `submit` for `latest_checkpoint` and `beat` |
| `test_a_write_from_inside_a_job_raises_instead_of_deadlocking:912` | left | | the guard through `beat`: card 03.2.4.4; `S::test_a_submit_from_inside_a_job_raises_instead_of_deadlocking` proves it through `submit` |
| `test_after_commit_runs_on_the_writer_thread_before_the_next_job:924` | reshaped | `S::test_after_commit_runs_on_the_writer_thread_before_the_next_job` | `bind_lease` in an `after_commit` and a seeded lease row for `take_lease`; a fenced `submit` for `record_story` |
| `test_store_open_creates_nothing_under_runs:968` | reshaped | `S::test_open_creates_nothing_but_the_database` | the `record_run` half is card 03.2.4.2's (`am:982`) |
| `test_every_record_writes_no_journal_file_and_returns_the_committed_line:982` | left | | `record_*`: card 03.2.4.2 |
| `test_a_runs_existing_journal_file_is_left_byte_identical:1005` | left | | `record_*`: card 03.2.4.2 |
| `test_a_journal_path_that_is_a_directory_does_not_stop_a_record:1039` | left | | `record_*`: card 03.2.4.2 |
| `test_a_record_commits_its_event_and_its_row_together:1098` | left | | `record_*`: card 03.2.4.2 |
| `test_a_failed_row_write_leaves_no_event_and_consumes_no_run_seq:1123` | left | | `record_*`: card 03.2.4.2 |
| `test_record_returns_the_line_numbered_by_the_events_table:1147` | left | | `record_*`: card 03.2.4.2 |
| `test_each_run_numbers_its_own_events_from_one:1166` | left | | `record_*`: card 03.2.4.2 |
| `test_a_busy_re_run_of_a_record_writes_one_event_and_one_line:1183` | left | | `record_*`: card 03.2.4.2 |
| `test_a_canceled_status_is_stored_verbatim:1210` | left | | `record_*`: card 03.2.4.2 |
| `test_a_legacy_cancelled_event_is_stored_verbatim:1223` | left | | `record_*`: card 03.2.4.2 |
| `test_coalesced_jobs_queued_together_commit_in_one_transaction:1301` | reshaped | `S::test_coalesced_jobs_queued_together_commit_in_one_transaction` | `_traced` sets the trace inside a job, for `Store.connection` |
| `test_no_caller_in_a_batch_returns_before_the_commit:1322` | reshaped | `S::test_no_caller_in_a_batch_returns_before_the_commit` | the observation before the commit is `read` |
| `test_a_job_that_cannot_batch_runs_alone_in_queue_order:1356` | reshaped | `S::test_a_job_that_cannot_batch_runs_alone_in_queue_order` | `submit` for `_submit` |
| `test_a_coalesced_job_with_after_commit_runs_alone:1381` | reshaped | `S::test_a_coalesced_job_with_after_commit_runs_alone` | `submit` for `_submit` |
| `test_close_finishes_a_queued_batch_then_stops:1420` | reshaped | `S::test_close_finishes_a_queued_batch_then_stops` | `waiting` for `_jobs.qsize()` |
| `test_a_batch_busy_past_the_budget_fails_every_caller:1450` | reshaped | `S::test_a_batch_busy_past_the_budget_fails_every_caller` | an injected `_retry` |
| `test_a_failure_outside_every_savepoint_fails_the_whole_batch:1484` | reshaped | `S::test_a_failure_outside_every_savepoint_fails_the_whole_batch` | a body-run `ROLLBACK` makes `RELEASE` fail, for the monkeypatched `immediate` (Finding 6) |
| `test_a_job_raising_in_a_batch_fails_only_its_own_caller:1553` | reshaped | `S::test_a_job_raising_in_a_batch_fails_only_its_own_caller` | rows `value-error`, `integrity-error`, `operational-error` |
| `test_a_base_exception_in_a_batch_reaches_only_its_caller:1590` | reshaped | `S::test_a_base_exception_in_a_batch_reaches_only_its_caller` | rows `lease-lost`, `keyboard-interrupt` |
| `test_a_busy_job_re_runs_the_whole_batch:1619` | reshaped | `S::test_a_busy_job_re_runs_the_whole_batch` | an injected `_retry` |
| `test_outcomes_come_from_the_batchs_final_attempt:1654` | reshaped | `S::test_outcomes_come_from_the_batchs_final_attempt` | an injected `_retry` |
| `test_a_fenced_job_in_a_batch_is_fenced_in_its_own_savepoint:1687` | reshaped | `S::test_a_fenced_job_in_a_batch_is_fenced_in_its_own_savepoint` | `bind_lease` and a seeded lease row for `take_lease` |
| `test_heartbeat_writes_waiting_together_share_one_transaction:1732` | left | | lease and control writes: card 03.2.4.4 |
| `test_record_jobs_never_batch:1763` | left | | `record_*`: card 03.2.4.2 |
| `test_two_beats_in_one_batch_leave_the_later_heartbeat:1793` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_stale_token_heartbeat_in_a_batch_changes_nothing_and_fails_no_one:1814` | left | | lease and control writes: card 03.2.4.4 |
| `test_heartbeats_racing_records_all_land:1847` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_lost_lease_writes_no_line_no_event_and_no_row:1881` | left | | `S::test_a_fenced_job_of_a_store_that_lost_its_lease_raises_and_writes_nothing` proves the fence half; `take_lease` and `record_story`: card 03.2.4.4 |
| `test_rebuild_from_events_is_one_transaction_without_a_token:1909` | left | | `rebuild_from_events`: card 03.2.5.1 |
| `test_concurrent_record_calls_all_land:1929` | left | | `record_*`: card 03.2.4.2; `S::test_concurrent_submits_all_land` proves the writer half |
| `test_a_busy_re_run_of_take_lease_still_claims_every_key:1953` | left | | lease and control writes: card 03.2.4.4 |
| `test_an_after_commit_failure_reaches_the_caller_and_keeps_the_commit:1985` | reshaped | `S::test_an_after_commit_failure_reaches_the_caller_and_keeps_the_commit` | `submit(after_commit=...)` for the patched `bind_lease` |
| `test_mark_control_handled_writes_one_control_handled_event_with_the_row:2097` | left | | lease and control writes: card 03.2.4.4 |
| `test_mark_control_handled_of_an_unknown_seq_changes_nothing:2128` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_second_mark_control_handled_keeps_the_first_and_writes_no_event:2142` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_failed_control_handled_insert_leaves_the_request_pending:2159` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_first_take_lease_writes_one_lease_acquired_event:2179` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_take_lease_with_no_claims_records_an_empty_claims_list:2213` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_take_over_a_dead_holder_writes_lease_taken_over_naming_it:2225` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_re_take_under_the_same_token_writes_lease_taken_over:2249` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_failed_lease_event_rolls_the_take_back_and_leaves_the_store_unbound:2273` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_busy_re_run_of_take_lease_commits_one_lease_event:2302` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_lease_event_takes_a_run_seq_but_is_no_node_line:2327` | left | | lease and control writes: card 03.2.4.4 |
| `test_the_other_lease_writes_record_no_event:2345` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_take_refused_by_a_live_lease_records_one_claim_conflict:2381` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_take_refused_by_a_held_claim_records_its_key_and_holder:2419` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_failed_claim_conflict_write_is_logged_and_the_refusal_still_raised:2455` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_base_exception_from_the_claim_conflict_job_propagates:2485` | left | | lease and control writes: card 03.2.4.4 |
| `test_every_store_is_tracked_weakly_for_the_fork_hook:2502` | reshaped | `S::test_a_store_is_held_weakly` | the membership in `_STORES` (private) is not read |
| `test_the_at_fork_hook_leaves_every_open_store_inert:2513` | reshaped | `S::test_a_store_inherited_across_a_fork_is_inert` | `inherit_across_fork` called directly, for the patched `_STORES`; rows `never-written`, `already-closed`; no wall-clock bound (Finding 7) |
| `test_a_forked_child_never_waits_on_the_parents_writer:2584` | reshaped | `S::test_a_forked_child_never_waits_on_the_parents_writer` | a gate and a waiting caller, for the held `_state_lock`; in the default gate, not opt-in (Finding 7); the child's own store is a second file (Finding 14) |

Counts: Tests 85, Mapped 39 (moved 3, reshaped 36), Left 46, Added 13.

## Added

- `S::test_open_refuses_a_newer_database_and_registers_nothing`: a file stamped `SCHEMA_VERSION + 1` raises
  `StoreSchemaError` and its bytes are unchanged.
- `S::test_waiting_counts_the_jobs_queued_behind_the_running_one`: `waiting` is 2 behind a gate, 0 after.
- `S::test_concurrent_submits_all_land`: four threads, ten submits each, 40 keys, no error (the writer half of `:1929`).
- `S::test_the_writer_waits_as_long_for_a_lock_as_runs_database`: `PRAGMA busy_timeout` in a job is 30000 (Finding 4).
- `S::test_after_commit_does_not_run_when_the_body_fails`.
- `S::test_a_fenced_job_of_a_store_that_lost_its_lease_raises_and_writes_nothing`: rows `deleted` (`holder is None`),
  `taken-over` (the new holder's row); nothing written; the next unfenced job returns.
- `S::test_an_unfenced_job_or_an_unbound_store_writes_whatever_the_lease`: rows `unfenced-job`, `never-bound`,
  `unbound-again`.
- `S::test_the_fence_sees_an_earlier_batch_jobs_uncommitted_write`: the fence reads on the job's connection, inside its
  savepoint.
- `S::test_a_db_adapter_called_in_a_job_joins_its_transaction`: a `DbLeases` write in a job is undone with the job.
- `S::test_an_open_that_fails_to_register_leaves_no_connection_open`: a refused `projects` insert leaves only
  `runs.db` (no `-wal`, no `-shm`).
- `S::test_a_base_exception_from_after_commit_reaches_its_caller_and_keeps_the_commit`.
- `S::test_a_read_that_raises_leaves_the_store_readable`.
- `S::test_close_behind_a_lone_coalesced_job_runs_it_then_stops`.

`S::test_a_fenced_job_lands_while_its_token_holds_the_lease` is mapped in `test_leases.md`,
`S::test_a_write_from_another_thread_after_close_starts_no_writer` in `test_store.md`, and
`S::test_a_read_does_not_use_the_writer` is named by the `:806` row.
