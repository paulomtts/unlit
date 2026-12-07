# Test map: `am` `tests/test_detach.py`

Source: `am` at `74cc2a0`, `tests/test_detach.py`. Card `780ba591`.

## Findings

1. Nothing calls the detach use cases yet: the `--detach` hand-off, the lease hand-off, the board stem
   (`<stamp>-<project digest>`) and the `BoardLogExistsError` message built from `BoardLogTaken` live in `am`'s
   `cli.py` (`hand_off_to_child`, `run_detached_child`) and `orchestrate.py` (`detach_board`, `_detach_recorded`).
   `runs` carries them now: `HandOffService` (`test_hand_off_service.py`), `DetachRunService`
   (`test_detach_run_service.py`), `DetachBoardService` (`test_detach_board_service.py`) and `board_stem`
   (`test_board_stem.py`); `BoardLogTaken` answered as `BoardLogExistsError` is the adapter `HarnessRunDetacher`'s,
   [test_orchestrate.md, Finding 49](test_orchestrate.md#findings). Closed by card `bfe79a91`.
2. `am`'s caller rule "no sqlite connection and no heartbeat thread is alive at the fork" is a docstring obligation on
   the port `Detacher`, unchecked. `HandOffService.hand_off` is called only after the hold handed the lease off and
   closed its records (`test_hand_off_service.py::test_the_child_is_detached_only_after_the_hold_is_closed_then_pointed_at_then_let_go`).
   Closed by card `bfe79a91`.
3. The bootstrap wiring of `HarnessController`'s detach use cases to `runstore` has no test: the acceptance tier runs
   a command, and no command calls them yet. Closed by card `67fd98f3`:
   `tests/acceptance/test_composition.py::test_a_detached_runs_log_lands_in_runstores_run_folder`.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `RUN_LOG_NAME`, `REPORT_NAME`, `BOARD_LOG_SUFFIX`, `BOARD_REPORT_SUFFIX` | `unlit/modules/harness/application/logic/detach_files.py`, with `run_files`, `board_files` and `report_text` |
| `FILE_MODE` | `unlit/modules/harness/adapters/local_detach_files.py` |
| `_GO`, `_child`, `_redirect` | `unlit/infra/process_fork.py`, behind `fork_session` |
| `Spawned` | `unlit/modules/harness/domain/published.py`, re-exported by `harness`'s `contract` |
| `Detacher` (a type alias) | the port `Detacher` (`application/ports/detacher.py`) |
| `create_run_log` | the use case `OpenRunLog` (`DetachService.open_run_log`, `DetachFiles.open_log(exclusive=False)`) |
| `create_board_log`, `board_report_path` | the use case `OpenBoardLog` (`DetachService.open_board_log`): `am` always calls the two together, and the report path is `LogOpened.report` |
| `write_report`, `write_board_report`, `_write_atomically` | the use case `WriteReport` (`DetachService.write_report`, `DetachFiles.replace_whole`), `unlit/infra/private_files.py`'s `replace_private` |
| `fork_detacher` | the use case `Detach` (`DetachService.detach`), the adapter `ForkDetacher`, `unlit/infra/process_fork.py`'s `fork_session` |
| `paths.run_dir`, `paths.boards_dir` (as `detach` uses them) | `runstore`'s `OpenRunFolder` and `OpenBoardsFolder`, reached through the port `RunFolders` and the adapter `RunstoreRunFolders` |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_create_run_log_makes_an_empty_0600_file_in_the_run_directory:34` | reshaped | `tests/modules/harness/adapters/test_local_detach_files.py::test_open_log_makes_an_empty_0600_file`, `tests/modules/harness/application/test_open_run_log.py::test_open_run_log_result[opened]` | the file on disk, and the path in the run's folder |
| `test_create_run_log_is_0600_whatever_the_umask_or_an_existing_file_said:43` | reshaped | `tests/modules/harness/adapters/test_local_detach_files.py::test_open_log_keeps_an_existing_file_and_makes_it_0600` | |
| `test_write_report_writes_one_line_at_0600_and_leaves_no_temp_file:57` | reshaped | `tests/modules/harness/adapters/test_local_detach_files.py::test_replace_whole_writes_the_text_at_0600_and_leaves_no_temp_file`, `tests/modules/harness/application/logic/test_detach_files.py::test_report_text_ends_with_one_newline`, `tests/modules/harness/application/test_write_report.py::test_write_report_result[written]` | the newline is the logic's, the file the adapter's |
| `test_write_report_replaces_an_earlier_report_whole:67` | reshaped | `tests/modules/harness/adapters/test_local_detach_files.py::test_replace_whole_replaces_an_earlier_file_whole` | |
| `test_create_board_log_makes_an_empty_0600_file_under_boards:79` | reshaped | `tests/modules/harness/adapters/test_local_detach_files.py::test_open_log_makes_an_empty_0600_file`, `tests/modules/harness/application/test_open_board_log.py::test_open_board_log_result[opened]` | |
| `test_create_board_log_is_0600_whatever_the_umask:89` | reshaped | `tests/modules/harness/adapters/test_local_detach_files.py::test_open_log_is_0600_whatever_the_umask` | the boards folder exists before the umask is set, as in `am` |
| `test_create_board_log_refuses_an_existing_log_and_leaves_it_alone:100` | reshaped | `tests/modules/harness/adapters/test_local_detach_files.py::test_an_exclusive_open_refuses_an_existing_file_and_leaves_it_alone`, `tests/modules/harness/application/test_open_board_log.py::test_open_board_log_result[taken]` | |
| `test_board_report_path_names_the_report_and_creates_only_the_directory:111` | reshaped | `tests/modules/harness/application/test_open_board_log.py::test_open_board_log_result[opened]`, `tests/modules/runstore/application/test_open_boards_folder.py::test_open_boards_folder_result[opened]`, `tests/modules/runstore/adapters/test_local_run_tree.py::test_make_creates_the_folder_and_its_parents_and_keeps_what_is_inside`, `tests/modules/harness/adapters/test_local_detach_files.py::test_open_log_makes_an_empty_0600_file` | the report's path, the folder made, and only the log created |
| `test_write_board_report_writes_one_line_at_0600_and_leaves_no_temp_file:120` | reshaped | `tests/modules/harness/adapters/test_local_detach_files.py::test_replace_whole_writes_the_text_at_0600_and_leaves_no_temp_file`, `tests/modules/harness/application/test_write_report.py::test_write_report_result[written]` | one use case writes both reports |
| `test_write_board_report_replaces_an_earlier_report_whole:132` | reshaped | `tests/modules/harness/adapters/test_local_detach_files.py::test_replace_whole_replaces_an_earlier_file_whole` | |
| `test_write_board_report_is_0600_whatever_the_umask:143` | reshaped | `tests/modules/harness/adapters/test_local_detach_files.py::test_replace_whole_is_0600_whatever_the_umask` | |
| `test_fork_detacher_runs_the_body_in_its_own_session_only_once_told_to_go:188` | moved | `tests/modules/harness/adapters/test_fork_detacher.py::test_the_body_runs_in_its_own_session_only_once_told_to_go` | reaped with a blocking `waitpid`, no deadline |
| `test_an_aborted_detached_child_exits_without_running_its_body:213` | moved | `tests/modules/harness/adapters/test_fork_detacher.py::test_an_aborted_child_exits_without_running_its_body` | also asserts exit code 1 and an empty log |
| `test_a_detached_child_whose_body_raises_leaves_its_traceback_in_run_log:227` | moved | `tests/modules/harness/adapters/test_fork_detacher.py::test_a_child_whose_body_raises_leaves_its_traceback_in_the_log` | also asserts the body's last output comes before the traceback |
| `test_detach_module_imports_only_paths_and_the_stdlib:246` | left | — | the profile's import rules for `application/logic/`, `adapters/` and `infra/`, checked by `xarch check --strict` in `tests/architecture/test_rules.py`, replace it |
| — | added | `tests/modules/harness/application/logic/test_detach_files.py::test_the_names_are_the_detach_ones` | |
| — | added | `tests/modules/harness/application/logic/test_detach_files.py::test_run_files_are_the_log_and_report_in_the_run_folder` | |
| — | added | `tests/modules/harness/application/logic/test_detach_files.py::test_board_files_are_the_stem_with_each_suffix` | |
| — | added | `tests/modules/harness/application/logic/test_detach_files.py::test_a_stem_that_is_not_one_path_component_is_refused`, `tests/modules/harness/application/test_open_board_log.py::test_a_stem_that_is_not_one_path_component_is_refused_before_anything_opens`, `tests/modules/harness/application/test_open_run_log.py::test_a_run_id_that_is_not_one_path_component_is_refused_before_anything_opens`, `tests/modules/runstore/domain/test_store_layout.py::test_the_store_files_are_named_under_the_data_folder[a run id is joined as given, a parent step kept]` | a stem or run id that is not one path component is refused before any folder or file is made, where `am` joined it as given; the layout itself still joins as given; pins a deviation, see `engine-deviations.md` |
| — | added | `tests/modules/harness/adapters/test_local_detach_files.py::test_a_failed_replace_leaves_no_temp_file_and_raises` | |
| — | added | `tests/modules/harness/adapters/test_local_detach_files.py::test_replace_whole_does_not_create_a_missing_folder` | |
| — | added | `tests/modules/harness/adapters/test_fork_detacher.py::test_the_child_reads_from_dev_null` | |
| — | added | `tests/modules/harness/adapters/test_fork_detacher.py::test_a_failed_fork_leaves_no_pipe_end_open` | pins a deviation, see `engine-deviations.md` |
| — | added | `tests/modules/harness/adapters/test_fork_detacher.py::test_spawn_hands_out_what_the_fork_gave` | |
| — | added | `tests/modules/harness/adapters/test_fork_detacher.py::test_go_after_the_child_died_raises_broken_pipe` | |
| — | added | `tests/modules/harness/adapters/test_runstore_run_folders.py::test_an_opened_folder_is_the_path` | |
| — | added | `tests/modules/harness/adapters/test_runstore_run_folders.py::test_a_refused_folder_raises_run_folder_unavailable` | |
| — | added | `tests/modules/runstore/adapters/test_local_run_tree.py::test_make_creates_the_folder_and_its_parents_and_keeps_what_is_inside` | |
| — | added | `tests/modules/runstore/adapters/test_local_run_tree.py::test_make_raises_when_a_file_is_in_the_way` | |
| — | added | `tests/modules/harness/application/test_open_run_log.py::test_open_run_log_result[refused-folder]`, `tests/modules/harness/application/test_open_run_log.py::test_open_run_log_result[refused-open]` | |
| — | added | `tests/modules/harness/application/test_open_board_log.py::test_open_board_log_result[refused-folder]`, `tests/modules/harness/application/test_open_board_log.py::test_open_board_log_result[refused-open]` | |
| — | added | `tests/modules/harness/application/test_write_report.py::test_write_report_result[refused]`, `tests/modules/harness/application/test_write_report.py::test_write_report_result[refused-missing-folder]` | |
| — | added | `tests/modules/harness/application/test_detach.py::test_detach_result[detached]`, `tests/modules/harness/application/test_detach.py::test_detach_result[refused-open]`, `tests/modules/harness/application/test_detach.py::test_detach_result[refused-fork]` | `refused-open` pins a deviation (the log is opened before the fork), see `engine-deviations.md` |
| — | added | `tests/modules/runstore/application/test_open_run_folder.py::test_open_run_folder_result[opened]`, `tests/modules/runstore/application/test_open_run_folder.py::test_open_run_folder_result[refused]` | |
| — | added | `tests/modules/runstore/application/test_open_boards_folder.py::test_open_boards_folder_result[refused]` | |
| — | added | `tests/modules/harness/application/test_detach.py::test_the_spawned_child_is_handed_out_untouched` | |
| — | added | `tests/modules/harness/application/test_detach.py::test_an_error_the_controller_does_not_handle_propagates` | |
| — | added | `tests/modules/harness/application/test_open_board_log.py::test_a_taken_board_log_spawns_nothing_and_writes_nothing` | |
| — | added | `tests/architecture/test_one_fork_site.py::test_only_the_infra_fork_client_names_a_fork_function_or_setsid`, `tests/architecture/test_one_fork_site.py::test_any_fork_family_name_is_reported` | the one fork site is `infra/process_fork.py`; `fork`, `forkpty` and `setsid` are all refused elsewhere |
| — | added | `tests/modules/harness/domain/test_published.py::test_a_spawned_child_shows_its_pid_go_and_abort_in_this_order`, `tests/modules/harness/domain/test_published.py::test_a_spawned_child_cannot_be_changed` | |
| — | added | `tests/modules/harness/domain/test_errors.py::test_run_folder_unavailable_names_the_kind_and_the_message` | |
