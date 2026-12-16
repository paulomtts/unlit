# Seam map: the `integrate` cases of the steps' recording

Source: card `6f22906b`; the steps' seam recording, `tests/scenario/recordings/seams/steps.json`, made by `am` at
`74cc2a0` (format 1); its 57 cases whose `call` is `integrate`. The `am` tests behind them are mapped in
[test_integrate_step.md](test_integrate_step.md).

Each replay runs on the case folder `case` under the sandbox, over the real files and repository lock of a wired
program: `<case>` is that folder, a `$path` argument is a `Path`, and a called case runs only its one recorded call (the
index of `git_calls`), with git's answers and the files and folders written into the sandbox scripted by hand in
`SCRIPTS`. A raised call is asserted by its class name and its whole message.

## Findings

1. **The real-repository cases are not replayed.** Each builds a real repository and records its final state, not
   every git call the step made; those that force an answer from git replace the runner for one command, and those
   that record several calls make them across several steps. Each is proved in two halves, as its row says
   ([test_integrate_step.md, Finding 1](test_integrate_step.md#findings)). Milestone 5.

## Tests

Abbreviations: as in [test_integrate_step.md](test_integrate_step.md#tests).

`R::test_every_recorded_integrate_case_is_mapped` fails the gate when the recording's `integrate` cases change: 57
unique ids, exactly the union of the disjoint sets `REFUSED` (8), `CALLED` (15) and `REAL` (34); every `REFUSED` case
recorded no git call; every `CALLED` case recorded exactly one call's git commands, and `SCRIPTS` scripts exactly the
`CALLED` cases.

| case | verdict | `unlit` test | note |
|---|---|---|---|
| `bad_arguments_raise_before_any_git_invocation_empty_tip` | replayed | `R::test_a_refused_case_answers_what_am_recorded[bad_arguments_raise_before_any_git_invocation_empty_tip]` |  |
| `bad_arguments_raise_before_any_git_invocation_blank_tip` | replayed | `R::test_a_refused_case_answers_what_am_recorded[bad_arguments_raise_before_any_git_invocation_blank_tip]` |  |
| `bad_arguments_raise_before_any_git_invocation_none_tip` | replayed | `R::test_a_refused_case_answers_what_am_recorded[bad_arguments_raise_before_any_git_invocation_none_tip]` |  |
| `bad_arguments_raise_before_any_git_invocation_empty_integration_branch` | replayed | `R::test_a_refused_case_answers_what_am_recorded[bad_arguments_raise_before_any_git_invocation_empty_integration_branch]` |  |
| `bad_arguments_raise_before_any_git_invocation_none_integration_branch` | replayed | `R::test_a_refused_case_answers_what_am_recorded[bad_arguments_raise_before_any_git_invocation_none_integration_branch]` |  |
| `bad_arguments_raise_before_any_git_invocation_blank_base_branch` | replayed | `R::test_a_refused_case_answers_what_am_recorded[bad_arguments_raise_before_any_git_invocation_blank_base_branch]` |  |
| `bad_arguments_raise_before_any_git_invocation_relative_worktree` | replayed | `R::test_a_refused_case_answers_what_am_recorded[bad_arguments_raise_before_any_git_invocation_relative_worktree]` |  |
| `bad_arguments_raise_before_any_git_invocation_relative_repo_dir` | replayed | `R::test_a_refused_case_answers_what_am_recorded[bad_arguments_raise_before_any_git_invocation_relative_repo_dir]` |  |
| `a_fresh_branch_is_cut_from_the_local_base_when_there_is_no_origin` | left | `S::test_merge_tip[a fresh worktree is cut from the local base when there is no origin]`, `G::test_what_each_integrate_command_does_to_a_repository[merge no-ff no-edit of a story makes a two-parent commit with git's message]` | real repositories (Finding 1); proved by the tests named |
| `a_fresh_branch_is_cut_from_origin_base_when_origin_resolves` | left | `S::test_merge_tip[a fresh worktree is cut from origin base when origin resolves]` | real repositories (Finding 1); proved by the test named |
| `a_clean_merge_reports_what_was_merged` | left | `S::test_merge_tip[a clean merge reports what was merged]`, `G::test_what_each_integrate_command_does_to_a_repository[merge no-ff no-edit of a story makes a two-parent commit with git's message]` | real repositories (Finding 1); proved by the tests named |
| `an_existing_branch_and_worktree_are_reused` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[an_existing_branch_and_worktree_are_reused]` | its one recorded call |
| `a_removed_worktree_is_re_added_on_the_existing_branch_without_b` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[a_removed_worktree_is_re_added_on_the_existing_branch_without_b]` | its one recorded call |
| `a_tip_given_as_a_commit_sha_is_merged_and_reported_as_given` | left | `S::test_merge_tip[a tip given as a sha is merged and reported as given]` | real repositories (Finding 1); proved by the test named |
| `an_already_merged_tip_is_a_stable_no_op` | left | `S::test_merge_tip[an already merged tip returns the no-op and never runs merge]`, `G::test_what_each_integrate_command_does_to_a_repository[merge-base is-ancestor of a merged tip succeeds]` | real repositories (Finding 1); proved by the tests named |
| `an_already_merged_tip_never_reaches_git_merge` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[an_already_merged_tip_never_reaches_git_merge]` | its one recorded call |
| `git_saying_already_up_to_date_is_also_the_no_op` | left | `S::test_merge_tip[git saying already up to date is also the no-op]`, `G::test_what_each_integrate_command_does_to_a_repository[merge of a tip already contained prints Already up to date]` | real repositories (Finding 1); proved by the tests named |
| `a_conflict_is_reported_and_left_in_progress` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[a_conflict_is_reported_and_left_in_progress]` | its one recorded call |
| `a_conflict_across_several_files_lists_them_all` | left | `S::test_merge_tip[a conflict across several files lists them all in git's order]`, `G::test_what_each_integrate_command_does_to_a_repository[diff name-only diff-filter U lists the unmerged files in order]` | real repositories (Finding 1); proved by the tests named |
| `a_bad_tip_ref_raises_rather_than_reporting_a_conflict` | left | `S::test_merge_tip[a bad tip ref raises the ancestry probe's error]`, `G::test_what_each_integrate_command_does_to_a_repository[merge-base is-ancestor of a bad ref exits 128]` | real repositories (Finding 1); proved by the tests named |
| `local_edits_the_merge_would_overwrite_raise_and_survive` | left | `S::test_merge_tip[a merge refused with no unmerged file raises the merge's error]`, `G::test_what_each_integrate_command_does_to_a_repository[merge refused by a local edit exits non-zero and leaves no MERGE_HEAD and the edit]` | real repositories (Finding 1); proved by the tests named |
| `a_merge_left_in_progress_refuses_the_next_call` | left | `S::test_merge_tip[a merge in progress refuses before ensure runs]`, `E::test_merge_in_progress_error_names_the_worktree_and_who_must_finish_it` | real repositories (Finding 1); proved by the tests named |
| `a_differently_spelled_worktree_path_is_still_refused_mid_merge` | left | `S::test_merge_tip[a differently spelled worktree path is still refused mid-merge]`, `W::test_is_registered` | real repositories (Finding 1); proved by the tests named |
| `a_merge_head_probe_that_fails_otherwise_is_re_raised` | left | `S::test_merge_tip[a MERGE_HEAD probe failing otherwise propagates]` | real repositories (Finding 1); proved by the test named |
| `a_worktree_not_yet_registered_skips_the_probe` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[a_worktree_not_yet_registered_skips_the_probe]` | its one recorded call |
| `a_conflict_a_human_resolved_and_committed_is_merged_on_relaunch` | left | `S::test_merge_tip[a conflict a human resolved and committed is the no-op on relaunch]` | real repositories (Finding 1); proved by the test named |
| `no_forbidden_git_operation_runs_on_any_path` | left | `S::test_a_merge_a_no_op_a_conflict_and_a_refusal_run_no_forbidden_verb` | real repositories (Finding 1); proved by the test named |
| `measure_merge_reports_a_merge_left_in_progress` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[measure_merge_reports_a_merge_left_in_progress]` | its one recorded call |
| `measure_merge_reports_a_finished_merge` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[measure_merge_reports_a_finished_merge]` | its one recorded call |
| `a_touched_file_is_marked_only_with_both_marker_lines_both_markers` | left | `UG::test_has_conflict_markers[both markers]`, `M::test_measure_merge[a touched file holding both markers is marked]` | real repositories (Finding 1); proved by the tests named |
| `a_touched_file_is_marked_only_with_both_marker_lines_both_markers_crlf` | left | `UG::test_has_conflict_markers[both markers crlf]`, `M::test_measure_merge[a touched file holding both markers is marked]` | real repositories (Finding 1); proved by the tests named |
| `a_touched_file_is_marked_only_with_both_marker_lines_markdown_underline_only` | left | `UG::test_has_conflict_markers[markdown underline only]`, `M::test_measure_merge[a touched file holding both markers is marked]` | real repositories (Finding 1); proved by the tests named |
| `a_touched_file_is_marked_only_with_both_marker_lines_opening_only` | left | `UG::test_has_conflict_markers[opening only]`, `M::test_measure_merge[a touched file holding both markers is marked]` | real repositories (Finding 1); proved by the tests named |
| `a_touched_file_is_marked_only_with_both_marker_lines_closing_only` | left | `UG::test_has_conflict_markers[closing only]`, `M::test_measure_merge[a touched file holding both markers is marked]` | real repositories (Finding 1); proved by the tests named |
| `a_touched_file_is_marked_only_with_both_marker_lines_markers_mid_line` | left | `UG::test_has_conflict_markers[markers mid line]`, `M::test_measure_merge[a touched file holding both markers is marked]` | real repositories (Finding 1); proved by the tests named |
| `a_touched_file_is_marked_only_with_both_marker_lines_markers_without_the_space` | left | `UG::test_has_conflict_markers[markers without the space]`, `M::test_measure_merge[a touched file holding both markers is marked]` | real repositories (Finding 1); proved by the tests named |
| `markers_in_a_file_the_merge_did_not_touch_are_ignored` | left | `M::test_measure_merge[markers in a file the merge did not touch are ignored]` | real repositories (Finding 1); proved by the test named |
| `a_touched_file_with_an_unusual_name_is_read_by_its_real_name_my_notes_md` | left | `M::test_measure_merge[an unusual name is read by its real name with a space]`, `G::test_what_each_integrate_command_does_to_a_repository[diff name-only -z HEAD lists the touched names unquoted]` | real repositories (Finding 1); proved by the tests named |
| `a_touched_file_with_an_unusual_name_is_read_by_its_real_name_cafe_md` | left | `M::test_measure_merge[an unusual name is read by its real name with an accent]`, `G::test_what_each_integrate_command_does_to_a_repository[diff name-only -z HEAD lists the touched names unquoted]` | real repositories (Finding 1); proved by the tests named |
| `a_touched_file_with_an_unusual_name_is_read_by_its_real_name_say_hi_md` | left | `M::test_measure_merge[an unusual name is read by its real name with a double quote]`, `G::test_what_each_integrate_command_does_to_a_repository[diff name-only -z HEAD lists the touched names unquoted]` | real repositories (Finding 1); proved by the tests named |
| `a_touched_binary_file_is_scanned_as_bytes` | left | `M::test_measure_merge[a touched binary file is scanned as bytes]` | real repositories (Finding 1); proved by the test named |
| `a_touched_file_that_was_deleted_is_skipped` | left | `M::test_measure_merge[a touched file that was deleted is skipped and never read]`, `G::test_what_each_integrate_command_does_to_a_repository[diff name-only -z HEAD^1 HEAD after a merge lists the tip's files including a deleted one]` | real repositories (Finding 1); proved by the tests named |
| `a_head_with_no_parent_has_nothing_touched` | left | `M::test_measure_merge[a head with no parent touched nothing]`, `G::test_what_each_integrate_command_does_to_a_repository[rev-parse verify quiet HEAD^1 on a root commit exits 1]` | real repositories (Finding 1); proved by the tests named |
| `the_gate_passes_a_finished_merge` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[the_gate_passes_a_finished_merge]` | its one recorded call |
| `the_gate_fails_a_merge_still_in_progress` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[the_gate_fails_a_merge_still_in_progress]` | its one recorded call |
| `the_gate_fails_a_finished_merge_with_a_dirty_tree_untracked` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[the_gate_fails_a_finished_merge_with_a_dirty_tree_untracked]` | its one recorded call |
| `the_gate_fails_a_finished_merge_with_a_dirty_tree_modified` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[the_gate_fails_a_finished_merge_with_a_dirty_tree_modified]` | its one recorded call |
| `the_gate_fails_a_committed_resolution_that_kept_the_markers` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[the_gate_fails_a_committed_resolution_that_kept_the_markers]` | its one recorded call |
| `the_gate_passes_a_touched_file_with_only_an_underline` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[the_gate_passes_a_touched_file_with_only_an_underline]` | its one recorded call |
| `a_resolver_claiming_resolved_does_not_pass_an_unfinished_merge` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[a_resolver_claiming_resolved_does_not_pass_an_unfinished_merge]` | its one recorded call |
| `the_gate_ignores_markers_in_a_file_the_merge_did_not_touch` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[the_gate_ignores_markers_in_a_file_the_merge_did_not_touch]` | its one recorded call |
| `the_gate_names_every_failure_in_order` | left | `M::test_merge_completed_gate[every failure is named in order]` | real repositories (Finding 1); proved by the test named |
| `a_merge_head_probe_failing_otherwise_propagates_from_the_gate` | left | `M::test_a_git_failure_propagates_from_the_gate[MERGE_HEAD probe exit 128]` | real repositories (Finding 1); proved by the test named |
| `any_other_git_failure_propagates_from_the_gate_status_exit_1` | left | `M::test_a_git_failure_propagates_from_the_gate[status exit 1]` | real repositories (Finding 1); proved by the test named |
| `any_other_git_failure_propagates_from_the_gate_diff_exit_1` | left | `M::test_a_git_failure_propagates_from_the_gate[diff exit 1]` | real repositories (Finding 1); proved by the test named |
| `any_other_git_failure_propagates_from_the_gate_first_parent_probe_exit_128` | left | `M::test_a_git_failure_propagates_from_the_gate[first parent probe exit 128]` | real repositories (Finding 1); proved by the test named |
| `the_gate_raises_for_a_worktree_that_is_not_a_repository` | left | `M::test_a_git_failure_propagates_from_the_gate[not a repository]`, `G::test_what_each_integrate_command_does_to_a_repository[rev-parse in a missing folder exits 128]` | real repositories (Finding 1); proved by the tests named |
