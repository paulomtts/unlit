# Test map: `am` `tests/steps/test_verify.py`

Source: `am` at `74cc2a0`, `tests/steps/test_verify.py`. Card `b17113d5`.

Abbreviations: `O` is `tests/modules/workflow/application/logic/test_command_output.py`, `P` is
`tests/modules/workflow/application/logic/test_command_plan.py`, `R` is
`tests/modules/workflow/domain/test_command_result.py`, `E` is `tests/modules/workflow/domain/test_errors.py`.

## Findings

1. `plan_explore_commands` plans an Explore entry whose program resolves to nothing (`am` skips it through
   `_explore_command_runnable`, PATH and the worktree). No test yet proves such an entry is skipped. Closed by card
   `4ecbfcef`.
2. `child_environment` takes the parent environment as a parameter; nothing yet passes the real environment, and no
   test proves a real child sees `UNLIT_RUN_ID` and `UNLIT_CARD_ID` or never inherits a stale one. Closed by card
   `4ecbfcef`.
3. `is_none_like` also matches a real program whose name starts with `none`, `null`, `nil` or `n/a` followed by a
   non-word character (`null-check`, `nil.sh`, `none-lint`), so Explore naming such a program would see it skipped.
   This is `am`'s behaviour, no `am` test or recording pins otherwise, and a user's `--verify` command is never
   filtered. Milestone 4, the maintainer's call.
4. The planning `ValueError`s say `verify.run_suite` although the functions that raise them are the planners; the text
   is kept because the seam recording's raised messages carry it. None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `steps/verify.py`: `ELLIPSIS`, `NO_OUTPUT`, `last_line`, `plain_text`, `command_diagnostic`, `exit_label` | `unlit/modules/workflow/application/logic/command_output.py` |
| `steps/verify.py`: `RUN_ID_ENV` (now `"UNLIT_RUN_ID"`), `CARD_ID_ENV` (now `"UNLIT_CARD_ID"`), `_argv_for` → `argv_for`, `_plan_commands` → `plan_commands`, `_is_none_like` → `is_none_like`, `_plan_explore_commands` → `plan_explore_commands` (no `worktree_path`, no PATH check), `_id_overlay` → `id_overlay`, `_child_environment` → `child_environment` (takes the parent environment), `_field` (a private helper) | `unlit/modules/workflow/application/logic/command_plan.py` |
| `steps/verify.py`: `CommandResult` | `unlit/modules/workflow/domain/command_result.py` |
| `steps/verify.py`: `VerifyError` | `unlit/modules/workflow/domain/errors.py` |
| `steps/verify.py`: `_explore_command_runnable`, `_required_worktree`, `CommandRunner`, `run_command`, `DETAIL_MAX`, `_display`, `STDOUT_LOG`, `STDERR_LOG`, `_start_logs`, `_append_section`, `_log_command`, `run_suite` | card 03.4.2.2 (`4ecbfcef`) |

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
| `test_a_single_green_command_passes_with_its_last_stdout_line:151` | left | — | card 03.4.2.2; it runs `run_suite` against a real process |
| `test_every_green_command_runs_in_order:159` | left | — | card 03.4.2.2; it runs `run_suite` against a real process |
| `test_commands_run_with_cwd_set_to_the_worktree:169` | left | — | card 03.4.2.2; it runs `run_suite` against a real process |
| `test_an_empty_command_list_passes_with_nothing_verified:177` | left | — | card 03.4.2.2; it drives `run_suite` with no command; the planning half: `P::test_plan_commands_keeps_entries_in_order_and_drops_blanks` |
| `test_run_suite_leaves_the_worktree_and_the_repo_untouched:187` | left | — | card 03.4.2.2; it runs `run_suite` against a real process in a git repository |
| `test_a_red_command_reports_its_stderr_line:212` | left | — | card 03.4.2.2; it runs `run_suite` against a real process |
| `test_a_red_command_with_a_stdout_only_diagnostic_reports_that_stdout_line:230` | left | — | card 03.4.2.2; it runs `run_suite` against a real process |
| `test_a_red_command_stops_the_commands_after_it:244` | left | — | card 03.4.2.2; it runs `run_suite` against a real process |
| `test_a_silent_red_command_still_carries_a_tail_and_a_detail:254` | left | — | card 03.4.2.2; it runs `run_suite` against a real process |
| `test_undecodable_output_is_replaced_rather_than_crashing_the_step:261` | left | — | card 03.4.2.2; it runs `run_suite` against a real process |
| `test_a_huge_real_output_is_capped_at_three_hundred_characters:268` | left | — | card 03.4.2.2; it runs `run_suite` against a real process |
| `test_ansi_colour_and_over_long_lines_are_flattened_in_the_result:274` | left | — | card 03.4.2.2; it drives `run_suite` with a recording runner; the reading half: `O::test_plain_text_strips_ansi_sequences_and_control_characters` |
| `test_a_red_command_with_a_green_looking_last_line_names_its_exit_code:289` | left | — | card 03.4.2.2; it runs `run_suite` against a real process |
| `test_a_command_killed_by_a_signal_is_reported_as_that_signal:303` | left | — | card 03.4.2.2; it runs `run_suite` against a real process killed by a signal; the reading half: `O::test_exit_label_names_the_signal_of_a_negative_code` |
| `test_a_signal_style_code_from_the_runner_is_labelled_with_its_name:315` | left | — | card 03.4.2.2; it drives `run_suite` with a recording runner; the reading half: `O::test_exit_label_names_the_signal_of_a_negative_code` |
| `test_an_unknown_negative_code_falls_back_to_the_bare_number:337` | left | — | card 03.4.2.2; it drives `run_suite` with a recording runner; the reading half: `O::test_exit_label_falls_back_to_the_bare_number_for_an_unknown_signal` |
| `test_the_exit_code_survives_over_long_and_ansi_stream_content:346` | left | — | card 03.4.2.2; it drives `run_suite` with a recording runner |
| `test_a_green_stdout_under_an_unrelated_stderr_line_still_leads_with_the_code:363` | left | — | card 03.4.2.2; it drives `run_suite` with a recording runner |
| `test_a_crlf_diagnostic_leaves_no_carriage_return_in_the_tail:383` | left | — | card 03.4.2.2; it drives `run_suite` with a recording runner; the reading half: `O::test_last_line_drops_the_carriage_return_of_crlf_output` |
| `test_an_out_of_range_positive_code_is_reported_verbatim:392` | left | — | card 03.4.2.2; it drives `run_suite` with a recording runner; the reading half: `O::test_exit_label_formats_codes_verbatim` |
| `test_a_red_argv_command_keeps_its_sequence_and_shows_its_joined_argv:401` | left | — | card 03.4.2.2; it drives `run_suite` with a recording runner |
| `test_only_the_red_row_after_green_rows_gains_an_exit_code:419` | left | — | card 03.4.2.2; it drives `run_suite` with a recording runner |
| `test_a_command_that_cannot_be_launched_raises_verify_error:436` | left | — | card 03.4.2.2; it needs `run_suite` to raise `VerifyError` for a runner that cannot launch; the error itself: `E::test_a_verify_error_names_its_argv` |
| `test_an_unrunnable_command_raises_verify_error_too:449` | left | — | card 03.4.2.2; it needs `run_suite` to raise `VerifyError` for a runner that cannot launch; the error itself: `E::test_a_verify_error_names_its_argv` |
| `test_blank_and_empty_command_entries_are_skipped:471` | left | — | card 03.4.2.2; it drives `run_suite` with a recording runner; the planning half: `P::test_plan_commands_keeps_entries_in_order_and_drops_blanks` |
| `test_a_command_of_the_wrong_type_raises_before_anything_runs:481` | left | — | card 03.4.2.2; it drives `run_suite` with a recording runner; the planning half: `P::test_plan_commands_refuses_a_malformed_list_before_planning_any` |
| `test_commands_that_are_not_iterable_raise_value_error:490` | reshaped | `P::test_plan_commands_refuses_a_malformed_list_before_planning_any` | the row `7`; `run_suite` itself is card 03.4.2.2's |
| `test_a_missing_relative_or_non_directory_worktree_raises:495` | left | — | card 03.4.2.2; `_required_worktree` checks the filesystem |
| `test_a_command_string_is_split_into_argv_and_never_handed_to_a_shell:508` | reshaped | `P::test_plan_commands_keeps_entries_in_order_and_drops_blanks` | it asserts only the argv: the row `a redirect and quoted words stay argv words` |
| `test_shell_metacharacters_are_not_interpreted_by_a_real_process:522` | left | — | card 03.4.2.2; it runs `run_suite` against a real process; the planning half: `P::test_argv_for` |
| `test_argv_sequences_and_a_path_worktree_are_accepted:532` | left | — | card 03.4.2.2; it drives `run_suite` with a recording runner and a `Path` worktree; the planning half: `P::test_plan_commands_keeps_entries_in_order_and_drops_blanks` |
| `test_run_suite_takes_explore_by_name_before_the_keyword_only_runner:547` | left | — | card 03.4.2.2; it pins `run_suite`'s signature |
| `test_typecheck_and_lint_run_after_the_suite_in_order:573` | left | — | card 03.4.2.2; it drives `run_suite` with a recording runner; the planning half: `P::test_plan_explore_commands` |
| `test_every_lint_command_runs_in_list_order:598` | left | — | card 03.4.2.2; it drives `run_suite` with a recording runner; the planning half: `P::test_plan_explore_commands` |
| `test_the_snake_case_dump_the_engine_binds_is_read_and_full_suite_is_ignored:615` | left | — | card 03.4.2.2; it drives `run_suite` with a recording runner; the planning half: `P::test_plan_explore_commands` |
| `test_no_explore_means_only_the_suite:636` | left | — | card 03.4.2.2; it drives `run_suite` with a recording runner; the planning half: `P::test_plan_explore_commands` |
| `test_an_empty_typecheck_and_empty_lint_run_only_the_suite:643` | left | — | card 03.4.2.2; it drives `run_suite` with a recording runner; the planning half: `P::test_plan_explore_commands` |
| `test_a_blank_typecheck_and_blank_lint_entries_are_skipped:657` | left | — | card 03.4.2.2; it drives `run_suite` with a recording runner; the planning half: `P::test_plan_explore_commands` |
| `test_a_none_like_typecheck_or_lint_entry_is_skipped_not_run:684` | left | — | card 03.4.2.2; it drives `run_suite` with a recording runner; the planning half: `P::test_plan_explore_commands` |
| `test_a_real_command_that_merely_starts_with_none_letters_still_runs:702` | left | — | card 03.4.2.2; it fakes `shutil.which`, and the PATH check is card 03.4.2.2's (Finding 1); the planning half: `P::test_plan_explore_commands` |
| `test_a_none_like_verify_command_from_the_cli_is_still_run:712` | reshaped | `P::test_plan_commands_keeps_entries_in_order_and_drops_blanks` | it asserts only the argv: the row `a none-like command of the card is planned as given` |
| `test_a_malformed_or_absent_verification_runs_only_the_suite:736` | left | — | card 03.4.2.2; it drives `run_suite` with a recording runner; the planning half: `P::test_plan_explore_commands` |
| `test_a_wrong_type_explore_entry_raises_before_anything_runs:757` | left | — | card 03.4.2.2; it drives `run_suite` with a recording runner; the planning half: `P::test_plan_explore_commands_refuses_a_wrong_typed_entry` |
| `test_a_failing_typecheck_fails_the_suite_and_stops_lint:771` | left | — | card 03.4.2.2; it runs `run_suite` against a real process |
| `test_a_silent_failing_typecheck_still_carries_a_tail_and_a_detail:799` | left | — | card 03.4.2.2; it runs `run_suite` against a real process |
| `test_a_failing_lint_after_a_green_typecheck_names_the_lint_command:814` | left | — | card 03.4.2.2; it runs `run_suite` against a real process |
| `test_a_red_suite_command_stops_before_typecheck_runs:834` | left | — | card 03.4.2.2; it runs `run_suite` against a real process |
| `test_an_unlaunchable_typecheck_raises_verify_error:847` | left | — | card 03.4.2.2; it needs `run_suite` to raise `VerifyError` for an Explore command that cannot launch |
| `test_the_engine_binds_the_real_explore_dump_into_the_run:867` | left | — | card 03.4.2.2; it runs the engine's walk |
| `test_the_engine_binds_no_explore_when_the_workflow_has_no_explore_phase:895` | left | — | card 03.4.2.2; it runs the engine's walk |
| `test_a_red_commands_full_streams_are_logged_verbatim_under_its_header:935` | left | — | card 03.4.2.2; it writes and reads the logs of `run_suite` |
| `test_a_clean_suite_keeps_both_logs_with_one_section_per_command_in_order:957` | left | — | card 03.4.2.2; it writes and reads the logs of `run_suite` |
| `test_a_command_after_a_red_one_never_runs_and_gets_no_section:978` | left | — | card 03.4.2.2; it writes and reads the logs of `run_suite` |
| `test_no_log_dir_writes_nothing_and_returns_the_same_result:995` | left | — | card 03.4.2.2; it writes and reads the logs of `run_suite` |
| `test_a_stream_without_a_trailing_newline_still_ends_its_section_on_a_line_of_its_own:1014` | left | — | card 03.4.2.2; it writes and reads the logs of `run_suite` |
| `test_an_unlaunchable_command_keeps_the_sections_of_the_commands_before_it:1038` | left | — | card 03.4.2.2; it writes and reads the logs of `run_suite` |
| `test_an_unlaunchable_first_command_leaves_both_logs_present_and_empty:1059` | left | — | card 03.4.2.2; it writes and reads the logs of `run_suite` |
| `test_explore_typecheck_and_lint_get_sections_after_the_suite:1073` | left | — | card 03.4.2.2; it writes and reads the logs of `run_suite` |
| `test_a_huge_output_is_logged_in_full:1096` | left | — | card 03.4.2.2; it writes and reads the logs of `run_suite` |
| `test_undecodable_output_is_logged_with_replacement_characters:1112` | left | — | card 03.4.2.2; it writes and reads the logs of `run_suite` and `run_command` |
| `test_an_unwritable_log_dir_raises_before_any_command_runs:1127` | left | — | card 03.4.2.2; it writes and reads the logs of `run_suite` |
| `test_run_command_overlays_both_ids_on_the_inherited_environment:1163` | left | — | card 03.4.2.2; it runs `run_command` against a real process under the real environment; the planning half: `P::test_child_environment` |
| `test_run_command_overlay_replaces_a_stale_inherited_id:1178` | left | — | card 03.4.2.2; it runs `run_command` against a real process under the real environment; the planning half: `P::test_child_environment` |
| `test_run_command_without_env_never_leaks_an_inherited_id:1193` | left | — | card 03.4.2.2; it runs `run_command` against a real process under the real environment; the planning half: `P::test_child_environment` |
| `test_run_command_overlay_with_one_id_still_drops_the_other_inherited_one:1208` | left | — | card 03.4.2.2; it runs `run_command` against a real process under the real environment; the planning half: `P::test_child_environment` |
| `test_run_command_does_not_change_the_parents_environment:1220` | left | — | card 03.4.2.2; it runs `run_command` against a real process under the real environment; the planning half: `P::test_child_environment_leaves_its_inputs_alone` |
| `test_both_ids_reach_every_planned_command_including_explore_extras:1243` | left | — | card 03.4.2.2; it drives `run_suite` with a recording runner; the planning half: `P::test_id_overlay`, `P::test_plan_explore_commands` |
| `test_no_ids_call_a_strict_two_parameter_runner_exactly_as_before:1269` | left | — | card 03.4.2.2; it drives `run_suite` with a recording runner: the runner's calling convention; the planning half: `P::test_id_overlay` |
| `test_the_overlay_holds_only_the_present_ids:1290` | left | — | card 03.4.2.2; it drives `run_suite` with a recording runner; the planning half: `P::test_id_overlay` |
| `test_blank_ids_count_as_absent:1309` | left | — | card 03.4.2.2; it drives `run_suite` with a recording runner; the planning half: `P::test_id_overlay` |
| `test_a_non_string_id_raises_before_anything_runs:1322` | left | — | card 03.4.2.2; it drives `run_suite` with a recording runner; the planning half: `P::test_id_overlay_refuses_a_non_string_id` |
| `test_a_non_string_id_raises_before_the_logs_are_started:1336` | left | — | card 03.4.2.2; it writes and reads the logs of `run_suite`; the planning half: `P::test_id_overlay_refuses_a_non_string_id` |
| `test_ids_do_not_change_the_result_or_the_logs:1350` | left | — | card 03.4.2.2; it writes and reads the logs of `run_suite` |
| `test_the_default_runner_exports_both_ids_to_a_real_command:1368` | left | — | card 03.4.2.2; it runs `run_suite` against a real process under the real environment; the planning half: `P::test_child_environment`, `P::test_id_overlay` |

## Added

- `P::test_argv_for`: blank and empty entries are `None`; quoted words, `>` and `;` stay argv words; a tuple becomes a
  list.
- `P::test_argv_for_refuses_a_malformed_command`: the exact message of each refusal, `bytes` and `bytearray` refused
  rather than decoded.
- `P::test_an_unsplittable_command_chains_the_split_error`: the `shlex` error is the refusal's cause.
- `P::test_is_none_like`: the eight none-like strings and five that are not; untested in `am` outside `run_suite`.
- `P::test_the_id_variables_speak_as_unlit`: `UNLIT_RUN_ID` and `UNLIT_CARD_ID`.
- `P::test_child_environment_leaves_its_inputs_alone`: neither the parent nor the overlay is mutated, and the child is
  a new dict.
- `R::test_a_command_result_is_a_frozen_value`: field order, equality by value, `FrozenInstanceError`.
- `E::test_a_verify_error_names_its_argv`: `.message`, a copied `.argv`, the exact text, a `RuntimeError`.
