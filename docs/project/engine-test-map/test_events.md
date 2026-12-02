# Test map: `am` `tests/store/test_events.py`

Source: `am` at `74cc2a0`, `tests/store/test_events.py`. Cards `3a2200ef`, `957604eb`.

## Findings

1. No production code uses `DbEvents` yet: in `am` its callers are `store/writer.py` and the read side of `cli.py`,
   which come with later cards. It has no port; the card that first uses it adds one. None, by design.
2. `DbEvents` takes the `SqliteClient`, not a connection, because an adapter must import an `infra/` client
   (`parts.adapters.imports.must`). It works on the calling thread's connection and joins the caller's transaction, as
   `DbProjects` does; alone, an insert is rolled back when the block it opens ends
   (`T::test_an_insert_outside_a_callers_block_leaves_no_row`). Milestone 2, the maintainer's call.
3. `SqliteClient` turns foreign keys on; `am`'s `open_db` (and `RunsDatabase`) never did. Through `DbEvents` on a
   `SqliteClient`, an event naming no `projects` row is refused (`T::test_insert_refuses_what_the_table_refuses`, row
   `a-project-with-no-row`); `am` stored it. No `am` caller does this: each resolves its project first. Milestone 2,
   the maintainer's call.
4. `DbEvents` on the writer's connection, `DbRunStore`'s `SqliteClient` connection on the file `RunsDatabase` opened,
   is proved through `record_*` (card `fcd8d458`): the event is inserted inside the record's transaction, numbered
   there, and rolled back with it (`tests/modules/runstore/adapters/test_db_run_store.py`:
   `test_a_record_commits_its_event_and_its_row_together`, `test_a_failed_row_write_leaves_no_event_and_spends_no_run_seq`,
   `test_a_busy_re_run_of_a_record_writes_one_event_and_one_row`, `test_concurrent_record_calls_all_land`). This joins
   `test_db.md` Finding 4. `load_run`
   and `replay_events` on the store's read connection are proved by `test_load_run_returns_the_tree_the_records_wrote`
   and `test_replay_events_reads_on_the_caller_while_a_write_runs`, and after a retry or an abandoned store by
   `test_load_run_after_a_busy_re_run_holds_one_row_and_agrees_with_the_events` and
   `test_replay_events_agrees_with_load_run_after_a_store_is_abandoned`. Closed by card `599ac420`.
5. `journal_line` is `EventRow.journal_line`, a method, because `domain/` holds no top-level function
   (`parts.domain.holds`). Its mapping is unchanged (`D::test_journal_line_is_the_event_as_a_journal_line`). None, by
   design.
6. Three source-scan tests are left; `xarch check --strict` holds what they held. None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `EventRow` | `unlit/modules/runstore/domain/event_row.py` |
| `journal_line` | `EventRow.journal_line`, a method in the same file (Finding 5) |
| `_event_from_row` | a private function of `unlit/modules/runstore/adapters/db_events.py` |
| `insert`, `read`, `read_last`, `read_escalations`, `head`, `run_ids`, `has_run`, `read_run`, `run_lines` | methods of `DbEvents(store)` in `unlit/modules/runstore/adapters/db_events.py` (Finding 2) |
| the `events` DDL of `store/db.py` | `unlit/infra/sql/tables/events.py` (card 03.2.1.2) |
| the `conns` fixture | two `SqliteClient`s on one file with `Migration(1, SCHEMA)` (`_client`, `_pair` in `T`) |
| the `project_id` / `other_project_id` fixtures | `_projects(connection)`: `/repo` and `/other-repo`, ids `P` and `Q` in `T` |
| `_insert`, `_raw_insert`, `_raw_node_row`, `_five_rows`, `_escalation_mix` | test-local helpers of `T` (`_raw_node_row` is `_raw_insert`'s defaults) |
| `_events_objects`, `_EVENTS_OBJECTS`, `_write_pre_events_db` | `_events_objects`, `_EVENTS_OBJECTS`, `_write_without_events` in `R` |

## Tests

`D` is `tests/modules/runstore/domain/test_event_row.py`, `T` is `tests/modules/runstore/adapters/test_db_events.py`,
`R` is `tests/modules/runstore/adapters/test_runs_database.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_events_table_has_the_designed_columns:88` | reshaped | `R::test_the_events_columns_keep_ams_types_and_reference_projects` | on a `RunsDatabase` connection |
| `test_events_seq_is_autoincrement:116` | reshaped | `T::test_a_rolled_back_insert_consumes_no_seq` | `sqlite_sequence` holds the last `seq`; the `AUTOINCREMENT` text is not scanned |
| `test_events_indexes_cover_run_and_project_by_seq:131` | reshaped | `R::test_the_event_indexes_cover_run_and_project_by_seq` | |
| `test_update_of_an_event_is_refused:147` | reshaped | `R::test_events_are_append_only[an event cannot be updated]` | existing row |
| `test_delete_of_an_event_is_refused:161` | reshaped | `R::test_events_are_append_only[an event cannot be deleted]` | existing row |
| `test_update_or_delete_matching_no_row_is_not_an_error:173` | reshaped | `R::test_an_update_or_delete_matching_no_event_is_not_an_error` | |
| `test_the_triggers_hold_on_another_connection:185` | reshaped | `R::test_the_append_only_triggers_hold_on_another_connection` | |
| `test_live_and_imported_sources_are_accepted:204` | reshaped | `T::test_insert_returns_the_stored_row` | the minimal row is `live`, the full row `imported` |
| `test_source_outside_live_and_imported_is_refused:211` | moved | `R::test_check_constraints_refuse_unknown_values[an event source other than live or imported is refused]` | existing row |
| `test_a_raw_duplicate_run_seq_is_refused:219` | reshaped | `T::test_a_duplicate_run_seq_of_one_run_is_refused` | the message match joins `am:527` |
| `test_reopening_keeps_one_table_two_indexes_two_triggers:229` | reshaped | `R::test_reopening_keeps_one_events_table_its_indexes_and_triggers` | |
| `test_an_am_db_without_events_gains_it_on_open:261` | reshaped | `R::test_a_stamped_file_without_events_gains_it[open_db adds events to a stamped file without it]` | |
| `test_open_db_for_reading_upgrades_an_am_db_without_events:277` | reshaped | `R::test_a_stamped_file_without_events_gains_it[open_db_for_reading adds events to a stamped file without it]` | |
| `test_events_is_a_leaf_module_of_the_store_package:296` | left | | a source scan of `am`'s package; `unlit` has no `store` package, and `xarch check --strict` holds placement (Finding 6) |
| `test_events_imports_only_the_stdlib_store_db_and_store_journal:360` | left | | a source scan; `xarch check --strict` holds each part's imports and libraries (Finding 6) |
| `test_events_never_commits_or_opens_a_transaction:373` | left | | a source scan; that no method commits is proved in part by `T::test_an_insert_is_seen_elsewhere_only_once_committed` and `T::test_an_insert_outside_a_callers_block_leaves_no_row` (Finding 6) |
| `test_insert_returns_the_stored_row:394` | moved | `T::test_insert_returns_the_stored_row` | |
| `test_insert_stores_ts_verbatim:446` | moved | `T::test_insert_stores_ts_verbatim` | |
| `test_insert_stores_payload_with_sorted_keys:458` | reshaped | `T::test_insert_stores_the_payload_as_sorted_json[sorted-nested-keys]` | |
| `test_insert_accepts_any_mapping_payload:473` | reshaped | `T::test_insert_stores_the_payload_as_sorted_json[a-mapping-proxy]` | |
| `test_payload_round_trips_unicode_and_nesting:485` | reshaped | `T::test_insert_stores_the_payload_as_sorted_json[unicode-and-nesting]` | |
| `test_run_seq_counts_per_run_from_one:496` | moved | `T::test_run_seq_counts_per_run_from_one` | |
| `test_explicit_run_seq_is_kept:517` | moved | `T::test_an_explicit_run_seq_is_kept_and_the_next_follows_it` | |
| `test_duplicate_run_seq_is_refused:527` | reshaped | `T::test_a_duplicate_run_seq_of_one_run_is_refused` | joined with `am:219` |
| `test_a_missing_required_value_is_refused:543` | reshaped | `T::test_insert_refuses_what_the_table_refuses` | rows `no-project-id`, `no-run-id`, `no-ts`, `no-kind` |
| `test_source_outside_live_and_imported_is_refused_by_insert:560` | reshaped | `T::test_insert_refuses_what_the_table_refuses[a-source-outside-live-and-imported]` | row `a-project-with-no-row` added (Finding 3) |
| `test_seq_is_strictly_increasing_across_runs_and_projects:566` | moved | `T::test_seq_is_strictly_increasing_across_runs_and_projects` | |
| `test_insert_does_not_commit:583` | reshaped | `T::test_an_insert_is_seen_elsewhere_only_once_committed` | the observer is a second `SqliteClient` on the file; the writer's own reads see the row before the commit |
| `test_a_rolled_back_insert_consumes_no_seq:596` | moved | `T::test_a_rolled_back_insert_consumes_no_seq` | |
| `test_unserializable_payload_inserts_nothing:613` | moved | `T::test_an_unserialisable_payload_raises_and_inserts_nothing` | |
| `test_head_of_an_empty_table_is_zero:629` | reshaped | `T::test_head_is_the_largest_seq_or_zero` | joined with `am:634` |
| `test_head_is_the_largest_seq:634` | reshaped | `T::test_head_is_the_largest_seq_or_zero` | |
| `test_run_ids_of_an_empty_table_is_empty:645` | reshaped | `T::test_run_ids_list_each_run_once_sorted` | joined with `am:650` |
| `test_run_ids_lists_each_run_once_sorted_over_every_kind_and_project:650` | reshaped | `T::test_run_ids_list_each_run_once_sorted` | the `in_transaction` line is `T::test_the_reads_open_no_transaction[run_ids]` |
| `test_has_run_is_true_for_a_run_with_any_event_row:667` | reshaped | `T::test_has_run_is_true_for_any_row_of_the_run[a-lease-row]` | the `in_transaction` line is `T::test_the_reads_open_no_transaction[has_run]` |
| `test_has_run_is_false_for_an_absent_run_and_an_empty_table:676` | reshaped | `T::test_has_run_is_true_for_any_row_of_the_run` | rows `an-empty-table`, `another-run-only` |
| `test_read_run_returns_every_kind_of_one_run_by_run_seq:690` | moved | `T::test_read_run_returns_every_kind_of_one_run_by_run_seq` | the `in_transaction` line is `T::test_the_reads_open_no_transaction[read_run]` |
| `test_read_run_of_an_unknown_run_is_empty:710` | moved | `T::test_read_run_of_an_unknown_run_is_empty` | |
| `test_read_returns_rows_after_seq_in_order:736` | reshaped | `T::test_read_returns_the_rows_after_seq_in_order` | rows `after-0`, `after-2`, `after-the-last`, `past-the-head` |
| `test_read_with_a_negative_after_seq_reads_everything:746` | reshaped | `T::test_read_returns_the_rows_after_seq_in_order[negative]` | |
| `test_read_limit_pages_without_gap_or_repeat:756` | moved | `T::test_read_pages_without_gap_or_repeat` | |
| `test_read_filters_by_run_and_by_project:770` | reshaped | `T::test_read_filters_by_run_and_project` | six rows |
| `test_read_refuses_a_non_positive_limit:788` | reshaped | `T::test_the_reads_refuse_a_non_positive_limit` | rows `read-0`, `read--1` |
| `test_read_and_head_open_no_transaction:794` | reshaped | `T::test_the_reads_open_no_transaction` | rows `read`, `head` |
| `test_read_last_with_no_bound_and_no_limit_is_every_row_ascending:809` | reshaped | `T::test_read_last_returns_the_newest_rows_ascending[no-bound-no-limit]` | every row also checks `read()` is the five rows |
| `test_read_last_limit_is_the_last_rows_not_the_first:819` | reshaped | `T::test_read_last_returns_the_newest_rows_ascending` | rows `limit-2`, `limit-1`, `limit-10` |
| `test_read_last_before_seq_is_strict:831` | reshaped | `T::test_read_last_returns_the_newest_rows_ascending[before-4-is-strict]` | |
| `test_read_last_before_seq_with_limit_is_the_nearest_rows_before_it:839` | reshaped | `T::test_read_last_returns_the_newest_rows_ascending[before-5-limit-2]` | |
| `test_read_last_before_the_first_seq_is_empty:853` | reshaped | `T::test_read_last_returns_the_newest_rows_ascending` | rows `before-1`, `before-0`, `before-1-limit-3`, `before-0-limit-3` |
| `test_read_last_filters_by_run_and_project_before_limiting:864` | reshaped | `T::test_read_last_returns_the_newest_rows_ascending` | rows `run-a-limit-1`, `run-a-limit-2`, `project-limit-2`, `run-a-and-project-limit-5`, `run-c-and-project`, `run-a-before-4-limit-5` |
| `test_read_last_refuses_a_non_positive_limit:888` | reshaped | `T::test_the_reads_refuse_a_non_positive_limit` | rows `read_last-0`, `read_last--1` |
| `test_read_last_opens_no_transaction:895` | reshaped | `T::test_the_reads_open_no_transaction[read_last]` | |
| `test_run_lines_are_the_runs_node_events_ascending_by_run_seq:911` | moved | `T::test_run_lines_are_the_runs_node_events_by_run_seq` | the field assertions are `D::test_journal_line_is_the_event_as_a_journal_line` |
| `test_run_lines_order_by_run_seq_not_by_insert_order:953` | moved | `T::test_run_lines_order_by_run_seq_not_insert_order` | |
| `test_run_lines_skip_other_kinds_and_are_empty_for_a_run_without_rows:965` | moved | `T::test_run_lines_skip_other_kinds_and_are_empty_for_a_run_without_rows` | |
| `test_run_lines_name_the_run_and_run_seq_of_a_payload_that_is_not_json:994` | moved | `T::test_run_lines_name_the_run_and_run_seq_of_a_payload_that_is_not_json` | |
| `test_run_lines_raise_validation_error_for_a_row_no_journal_line_can_hold:1015` | moved | `T::test_run_lines_raise_validation_error_for_a_row_no_journal_line_can_hold` | three rows |
| `test_run_lines_open_no_transaction:1026` | reshaped | `T::test_the_reads_open_no_transaction[run_lines]` | |
| `test_read_escalations_are_only_run_upserts_whose_status_is_escalated:1063` | reshaped | `T::test_read_escalations_are_only_run_upserts_whose_status_is_escalated[everything]` | |
| `test_read_escalations_span_projects_unless_one_is_named:1073` | reshaped | `T::test_read_escalations_are_only_run_upserts_whose_status_is_escalated` | rows `everything`, `project-p`, `project-q`, `an-unknown-project` |
| `test_read_escalations_after_seq_is_strict:1093` | reshaped | `T::test_read_escalations_are_only_run_upserts_whose_status_is_escalated` | rows `after-1`, `after-2`, `after-8`, `past-the-head` |
| `test_read_escalations_limit_counts_escalations_only:1108` | moved | `T::test_read_escalations_limit_counts_escalations_only` | |
| `test_read_escalations_refuse_a_non_positive_limit:1128` | reshaped | `T::test_the_reads_refuse_a_non_positive_limit` | rows `read_escalations-0`, `read_escalations--1` |
| `test_read_escalations_return_every_row_of_a_run_escalated_twice:1135` | moved | `T::test_read_escalations_return_every_row_of_a_run_escalated_twice` | |
| `test_read_escalations_match_the_status_exactly:1174` | moved | `T::test_read_escalations_match_the_status_exactly` | nine rows |
| `test_read_escalations_skip_a_row_whose_payload_is_not_json:1187` | reshaped | `T::test_read_escalations_skip_a_row_whose_payload_is_not_json[not-json]` | rows `a-json-array` and `a-json-string` added |
| `test_read_escalations_open_no_transaction:1199` | reshaped | `T::test_the_reads_open_no_transaction[read_escalations]` | |

## Added

- `D::test_journal_line_is_the_event_as_a_journal_line`: the field assertions of `am:911`, without a database (also
  named in that row's note).
- `D::test_journal_line_refuses_what_a_journal_line_refuses`: a kind outside `EventKind`, a `run_seq` of 0, an empty
  `run_id` and a `ts` that is no time raise `ValidationError`.
- `D::test_an_event_row_is_frozen`: assigning a field raises `FrozenInstanceError`.
- `T::test_an_insert_outside_a_callers_block_leaves_no_row`: alone, an insert is rolled back (Finding 2).
- `T::test_an_unserialisable_payload_creates_no_database_file`: the payload is serialised before the client is asked
  for a connection, so a client that never connected creates no file.
- `T::test_run_lines_never_read_a_row_of_another_kind`: a lease row whose payload is not JSON does not stop
  `run_lines`; the kind is filtered in SQL before any payload is decoded.
- `T::test_the_reads_run_through_a_given_connection`: rows `read`, `read_last`, `read_escalations`; the rows from a given
  connection, which is left open and outside a transaction; the client's own file is never created (card `957604eb`).
