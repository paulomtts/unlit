# Test map: `am` `tests/store/test_writer.py`

Source: `am` at `74cc2a0`, `tests/store/test_writer.py`. Cards `0eefeca7`, `fcd8d458`, `8842d47a`, `ec1565e2`, `599ac420`.

## Findings

1. No application code uses `DbRunStore`, so it has no port; the card whose application code first uses it adds
   `RunStore`. `DbRunStore` uses `RunQueries` and `RunReplay` since card `599ac420`, adapters of its own module; still no application user and no port. None, by design.
2. `submit`, `read`, `waiting` and `inherit_across_fork` are public (`am`: `_submit`, `_read`, `_jobs.qsize()`,
   `_inherit_across_fork`), so tests reach no private name; later cards' methods call `submit` and `read`. Milestone
   2, the maintainer's call.
3. `bind_lease` came with card `0eefeca7`, because the fence cannot be proved without a bound token; the other lease methods came with card `ec1565e2` (Finding 23). Closed by card `ec1565e2`.
4. The writing connection is the store's `SqliteClient` connection on the writer thread, so a `Db*` adapter called in
   a job joins its transaction (`S::test_a_db_adapter_called_in_a_job_joins_its_transaction`); `am`'s `connection`
   property is not brought over, because that connection may not leave its thread. Its busy wait is set to
   `RunsDatabase`'s 30 s (`S::test_the_writer_waits_as_long_for_a_lock_as_runs_database`); `SqliteClient` turns
   foreign keys on, which `am`'s connection did not (`test_leases.md` and `test_events.md` Finding 3). Milestone 2,
   the maintainer's call.
5. `read_connection` opens `RunsDatabase.open_reader()` on the store's file; a store over an in-memory database cannot
   be built, so `am:851`'s `ValueError` has nothing to prove, and `_main_file` is not brought over. Milestone 2, the
   maintainer's call.
6. A `COMMIT` that fails left the transaction open in `am`, because `immediate` committed outside its `try`; here
   `immediate` commits inside it and rolls back, so the next job starts clean
   (`D::test_immediate_rolls_back_when_the_commit_itself_fails`, a deferred foreign key refused at `COMMIT`).
   `S::test_a_failure_outside_every_savepoint_fails_the_whole_batch` proves a failure outside every savepoint at
   `RELEASE`. Closed by `D::test_immediate_rolls_back_when_the_commit_itself_fails`; see
   [engine-deviations.md](../engine-deviations.md).
7. The at-fork hook is proved by `S::test_a_forked_child_never_waits_on_the_parents_writer`, which forks a real child
   inside the default gate (`uv run pytest -q`); `am` kept it opt-in (`e2e_fake`). It is not a soak test: the soak
   tier may import only `adapters/` and `bootstrap/`, a `DbRunStore` needs `SqliteClient` from `infra/`, and the
   soak litmus sends a one-pass test elsewhere. `inherit_across_fork` and weak tracking are proved without a fork
   (`S::test_a_store_inherited_across_a_fork_is_inert`, `S::test_a_store_is_held_weakly`). `am:2513`'s
   `time.monotonic()` bound on `close` is dropped (no wall-clock assertion). Milestone 2, the maintainer's call.
8. `_log` came with card `ec1565e2`, used by `_record_claim_conflict` (Finding 24); `_node_lines` is `DbRunStore._node_lines`, called by `replay_events` and `rebuild_from_events`. Closed by card `599ac420`.
9. The writer thread is named `unlit-store-writer-<run_id>`. None, by design.
10. `open` takes `now` (the `projects` row's `created_at`) and `projects` (a `DbProjects` over the store's client)
    instead of reading the clock and resolving the path itself. None, by design.
11. Seven source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
12. Three rows were `left` for card 03.2.5.1 (`:317`, `:806`, `:1909`); card `599ac420` mapped them. Closed by card `599ac420`.
13. `DbRunStore` takes `leases` (`DbLeases`), `retry` (`BusyRetry`) and, in `open`, `projects` (`DbProjects`) as
    parameters, because `xarch` lets only `bootstrap/` build an adapter (`parts.adapters.holds.classes.built_by`);
    `retry` has no default. Both must work over the store's `client`. The first card whose application code opens the
    store builds them in `bootstrap/`. Milestone 5.
14. A child forked while the parent's writer is inside a transaction can never write the parent's `runs.db`: SQLite's
    per-process lock table is copied into the child and never updated there, so the child's `BEGIN IMMEDIATE` waits
    out its busy timeout and fails `database is locked`, even after the parent commits. The same holds in `am`. The
    forked-child test writes the child's own store to a second file. Milestone 2, the maintainer's call.
15. `_insert_event` stamps the event with an injected `Clock` (`unlit.kernel.time.Clock`, `DbRunStore`'s `clock`), not
    `datetime.now(timezone.utc)`; it is still read inside the job, so a busy re-run reads it again
    (`S::test_a_record_stamps_its_event_with_the_clock_read_on_the_writer_thread`,
    `S::test_a_busy_re_run_of_a_record_writes_one_event_and_one_row`). Milestone 2, the maintainer's call.
16. The five row writers (`am:571-745`) are a sibling adapter, `DbRunRows`
    (`unlit/modules/runstore/adapters/db_run_rows.py`), with public `write_run`, `write_story`, `write_subtask`,
    `write_phase` and `write_attempt`, built outside `DbRunStore` like `DbLeases`; `_text` is its private helper. The
    SQL is `am`'s; `R` proves every column, the upsert and `position`. Milestone 2, the maintainer's call.
17. `DbRunStore(client, database, leases, events, rows, clock, retry, run_id, project_id)` and
    `DbRunStore.open(client, database, projects, leases, events, rows, clock, retry, repo_dir, run_id, now)` take
    `events` (`DbEvents`), `rows` (`DbRunRows`) and `clock` after `leases`; `events` and `rows` work over the store's
    `client`, so they join the job's transaction; `open` keeps `now` for the `projects` row. Milestone 2, the
    maintainer's call.
18. Failures `am` forced by monkeypatching private writers are forced through public input: a
    `RAISE(ABORT)` trigger on `stories` makes the row write fail after the event insert
    (`S::test_a_failed_row_write_leaves_no_event_and_spends_no_run_seq`), and a `DbEvents` subclass busy once after its
    insert makes the job re-run (`S::test_a_busy_re_run_of_a_record_writes_one_event_and_one_row`). Milestone 2, the
    maintainer's call.
19. `_record` (`am:472-504`) is not a function of its own: `guards.no-callbacks` refuses a call of a callable
    parameter (`write_row(conn)`), so each `record_*` submits its own fenced job, which inserts the event, writes the
    row and returns `event.journal_line()` in `am`'s order. Behaviour unchanged. Milestone 2, the maintainer's call.
20. The five readers of `DbCheckpoints` and `DbOutbox` take a keyword-only `connection`: given, the query runs on it
    and the client's connection is not opened. `am`'s readers took a connection; `unlit`'s take the `SqliteClient`
    (card `2e6e336b`), whose connection is the calling thread's writable one, and from inside a job the job's own. The
    store's readers pass the read connection; without the keyword every existing caller reads as before
    (`tests/modules/runstore/adapters/test_db_checkpoints.py::test_the_readers_read_through_a_given_connection`,
    `tests/modules/runstore/adapters/test_db_outbox.py::test_pending_comments_reads_through_a_given_connection`).
    Milestone 2, the maintainer's call.
21. `DbRunStore(client, database, leases, events, rows, checkpoints, outbox, clock, retry, run_id, project_id)` and
    `DbRunStore.open(client, database, projects, leases, events, rows, checkpoints, outbox, clock, retry, repo_dir,
    run_id, now)` take `checkpoints` (`DbCheckpoints`) and `outbox` (`DbOutbox`) after `rows`, both over the store's
    `client`, so a checkpoint or comment write joins the job's transaction. Milestone 2, the maintainer's call.
22. `am:670`'s read delegations (`tests/store/test_leases.py`) are proved by behaviour, not a spy: a read during a held
    write sees nothing (`S::test_a_read_method_does_not_wait_for_a_running_write`), a read inside a job sees only
    committed rows (`S::test_a_read_method_inside_a_job_sees_only_committed_rows`), reads never wait on the writer
    (`S::test_the_read_methods_do_not_use_the_writer`). Milestone 2, the maintainer's call.
23. The lease methods (`take_lease`, `release_claims`, `beat`, `close_window`, `release_lease`, `adopt_lease`,
    `set_lease_holder`, `mark_control_handled`) are unfenced, as in `am`: a token that lost the lease beats, closes and
    releases nothing, silently (`S::test_a_lease_is_touched_only_through_its_own_token`,
    `S::test_a_stale_token_heartbeat_in_a_batch_changes_nothing_and_fails_no_one`); `pending_controls` reads on the read
    connection through `DbLeases.pending_controls(..., connection=)`. None, by design.
24. `_record_claim_conflict`'s warning is on the logger `unlit.modules.runstore.adapters.db_run_store` (`am`:
    `agent_manager.store.writer`). None, by design.
25. `DbEvents.run_lines` and `RunQueries.load_run` take a keyword-only `connection`, as the readers of Finding 20: the
    store's `load_run` and `replay_events` pass the read connection, and the rebuild's reads join its job; without it
    they read as before (`tests/modules/runstore/adapters/test_db_events.py::test_run_lines_reads_through_a_given_connection`,
    `tests/modules/runstore/adapters/test_run_queries.py::test_load_run_reads_through_a_given_connection`). Milestone
    2, the maintainer's call.
26. `DbRunStore(client, database, leases, events, rows, checkpoints, outbox, queries, replay, clock, retry, run_id,
    project_id)` and `DbRunStore.open(client, database, projects, leases, events, rows, checkpoints, outbox, queries,
    replay, clock, retry, repo_dir, run_id, now)` take `queries` (`RunQueries`, over the store's `client`) and `replay`
    (`RunReplay`) after `outbox`; only `bootstrap/` builds them. Milestone 2, the maintainer's call.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `Store` | `DbRunStore` in `unlit/modules/runstore/adapters/db_run_store.py` |
| `Store.__init__(conn, run_id, project_id)` | `DbRunStore(client, database, leases, events, rows, checkpoints, outbox, queries, replay, clock, retry, run_id, project_id)` (Findings 4, 13, 17, 21, 26) |
| `Store.open(root, run_id)` | `DbRunStore.open(client, database, projects, leases, events, rows, checkpoints, outbox, queries, replay, clock, retry, repo_dir, run_id, now)` (Findings 10, 13, 17, 21, 26) |
| `store_db.open_db` | `RunsDatabase.open_db` |
| `store_projects.resolve` | `DbProjects.register` |
| `store_db.run_with_retry` | `BusyRetry.run` |
| `store_db.immediate`, `store_db.is_busy` | `immediate`, `is_busy` in `unlit/infra/sql/transactions.py` |
| `store_leases.read_lease` | `DbLeases.read_lease` |
| `store_db.open_reader` | `RunsDatabase.open_reader` |
| `_submit`, `_read`, `_jobs.qsize()`, `_inherit_across_fork` | `submit`, `read`, `waiting`, `inherit_across_fork` (Finding 2) |
| `_Job`, `_drain`, `_run_alone`, `_run_batch`, `_transact`, `_transact_batch`, `_check_fence`, `_open_reader`, `_STORES`, `_after_fork_in_child`, `_CLOSED`, `_FORKED` | private, in the same file |
| `connection`, `_main_file` | not brought over (Findings 4, 5) |
| `_log` | `_log` in `unlit/modules/runstore/adapters/db_run_store.py` (Finding 24) |
| `_node_lines` | `DbRunStore._node_lines` (private; Finding 8) |
| `load_run`, `rebuild_from_events`, `replay_events` | `DbRunStore`, same names |
| `_delete_run` | `DbRunRows.delete_run` |
| `store_queries.load_run` | `RunQueries.load_run(..., connection=)` (Finding 25) |
| `store_replay.replay`, `store_replay.diverging` | `RunReplay.replay`, `RunReplay.diverging` |
| `record_run`, `record_story`, `record_subtask`, `record_phase`, `record_attempt`, `_insert_event` | `DbRunStore`, same names |
| `save_checkpoint`, `latest_checkpoint`, `latest_turn_checkpoint`, `latest_open_checkpoint`, `checkpoint_cards`, `enqueue_comment`, `mark_comment_posted`, `record_comment_failure`, `pending_comments` | `DbRunStore`, same names; the readers pass the read connection to `DbCheckpoints`/`DbOutbox` (Finding 20) |
| `take_lease`, `_record_claim_conflict`, `release_claims`, `beat`, `close_window`, `release_lease`, `adopt_lease`, `set_lease_holder`, `pending_controls`, `mark_control_handled` | `DbRunStore`, same names; `pending_controls` passes the read connection to `DbLeases` (Finding 23) |
| `_take_t1`, `_plant_holder`, `_plant_control`, `_claims`, `_failing_insert_for`, `_recording_take_lease`, `_stamped_between`, `_NO_COORDINATES` | `_take`, `_plant_holder`, `_plant_control`, `_claims`, `_FailingEvents`, `_RecordingLeases`, the `_Ticks` reading, `_NO_COORDINATES` in `S` |
| `_record` | the fenced job each `record_*` submits (Finding 19) |
| `_text`, `_write_run_row`, `_write_story_row`, `_write_subtask_row`, `_write_phase_row`, `_write_attempt_row` | `DbRunRows`: `_text`, `write_run`, `write_story`, `write_subtask`, `write_phase`, `write_attempt` (Finding 16) |
| `datetime.now(timezone.utc)` in `_insert_event` | `clock.now()` (Finding 15) |
| `store_events.insert`, `store_events.journal_line`, `store_events.read`, `store_events.run_lines`, `eventlines.run_lines` | `DbEvents.insert`, `EventRow.journal_line`, `DbEvents.read`, `DbEvents.run_lines` (read through an observer client in `S`) |
| `eventlines.journal_file` | `StoreLayout(data_dir).journal_path` |
| the `repo` fixture | `_store` and `_parts` in `S` |
| `_Caller`, `_Gate`, `_wait_enqueued`, `_traced`, `_begins`, `_savepoints`, `_inserting`, `_coalesced`, `_enqueue_in_order`, `_wait_all`, `_busy`, `_insert_meta`, `_meta_keys`, `_writer_threads`, `_main_file_of` | test-local helpers of `S` (`_main_file_of` is `_main_file`) |
| `RETRY_FIRST_PAUSE` monkeypatching | `_retry` in `S`: a `BusyRetry` whose clock never moves and whose sleep records the pause |
| `_STORE_LEAVES`, `_WRITER_MAY_IMPORT`, `_imported_modules`, `_hits`, `_take_t1`, `_raise_*` | left with their tests, or reshaped into `S` (`_raise_*` kept as they are) |
| `_record_tree`, `_project_ids` | `_record_tree` and `_project_ids` in `S` |
| `_run`, `_attempt`, `_count`, `_events`, `_STORY`, `_SUBTASK`, `_PHASE` | test-local helpers of `S` (`_events` and `_count` read through an observer client); `S` adds `_lines`, `_row`, `_refuse`, `_allow`, `_record_all`, `_subtask`, `_journal_texts`, `_Ticks`, `_BusyAfterInsert` |
| `_in_forked_child`, `FORK_DEADLINE` | `_in_forked_child`, `_fork` and `_exit_code` in `S`, bounded by `TIMEOUT` |

## Tests

`S` is `tests/modules/runstore/adapters/test_db_run_store.py`; `R` is `tests/modules/runstore/adapters/test_db_run_rows.py`.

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
| `test_every_row_the_store_writes_carries_its_project_id:317` | reshaped | `S::test_every_row_the_store_writes_carries_its_project_id` | another repo registered first; a floored checkpoint, a comment, a lease with a claim and a control; after a rebuild the tree tables still carry the store's id |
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
| `test_a_read_does_not_wait_for_a_running_write:709` | reshaped | `S::test_a_read_does_not_wait_for_a_running_write`, `S::test_a_read_method_does_not_wait_for_a_running_write` | the second through `latest_checkpoint` and `pending_comments`, with SQL inserts in the held job for `insert_checkpoint` and `enqueue_comment` |
| `test_a_read_sees_the_callers_own_completed_write:758` | reshaped | `S::test_a_read_sees_the_callers_own_completed_write` | `submit` and `read` for `save_checkpoint` and `latest_checkpoint` |
| `test_reads_use_the_read_connection_and_writes_the_writing_connection:775` | reshaped | `S::test_the_read_connection_is_a_kept_read_only_connection_on_the_same_file` | the writing connection is read inside a job, for `Store.connection` |
| `test_the_writer_is_not_used_by_reads:806` | reshaped | `S::test_a_read_does_not_use_the_writer`, `S::test_the_read_methods_do_not_use_the_writer`, `S::test_replay_events_reads_on_the_caller_while_a_write_runs` | rows of the seven readers, `load_run` added by card `599ac420`; `replay_events` by its own test |
| `test_close_joins_the_writer_and_closes_both_connections:817` | reshaped | `S::test_close_stops_the_writer_and_closes_both_connections` | the writing connection, taken from a job, reports closed after `close` |
| `test_a_write_or_read_after_close_raises_programming_error:840` | reshaped | `S::test_a_write_or_a_read_after_close_raises_programming_error` | rows `submit`, `read`, `read-connection`; the exact message; `_reader` is not read; `S::test_a_checkpoint_or_comment_call_after_close_raises_programming_error` for the checkpoint and comment methods |
| `test_the_first_read_of_a_store_over_an_in_memory_connection_raises_value_error:851` | left | | no in-memory store can be built (Finding 5) |
| `test_no_writer_thread_exists_until_the_first_write:897` | reshaped | `S::test_no_writer_thread_exists_until_the_first_write` | `read` and `submit` for `latest_checkpoint` and `beat` |
| `test_a_write_from_inside_a_job_raises_instead_of_deadlocking:912` | reshaped | `S::test_a_checkpoint_or_comment_write_from_inside_a_job_raises_instead_of_deadlocking` | row `beat`, beside the other lease writers' rows; `S::test_a_submit_from_inside_a_job_raises_instead_of_deadlocking` proves it through `submit` |
| `test_after_commit_runs_on_the_writer_thread_before_the_next_job:924` | reshaped | `S::test_after_commit_runs_on_the_writer_thread_before_the_next_job` | `bind_lease` in an `after_commit` and a seeded lease row for `take_lease`; a fenced `submit` for `record_story` |
| `test_store_open_creates_nothing_under_runs:968` | reshaped | `S::test_open_creates_nothing_but_the_database` | the `record_run` half is `S::test_every_record_returns_the_committed_line_and_writes_nothing_outside_the_database` |
| `test_every_record_writes_no_journal_file_and_returns_the_committed_line:982` | reshaped | `S::test_every_record_returns_the_committed_line_and_writes_nothing_outside_the_database` | observer reads (`DbEvents.run_lines`, `DbEvents.read`) for the read connection; the journal path from `StoreLayout`; also nothing beside `runs.db` and nothing in the repo |
| `test_a_runs_existing_journal_file_is_left_byte_identical:1005` | reshaped | `S::test_a_reopened_store_numbers_from_the_events_table_and_leaves_a_journal_file_alone` | rows `valid-file`, `torn-middle-line`; `StoreLayout.journal_path` for `eventlines.journal_file` |
| `test_a_journal_path_that_is_a_directory_does_not_stop_a_record:1039` | reshaped | `S::test_a_journal_path_that_is_a_directory_does_not_stop_a_record` | `StoreLayout.journal_path` for `eventlines.journal_file` |
| `test_a_record_commits_its_event_and_its_row_together:1098` | reshaped | `S::test_a_record_commits_its_event_and_its_row_together` | rows `run`, `story`, `subtask`, `phase`, `attempt`; observer reads for the read connection |
| `test_a_failed_row_write_leaves_no_event_and_consumes_no_run_seq:1123` | reshaped | `S::test_a_failed_row_write_leaves_no_event_and_spends_no_run_seq` | a `RAISE(ABORT)` trigger on `stories` for the monkeypatched `_write_story_row` (Finding 18) |
| `test_record_returns_the_line_numbered_by_the_events_table:1147` | reshaped | `S::test_a_record_stamps_its_event_with_the_clock_read_on_the_writer_thread` | an injected clock for the wall clock, read on the writer thread (Finding 15) |
| `test_each_run_numbers_its_own_events_from_one:1166` | moved | `S::test_each_run_numbers_its_own_events_from_one` | |
| `test_a_busy_re_run_of_a_record_writes_one_event_and_one_line:1183` | reshaped | `S::test_a_busy_re_run_of_a_record_writes_one_event_and_one_row` | a `DbEvents` subclass busy once after its insert and `_retry`, for the patched `_write_run_row` and `RETRY_FIRST_PAUSE` (Finding 18) |
| `test_a_canceled_status_is_stored_verbatim:1210` | reshaped | `S::test_a_canceled_status_is_stored_as_the_model_holds_it` | rows `canceled`, `legacy-spelling`; the `runs` row's status too |
| `test_a_legacy_cancelled_event_is_stored_verbatim:1223` | reshaped | `S::test_a_legacy_cancelled_event_is_stored_verbatim` | `submit` and the store's own `DbEvents` for `_submit` and `store_events.insert` |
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
| `test_heartbeat_writes_waiting_together_share_one_transaction:1732` | reshaped | `S::test_heartbeat_writes_waiting_together_share_one_transaction` | the row read through an observer client; the savepoints counted too |
| `test_record_jobs_never_batch:1763` | reshaped | `S::test_record_jobs_never_batch` | coalesced `submit`s; no savepoint either; the `beat` half is `S::test_record_jobs_never_batch_with_beats` |
| `test_two_beats_in_one_batch_leave_the_later_heartbeat:1793` | reshaped | `S::test_two_beats_in_one_batch_leave_the_later_heartbeat` | the row read through an observer client |
| `test_a_stale_token_heartbeat_in_a_batch_changes_nothing_and_fails_no_one:1814` | reshaped | `S::test_a_stale_token_heartbeat_in_a_batch_changes_nothing_and_fails_no_one` | the row read through an observer client |
| `test_heartbeats_racing_records_all_land:1847` | reshaped | `S::test_heartbeats_racing_records_all_land` | events and lines read through an observer client |
| `test_a_lost_lease_writes_no_line_no_event_and_no_row:1881` | reshaped | `S::test_a_lost_lease_writes_no_event_and_no_row` | the lease taken by `take_lease` and deleted by an observer; `S::test_a_record_of_a_store_that_lost_its_lease_writes_no_event_and_no_row` proves the record half with a seeded lease |
| `test_rebuild_from_events_is_one_transaction_without_a_token:1909` | reshaped | `S::test_a_rebuild_failing_after_the_delete_leaves_every_row_as_it_was` | row `unbound`; `_FailingRows` for the patched `_write_story_row` |
| `test_concurrent_record_calls_all_land:1929` | moved | `S::test_concurrent_record_calls_all_land` | |
| `test_a_busy_re_run_of_take_lease_still_claims_every_key:1953` | reshaped | `S::test_a_busy_re_run_of_take_lease_commits_one_event_and_every_claim` | a `DbEvents` busy once after its insert, for the patched `take_lease`; the claims a generator |
| `test_an_after_commit_failure_reaches_the_caller_and_keeps_the_commit:1985` | reshaped | `S::test_an_after_commit_failure_reaches_the_caller_and_keeps_the_commit` | `submit(after_commit=...)` for the patched `bind_lease` |
| `test_mark_control_handled_writes_one_control_handled_event_with_the_row:2097` | reshaped | `S::test_mark_control_handled_writes_one_control_handled_event_with_the_row` | `ts` is the `_Ticks` reading, not a wall-clock window |
| `test_mark_control_handled_of_an_unknown_seq_changes_nothing:2128` | reshaped | `S::test_mark_control_handled_changes_nothing_for_an_unknown_or_handled_seq` | row `unknown-seq` |
| `test_a_second_mark_control_handled_keeps_the_first_and_writes_no_event:2142` | reshaped | `S::test_mark_control_handled_changes_nothing_for_an_unknown_or_handled_seq` | row `handled-twice` |
| `test_a_failed_control_handled_insert_leaves_the_request_pending:2159` | reshaped | `S::test_a_failed_control_handled_insert_leaves_the_request_pending` | `_FailingEvents` for the patched `store_events.insert` |
| `test_a_first_take_lease_writes_one_lease_acquired_event:2179` | reshaped | `S::test_a_first_take_lease_writes_one_lease_acquired_event` | `ts` is the `_Ticks` reading taken on the writer thread |
| `test_a_take_lease_with_no_claims_records_an_empty_claims_list:2213` | reshaped | `S::test_a_take_lease_with_no_claims_records_an_empty_claims_list` | events read through an observer client |
| `test_a_take_over_a_dead_holder_writes_lease_taken_over_naming_it:2225` | reshaped | `S::test_a_take_over_a_dead_holder_writes_lease_taken_over_naming_it` | the holder planted through an observer client |
| `test_a_re_take_under_the_same_token_writes_lease_taken_over:2249` | reshaped | `S::test_a_re_take_under_the_same_token_writes_lease_taken_over` | events read through an observer client |
| `test_a_failed_lease_event_rolls_the_take_back_and_leaves_the_store_unbound:2273` | reshaped | `S::test_a_failed_lease_event_rolls_the_take_back_and_leaves_the_store_unbound` | `_FailingEvents` for the patched `store_events.insert` |
| `test_a_busy_re_run_of_take_lease_commits_one_lease_event:2302` | reshaped | `S::test_a_busy_re_run_of_take_lease_commits_one_event_and_every_claim` | `_BusyAfterInsert` and `_retry` for `RETRY_FIRST_PAUSE` |
| `test_a_lease_event_takes_a_run_seq_but_is_no_node_line:2327` | reshaped | `S::test_a_lease_event_takes_a_run_seq_but_is_no_node_line` | lines read through an observer client |
| `test_the_other_lease_writes_record_no_event:2345` | reshaped | `S::test_the_other_lease_writes_record_no_event` | events read through an observer client |
| `test_a_take_refused_by_a_live_lease_records_one_claim_conflict:2381` | reshaped | `S::test_a_take_refused_by_a_live_lease_records_one_claim_conflict` | `_RecordingLeases` for the patched `take_lease` |
| `test_a_take_refused_by_a_held_claim_records_its_key_and_holder:2419` | reshaped | `S::test_a_take_refused_by_a_held_claim_records_its_key_and_holder` | events and claims read through an observer client |
| `test_a_failed_claim_conflict_write_is_logged_and_the_refusal_still_raised:2455` | reshaped | `S::test_a_failed_claim_conflict_write_is_logged_and_the_refusal_still_raised` | the logger `unlit.modules.runstore.adapters.db_run_store` (Finding 24) |
| `test_a_base_exception_from_the_claim_conflict_job_propagates:2485` | reshaped | `S::test_a_base_exception_from_the_claim_conflict_job_propagates` | `_FailingEvents` raising `KeyboardInterrupt` |
| `test_every_store_is_tracked_weakly_for_the_fork_hook:2502` | reshaped | `S::test_a_store_is_held_weakly` | the membership in `_STORES` (private) is not read |
| `test_the_at_fork_hook_leaves_every_open_store_inert:2513` | reshaped | `S::test_a_store_inherited_across_a_fork_is_inert` | `inherit_across_fork` called directly, for the patched `_STORES`; rows `never-written`, `already-closed`; no wall-clock bound (Finding 7) |
| `test_a_forked_child_never_waits_on_the_parents_writer:2584` | reshaped | `S::test_a_forked_child_never_waits_on_the_parents_writer` | a gate and a waiting caller, for the held `_state_lock`; in the default gate, not opt-in (Finding 7); the child's own store is a second file (Finding 14) |

Counts: Tests 85, Mapped 77 (moved 5, reshaped 72), Left 8, Added 32.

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
- `S::test_a_record_of_a_store_that_lost_its_lease_writes_no_event_and_no_row`: the record half of `:1881`; no event,
  no `stories` row.
- `S::test_a_record_from_inside_a_job_raises_instead_of_deadlocking`: the `RuntimeError` names `record_story`.
- `R::test_each_row_is_written_with_its_columns`: rows `run`, `story`, `subtask`, `phase`, `attempt`; every column.
- `R::test_a_path_that_is_none_is_stored_as_null`: rows `worktree-path`, `attempt-paths`.
- `R::test_writing_a_row_again_updates_it_and_keeps_its_position`: rows `story`, `subtask`, `phase`, `run`,
  `attempt`; written again under another project, the `project_id` and `position` are kept.
- `R::test_position_counts_only_the_rows_siblings`: rows `stories-per-run`, `subtasks-per-story`, `phases-per-card`.
- `R::test_a_row_joins_the_callers_transaction`.
- `S::test_a_busy_re_run_of_save_checkpoint_writes_one_row`: a `DbCheckpoints` busy once after its insert; one
  checkpoint row and one floor row, seq 0.
- `S::test_concurrent_saves_of_one_card_number_without_gaps`: four threads, five saves each; seqs 0-19.
- `S::test_comment_writes_touch_only_this_stores_project`: two stores of two projects over one file; only the
  writer's project's row is marked and counted.
- `S::test_a_read_method_inside_a_job_sees_only_committed_rows`: no deadlock; the job's own rows unseen (Finding 22).
- `S::test_a_store_that_only_read_starts_no_writer`.
- `S::test_a_checkpoint_or_comment_write_from_inside_a_job_raises_instead_of_deadlocking`: rows the four writers;
  the `RuntimeError` names the writer.
- `S::test_pending_controls_sees_only_committed_requests`: a read beside a held write returns `[]` at once; a read
  inside a job returns `[]` and does not deadlock; both rows read afterwards (Finding 23).
- `S::test_take_lease_binds_the_store_after_the_commit_and_a_refusal_keeps_the_binding`: a fenced write lands after
  the take and is refused after a steal; a refused re-take leaves the binding to `t1`.
- `E::test_run_lines_reads_through_a_given_connection` (`tests/modules/runstore/adapters/test_db_events.py`): the
  given connection's lines, the client's file never created (Finding 25).
- `Q::test_load_run_reads_through_a_given_connection` (`tests/modules/runstore/adapters/test_run_queries.py`): the same
  for `load_run` (Finding 25).
- `R::test_delete_run_deletes_only_that_runs_tree_rows`: another run's tree, the six row-only tables and `events`
  unchanged; a second call is a no-op.
- `R::test_delete_run_outside_a_committed_block_is_rolled_back`.

`S::test_a_fenced_job_lands_while_its_token_holds_the_lease` is mapped in `test_leases.md`,
`S::test_a_write_from_another_thread_after_close_starts_no_writer` in `test_store.md`, and
`S::test_a_read_does_not_use_the_writer` is named by the `:806` row.
