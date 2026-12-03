# Test map: `am` `tests/steps/test_worktree.py`

Source: `am` at `74cc2a0`, `tests/steps/test_worktree.py`, which tests `src/agent_manager/steps/worktree.py`. Card
`175188b8`.

## Findings

1. **`ensure` is proved in two halves, never on real git end to end.** The git tier may import only adapters and
   domain, and `WorktreeService` is a service, so no tier runs it over the real `GitCli`. `G` proves that each command
   `ensure` issues does to a real repository what the service assumes; `S` proves that the service issues the right
   commands in the right order for every state, over `FakeGitPort` and `FakeFiles`. Milestone 5.
2. **The port replaces the runner.** `am`'s `git_runner=` parameter is the `GitPort` port; its tests' recorders are
   `FakeGitPort.calls`, and the missing-git test points `GitCli`'s `executable` at a missing file instead of patching
   `GIT`. None, by design.
3. **The repository lock is a port with a fake, and no adapter.** `ensure` holds `RepositoryLock` around its
   re-check and its `worktree add`, and the `fast_forward` parameter and the `base_fast_forwarded` key are here. The
   `harness` use case that holds a project lock across a block is `HoldProjectLock` (card `5c5fda84`), but no adapter
   implements `RepositoryLock` over it (only `FakeRepositoryLock` does), and nothing outside the tests builds the
   workflow controller: `unlit/bootstrap/app.py` builds only `BoardModuleBoard`. Milestone 5.
4. **The disk questions are on `Files`.** `os.path.realpath` and `Path.is_dir` are `Files.same_place` and
   `Files.is_folder`; `FakeFiles` has no symlinks, so a symlinked spelling is proved on real disk only (`D`). None, by
   design.
5. **Threads on real git are proved in halves.** `S` shows the re-check and the add held under the lock, and the
   re-check finding a worktree another thread or process added; `HL` shows two threads serialise on one lock. No tier
   runs threads over real git through the service. Milestone 5.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `GIT`, `GitRunner`, `run_git` | `GitCli` (`executable`, `run`) in `unlit/modules/workflow/adapters/git_cli.py`, over `CommandRuns` in `unlit/infra/command_runs.py`; the port `GitPort` in `application/ports/git.py` |
| `GitError` | `unlit/modules/workflow/domain/errors.py` |
| `worktree_paths`, `branch_exists` | `unlit/modules/workflow/application/logic/worktree.py` |
| `_required_name`, `_required_absolute` | `required_name`, `required_absolute` in `application/logic/worktree.py`, public so their tests need no private name |
| `_commit_count` | its parsing is `commit_count` in `application/logic/worktree.py`; its `rev-list` call is in `WorktreeService.ensure` |
| the `worktree add` argv of `ensure` | `add_argv` in `application/logic/worktree.py` |
| `_branch_live_elsewhere` | `paths_holding` in `application/logic/worktree.py`, plus the service's disk check |
| `_is_registered`, `_is_live_worktree`, `_resolve_base`, `ensure` | `WorktreeService(git, files, lock, stale_base).ensure` in `unlit/modules/workflow/application/services/worktree_service.py`; the `git_runner=` parameter is gone (Finding 2) |
| `os.path.realpath`, `Path.is_dir` | `Files.same_place`, `Files.is_folder` (Finding 4) |
| `_ok`, `_checkout_of`, `fast_forward_base`, `_REPO_LOCKS`, `_REPO_LOCKS_GUARD`, `_repo_lock`, `git_lock` | the table of [test_stale_base.md](test_stale_base.md#where-each-name-went) (Finding 3) |
| `tests/steps/test_worktree.py`: `_git`, `_head`, `_commit`, `_init_repo`, `repo`, `repo_with_origin` | `git`, `commit`, `init_repo`, `stale_worktree` and the arrange functions of `G`, in `tests/git/modules/workflow/adapters/repos.py` and `G` |
| `tests/steps/test_worktree.py`: `_recorder`, `_adds`, `_assert_no_forbidden_git` | `FakeGitPort.calls`; the whole call list of each `S` row; `S::test_no_forbidden_git_operation_runs_on_any_path` |

## Tests

Abbreviations: `U` is `tests/modules/workflow/application/logic/test_worktree.py`; `E` is
`tests/modules/workflow/domain/test_errors.py`; `S` is
`tests/modules/workflow/application/services/test_worktree_service.py`; `P` is
`tests/modules/workflow/application/ports/test_git.py`; `F` is `tests/modules/workflow/application/ports/test_files.py`;
`D` is `tests/modules/workflow/adapters/test_disk_files.py`; `A` is `tests/modules/workflow/adapters/test_git_cli.py`;
`G` is `tests/git/modules/workflow/adapters/test_git_cli.py`; `PL` is
`tests/modules/workflow/application/ports/test_repository_lock.py`; `HL` is
`tests/modules/harness/adapters/test_process_lock.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_worktree_paths_takes_only_the_worktree_lines:102` | moved | `U::test_worktree_paths_takes_only_the_worktree_lines` | adds rows for `bare`, `detached`, `locked` and `prunable` lines, a path with inner spaces and `ü`, a trailing space, an indented line |
| `test_worktree_paths_of_empty_output_is_empty:115` | moved | `U::test_worktree_paths_of_empty_output_is_empty` |  |
| `test_branch_exists_matches_a_whole_line_never_a_prefix:119` | moved | `U::test_branch_exists_matches_a_whole_line_never_a_prefix` |  |
| `test_branch_exists_ignores_blank_and_padded_lines:126` | moved | `U::test_branch_exists_ignores_blank_and_padded_lines` |  |
| `test_run_git_returns_stdout:133` | reshaped | `G::test_run_returns_stdout` | `GitCli().run` on a repository built in `tmp_path`; the whole stdout `main\n` asserted, not its stripped text |
| `test_run_git_raises_git_error_carrying_argv_and_exit_code:138` | reshaped | `G::test_a_failing_command_raises_a_git_error`, `A::test_a_non_zero_exit_becomes_a_git_error` | a table: the exit code and a fragment of git's text on real git; the message choice (stderr, stdout, `no output`) over a stub `CommandRuns` |
| `test_a_missing_git_executable_becomes_a_git_error:146` | reshaped | `G::test_a_missing_git_executable_becomes_a_git_error`, `A::test_a_missing_program_becomes_a_git_error_with_no_exit_code` | `GitCli(executable=...)` points at a missing file instead of patching `GIT` (Finding 2); the whole message and the `FileNotFoundError` cause asserted |
| `test_bad_arguments_raise_before_any_git_invocation:190` | reshaped | `U::test_a_bad_argument_is_refused_with_its_message`, `S::test_ensure` | the 12 ids kept, as rows of both tables; the whole message asserted, `FakeGitPort.calls` and `FakeFiles.asked` empty |
| `test_a_fresh_branch_and_missing_worktree_is_created:204` | reshaped | `S::test_ensure[a fresh branch and no worktree are created from the local base]`, `G::test_what_each_ensure_command_does_to_a_repository[add -b creates the branch at main and the worktree with main's files]` | proved in two halves (Finding 1) |
| `test_a_directory_that_is_not_a_registered_worktree_propagates_gits_failure:226` | reshaped | `S::test_ensure[a folder that is not a registered worktree surfaces gits failure]`, `G::test_what_each_ensure_command_does_to_a_repository[add -b onto an existing unregistered folder is refused and registers nothing`, `though git has cut the branch]` | git's own `GitError` propagates as that object; on real git the refused add has still created the branch |
| `test_an_exact_branch_match_is_required_before_checking_out:248` | reshaped | `S::test_ensure[a branch sharing only a prefix with an existing one is cut new]` |  |
| `test_a_second_identical_call_is_a_no_op:267` | reshaped | `S::test_ensure[a live registered worktree is neither re-checked nor added]` | the whole result and the four git calls asserted |
| `test_an_existing_worktree_add_is_never_attempted_a_second_time:286` | reshaped | `S::test_ensure[a live registered worktree is neither re-checked nor added]` | the whole `FakeGitPort.calls`, with no `worktree add` |
| `test_uncommitted_local_changes_survive_untouched:304` | reshaped | `G::test_what_each_ensure_command_does_to_a_repository[for-each-ref leaves local changes as they were]`, `G::test_what_each_ensure_command_does_to_a_repository[worktree list leaves local changes as they were]`, `G::test_what_each_ensure_command_does_to_a_repository[the origin probe leaves local changes as they were]`, `G::test_what_each_ensure_command_does_to_a_repository[rev-list leaves local changes as they were]`, `S::test_no_forbidden_git_operation_runs_on_any_path` | each read command `ensure` runs on a live worktree, on real git; the service runs nothing else there |
| `test_a_non_normalized_worktree_path_still_counts_as_existing:324` | reshaped | `S::test_ensure[another spelling of a live worktree counts as existing]`, `D::test_whether_two_paths_are_one_place` | the spelling given is the result's `worktree`; `same_place` proved on real disk |
| `test_a_sibling_worktree_at_another_path_does_not_count_as_this_one:349` | reshaped | `S::test_ensure[a sibling worktree at another path does not count as this one]` |  |
| `test_an_existing_branchs_commits_survive_the_checkout_path:368` | reshaped | `S::test_ensure[an existing branch is checked out with no -b]`, `G::test_what_each_ensure_command_does_to_a_repository[add of an existing branch checks it out with its commits and files]` | proved in two halves (Finding 1) |
| `test_commit_count_counts_only_the_commits_on_top_of_the_base:395` | reshaped | `S::test_ensure[the commits on top of the base are counted]`, `G::test_what_each_ensure_command_does_to_a_repository[rev-list counts the commits on top of main]` | proved in two halves (Finding 1) |
| `test_an_unparseable_commit_count_is_zero_rather_than_a_crash:416` | reshaped | `S::test_ensure[an empty commit count is zero]`, `U::test_a_commit_count_is_read_or_is_zero` |  |
| `test_a_non_numeric_commit_count_is_zero_rather_than_a_crash:440` | reshaped | `S::test_ensure[a commit count that is not a number is zero]`, `U::test_a_commit_count_is_read_or_is_zero` |  |
| `test_a_base_with_no_origin_falls_back_to_the_local_ref:477` | reshaped | `S::test_ensure[a fresh branch and no worktree are created from the local base]`, `G::test_what_each_ensure_command_does_to_a_repository[the origin probe fails with no remote]` | proved in two halves (Finding 1) |
| `test_origin_is_preferred_over_the_local_ref_when_it_resolves:496` | reshaped | `S::test_ensure[an origin base that resolves is cut from and counted against]`, `G::test_what_each_ensure_command_does_to_a_repository[the origin probe resolves once origin is fetched]` | proved in two halves (Finding 1) |
| `test_the_origin_probe_is_recorded_and_its_failure_is_not_an_error:517` | reshaped | `S::test_ensure[a failing origin probe leaves the base local and is no error]` | the probe's argv is the third of the whole `FakeGitPort.calls` |
| `test_no_forbidden_git_operation_runs_on_any_path:546` | reshaped | `S::test_no_forbidden_git_operation_runs_on_any_path` | over the calls of every row of `S::test_ensure` instead of three real calls |
| `test_every_spelling_of_one_repository_shares_one_lock:589` | left | `HL::test_one_object_per_real_path` | the lock's keying, layers and waiting are `ProcessLocks`', proved by the test named; the adapter of `RepositoryLock` over `harness`'s `HoldProjectLock`, and the wiring that builds it, are milestone 5's (Finding 3) |
| `test_different_repositories_get_different_locks:602` | left | `HL::test_the_file_differs_per_name_and_per_root` | the lock's keying, layers and waiting are `ProcessLocks`', proved by the test named; the adapter of `RepositoryLock` over `harness`'s `HoldProjectLock`, and the wiring that builds it, are milestone 5's (Finding 3) |
| `test_concurrent_first_lookups_all_get_the_same_lock:611` | left | `HL::test_two_registries_share_one_object_per_file` | the lock's keying, layers and waiting are `ProcessLocks`', proved by the test named; the adapter of `RepositoryLock` over `harness`'s `HoldProjectLock`, and the wiring that builds it, are milestone 5's (Finding 3) |
| `test_eight_distinct_lanes_in_parallel_all_succeed:631` | left | `S::test_ensure[a worktree another process created before the re-check is not added]`, `S::test_ensure[a fresh branch and no worktree are created from the local base]`, `HL::test_two_threads_serialise_on_the_in_process_layer` | Finding 5 |
| `test_two_threads_ensuring_the_same_worktree_both_succeed:685` | left | `S::test_ensure[a worktree another process created before the re-check is not added]`, `S::test_ensure[a fresh branch and no worktree are created from the local base]`, `HL::test_two_threads_serialise_on_the_in_process_layer` | Finding 5 |
| `test_a_failed_add_releases_the_repository_lock:747` | reshaped | `S::test_ensure[a folder that is not a registered worktree surfaces gits failure]`, `G::test_what_each_ensure_command_does_to_a_repository[add -b onto an existing unregistered folder is refused and registers nothing`, `though git has cut the branch]` | the lock released after git's error: the journal of `S` |
| `test_a_same_branch_at_a_different_path_surfaces_gits_error_and_frees_the_lock:771` | reshaped | `S::test_ensure[a branch live at another path surfaces gits failure]`, `G::test_what_each_ensure_command_does_to_a_repository[add of a branch checked out at another path is refused]` | the lock released after git's error: the journal of `S` |
| `test_a_different_repository_is_never_blocked_by_this_ones_lock:794` | reshaped | `S::test_ensure[another repositorys lock never blocks this one]` | the other repository's lock is busy; this one's add runs |
| `test_an_existing_worktree_takes_no_lock:813` | reshaped | `S::test_ensure[an existing worktree takes no lock]` | the repository's lock is busy; the call returns with no lock event |
| `test_the_repository_lock_is_reentrant:834` | left | `HL::test_nesting_on_one_thread_takes_one_flock` | the lock's keying, layers and waiting are `ProcessLocks`', proved by the test named; the adapter of `RepositoryLock` over `harness`'s `HoldProjectLock`, and the wiring that builds it, are milestone 5's (Finding 3) |
| `test_git_lock_is_keyed_by_the_resolved_repository:846` | left | `HL::test_one_object_per_real_path` | the lock's keying, layers and waiting are `ProcessLocks`', proved by the test named; the adapter of `RepositoryLock` over `harness`'s `HoldProjectLock`, and the wiring that builds it, are milestone 5's (Finding 3) |
| `test_worktree_add_waits_for_the_git_lock_of_another_process:857` | left | `HL::test_a_lock_held_by_another_process_times_out_then_is_acquired` | the lock's keying, layers and waiting are `ProcessLocks`', proved by the test named; the adapter of `RepositoryLock` over `harness`'s `HoldProjectLock`, and the wiring that builds it, are milestone 5's (Finding 3) |
| `test_a_git_lock_timeout_propagates_and_no_worktree_is_added:915` | reshaped | `S::test_ensure[a busy lock stops the add]` | `RepositoryLockTimeoutError` propagates; no re-check, no add, no count |
| `test_a_cleanly_removed_worktree_and_branch_take_the_plain_add:947` | reshaped | `S::test_ensure[a cleanly removed worktree and branch take the plain add]` | the whole argv list, no `-f` |
| `test_an_rm_rf_worktree_whose_branch_survives_is_re_added_with_its_commits:991` | reshaped | `S::test_ensure[a registered worktree whose folder is gone is re-added with -f`, `its branch checked out]`, `G::test_what_each_ensure_command_does_to_a_repository[add -f onto a stale registration re-adds it with its commits and keeps every other worktree]` | proved in two halves (Finding 1); the follow-up no-op call is the live row of `S` |
| `test_an_rm_rf_worktree_whose_branch_is_also_gone_is_re_cut_from_base:1034` | reshaped | `S::test_ensure[a registered worktree whose folder and branch are gone is re-cut with -f]`, `G::test_what_each_ensure_command_does_to_a_repository[add -f -b onto a stale registration whose branch is gone re-cuts it from main]` | proved in two halves (Finding 1) |
| `test_two_threads_recovering_the_same_rm_rf_worktree_both_succeed:1076` | left | `S::test_ensure[a worktree another process created before the re-check is not added]`, `S::test_ensure[a fresh branch and no worktree are created from the local base]`, `HL::test_two_threads_serialise_on_the_in_process_layer` | Finding 5 |
| `test_a_stale_path_now_occupied_by_a_file_surfaces_gits_error_and_frees_the_lock:1127` | reshaped | `S::test_ensure[a stale path now holding a file surfaces gits failure from add -f]`, `G::test_what_each_ensure_command_does_to_a_repository[add -f onto a stale path now holding a file is refused and keeps the file]` | the lock released after git's error: the journal of `S` |
| `test_recovering_a_stale_worktree_leaves_every_other_worktree_registered:1151` | reshaped | `S::test_ensure[a registered worktree whose folder is gone is re-added with -f`, `its branch checked out]`, `G::test_what_each_ensure_command_does_to_a_repository[add -f onto a stale registration re-adds it with its commits and keeps every other worktree]` | proved in two halves (Finding 1) |
| `test_a_stale_path_never_forces_a_branch_already_live_at_another_path:1186` | reshaped | `S::test_ensure[a stale path is not forced while its branch is live at another path]`, `G::test_what_each_ensure_command_does_to_a_repository[add onto a stale registration without -f is refused]` | proved in two halves (Finding 1) |

## Added

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| | added | `E::test_a_git_error_carries_its_argv_and_exit_code` | `GitError`'s attributes and its whole `str()` |
| | added | `E::test_a_git_errors_argv_is_a_copy` | mutating the caller's argv changes nothing |
| | added | `U::test_a_good_argument_is_returned` | a `Path`, a padded absolute path, an unstripped name |
| | added | `U::test_paths_holding_a_branch` | `am`'s `_branch_live_elsewhere` without its disk checks |
| | added | `U::test_the_worktree_add_argv` | the four `worktree add` argvs, whole |
| | added | `P::test_a_list_answers_one_item_per_call_then_runs_out` | `FakeGitPort` pinned to the port; the file's other tests likewise |
| | added | `F::test_the_fake_says_whether_two_paths_are_one_place` | `FakeFiles.is_folder` and `.same_place`, beside `F::test_the_fake_says_whether_a_path_is_a_folder` |
| | added | `D::test_whether_a_path_is_a_folder` | `DiskFiles.is_folder` on real disk, a symlink to a folder included |
| | added | `D::test_a_missing_tail_is_one_place_with_itself_only` | `DiskFiles.same_place` with a path that does not exist |
| | added | `A::test_stdout_is_returned_untouched_on_exit_zero` | the adapter over a stub `CommandRuns`; the file's other tests likewise |
| | added | `A::test_any_other_os_error_starting_it_propagates_as_it_is` | a `PermissionError` is not a `GitError` |
| | added | `G::test_a_file_that_is_not_executable_raises_as_it_is` | the same on real disk |
| | added | `S::test_ensure[a worktree another process created before the re-check is not added]` | the re-check |
| | added | `S::test_ensure[a stale path is forced when the other path holding its branch is gone too]` | a branch held only by dead folders is not live elsewhere |
| | added | `S::test_ensure[a repo dir that is not a repository stops at the first command]` | the first `GitError` stops the step |
| | added | `S::test_ensure[a failing commit count propagates]` | a failed `rev-list` is not a zero count |
| | added | `S::test_ensure[padded paths are stripped]` | with the row for `Path` arguments |
| | added | `U::test_the_checkout_of_a_branch` | `am`'s `_checkout_of` without its git call |
| | added | `E::test_a_repository_lock_timeout_carries_its_repository` | `RepositoryLockTimeoutError`'s attributes and its `str()` |
| | added | `PL::test_holding_journals_the_lock_and_its_release` | `FakeRepositoryLock` pinned to the port; the journal given is kept as that object |
| | added | `PL::test_a_block_that_raises_releases_the_lock_and_the_error_propagates` |  |
| | added | `PL::test_a_busy_repository_times_out_holding_nothing` |  |
| | added | `PL::test_another_repository_is_not_busy` |  |
| | added | `PL::test_busy_may_change_between_holds` |  |
| | added | `S::test_ensure[an existing worktree still fast-forwards its base]` | the stale base's lock is taken; the add's is not |
| | added | `S::test_ensure[a busy lock stops the stale base]` | the timeout leaves `ensure` before the origin probe |
