# Test map: `am` `tests/test_store.py`

Source: `am` at `74cc2a0`, `tests/test_store.py`. Cards `0eefeca7`, `fcd8d458`, `8842d47a`, `ec1565e2`, `599ac420`.

## Findings

1. The fence, the closed store and the writer thread are proved through `submit` (`S` 10, 26, 27, 44-46), through
   `record_*` (`S::test_a_record_of_a_store_that_lost_its_lease_writes_no_event_and_no_row`,
   `S::test_a_record_on_a_closed_store_raises_and_appends_nothing`,
   `S::test_a_record_stamps_its_event_with_the_clock_read_on_the_writer_thread`) and through the checkpoint and comment
   writers (`S::test_every_checkpoint_and_comment_write_of_a_store_that_lost_its_lease_raises_and_writes_nothing`,
   `S::test_a_checkpoint_or_comment_call_after_close_raises_programming_error`,
   `S::test_a_checkpoint_or_comment_write_from_inside_a_job_raises_instead_of_deadlocking`), and through
   `rebuild_from_events` (`S::test_a_rebuild_failing_after_the_delete_leaves_every_row_as_it_was`,
   `S::test_rebuild_runs_on_the_writer_thread_and_load_run_on_the_caller`,
   `S::test_a_store_that_lost_its_lease_rebuilds_nothing`, `S::test_a_rebuild_lands_inside_or_without_a_fence`,
   `S::test_a_bound_store_refusing_a_rebuild_keeps_its_lease_and_serves_on`, and the `rebuild_from_events` rows of the
   two checkpoint-or-comment tests above). Closed by card `599ac420`.
2. `:2105` spied `Store._conn.close`; `S::test_close_stops_the_writer_and_closes_both_connections` proves the writing
   connection is closed by the writer thread before it ends (the thread is joined, then the connection reports
   closed). None, by design.
3. No row is `left` for a card of milestone 2: card `599ac420` mapped the last of them. Closed by card `599ac420`.
4. Tests of `store/db.py`, `leases.py` or `checkpoints.py` with no `unlit` proof found: none whole. Three are proved
   in part, because their key assertion also calls `store/queries.py`: `test_open_db_for_reading_without_a_db_creates_nothing_and_reads_empty:6459`,
   `test_open_db_for_reading_an_existing_db_reads_its_rows_and_cannot_write:6479` and
   `test_open_db_for_reading_an_older_schema_still_reads_it:6518` (their `list_runs` and `load_run` reads), and
   `test_open_db_for_reading_reads_while_a_writer_holds_a_write_transaction:6494` for its `load_run` read; those reads
   are proved by `S::test_load_run_returns_the_tree_the_records_wrote` and
   `Q::test_list_runs_lists_only_the_given_projects_runs`, named in the four rows. Closed by card `599ac420`.
5. `_delete_run` is `DbRunRows.delete_run` (`R::test_delete_run_deletes_only_that_runs_tree_rows`), beside the row
   writers, so `DbRunStore` holds no projection SQL; the same five statements in the same order. Milestone 2, the
   maintainer's call.
6. `DbRunStore` and `open` take `queries` (`RunQueries`) and `replay` (`RunReplay`) after `outbox`
   ([test_writer.md](test_writer.md#findings) Finding 26). Milestone 2, the maintainer's call.
7. `am`'s monkeypatched spies are `_Noting` subclasses of `DbEvents`, `RunQueries` and `DbRunRows`, and its saboteur
   `_FailingRows`, handed to the store; nothing of the store is patched. None, by design.
8. `:519`'s journal file is written at `StoreLayout(data_dir).journal_path(run_id)`; `unlit` has no
   `paths.data_dir()`. None, by design.
9. "Creates no run directory" (`:1917`, `:5352`) is every path under `tmp_path` unchanged (`_files`, which leaves out
   SQLite's `-wal` and `-shm`). None, by design.
10. `:2245`'s workers recorded whole subtasks; `S::test_eight_threads_recording_agree_with_the_rebuilt_tree` records
    five attempts per thread, each thread on a phase of its own. A rebuild returns the replayed tree, whose attempts are
    in journal order, while `load_run` lists them by `n`: the two differ when attempts of one phase are recorded out of
    `n` order, in `am` and here. Milestone 2, the maintainer's call.
11. In `am`, `Store.read` ran multi-statement reads on an autocommit connection, so `load_run` could return a tree that
    matched no committed state while the writer committed. `DbRunStore.read` now runs its query inside one
    `read_snapshot`, so `load_run`, `latest_open_checkpoint` and every reader built on it see one state. Closed by
    `S::test_one_read_sees_one_committed_state_whatever_the_writer_commits_meanwhile`; see
    [engine-deviations.md](../engine-deviations.md).

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `Store` and its methods | as in [test_writer.md](test_writer.md#where-each-name-went) |
| `_writer_serves` | a following `submit` that returns |
| `_SpyingConnection` | `S::test_close_stops_the_writer_and_closes_both_connections`'s closed-connection check |
| `_run`, `_story`, `_subtask`, `_dispatch` | `_run`, `_STORY`, `_subtask`, `_attempt` in `S` |
| `_at`, `_save_checkpoint`, `_save_floored`, `FLOOR`, `_checkpoint_in_run`, `_run_with_status`, `CANCEL_SPELLINGS`, `_enqueue`, `_comment_row` | `_at`, `_save` (with `floor`), `FLOOR`, `_save_in` (with `status`; a status `Run` would rewrite is set by an observer `UPDATE`), the spelling rows of `S::test_latest_open_checkpoint_and_canceled_runs`, `_enqueue`, `_comment` in `S` |
| `stores`, `_alive`, `_dead` | `_store` and `_take`'s `live` in `S` |
| `_plant_lease`, `_taker`, `_TAKER` | the `plant` and race modes of `_TAKER` in `tests/soak/runstore/test_lease_race.py` |
| `_record_full_run`, `_record_one_subtask`, `_plant_raw_payload`, `_raw_sql` | `_record_tree`, `_record_attempts`, `_plant_raw`, `_observe` in `S` |
| `_all_rows` | `_tables` in `S` |

## Tests

`S` is `tests/modules/runstore/adapters/test_db_run_store.py`; `D` is `tests/modules/runstore/adapters/test_runs_database.py`;
`T` is `tests/modules/runstore/adapters/test_db_leases.py`; `E` is `tests/modules/runstore/domain/test_errors.py`; `H` is
`tests/modules/runstore/domain/test_lease_row.py`; `F` is `tests/modules/runstore/domain/test_checkpoint_row.py`; `RP` is
`tests/modules/runstore/adapters/test_run_replay.py`; `RS` is `tests/modules/runstore/domain/test_run_summary.py`; `Q` is
`tests/modules/runstore/adapters/test_run_queries.py`; `R` is `tests/modules/runstore/adapters/test_db_run_rows.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_a_resumed_store_continues_the_journal_sequence:103` | reshaped | `S::test_a_reopened_store_numbers_from_the_events_table_and_leaves_a_journal_file_alone` | row `no-file`; `record_story` for the second `record_run`; an observer read for `eventlines.run_lines` |
| `test_record_run_writes_the_journal_line_and_the_row:142` | reshaped | `S::test_record_run_and_the_other_records_write_their_rows` | the `runs` row read through an observer client, for `Store.connection` |
| `test_record_story_subtask_phase_and_attempt_write_their_rows:163` | reshaped | `S::test_record_run_and_the_other_records_write_their_rows` | the rows read through an observer client, for `Store.connection` |
| `test_a_failed_sqlite_write_leaves_neither_line_nor_event:244` | reshaped | `S::test_a_failed_row_write_leaves_no_event_and_spends_no_run_seq` | a `RAISE(ABORT)` trigger for the replaced `_write_story_row`; observer reads for the reopened store |
| `test_recording_a_node_again_updates_it_without_duplicating_or_reordering:264` | reshaped | `S::test_a_node_recorded_again_is_updated_in_place_in_its_first_position` | an observer read for `Store.connection` |
| `test_run_status_transitions_replace_the_single_run_row:292` | reshaped | `S::test_run_status_transitions_replace_the_single_run_row` | observer reads for `Store.connection` and `eventlines.run_lines` |
| `test_recording_a_run_writes_nothing_into_the_repo_directory:306` | reshaped | `S::test_every_record_returns_the_committed_line_and_writes_nothing_outside_the_database` | the repo folder is read empty after the five records |
| `test_load_run_rebuilds_the_tree_in_recorded_order:389` | reshaped | `S::test_load_run_returns_the_tree_the_records_wrote` | the tree recorded node by node (`_record_tree`) |
| `test_load_run_returns_none_for_an_unknown_run:421` | reshaped | `S::test_load_run_of_a_run_with_no_row_is_none_and_writes_nothing` |  |
| `test_a_projection_lost_mid_run_is_rebuilt_from_its_events_without_its_journal_file:497` | reshaped | `S::test_a_wiped_projection_is_rebuilt_from_the_events_alone` | the five tree tables wiped by an observer |
| `test_a_journal_file_line_that_no_event_holds_is_not_rebuilt:519` | reshaped | `S::test_a_journal_file_line_no_event_holds_is_not_rebuilt` | the file at `StoreLayout(data_dir).journal_path` (Finding 8) |
| `test_rebuilding_a_run_with_no_events_raises_and_writes_nothing:537` | reshaped | `S::test_a_run_with_no_node_event_cannot_be_rebuilt_or_replayed` | row `rebuild-no-events`; a plain `JournalError` |
| `test_rebuilding_another_run_reads_that_runs_events:555` | reshaped | `S::test_rebuilding_another_run_rewrites_only_that_run` |  |
| `test_rebuilding_twice_changes_nothing_and_duplicates_nothing:581` | moved | `S::test_rebuilding_twice_changes_nothing_and_duplicates_nothing` |  |
| `test_an_in_flight_attempt_survives_the_rebuild_as_started:601` | reshaped | `S::test_a_wiped_projection_is_rebuilt_from_the_events_alone` | the `started` attempt in the tree and its row |
| `test_rebuild_picks_up_an_event_whose_row_never_landed:630` | reshaped | `S::test_rebuild_writes_a_row_an_event_holds_and_the_projection_lacks` | the event planted through an observer `DbEvents.insert` |
| `test_an_event_with_an_unknown_payload_key_raises_out_of_rebuild:652` | reshaped | `S::test_a_journal_the_records_refuse_raises_out_of_rebuild_and_writes_nothing` | row `unknown-payload-key`; `ValueError` |
| `test_an_attempt_line_carrying_the_retired_usage_keys_still_replays:705` | reshaped | `S::test_retired_usage_keys_are_shed_only_from_attempt_lines` |  |
| `test_an_attempt_line_with_any_other_unknown_key_still_raises_naming_only_it:735` | reshaped | `S::test_a_journal_the_records_refuse_raises_out_of_rebuild_and_writes_nothing` | row `other-unknown-attempt-key` |
| `test_only_attempt_lines_shed_the_retired_usage_keys:754` | reshaped | `S::test_retired_usage_keys_are_shed_only_from_attempt_lines` | the story half |
| `test_a_line_with_an_invalid_status_raises_out_of_rebuild:788` | reshaped | `S::test_a_journal_the_records_refuse_raises_out_of_rebuild_and_writes_nothing` | row `invalid-status` |
| `test_events_whose_head_is_missing_raise_a_journal_error:813` | reshaped | `S::test_a_journal_the_records_refuse_raises_out_of_rebuild_and_writes_nothing` | row `missing-head` |
| `test_an_event_naming_an_unknown_parent_raises_a_journal_error:829` | reshaped | `S::test_a_journal_the_records_refuse_raises_out_of_rebuild_and_writes_nothing` | row `unknown-parent` |
| `test_rebuilding_one_run_leaves_another_runs_rows_alone:847` | reshaped | `S::test_rebuilding_another_run_rewrites_only_that_run` | `load_run(RUN_A)` unchanged |
| `test_a_status_transition_on_a_parent_keeps_the_children_recorded_before_it:874` | reshaped | `S::test_a_wiped_projection_is_rebuilt_from_the_events_alone` | the children recorded before the parent's transition |
| `test_rebuild_folds_events_in_run_seq_order_not_insert_order:916` | moved | `S::test_rebuild_folds_events_in_run_seq_order_not_insert_order` |  |
| `test_recording_a_run_whose_id_is_not_the_stores_run_id_is_refused:932` | reshaped | `S::test_record_run_refuses_a_run_of_another_id_and_the_writer_serves_on` | the exact text; no event and no `runs` row |
| `test_events_whose_run_upsert_names_another_run_raise:949` | reshaped | `S::test_a_journal_the_records_refuse_raises_out_of_rebuild_and_writes_nothing` | row `run-upsert-of-another-run` |
| `test_list_runs_returns_this_projects_runs_newest_first:998` | reshaped | `Q::test_limit_returns_the_newest_rows`, `Q::test_list_runs_lists_only_the_given_projects_runs` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_list_runs_on_a_project_with_no_runs_is_empty:1020` | reshaped | `Q::test_list_runs_lists_only_the_given_projects_runs` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote`; a project with no runs lists none |
| `test_list_runs_puts_a_run_with_no_start_time_last:1028` | reshaped | `Q::test_a_dated_cursor_keeps_every_null_started_run` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_list_runs_breaks_a_started_at_tie_with_the_run_id:1043` | reshaped | `Q::test_paging_by_run_id_never_skips_or_repeats_a_run` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote`; a started-at tie breaks on the run id |
| `test_list_runs_gives_a_milestone_run_its_milestone_id_and_no_card_id:1085` | reshaped | `Q::test_a_summarys_card_is_the_task_runs_first_subtask`, `Q::test_a_summary_carries_the_runs_row_as_stored` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_list_runs_gives_a_card_run_its_card_id_and_no_milestone_id:1094` | reshaped | `Q::test_a_summarys_card_is_the_task_runs_first_subtask`, `Q::test_a_summary_carries_the_runs_row_as_stored` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_list_runs_gives_a_task_run_with_no_subtask_row_no_card_id:1104` | reshaped | `Q::test_a_summarys_card_is_the_task_runs_first_subtask`, `Q::test_a_summary_carries_the_runs_row_as_stored` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_list_runs_never_gives_a_milestone_run_a_card_id_even_with_subtask_rows:1115` | reshaped | `Q::test_a_summarys_card_is_the_task_runs_first_subtask`, `Q::test_a_summary_carries_the_runs_row_as_stored` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_list_runs_gives_each_task_run_its_own_card_id:1130` | reshaped | `Q::test_a_summarys_card_is_the_task_runs_first_subtask`, `Q::test_a_summary_carries_the_runs_row_as_stored` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_list_runs_picks_the_first_subtask_when_a_task_run_has_several:1154` | reshaped | `Q::test_a_summarys_card_is_the_task_runs_first_subtask`, `Q::test_a_summary_carries_the_runs_row_as_stored` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_list_runs_breaks_a_subtask_position_tie_with_the_lowest_card_id:1166` | reshaped | `Q::test_a_summarys_card_is_the_task_runs_first_subtask`, `Q::test_a_summary_carries_the_runs_row_as_stored` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_run_summary_fields_are_the_old_seven_plus_milestone_id_card_id_story_id_lease_and_progress:1188` | reshaped | `RS::test_a_summary_needs_only_its_identity`, `RS::test_every_summary_model_refuses_an_unknown_key` | the models are validated by hand, not through `list_runs` |
| `test_a_listed_run_dumps_exactly_the_summary_keys:1198` | reshaped | `RS::test_a_summary_needs_only_its_identity`, `RS::test_every_summary_model_refuses_an_unknown_key` | the models are validated by hand, not through `list_runs` |
| `test_run_lease_has_exactly_the_five_keys_and_forbids_others:1235` | reshaped | `RS::test_each_nested_summary_model_has_exactly_its_fields`, `RS::test_every_summary_model_refuses_an_unknown_key` | the models are validated by hand, not through `list_runs` |
| `test_run_summary_lease_defaults_to_none:1240` | reshaped | `RS::test_a_summary_needs_only_its_identity` | the models are validated by hand, not through `list_runs` |
| `test_run_summary_accepts_a_lease_object_and_dumps_it_as_a_plain_dict:1247` | reshaped | `RS::test_a_summary_dumps_its_lease_and_progress_as_plain_dicts_and_takes_nulls`, `RS::test_a_summary_reads_its_lease_and_project_as_their_models` | the models are validated by hand, not through `list_runs` |
| `test_run_summary_accepts_null_pid_host_and_heartbeat_in_a_lease:1254` | reshaped | `RS::test_a_summary_dumps_its_lease_and_progress_as_plain_dicts_and_takes_nulls`, `RS::test_a_summary_reads_its_lease_and_project_as_their_models` | the models are validated by hand, not through `list_runs` |
| `test_run_summary_rejects_an_unknown_key_inside_the_lease:1268` | reshaped | `RS::test_a_summary_names_the_lease_key_it_refuses` | an unknown lease key and a missing one, each by its `loc` and `type` |
| `test_run_summary_rejects_a_lease_missing_a_key:1283` | reshaped | `RS::test_a_summary_names_the_lease_key_it_refuses` | an unknown lease key and a missing one, each by its `loc` and `type` |
| `test_run_progress_models_have_exactly_their_keys_and_forbid_others:1311` | reshaped | `RS::test_each_nested_summary_model_has_exactly_its_fields`, `RS::test_every_summary_model_refuses_an_unknown_key` | the models are validated by hand, not through `list_runs` |
| `test_run_summary_progress_defaults_to_none:1319` | reshaped | `RS::test_a_summary_needs_only_its_identity` | the models are validated by hand, not through `list_runs` |
| `test_run_summary_accepts_a_progress_object_and_dumps_it_as_a_plain_dict:1328` | reshaped | `RS::test_a_summary_dumps_its_lease_and_progress_as_plain_dicts_and_takes_nulls`, `RS::test_a_summary_reads_its_lease_and_project_as_their_models` | the models are validated by hand, not through `list_runs` |
| `test_run_summary_accepts_a_null_current_and_a_null_attempt:1336` | reshaped | `RS::test_a_summary_dumps_its_lease_and_progress_as_plain_dicts_and_takes_nulls`, `RS::test_a_summary_reads_its_lease_and_project_as_their_models` | the models are validated by hand, not through `list_runs` |
| `test_run_summary_rejects_an_unknown_key_anywhere_in_progress:1372` | reshaped | `RS::test_every_summary_model_refuses_an_unknown_key` | the models are validated by hand, not through `list_runs` |
| `test_run_summary_rejects_a_progress_missing_current:1381` | reshaped | `RS::test_progress_current_is_required` | the models are validated by hand, not through `list_runs` |
| `test_list_runs_leaves_the_lease_to_the_caller_even_with_a_lease_row:1395` | reshaped | `Q::test_a_summary_carries_the_runs_row_as_stored` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_store_does_not_import_control:1406` | left |  | a source scan: `xarch check --strict` holds it |
| `test_list_runs_gives_a_run_with_no_tree_rows_zero_progress_and_no_current:1502` | reshaped | `Q::test_progress_counts_done_of_total_at_each_level` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_list_runs_counts_stories_and_subtasks_done_against_total:1514` | reshaped | `Q::test_progress_counts_done_of_total_at_each_level` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_list_runs_counts_a_task_run_as_one_story_and_one_subtask:1535` | reshaped | `Q::test_progress_counts_done_of_total_at_each_level` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_list_runs_counts_the_integrate_story_and_its_resolver_subtasks:1554` | reshaped | `Q::test_progress_counts_done_of_total_at_each_level` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_list_runs_keeps_each_runs_progress_to_its_own_rows:1580` | reshaped | `Q::test_progress_counts_done_of_total_at_each_level` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_an_empty_history_still_lists_no_runs_with_progress:1625` | reshaped | `Q::test_list_runs_lists_only_the_given_projects_runs` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote`; a project with no runs lists none |
| `test_list_runs_current_is_the_started_phase_with_its_latest_attempt:1630` | reshaped | `Q::test_progress_current_is_the_started_phase_that_started_last`, `Q::test_progress_current_attempt_is_the_highest_n_or_none` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_list_runs_current_attempt_is_null_before_any_attempt_row:1670` | reshaped | `Q::test_progress_current_is_the_started_phase_that_started_last`, `Q::test_progress_current_attempt_is_the_highest_n_or_none` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_list_runs_current_is_null_when_no_phase_is_started:1688` | reshaped | `Q::test_progress_current_is_the_started_phase_that_started_last`, `Q::test_progress_current_attempt_is_the_highest_n_or_none` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_list_runs_current_picks_the_latest_started_phase_among_parallel_ones:1711` | reshaped | `Q::test_progress_current_is_the_started_phase_that_started_last`, `Q::test_progress_current_attempt_is_the_highest_n_or_none` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_list_runs_current_breaks_a_started_at_tie_by_story_then_card_then_position:1733` | reshaped | `Q::test_progress_current_is_the_started_phase_that_started_last`, `Q::test_progress_current_attempt_is_the_highest_n_or_none` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_list_runs_current_takes_a_started_phase_with_no_start_time_only_when_alone:1778` | reshaped | `Q::test_progress_current_is_the_started_phase_that_started_last`, `Q::test_progress_current_attempt_is_the_highest_n_or_none` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_list_runs_current_comes_from_rows_not_from_the_run_status:1807` | reshaped | `Q::test_progress_current_is_the_started_phase_that_started_last`, `Q::test_progress_current_attempt_is_the_highest_n_or_none` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_list_runs_progress_reads_without_writing:1835` | reshaped | `Q::test_no_query_writes_or_leaves_a_transaction_open` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_latest_run_id_is_the_newest_recorded_run:1866` | reshaped | `Q::test_latest_run_id_is_the_first_row_list_runs_lists` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_latest_run_id_is_none_for_a_project_with_no_runs:1879` | reshaped | `Q::test_latest_run_id_is_the_first_row_list_runs_lists` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_load_run_reads_the_tree_from_a_bare_connection:1887` | reshaped | `S::test_load_run_returns_the_tree_the_records_wrote` | on the store's read connection |
| `test_load_run_of_an_unknown_id_is_none_and_creates_no_run_directory:1917` | reshaped | `S::test_load_run_of_a_run_with_no_row_is_none_and_writes_nothing` | `_files` unchanged for "no run directory" (Finding 9) |
| `test_run_config_reads_the_recorded_config_and_none_for_an_absent_run:1927` | reshaped | `Q::test_run_config_is_the_validated_config_or_none`, `S::test_a_recorded_value_round_trips_through_load_run_and_a_rebuild` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote`; the event half is the round-trip test |
| `test_every_record_inserts_its_event_and_writes_its_row_on_the_writer_thread:1992` | reshaped | `S::test_a_record_stamps_its_event_with_the_clock_read_on_the_writer_thread` | the injected clock records the thread that read it, for the monkeypatched `store_events.insert` and row writers; the row half is `S::test_a_failed_row_write_leaves_no_event_and_spends_no_run_seq`'s atomicity |
| `test_rebuild_runs_on_the_writer_thread_and_load_run_on_the_caller:2047` | reshaped | `S::test_every_job_runs_on_the_one_writer_thread`, `S::test_a_read_does_not_use_the_writer`, `S::test_rebuild_runs_on_the_writer_thread_and_load_run_on_the_caller` | `_Noting` collaborators for the spies (Finding 7) |
| `test_close_closes_the_connection_after_the_writer_has_stopped:2105` | reshaped | `S::test_close_stops_the_writer_and_closes_both_connections` | the writing connection, taken from a job, reports closed once the writer thread has ended; the spy on `Store._conn.close` is not carried |
| `test_a_failed_row_write_leaves_no_line_and_the_writer_serves_on:2118` | reshaped | `S::test_a_failed_row_write_leaves_no_event_and_spends_no_run_seq` | a `RAISE(ABORT)` trigger for the replaced row writer; the next record is the writer serving on |
| `test_a_record_on_a_closed_store_raises_and_appends_nothing:2142` | reshaped | `S::test_a_record_on_a_closed_store_raises_and_appends_nothing` | an observer read for `eventlines.run_lines`, a `runs` count for `load_run` |
| `test_a_refused_record_run_leaves_the_writer_serving:2154` | reshaped | `S::test_record_run_refuses_a_run_of_another_id_and_the_writer_serves_on` | the next record is the writer serving on |
| `test_a_failed_rebuild_leaves_the_writer_serving:2165` | reshaped | `S::test_a_failing_job_fails_only_its_own_caller`, `S::test_a_journal_the_records_refuse_raises_out_of_rebuild_and_writes_nothing` | row `payload-not-json`; `_serves` |
| `test_recording_on_a_store_closed_by_another_thread_raises_and_starts_no_writer:2180` | reshaped | `S::test_a_write_from_another_thread_after_close_starts_no_writer` | `submit` for `record_run` |
| `test_eight_threads_recording_through_one_store_agree_with_the_rebuilt_journal:2245` | reshaped | `S::test_concurrent_submits_all_land`, `S::test_eight_threads_recording_agree_with_the_rebuilt_tree` | attempts per thread on a phase of its own (Finding 10) |
| `test_a_stopped_run_loads_back_as_stopped_from_the_rows:2370` | reshaped | `S::test_a_recorded_value_round_trips_through_load_run_and_a_rebuild` | row `stopped-run` |
| `test_a_stopped_run_survives_a_rebuild_from_the_journal:2382` | reshaped | `S::test_a_recorded_value_round_trips_through_load_run_and_a_rebuild` | row `stopped-run` |
| `test_a_fresh_phases_table_carries_detail_as_its_last_column:2479` | reshaped | `D::test_each_table_has_ams_columns_in_order` | row `phases ends in detail` |
| `test_a_failed_phase_detail_round_trips_through_load_run:2491` | reshaped | `S::test_a_recorded_value_round_trips_through_load_run_and_a_rebuild` | row `failed-phase-detail` |
| `test_a_failed_phase_detail_survives_a_rebuild_from_the_journal:2504` | reshaped | `S::test_a_recorded_value_round_trips_through_load_run_and_a_rebuild` | row `failed-phase-detail` |
| `test_re_recording_a_phase_overwrites_its_detail:2523` | reshaped | `S::test_recording_a_node_again_overwrites_it_in_load_run` | row `phase-detail` |
| `test_a_phases_table_from_before_detail_gains_the_column_and_rebuild_fills_it:2584` | left |  | migrates an existing `am` database; migration is not brought over (design l. 100-101) |
| `test_a_fresh_attempts_table_has_no_usage_columns:2672` | reshaped | `D::test_each_table_has_ams_columns_in_order` | row `attempts has am's columns in order and no token or cost columns` |
| `test_an_attempts_table_that_still_has_the_usage_columns_keeps_working:2708` | left |  | migrates an existing `am` database; migration is not brought over (design l. 100-101) |
| `test_a_fresh_runs_table_carries_milestone_id_as_its_last_column:2781` | reshaped | `D::test_each_table_has_ams_columns_in_order` | row `runs ends in milestone_id` |
| `test_a_runs_milestone_id_round_trips_through_load_run_and_is_overwritten:2791` | reshaped | `S::test_a_recorded_value_round_trips_through_load_run_and_a_rebuild`, `S::test_recording_a_node_again_overwrites_it_in_load_run` | rows `milestone-id` |
| `test_a_runs_table_from_before_milestone_id_gains_the_column_and_keeps_its_row:2833` | left |  | migrates an existing `am` database; migration is not brought over (design l. 100-101) |
| `test_an_old_runs_row_lists_with_no_milestone_id_no_card_id_and_no_story_id:2886` | left |  | migrates an existing `am` database; migration is not brought over (design l. 100-101) |
| `test_an_old_task_run_lists_its_card_id_after_the_milestone_id_migration:2899` | left |  | migrates an existing `am` database; migration is not brought over (design l. 100-101) |
| `test_an_old_runs_row_lists_with_zero_progress:2916` | left |  | migrates an existing `am` database; migration is not brought over (design l. 100-101) |
| `test_a_runs_milestone_id_survives_a_rebuild_from_the_journal:2925` | reshaped | `S::test_a_recorded_value_round_trips_through_load_run_and_a_rebuild` | row `milestone-id` |
| `test_a_runs_config_story_id_round_trips_through_the_row_and_the_journal:2954` | reshaped | `S::test_a_recorded_value_round_trips_through_load_run_and_a_rebuild` | row `config-story-id` |
| `test_a_runs_row_whose_config_has_no_story_id_loads_with_none:2979` | reshaped | `S::test_a_row_or_event_from_before_a_field_reads_its_default` | row `row-without-story-id` |
| `test_list_runs_gives_a_story_run_its_story_id_and_its_parent_milestone_id:2997` | reshaped | `Q::test_a_summarys_story_is_its_configs_story_id` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_list_runs_gives_a_milestone_run_and_a_task_run_a_null_story_id:3020` | reshaped | `Q::test_a_summarys_story_is_its_configs_story_id` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_list_runs_gives_a_row_whose_config_has_no_story_id_a_null_story_id:3040` | reshaped | `Q::test_a_summarys_story_is_its_configs_story_id` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_list_runs_refuses_a_config_it_cannot_read_a_story_id_from:3067` | reshaped | `Q::test_a_summarys_story_is_its_configs_story_id` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_a_runs_config_story_id_survives_a_rebuild_from_the_journal:3081` | reshaped | `S::test_a_recorded_value_round_trips_through_load_run_and_a_rebuild` | row `config-story-id` |
| `test_a_run_upsert_event_without_story_id_rebuilds_to_none:3101` | reshaped | `S::test_a_row_or_event_from_before_a_field_reads_its_default` | row `event-without-story-id` |
| `test_a_runs_config_verify_and_opt_out_round_trip_through_the_row_and_the_journal:3128` | reshaped | `S::test_a_recorded_value_round_trips_through_load_run_and_a_rebuild` | row `config-verify-and-opt-out` |
| `test_a_runs_row_whose_config_has_no_verify_loads_with_the_defaults:3152` | reshaped | `S::test_a_row_or_event_from_before_a_field_reads_its_default` | row `row-without-verify` |
| `test_a_run_upsert_line_without_verify_or_opt_out_rebuilds_to_the_defaults:3169` | reshaped | `S::test_a_row_or_event_from_before_a_field_reads_its_default` | row `event-without-verify-or-opt-out` |
| `test_a_runs_config_verify_survives_a_rebuild_from_the_events:3204` | reshaped | `S::test_a_recorded_value_round_trips_through_load_run_and_a_rebuild` | row `config-verify-and-opt-out` |
| `test_a_story_runs_journal_names_its_story_and_milestone_at_the_head:3241` | reshaped | `S::test_a_runs_head_event_names_its_story_and_milestone_once` |  |
| `test_a_milestone_runs_journal_names_its_milestone_once_at_the_head:3267` | reshaped | `S::test_a_runs_head_event_names_its_story_and_milestone_once` |  |
| `test_a_run_upsert_line_from_before_milestone_id_rebuilds_to_none:3343` | reshaped | `S::test_a_row_or_event_from_before_a_field_reads_its_default` | row `event-without-milestone-id` |
| `test_open_db_creates_the_checkpoints_table:3396` | reshaped | `D::test_each_table_has_ams_columns_in_order` | row `checkpoints` |
| `test_save_checkpoint_numbers_each_cards_rows_from_zero:3418` | reshaped | `S::test_save_checkpoint_numbers_each_cards_rows_from_zero` | the rows read through an observer client, for `st.connection` |
| `test_latest_checkpoint_is_the_highest_seq_of_this_stores_run:3440` | moved | `S::test_latest_checkpoint_is_the_highest_seq_of_this_stores_run` | |
| `test_latest_turn_checkpoint_is_the_newest_turn_row_of_this_stores_run:3467` | moved | `S::test_latest_turn_checkpoint_is_the_newest_turn_row_of_this_stores_run` | |
| `test_a_checkpoint_with_an_unknown_reason_is_refused_and_writes_nothing:3494` | reshaped | `S::test_a_refused_checkpoint_writes_nothing_and_spends_no_seq` | row `unknown-reason`; observer counts for `st.connection`; a following `submit` for `_writer_serves` |
| `test_a_checkpoint_whose_agent_is_not_json_is_refused_and_writes_nothing:3509` | reshaped | `S::test_a_refused_checkpoint_writes_nothing_and_spends_no_seq` | row `agent-not-json`; observer counts for `st.connection`; a following `submit` for `_writer_serves` |
| `test_a_checkpoints_agent_round_trips_byte_equal:3523` | reshaped | `S::test_a_checkpoints_agent_round_trips_byte_equal` | the stored text read through an observer client |
| `test_checkpoints_stay_out_of_the_journal_and_survive_a_rebuild:3555` | reshaped | `S::test_a_rebuild_leaves_the_row_only_tables_and_the_events_alone` |  |
| `test_latest_open_checkpoint_finds_an_older_runs_parked_row:3584` | reshaped | `S::test_latest_open_checkpoint_across_runs` | rows `an-older-runs-parked-row`, `a-workflow-that-never-ran`, `an-unsaved-card`; asked from a store of a third run, whose own `latest_checkpoint` is `None` in every row |
| `test_latest_open_checkpoint_is_none_when_the_newest_row_is_done:3613` | reshaped | `S::test_latest_open_checkpoint_across_runs` | row `the-newest-row-is-done` |
| `test_latest_open_checkpoint_is_none_when_a_done_row_of_another_workflow_is_newest:3629` | reshaped | `S::test_latest_open_checkpoint_across_runs` | row `a-done-row-of-another-workflow-is-newest` |
| `test_latest_open_checkpoint_returns_a_later_runs_row_after_an_earlier_done:3645` | reshaped | `S::test_latest_open_checkpoint_across_runs` | row `a-later-run-after-an-earlier-done` |
| `test_latest_open_checkpoint_returns_an_escalated_row:3665` | reshaped | `S::test_latest_open_checkpoint_across_runs` | row `an-escalated-row` |
| `test_latest_open_checkpoint_breaks_a_saved_at_tie_with_seq:3675` | reshaped | `S::test_latest_open_checkpoint_across_runs` | rows `a-saved-at-tie-broken-by-seq`, `a-saved-at-tie-ending-done` |
| `test_latest_open_checkpoint_skips_a_done_row_of_its_workflow_when_another_is_newest:3690` | reshaped | `S::test_latest_open_checkpoint_across_runs` | row `skips-a-done-row-of-its-workflow-when-another-is-newest` |
| `test_checkpoint_cards_lists_this_runs_distinct_pairs_in_order:3706` | reshaped | `S::test_checkpoint_cards_lists_the_named_runs_distinct_pairs_in_order` | the counts read through an observer client |
| `test_the_control_tables_appear_on_an_existing_database:3745` | left |  | migrates an existing `am` database; migration is not brought over (design l. 100-101) |
| `test_a_lease_is_touched_only_through_its_own_token:3801` | reshaped | `S::test_a_lease_is_touched_only_through_its_own_token` | rows read through an observer client; `st.connection.in_transaction` has no counterpart (the writing connection never leaves its thread) |
| `test_set_lease_holder_moves_pid_and_host_only_for_its_own_token:3845` | reshaped | `S::test_set_lease_holder_moves_pid_and_host_only_for_its_own_token` | the row read through an observer client |
| `test_adopt_lease_binds_the_held_token_and_numbers_after_the_last_line:3864` | reshaped | `S::test_adopt_lease_binds_the_held_token_and_numbers_after_the_last_line` | |
| `test_adopt_lease_refuses_a_token_that_does_not_hold_the_run:3890` | reshaped | `S::test_adopt_lease_refuses_a_token_that_does_not_hold_the_run` | |
| `test_reacquiring_a_lease_replaces_the_old_token_and_other_runs_are_untouched:3909` | reshaped | `S::test_reacquiring_a_lease_replaces_the_old_token_and_other_runs_are_untouched` | the count read through an observer client |
| `test_a_request_from_another_connection_is_pending_for_its_lease_only:3944` | reshaped | `S::test_a_request_from_another_connection_is_pending_for_its_lease_only` | requests planted through an observer `DbLeases.add_control` |
| `test_control_seqs_are_numbered_and_handled_per_run:3984` | reshaped | `S::test_control_requests_are_handled_per_run` | requests planted through an observer `DbLeases.add_control` |
| `test_immediate_rolls_back_on_error:4010` | reshaped | `D::test_immediate_rolls_back_and_reraises_on_error` | a row is inserted and an error raised inside `immediate`; the freed seq is `T::test_a_rolled_back_control_request_frees_its_seq` |
| `test_an_unknown_command_is_refused_by_the_check:4033` | moved | `T::test_add_control_refuses_an_unknown_command` | `DbLeases.add_control`; the check refuses `explode`, not `resume` |
| `test_immediate_commits_an_implicit_transaction_first:4049` | moved | `D::test_immediate_commits_an_open_implicit_transaction_first` | the rows are `projects` rows, not `runs` and `run_controls` |
| `test_a_cancelled_runs_checkpoints_are_never_open:4101` | reshaped | `S::test_latest_open_checkpoint_and_canceled_runs` | rows `a-canceled-runs-row-closes-the-card`, `an-unrelated-card-is-found`; `cancelled` set by an observer `UPDATE`, which `Run` would rewrite to `canceled` |
| `test_latest_open_checkpoint_skips_a_cancelled_runs_row_when_it_is_not_newest:4121` | reshaped | `S::test_latest_open_checkpoint_and_canceled_runs` | row `a-canceled-runs-row-is-skipped-when-not-newest` |
| `test_latest_open_checkpoint_closes_card_of_run_in_either_spelling:4147` | reshaped | `S::test_latest_open_checkpoint_and_canceled_runs` | rows `closes-in-either-spelling-*`, `filters-in-either-spelling-*`, `an-unrelated-card-is-found`, `a-run-with-no-runs-row-is-not-canceled` |
| `test_latest_open_checkpoint_with_both_spellings_present:4183` | reshaped | `S::test_latest_open_checkpoint_and_canceled_runs` | rows `both-spellings-present-closes`, `both-spellings-present-filters` |
| `test_latest_open_checkpoint_ignores_a_near_miss_cancel_status:4212` | reshaped | `S::test_latest_open_checkpoint_and_canceled_runs` | rows `a-near-miss-status-is-not-canceled-*`; an observer `UPDATE` for `store_db.open_db` |
| `test_latest_open_checkpoint_returns_rows_of_runs_in_any_other_status:4234` | reshaped | `S::test_latest_open_checkpoint_and_canceled_runs` | rows `any-other-status-is-open-*` |
| `test_a_cancelled_run_round_trips_through_the_journal_and_the_listing:4247` | reshaped | `Q::test_all_projects_lists_a_legacy_cancelled_run_as_canceled`, `S::test_a_recorded_value_round_trips_through_load_run_and_a_rebuild` row `legacy-cancelled` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote`; the event half is the round-trip test |
| `test_run_status_normalises_legacy_cancelled:4288` | reshaped | `Q::test_run_status_is_the_stored_status_with_the_legacy_spelling_read` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote` |
| `test_replay_old_events_with_legacy_cancelled:4309` | reshaped | `S::test_rebuild_over_a_legacy_journal_writes_canceled_and_still_agrees` |  |
| `test_rebuild_from_events_with_either_spelling:4326` | reshaped | `S::test_a_recorded_value_round_trips_through_load_run_and_a_rebuild` | row `legacy-cancelled` |
| `test_the_claims_table_appears_on_an_existing_database:4397` | left |  | migrates an existing `am` database; migration is not brought over (design l. 100-101) |
| `test_lease_errors_name_their_holder_and_a_lost_lease_is_not_an_exception:4429` | reshaped | `E::test_the_lease_held_error_names_the_run_and_its_holder`, `E::test_the_claim_held_error_names_the_key_the_run_and_its_holder`, `E::test_the_lease_lost_error_is_no_exception`, `H::test_the_rows_are_frozen` | the errors and the frozen `LeaseTake` |
| `test_claim_conflicts_is_read_only_and_ignores_the_runs_own:4460` | reshaped | `T::test_claim_conflicts_only_looks_within_its_project`, `T::test_claim_conflicts_skip_a_claim_whose_token_left_its_runs_lease_without_asking_is_live`, `T::test_claim_conflicts_skip_a_dead_lease` | the run's own claims are ignored (`run_id`), a moved token is skipped without asking `is_live`, a dead lease is skipped, nothing is written |
| `test_held_claims_lists_one_tokens_keys_in_key_order:4495` | reshaped | `T::test_held_claims_are_this_runs_claims_under_this_token_by_key`, `H::test_the_rows_are_frozen` | `ClaimRow` is frozen |
| `test_take_lease_refuses_a_live_foreign_lease:4532` | reshaped | `S::test_take_lease_refuses_a_live_foreign_lease` | `_alive` and `_dead` are `_take`'s `live` |
| `test_take_lease_takes_over_a_dead_lease:4549` | reshaped | `S::test_take_lease_takes_over_a_dead_lease` | |
| `test_claims_are_all_or_nothing:4575` | reshaped | `S::test_claims_are_all_or_nothing` | claims read through an observer client |
| `test_a_claim_under_a_dead_lease_is_overwritten:4599` | reshaped | `S::test_a_claim_under_a_dead_lease_is_overwritten` | |
| `test_a_resume_rewrites_its_own_runs_claims:4617` | reshaped | `S::test_a_resume_rewrites_its_own_runs_claims` | |
| `test_release_claims_deletes_only_its_own_tokens_rows:4635` | reshaped | `S::test_release_claims_deletes_only_its_own_tokens_rows` | the stale claim planted through an observer client |
| `test_the_new_owner_continues_the_sequence:4656` | reshaped | `S::test_the_new_owner_continues_the_sequence`, `S::test_a_fenced_job_lands_while_its_token_holds_the_lease` | lines read through an observer client |
| `test_two_processes_taking_one_dead_lease_leave_exactly_one_owner:4716` | reshaped | `tests/soak/runstore/test_lease_race.py::test_two_processes_taking_one_dead_lease_leave_exactly_one_owner` | soak tier, as `am`'s `soak` mark; 20 attempts as rows; the dead `t0` planted by a child (`plant` mode) |
| `test_the_lease_race_parametrization_runs_all_twenty_attempts_in_soak:4754` | left |  | the soak-mark check: this repository's tiers hold it |
| `test_a_taken_over_store_writes_nothing:4765` | reshaped | `S::test_a_fenced_job_of_a_store_that_lost_its_lease_raises_and_writes_nothing`, `S::test_a_store_that_lost_its_lease_rebuilds_nothing` | the other writes were proved by cards 03.2.4.2/03.2.4.3, the rebuild by `S::test_a_store_that_lost_its_lease_rebuilds_nothing` |
| `test_an_unbound_store_writes_as_before:4815` | reshaped | `S::test_an_unfenced_job_or_an_unbound_store_writes_whatever_the_lease`, `S::test_a_rebuild_lands_inside_or_without_a_fence` | row `unbound-beside-a-live-lease` |
| `test_a_bound_store_commits_each_write_inside_its_fence:4843` | reshaped | `S::test_a_fenced_job_lands_while_its_token_holds_the_lease`, `S::test_a_rebuild_lands_inside_or_without_a_fence` | row `bound-holding-the-lease` |
| `test_a_bound_rebuild_that_fails_midway_leaves_the_projection_whole:4879` | reshaped | `S::test_a_failing_job_fails_only_its_own_caller`, `S::test_a_rebuild_failing_after_the_delete_leaves_every_row_as_it_was` | row `bound`; a `RAISE(ABORT)` trigger on `stories` |
| `test_open_db_creates_the_checkpoint_floors_table:4926` | reshaped | `D::test_each_table_has_ams_columns_in_order` | row `checkpoint_floors`; `checkpoints` is untouched (its own row) |
| `test_checkpoint_floors_refuses_a_negative_floor:4965` | reshaped | `D::test_check_constraints_refuse_unknown_values` | row `a negative checkpoint floor is refused` |
| `test_turn_floor_is_frozen_and_checkpoint_floor_defaults_to_none:4979` | reshaped | `F::test_the_values_are_frozen`, `F::test_a_checkpoint_has_no_floor_unless_given_and_equal_fields_are_equal` | `TurnFloor` frozen; `Checkpoint.floor` defaults to `None` |
| `test_save_checkpoint_writes_the_floor_row_with_the_checkpoint:5022` | reshaped | `S::test_a_floor_is_saved_with_its_checkpoint_and_nothing_else_is_written` | row `floor`; observer reads; `StoreLayout.journal_path` for `eventlines.journal_file`; also no event and nothing beside `runs.db` |
| `test_a_zero_floor_is_accepted:5047` | reshaped | `S::test_a_floor_is_saved_with_its_checkpoint_and_nothing_else_is_written` | row `zero-floor` |
| `test_a_negative_floor_is_refused_and_writes_nothing:5059` | reshaped | `S::test_a_refused_checkpoint_writes_nothing_and_spends_no_seq` | row `negative-floor` |
| `test_an_unknown_reason_with_a_floor_writes_no_floor_row:5077` | reshaped | `S::test_a_refused_checkpoint_writes_nothing_and_spends_no_seq` | row `unknown-reason-with-floor` |
| `test_a_refused_floor_under_a_held_lease_writes_nothing_and_keeps_the_lease:5091` | reshaped | `S::test_a_refused_floor_under_a_held_lease_keeps_the_lease`, `S::test_a_refused_floor_under_a_lease_taken_by_take_lease_keeps_the_lease` | a seeded lease and `bind_lease`, then a lease taken by `take_lease` |
| `test_a_taken_over_store_saves_neither_row_with_a_floor:5110` | reshaped | `S::test_every_checkpoint_and_comment_write_of_a_store_that_lost_its_lease_raises_and_writes_nothing`, `S::test_every_fenced_write_of_a_store_taken_over_by_take_lease_raises_and_writes_nothing` | rows `save_checkpoint`, `save_checkpoint-with-floor` of each |
| `test_every_reader_returns_the_saved_floor:5125` | reshaped | `S::test_every_reader_returns_the_saved_floor_or_none` | row `floored` |
| `test_every_reader_returns_no_floor_for_a_floorless_row:5141` | reshaped | `S::test_every_reader_returns_the_saved_floor_or_none` | row `floorless` |
| `test_floored_and_floorless_rows_of_one_card_read_back_per_seq:5158` | moved | `S::test_floored_and_floorless_rows_of_one_card_read_back_per_seq` | |
| `test_a_floor_never_attaches_to_another_runs_or_cards_row:5180` | moved | `S::test_a_floor_never_attaches_to_another_runs_or_cards_row` | |
| `test_latest_open_checkpoint_returns_an_older_runs_floor:5207` | reshaped | `S::test_latest_open_checkpoint_across_runs` | row `an-older-runs-floor` |
| `test_a_rebuild_keeps_checkpoint_floors:5224` | reshaped | `S::test_a_rebuild_leaves_the_row_only_tables_and_the_events_alone` |  |
| `test_checkpoint_from_row_without_floor_columns_has_no_floor:5243` | left |  | `_checkpoint_from_row` is private; its behaviour, a row with no floor reads as `floor=None`, is proved by `tests/modules/runstore/adapters/test_db_checkpoints.py::test_latest_checkpoint_carries_its_floor` and `S::test_floored_and_floorless_rows_of_one_card_read_back_per_seq`; every `unlit` checkpoint reader selects the floor columns, so no row lacks them |
| `test_replay_events_of_another_run_reads_its_events_with_its_journal_file_gone:5264` | reshaped | `S::test_replay_events_of_another_run_writes_nothing` | no journal file to remove: none is ever written |
| `test_replay_events_of_a_run_with_no_events_raises:5288` | reshaped | `S::test_a_run_with_no_node_event_cannot_be_rebuilt_or_replayed` | row `replay-no-events` |
| `test_replay_events_of_its_own_run_sees_a_record_that_just_returned:5303` | reshaped | `S::test_a_read_sees_the_callers_own_completed_write`, `S::test_replay_events_reads_on_the_caller_while_a_write_runs` |  |
| `test_replay_events_of_another_run_skips_an_event_of_another_kind_even_its_first:5319` | reshaped | `S::test_replay_and_rebuild_skip_events_of_another_kind` |  |
| `test_replay_events_of_its_own_run_returns_the_recorded_tree:5340` | reshaped | `S::test_replay_events_of_another_run_writes_nothing` | `_tables` and `_files` unchanged (Finding 9) |
| `test_replay_events_writes_nothing:5352` | reshaped | `S::test_replay_events_of_another_run_writes_nothing` | `_tables` and `_files` unchanged (Finding 9) |
| `test_replay_and_rebuild_of_its_own_run_skip_an_event_of_another_kind:5392` | reshaped | `S::test_replay_and_rebuild_skip_events_of_another_kind` |  |
| `test_a_resumed_store_numbers_its_next_record_from_the_events_table:5409` | reshaped | `S::test_a_reopened_store_numbers_from_the_events_table_and_leaves_a_journal_file_alone` | row `valid-file` |
| `test_open_db_creates_the_board_comments_table:5454` | reshaped | `D::test_each_table_has_ams_columns_in_order` | row `board_comments` |
| `test_the_board_comments_table_appears_on_an_existing_database:5466` | left |  | migrates an existing `am` database; migration is not brought over (design l. 100-101) |
| `test_a_board_comment_with_an_unknown_state_is_refused:5494` | reshaped | `D::test_check_constraints_refuse_unknown_values` | row `a comment state outside the three is refused` |
| `test_enqueue_comment_inserts_once_and_never_overwrites:5533` | reshaped | `S::test_enqueue_comment_inserts_once_and_never_overwrites` | the row read through an observer client; `StoreLayout.journal_path` for `eventlines.journal_file`; also no event |
| `test_an_enqueue_under_a_lost_lease_raises_and_writes_nothing:5569` | reshaped | `S::test_every_checkpoint_and_comment_write_of_a_store_that_lost_its_lease_raises_and_writes_nothing`, `S::test_every_fenced_write_of_a_store_taken_over_by_take_lease_raises_and_writes_nothing` | row `enqueue_comment` of each |
| `test_a_refused_enqueue_rolls_back_and_writes_nothing:5588` | reshaped | `S::test_a_refused_enqueue_writes_nothing_and_the_key_enqueues_later`, `S::test_a_refused_enqueue_under_a_taken_lease_writes_nothing` | row `refused-by-trigger`, then under a lease taken by `take_lease` |
| `test_an_enqueue_with_no_body_is_refused_not_ignored:5614` | reshaped | `S::test_a_refused_enqueue_writes_nothing_and_the_key_enqueues_later` | row `no-body`; a following `submit` for `in_transaction` |
| `test_pending_comments_filters_by_run_and_cards_oldest_first:5627` | moved | `S::test_pending_comments_filters_by_run_and_cards_oldest_first` | |
| `test_pending_comments_breaks_a_created_at_tie_by_insertion_order:5668` | moved | `S::test_pending_comments_breaks_a_created_at_tie_by_insertion_order` | |
| `test_mark_comment_posted_moves_the_row_out_of_pending:5681` | reshaped | `S::test_mark_comment_posted_moves_the_row_out_of_pending` | the row read through an observer client; `st.connection.in_transaction` has no counterpart (the writing connection never leaves its thread) |
| `test_record_comment_failure_abandons_the_row_on_the_third_failure:5703` | reshaped | `S::test_record_comment_failure_abandons_the_row_on_the_third_failure` | the states read through an observer client |
| `test_an_unknown_comment_key_is_left_alone:5724` | reshaped | `S::test_an_unknown_comment_key_is_left_alone` | the count read through an observer client |
| `test_a_replayed_enqueue_never_revives_a_posted_or_abandoned_comment:5739` | reshaped | `S::test_a_replayed_enqueue_never_revives_a_posted_or_abandoned_comment` | the rows read through an observer client |
| `test_a_failure_on_a_posted_comment_never_abandons_it:5775` | reshaped | `S::test_a_failure_on_a_posted_comment_never_abandons_it` | the row read through an observer client; the counts are asserted too |
| `test_a_taken_over_store_neither_marks_nor_fails_a_comment:5791` | reshaped | `S::test_every_checkpoint_and_comment_write_of_a_store_that_lost_its_lease_raises_and_writes_nothing`, `S::test_every_fenced_write_of_a_store_taken_over_by_take_lease_raises_and_writes_nothing` | rows `mark_comment_posted`, `record_comment_failure` of each |
| `test_diverging_finds_nothing_in_a_run_recorded_only_through_the_store:5862` | reshaped | `S::test_a_run_recorded_only_through_the_store_diverges_nowhere` |  |
| `test_diverging_reports_the_2026_10_03_incident_as_a_foreign_run_status:5887` | reshaped | `RP::test_diverging_reports_a_status_as_stale_or_foreign_at_every_level` row `run-foreign` | the lines and the projection built as records, not recorded through the store; the store round trip is `S::test_a_run_recorded_only_through_the_store_diverges_nowhere` |
| `test_diverging_treats_spellings_as_equal:5912` | reshaped | `RP::test_diverging_treats_the_two_cancel_spellings_as_equal` | the lines and the projection built as records, not recorded through the store; the store round trip is `S::test_a_run_recorded_only_through_the_store_diverges_nowhere` |
| `test_diverging_treats_spellings_as_equal_across_a_mixed_tree:5925` | reshaped | `RP::test_diverging_treats_the_two_cancel_spellings_as_equal` | the lines and the projection built as records, not recorded through the store; the store round trip is `S::test_a_run_recorded_only_through_the_store_diverges_nowhere` |
| `test_rebuild_over_a_legacy_journal_writes_canceled_rows_and_still_agrees:5940` | reshaped | `S::test_rebuild_over_a_legacy_journal_writes_canceled_and_still_agrees` |  |
| `test_diverging_classifies_a_status_set_back_to_an_earlier_journaled_value_stale:5971` | reshaped | `RP::test_a_status_set_back_to_an_earlier_journaled_value_is_stale` | the lines and the projection built as records, not recorded through the store; the store round trip is `S::test_a_run_recorded_only_through_the_store_diverges_nowhere` |
| `test_diverging_classifies_against_the_nodes_own_history_at_attempt_level:5993` | reshaped | `RP::test_a_status_only_another_node_was_journaled_at_is_foreign` | the lines and the projection built as records, not recorded through the store; the store round trip is `S::test_a_run_recorded_only_through_the_store_diverges_nowhere` |
| `test_diverging_ignores_every_field_but_status:6013` | reshaped | `RP::test_diverging_ignores_every_field_but_status` | the lines and the projection built as records, not recorded through the store; the store round trip is `S::test_a_run_recorded_only_through_the_store_diverges_nowhere` |
| `test_diverging_lets_replays_errors_through_unchanged:6030` | reshaped | `RP::test_diverging_lets_replays_errors_through` | the lines and the projection built as records, not recorded through the store; the store round trip is `S::test_a_run_recorded_only_through_the_store_diverges_nowhere` |
| `test_diverging_mutates_neither_its_lines_nor_its_projection:6057` | reshaped | `RP::test_diverging_mutates_neither_side_and_reads_a_one_shot_iterator` | the lines and the projection built as records, not recorded through the store; the store round trip is `S::test_a_run_recorded_only_through_the_store_diverges_nowhere` |
| `test_diverging_reports_an_event_whose_row_never_landed_as_stale_shape:6080` | reshaped | `RP::test_diverging_reports_a_missing_node_once_and_not_its_descendants` row `journal-only` | the lines and the projection built as records, not recorded through the store; the store round trip is `S::test_a_run_recorded_only_through_the_store_diverges_nowhere` |
| `test_diverging_reports_a_hand_inserted_subtask_as_foreign_shape:6101` | reshaped | `RP::test_diverging_reports_a_missing_node_once_and_not_its_descendants` row `projection-only` | the lines and the projection built as records, not recorded through the store; the store round trip is `S::test_a_run_recorded_only_through_the_store_diverges_nowhere` |
| `test_diverging_reports_a_missing_subtree_once_at_its_root:6128` | reshaped | `RP::test_diverging_reports_a_missing_node_once_and_not_its_descendants` | the lines and the projection built as records, not recorded through the store; the store round trip is `S::test_a_run_recorded_only_through_the_store_diverges_nowhere` |
| `test_diverging_reports_mismatches_in_tree_walk_order:6149` | reshaped | `RP::test_diverging_lists_mismatches_in_tree_walk_order` | the lines and the projection built as records, not recorded through the store; the store round trip is `S::test_a_run_recorded_only_through_the_store_diverges_nowhere` |
| `test_rebuild_refuses_a_hand_edited_run_status_and_touches_no_row:6242` | reshaped | `S::test_rebuild_refuses_a_foreign_projection_value_and_touches_no_row` | row `hand-edited-run-status` |
| `test_rebuild_with_force_overwrites_a_hand_edited_run_status:6278` | reshaped | `S::test_rebuild_with_force_overwrites_a_foreign_value` |  |
| `test_rebuild_refuses_a_hand_inserted_subtask_and_touches_no_row:6295` | reshaped | `S::test_rebuild_refuses_a_foreign_projection_value_and_touches_no_row` | row `hand-inserted-subtask` |
| `test_rebuild_still_repairs_a_status_set_back_to_an_earlier_journaled_value:6335` | reshaped | `S::test_rebuild_repairs_a_status_set_back_to_an_earlier_journaled_value` |  |
| `test_rebuild_refusal_names_only_the_foreign_mismatches:6358` | reshaped | `S::test_rebuild_refuses_a_foreign_projection_value_and_touches_no_row` | row `only-the-foreign-named` |
| `test_a_bound_store_refusing_a_rebuild_leaves_no_transaction_open_and_keeps_its_lease:6390` | reshaped | `S::test_a_failing_job_fails_only_its_own_caller`, `S::test_a_bound_store_refusing_a_rebuild_keeps_its_lease_and_serves_on` |  |
| `test_an_event_payload_that_is_not_json_raises_before_the_foreign_value_check:6409` | reshaped | `S::test_a_journal_the_records_refuse_raises_out_of_rebuild_and_writes_nothing` | row `payload-not-json`, after a hand edit that would be foreign |
| `test_rebuild_of_an_unloadable_projection_refuses_and_force_repairs_it:6430` | reshaped | `S::test_an_unloadable_projection_refuses_a_rebuild_and_force_repairs_it` |  |
| `test_open_db_for_reading_without_a_db_creates_nothing_and_reads_empty:6459` | reshaped | `D::test_reading_a_missing_file_gives_an_empty_projection_and_creates_nothing`, `S::test_load_run_returns_the_tree_the_records_wrote`, `Q::test_list_runs_lists_only_the_given_projects_runs` | the file-less read and the empty `meta`; the `list_runs`, `latest_run_id` and `load_run` calls are proved by those |
| `test_open_db_for_reading_an_existing_db_reads_its_rows_and_cannot_write:6479` | reshaped | `D::test_open_reader_is_read_only_and_sees_only_committed_rows`, `S::test_load_run_returns_the_tree_the_records_wrote`, `Q::test_list_runs_lists_only_the_given_projects_runs` | the reader cannot write (`readonly`); the `list_runs` and `load_run` reads are proved by those |
| `test_open_db_for_reading_reads_while_a_writer_holds_a_write_transaction:6494` | reshaped | `D::test_reading_while_a_writer_is_open_sees_its_later_commits`, `S::test_load_run_returns_the_tree_the_records_wrote` | a reader opened beside an open writer sees its later commits; the `load_run` call is proved by it, and the 1 s bound is not carried (no wall-clock assertion) |
| `test_open_db_for_reading_an_older_schema_still_reads_it:6518` | reshaped | `D::test_opening_a_file_missing_a_column_is_refused_and_changes_nothing`, `S::test_load_run_returns_the_tree_the_records_wrote`, `Q::test_list_runs_lists_only_the_given_projects_runs` | an unstamped file is read; one lacking a column is refused (`D::test_opening_a_file_missing_a_column_is_refused_and_changes_nothing`); `D::test_open_reader_does_not_check_the_schema_version` is the reader's half; the `list_runs` and `load_run` reads are proved by those |
| `test_run_config_harness_timeouts_survive_the_journal_round_trip:6549` | reshaped | `Q::test_run_config_is_the_validated_config_or_none`, `S::test_a_recorded_value_round_trips_through_load_run_and_a_rebuild` row `harness-timeouts` | seeded as rows, not through `record_*`; the record round trip is `S::test_load_run_returns_the_tree_the_records_wrote`; the event half is the round-trip test |

Counts: Tests 234, Mapped 222, Left 12, Added 0.
