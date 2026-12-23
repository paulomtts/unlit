# Test map: `am` `tests/store/test_journal.py`

Source: `am` at `74cc2a0`, `tests/store/test_journal.py`. Card `0a1acfbb`.

## Findings

1. No production code reads a journal file yet. `am` writes none any more (`am:store/journal.py:2-3`) and its only
   reader of one outside the tests is `migrate`'s `read_verbatim`, not brought over; `Journal` itself has no caller in
   `am:src`. `JournalFile` therefore has no port; the card that first uses it adds the port, and if no card does, the
   parent story decides whether it stays. Milestone 2, the maintainer's call.
2. The users of the envelope (`store/events.py`'s `journal_line` and `run_lines`, `store/replay.py`,
   `store/writer.py`, the read side of `cli.py`, `dispatch.py`'s `JournalError`) come with later cards; until then the
   frozen line is proved only by `D` and `A`. The milestone's outside proof (a recording's events loaded and the read
   commands compared, design l. 172) is what proves it against `am`'s real output. None, by design.
3. The classification of a decoded line moved from the reader to `JournalLine.from_record`, because an adapter may not
   import `pydantic`. Layout only: `A::test_read_skips_blank_lines_torn_tails_and_unknown_kinds` and
   `A::test_a_line_that_is_no_valid_envelope_raises_a_validation_error` prove the reader's behaviour is `am`'s. None,
   by design.
4. The reader reads the file whole through `LocalFiles.read_text` and cuts it at `\n` only, which is what `am`'s
   `readlines()` does on a text-mode file (`A::test_lines_end_only_at_a_newline`,
   `A::test_a_form_feed_does_not_end_a_line`). None, by design.
5. Four source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
6. The fourteen `read_verbatim` tests are left: `migrate` is not brought over (design l. 100-101). None, by design.
7. `ts_text` is `JournalLine.ts_text`, a static method, not a module function: the profile's `domain/` holds no
   top-level function (`parts.domain.holds`). Its argument, return and text are unchanged
   (`D::test_ts_text_is_how_a_journal_line_writes_its_ts`). None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `EventKind`, `NODE_KINDS`, `JournalLine`, `JOURNAL_NAME`, `_TS`, `_EVENT_KINDS`, `_UnknownEventLine` | `unlit/modules/runstore/domain/journal.py` |
| `ts_text` | `JournalLine.ts_text`, a static method in the same file (Finding 7) |
| the classification step of `Journal._scan` (`am:154-163`) | `JournalLine.from_record` (Finding 3) |
| `JournalError`, `MissingJournalError`, `CorruptJournalError` | `unlit/modules/runstore/domain/errors.py` |
| `paths.data_path() / "runs" / run_id / JOURNAL_NAME` | `StoreLayout.journal_path(run_id)` |
| `Journal` | `JournalFile(layout, files, run_id)` in `unlit/modules/runstore/adapters/journal_file.py` |
| `Journal._scan`'s `readlines()` | `LocalFiles.read_text`, cut at `\n` (Finding 4) |
| `tests/legacyhelpers.py`: `journal_line`, `write_journal` | `_line` and `_journal` in `A` |
| the `repo` fixture | `tmp_path / "data"` given to `StoreLayout` |
| `_ENVELOPE_KEYS`, `VerbatimLine`, `VerbatimJournal`, `UnimportableLineError`, `_is_int`, `_verbatim`, `read_verbatim` | not brought over (design l. 100-101) |

## Tests

`D` is `tests/modules/runstore/domain/test_journal.py`, `A` is `tests/modules/runstore/adapters/test_journal_file.py`,
`E` is `tests/modules/runstore/domain/test_errors.py`, `L` is `tests/modules/runstore/domain/test_store_layout.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_journal_is_a_leaf_module_of_the_store_package:47` | reshaped | `D::test_the_event_kinds_are_the_thirteen_frozen_kinds`, `E::test_the_journal_errors_are_runtime_errors` | the `__module__` checks are held by the placement `xarch check` enforces |
| `test_node_kinds_are_the_five_tree_upserts:74` | moved | `D::test_node_kinds_are_the_five_tree_upserts` | |
| `test_a_journal_line_of_a_lease_or_control_kind_validates_and_is_no_node_kind:91` | moved | `D::test_a_journal_line_of_a_lease_or_control_kind_validates_and_is_no_node_kind` | five rows |
| `test_the_store_package_does_not_re_export_journal_names:104` | left | | a source scan of `am`'s package; `unlit` has no `store` package, and `xarch check --strict` holds placement |
| `test_journal_imports_only_the_stdlib_pydantic_and_paths:111` | left | | a source scan; `xarch check --strict` holds each part's imports and libraries |
| `test_no_caller_reaches_a_journal_name_through_the_store_package:144` | left | | a source scan; `unlit` has no `store` package |
| `test_no_source_module_reads_a_private_journal_name:175` | left | | a source scan; `xarch check --strict` refuses a private name read across files |
| `test_constructing_a_journal_creates_and_reads_nothing:208` | reshaped | `A::test_constructing_a_journal_creates_and_reads_nothing` | the path through `StoreLayout`, also `L::test_the_store_files_are_named_under_the_data_folder[the journal is journal.jsonl in the run's folder]` |
| `test_a_journal_of_only_blank_lines_reads_as_empty:223` | reshaped | `A::test_a_journal_of_only_blank_lines_reads_as_empty[only-blank-lines]` | two rows added: `only-whitespace-and-an-unterminated-blank`, `an-empty-file` |
| `test_read_returns_lines_in_seq_order_not_file_order:229` | moved | `A::test_read_returns_lines_in_seq_order_not_file_order` | |
| `test_reading_a_journal_that_does_not_exist_raises:238` | reshaped | `A::test_a_missing_journal_raises_and_creates_nothing[default]` | |
| `test_a_non_json_line_names_the_file_and_the_line_number:246` | reshaped | `A::test_a_line_that_is_not_json_is_corrupt_and_named[a-bad-line]` | |
| `test_a_truncated_final_line_is_an_error_but_a_blank_one_is_not:256` | reshaped | `A::test_a_line_that_is_not_json_is_corrupt_and_named[a-truncated-terminated-final-line]`, `A::test_read_skips_blank_lines_torn_tails_and_unknown_kinds[a-blank-final-line]` | |
| `test_an_envelope_with_an_unknown_key_is_rejected:267` | reshaped | `A::test_a_line_that_is_no_valid_envelope_raises_a_validation_error[an-unknown-envelope-key]` | also with `ignore_torn_tail` |
| `test_ignore_torn_tail_skips_only_an_unterminated_last_line:275` | reshaped | `A::test_a_line_that_is_not_json_is_corrupt_and_named[a-torn-tail-not-ignored]`, `A::test_read_skips_blank_lines_torn_tails_and_unknown_kinds[a-torn-tail-ignored]` | |
| `test_ignore_torn_tail_still_rejects_a_bad_line_before_the_last:283` | reshaped | `A::test_a_line_that_is_not_json_is_corrupt_and_named[a-bad-line-before-a-torn-tail]` | |
| `test_ignore_torn_tail_still_raises_for_a_missing_journal:291` | reshaped | `A::test_a_missing_journal_raises_and_creates_nothing[ignore-torn-tail]` | |
| `test_reading_a_journal_that_does_not_exist_creates_no_data_dir:297` | reshaped | `A::test_a_missing_journal_raises_and_creates_nothing` | both rows check the data folder |
| `test_read_skips_a_line_whose_event_it_does_not_recognise:327` | reshaped | `A::test_read_skips_blank_lines_torn_tails_and_unknown_kinds[an-unknown-kind]` | every row checks every event read is `run_upsert` |
| `test_an_unrecognised_event_is_skipped_whatever_else_the_line_holds:337` | reshaped | `A::test_read_skips_blank_lines_torn_tails_and_unknown_kinds[an-unknown-kind-with-anything-else]` | |
| `test_an_unrecognised_event_without_a_valid_seq_still_raises:353` | reshaped | `A::test_a_line_that_is_no_valid_envelope_raises_a_validation_error[an-unknown-kind-without-seq]`, `[an-unknown-kind-with-seq-zero]` | |
| `test_a_line_without_a_string_event_or_not_an_object_still_raises:379` | reshaped | `A::test_a_line_that_is_no_valid_envelope_raises_a_validation_error[no-event]`, `[null-event]`, `[int-event]`, `[array]`, `[json-null]` | the five raw texts, unchanged |
| `test_read_passes_unknown_payload_keys_on_a_known_event_through:387` | moved | `A::test_read_passes_unknown_payload_keys_on_a_known_event_through` | |
| `test_ignore_torn_tail_and_an_unrecognised_event_are_both_skipped:398` | reshaped | `A::test_read_skips_blank_lines_torn_tails_and_unknown_kinds[a-torn-tail-and-an-unknown-kind]`, `A::test_a_line_that_is_not_json_is_corrupt_and_named[a-torn-tail-after-an-unknown-kind]` | |
| `test_ts_text_is_how_a_journal_line_writes_its_ts:410` | reshaped | `D::test_ts_text_is_how_a_journal_line_writes_its_ts` | a table instead of a loop, a third row `another-offset-is-kept-not-turned-to-utc`; `JournalLine.ts_text` (Finding 7) |
| `test_unimportable_line_error_is_a_journal_error:451` | left | | `UnimportableLineError` is `migrate`'s, not brought over (Finding 6) |
| `test_read_verbatim_keeps_the_ts_string_and_maps_every_field:459` | left | | `read_verbatim`, not brought over (Finding 6) |
| `test_read_verbatim_keeps_retired_keys_and_cancelled_untouched:494` | left | | `read_verbatim`, not brought over (Finding 6) |
| `test_read_verbatim_skips_blank_lines:513` | left | | `read_verbatim`, not brought over (Finding 6) |
| `test_read_verbatim_skips_a_torn_tail_and_reports_its_line:522` | left | | `read_verbatim`, not brought over (Finding 6) |
| `test_read_verbatim_imports_a_json_final_line_without_newline:533` | left | | `read_verbatim`, not brought over (Finding 6) |
| `test_read_verbatim_refuses_a_non_json_line_that_ends_in_newline:542` | left | | `read_verbatim`, not brought over (Finding 6) |
| `test_read_verbatim_refuses_a_non_json_line_before_the_last:553` | left | | `read_verbatim`, not brought over (Finding 6) |
| `test_read_verbatim_refuses_a_malformed_envelope:609` | left | | `read_verbatim`, not brought over (Finding 6) |
| `test_read_verbatim_imports_an_unknown_event_kind:620` | left | | `read_verbatim`, not brought over (Finding 6) |
| `test_read_verbatim_orders_lines_by_seq:630` | left | | `read_verbatim`, not brought over (Finding 6) |
| `test_read_verbatim_of_an_empty_file_has_no_lines:638` | left | | `read_verbatim`, not brought over (Finding 6) |
| `test_read_verbatim_of_a_missing_file_raises_missing_journal:646` | left | | `read_verbatim`, not brought over (Finding 6) |
| `test_read_verbatim_refuses_invalid_utf8_unless_it_is_the_torn_tail:655` | left | | `read_verbatim`, not brought over (Finding 6) |

## Added

- `D::test_a_journal_line_refuses_a_bad_envelope`: an unknown key, a `seq` of 0 or below, an empty `run_id`, an
  unknown kind and a missing `ts` are refused by the model itself.
- `D::test_from_record_keeps_a_known_line_and_skips_an_unknown_kind`: the decision of `am:154-163`, without a file.
- `D::test_from_record_refuses_what_it_cannot_skip`: an unknown kind with no positive `seq`, an unknown envelope key,
  a missing, `null` or non-string `event`, and a value that is no object.
- `E::test_the_journal_errors_are_runtime_errors`: split from `am:47`'s `issubclass` lines (also named in that row).
- `L::test_the_store_files_are_named_under_the_data_folder[the journal is journal.jsonl in the run's folder]`: a row
  of an existing test.
- `A::test_lines_end_only_at_a_newline`: `\r\n` lines, with and without a torn tail, and a raw ` ` in a string.
- `A::test_a_form_feed_does_not_end_a_line`: a form feed before a line makes it not JSON, `:2:`.
- `A::test_a_journal_that_is_not_utf8_raises_a_decode_error`: in a middle line and in a torn tail, unwrapped.
- `A::test_lines_with_the_same_seq_keep_their_file_order`: the sort by `seq` is stable.
- `A::test_a_folder_in_the_journal_place_raises_its_os_error`: `IsADirectoryError`, not `MissingJournalError`.
