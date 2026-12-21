# Seam map: the `worktree` step's recorded cases

Source: card `175188b8`; the steps' seam recording, `tests/scenario/recordings/seams/steps.json`, made by `am` at
`74cc2a0` (format 1); its 48 cases whose `call` is `worktree`. The `am` tests behind them are mapped in
[test_worktree.md](test_worktree.md).

`R` replays a case over `FakeGitPort`, the real files and the real repository lock, asserting each answer (the returned value, or the raised class
and whole message) and the recorded `all_git_calls` and `git_calls` against `FakeGitPort.calls`. Its lock cases script
`FakeGitPort` as a fresh repository, hold the real git lock of a `holding` step's path elsewhere for its inner steps, and
assert each answer and the recorded `finished`. `GR` replays a case
on real git through `GitCli`, a fresh folder under `tmp_path` standing for `<case>`; the missing-git case's `PATH`
becomes `GitCli`'s `executable`.

## Findings

1. **The real-git cases are not replayed.** 21 cases build a real repository and run `ensure` on it; `ensure` is a
   service and no tier may run it over the real adapter, so each is proved in two halves, as its row's note says
   ([test_worktree.md, Finding 1](test_worktree.md#findings)). Milestone 5.
2. **The lock cases.** 8 cases observe threads and the repository lock. 2 are replayed over the real repository lock by
   `R::test_a_lock_case_answers_what_am_recorded`; the 6 others build real repositories or run real threads and observe
   the real lock (`locks_free`, `overlap_peak`), so each is proved in halves by the `S` rows and the `HL` test its row
   names ([test_worktree.md, Finding 5](test_worktree.md#findings)). Milestone 5.

## Tests

Abbreviations: as in [test_worktree.md](test_worktree.md); `R` is
`tests/modules/workflow/application/services/test_worktree_replay.py`; `GR` is
`tests/git/modules/workflow/adapters/test_git_cli_replay.py`.

`R::test_every_recorded_worktree_case_is_mapped` fails the gate when the recording's `worktree` cases change: 48
unique ids, exactly the 16 replayed by `R::test_a_worktree_case_answers_what_am_recorded`, the 2 replayed by
`R::test_a_lock_case_answers_what_am_recorded`, the 3 replayed by `GR` and the 27 left. `GR::test_exactly_the_three_run_git_cases_are_replayed`
pins the three `run_git` cases.

| case | verdict | `unlit` test | note |
|---|---|---|---|
| `worktree_paths_takes_only_the_worktree_lines` | replayed | `R::test_a_worktree_case_answers_what_am_recorded[worktree_paths_takes_only_the_worktree_lines]` |  |
| `worktree_paths_of_empty_output_is_empty` | replayed | `R::test_a_worktree_case_answers_what_am_recorded[worktree_paths_of_empty_output_is_empty]` |  |
| `branch_exists_matches_a_whole_line_never_a_prefix` | replayed | `R::test_a_worktree_case_answers_what_am_recorded[branch_exists_matches_a_whole_line_never_a_prefix]` |  |
| `branch_exists_ignores_blank_and_padded_lines` | replayed | `R::test_a_worktree_case_answers_what_am_recorded[branch_exists_ignores_blank_and_padded_lines]` |  |
| `run_git_returns_stdout` | replayed | `GR::test_a_run_git_case_answers_what_am_recorded[run_git_returns_stdout]` |  |
| `run_git_raises_git_error_carrying_argv_and_exit_code` | replayed | `GR::test_a_run_git_case_answers_what_am_recorded[run_git_raises_git_error_carrying_argv_and_exit_code]` | git's stderr asserted by its first line, `fatal: not a git repository`: the rest names the mount the folder sits on |
| `a_missing_git_executable_becomes_a_git_error` | replayed | `GR::test_a_run_git_case_answers_what_am_recorded[a_missing_git_executable_becomes_a_git_error]` |  |
| `bad_arguments_empty_branch` | replayed | `R::test_a_worktree_case_answers_what_am_recorded[bad_arguments_empty_branch]` |  |
| `bad_arguments_blank_branch` | replayed | `R::test_a_worktree_case_answers_what_am_recorded[bad_arguments_blank_branch]` |  |
| `bad_arguments_empty_base` | replayed | `R::test_a_worktree_case_answers_what_am_recorded[bad_arguments_empty_base]` |  |
| `bad_arguments_blank_base` | replayed | `R::test_a_worktree_case_answers_what_am_recorded[bad_arguments_blank_base]` |  |
| `bad_arguments_relative_worktree` | replayed | `R::test_a_worktree_case_answers_what_am_recorded[bad_arguments_relative_worktree]` |  |
| `bad_arguments_empty_worktree` | replayed | `R::test_a_worktree_case_answers_what_am_recorded[bad_arguments_empty_worktree]` |  |
| `bad_arguments_relative_repo_dir` | replayed | `R::test_a_worktree_case_answers_what_am_recorded[bad_arguments_relative_repo_dir]` |  |
| `bad_arguments_empty_repo_dir` | replayed | `R::test_a_worktree_case_answers_what_am_recorded[bad_arguments_empty_repo_dir]` |  |
| `bad_arguments_none_branch` | replayed | `R::test_a_worktree_case_answers_what_am_recorded[bad_arguments_none_branch]` |  |
| `bad_arguments_none_base` | replayed | `R::test_a_worktree_case_answers_what_am_recorded[bad_arguments_none_base]` |  |
| `bad_arguments_none_worktree` | replayed | `R::test_a_worktree_case_answers_what_am_recorded[bad_arguments_none_worktree]` |  |
| `bad_arguments_non_path_repo_dir` | replayed | `R::test_a_worktree_case_answers_what_am_recorded[bad_arguments_non_path_repo_dir]` |  |
| `a_fresh_branch_and_missing_worktree_is_created` | left | `S::test_ensure[a fresh branch and no worktree are created from the local base]`, `G::test_what_each_ensure_command_does_to_a_repository[add -b creates the branch at main and the worktree with main's files]` | real git (Finding 1); proved by the tests named |
| `a_directory_that_is_not_a_registered_worktree_propagates_gits_failure` | left | `S::test_ensure[a folder that is not a registered worktree surfaces gits failure]`, `G::test_what_each_ensure_command_does_to_a_repository[add -b onto an existing unregistered folder is refused and registers nothing`, `though git has cut the branch]` | real git (Finding 1); proved by the tests named |
| `an_exact_branch_match_is_required_before_checking_out` | left | `S::test_ensure[a branch sharing only a prefix with an existing one is cut new]` | real git (Finding 1); proved by the tests named |
| `a_second_identical_call_is_a_no_op` | left | `S::test_ensure[a live registered worktree is neither re-checked nor added]` | real git (Finding 1); proved by the tests named |
| `an_existing_worktree_add_is_never_attempted_a_second_time` | left | `S::test_ensure[a live registered worktree is neither re-checked nor added]` | real git (Finding 1); proved by the tests named |
| `uncommitted_local_changes_survive_untouched` | left | `G::test_what_each_ensure_command_does_to_a_repository[for-each-ref leaves local changes as they were]`, `G::test_what_each_ensure_command_does_to_a_repository[worktree list leaves local changes as they were]`, `G::test_what_each_ensure_command_does_to_a_repository[the origin probe leaves local changes as they were]`, `G::test_what_each_ensure_command_does_to_a_repository[rev-list leaves local changes as they were]`, `S::test_no_forbidden_git_operation_runs_on_any_path` | real git (Finding 1); proved by the tests named |
| `a_non_normalized_worktree_path_still_counts_as_existing` | left | `S::test_ensure[another spelling of a live worktree counts as existing]`, `D::test_whether_two_paths_are_one_place` | real git (Finding 1); proved by the tests named |
| `a_sibling_worktree_at_another_path_does_not_count_as_this_one` | left | `S::test_ensure[a sibling worktree at another path does not count as this one]` | real git (Finding 1); proved by the tests named |
| `an_existing_branchs_commits_survive_the_checkout_path` | left | `S::test_ensure[an existing branch is checked out with no -b]`, `G::test_what_each_ensure_command_does_to_a_repository[add of an existing branch checks it out with its commits and files]` | real git (Finding 1); proved by the tests named |
| `commit_count_counts_only_the_commits_on_top_of_the_base` | left | `S::test_ensure[the commits on top of the base are counted]`, `G::test_what_each_ensure_command_does_to_a_repository[rev-list counts the commits on top of main]` | real git (Finding 1); proved by the tests named |
| `an_unparseable_commit_count_is_zero_rather_than_a_crash` | left | `S::test_ensure[an empty commit count is zero]`, `U::test_a_commit_count_is_read_or_is_zero` | real git (Finding 1); proved by the tests named |
| `a_non_numeric_commit_count_is_zero_rather_than_a_crash` | left | `S::test_ensure[a commit count that is not a number is zero]`, `U::test_a_commit_count_is_read_or_is_zero` | real git (Finding 1); proved by the tests named |
| `a_base_with_no_origin_falls_back_to_the_local_ref` | left | `S::test_ensure[a fresh branch and no worktree are created from the local base]`, `G::test_what_each_ensure_command_does_to_a_repository[the origin probe fails with no remote]` | real git (Finding 1); proved by the tests named |
| `origin_is_preferred_over_the_local_ref_when_it_resolves` | left | `S::test_ensure[an origin base that resolves is cut from and counted against]`, `G::test_what_each_ensure_command_does_to_a_repository[the origin probe resolves once origin is fetched]` | real git (Finding 1); proved by the tests named |
| `the_origin_probe_is_recorded_and_its_failure_is_not_an_error` | left | `S::test_ensure[a failing origin probe leaves the base local and is no error]` | real git (Finding 1); proved by the tests named |
| `no_forbidden_git_operation_runs_on_any_path` | left | `S::test_no_forbidden_git_operation_runs_on_any_path` | real git (Finding 1); proved by the tests named |
| `eight_distinct_lanes_in_parallel_all_succeed` | left | `S::test_ensure[a worktree another process created before the re-check is not added]`, `S::test_ensure[a fresh branch and no worktree are created from the local base]`, `HL::test_two_threads_serialise_on_the_in_process_layer` | real repositories or real threads and the real lock (Finding 2); proved in halves by the tests named |
| `two_threads_ensuring_the_same_worktree_both_succeed` | left | `S::test_ensure[a worktree another process created before the re-check is not added]`, `S::test_ensure[a fresh branch and no worktree are created from the local base]`, `HL::test_two_threads_serialise_on_the_in_process_layer` | real repositories or real threads and the real lock (Finding 2); proved in halves by the tests named |
| `a_failed_add_releases_the_repository_lock` | left | `S::test_ensure[a folder that is not a registered worktree surfaces gits failure]`, `HL::test_an_exception_in_the_body_releases_both_layers` | real repositories or real threads and the real lock (Finding 2); proved in halves by the tests named |
| `a_same_branch_at_a_different_path_surfaces_gits_error_and_frees_the_lock` | left | `S::test_ensure[a branch live at another path surfaces gits failure]`, `HL::test_an_exception_in_the_body_releases_both_layers` | real repositories or real threads and the real lock (Finding 2); proved in halves by the tests named |
| `a_different_repository_is_never_blocked_by_this_ones_lock` | replayed | `R::test_a_lock_case_answers_what_am_recorded[a_different_repository_is_never_blocked_by_this_ones_lock]` |  |
| `an_existing_worktree_takes_no_lock` | replayed | `R::test_a_lock_case_answers_what_am_recorded[an_existing_worktree_takes_no_lock]` |  |
| `a_cleanly_removed_worktree_and_branch_take_the_plain_add` | left | `S::test_ensure[a cleanly removed worktree and branch take the plain add]` | real git (Finding 1); proved by the tests named |
| `an_rm_rf_worktree_whose_branch_survives_is_re_added_with_its_commits` | left | `S::test_ensure[a registered worktree whose folder is gone is re-added with -f`, `its branch checked out]`, `G::test_what_each_ensure_command_does_to_a_repository[add -f onto a stale registration re-adds it with its commits and keeps every other worktree]` | real git (Finding 1); proved by the tests named |
| `an_rm_rf_worktree_whose_branch_is_also_gone_is_re_cut_from_base` | left | `S::test_ensure[a registered worktree whose folder and branch are gone is re-cut with -f]`, `G::test_what_each_ensure_command_does_to_a_repository[add -f -b onto a stale registration whose branch is gone re-cuts it from main]` | real git (Finding 1); proved by the tests named |
| `two_threads_recovering_the_same_rm_rf_worktree_both_succeed` | left | `S::test_ensure[a worktree another process created before the re-check is not added]`, `S::test_ensure[a fresh branch and no worktree are created from the local base]`, `HL::test_two_threads_serialise_on_the_in_process_layer` | real repositories or real threads and the real lock (Finding 2); proved in halves by the tests named |
| `a_stale_path_now_occupied_by_a_file_surfaces_gits_error_and_frees_the_lock` | left | `S::test_ensure[a stale path now holding a file surfaces gits failure from add -f]`, `HL::test_an_exception_in_the_body_releases_both_layers` | real repositories or real threads and the real lock (Finding 2); proved in halves by the tests named |
| `recovering_a_stale_worktree_leaves_every_other_worktree_registered` | left | `S::test_ensure[a registered worktree whose folder is gone is re-added with -f`, `its branch checked out]`, `G::test_what_each_ensure_command_does_to_a_repository[add -f onto a stale registration re-adds it with its commits and keeps every other worktree]` | real git (Finding 1); proved by the tests named |
| `a_stale_path_never_forces_a_branch_already_live_at_another_path` | left | `S::test_ensure[a stale path is not forced while its branch is live at another path]`, `G::test_what_each_ensure_command_does_to_a_repository[add onto a stale registration without -f is refused]` | real git (Finding 1); proved by the tests named |
