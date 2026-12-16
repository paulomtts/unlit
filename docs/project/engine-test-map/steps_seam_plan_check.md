# Seam map: the `plan_check` step's recorded cases

Source: card `b0619ec5`; the steps' seam recording, `tests/scenario/recordings/seams/steps.json`, made by `am` at
`74cc2a0` (format 1); its 41 cases whose `call` is `plan_check`. The `am` tests behind them are mapped in
[test_plan_check.md](test_plan_check.md).

Each replay undoes the recording's masks per case, with the case folder `<sandbox>/replay/<id>` on disk, read and written
through the real files of a new wired program: `<case>` is the case folder. A masked `<sha:N>` (a `git hash-object` of a plan file) is not compared as a value: two
captures hold equal bytes exactly when their recorded tokens are equal. A raised call is asserted by its class name and
its whole message.

## Findings

1. **On disk.** The cases are replayed over real files in the sandbox since card `f2bbad6f`; a recorded `read_file`
   refusal is the file's mode set to `000` for that call, and its text the real `Permission denied: '<path>'` in place
   of the scripted `EACCES: permission denied` ([test_plan_check.md, Finding 1](test_plan_check.md#findings)). Closed
   by card `f2bbad6f`.

## Tests

Abbreviations: `R` is `tests/modules/workflow/application/services/test_plan_check_replay.py`.

`R::test_every_recorded_plan_check_case_is_replayed` fails the gate when the recording's `plan_check` cases change: 41
unique ids, every step one of `write`, `write_bytes`, `mkdir`, `capture` and `call`, and every call one of
`matches_card`, `pick_plan`, `has_validated_plan`, `find_validated_plan` and `mark_validated`.

| case | verdict | `unlit` test | note |
|---|---|---|---|
| `a_plan_matches_when_the_short_id_is_its_final_segment` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_plan_matches_when_the_short_id_is_its_final_segment]` |  |
| `one_cards_plan_never_answers_for_another` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[one_cards_plan_never_answers_for_another]` |  |
| `only_md_files_match` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[only_md_files_match]` |  |
| `a_missing_or_non_string_filename_matches_nothing` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_missing_or_non_string_filename_matches_nothing]` |  |
| `the_newest_matching_plan_wins` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[the_newest_matching_plan_wins]` |  |
| `pick_plan_is_none_when_nothing_matches` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[pick_plan_is_none_when_nothing_matches]` |  |
| `a_full_uuid_resolves_through_dag_short_id` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_full_uuid_resolves_through_dag_short_id]` |  |
| `an_uppercase_or_malformed_card_id_raises_rather_than_matching_nothing` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[an_uppercase_or_malformed_card_id_raises_rather_than_matching_nothing]` |  |
| `neither_plans_dir_nor_repo_dir_is_a_caller_bug_not_a_first_run` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[neither_plans_dir_nor_repo_dir_is_a_caller_bug_not_a_first_run]` |  |
| `a_missing_plans_directory_is_a_normal_answer_not_a_failure` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_missing_plans_directory_is_a_normal_answer_not_a_failure]` |  |
| `a_listable_directory_with_no_matching_plan_finds_nothing` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_listable_directory_with_no_matching_plan_finds_nothing]` |  |
| `validated_only_when_the_marker_is_literally_present` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[validated_only_when_the_marker_is_literally_present]` |  |
| `a_plan_that_merely_discusses_the_marker_still_counts` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_plan_that_merely_discusses_the_marker_still_counts]` |  |
| `a_near_miss_marker_is_not_validated` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_near_miss_marker_is_not_validated]` |  |
| `the_newest_plan_on_disk_decides` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[the_newest_plan_on_disk_decides]` |  |
| `the_card_may_arrive_as_a_uuid_or_a_mapping` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[the_card_may_arrive_as_a_uuid_or_a_mapping]` |  |
| `the_repo_dir_default_finds_the_plans_under_dot_claude` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[the_repo_dir_default_finds_the_plans_under_dot_claude]` |  |
| `an_unreadable_plan_is_found_but_not_validated_and_says_why` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[an_unreadable_plan_is_found_but_not_validated_and_says_why]` | the recorded `read_file` refusal is the plan's mode `000` for that call; the real refusal's text stands for the scripted one |
| `a_plan_that_is_not_valid_utf8_is_unreadable_not_a_crash` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_plan_that_is_not_valid_utf8_is_unreadable_not_a_crash]` |  |
| `a_directory_named_like_a_plan_is_unreadable_not_a_crash` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_directory_named_like_a_plan_is_unreadable_not_a_crash]` |  |
| `a_plans_dir_that_is_a_file_reports_no_plan` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_plans_dir_that_is_a_file_reports_no_plan]` |  |
| `a_successful_read_carries_no_error_key` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_successful_read_carries_no_error_key]` |  |
| `the_gate_wants_both_found_and_validated` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[the_gate_wants_both_found_and_validated]` |  |
| `the_gate_is_closed_for_an_unreadable_plan` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[the_gate_is_closed_for_an_unreadable_plan]` | the recorded `read_file` refusal is the plan's mode `000` for that call; the real refusal's text stands for the scripted one |
| `the_gate_is_closed_for_anything_that_is_not_a_result_dict` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[the_gate_is_closed_for_anything_that_is_not_a_result_dict]` |  |
| `marking_an_unmarked_plan_appends_the_marker_as_its_own_last_line` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[marking_an_unmarked_plan_appends_the_marker_as_its_own_last_line]` |  |
| `marking_a_plan_twice_leaves_the_bytes_identical` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[marking_a_plan_twice_leaves_the_bytes_identical]` | `<sha:N>` compared by equality: the file's bytes at `before` and `after` are equal |
| `a_plan_with_no_trailing_newline_gains_one_before_the_marker` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_plan_with_no_trailing_newline_gains_one_before_the_marker]` |  |
| `a_marked_plan_reads_back_as_validated_through_find_validated_plan` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_marked_plan_reads_back_as_validated_through_find_validated_plan]` |  |
| `a_relative_plan_path_is_rooted_at_the_worktree` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_relative_plan_path_is_rooted_at_the_worktree]` |  |
| `a_relative_plan_path_without_a_worktree_is_a_caller_bug_none` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_relative_plan_path_without_a_worktree_is_a_caller_bug_none]` |  |
| `a_relative_plan_path_without_a_worktree_is_a_caller_bug_empty` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_relative_plan_path_without_a_worktree_is_a_caller_bug_empty]` |  |
| `a_relative_plan_path_without_a_worktree_is_a_caller_bug_blank` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_relative_plan_path_without_a_worktree_is_a_caller_bug_blank]` |  |
| `a_missing_plan_file_is_not_swallowed` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_missing_plan_file_is_not_swallowed]` |  |
| `a_plan_whose_prose_mentions_the_marker_is_left_untouched` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_plan_whose_prose_mentions_the_marker_is_left_untouched]` |  |
| `an_empty_plan_becomes_exactly_the_marker_line` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[an_empty_plan_becomes_exactly_the_marker_line]` |  |
| `a_plan_that_is_not_utf8_fails_loudly_and_is_left_untouched` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_plan_that_is_not_utf8_fails_loudly_and_is_left_untouched]` | `<sha:N>` compared by equality: the file's bytes at `before` and `after` are equal |
| `an_absolute_plan_path_ignores_the_worktree` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[an_absolute_plan_path_ignores_the_worktree]` |  |
| `an_empty_plan_path_is_a_caller_bug_none` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[an_empty_plan_path_is_a_caller_bug_none]` |  |
| `an_empty_plan_path_is_a_caller_bug_empty` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[an_empty_plan_path_is_a_caller_bug_empty]` |  |
| `an_empty_plan_path_is_a_caller_bug_blank` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[an_empty_plan_path_is_a_caller_bug_blank]` |  |
