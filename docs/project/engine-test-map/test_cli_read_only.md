# Test map: `am` `tests/test_cli_read_only.py`

Source: `am` at `74cc2a0`, `tests/test_cli_read_only.py`. Cards `67137ec6`, `301fb10c`, `957604eb`, `d47a4cd8`, `81e48b56`.

## Findings

1. `:477`, `:634` (`MigrationRequiredError`) and `:496`, `:513` (`export`) are `left`: `migrate`, the migration marker
   and `export` are not brought over, and no legacy database exists in `unlit`. None, by design.
2. No acceptance test shows a recorded run through the real wiring; see [test_cli.md, Finding 7](test_cli.md#findings).
   Milestone 2, the maintainer's call.
3. No acceptance test lists a recorded run through the real wiring; see [test_cli.md, Finding 14](test_cli.md#findings).
   Milestone 2, the maintainer's call.
4. No acceptance test lists a recorded event through the real wiring; see [test_cli.md, Finding 18](test_cli.md#findings).
   Milestone 2, the maintainer's call.
5. No acceptance test shows a recorded attempt or a stream through the real wiring; see
   [test_cli.md, Finding 23](test_cli.md#findings). Milestone 2, the maintainer's call.
6. No acceptance test shows a watch stream through the real wiring; see
   [test_cli.md, Finding 28](test_cli.md#findings). Milestone 2, the maintainer's call.

## Where each name went

As in [test_cli.md](test_cli.md#where-each-name-went).

## Tests

Abbreviations: as in [test_cli.md](test_cli.md#tests).

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_runs_on_an_unknown_repo_is_empty_and_creates_nothing:83` | reshaped | `XR::test_runs`, `RR::test_with_no_database_nothing_is_created` | row `empty-project`; row `scoped` |
| `test_status_of_a_run_on_an_unknown_repo_refuses_and_creates_nothing:105` | reshaped | `X::test_status`, `R::test_with_no_database_nothing_is_created` | row `unknown-in-project`; row `by-id` |
| `test_status_without_a_run_id_on_an_unknown_repo_refuses_and_creates_nothing:120` | reshaped | `X::test_status`, `R::test_with_no_database_nothing_is_created` | row `no-run-in-project`; row `latest` |
| `test_runs_and_status_on_a_database_without_a_store_id_report_null_and_write_nothing:148` | reshaped | `R::test_a_database_without_a_store_id_reads_none_and_is_not_written`, `RR::test_a_database_without_a_store_id_reads_none_and_is_not_written` | the status half; the `runs` half |
| `test_logs_on_an_unknown_repo_refuses_and_creates_nothing:174` | reshaped | `XL::test_logs`, `RL::test_with_no_database_nothing_is_created` | rows `unknown-run`, `unknown-run-phase`, `unknown-run-follow` (an existing folder; the scoped text); nothing created |
| `test_watch_of_an_unknown_run_refuses_and_creates_nothing:186` | reshaped | `XW::test_watch`, `RW::test_with_no_database_nothing_is_created` | rows `unknown-run`, `unknown-run-follow`; rows `check-run`, `read-run` |
| `test_watch_all_creates_nothing:193` | reshaped | `XW::test_watch`, `RW::test_with_no_database_nothing_is_created` | rows `all-empty`, `all-projects-empty`; rows `read-all`, `poll-all`, `start` |
| `test_a_milestone_dry_run_on_an_unknown_repo_creates_nothing:200` | reshaped | `tests/acceptance/test_engine_commands.py::test_a_milestone_dry_run_of_a_repository_never_recorded_creates_nothing`, `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[contract_run]` | `am`'s `fresh` and `populated` folders are rows `no run database` and `a run database holding another repository's run`; the replay's `dry-run-creates-nothing` probe |
| `test_readers_see_a_run_while_a_writer_holds_a_write_transaction:227` | reshaped | `R::test_a_writer_holding_a_write_transaction_does_not_hide_the_run`, `RR::test_a_writer_holding_a_write_transaction_does_not_hide_the_runs` | the status half; the `runs` half |
| `test_a_writer_still_creates_the_projection:251` | reshaped | `D::test_open_db_creates_runs_db_in_wal_mode_and_no_projects_folder` | the writer's `open_db` creates the file |
| `test_project_run_hides_a_run_another_project_recorded_in_the_same_file:262` | reshaped | `R::test_a_project_sees_only_its_own_runs` | row `other-projects-run` |
| `test_runs_and_status_of_one_repo_never_show_another_repos_run:324` | reshaped | `R::test_the_default_run_is_the_projects_most_recent`, `RR::test_a_folder_lists_only_its_projects_runs` | the status half; the `runs` half: row `own` (an `a/../a` folder is resolved by `RepoFolders.locate` before the read, as for `status`) |
| `test_a_run_of_another_repo_is_an_unknown_run_and_nothing_is_written:351` | reshaped | `R::test_a_project_sees_only_its_own_runs`, `R::test_reading_writes_nothing`, `RL::test_other_runs_read_as_none`, `IL::test_logs`, `tests/acceptance/test_engine_commands.py::test_another_repositorys_run_is_unknown_and_nothing_is_written` | the status row; `logs` half: `RL::test_other_runs_read_as_none` row `another-projects-run`, `IL::test_logs` row `unknown-run`; `resume`, `reset`, `cancel`, `pause`: the acceptance rows |
| `test_runs_all_projects_lists_every_repos_runs_and_writes_nothing:372` | reshaped | `RR::test_a_folder_lists_only_its_projects_runs`, `RR::test_reading_writes_nothing` | row `all-projects`; the writes-nothing half |
| `test_runs_all_projects_ignores_a_repo_dir_that_does_not_exist:389` | reshaped | `IR::test_runs`, `XR::test_runs` | row `all-projects-asks-no-folder`; row `all-projects-missing-repo-dir` |
| `test_runs_before_another_repos_run_is_unknown_unless_all_projects:401` | reshaped | `RR::test_a_before_that_is_no_run_of_the_scope_is_unknown`, `RR::test_paging` | row `another-projects-run`; row `another-projects-run-all-projects` |
| `test_runs_all_projects_with_no_database_is_empty_and_creates_nothing:423` | reshaped | `XR::test_runs`, `RR::test_with_no_database_nothing_is_created` | row `all-projects-no-database`; row `all-projects` |
| `test_runs_on_a_newer_machine_database_is_a_store_schema_error:437` | reshaped | `RR::test_a_newer_schema_is_refused_and_left_alone`, `XR::test_runs` | row `newer-runs-db` |
| `test_every_store_command_refuses_an_unmigrated_machine_and_writes_nothing:477` | left | | `migrate` and the migration marker are not brought over (design §2 l. 37, §5 l. 100) |
| `test_export_refuses_an_unmigrated_machine_and_writes_nothing:496` | left | | `export` is not brought over |
| `test_export_of_an_unknown_run_creates_nothing:513` | left | | `export` is not brought over |
| `test_status_of_another_repos_run_without_repo_dir_reports_it_and_writes_nothing:540` | reshaped | `R::test_a_project_sees_only_its_own_runs`, `I::test_status` | row `machine-wide-finds-any`; row `machine-wide-asks-no-folder` |
| `test_status_run_without_repo_dir_from_a_cwd_with_no_project_reports_it:563` | reshaped | `I::test_status`, `R::test_a_project_sees_only_its_own_runs` | row `machine-wide-asks-no-folder`: the current folder plays no part; row `machine-wide-finds-any` |
| `test_status_of_an_unknown_run_without_repo_dir_refuses_and_creates_nothing:578` | reshaped | `X::test_status`, `I::test_status`, `R::test_with_no_database_nothing_is_created` | rows `unknown-machine-wide`; row `by-id-machine-wide` |
| `test_events_of_a_run_on_an_unknown_repo_refuses_and_creates_nothing:592` | reshaped | `RE::test_with_no_database_nothing_is_created`, `XE::test_events` | row `run`; row `unknown-run-no-database` |
| `test_events_escalations_on_an_unknown_repo_is_empty_and_creates_nothing:608` | reshaped | `RE::test_escalations_of_one_project`, `RE::test_with_no_database_nothing_is_created`, `XE::test_events` | row `unrecorded-is-empty` (the "beside another project's runs" half); rows `escalations`, `escalations-project`; rows `escalations-no-database`, `escalations-project-no-database` |
| `test_status_run_without_repo_dir_refuses_an_unmigrated_machine:634` | left | | `migrate` and the migration marker are not brought over (design §2 l. 37, §5 l. 100) |
| `test_status_without_run_id_or_repo_dir_reports_the_cwd_repos_latest:653` | reshaped | `X::test_status`, `I::test_status` | row `no-arguments-from-an-empty-folder`; row `no-id-no-folder-is-the-current-folder` |
| `test_status_run_with_a_relative_or_home_repo_dir_stays_scoped:666` | reshaped | `X::test_status`, `F::test_locate_names_the_real_folder_and_whether_it_is_one`, `I::test_status` | rows `relative-repo-dir`, `home-repo-dir`; rows `relative`, `home`; row `unknown-in-project` |
| `test_status_run_with_a_repo_dir_that_is_not_a_directory_is_a_repo_dir_error:689` | reshaped | `X::test_status`, `I::test_status` | row `repo-dir-missing-with-run-id`; row `repo-dir-refused-even-with-a-run-id` |
| `test_status_run_without_repo_dir_reports_a_run_whose_project_row_is_missing:703` | reshaped | `R::test_a_project_sees_only_its_own_runs`, `I::test_status` | row `machine-wide-without-a-projects-row`; same-named row |
| `test_status_of_an_unknown_run_without_repo_dir_honours_pretty:729` | reshaped | `X::test_status` | row `pretty` |
