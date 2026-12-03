# Test map: `am` `tests/store/test_checkpoints.py`

Source: `am` at `74cc2a0`, `tests/store/test_checkpoints.py`. Cards `2e6e336b`, `8842d47a`.

## Findings

1. No production code uses `DbCheckpoints` directly: in `am` its callers are `store/writer.py` and the runtime. The
   store's checkpoint write is reached through `runstore`'s `RunJournal.save_checkpoint` (`StoreRunJournal`) over
   `DbRunStore.save_checkpoint` (card `3a6bd80f`); `DbCheckpoints` has no port of its own. None, by design.
2. `DbCheckpoints` takes the `SqliteClient`, not a connection, because an adapter must import an `infra/` client. It
   works on the calling thread's connection and joins the caller's transaction, as `DbLeases` does. Alone, a write is
   rolled back when the block it opens ends (`T::test_a_write_outside_a_callers_block_leaves_no_row`). Milestone 2,
   the maintainer's call.
3. `SqliteClient` enforces `project_id REFERENCES projects(id)` on `checkpoints` and `checkpoint_floors`; `am` never
   did. A checkpoint naming no `projects` row is refused (`T::test_insert_checkpoint_refuses_a_project_with_no_row`);
   `am` stored it. Milestone 2, the maintainer's call.
4. `am:278`'s comparison with `Store.latest_checkpoint`, `latest_turn_checkpoint`, `latest_open_checkpoint` and
   `checkpoint_cards`. Closed by card `8842d47a` (`S::test_the_store_readers_answer_as_the_adapters`).
5. `latest_open_checkpoint`'s two canceled checks (the newest row's run, and the `NOT IN` filter), in both spellings,
   had no `am` test in this file (`am` never seeded `runs`); they are added
   (`T::test_latest_open_checkpoint_is_none_when_the_newest_row_is_in_a_canceled_run`,
   `T::test_latest_open_checkpoint_skips_rows_of_a_canceled_run`). None, by design.
6. Five source-scan tests are left; `xarch check --strict` holds what they held. None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `TurnFloor`, `Checkpoint` | `unlit/modules/runstore/domain/checkpoint_row.py` |
| `_checkpoint_from_row`, `_CHECKPOINT_SELECT` | private to `unlit/modules/runstore/adapters/db_checkpoints.py` |
| `insert_checkpoint`, `latest_checkpoint`, `latest_turn_checkpoint`, `latest_open_checkpoint`, `checkpoint_cards` | methods of `DbCheckpoints(store)` in `unlit/modules/runstore/adapters/db_checkpoints.py` (Finding 2) |
| `store_db.iso` | `iso` in `unlit/kernel/logic/iso.py` |
| `models.is_canceled`, `models.CANCELED`, `models.LEGACY_CANCELED` | `unlit/kernel/logic/canceled.py` |
| the `checkpoints`, `checkpoint_floors` DDL of `store/db.py` | `unlit/infra/sql/tables/checkpoints.py`, `checkpoint_floors.py` (card 03.2.1.2) |
| the `conns` fixture | two `SqliteClient`s on one file with `Migration(1, SCHEMA)` (`_client`, `_pair` in `T`) |
| the `project_id` fixture | `_projects(connection)`: `/repo` and `/other-repo`, ids `P` and `Q` in `T` |
| `_save`, `_count` | test-local helpers of `T` |
| `_REPO`, `_NEW_TEST_FILES`, `_PUBLIC_CHECKPOINT_NAMES`, `_CHECKPOINT_NAMES`, the scan helpers, `_THROUGH_THE_PACKAGE` | left with their tests |

## Tests

`D` is `tests/modules/runstore/domain/test_checkpoint_row.py`, `D` is `tests/modules/runstore/domain/test_checkpoint_row.py`, `T` is
`tests/modules/runstore/adapters/test_db_checkpoints.py`, `S` is `tests/modules/runstore/adapters/test_db_run_store.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_checkpoints_is_a_leaf_module_of_the_store_package:52` | left | | a source scan of `am`'s package; `unlit` has no `store` package, and `xarch check --strict` holds placement (Finding 6) |
| `test_the_store_package_does_not_re_export_checkpoint_names:59` | left | | a source scan of `am`'s package `__init__`; `unlit` has no `store` package (Finding 6) |
| `test_checkpoints_imports_only_the_stdlib_models_and_store_db:93` | left | | a source scan; `xarch check --strict` holds each part's imports and libraries (Finding 6) |
| `test_checkpoints_never_commits_or_opens_a_transaction:120` | left | | a source scan; that no method commits is proved by the `in_transaction` and observer assertions of `T::test_insert_checkpoint_numbers_rows_per_card_and_writes_a_floor_only_when_given`, `T::test_insert_checkpoint_leaves_a_refused_row_for_the_caller_to_roll_back`, `T::test_checkpoint_readers` and by `T::test_a_write_outside_a_callers_block_leaves_no_row` (Finding 6) |
| `test_no_caller_reaches_a_checkpoints_name_through_the_store_package:144` | left | | a source scan of `am`'s callers; `unlit` has no `store` package (Finding 6) |
| `test_insert_checkpoint_numbers_rows_per_card_and_writes_a_floor_only_when_given:191` | reshaped | `T::test_insert_checkpoint_numbers_rows_per_card_and_writes_a_floor_only_when_given` | the observer is a second `SqliteClient` on the file; the writer runs inside one `connect()` block |
| `test_insert_checkpoint_leaves_a_refused_row_for_the_caller_to_roll_back:239` | reshaped | `T::test_insert_checkpoint_leaves_a_refused_row_for_the_caller_to_roll_back` | rows `unknown-reason`, `negative-floor`; the message is matched (`CHECK constraint failed`); `am`'s comment on the floor's refusal is the `negative-floor` row's `in_transaction` assertion |
| `test_checkpoint_readers_match_the_store_methods:278` | reshaped | `T::test_checkpoint_readers`, `S::test_the_store_readers_answer_as_the_adapters` | the `Store.*` half is `S`'s: each store reader equals the `DbCheckpoints` reader over the same rows, read through an observer client (Finding 4) |
| `test_insert_checkpoint_writes_project_id_on_checkpoint_and_floor:302` | moved | `T::test_insert_checkpoint_writes_project_id_on_checkpoint_and_floor` | written under the second project, `Q`, so a hard-coded 1 would fail |

## Added

- `D::test_the_values_are_frozen`: rows `turn-floor`, `checkpoint`; assigning the first field raises
  `FrozenInstanceError`.
- `D::test_a_checkpoint_has_no_floor_unless_given_and_equal_fields_are_equal`.
- `T::test_insert_checkpoint_returns_the_decoded_agent_not_the_callers_dict`.
- `T::test_seq_counts_per_run_and_card`.
- `T::test_insert_checkpoint_refuses_a_project_with_no_row`: Finding 3.
- `T::test_a_write_outside_a_callers_block_leaves_no_row`: alone, a write is rolled back (Finding 2).
- `T::test_the_readers_return_none_or_nothing_for_an_unknown_card_or_run`.
- `T::test_latest_checkpoint_carries_its_floor`.
- `T::test_checkpoint_cards_lists_each_card_and_workflow_once_in_order`.
- `T::test_latest_open_checkpoint_is_none_once_the_cards_newest_row_is_done`: the newest row decides across runs and
  workflows.
- `T::test_latest_open_checkpoint_is_none_when_the_newest_row_is_in_a_canceled_run`: rows `canceled`, `cancelled`
  (Finding 5).
- `T::test_latest_open_checkpoint_skips_rows_of_a_canceled_run`: rows `canceled`, `cancelled` (Finding 5).
- `T::test_latest_open_checkpoint_orders_by_saved_at_then_seq`: rows `saved-at-wins`, `seq-breaks-a-tie`.
- `T::test_insert_checkpoint_refuses_an_agent_json_cannot_encode_and_writes_nothing`: `TypeError` before any SQL.
- `T::test_a_saved_at_with_an_offset_and_a_nested_agent_read_back_as_saved`.
- `T::test_the_readers_read_through_a_given_connection`: rows `latest_checkpoint`, `latest_turn_checkpoint`,
  `latest_open_checkpoint`, `checkpoint_cards`; the given connection answers, the client's file is never created,
  and the given connection is left with no transaction open.
