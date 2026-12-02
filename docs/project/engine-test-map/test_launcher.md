# Test map: `am` `tests/harness/test_launcher.py`

Source: `am` at `74cc2a0`, `tests/harness/test_launcher.py`. Card `6d5a7649`; card 03.3.2.2 replaces the rows marked
for it.

## Findings

1. `kill_tree`'s `PermissionError` branch (`os.getpgid` refused) has no test: on Linux `getpgid` does not refuse a pid
   of the same user, and no test can provoke it without another user's process. The `ProcessLookupError` branch, which
   takes the same path, is proved by `L::test_kill_tree_falls_back_to_the_process_when_its_group_is_gone`. None, by
   design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `harness/launcher.py`: `kill_tree(process)` | `ChildProcesses().kill_tree(process)` in `unlit/infra/child_processes.py`: starting, waiting on and signalling a process knows no module's types, and the profile lets `adapters/` hold classes only, each importing from `infra/` (`parts.adapters.holds`, `parts.adapters.imports.must`). Public, for milestone 4's bridge |
| `harness/launcher.py`: `run_direct(argv, *, cwd, timeout, stdout_path, on_spawn=None)` | `DirectLauncher(processes, monotonic).run_direct(argv, *, cwd, timeout, stdout_path, on_spawn=None)` in `unlit/modules/harness/adapters/direct_launcher.py`; the start and the wait are `ChildProcesses.start` and `ChildProcesses.wait`, and the clock is injected. A layout change: the answers are `am`'s |
| `harness/launcher.py`: `_kill_tree` | none: an alias kept for `am`'s old callers; `unlit` has none |
| `harness/launcher.py`: `LauncherFn` | `unlit/modules/harness/domain/launcher.py` |
| `harness/launcher.py`: `UnsupportedLauncherError` | `unlit/modules/harness/domain/errors.py`, beside `IsolationUnavailableError` |
| `harness/launcher.py`: `BWRAP_PREFIX`, `UNSHARE_PREFIX`, `_PREFIXES` | card 03.3.2.2, with `wrap_argv`, their only reader |
| `tests/harness/test_launcher.py`: `_FakeProcess` | `RecordingProcess`, local to `L` |
| `tests/harness/test_launcher.py`: `_marks` | none: its test is left |

## Tests

Abbreviations: `L` is `tests/modules/harness/adapters/test_direct_launcher.py`; `F` is
`tests/modules/harness/domain/test_launcher.py`; `E` is `tests/modules/harness/domain/test_errors.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_a_successful_command_reports_exit_zero_and_captures_stdout:29` | moved | `L::test_a_successful_command_reports_exit_zero_and_captures_stdout` | the whole `argv` is compared, not only its first word |
| `test_stderr_is_merged_into_the_same_log:47` | moved | `L::test_stderr_is_merged_into_the_same_log` | |
| `test_a_non_zero_exit_is_a_value_not_an_exception:68` | moved | `L::test_a_non_zero_exit_is_a_value_not_an_exception` | |
| `test_a_timeout_kills_the_child_and_returns_a_value:81` | reshaped | `L::test_a_timeout_kills_the_child_and_returns_a_value` | the child signals it is running through a FIFO the `on_spawn` hook reads, so the 0.1 s timeout starts after the marker is in the log; `duration < 20.0` becomes the injected clock (`0.25` exactly) and the child's exit status is SIGKILL |
| `test_a_timeout_kills_the_processes_the_child_started:103` | reshaped | `L::test_a_timeout_kills_the_processes_the_child_started` | events, not a deadline: EOF on a FIFO the grandchild holds; unit tier, not soak |
| `test_the_timeout_kill_never_signals_the_managers_own_process_group:149` | moved | `L::test_kill_tree_never_signals_the_callers_own_process_group` | `ChildProcesses().kill_tree` on a `RecordingProcess` with this process's pid |
| `test_the_child_runs_in_the_cwd_it_was_given:160` | reshaped | `L::test_the_child_runs_in_the_cwd_it_was_given` | `os.path.samefile` instead of `.resolve()` (the adapter tier's `uses.never`) |
| `test_duration_is_positive_and_finite:176` | reshaped | `L::test_duration_is_the_second_clock_reading_minus_the_first`, `L::test_a_timeout_kills_the_child_and_returns_a_value` | the injected clock: `duration` is exactly the second reading minus the first, on the exit path (a finite and an infinite timeout) and on the timeout path |
| `test_a_missing_or_non_directory_cwd_is_refused:187` | reshaped | `L::test_a_call_no_retry_can_fix_is_refused_before_anything_starts[missing-cwd]`, `[cwd-is-a-file]` | table rows with ids; the whole message; no log is created and the clock is not read |
| `test_a_useless_timeout_is_refused:209` | reshaped | `L::test_a_call_no_retry_can_fix_is_refused_before_anything_starts[zero-timeout]`, `[negative-timeout]`, `[nan-timeout]` | rows `0`, `-1.0`, `nan`; the whole message |
| `test_an_empty_argv_is_refused:220` | reshaped | `L::test_a_call_no_retry_can_fix_is_refused_before_anything_starts[empty-argv]` | the whole message |
| `test_a_missing_executable_propagates_rather_than_looking_like_an_exit:232` | moved | `L::test_a_missing_executable_propagates_rather_than_looking_like_an_exit` | |
| `test_a_child_that_reads_stdin_gets_eof_instead_of_hanging:245` | moved | `L::test_a_child_that_reads_stdin_gets_eof_instead_of_hanging` | |
| `test_an_existing_log_from_a_previous_attempt_is_truncated:277` | moved | `L::test_an_existing_log_from_a_previous_attempt_is_truncated` | |
| `test_get_launcher_direct_returns_the_direct_launcher:293` | left | — | card 03.3.2.2; its `LauncherFn` half is proved by `F::test_the_launcher_call_shape_is_argv_then_three_keyword_only_arguments` |
| `test_the_unimplemented_modes_are_named_and_refuse:309` | left | — | card 03.3.2.2; `UnsupportedLauncherError` itself is proved by `E::test_unsupported_launcher_names_the_mode_and_the_reason` |
| `test_an_unknown_launcher_name_raises_the_same_error_type:322` | left | — | card 03.3.2.2 |
| `test_every_launcher_literal_member_is_accounted_for:333` | left | — | card 03.3.2.2 |
| `test_on_spawn_is_called_once_with_the_live_process:343` | reshaped | `L::test_on_spawn_is_called_once_with_the_live_process` | the child blocks on a FIFO until the hook opens it, after its `poll()`: the process is live by construction, not by a 0.1 s sleep |
| `test_passing_no_on_spawn_behaves_as_before:365` | moved | `L::test_passing_no_on_spawn_behaves_as_before` | |
| `test_an_on_spawn_that_raises_kills_the_child_and_propagates:379` | moved | `L::test_an_on_spawn_that_raises_kills_the_child_and_propagates` | a second row, a `KeyboardInterrupt`; the child's exit status is SIGKILL and the clock is read once |
| `test_kill_tree_is_public_and_the_old_name_is_an_alias:400` | reshaped | `L::test_kill_tree_never_signals_the_callers_own_process_group` | the kill half; the alias half has no counterpart, `_kill_tree` is not brought over |
| `test_only_the_grandchild_kill_launcher_test_is_soak:412` | left | — | it tests `am`'s soak markers; `unlit` has no soak marker, a test's tier is its folder, and the grandchild test runs on every gate in the unit tier |
| `test_wrap_argv_bwrap_is_the_design_form_then_the_argv:450` | left | — | card 03.3.2.2 |
| `test_wrap_argv_unshare_is_the_design_form_then_the_argv:455` | left | — | card 03.3.2.2 |
| `test_wrap_argv_direct_is_an_equal_new_list:462` | left | — | card 03.3.2.2 |
| `test_wrap_argv_does_not_mutate_its_input:470` | left | — | card 03.3.2.2 |
| `test_wrap_argv_passes_awkward_elements_through_one_for_one:480` | left | — | card 03.3.2.2 |
| `test_wrap_argv_neither_uses_nor_validates_cwd:488` | left | — | card 03.3.2.2 |
| `test_wrap_argv_refuses_an_empty_argv_for_every_mode:498` | left | — | card 03.3.2.2 |
| `test_wrap_argv_refuses_container_as_the_seam_it_is:505` | left | — | card 03.3.2.2 |
| `test_wrap_argv_refuses_an_unknown_mode_naming_all_four:514` | left | — | card 03.3.2.2 |
| `test_the_isolating_launchers_hand_run_direct_the_wrapped_argv:549` | left | — | card 03.3.2.2 |
| `test_the_outcome_argv_is_the_wrapped_argv:585` | left | — | card 03.3.2.2 |
| `test_the_isolating_launchers_receive_the_bridge_spawn_hook:597` | left | — | card 03.3.2.2 |
| `test_get_launcher_returns_each_implemented_mode:604` | left | — | card 03.3.2.2 |
| `test_the_launchers_map_is_exactly_the_four_modes:610` | left | — | card 03.3.2.2 |
| `test_an_empty_argv_never_reaches_run_direct:620` | left | — | card 03.3.2.2 |
| `test_a_probe_that_exits_zero_means_available:667` | left | — | card 03.3.2.2 |
| `test_a_probe_that_exits_non_zero_names_the_argv_and_the_code:673` | left | — | card 03.3.2.2 |
| `test_a_probe_that_cannot_start_is_a_reason_not_an_exception:686` | left | — | card 03.3.2.2 |
| `test_a_probe_that_times_out_is_a_reason:692` | left | — | card 03.3.2.2 |
| `test_any_other_runner_error_propagates_and_is_not_cached:699` | left | — | card 03.3.2.2 |
| `test_a_probe_result_is_cached_per_process_including_a_failure:707` | left | — | card 03.3.2.2 |
| `test_only_the_isolating_modes_can_be_probed:725` | left | — | card 03.3.2.2 |
| `test_probe_without_a_runner_uses_the_default_runner:732` | left | — | card 03.3.2.2 |
| `test_the_default_runner_returns_the_exit_code:744` | left | — | card 03.3.2.2 |
| `test_the_default_runner_lets_a_missing_binary_raise:750` | left | — | card 03.3.2.2 |
| `test_auto_takes_bwrap_without_probing_unshare:755` | left | — | card 03.3.2.2 |
| `test_auto_falls_back_to_unshare_without_a_warning:763` | left | — | card 03.3.2.2 |
| `test_auto_lands_on_direct_with_the_design_warning:772` | left | — | card 03.3.2.2 |
| `test_none_is_direct_and_probes_nothing:782` | left | — | card 03.3.2.2 |
| `test_an_explicit_mode_that_cannot_start_raises_and_never_falls_back:794` | left | — | card 03.3.2.2 |
| `test_an_explicit_mode_that_starts_is_used_and_probes_only_itself:805` | left | — | card 03.3.2.2 |
| `test_an_unknown_isolation_request_is_refused:814` | left | — | card 03.3.2.2 |
| `test_resolving_twice_probes_each_mode_once_in_total:823` | left | — | card 03.3.2.2 |
| `test_a_probe_killed_by_a_signal_is_unavailable:830` | left | — | card 03.3.2.2 |
| `test_a_runner_that_mutates_its_argv_does_not_change_the_reason:837` | left | — | card 03.3.2.2 |
| `test_the_default_runner_runs_in_root_with_stdin_at_eof:848` | left | — | card 03.3.2.2 |
| `test_the_default_runner_gives_up_on_a_hung_probe:858` | left | — | card 03.3.2.2 |
| `test_the_default_runner_puts_the_probe_in_a_session_of_its_own:870` | left | — | card 03.3.2.2 |
| — | added | `L::test_run_direct_satisfies_the_launcher_call_shape` | `run_direct`'s first four parameters are `LauncherFn`'s, by name, kind and type; `on_spawn` defaults to `None` |
| — | added | `L::test_kill_tree_falls_back_to_the_process_when_its_group_is_gone` | a process already reaped: `kill()` and `wait()`, nothing raised |
| — | added | `L::test_the_first_failed_check_is_the_one_raised` | `argv` is checked before `cwd`, `cwd` before `timeout` |
| — | added | `L::test_the_outcome_holds_a_copy_of_the_argv` | a new list equal to the one given; changing the given list afterwards changes nothing |

## Added

The four `added` rows of `## Tests`: none has an `am` test behind it.
