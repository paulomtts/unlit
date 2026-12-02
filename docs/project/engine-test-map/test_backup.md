# Test map: `am` `tests/store/test_backup.py`

Source: `am` at `74cc2a0`, `tests/store/test_backup.py`. Card `c9e05028`.

## Findings

1. The text speaks as `unlit` and names the file it copies. Three places differ from `am`: the refusal message starts
   `unlit backup refused`; the `--out` help names `unlit-<UTC stamp>.db`; the command's docstring and the error's
   docstring name `runs.db` where `am` names `am.db`. A word-for-word `am` → `unlit` swap would name `unlit.db`, the
   board's database, which is not the file copied (design l. 144). `contract_backup.json` keeps `am`'s text, and story
   S6's outside proof maps it. Milestone 2, the maintainer's call.
2. The default file is `backups/unlit-<stamp>.db` ([test_paths.md](test_paths.md#findings) Finding 3). None, by design.
3. `:213`'s unmigrated machine has no `unlit` counterpart: no legacy database is brought over (design l. 100-101). The
   property it proves, that a backup never opens through `open_db` and so never refuses a schema, is
   `R::test_a_database_of_any_schema_is_copied_as_it_is` on a foreign table and on a newer `user_version`. None, by
   design.
4. `:359` proves `am`'s README procedure "Backing up and restoring `am.db`". `R::test_the_documented_restore_keeps_store_id_and_rolls_head_back`
   proves the same property on `runs.db`, but `unlit` has no written restore procedure yet, and none is in this card.
   Milestone 2, the maintainer's call.
5. `am` monkeypatched `store_db.open_reader` (`:159`, `:280`). Here a test-local `RunsDatabase` subclass, whose
   `open_reader` fails after one page or writes at the target first, is handed to the adapter. None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `backup` | the checks and refusals: `unlit/modules/runstore/adapters/sqlite_backups.py`: `SqliteBackups.take`, behind the port `Backups` |
| `_copy`, `_sidecars`, `_SIDECARS`, the temporary-file and link steps | `unlit/infra/sql/backup.py`: `copy_database` |
| `.absolute()` | `unlit/infra/files.py`: `LocalFiles.absolute` |
| `BackupResult` | `unlit/modules/runstore/domain/backup_copy.py`: `BackupCopy` (the contract's union is `BackupResult`) |
| `BackupRefusedError`, `BackupRefusal` | `unlit/modules/runstore/domain/errors.py` |
| `paths.db_path` | `StoreLayout.db_path` |
| `paths.default_backup_path` | `LocalRunTree.default_backup_path` (already mapped in [test_paths.md](test_paths.md)) |
| `store_db.open_reader` | `RunsDatabase.open_reader` |

## Tests

Abbreviations: `E` is `tests/modules/runstore/domain/test_errors.py`; `R` is
`tests/modules/runstore/adapters/test_sqlite_backups.py`; `X` is `tests/acceptance/test_backup.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_backup_copies_every_event_and_reports_path_and_size:69` | reshaped | `R::test_the_copy_holds_every_event_and_reports_path_and_size` | rows written with `DbEvents` |
| `test_backup_under_a_concurrent_writer_is_a_consistent_prefix:83` | reshaped | `R::test_under_a_concurrent_writer_the_copy_is_a_consistent_prefix` | the writer thread uses its own connection of the client |
| `test_backup_contains_rows_still_in_the_wal:124` | reshaped | `R::test_the_copy_holds_rows_still_in_the_wal` | |
| `test_backup_of_a_settled_database:141` | reshaped | `R::test_a_settled_database_is_copied` | |
| `test_backup_that_fails_while_copying_leaves_no_temporary_file:159` | reshaped | `R::test_a_copy_that_fails_leaves_no_temporary_file` | Finding 5 |
| `test_backup_resolves_a_relative_target_against_the_current_directory:192` | reshaped | `R::test_the_target_is_made_absolute_and_symlinks_are_not_followed` | row `relative`: the path is built with `os.path.relpath`, never by changing folder |
| `test_default_target_is_stamped_under_backups:204` | reshaped | `R::test_the_default_target_is_stamped_under_backups` | `unlit-<stamp>.db` (Finding 2) |
| `test_backup_does_not_refuse_an_unmigrated_machine:213` | reshaped | `R::test_a_database_of_any_schema_is_copied_as_it_is` | row `foreign-table` (Finding 3) |
| `test_backup_refuses_an_existing_target_and_leaves_it_untouched:235` | reshaped | `R::test_refusals` | row `existing-target` |
| `test_backup_refuses_a_dangling_symlink_as_target:254` | reshaped | `R::test_refusals` | row `dangling-symlink` |
| `test_backup_refuses_am_db_itself_as_target:266` | reshaped | `R::test_refusals` | row `runs-db-itself` |
| `test_backup_refuses_a_target_created_while_copying:280` | reshaped | `R::test_a_target_created_while_copying_is_refused` | Finding 5 |
| `test_backup_refuses_when_there_is_no_database_and_creates_nothing:300` | reshaped | `R::test_refusals`, `X::test_backup` | rows `no-database-explicit`, `no-database-default`, `no-database-missing-out-dir`; row `no-database` |
| `test_backup_refuses_a_missing_target_directory:324` | reshaped | `R::test_refusals` | row `missing-target-dir` |
| `test_backup_refuses_a_target_directory_that_is_a_file:335` | reshaped | `R::test_refusals` | row `target-dir-is-a-file` |
| `test_a_second_default_backup_in_the_same_second_is_refused:346` | reshaped | `R::test_refusals` | row `second-default-same-second` |
| `test_documented_restore_keeps_store_id_and_rolls_head_back:359` | reshaped | `R::test_the_documented_restore_keeps_store_id_and_rolls_head_back` | on `runs.db` (Finding 4) |
| — | added | `R::test_the_target_is_made_absolute_and_symlinks_are_not_followed` | row `dotdot-kept`: a `..` is kept in the reported path |
| — | added | `R::test_the_target_is_made_absolute_and_symlinks_are_not_followed` | row `through-a-symlinked-folder`: the reported path keeps the link's name |
| — | added | `R::test_a_database_of_any_schema_is_copied_as_it_is` | row `newer-schema`: a `user_version` above `SCHEMA_VERSION` is copied, not refused |
| — | added | `E::test_backup_refused_names_its_reason_and_path` | the message, `reason` and `path` of each refusal |
