# Seam map: verify's recorded cases

Source: cards `b17113d5` and `4ecbfcef`; the steps' seam recording, `tests/scenario/recordings/seams/steps.json`, made by `am` at
`74cc2a0` (format 1); milestone design l. 133-136. The card names no `am` test file, so this page has no `am` test
rows: one row per recorded `verify` case, in the recording's order.

A pure case is one whose every step calls `last_line`, `plain_text`, `command_diagnostic` or `exit_label` with its
recorded arguments; its replay calls the function of that name with them and compares each answer with the recorded
one.

A suite case calls `run_suite` and never `run_command`; a command case calls `run_command`. Every case is read through
`translate` (`tests/modules/workflow/verify_recording.py`) first: `AM_RUN_ID` becomes `UNLIT_RUN_ID` and `AM_CARD_ID`
becomes `UNLIT_CARD_ID` in every string and key, the naming rule of the phase design (section 5), and nothing else
changes (`A::test_the_translation_renames_only_the_id_variables`).

- `S` replays a suite case against `VerifyService.run_suite` over `FakeCommandRunner` and `FakeSuiteLogs`, `<case>`
  read as `/case` (a path nothing creates) and `<python>` kept as written. `mkdir` and `repo` make a folder the fake
  runner and the fake logs know; `write`, `chmod`, `path_prepend`, `env` and `capture` set nothing up, and `snapshot` records the logs' asks (the
  fake runner resolves every program; the service reads no environment). A step with a scripted runner answers as its
  script says; a step with none (a real-runner case) answers each command from `RUNS`. `environ`, `trees` and
  `captured` are not compared. `dirs` is what the fake logs hold in each observed folder (the names of the log files the
  service started there) and `snapshots` is the `log_dir` of every `start` and `append` the fake logs had been asked
  until the `snapshot` step (`FakeSuiteLogs.asked`); both come from what the service did, and the recording says both
  empty, so a log started before the ids are checked, or written with no `log_dir`, fails
  `verify.a_non_string_id_raises_before_the_logs_are_started` and `verify.no_log_dir_writes_nothing_and_returns_the_same_result`.
  The real data folder a `snapshot` names is not observed: the service reads no environment and writes nothing but its
  logs, and that is shown only by the fakes' record.
- `C` runs, for real through `SubprocessCommandRunner`, each command case (`<case>` is the test's folder, `<python>`
  this interpreter, the case's `env` step the parent environment) and each `RUNS` entry, so a real-runner case is proved
  in two halves: `S` over the fakes, `C` for the commands.

## Findings

1. `verify.run_suite_leaves_the_worktree_and_the_repo_untouched` observes a real repository, which no tier of card
   `4ecbfcef` builds around the service; the service reaches the worktree only through `CommandRunner`, and `C` runs
   that case's command for real. None, by design.
2. The real-runner cases are proved in two halves joined by `RUNS`, never in one test, because no tier may hold a
   service and an adapter together; milestone 5's replay of the full recordings runs them together. Milestone 5.

## Tests

Abbreviations: `A` is `tests/modules/workflow/application/logic/test_command_output_replay.py`, `S` is
`tests/modules/workflow/application/services/test_verify_replay.py`, `C` is
`tests/modules/workflow/adapters/test_verify_command_replay.py`.

`A::test_every_verify_case_is_accounted_for` fails the gate when the recording's `verify` cases change: 119 unique
ids; 17 pure cases, per first call `last_line` 3, `plain_text` 3, `command_diagnostic` 4 and `exit_label` 7; and every
other case has a `run_suite` or `run_command` step; and the 119 split into 17 pure, 97 suite and 5 command cases, each
case in exactly one group.

| case | verdict | `unlit` test | note |
|---|---|---|---|
| `verify.last_line_is_the_last_non_empty_trimmed_line` | replayed | `A::test_a_pure_verify_call_answers_what_am_recorded[verify.last_line_is_the_last_non_empty_trimmed_line]` | |
| `verify.last_line_is_empty_for_empty_whitespace_and_none` | replayed | `A::test_a_pure_verify_call_answers_what_am_recorded[verify.last_line_is_empty_for_empty_whitespace_and_none]` | |
| `verify.last_line_drops_the_carriage_return_of_crlf_output` | replayed | `A::test_a_pure_verify_call_answers_what_am_recorded[verify.last_line_drops_the_carriage_return_of_crlf_output]` | |
| `verify.plain_text_strips_ansi_sequences_and_control_characters` | replayed | `A::test_a_pure_verify_call_answers_what_am_recorded[verify.plain_text_strips_ansi_sequences_and_control_characters]` | |
| `verify.plain_text_truncates_past_the_cap_with_one_ellipsis` | replayed | `A::test_a_pure_verify_call_answers_what_am_recorded[verify.plain_text_truncates_past_the_cap_with_one_ellipsis]` | |
| `verify.plain_text_is_the_empty_string_for_none` | replayed | `A::test_a_pure_verify_call_answers_what_am_recorded[verify.plain_text_is_the_empty_string_for_none]` | |
| `verify.command_diagnostic_prefers_the_last_stderr_line` | replayed | `A::test_a_pure_verify_call_answers_what_am_recorded[verify.command_diagnostic_prefers_the_last_stderr_line]` | |
| `verify.command_diagnostic_falls_back_to_stdout_when_stderr_is_blank` | replayed | `A::test_a_pure_verify_call_answers_what_am_recorded[verify.command_diagnostic_falls_back_to_stdout_when_stderr_is_blank]` | |
| `verify.command_diagnostic_falls_back_to_the_bare_message_when_both_are_blank` | replayed | `A::test_a_pure_verify_call_answers_what_am_recorded[verify.command_diagnostic_falls_back_to_the_bare_message_when_both_are_blank]` | |
| `verify.command_diagnostic_never_returns_an_empty_string` | replayed | `A::test_a_pure_verify_call_answers_what_am_recorded[verify.command_diagnostic_never_returns_an_empty_string]` | |
| `verify.exit_label_formats_codes_verbatim_1` | replayed | `A::test_a_pure_verify_call_answers_what_am_recorded[verify.exit_label_formats_codes_verbatim_1]` | |
| `verify.exit_label_formats_codes_verbatim_2` | replayed | `A::test_a_pure_verify_call_answers_what_am_recorded[verify.exit_label_formats_codes_verbatim_2]` | |
| `verify.exit_label_formats_codes_verbatim_300` | replayed | `A::test_a_pure_verify_call_answers_what_am_recorded[verify.exit_label_formats_codes_verbatim_300]` | |
| `verify.exit_label_names_the_signal_of_a_negative_code_SIGKILL` | replayed | `A::test_a_pure_verify_call_answers_what_am_recorded[verify.exit_label_names_the_signal_of_a_negative_code_SIGKILL]` | |
| `verify.exit_label_names_the_signal_of_a_negative_code_SIGTERM` | replayed | `A::test_a_pure_verify_call_answers_what_am_recorded[verify.exit_label_names_the_signal_of_a_negative_code_SIGTERM]` | |
| `verify.exit_label_names_the_signal_of_a_negative_code_SIGSEGV` | replayed | `A::test_a_pure_verify_call_answers_what_am_recorded[verify.exit_label_names_the_signal_of_a_negative_code_SIGSEGV]` | |
| `verify.exit_label_falls_back_to_the_bare_number_for_an_unknown_signal` | replayed | `A::test_a_pure_verify_call_answers_what_am_recorded[verify.exit_label_falls_back_to_the_bare_number_for_an_unknown_signal]` | |
| `verify.a_single_green_command_passes_with_its_last_stdout_line` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_single_green_command_passes_with_its_last_stdout_line]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
| `verify.every_green_command_runs_in_order` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.every_green_command_runs_in_order]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
| `verify.commands_run_with_cwd_set_to_the_worktree` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.commands_run_with_cwd_set_to_the_worktree]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
| `verify.an_empty_command_list_passes_with_nothing_verified` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.an_empty_command_list_passes_with_nothing_verified]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
| `verify.run_suite_leaves_the_worktree_and_the_repo_untouched` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.run_suite_leaves_the_worktree_and_the_repo_untouched]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C`; `trees` and `captured` are not compared |
| `verify.a_red_command_reports_its_stderr_line` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_red_command_reports_its_stderr_line]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
| `verify.a_red_command_with_a_stdout_only_diagnostic_reports_that_stdout_line` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_red_command_with_a_stdout_only_diagnostic_reports_that_stdout_line]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
| `verify.a_red_command_stops_the_commands_after_it` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_red_command_stops_the_commands_after_it]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
| `verify.a_silent_red_command_still_carries_a_tail_and_a_detail` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_silent_red_command_still_carries_a_tail_and_a_detail]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
| `verify.undecodable_output_is_replaced_rather_than_crashing_the_step` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.undecodable_output_is_replaced_rather_than_crashing_the_step]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
| `verify.a_huge_real_output_is_capped_at_three_hundred_characters` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_huge_real_output_is_capped_at_three_hundred_characters]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
| `verify.ansi_colour_and_over_long_lines_are_flattened_in_the_result` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.ansi_colour_and_over_long_lines_are_flattened_in_the_result]` | over the fakes |
| `verify.a_red_command_with_a_green_looking_last_line_names_its_exit_code` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_red_command_with_a_green_looking_last_line_names_its_exit_code]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
| `verify.a_command_killed_by_a_signal_is_reported_as_that_signal` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_command_killed_by_a_signal_is_reported_as_that_signal]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
| `verify.a_signal_style_code_from_the_runner_is_labelled_with_its_name` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_signal_style_code_from_the_runner_is_labelled_with_its_name]` | over the fakes |
| `verify.an_unknown_negative_code_falls_back_to_the_bare_number` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.an_unknown_negative_code_falls_back_to_the_bare_number]` | over the fakes |
| `verify.the_exit_code_survives_over_long_and_ansi_stream_content` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.the_exit_code_survives_over_long_and_ansi_stream_content]` | over the fakes |
| `verify.a_green_stdout_under_an_unrelated_stderr_line_still_leads_with_the_code` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_green_stdout_under_an_unrelated_stderr_line_still_leads_with_the_code]` | over the fakes |
| `verify.a_crlf_diagnostic_leaves_no_carriage_return_in_the_tail` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_crlf_diagnostic_leaves_no_carriage_return_in_the_tail]` | over the fakes |
| `verify.an_out_of_range_positive_code_is_reported_verbatim` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.an_out_of_range_positive_code_is_reported_verbatim]` | over the fakes |
| `verify.a_red_argv_command_keeps_its_sequence_and_shows_its_joined_argv` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_red_argv_command_keeps_its_sequence_and_shows_its_joined_argv]` | over the fakes |
| `verify.only_the_red_row_after_green_rows_gains_an_exit_code` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.only_the_red_row_after_green_rows_gains_an_exit_code]` | over the fakes |
| `verify.a_command_that_cannot_be_launched_raises_verify_error` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_command_that_cannot_be_launched_raises_verify_error]` | over the fakes |
| `verify.an_unrunnable_command_raises_verify_error_too` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.an_unrunnable_command_raises_verify_error_too]` | over the fakes |
| `verify.blank_and_empty_command_entries_are_skipped` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.blank_and_empty_command_entries_are_skipped]` | over the fakes |
| `verify.a_command_of_the_wrong_type_raises_before_anything_runs` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_command_of_the_wrong_type_raises_before_anything_runs]` | over the fakes |
| `verify.commands_that_are_not_iterable_raise_value_error` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.commands_that_are_not_iterable_raise_value_error]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
| `verify.a_missing_relative_or_non_directory_worktree_raises` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_missing_relative_or_non_directory_worktree_raises]` | over the fakes |
| `verify.a_command_string_is_split_into_argv_and_never_handed_to_a_shell` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_command_string_is_split_into_argv_and_never_handed_to_a_shell]` | over the fakes |
| `verify.shell_metacharacters_are_not_interpreted_by_a_real_process` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.shell_metacharacters_are_not_interpreted_by_a_real_process]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
| `verify.argv_sequences_and_a_path_worktree_are_accepted` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.argv_sequences_and_a_path_worktree_are_accepted]` | over the fakes |
| `verify.typecheck_and_lint_run_after_the_suite_in_order` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.typecheck_and_lint_run_after_the_suite_in_order]` | over the fakes |
| `verify.every_lint_command_runs_in_list_order` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.every_lint_command_runs_in_list_order]` | over the fakes |
| `verify.the_snake_case_dump_the_engine_binds_is_read_and_full_suite_is_ignored` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.the_snake_case_dump_the_engine_binds_is_read_and_full_suite_is_ignored]` | over the fakes |
| `verify.no_explore_means_only_the_suite` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.no_explore_means_only_the_suite]` | over the fakes |
| `verify.an_empty_typecheck_and_empty_lint_run_only_the_suite` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.an_empty_typecheck_and_empty_lint_run_only_the_suite]` | over the fakes |
| `verify.a_blank_typecheck_and_blank_lint_entries_are_skipped` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_blank_typecheck_and_blank_lint_entries_are_skipped]` | over the fakes |
| `verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like0` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like0]` | over the fakes |
| `verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like1` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like1]` | over the fakes |
| `verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like2` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like2]` | over the fakes |
| `verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like3` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like3]` | over the fakes |
| `verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like4` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like4]` | over the fakes |
| `verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like5` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like5]` | over the fakes |
| `verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like6` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like6]` | over the fakes |
| `verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like7` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like7]` | over the fakes |
| `verify.a_real_command_that_merely_starts_with_none_letters_still_runs` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_real_command_that_merely_starts_with_none_letters_still_runs]` | over the fakes |
| `verify.a_none_like_verify_command_from_the_cli_is_still_run` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_none_like_verify_command_from_the_cli_is_still_run]` | over the fakes |
| `verify.a_malformed_or_absent_verification_runs_only_the_suite_None` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_malformed_or_absent_verification_runs_only_the_suite_None]` | over the fakes |
| `verify.a_malformed_or_absent_verification_runs_only_the_suite_nonsense` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_malformed_or_absent_verification_runs_only_the_suite_nonsense]` | over the fakes |
| `verify.a_malformed_or_absent_verification_runs_only_the_suite_7` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_malformed_or_absent_verification_runs_only_the_suite_7]` | over the fakes |
| `verify.a_malformed_or_absent_verification_runs_only_the_suite_explore3` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_malformed_or_absent_verification_runs_only_the_suite_explore3]` | over the fakes |
| `verify.a_malformed_or_absent_verification_runs_only_the_suite_explore4` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_malformed_or_absent_verification_runs_only_the_suite_explore4]` | over the fakes |
| `verify.a_malformed_or_absent_verification_runs_only_the_suite_explore5` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_malformed_or_absent_verification_runs_only_the_suite_explore5]` | over the fakes |
| `verify.a_malformed_or_absent_verification_runs_only_the_suite_explore6` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_malformed_or_absent_verification_runs_only_the_suite_explore6]` | over the fakes |
| `verify.a_malformed_or_absent_verification_runs_only_the_suite_explore7` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_malformed_or_absent_verification_runs_only_the_suite_explore7]` | over the fakes |
| `verify.a_malformed_or_absent_verification_runs_only_the_suite_explore8` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_malformed_or_absent_verification_runs_only_the_suite_explore8]` | over the fakes |
| `verify.a_malformed_or_absent_verification_runs_only_the_suite_explore9` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_malformed_or_absent_verification_runs_only_the_suite_explore9]` | over the fakes |
| `verify.a_malformed_or_absent_verification_runs_only_the_suite_explore10` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_malformed_or_absent_verification_runs_only_the_suite_explore10]` | over the fakes |
| `verify.a_wrong_type_explore_entry_raises_before_anything_runs_verification0` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_wrong_type_explore_entry_raises_before_anything_runs_verification0]` | over the fakes |
| `verify.a_wrong_type_explore_entry_raises_before_anything_runs_verification1` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_wrong_type_explore_entry_raises_before_anything_runs_verification1]` | over the fakes |
| `verify.a_wrong_type_explore_entry_raises_before_anything_runs_verification2` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_wrong_type_explore_entry_raises_before_anything_runs_verification2]` | over the fakes |
| `verify.a_wrong_type_explore_entry_raises_before_anything_runs_verification3` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_wrong_type_explore_entry_raises_before_anything_runs_verification3]` | over the fakes |
| `verify.a_wrong_type_explore_entry_raises_before_anything_runs_verification4` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_wrong_type_explore_entry_raises_before_anything_runs_verification4]` | over the fakes |
| `verify.a_wrong_type_explore_entry_raises_before_anything_runs_verification5` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_wrong_type_explore_entry_raises_before_anything_runs_verification5]` | over the fakes |
| `verify.a_failing_typecheck_fails_the_suite_and_stops_lint` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_failing_typecheck_fails_the_suite_and_stops_lint]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
| `verify.a_silent_failing_typecheck_still_carries_a_tail_and_a_detail` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_silent_failing_typecheck_still_carries_a_tail_and_a_detail]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
| `verify.a_failing_lint_after_a_green_typecheck_names_the_lint_command` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_failing_lint_after_a_green_typecheck_names_the_lint_command]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
| `verify.a_red_suite_command_stops_before_typecheck_runs` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_red_suite_command_stops_before_typecheck_runs]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
| `verify.an_unlaunchable_typecheck_raises_verify_error` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.an_unlaunchable_typecheck_raises_verify_error]` | over the fakes |
| `verify.the_engine_binds_the_real_explore_dump_into_the_run` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.the_engine_binds_the_real_explore_dump_into_the_run]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
| `verify.the_engine_binds_no_explore_when_the_workflow_has_no_explore_phase` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.the_engine_binds_no_explore_when_the_workflow_has_no_explore_phase]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
| `verify.a_red_commands_full_streams_are_logged_verbatim_under_its_header` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_red_commands_full_streams_are_logged_verbatim_under_its_header]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
| `verify.a_clean_suite_keeps_both_logs_with_one_section_per_command_in_order` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_clean_suite_keeps_both_logs_with_one_section_per_command_in_order]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
| `verify.a_command_after_a_red_one_never_runs_and_gets_no_section` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_command_after_a_red_one_never_runs_and_gets_no_section]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
| `verify.no_log_dir_writes_nothing_and_returns_the_same_result` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.no_log_dir_writes_nothing_and_returns_the_same_result]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes: the logs are asked nothing (`snapshots`) and hold no file in the worktree (`dirs`); the real commands in `C`; the real data folder is not observed |
| `verify.a_stream_without_a_trailing_newline_still_ends_its_section_on_a_line_of_its_own` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_stream_without_a_trailing_newline_still_ends_its_section_on_a_line_of_its_own]` | over the fakes |
| `verify.an_unlaunchable_command_keeps_the_sections_of_the_commands_before_it` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.an_unlaunchable_command_keeps_the_sections_of_the_commands_before_it]` | over the fakes |
| `verify.an_unlaunchable_first_command_leaves_both_logs_present_and_empty` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.an_unlaunchable_first_command_leaves_both_logs_present_and_empty]` | over the fakes |
| `verify.explore_typecheck_and_lint_get_sections_after_the_suite` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.explore_typecheck_and_lint_get_sections_after_the_suite]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
| `verify.a_huge_output_is_logged_in_full` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_huge_output_is_logged_in_full]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
| `verify.undecodable_output_is_logged_with_replacement_characters` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.undecodable_output_is_logged_with_replacement_characters]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
| `verify.an_unwritable_log_dir_raises_before_any_command_runs` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.an_unwritable_log_dir_raises_before_any_command_runs]` | over the fakes |
| `verify.run_command_overlays_both_ids_on_the_inherited_environment` | replayed | `C::test_each_run_command_case_answers_what_am_recorded[verify.run_command_overlays_both_ids_on_the_inherited_environment]` | the parent environment is the case's `env` step |
| `verify.run_command_overlay_replaces_a_stale_inherited_id` | replayed | `C::test_each_run_command_case_answers_what_am_recorded[verify.run_command_overlay_replaces_a_stale_inherited_id]` | the parent environment is the case's `env` step |
| `verify.run_command_without_env_never_leaks_an_inherited_id` | replayed | `C::test_each_run_command_case_answers_what_am_recorded[verify.run_command_without_env_never_leaks_an_inherited_id]` | the parent environment is the case's `env` step |
| `verify.run_command_overlay_with_one_id_still_drops_the_other_inherited_one` | replayed | `C::test_each_run_command_case_answers_what_am_recorded[verify.run_command_overlay_with_one_id_still_drops_the_other_inherited_one]` | the parent environment is the case's `env` step |
| `verify.run_command_does_not_change_the_parents_environment` | replayed | `C::test_each_run_command_case_answers_what_am_recorded[verify.run_command_does_not_change_the_parents_environment]` | the parent environment is the case's `env` step |
| `verify.both_ids_reach_every_planned_command_including_explore_extras` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.both_ids_reach_every_planned_command_including_explore_extras]` | over the fakes |
| `verify.no_ids_call_a_strict_two_parameter_runner_exactly_as_before` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.no_ids_call_a_strict_two_parameter_runner_exactly_as_before]` | over the fakes |
| `verify.the_overlay_holds_only_the_present_ids_ids0_overlay0` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.the_overlay_holds_only_the_present_ids_ids0_overlay0]` | over the fakes |
| `verify.the_overlay_holds_only_the_present_ids_ids1_overlay1` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.the_overlay_holds_only_the_present_ids_ids1_overlay1]` | over the fakes |
| `verify.the_overlay_holds_only_the_present_ids_ids2_overlay2` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.the_overlay_holds_only_the_present_ids_ids2_overlay2]` | over the fakes |
| `verify.the_overlay_holds_only_the_present_ids_ids3_overlay3` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.the_overlay_holds_only_the_present_ids_ids3_overlay3]` | over the fakes |
| `verify.blank_ids_count_as_absent_ids0` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.blank_ids_count_as_absent_ids0]` | over the fakes |
| `verify.blank_ids_count_as_absent_ids1` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.blank_ids_count_as_absent_ids1]` | over the fakes |
| `verify.blank_ids_count_as_absent_ids2` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.blank_ids_count_as_absent_ids2]` | over the fakes |
| `verify.a_non_string_id_raises_before_anything_runs_card_123` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_non_string_id_raises_before_anything_runs_card_123]` | over the fakes |
| `verify.a_non_string_id_raises_before_anything_runs_run_id_value1` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_non_string_id_raises_before_anything_runs_run_id_value1]` | over the fakes |
| `verify.a_non_string_id_raises_before_anything_runs_card_c_1` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_non_string_id_raises_before_anything_runs_card_c_1]` | over the fakes |
| `verify.a_non_string_id_raises_before_the_logs_are_started` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.a_non_string_id_raises_before_the_logs_are_started]` | over the fakes: the folder holds no log file after the raise (`dirs`) |
| `verify.ids_do_not_change_the_result_or_the_logs` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.ids_do_not_change_the_result_or_the_logs]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
| `verify.the_default_runner_exports_both_ids_to_a_real_command` | replayed | `S::test_each_run_suite_case_answers_what_am_recorded[verify.the_default_runner_exports_both_ids_to_a_real_command]`, `C::test_each_recorded_command_runs_as_the_suite_replay_says` | over the fakes; the real commands in `C` |
