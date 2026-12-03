# Seam map: verify's recorded cases

Source: card `b17113d5`; the steps' seam recording, `tests/scenario/recordings/seams/steps.json`, made by `am` at
`74cc2a0` (format 1); milestone design l. 133-136. The card names no `am` test file, so this page has no `am` test
rows: one row per recorded `verify` case, in the recording's order.

A pure case is one whose every step calls `last_line`, `plain_text`, `command_diagnostic` or `exit_label` with its
recorded arguments; its replay calls the function of that name with them and compares each answer with the recorded
one.

## Findings

1. 102 of the 119 `verify` cases drive `run_suite` or `run_command` and are not replayed here; they need the runner
   and the suite. Closed by card `4ecbfcef`.

## Tests

Abbreviations: `A` is `tests/modules/workflow/application/logic/test_command_output_replay.py`.

`A::test_every_verify_case_is_accounted_for` fails the gate when the recording's `verify` cases change: 119 unique
ids; 17 pure cases, per first call `last_line` 3, `plain_text` 3, `command_diagnostic` 4 and `exit_label` 7; and every
other case has a `run_suite` or `run_command` step.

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
| `verify.a_single_green_command_passes_with_its_last_stdout_line` | left | — | card 03.4.2.2: run_suite |
| `verify.every_green_command_runs_in_order` | left | — | card 03.4.2.2: run_suite |
| `verify.commands_run_with_cwd_set_to_the_worktree` | left | — | card 03.4.2.2: run_suite |
| `verify.an_empty_command_list_passes_with_nothing_verified` | left | — | card 03.4.2.2: run_suite |
| `verify.run_suite_leaves_the_worktree_and_the_repo_untouched` | left | — | card 03.4.2.2: run_suite |
| `verify.a_red_command_reports_its_stderr_line` | left | — | card 03.4.2.2: run_suite |
| `verify.a_red_command_with_a_stdout_only_diagnostic_reports_that_stdout_line` | left | — | card 03.4.2.2: run_suite |
| `verify.a_red_command_stops_the_commands_after_it` | left | — | card 03.4.2.2: run_suite |
| `verify.a_silent_red_command_still_carries_a_tail_and_a_detail` | left | — | card 03.4.2.2: run_suite |
| `verify.undecodable_output_is_replaced_rather_than_crashing_the_step` | left | — | card 03.4.2.2: run_suite |
| `verify.a_huge_real_output_is_capped_at_three_hundred_characters` | left | — | card 03.4.2.2: run_suite |
| `verify.ansi_colour_and_over_long_lines_are_flattened_in_the_result` | left | — | card 03.4.2.2: run_suite |
| `verify.a_red_command_with_a_green_looking_last_line_names_its_exit_code` | left | — | card 03.4.2.2: run_suite |
| `verify.a_command_killed_by_a_signal_is_reported_as_that_signal` | left | — | card 03.4.2.2: run_suite |
| `verify.a_signal_style_code_from_the_runner_is_labelled_with_its_name` | left | — | card 03.4.2.2: run_suite |
| `verify.an_unknown_negative_code_falls_back_to_the_bare_number` | left | — | card 03.4.2.2: run_suite |
| `verify.the_exit_code_survives_over_long_and_ansi_stream_content` | left | — | card 03.4.2.2: run_suite |
| `verify.a_green_stdout_under_an_unrelated_stderr_line_still_leads_with_the_code` | left | — | card 03.4.2.2: run_suite |
| `verify.a_crlf_diagnostic_leaves_no_carriage_return_in_the_tail` | left | — | card 03.4.2.2: run_suite |
| `verify.an_out_of_range_positive_code_is_reported_verbatim` | left | — | card 03.4.2.2: run_suite |
| `verify.a_red_argv_command_keeps_its_sequence_and_shows_its_joined_argv` | left | — | card 03.4.2.2: run_suite |
| `verify.only_the_red_row_after_green_rows_gains_an_exit_code` | left | — | card 03.4.2.2: run_suite |
| `verify.a_command_that_cannot_be_launched_raises_verify_error` | left | — | card 03.4.2.2: run_suite |
| `verify.an_unrunnable_command_raises_verify_error_too` | left | — | card 03.4.2.2: run_suite |
| `verify.blank_and_empty_command_entries_are_skipped` | left | — | card 03.4.2.2: run_suite |
| `verify.a_command_of_the_wrong_type_raises_before_anything_runs` | left | — | card 03.4.2.2: run_suite |
| `verify.commands_that_are_not_iterable_raise_value_error` | left | — | card 03.4.2.2: run_suite |
| `verify.a_missing_relative_or_non_directory_worktree_raises` | left | — | card 03.4.2.2: run_suite |
| `verify.a_command_string_is_split_into_argv_and_never_handed_to_a_shell` | left | — | card 03.4.2.2: run_suite |
| `verify.shell_metacharacters_are_not_interpreted_by_a_real_process` | left | — | card 03.4.2.2: run_suite |
| `verify.argv_sequences_and_a_path_worktree_are_accepted` | left | — | card 03.4.2.2: run_suite |
| `verify.typecheck_and_lint_run_after_the_suite_in_order` | left | — | card 03.4.2.2: run_suite |
| `verify.every_lint_command_runs_in_list_order` | left | — | card 03.4.2.2: run_suite |
| `verify.the_snake_case_dump_the_engine_binds_is_read_and_full_suite_is_ignored` | left | — | card 03.4.2.2: run_suite |
| `verify.no_explore_means_only_the_suite` | left | — | card 03.4.2.2: run_suite |
| `verify.an_empty_typecheck_and_empty_lint_run_only_the_suite` | left | — | card 03.4.2.2: run_suite |
| `verify.a_blank_typecheck_and_blank_lint_entries_are_skipped` | left | — | card 03.4.2.2: run_suite |
| `verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like0` | left | — | card 03.4.2.2: run_suite |
| `verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like1` | left | — | card 03.4.2.2: run_suite |
| `verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like2` | left | — | card 03.4.2.2: run_suite |
| `verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like3` | left | — | card 03.4.2.2: run_suite |
| `verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like4` | left | — | card 03.4.2.2: run_suite |
| `verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like5` | left | — | card 03.4.2.2: run_suite |
| `verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like6` | left | — | card 03.4.2.2: run_suite |
| `verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like7` | left | — | card 03.4.2.2: run_suite |
| `verify.a_real_command_that_merely_starts_with_none_letters_still_runs` | left | — | card 03.4.2.2: run_suite |
| `verify.a_none_like_verify_command_from_the_cli_is_still_run` | left | — | card 03.4.2.2: run_suite |
| `verify.a_malformed_or_absent_verification_runs_only_the_suite_None` | left | — | card 03.4.2.2: run_suite |
| `verify.a_malformed_or_absent_verification_runs_only_the_suite_nonsense` | left | — | card 03.4.2.2: run_suite |
| `verify.a_malformed_or_absent_verification_runs_only_the_suite_7` | left | — | card 03.4.2.2: run_suite |
| `verify.a_malformed_or_absent_verification_runs_only_the_suite_explore3` | left | — | card 03.4.2.2: run_suite |
| `verify.a_malformed_or_absent_verification_runs_only_the_suite_explore4` | left | — | card 03.4.2.2: run_suite |
| `verify.a_malformed_or_absent_verification_runs_only_the_suite_explore5` | left | — | card 03.4.2.2: run_suite |
| `verify.a_malformed_or_absent_verification_runs_only_the_suite_explore6` | left | — | card 03.4.2.2: run_suite |
| `verify.a_malformed_or_absent_verification_runs_only_the_suite_explore7` | left | — | card 03.4.2.2: run_suite |
| `verify.a_malformed_or_absent_verification_runs_only_the_suite_explore8` | left | — | card 03.4.2.2: run_suite |
| `verify.a_malformed_or_absent_verification_runs_only_the_suite_explore9` | left | — | card 03.4.2.2: run_suite |
| `verify.a_malformed_or_absent_verification_runs_only_the_suite_explore10` | left | — | card 03.4.2.2: run_suite |
| `verify.a_wrong_type_explore_entry_raises_before_anything_runs_verification0` | left | — | card 03.4.2.2: run_suite |
| `verify.a_wrong_type_explore_entry_raises_before_anything_runs_verification1` | left | — | card 03.4.2.2: run_suite |
| `verify.a_wrong_type_explore_entry_raises_before_anything_runs_verification2` | left | — | card 03.4.2.2: run_suite |
| `verify.a_wrong_type_explore_entry_raises_before_anything_runs_verification3` | left | — | card 03.4.2.2: run_suite |
| `verify.a_wrong_type_explore_entry_raises_before_anything_runs_verification4` | left | — | card 03.4.2.2: run_suite |
| `verify.a_wrong_type_explore_entry_raises_before_anything_runs_verification5` | left | — | card 03.4.2.2: run_suite |
| `verify.a_failing_typecheck_fails_the_suite_and_stops_lint` | left | — | card 03.4.2.2: run_suite |
| `verify.a_silent_failing_typecheck_still_carries_a_tail_and_a_detail` | left | — | card 03.4.2.2: run_suite |
| `verify.a_failing_lint_after_a_green_typecheck_names_the_lint_command` | left | — | card 03.4.2.2: run_suite |
| `verify.a_red_suite_command_stops_before_typecheck_runs` | left | — | card 03.4.2.2: run_suite |
| `verify.an_unlaunchable_typecheck_raises_verify_error` | left | — | card 03.4.2.2: run_suite |
| `verify.the_engine_binds_the_real_explore_dump_into_the_run` | left | — | card 03.4.2.2: run_suite |
| `verify.the_engine_binds_no_explore_when_the_workflow_has_no_explore_phase` | left | — | card 03.4.2.2: run_suite |
| `verify.a_red_commands_full_streams_are_logged_verbatim_under_its_header` | left | — | card 03.4.2.2: run_suite |
| `verify.a_clean_suite_keeps_both_logs_with_one_section_per_command_in_order` | left | — | card 03.4.2.2: run_suite |
| `verify.a_command_after_a_red_one_never_runs_and_gets_no_section` | left | — | card 03.4.2.2: run_suite |
| `verify.no_log_dir_writes_nothing_and_returns_the_same_result` | left | — | card 03.4.2.2: run_suite |
| `verify.a_stream_without_a_trailing_newline_still_ends_its_section_on_a_line_of_its_own` | left | — | card 03.4.2.2: run_suite |
| `verify.an_unlaunchable_command_keeps_the_sections_of_the_commands_before_it` | left | — | card 03.4.2.2: run_suite |
| `verify.an_unlaunchable_first_command_leaves_both_logs_present_and_empty` | left | — | card 03.4.2.2: run_suite |
| `verify.explore_typecheck_and_lint_get_sections_after_the_suite` | left | — | card 03.4.2.2: run_suite |
| `verify.a_huge_output_is_logged_in_full` | left | — | card 03.4.2.2: run_suite |
| `verify.undecodable_output_is_logged_with_replacement_characters` | left | — | card 03.4.2.2: run_suite |
| `verify.an_unwritable_log_dir_raises_before_any_command_runs` | left | — | card 03.4.2.2: run_suite |
| `verify.run_command_overlays_both_ids_on_the_inherited_environment` | left | — | card 03.4.2.2: run_command |
| `verify.run_command_overlay_replaces_a_stale_inherited_id` | left | — | card 03.4.2.2: run_command |
| `verify.run_command_without_env_never_leaks_an_inherited_id` | left | — | card 03.4.2.2: run_command |
| `verify.run_command_overlay_with_one_id_still_drops_the_other_inherited_one` | left | — | card 03.4.2.2: run_command |
| `verify.run_command_does_not_change_the_parents_environment` | left | — | card 03.4.2.2: run_command |
| `verify.both_ids_reach_every_planned_command_including_explore_extras` | left | — | card 03.4.2.2: run_suite |
| `verify.no_ids_call_a_strict_two_parameter_runner_exactly_as_before` | left | — | card 03.4.2.2: run_suite |
| `verify.the_overlay_holds_only_the_present_ids_ids0_overlay0` | left | — | card 03.4.2.2: run_suite |
| `verify.the_overlay_holds_only_the_present_ids_ids1_overlay1` | left | — | card 03.4.2.2: run_suite |
| `verify.the_overlay_holds_only_the_present_ids_ids2_overlay2` | left | — | card 03.4.2.2: run_suite |
| `verify.the_overlay_holds_only_the_present_ids_ids3_overlay3` | left | — | card 03.4.2.2: run_suite |
| `verify.blank_ids_count_as_absent_ids0` | left | — | card 03.4.2.2: run_suite |
| `verify.blank_ids_count_as_absent_ids1` | left | — | card 03.4.2.2: run_suite |
| `verify.blank_ids_count_as_absent_ids2` | left | — | card 03.4.2.2: run_suite |
| `verify.a_non_string_id_raises_before_anything_runs_card_123` | left | — | card 03.4.2.2: run_suite |
| `verify.a_non_string_id_raises_before_anything_runs_run_id_value1` | left | — | card 03.4.2.2: run_suite |
| `verify.a_non_string_id_raises_before_anything_runs_card_c_1` | left | — | card 03.4.2.2: run_suite |
| `verify.a_non_string_id_raises_before_the_logs_are_started` | left | — | card 03.4.2.2: run_suite |
| `verify.ids_do_not_change_the_result_or_the_logs` | left | — | card 03.4.2.2: run_suite |
| `verify.the_default_runner_exports_both_ids_to_a_real_command` | left | — | card 03.4.2.2: run_suite |
