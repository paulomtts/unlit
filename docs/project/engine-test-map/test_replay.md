# Test map: `am` `tests/store/test_replay.py`

Source: `am` at `74cc2a0`, `tests/store/test_replay.py`. Card `9273e8a7`.

## Findings

1. `am`'s `tests/store/test_replay.py` proves no replay behaviour: in `am` that is proved by `tests/test_store.py`
   (`:705`, `:716`, `:1950`, `:4309`, `:5826-:5990`, the `replay_events` group from `:5259`), through `Store`, which is
   not brought over. This card proves `replay` and `diverging` directly (`T`, all 19 tests); the `test_store.py` rows
   themselves belong to the card that brings over `store/writer.py` and its map. Flagged for the maintainer.
   The `test_store.py` rows are mapped in [test_store.md](test_store.md) by card `599ac420`. Closed by card `599ac420`.
2. `replay` and `diverging` are pure, yet sit in `adapters/`: they build `runs`' records, and in `runstore` only
   `adapters/` may import another module's `contract/`. The adapter litmus says a business rule belongs in `domain/`;
   the design's alternative (design §6 l. 148, l. 150-152: run records that more than one module names go to
   `kernel/`) would move `runs`' records and is the maintainer's call. Milestone 2, the maintainer's call.
3. No production code uses `RunReplay` yet (in `am` its callers are `store/writer.py`'s `rebuild_from_events` and
   `replay_events`, and `cli.py`'s `status`); it has no port, and the card that first uses it adds one. Card `599ac420` made `DbRunStore` its first user
   (`rebuild_from_events`, `replay_events`); no application code uses it, so still no port. None, by
   design.
4. `_NODE_MODELS` lost its `pydantic.BaseModel` annotation, because the adapter may not import `pydantic`; a
   `ValidationError` still propagates and the tests catch it as `ValueError`. None, by design.
5. A non-node line (`lease_acquired`, `control_requested`, ...) handed to `replay` is read as an attempt line, and
   `diverging` raises what `replay` raises; callers must filter by `NODE_KINDS`, as `am`'s writer does. Carried as it
   is: `DbRunStore` filters through `DbEvents.run_lines` before `replay`
   (`test_db_run_store.py::test_a_run_with_no_node_event_cannot_be_rebuilt_or_replayed`, `test_db_run_store.py::test_replay_and_rebuild_skip_events_of_another_kind`).
   Closed by card `599ac420`.
6. `ProjectionDivergedError`'s message names `rebuild_from_events(..., force=True)`, which `DbRunStore` has
   (`test_db_run_store.py::test_rebuild_refuses_a_foreign_projection_value_and_touches_no_row`,
   `test_db_run_store.py::test_rebuild_with_force_overwrites_a_foreign_value`). Closed by card `599ac420`.
7. Four source-scan tests are left; `xarch check --strict` holds what they held, and the `cli.py` seam goes with the
   `status` read side. None, by design.
8. In `am`, `replay` folded any line that was not a run, story, subtask or phase upsert as an attempt; its callers
    pass only `NODE_KINDS` lines, so no recorded output depended on it. `unlit`'s `replay` and `diverging` now skip a
    line outside `NODE_KINDS` (`lease_acquired`, `control_handled`, and the rest), so a caller that passes every event
    of a run gets the same tree. Closed by `test_replay_skips_the_events_that_are_not_nodes_of_the_tree` and
    `test_diverging_skips_the_events_that_are_not_nodes_of_the_tree`; see
    [engine-deviations.md](../engine-deviations.md).

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `Mismatch`, `MismatchKind` | `unlit/modules/runstore/domain/mismatch.py` |
| `ProjectionDivergedError` | `unlit/modules/runstore/domain/errors.py` |
| `_describe_node` | a private static method of `ProjectionDivergedError` |
| `replay`, `diverging` | methods of `RunReplay()` in `unlit/modules/runstore/adapters/run_replay.py` (Finding 2) |
| `_RETIRED_ATTEMPT_KEYS`, `_current_attempt_payload`, `_upsert`, `_find`, `_NodeKey`, `_RUN_KEY`, `_NODE_MODELS`, `_LEVELS`, `_coords`, `_child_key`, `_line_node`, `_journaled_statuses`, `_walk` | private to `unlit/modules/runstore/adapters/run_replay.py` |
| `models.Run`, `StoryRun`, `SubtaskRun`, `PhaseRun`, `Attempt` | `unlit.modules.runs.contract` (card `bf3ca092`) |
| `store_journal.JournalLine` | `unlit/modules/runstore/domain/journal.py` |
| `store_journal.JournalError` | `unlit/modules/runstore/domain/errors.py` |
| `_REPO`, `_REPLAY_NAMES`, `_THROUGH_THE_PACKAGE` | left with their tests |

## Tests

`M` is `tests/modules/runstore/domain/test_mismatch.py`, `E` is `tests/modules/runstore/domain/test_errors.py`, `T` is
`tests/modules/runstore/adapters/test_run_replay.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_replay_is_a_leaf_module_of_the_store_package:46` | reshaped | `M::test_a_mismatch_has_its_five_fields_in_order`, `M::test_a_mismatch_is_stale_or_foreign`, `E::test_the_projection_diverged_error_keeps_its_run_and_mismatches_and_is_no_journal_error` | `RuntimeError` not `JournalError`, the two kinds, the field order; the `__module__` half is placement, which `xarch check --strict` holds |
| `test_the_store_package_does_not_re_export_replay_names:67` | left | | `unlit` has no `store` package; nothing re-exports these names, and `xarch check --strict` holds what each part may import (Finding 7) |
| `test_replay_imports_only_the_stdlib_pydantic_models_and_the_journal:75` | left | | a source scan of imports; `xarch check --strict` holds the adapter's imports (no `pydantic`, `runs` only through its `contract/`) (Finding 7) |
| `test_no_caller_reaches_a_replay_name_through_the_store_package:116` | left | | a source scan of `am`'s callers; held by `xarch check --strict` (Findings 3, 7) |
| `test_status_integrity_calls_diverging_through_the_replay_module:143` | left | | guards `am`'s `cli.py` patch seam; `unlit` tests do not patch module names (Finding 7) |

## Added

- `M::test_a_mismatch_is_frozen_and_equal_by_fields`.
- `E::test_the_projection_diverged_error_names_each_foreign_value`: one table, `run-status`, `shape-and-status`, `none`.
- `T::test_replay_folds_a_journaled_tree_back`.
- `T::test_replay_reads_lines_in_seq_order`: reversed, as a generator.
- `T::test_a_later_upsert_replaces_its_node_and_keeps_its_children`: one table, `run`, `story`, `subtask`, `phase`.
- `T::test_a_later_attempt_upsert_replaces_the_whole_attempt`.
- `T::test_replay_refuses_a_journal_with_no_head`: one table, `empty`, `story-first`.
- `T::test_replay_refuses_a_line_naming_a_node_no_earlier_line_created`: one table, `story`, `subtask`, `phase`,
  `phase-before-its-subtask`.
- `T::test_an_attempt_sheds_the_retired_usage_keys_whatever_their_values`: `am:tests/test_store.py:705`'s behaviour
  (Finding 1); one table, `null`, `numbers`, `one-key`.
- `T::test_replay_refuses_an_unknown_key`: one table, `attempt-other-key`, `run-retired-key`, `story-retired-key`.
- `T::test_replay_reads_the_legacy_cancelled_spelling`: `am:tests/test_store.py:4309`'s replay half (Finding 1).
- `T::test_diverging_finds_nothing_when_the_projection_is_the_replayed_tree`.
- `T::test_diverging_reports_a_status_as_stale_or_foreign_at_every_level`: one table, each level × `stale`/`foreign`.
- `T::test_a_status_set_back_to_an_earlier_journaled_value_is_stale`: `am:tests/test_store.py:5971`'s behaviour
  (Finding 1).
- `T::test_a_status_only_another_node_was_journaled_at_is_foreign`: a journaled status counts for its own node only.
- `T::test_diverging_reports_a_missing_node_once_and_not_its_descendants`: one table, `journal-only`, `projection-only`.
- `T::test_diverging_lists_mismatches_in_tree_walk_order`.
- `T::test_diverging_treats_the_two_cancel_spellings_as_equal`: `am:tests/test_store.py:5912`'s behaviour (Finding 1);
  one table, `journal-legacy`, `projection-legacy`.
- `T::test_diverging_over_lines_with_the_retired_usage_keys`: `am:tests/test_store.py:716`'s behaviour (Finding 1); one
  table, `agrees`, `set-back`.
- `T::test_diverging_mutates_neither_side_and_reads_a_one_shot_iterator`.
- `T::test_diverging_lets_replays_errors_through`: one table, `no-lines`, `unknown-key`.
