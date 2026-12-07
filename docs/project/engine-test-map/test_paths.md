# Test map: `am` `tests/test_paths.py`

Source: `am` at `74cc2a0`, `tests/test_paths.py`. Card `182836c9`.

## Findings

1. `project_digest` no longer resolves its argument: its callers must pass a resolved path (for example from
   `LocalFiles.real_path`). `harness`'s `ProcessLocks.lock` resolves the root through `LocalFiles.real_path` first,
   pinned by `test_one_object_per_real_path` and `test_a_relative_spelling_names_the_same_file` of
   `tests/modules/harness/adapters/test_process_lock.py` (card `1d7a9b7a`), and the board log is named for the
   repository a symlinked `--repo-dir` links to, run as its own process by
   `tests/acceptance/test_engine_commands.py::test_a_board_log_of_a_symlinked_repo_dir_is_named_for_the_repository_it_links_to`.
   None, by design (both callers are proved).
2. `_runstore` in `unlit/bootstrap/app.py:251-343` builds `StoreLayout(settings.data_dir)` and opens `runs.db`
   there, the folder where `unlit.db` is opened (`app.py:103`). `tests/acceptance/test_status.py::test_status` row
   `newer-runs-db` seeds `data/unlit/runs.db` and the built app refuses that very file, so `runs.db` beside
   `unlit.db` is proved through the real wiring. Closed by card `67137ec6`; the same as
   [test_db.md](test_db.md) Finding 5.
3. The data folder is `unlit`, not `agent-manager`, and the default backup is `backups/unlit-<stamp>.db`, not
   `am-<stamp>.db`. Milestone 0's `contract_backup.json` shows the `am` names; the milestone-2 outside proof (design
   l. 172) must map them. None, by design (design l. 112-116).
4. `highest_attempt` creates the run's folder and counts a plain file as an attempt, while `recorded_attempts` does
   neither. Closed by `6e3be04`: `highest_attempt` now counts what `recorded_attempts` lists and creates nothing
   (`test_highest_attempt`, `test_highest_attempt_does_not_count_a_plain_file_in_an_attempts_place`), a deviation from
   `am`; see [engine-deviations.md](../engine-deviations.md).
5. A naive `now` given to `backup_path` is read as local time. A naive `now` is read as UTC under three local zones
   (`test_a_naive_time_is_read_as_utc_in_any_local_zone`). Closed by `a375939`: it is read as UTC; see
   [engine-deviations.md](../engine-deviations.md).
6. `data_dir()` has no `unlit` function: its environment half is `Settings`, its folder-making half is in each
   `LocalRunTree` method that creates. None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `paths.data_path` (environment read) | `unlit/bootstrap/settings.py`: `Settings.from_env(...).data_dir` (already there) |
| `paths.data_dir` (mkdir) | folded into each `LocalRunTree` method that creates a folder |
| `paths.db_path` | `unlit/modules/runstore/domain/store_layout.py`: `StoreLayout.db_path` (`<data dir>/runs.db`) |
| `paths.default_backup_path` | `StoreLayout.backup_path` (the path) and `unlit/modules/runstore/adapters/local_run_tree.py`: `LocalRunTree.default_backup_path` (creates `backups`) |
| `paths.project_digest` | `unlit/kernel/logic/project_digest.py`: `project_digest` (no longer resolves) |
| `paths.run_dir` | `LocalRunTree.run_dir`; its location `StoreLayout.run_path` |
| `paths.attempt_dir` | `LocalRunTree.attempt_dir` |
| `paths.attempt_path` | `StoreLayout.attempt_path` |
| `paths.highest_attempt`, `recorded_attempts`, `list_run_ids` | `LocalRunTree` methods of the same names |
| `paths._projects_dir`, `project_db_path`, `project_db_location`, `legacy_project_dbs` | left: the legacy per-project databases, read only by `migrate`, not brought over (design l. 100-101) |
| `paths.project_lock_path` | `harness`'s `ProcessLocks.lock` (`unlit/modules/harness/adapters/process_lock.py`), the folder `<data dir>/locks/` (card `1d7a9b7a`) |
| `paths.boards_dir` | `StoreLayout.boards_path` names it; `runstore`'s use case `OpenBoardsFolder` (`StoreFoldersService.boards_folder`, `LocalRunTree.make`) makes it (card `780ba591`) |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_data_dir_uses_xdg_data_home:10` | reshaped | `tests/acceptance/test_settings.py::test_the_data_folder[the data folder is under XDG_DATA_HOME]`, `tests/modules/runstore/adapters/test_local_run_tree.py::test_run_dir_creates_the_run_folder_under_the_data_folder` | the environment half is `Settings`; the folder is made by the first `LocalRunTree` method that creates |
| `test_data_dir_defaults_to_home_local_share:17` | reshaped | `tests/acceptance/test_settings.py::test_the_data_folder[without XDG_DATA_HOME the data folder is under HOME]`, `tests/modules/runstore/adapters/test_local_run_tree.py::test_run_dir_creates_the_run_folder_under_the_data_folder` | as above |
| `test_data_dir_treats_empty_xdg_data_home_as_unset:25` | reshaped | `tests/acceptance/test_settings.py::test_the_data_folder[an empty XDG_DATA_HOME counts as unset]`, `tests/modules/runstore/adapters/test_local_run_tree.py::test_run_dir_creates_the_run_folder_under_the_data_folder` | as above |
| `test_data_dir_is_idempotent:33` | reshaped | `tests/modules/runstore/adapters/test_local_run_tree.py::test_run_dir_is_idempotent_and_keeps_what_is_inside` | |
| `test_data_dir_raises_key_error_when_home_and_xdg_are_unset:41` | reshaped | `tests/acceptance/test_settings.py::test_without_a_data_folder_the_settings_fail_on_home` | |
| `test_data_dir_propagates_oserror_when_a_file_is_in_the_way:48` | reshaped | `tests/modules/runstore/adapters/test_local_run_tree.py::test_a_file_where_a_folder_must_be_raises_oserror` | its first row |
| `test_project_db_path_is_deterministic_per_root:55` | left | | legacy per-project database, read only by `migrate`, not brought over (design l. 100-101) |
| `test_project_db_path_differs_per_root:67` | left | | as above |
| `test_project_db_path_resolves_relative_spelling:77` | left | | as above |
| `test_project_db_path_resolves_symlinked_spelling:89` | left | | as above |
| `test_project_db_path_digest_is_sha256_of_resolved_root:99` | left | | as above; the digest half is proved by `tests/kernel/logic/test_project_digest.py` |
| `test_project_db_path_digest_matches_a_fixed_vector:109` | left | | as above; the digest half is proved by `tests/kernel/logic/test_project_digest.py::test_project_digest_matches_a_fixed_vector` |
| `test_project_db_path_accepts_a_root_that_does_not_exist:119` | left | | as above |
| `test_project_lock_path_sits_beside_the_project_db:129` | reshaped | `tests/modules/harness/adapters/test_process_lock.py::test_one_object_per_real_path`, `tests/modules/harness/adapters/test_process_lock.py::test_the_lock_file_is_under_the_data_folder_not_the_repository` | the name `<digest>.board.lock`; the folder is `<data dir>/locks/`, there is no project database beside it ([test_locks.md](test_locks.md) Finding 2) |
| `test_project_lock_path_creates_the_projects_dir_but_not_the_file:141` | reshaped | `tests/modules/harness/adapters/test_process_lock.py::test_lock_makes_the_folder_but_not_the_file` | |
| `test_project_lock_path_differs_per_name_and_per_root:155` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_the_file_differs_per_name_and_per_root` | |
| `test_project_lock_path_resolves_relative_and_symlinked_spelling:173` | reshaped | `tests/modules/harness/adapters/test_process_lock.py::test_one_object_per_real_path`, `tests/modules/harness/adapters/test_process_lock.py::test_a_relative_spelling_names_the_same_file` | |
| `test_project_lock_path_digest_matches_a_fixed_vector:189` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_the_file_name_matches_a_fixed_vector` | the vector carried |
| `test_project_lock_path_never_lands_inside_the_repository:199` | reshaped | `tests/modules/harness/adapters/test_process_lock.py::test_the_lock_file_is_under_the_data_folder_not_the_repository` | no `chdir` |
| `test_run_dir_is_under_data_dir_and_exists:211` | moved | `tests/modules/runstore/adapters/test_local_run_tree.py::test_run_dir_creates_the_run_folder_under_the_data_folder` | |
| `test_run_dir_is_idempotent:218` | moved | `tests/modules/runstore/adapters/test_local_run_tree.py::test_run_dir_is_idempotent_and_keeps_what_is_inside` | |
| `test_project_digest_is_the_project_db_stem_and_64_hex:227` | left | `tests/kernel/logic/test_project_digest.py::test_the_digest_is_64_lowercase_hex` | the 64-hex half is proved; the stem half names `project_db_path`, legacy |
| `test_project_digest_matches_a_fixed_vector:239` | carried | `tests/kernel/logic/test_project_digest.py::test_project_digest_matches_a_fixed_vector` | |
| `test_boards_dir_is_under_data_dir_and_exists:245` | reshaped | `tests/modules/runstore/application/test_open_boards_folder.py::test_open_boards_folder_result[opened]`, `tests/modules/runstore/domain/test_store_layout.py::test_the_store_files_are_named_under_the_data_folder[the boards folder is boards in the data folder]`, `tests/modules/runstore/adapters/test_local_run_tree.py::test_make_creates_the_folder_and_its_parents_and_keeps_what_is_inside` | card `780ba591`: the layout names the folder, the use case makes it |
| `test_boards_dir_is_idempotent_and_keeps_what_is_inside:254` | reshaped | `tests/modules/runstore/adapters/test_local_run_tree.py::test_make_creates_the_folder_and_its_parents_and_keeps_what_is_inside` | card `780ba591` |
| `test_attempt_dir_layout:265` | reshaped | `tests/modules/runstore/adapters/test_local_run_tree.py::test_attempt_dir_creates_the_attempt_folder_the_layout_names`, `tests/modules/runstore/domain/test_store_layout.py::test_the_store_files_are_named_under_the_data_folder` | |
| `test_attempt_dir_separates_attempts_and_phases:274` | reshaped | `tests/modules/runstore/domain/test_store_layout.py::test_attempts_and_phases_are_siblings_under_the_card` | |
| `test_run_tree_never_lands_inside_a_worktree:286` | reshaped | `tests/modules/runstore/adapters/test_local_run_tree.py::test_the_run_tree_stays_under_the_data_folder` | no `chdir`: `unlit` reads no current folder |
| `test_attempt_dir_renders_attempt_as_plain_decimal:302` | reshaped | `tests/modules/runstore/domain/test_store_layout.py::test_an_attempt_is_rendered_as_plain_decimal` | |
| `test_highest_attempt_is_zero_and_creates_nothing_for_a_missing_card:317` | reshaped | `tests/modules/runstore/adapters/test_local_run_tree.py::test_highest_attempt` | row "a missing card has no attempt and its folder is not made" |
| `test_highest_attempt_is_zero_when_no_directory_matches_the_phase:327` | reshaped | `tests/modules/runstore/adapters/test_local_run_tree.py::test_highest_attempt` | row "another phase's attempt is not counted" |
| `test_highest_attempt_is_the_highest_consecutive_attempt_of_its_phase:339` | reshaped | `tests/modules/runstore/adapters/test_local_run_tree.py::test_highest_attempt` | the two rows over three implement and five review attempts |
| `test_highest_attempt_stops_at_the_first_gap:353` | reshaped | `tests/modules/runstore/adapters/test_local_run_tree.py::test_highest_attempt` | row "the count stops at the first gap" |
| `test_list_run_ids_lists_only_directories_sorted:362` | moved | `tests/modules/runstore/adapters/test_local_run_tree.py::test_list_run_ids_lists_only_folders_sorted` | |
| `test_list_run_ids_is_empty_and_creates_nothing_without_a_runs_directory:374` | reshaped | `tests/modules/runstore/adapters/test_local_run_tree.py::test_list_run_ids_is_empty_and_creates_nothing` | its first row |
| `test_attempt_path_names_the_attempt_dir_location_without_creating_it:383` | reshaped | `tests/modules/runstore/adapters/test_local_run_tree.py::test_attempt_dir_creates_the_attempt_folder_the_layout_names`, `tests/modules/runstore/adapters/test_local_run_tree.py::test_the_layout_names_paths_without_creating_anything` | |
| `test_recorded_attempts_is_empty_and_creates_nothing_for_a_missing_run:395` | reshaped | `tests/modules/runstore/adapters/test_local_run_tree.py::test_recorded_attempts` | row "a missing run has no attempts and nothing is made" |
| `test_recorded_attempts_lists_the_contiguous_attempts_and_creates_nothing:404` | reshaped | `tests/modules/runstore/adapters/test_local_run_tree.py::test_recorded_attempts` | the two rows over `verify.1-3` and `implement.1` |
| `test_recorded_attempts_stops_at_the_first_gap:419` | reshaped | `tests/modules/runstore/adapters/test_local_run_tree.py::test_recorded_attempts` | row "the list stops at the first gap" |
| `test_recorded_attempts_ignores_a_plain_file_in_an_attempts_place:427` | reshaped | `tests/modules/runstore/adapters/test_local_run_tree.py::test_recorded_attempts` | row "a plain file in an attempt's place is not an attempt" |
| `test_data_path_is_where_data_dir_lives_and_creates_nothing:438` | reshaped | `tests/modules/runstore/adapters/test_local_run_tree.py::test_the_layout_names_paths_without_creating_anything`, `tests/acceptance/test_settings.py::test_building_the_settings_and_the_app_creates_nothing` | |
| `test_project_db_location_matches_project_db_path_and_creates_nothing:448` | left | | legacy per-project database, read only by `migrate`, not brought over (design l. 100-101) |
| `test_attempt_path_and_list_run_ids_create_no_data_dir:461` | moved | `tests/modules/runstore/adapters/test_local_run_tree.py::test_reading_the_tree_creates_no_data_folder` | its first row |
| `test_db_path_uses_xdg_data_home:471` | reshaped | `tests/modules/runstore/domain/test_store_layout.py::test_the_store_files_are_named_under_the_data_folder`, `tests/acceptance/test_settings.py::test_the_data_folder[the data folder is under XDG_DATA_HOME]` | `runs.db` in the data folder; the folder from `Settings` |
| `test_db_path_defaults_to_home_local_share:477` | reshaped | `tests/modules/runstore/domain/test_store_layout.py::test_the_store_files_are_named_under_the_data_folder`, `tests/acceptance/test_settings.py::test_the_data_folder[without XDG_DATA_HOME the data folder is under HOME]` | as above |
| `test_db_path_treats_empty_xdg_data_home_as_unset:484` | reshaped | `tests/modules/runstore/domain/test_store_layout.py::test_the_store_files_are_named_under_the_data_folder`, `tests/acceptance/test_settings.py::test_the_data_folder[an empty XDG_DATA_HOME counts as unset]` | as above |
| `test_db_path_creates_nothing:491` | reshaped | `tests/modules/runstore/adapters/test_local_run_tree.py::test_the_layout_names_paths_without_creating_anything` | |
| `test_db_path_raises_key_error_when_home_and_xdg_are_unset:499` | reshaped | `tests/modules/runstore/domain/test_store_layout.py::test_the_store_files_are_named_under_the_data_folder`, `tests/acceptance/test_settings.py::test_without_a_data_folder_the_settings_fail_on_home` | |
| `test_legacy_project_dbs_is_empty_and_creates_nothing_without_a_projects_directory:506` | left | | `legacy_project_dbs` serves `migrate`, not brought over (design l. 100-101) |
| `test_legacy_project_dbs_lists_only_db_files_sorted:516` | left | | as above |
| `test_legacy_project_dbs_keeps_a_db_whose_stem_is_not_a_digest:539` | left | | as above |
| `test_legacy_project_dbs_is_empty_when_projects_is_a_file:550` | left | | as above |
| `test_legacy_project_dbs_is_empty_when_the_data_dir_is_a_file:560` | left | | as above |
| `test_legacy_project_dbs_skips_a_dangling_symlink:568` | left | | as above |
| `test_legacy_project_dbs_follows_xdg_data_home_at_call_time:577` | left | | as above |
| `test_default_backup_path_is_stamped_under_data_dir_backups:591` | reshaped | `tests/modules/runstore/adapters/test_local_run_tree.py::test_default_backup_path_creates_backups_but_not_the_file`, `tests/modules/runstore/domain/test_store_layout.py::test_the_backup_is_stamped_in_utc` | `unlit-<stamp>.db`, not `am-<stamp>.db` (Finding 3) |
| `test_default_backup_path_stamps_in_utc:603` | reshaped | `tests/modules/runstore/domain/test_store_layout.py::test_the_backup_is_stamped_in_utc` | row "a time in another zone is stamped in UTC" |
| — | added | `tests/kernel/logic/test_project_digest.py::test_the_digest_hashes_the_path_as_given` | pins Finding 1: the digest does not resolve |
| — | added | `tests/modules/runstore/adapters/test_local_run_tree.py::test_highest_attempt_does_not_count_a_plain_file_in_an_attempts_place` | pins the fix of Finding 4 (since `6e3be04`) |
| — | added | `tests/modules/runstore/adapters/test_local_run_tree.py::test_a_file_where_a_folder_must_be_raises_oserror` | rows 2-5: `default_backup_path`, `attempt_dir`, `highest_attempt` with a data folder that is a file, and `attempt_dir` with a card folder that is a file |
| — | added | `tests/modules/runstore/adapters/test_local_run_tree.py::test_list_run_ids_is_empty_and_creates_nothing` | its second row, a data folder that is a file; also the second row of `test_reading_the_tree_creates_no_data_folder` |
