# Test map: `am` `tests/steps/test_integrate.py`

Source: `am` at `74cc2a0`, `tests/steps/test_integrate.py`, which tests `src/agent_manager/steps/integrate.py`.
Card `6f22906b`. Two `am` files are named `test_integrate.py`; `tests/workflow/test_integrate.py` is
[test_integrate.md](test_integrate.md).

## Findings

1. **The step is proved in two halves, never on real git end to end.** The git tier may import only adapters and
   domain, and `IntegrateService` and `MergeGateService` are services, so no tier runs them over the real `GitCli`. `G`
   proves what each command the step issues does to a real repository; `S` and `M` prove that the services issue the
   right commands, with the right arguments, in the right order, and read each answer right, for every state, over
   `FakeGitPort` and the real files of a wired program. Every `G` row also proves the base `main` did not move.
   Milestone 5.
2. **`dirty_paths` stripped each porcelain line**, so a staged and an unstaged modification (`M  b.js`, ` M b.js`)
   differed in the verdict only by a second space. A change that is only staged now reads `M b.js (staged)`; an
   unstaged one reads as the recording pins
   (`tests/modules/workflow/application/logic/test_merge_gate.py::test_dirty_paths_say_which_changes_are_only_staged`).
   Closed by the deviation in
   [engine-deviations.md](../engine-deviations.md#a-staged-change-says-so-in-the-merge-verdict).
3. **A touched file that cannot be read** (permissions) raises its `OSError` out of `measure_merge` and the gate, as in
   `am`, and so the gate never passes over it: the walk judges a gate that raises `broken`, naming the file, and fails
   the phase
   (`tests/modules/workflow/application/services/test_merge_gate_service.py::test_a_touched_file_that_cannot_be_read_breaks_the_gate_naming_it`).
   None, by design (it fails closed).

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `MergeInProgressError` | `unlit/modules/workflow/domain/errors.py` |
| `_required_tip`, `_result`, `_says_already_up_to_date`, `_unmerged_files`'s line reading, `_first_line` | `required_tip`, `merge_result`, `says_already_up_to_date`, `listed_lines`, `first_line` in `unlit/modules/workflow/application/logic/integrate.py` |
| `_MARKER_OPEN`, `_MARKER_CLOSE`, `_nul_separated`, `_has_conflict_markers`, `_dirty_paths`, the verdict sentences of `merge_completed_gate` | `_OPENING`, `_CLOSING`, `nul_separated`, `has_conflict_markers` (over bytes), `dirty_paths`, `merge_verdict` in `unlit/modules/workflow/application/logic/merge_gate.py` |
| `_touched_files`'s union of diffed and unmerged names | `touched` in `logic/merge_gate.py`, plus `MergeGateService`'s `diff` calls |
| `_required_name`, `_required_absolute` | `required_name`, `required_absolute` in `logic/worktree.py`, as `WorktreeService` uses them |
| `_is_registered`, `worktree_paths` over the `worktree list` | `WorktreeService.is_registered(repo_dir, worktree)` |
| `_refuse_unfinished_merge`, `_already_contains`, `merge_tip`, `ensure` | `IntegrateService(git, worktree).merge_tip` in `unlit/modules/workflow/application/services/integrate_service.py`, which calls `WorktreeService.ensure` |
| `_ref_exists`, `measure_merge`, `merge_completed_gate` | `MergeGateService(git, files).measure_merge` / `.merge_completed_gate` in `unlit/modules/workflow/application/services/merge_gate_service.py`; a touched file is read through `Files.is_file` and `Files.read_bytes` |
| `git_runner=`, `run_git` | the `GitPort` given to each service |
| `_recorder`, `_is_add` | `FakeGitPort.calls`, compared whole |
| `_git`, `_head`, `_commit`, `_init_repo`, `repo`, `wt`, `_make_tip`, `_leave_a_conflict` | `git`, `commit`, `init_repo`, `make_tip`, `leave_a_conflict` in `tests/git/modules/workflow/adapters/repos.py`, and `G`'s arrangers |
| `_base_state`, `_parents`, `_merge_head`, `_porcelain` | `G`'s observers, and its check that `main` did not move |
| `_merge`, `BRANCH`, `RESOLVED`, `MARKED`, `_merged_cleanly` | `tests/modules/workflow/application/services/integrate_answers.py` |
| `FORBIDDEN_TOKENS`, `_assert_no_forbidden_git`, `READ_ONLY_SUBCOMMANDS`, `_assert_read_only_git` | `S`'s `forbidden` and `writes_the_base`, `M`'s `READ_ONLY` |

## Tests

Abbreviations: `E` is `tests/modules/workflow/domain/test_errors.py`; `U` is
`tests/modules/workflow/application/logic/test_integrate.py`; `UG` is
`tests/modules/workflow/application/logic/test_merge_gate.py`; `W` is
`tests/modules/workflow/application/services/test_worktree_service.py`; `S` is
`tests/modules/workflow/application/services/test_integrate_service.py`; `M` is
`tests/modules/workflow/application/services/test_merge_gate_service.py`; `G` is
`tests/git/modules/workflow/adapters/test_git_cli_integrate.py`; `R` is
`tests/modules/workflow/application/services/test_integrate_replay.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_bad_arguments_raise_before_any_git_invocation:185` | reshaped | `S::test_bad_arguments_raise_before_any_git_runs`, `U::test_required_tip`, `R::test_a_refused_case_answers_what_am_recorded` | the 8 ids; whole messages |
| `test_a_fresh_branch_is_cut_from_the_local_base_when_there_is_no_origin:202` | reshaped | `S::test_merge_tip[a fresh worktree is cut from the local base when there is no origin]`, `G::test_what_each_integrate_command_does_to_a_repository[merge no-ff no-edit of a story makes a two-parent commit with git's message]` | proved in two halves (Finding 1) |
| `test_a_fresh_branch_is_cut_from_origin_base_when_origin_resolves:241` | reshaped | `S::test_merge_tip[a fresh worktree is cut from origin base when origin resolves]` | the origin base itself is `test_worktree_service.py`'s, on real git `test_git_cli.py`'s |
| `test_a_clean_merge_reports_what_was_merged:258` | reshaped | `S::test_merge_tip[a clean merge reports what was merged]`, `G::test_what_each_integrate_command_does_to_a_repository[merge no-ff no-edit of a story makes a two-parent commit with git's message]` | proved in two halves (Finding 1) |
| `test_an_existing_branch_and_worktree_are_reused:280` | reshaped | `S::test_merge_tip[an existing worktree is reused after a MERGE_HEAD probe answering none]`, `R::test_a_called_case_runs_the_calls_am_recorded` | no `worktree add` in the calls |
| `test_a_removed_worktree_is_re_added_on_the_existing_branch_without_b:299` | reshaped | `S::test_merge_tip[a removed worktree is re-added on the existing branch without -b]`, `G::test_what_each_integrate_command_does_to_a_repository[worktree list porcelain stops listing a removed worktree]`, `R::test_a_called_case_runs_the_calls_am_recorded` | proved in two halves (Finding 1) |
| `test_a_tip_given_as_a_commit_sha_is_merged_and_reported_as_given:321` | reshaped | `S::test_merge_tip[a tip given as a sha is merged and reported as given]`, `U::test_required_tip` |  |
| `test_an_already_merged_tip_is_a_stable_no_op:336` | reshaped | `S::test_merge_tip[an already merged tip returns the no-op and never runs merge]`, `G::test_what_each_integrate_command_does_to_a_repository[merge-base is-ancestor of a merged tip succeeds]` | proved in two halves (Finding 1) |
| `test_an_already_merged_tip_never_reaches_git_merge:360` | reshaped | `S::test_merge_tip[an already merged tip returns the no-op and never runs merge]`, `R::test_a_called_case_runs_the_calls_am_recorded` | the whole call list ends at the ancestry probe |
| `test_git_saying_already_up_to_date_is_also_the_no_op:376` | reshaped | `S::test_merge_tip[git saying already up to date is also the no-op]`, `S::test_merge_tip[git saying already up-to-date is also the no-op]`, `U::test_says_already_up_to_date`, `G::test_what_each_integrate_command_does_to_a_repository[merge of a tip already contained prints Already up to date]` | the forced probe is a scripted answer |
| `test_a_conflict_is_reported_and_left_in_progress:400` | reshaped | `S::test_merge_tip[a conflict is reported with its files and first line and left in progress]`, `U::test_first_line`, `G::test_what_each_integrate_command_does_to_a_repository[merge of a conflicting tip exits 1 and leaves MERGE_HEAD and both markers]`, `G::test_what_each_integrate_command_does_to_a_repository[the conflicting merge's stdout starts with Auto-merging]`, `R::test_a_called_case_runs_the_calls_am_recorded` | proved in two halves (Finding 1) |
| `test_a_conflict_across_several_files_lists_them_all:427` | reshaped | `S::test_merge_tip[a conflict across several files lists them all in git's order]`, `U::test_listed_lines`, `G::test_what_each_integrate_command_does_to_a_repository[diff name-only diff-filter U lists the unmerged files in order]` | proved in two halves (Finding 1) |
| `test_a_bad_tip_ref_raises_rather_than_reporting_a_conflict:442` | reshaped | `S::test_merge_tip[a bad tip ref raises the ancestry probe's error]`, `G::test_what_each_integrate_command_does_to_a_repository[merge-base is-ancestor of a bad ref exits 128]` | proved in two halves (Finding 1) |
| `test_local_edits_the_merge_would_overwrite_raise_and_survive:455` | reshaped | `S::test_merge_tip[a merge refused with no unmerged file raises the merge's error]`, `G::test_what_each_integrate_command_does_to_a_repository[merge refused by a local edit exits non-zero and leaves no MERGE_HEAD and the edit]` | proved in two halves (Finding 1) |
| `test_a_merge_left_in_progress_refuses_the_next_call:487` | reshaped | `S::test_merge_tip[a merge in progress refuses before ensure runs]`, `E::test_merge_in_progress_error_names_the_worktree_and_who_must_finish_it`, `G::test_what_each_integrate_command_does_to_a_repository[rev-parse verify quiet MERGE_HEAD prints the tip mid-merge]` | nothing after the probe runs |
| `test_a_differently_spelled_worktree_path_is_still_refused_mid_merge:512` | reshaped | `S::test_merge_tip[a differently spelled worktree path is still refused mid-merge]`, `W::test_is_registered` |  |
| `test_a_merge_head_probe_that_fails_otherwise_is_re_raised:525` | reshaped | `S::test_merge_tip[a MERGE_HEAD probe failing otherwise propagates]` | the very `GitError` object |
| `test_a_worktree_not_yet_registered_skips_the_probe:549` | reshaped | `S::test_merge_tip[a worktree not yet registered skips the MERGE_HEAD probe]`, `R::test_a_called_case_runs_the_calls_am_recorded` |  |
| `test_a_conflict_a_human_resolved_and_committed_is_merged_on_relaunch:564` | reshaped | `S::test_merge_tip[a conflict a human resolved and committed is the no-op on relaunch]`, `G::test_what_each_integrate_command_does_to_a_repository[merge-base is-ancestor of a merged tip succeeds]` | proved in two halves (Finding 1) |
| `test_no_forbidden_git_operation_runs_on_any_path:602` | reshaped | `S::test_a_merge_a_no_op_a_conflict_and_a_refusal_run_no_forbidden_verb`, `S::test_merge_tip` | every `S` row checks the verbs and the base |
| `test_measure_merge_reports_a_merge_left_in_progress:658` | reshaped | `M::test_measure_merge[a merge left in progress reports MERGE_HEAD its status and the marked file]`, `R::test_a_called_case_runs_the_calls_am_recorded` |  |
| `test_measure_merge_reports_a_finished_merge:677` | reshaped | `M::test_measure_merge[a finished merge reports nothing]`, `R::test_a_called_case_runs_the_calls_am_recorded` | a `Path` worktree in the replay |
| `test_a_touched_file_is_marked_only_with_both_marker_lines:711` | reshaped | `UG::test_has_conflict_markers`, `M::test_measure_merge[a touched file holding both markers is marked]` | the 7 bodies, by id |
| `test_markers_in_a_file_the_merge_did_not_touch_are_ignored:725` | reshaped | `M::test_measure_merge[markers in a file the merge did not touch are ignored]` | the untouched file is never read |
| `test_a_touched_file_with_an_unusual_name_is_read_by_its_real_name:739` | reshaped | `M::test_measure_merge[an unusual name is read by its real name with a space]`, `M::test_measure_merge[an unusual name is read by its real name with an accent]`, `M::test_measure_merge[an unusual name is read by its real name with a double quote]`, `UG::test_nul_separated`, `G::test_what_each_integrate_command_does_to_a_repository[diff name-only -z HEAD lists the touched names unquoted]` | proved in two halves (Finding 1) |
| `test_a_touched_binary_file_is_scanned_as_bytes:749` | reshaped | `M::test_measure_merge[a touched binary file is scanned as bytes]`, `UG::test_has_conflict_markers` |  |
| `test_a_touched_file_that_was_deleted_is_skipped:765` | reshaped | `M::test_measure_merge[a touched file that was deleted is skipped and never read]`, `G::test_what_each_integrate_command_does_to_a_repository[diff name-only -z HEAD^1 HEAD after a merge lists the tip's files including a deleted one]` | proved in two halves (Finding 1) |
| `test_a_head_with_no_parent_has_nothing_touched:779` | reshaped | `M::test_measure_merge[a head with no parent touched nothing]`, `G::test_what_each_integrate_command_does_to_a_repository[rev-parse verify quiet HEAD^1 on a root commit exits 1]` | proved in two halves (Finding 1) |
| `test_the_gate_passes_a_finished_merge:803` | reshaped | `M::test_merge_completed_gate[a finished merge passes]`, `M::test_the_gate_asks_git_only_read_only_questions_about_the_worktree`, `R::test_a_called_case_runs_the_calls_am_recorded` |  |
| `test_the_gate_fails_a_merge_still_in_progress:815` | reshaped | `M::test_merge_completed_gate[a merge still in progress fails]`, `R::test_a_called_case_runs_the_calls_am_recorded`, `G::test_what_each_integrate_command_does_to_a_repository[rev-parse verify quiet MERGE_HEAD prints the tip mid-merge]` | exact `detail` |
| `test_the_gate_fails_a_finished_merge_with_a_dirty_tree:837` | reshaped | `M::test_merge_completed_gate[an untracked file fails a finished merge]`, `M::test_merge_completed_gate[a modified file fails a finished merge]`, `UG::test_dirty_paths`, `G::test_what_each_integrate_command_does_to_a_repository[status porcelain untracked-files all lists an untracked and a modified file]` | both parameters; Finding 2 |
| `test_the_gate_fails_a_committed_resolution_that_kept_the_markers:856` | reshaped | `M::test_merge_completed_gate[a committed resolution that kept the markers fails]`, `R::test_a_called_case_runs_the_calls_am_recorded` |  |
| `test_the_gate_passes_a_touched_file_with_only_an_underline:878` | reshaped | `M::test_merge_completed_gate[a touched file with only an underline passes]`, `R::test_a_called_case_runs_the_calls_am_recorded` |  |
| `test_a_resolver_claiming_resolved_does_not_pass_an_unfinished_merge:892` | reshaped | `M::test_merge_completed_gate[a resolver claiming resolved does not pass an unfinished merge]`, `M::test_merge_completed_gate[a merge still in progress fails]`, `R::test_a_called_case_runs_the_calls_am_recorded` | the same `detail` with and without the claim |
| `test_the_gate_ignores_markers_in_a_file_the_merge_did_not_touch:909` | reshaped | `M::test_merge_completed_gate[markers in an untouched file are ignored]`, `R::test_a_called_case_runs_the_calls_am_recorded` |  |
| `test_the_gate_names_every_failure_in_order:924` | reshaped | `M::test_merge_completed_gate[every failure is named in order]`, `UG::test_merge_verdict` | exact `detail`, no newline |
| `test_a_merge_head_probe_failing_otherwise_propagates_from_the_gate:942` | reshaped | `M::test_a_git_failure_propagates_from_the_gate[MERGE_HEAD probe exit 128]` | the very `GitError` object |
| `test_any_other_git_failure_propagates_from_the_gate:966` | reshaped | `M::test_a_git_failure_propagates_from_the_gate[status exit 1]`, `M::test_a_git_failure_propagates_from_the_gate[diff exit 1]`, `M::test_a_git_failure_propagates_from_the_gate[first parent probe exit 128]` | all three parameters |
| `test_the_gate_raises_for_a_worktree_that_is_not_a_repository:985` | reshaped | `M::test_a_git_failure_propagates_from_the_gate[not a repository]`, `G::test_what_each_integrate_command_does_to_a_repository[rev-parse in a missing folder exits 128]` | proved in two halves (Finding 1) |

## Added

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| | added | `U::test_merge_result_has_every_key_in_order_with_defaults`, `U::test_first_line`, `U::test_listed_lines` | each rule alone |
| | added | `UG::test_touched`, `UG::test_merge_verdict[nothing wrong passes]`, `UG::test_merge_verdict[in progress alone]`, `UG::test_merge_verdict[markers alone]`, `UG::test_merge_verdict[dirty alone]` | each rule alone, whole values |
| | added | `UG::test_has_conflict_markers[binary bytes around both markers]` | bytes that are not UTF-8 |
| | added | `W::test_is_registered`, `W::test_is_registered_propagates_a_failing_worktree_list` | the registration test `merge_tip` and `ensure` share |
| | added | `S::test_merge_tip[a failing worktree list propagates before anything else]` |  |
| | added | `M::test_measure_merge[an unmerged path missing from the diff is still read]` |  |
| | added | `M::test_the_gate_asks_git_only_read_only_questions_about_the_worktree` | over every gate row |
| | added | `G::test_what_each_integrate_command_does_to_a_repository[merge-base is-ancestor of an unmerged tip exits 1]`, `G::test_what_each_integrate_command_does_to_a_repository[rev-parse verify quiet MERGE_HEAD exits 1 with no merge]` | the exit 1 the services read as "no" |
| | added | `S::test_merge_tip[paths given as path objects reach git as text]`, `S::test_merge_tip[padded paths reach every git command stripped]` | the stripped text reaches every `-C` |
| | added | `S::test_merge_tip[git that cannot start is never read as no merge in progress]`, `M::test_a_git_failure_propagates_from_the_gate[git that cannot start]` | only exit 1 is "no" |
| | added | `M::test_measure_merge[a touched name that is a folder is skipped and never read]`, `M::test_measure_merge_reads_a_worktree_given_as_a_path_as_text` |  |
