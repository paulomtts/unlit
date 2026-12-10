# Test map: `am` `tests/steps/test_verify.py`

Source: `am` at `74cc2a0`, `tests/steps/test_verify.py`. Cards `b17113d5`, `4ecbfcef` and `b71967cd`.

Abbreviations: `O` is `tests/modules/workflow/application/logic/test_command_output.py`, `P` is
`tests/modules/workflow/application/logic/test_command_plan.py`, `R` is
`tests/modules/workflow/domain/test_command_result.py`, `E` is `tests/modules/workflow/domain/test_errors.py`, `N` is
`tests/modules/workflow/domain/test_child_environment.py`, `L` is
`tests/modules/workflow/application/logic/test_suite_report.py`, `V` is
`tests/modules/workflow/application/services/test_verify.py`, `S` is
`tests/modules/workflow/application/services/test_verify_replay.py`, `PC` is
`tests/modules/workflow/application/ports/test_command_runner.py`, `PL` is
`tests/modules/workflow/application/ports/test_suite_logs.py`, `U` is
`tests/modules/workflow/adapters/test_subprocess_command_runner.py`, `G` is
`tests/modules/workflow/adapters/test_local_suite_logs.py`, `C` is
`tests/modules/workflow/adapters/test_verify_command_replay.py`, `A` is
`tests/modules/workflow/application/logic/test_command_output_replay.py`.

## Findings

1. `plan_explore_commands` plans an Explore entry whose program resolves to nothing; `VerifyService.run_suite` skips
   it when `CommandRunner.resolves` says no, and never asks for the card's own commands:
   `V::test_an_explore_command_whose_program_does_not_resolve_is_skipped`. Closed by card `4ecbfcef`.
2. The parent environment is `SubprocessCommandRunner`'s constructor argument, laid under each command through
   `ChildEnvironment`; a real child sees `UNLIT_RUN_ID` and `UNLIT_CARD_ID` from the overlay and never a stale inherited
   one: `U::test_the_child_environment`. Closed by card `4ecbfcef`.
3. `is_none_like` also matches a real program whose name starts with `none`, `null`, `nil` or `n/a` followed by a
   non-word character (`null-check`, `nil.sh`, `none-lint`), so Explore naming such a program would see it skipped.
   This is `am`'s behaviour, no `am` test or recording pins otherwise, and a user's `--verify` command is never
   filtered. Milestone 4, the maintainer's call.
4. The planning `ValueError`s say `verify.run_suite` although the functions that raise them are the planners; the text
   is kept because the seam recording's raised messages carry it. None, by design.
5. The composition of `VerifyService` and the real adapters is proved in two halves joined by `RUNS`
   (`tests/modules/workflow/verify_recording.py`), never in one test, because no tier may hold a service and an adapter
   together: `S` runs the service over the real suite logs in the sandbox and a fake runner answering from `RUNS`
   (since card `9cfa27b6`), and `C::test_each_recorded_command_runs_as_the_suite_replay_says` proves each `RUNS` entry
   by running it. Milestone 5's replay of the full recordings runs them together. Milestone 5.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `steps/verify.py`: `ELLIPSIS`, `NO_OUTPUT`, `last_line`, `plain_text`, `command_diagnostic`, `exit_label` | `unlit/modules/workflow/application/logic/command_output.py` |
| `steps/verify.py`: `_argv_for` → `argv_for`, `_plan_commands` → `plan_commands`, `_is_none_like` → `is_none_like`, `_plan_explore_commands` → `plan_explore_commands` (no `worktree_path`, no PATH check), `_id_overlay` → `id_overlay`, `_field` (a private helper) | `unlit/modules/workflow/application/logic/command_plan.py` |
| `steps/verify.py`: `RUN_ID_ENV` (now `"UNLIT_RUN_ID"`), `CARD_ID_ENV` (now `"UNLIT_CARD_ID"`), `_child_environment` → `ChildEnvironment(parent).with_overlay(overlay)` (the parent environment copied when built) | `unlit/modules/workflow/domain/child_environment.py` |
| `steps/verify.py`: `CommandResult` | `unlit/modules/workflow/domain/command_result.py` |
| `steps/verify.py`: `VerifyError` | `unlit/modules/workflow/domain/errors.py` |
| `steps/verify.py`: `run_command` → `SubprocessCommandRunner.run` over `ChildProcesses.run_captured` (`unlit/infra/child_processes.py`), with `VERIFY_TIMEOUT` | `unlit/modules/workflow/adapters/subprocess_command_runner.py` |
| `steps/verify.py`: `_explore_command_runnable` → `CommandRunner.resolves`, answered by `SubprocessCommandRunner.resolves` | `unlit/modules/workflow/application/ports/command_runner.py`, `unlit/modules/workflow/adapters/subprocess_command_runner.py` |
| `steps/verify.py`: `_required_worktree` → step 1 of `VerifyService.run_suite`, with `CommandRunner.is_directory` | `unlit/modules/workflow/application/services/verify.py` |
| `steps/verify.py`: `CommandRunner` → the port `CommandRunner` | `unlit/modules/workflow/application/ports/command_runner.py` |
| `steps/verify.py`: `DETAIL_MAX`, `_display` → `display`, `_log_command` and `_append_section` → `log_section`; the rows of `run_suite` → `green_row`, `red_row`, `failure_detail` | `unlit/modules/workflow/application/logic/suite_report.py` |
| `steps/verify.py`: `STDOUT_LOG`, `STDERR_LOG`, `_start_logs` → `LocalSuiteLogs.start`, behind the port `SuiteLogs` | `unlit/modules/workflow/adapters/local_suite_logs.py`, `unlit/modules/workflow/application/ports/suite_logs.py` |
| `steps/verify.py`: `run_suite` → `VerifyService.run_suite` | `unlit/modules/workflow/application/services/verify.py` |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_last_line_is_the_last_non_empty_trimmed_line:59` | moved | `O::test_last_line_is_the_last_non_empty_trimmed_line` | |
| `test_last_line_is_empty_for_empty_whitespace_and_none:65` | moved | `O::test_last_line_is_empty_for_empty_whitespace_and_none` | |
| `test_last_line_drops_the_carriage_return_of_crlf_output:71` | moved | `O::test_last_line_drops_the_carriage_return_of_crlf_output` | |
| `test_plain_text_strips_ansi_sequences_and_control_characters:75` | moved | `O::test_plain_text_strips_ansi_sequences_and_control_characters` | |
| `test_plain_text_truncates_past_the_cap_with_one_ellipsis:79` | moved | `O::test_plain_text_truncates_past_the_cap_with_one_ellipsis` | |
| `test_plain_text_is_the_empty_string_for_none:85` | moved | `O::test_plain_text_is_the_empty_string_for_none` | |
| `test_command_diagnostic_prefers_the_last_stderr_line:89` | moved | `O::test_command_diagnostic_prefers_the_last_stderr_line` | |
| `test_command_diagnostic_falls_back_to_stdout_when_stderr_is_blank:96` | moved | `O::test_command_diagnostic_falls_back_to_stdout_when_stderr_is_blank` | |
| `test_command_diagnostic_falls_back_to_the_bare_message_when_both_are_blank:107` | moved | `O::test_command_diagnostic_falls_back_to_the_bare_message_when_both_are_blank` | |
| `test_command_diagnostic_never_returns_an_empty_string:114` | moved | `O::test_command_diagnostic_never_returns_an_empty_string` | |
| `test_exit_label_formats_codes_verbatim:130` | moved | `O::test_exit_label_formats_codes_verbatim` | |
| `test_exit_label_names_the_signal_of_a_negative_code:142` | moved | `O::test_exit_label_names_the_signal_of_a_negative_code` | |
| `test_exit_label_falls_back_to_the_bare_number_for_an_unknown_signal:147` | moved | `O::test_exit_label_falls_back_to_the_bare_number_for_an_unknown_signal` | |
| `test_a_single_green_command_passes_with_its_last_stdout_line:151` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_single_green_command_passes_with_its_last_stdout_line]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | replayed over the fake runner and the real logs; the real commands in `C` |
| `test_every_green_command_runs_in_order:159` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.every_green_command_runs_in_order]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | replayed over the fake runner and the real logs; the real commands in `C` |
| `test_commands_run_with_cwd_set_to_the_worktree:169` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.commands_run_with_cwd_set_to_the_worktree]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | replayed over the fake runner and the real logs; the real commands in `C` |
| `test_an_empty_command_list_passes_with_nothing_verified:177` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.an_empty_command_list_passes_with_nothing_verified]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | replayed over the fake runner and the real logs; the real commands in `C` |
| `test_run_suite_leaves_the_worktree_and_the_repo_untouched:187` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.run_suite_leaves_the_worktree_and_the_repo_untouched]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | replayed over the fake runner and the real logs; the real commands in `C` |
| `test_a_red_command_reports_its_stderr_line:212` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_red_command_reports_its_stderr_line]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | replayed over the fake runner and the real logs; the real commands in `C` |
| `test_a_red_command_with_a_stdout_only_diagnostic_reports_that_stdout_line:230` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_red_command_with_a_stdout_only_diagnostic_reports_that_stdout_line]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | replayed over the fake runner and the real logs; the real commands in `C` |
| `test_a_red_command_stops_the_commands_after_it:244` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_red_command_stops_the_commands_after_it]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | replayed over the fake runner and the real logs; the real commands in `C` |
| `test_a_silent_red_command_still_carries_a_tail_and_a_detail:254` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_silent_red_command_still_carries_a_tail_and_a_detail]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | replayed over the fake runner and the real logs; the real commands in `C` |
| `test_undecodable_output_is_replaced_rather_than_crashing_the_step:261` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.undecodable_output_is_replaced_rather_than_crashing_the_step]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | replayed over the fake runner and the real logs; the real commands in `C` |
| `test_a_huge_real_output_is_capped_at_three_hundred_characters:268` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_huge_real_output_is_capped_at_three_hundred_characters]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | replayed over the fake runner and the real logs; the real commands in `C` |
| `test_ansi_colour_and_over_long_lines_are_flattened_in_the_result:274` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.ansi_colour_and_over_long_lines_are_flattened_in_the_result]` | replayed over the fake runner and the real logs |
| `test_a_red_command_with_a_green_looking_last_line_names_its_exit_code:289` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_red_command_with_a_green_looking_last_line_names_its_exit_code]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | replayed over the fake runner and the real logs; the real commands in `C` |
| `test_a_command_killed_by_a_signal_is_reported_as_that_signal:303` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_command_killed_by_a_signal_is_reported_as_that_signal]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | replayed over the fake runner and the real logs; the real commands in `C` |
| `test_a_signal_style_code_from_the_runner_is_labelled_with_its_name:315` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_signal_style_code_from_the_runner_is_labelled_with_its_name]` | replayed over the fake runner and the real logs |
| `test_an_unknown_negative_code_falls_back_to_the_bare_number:337` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.an_unknown_negative_code_falls_back_to_the_bare_number]` | replayed over the fake runner and the real logs |
| `test_the_exit_code_survives_over_long_and_ansi_stream_content:346` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.the_exit_code_survives_over_long_and_ansi_stream_content]` | replayed over the fake runner and the real logs |
| `test_a_green_stdout_under_an_unrelated_stderr_line_still_leads_with_the_code:363` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_green_stdout_under_an_unrelated_stderr_line_still_leads_with_the_code]` | replayed over the fake runner and the real logs |
| `test_a_crlf_diagnostic_leaves_no_carriage_return_in_the_tail:383` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_crlf_diagnostic_leaves_no_carriage_return_in_the_tail]` | replayed over the fake runner and the real logs |
| `test_an_out_of_range_positive_code_is_reported_verbatim:392` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.an_out_of_range_positive_code_is_reported_verbatim]` | replayed over the fake runner and the real logs |
| `test_a_red_argv_command_keeps_its_sequence_and_shows_its_joined_argv:401` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_red_argv_command_keeps_its_sequence_and_shows_its_joined_argv]` | replayed over the fake runner and the real logs |
| `test_only_the_red_row_after_green_rows_gains_an_exit_code:419` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.only_the_red_row_after_green_rows_gains_an_exit_code]` | replayed over the fake runner and the real logs |
| `test_a_command_that_cannot_be_launched_raises_verify_error:436` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_command_that_cannot_be_launched_raises_verify_error]` | replayed over the fake runner and the real logs |
| `test_an_unrunnable_command_raises_verify_error_too:449` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.an_unrunnable_command_raises_verify_error_too]` | replayed over the fake runner and the real logs |
| `test_blank_and_empty_command_entries_are_skipped:471` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.blank_and_empty_command_entries_are_skipped]` | replayed over the fake runner and the real logs |
| `test_a_command_of_the_wrong_type_raises_before_anything_runs:481` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_command_of_the_wrong_type_raises_before_anything_runs]` | replayed over the fake runner and the real logs |
| `test_commands_that_are_not_iterable_raise_value_error:490` | reshaped | `P::test_plan_commands_refuses_a_malformed_list_before_planning_any`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.commands_that_are_not_iterable_raise_value_error]` | the row `7`; `run_suite` replayed over the fake runner and the real logs |
| `test_a_missing_relative_or_non_directory_worktree_raises:495` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_missing_relative_or_non_directory_worktree_raises]` | replayed over the fake runner and the real logs |
| `test_a_command_string_is_split_into_argv_and_never_handed_to_a_shell:508` | reshaped | `P::test_plan_commands_keeps_entries_in_order_and_drops_blanks`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_command_string_is_split_into_argv_and_never_handed_to_a_shell]` | it asserts only the argv: the row `a redirect and quoted words stay argv words`; `run_suite` replayed over the fake runner and the real logs |
| `test_shell_metacharacters_are_not_interpreted_by_a_real_process:522` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.shell_metacharacters_are_not_interpreted_by_a_real_process]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | replayed over the fake runner and the real logs; the real commands in `C` |
| `test_argv_sequences_and_a_path_worktree_are_accepted:532` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.argv_sequences_and_a_path_worktree_are_accepted]` | replayed over the fake runner and the real logs |
| `test_run_suite_takes_explore_by_name_before_the_keyword_only_runner:547` | reshaped | `V::test_run_suite_takes_explore_before_the_keyword_only_options` | the runner is the constructor's |
| `test_typecheck_and_lint_run_after_the_suite_in_order:573` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.typecheck_and_lint_run_after_the_suite_in_order]` | replayed over the fake runner and the real logs |
| `test_every_lint_command_runs_in_list_order:598` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.every_lint_command_runs_in_list_order]` | replayed over the fake runner and the real logs |
| `test_the_snake_case_dump_the_engine_binds_is_read_and_full_suite_is_ignored:615` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.the_snake_case_dump_the_engine_binds_is_read_and_full_suite_is_ignored]` | replayed over the fake runner and the real logs |
| `test_no_explore_means_only_the_suite:636` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.no_explore_means_only_the_suite]` | replayed over the fake runner and the real logs |
| `test_an_empty_typecheck_and_empty_lint_run_only_the_suite:643` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.an_empty_typecheck_and_empty_lint_run_only_the_suite]` | replayed over the fake runner and the real logs |
| `test_a_blank_typecheck_and_blank_lint_entries_are_skipped:657` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_blank_typecheck_and_blank_lint_entries_are_skipped]` | replayed over the fake runner and the real logs |
| `test_a_none_like_typecheck_or_lint_entry_is_skipped_not_run:684` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like0]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like1]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like2]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like3]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like4]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like5]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like6]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like7]` | replayed over the fake runner and the real logs |
| `test_a_real_command_that_merely_starts_with_none_letters_still_runs:702` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_real_command_that_merely_starts_with_none_letters_still_runs]` | replayed over the fake runner and the real logs |
| `test_a_none_like_verify_command_from_the_cli_is_still_run:712` | reshaped | `P::test_plan_commands_keeps_entries_in_order_and_drops_blanks`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_none_like_verify_command_from_the_cli_is_still_run]` | it asserts only the argv: the row `a none-like command of the card is planned as given`; `run_suite` replayed over the fake runner and the real logs |
| `test_a_malformed_or_absent_verification_runs_only_the_suite:736` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_malformed_or_absent_verification_runs_only_the_suite_None]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_malformed_or_absent_verification_runs_only_the_suite_nonsense]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_malformed_or_absent_verification_runs_only_the_suite_7]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_malformed_or_absent_verification_runs_only_the_suite_explore3]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_malformed_or_absent_verification_runs_only_the_suite_explore4]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_malformed_or_absent_verification_runs_only_the_suite_explore5]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_malformed_or_absent_verification_runs_only_the_suite_explore6]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_malformed_or_absent_verification_runs_only_the_suite_explore7]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_malformed_or_absent_verification_runs_only_the_suite_explore8]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_malformed_or_absent_verification_runs_only_the_suite_explore9]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_malformed_or_absent_verification_runs_only_the_suite_explore10]` | replayed over the fake runner and the real logs |
| `test_a_wrong_type_explore_entry_raises_before_anything_runs:757` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_wrong_type_explore_entry_raises_before_anything_runs_verification0]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_wrong_type_explore_entry_raises_before_anything_runs_verification1]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_wrong_type_explore_entry_raises_before_anything_runs_verification2]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_wrong_type_explore_entry_raises_before_anything_runs_verification3]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_wrong_type_explore_entry_raises_before_anything_runs_verification4]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_wrong_type_explore_entry_raises_before_anything_runs_verification5]` | replayed over the fake runner and the real logs |
| `test_a_failing_typecheck_fails_the_suite_and_stops_lint:771` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_failing_typecheck_fails_the_suite_and_stops_lint]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | replayed over the fake runner and the real logs; the real commands in `C` |
| `test_a_silent_failing_typecheck_still_carries_a_tail_and_a_detail:799` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_silent_failing_typecheck_still_carries_a_tail_and_a_detail]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | replayed over the fake runner and the real logs; the real commands in `C` |
| `test_a_failing_lint_after_a_green_typecheck_names_the_lint_command:814` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_failing_lint_after_a_green_typecheck_names_the_lint_command]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | replayed over the fake runner and the real logs; the real commands in `C` |
| `test_a_red_suite_command_stops_before_typecheck_runs:834` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_red_suite_command_stops_before_typecheck_runs]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | replayed over the fake runner and the real logs; the real commands in `C` |
| `test_an_unlaunchable_typecheck_raises_verify_error:847` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.an_unlaunchable_typecheck_raises_verify_error]` | replayed over the fake runner and the real logs |
| `test_the_engine_binds_the_real_explore_dump_into_the_run:867` | reshaped | `tests/modules/workflow/application/test_walk_task.py::test_verify_runs_the_cards_commands_then_the_explore_phases_own` and `S::test_each_run_suite_case_answers_what_am_recorded[verify.the_engine_binds_the_real_explore_dump_into_the_run]` | a whole `task` walk binds the Explore result into `verify`, which runs its typecheck and lint after the card's commands; the `run_suite` half is the recorded case |
| `test_the_engine_binds_no_explore_when_the_workflow_has_no_explore_phase:895` | reshaped | `tests/modules/workflow/application/test_walk_integrate.py::test_the_integrate_verify_runs_only_the_cards_commands_as_the_walked_card` and `S::test_each_run_suite_case_answers_what_am_recorded[verify.the_engine_binds_no_explore_when_the_workflow_has_no_explore_phase]` | a whole `integrate` walk, which has no `explore` phase, runs only the card's commands; the `run_suite` half is the recorded case |
| `test_a_red_commands_full_streams_are_logged_verbatim_under_its_header:935` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_red_commands_full_streams_are_logged_verbatim_under_its_header]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | replayed over the fake runner and the real logs; the real commands in `C` |
| `test_a_clean_suite_keeps_both_logs_with_one_section_per_command_in_order:957` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_clean_suite_keeps_both_logs_with_one_section_per_command_in_order]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | replayed over the fake runner and the real logs; the real commands in `C` |
| `test_a_command_after_a_red_one_never_runs_and_gets_no_section:978` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_command_after_a_red_one_never_runs_and_gets_no_section]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | replayed over the fake runner and the real logs; the real commands in `C` |
| `test_no_log_dir_writes_nothing_and_returns_the_same_result:995` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.no_log_dir_writes_nothing_and_returns_the_same_result]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | replayed over the fake runner and the real logs; the real commands in `C` |
| `test_a_stream_without_a_trailing_newline_still_ends_its_section_on_a_line_of_its_own:1014` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_stream_without_a_trailing_newline_still_ends_its_section_on_a_line_of_its_own]` | replayed over the fake runner and the real logs |
| `test_an_unlaunchable_command_keeps_the_sections_of_the_commands_before_it:1038` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.an_unlaunchable_command_keeps_the_sections_of_the_commands_before_it]` | replayed over the fake runner and the real logs |
| `test_an_unlaunchable_first_command_leaves_both_logs_present_and_empty:1059` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.an_unlaunchable_first_command_leaves_both_logs_present_and_empty]` | replayed over the fake runner and the real logs |
| `test_explore_typecheck_and_lint_get_sections_after_the_suite:1073` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.explore_typecheck_and_lint_get_sections_after_the_suite]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | replayed over the fake runner and the real logs; the real commands in `C` |
| `test_a_huge_output_is_logged_in_full:1096` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_huge_output_is_logged_in_full]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | replayed over the fake runner and the real logs; the real commands in `C` |
| `test_undecodable_output_is_logged_with_replacement_characters:1112` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.undecodable_output_is_logged_with_replacement_characters]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | replayed over the fake runner and the real logs; the real commands in `C` |
| `test_an_unwritable_log_dir_raises_before_any_command_runs:1127` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.an_unwritable_log_dir_raises_before_any_command_runs]` | replayed over the fake runner and the real logs |
| `test_run_command_overlays_both_ids_on_the_inherited_environment:1163` | reshaped | `C::test_each_run_command_case_answers_what_am_recorded[verify.run_command_overlays_both_ids_on_the_inherited_environment]`, `U::test_the_child_environment` | the parent environment is the adapter's, never `os.environ` |
| `test_run_command_overlay_replaces_a_stale_inherited_id:1178` | reshaped | `C::test_each_run_command_case_answers_what_am_recorded[verify.run_command_overlay_replaces_a_stale_inherited_id]`, `U::test_the_child_environment` | the parent environment is the adapter's, never `os.environ` |
| `test_run_command_without_env_never_leaks_an_inherited_id:1193` | reshaped | `C::test_each_run_command_case_answers_what_am_recorded[verify.run_command_without_env_never_leaks_an_inherited_id]`, `U::test_the_child_environment` | the parent environment is the adapter's, never `os.environ` |
| `test_run_command_overlay_with_one_id_still_drops_the_other_inherited_one:1208` | reshaped | `C::test_each_run_command_case_answers_what_am_recorded[verify.run_command_overlay_with_one_id_still_drops_the_other_inherited_one]`, `U::test_the_child_environment` | the parent environment is the adapter's, never `os.environ` |
| `test_run_command_does_not_change_the_parents_environment:1220` | reshaped | `C::test_each_run_command_case_answers_what_am_recorded[verify.run_command_does_not_change_the_parents_environment]`, `U::test_the_parent_environment_is_never_changed` | the parent environment is the adapter's, never `os.environ` |
| `test_both_ids_reach_every_planned_command_including_explore_extras:1243` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.both_ids_reach_every_planned_command_including_explore_extras]` | replayed over the fake runner and the real logs |
| `test_no_ids_call_a_strict_two_parameter_runner_exactly_as_before:1269` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.no_ids_call_a_strict_two_parameter_runner_exactly_as_before]` | replayed over the fake runner and the real logs |
| `test_the_overlay_holds_only_the_present_ids:1290` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.the_overlay_holds_only_the_present_ids_ids0_overlay0]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.the_overlay_holds_only_the_present_ids_ids1_overlay1]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.the_overlay_holds_only_the_present_ids_ids2_overlay2]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.the_overlay_holds_only_the_present_ids_ids3_overlay3]` | replayed over the fake runner and the real logs |
| `test_blank_ids_count_as_absent:1309` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.blank_ids_count_as_absent_ids0]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.blank_ids_count_as_absent_ids1]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.blank_ids_count_as_absent_ids2]` | replayed over the fake runner and the real logs |
| `test_a_non_string_id_raises_before_anything_runs:1322` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_non_string_id_raises_before_anything_runs_card_123]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_non_string_id_raises_before_anything_runs_run_id_value1]`, `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_non_string_id_raises_before_anything_runs_card_c_1]` | replayed over the fake runner and the real logs |
| `test_a_non_string_id_raises_before_the_logs_are_started:1336` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_non_string_id_raises_before_the_logs_are_started]` | replayed over the fake runner and the real logs |
| `test_ids_do_not_change_the_result_or_the_logs:1350` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.ids_do_not_change_the_result_or_the_logs]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | replayed over the fake runner and the real logs; the real commands in `C` |
| `test_the_default_runner_exports_both_ids_to_a_real_command:1368` | reshaped | `S::test_each_run_suite_case_answers_what_am_recorded[verify.the_default_runner_exports_both_ids_to_a_real_command]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | replayed over the fake runner and the real logs; the real commands in `C` |

## Added

- `P::test_argv_for`: blank and empty entries are `None`; quoted words, `>` and `;` stay argv words; a tuple becomes a
  list.
- `P::test_argv_for_refuses_a_malformed_command`: the exact message of each refusal, `bytes` and `bytearray` refused
  rather than decoded.
- `P::test_an_unsplittable_command_chains_the_split_error`: the `shlex` error is the refusal's cause.
- `P::test_is_none_like`: the eight none-like strings and five that are not; untested in `am` outside `run_suite`.
- `N::test_the_id_variables_speak_as_unlit`: `UNLIT_RUN_ID` and `UNLIT_CARD_ID`.
- `N::test_child_environment`: the parent less inherited ids, the overlay on top (card `b17113d5`'s
  `P::test_child_environment`, moved to `domain/` by card `4ecbfcef` so the adapter may use it).
- `N::test_child_environment_leaves_its_inputs_alone`: neither the parent nor the overlay is mutated, a later change to
  the parent does not reach a child, and each child is a new dict.
- `R::test_a_command_result_is_a_frozen_value`: field order, equality by value, `FrozenInstanceError`.
- `E::test_a_verify_error_names_its_argv`: `.message`, a copied `.argv`, the exact text, a `RuntimeError`.
- `R::test_a_timed_out_result_is_red_and_says_so`: exit code `-9`, the `timed out` line after the streams.
- `L::test_display`, `L::test_a_green_row_has_exactly_three_keys`, `L::test_a_red_row_leads_with_the_exit_label`,
  `L::test_failure_detail_is_capped_at_six_hundred`, `L::test_log_section`: the report rules, pure.
- `PC::test_the_fake`, `PC::test_the_fake_records_its_calls_and_copies_them`,
  `PC::test_the_fake_raises_a_scripted_error_and_refuses_an_unscripted_argv`: `FakeCommandRunner` keeps the port's
  contract.
- `PL::test_the_fake`,
  `PL::test_the_fake_refuses_a_missing_folder_naming_the_stdout_log`: `FakeSuiteLogs` keeps the port's contract.
- `V::test_a_timed_out_command_is_a_red_row_and_stops_the_suite`, `V::test_the_runner_gets_no_overlay_without_ids`,
  `V::test_an_explore_lint_list_naming_one_program_twice_runs_both`,
  `V::test_a_path_worktree_with_surrounding_spaces_is_stripped_then_checked`,
  `V::test_a_log_dir_that_disappears_between_two_commands_raises_and_keeps_the_first_section`: the service's edges no
  recording holds.
- `U::test_the_exit_code_and_both_streams_are_returned`, `U::test_the_command_runs_in_its_cwd`,
  `U::test_stdin_is_at_eof`, `U::test_the_command_runs_in_a_session_of_its_own`, `U::test_undecodable_output_is_replaced`,
  `U::test_crlf_output_reads_as_newlines`, `U::test_a_signal_kill_is_a_negative_code`,
  `U::test_shell_metacharacters_are_argv_words`, `U::test_a_command_that_cannot_start_raises`,
  `U::test_a_timeout_kills_what_the_command_started`, `U::test_the_default_timeout_is_an_hour`,
  `U::test_is_directory`, `U::test_resolves`: the real runner.
- `G::test_start_creates_or_empties_both_logs`, `G::test_start_in_a_missing_folder_raises_naming_the_stdout_log`,
  `G::test_append_adds_to_each_log_in_order`, `G::test_a_replacement_character_is_written_back_out`: the real logs.
- `A::test_the_translation_renames_only_the_id_variables`: the `AM_` → `UNLIT_` translation of the recording changes
  nothing else.
