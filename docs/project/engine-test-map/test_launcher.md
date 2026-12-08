# Test map: `am` `tests/harness/test_launcher.py`

Source: `am` at `74cc2a0`, `tests/harness/test_launcher.py`. Cards `6d5a7649` and `1d1405df`.

## Findings

1. `kill_tree`'s `PermissionError` branch (`os.getpgid` refused) has no test: on Linux `getpgid` does not refuse a pid
   of the same user, and no test can provoke it without another user's process. The `ProcessLookupError` branch, which
   takes the same path, is proved by `L::test_kill_tree_falls_back_to_the_process_when_its_group_is_gone`. None, by
   design.

2. `IsolationService.probe` refuses a mode other than `bwrap` or `unshare` (`ValueError`, nothing runs), as `am`'s
   `probe` does; no test through the controller can reach it, since the controller only resolves requests and
   `resolve` probes only those two modes. The service's replay of the seam recording proves it:
   `tests/modules/harness/application/services/test_probe_replay.py::test_each_probe_step_answers_what_am_recorded[probe_refuses_direct]`,
   `[probe_refuses_container]` and `[probe_refuses_docker]` ([launcher_seam.md](launcher_seam.md#tests)). Closed by
   card `5b8bca8a`.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `harness/launcher.py`: `kill_tree(process)` | `ChildProcesses().kill_tree(process)` in `unlit/infra/child_processes.py`: starting, waiting on and signalling a process knows no module's types, and the profile lets `adapters/` hold classes only, each importing from `infra/` (`parts.adapters.holds`, `parts.adapters.imports.must`). Public, for milestone 4's bridge |
| `harness/launcher.py`: `run_direct(argv, *, cwd, timeout, stdout_path, on_spawn=None)` | `DirectLauncher(processes, monotonic).run_direct(argv, *, cwd, timeout, stdout_path, on_spawn=None, env=None, pass_fds=())` in `unlit/modules/harness/adapters/direct_launcher.py`; the start and the wait are `ChildProcesses.start` and `ChildProcesses.wait`, and the clock is injected. A layout change: the answers are `am`'s. `env` and `pass_fds` hand an agent its own temp folder ([engine-deviations](../engine-deviations.md), "A harness process works in a temp folder of its own") |
| `harness/launcher.py`: `_kill_tree` | none: an alias kept for `am`'s old callers; `unlit` has none |
| `harness/launcher.py`: `LauncherFn` | `unlit/modules/harness/domain/launcher.py` |
| `harness/launcher.py`: `UnsupportedLauncherError` | `unlit/modules/harness/domain/errors.py`, beside `IsolationUnavailableError` |
| `harness/launcher.py`: `BWRAP_PREFIX`, `UNSHARE_PREFIX`, `_PREFIXES` | `BWRAP_PREFIX`, `UNSHARE_PREFIX` in `unlit/modules/harness/domain/launcher_form.py`; `_PREFIXES` is `LauncherForm.of(mode)`: the isolating launchers (adapters) and the probe (a service) both need the prefixes, and `adapters/` may not import `application/logic/` |
| `harness/launcher.py`: `_UNKNOWN_REASON`, `_SEAM_REASON` | `UNKNOWN_REASON`, `SEAM_REASON` in `domain/launcher_form.py`; public, since two files read them |
| `harness/launcher.py`: `wrap_argv(mode, argv, cwd)` | `wrap_argv(mode, argv)` in `unlit/modules/harness/application/logic/wrap_argv.py`; `cwd` was accepted and never read, so it is not brought over |
| `harness/launcher.py`: `run_bwrap`, `run_unshare` | `IsolatingLauncher(direct, LauncherForm.of(mode)).run` in `unlit/modules/harness/adapters/isolating_launcher.py` |
| `harness/launcher.py`: `LAUNCHERS`, `get_launcher` | `Launchers(direct, bwrap, unshare).get` in `unlit/modules/harness/adapters/launchers.py`; `LAUNCHERS` itself is not exposed, what it mapped is what `get` answers |
| `harness/launcher.py`: `ProbeRunner` | the port `unlit/modules/harness/application/ports/probe_runner.py` |
| `harness/launcher.py`: `PROBE_TIMEOUT`, `default_probe_runner` | `PROBE_TIMEOUT` and `SubprocessProbeRunner(processes, timeout=PROBE_TIMEOUT)` in `unlit/modules/harness/adapters/subprocess_probe_runner.py`, over `ChildProcesses.run_silently` in `unlit/infra/child_processes.py`; the timeout is injected |
| `harness/launcher.py`: `_PROBEABLE`, `_probe_cache`, `probe` | `IsolationService.probe` in `unlit/modules/harness/application/services/isolation_service.py`; the cache is per instance |
| `harness/launcher.py`: `clear_probe_cache` | none: a new `IsolationService` starts empty |
| `harness/launcher.py`: `IsolationRequest`, `ISOLATION_NONE_WARNING`, `Isolation` | `unlit/modules/harness/domain/published.py`, re-exported by `unlit.modules.harness.contract` |
| `harness/launcher.py`: `resolve_isolation` | `IsolationService.resolve`, reached through `HarnessController.resolve_isolation` (`ResolveIsolation` → `IsolationResolved` or `IsolationUnavailable`) |
| `tests/harness/test_launcher.py`: `_FakeProcess` | `RecordingProcess`, local to `L` |
| `tests/harness/test_launcher.py`: `_marks` | none: its test is left |
| `tests/harness/test_launcher.py`: `BWRAP_FORM`, `UNSHARE_FORM`, `BWRAP_PROBE`, `UNSHARE_PROBE` | module constants of the tests that use them, written out by hand |
| `tests/harness/test_launcher.py`: `_Runner` | `FakeProbeRunner` in `tests/fakes/fake_probe_runner.py` |
| `tests/harness/test_launcher.py`: `_recording_run_direct` | `StubChildProcesses`, local to `I` and to `G` |
| `tests/harness/test_launcher.py`: `_fresh_probe_cache` | none: each test builds its own service |

## Tests

Abbreviations: `L` is `tests/modules/harness/adapters/test_direct_launcher.py`; `F` is
`tests/modules/harness/domain/test_launcher.py`; `E` is `tests/modules/harness/domain/test_errors.py`; `W` is
`tests/modules/harness/application/logic/test_wrap_argv.py`; `I` is
`tests/modules/harness/adapters/test_isolating_launcher.py`; `G` is `tests/modules/harness/adapters/test_launchers.py`;
`S` is `tests/modules/harness/adapters/test_subprocess_probe_runner.py`; `R` is
`tests/modules/harness/application/test_resolve_isolation.py`; `P` is `tests/modules/harness/domain/test_published.py`.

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
| `test_get_launcher_direct_returns_the_direct_launcher:293` | reshaped | `G::test_the_direct_launcher_runs_through_the_launcher_call_shape` | `get("direct")` is called through `LauncherFn`'s keyword shape over a stub `ChildProcesses`, not a real child |
| `test_the_unimplemented_modes_are_named_and_refuse:309` | reshaped | `G::test_a_mode_that_cannot_run_is_refused[container-is-a-seam]` | the whole message, `.kind` and `.reason` |
| `test_an_unknown_launcher_name_raises_the_same_error_type:322` | reshaped | `G::test_a_mode_that_cannot_run_is_refused[docker-is-unknown]` | the whole message, `.kind` and `.reason` |
| `test_every_launcher_literal_member_is_accounted_for:333` | reshaped | `G::test_the_four_modes_agree_with_the_runs_launcher_names` | `harness`'s `LauncherMode` and `runs`' `Launcher` have the same four members; `get` answers each |
| `test_on_spawn_is_called_once_with_the_live_process:343` | reshaped | `L::test_on_spawn_is_called_once_with_the_live_process` | the child blocks on a FIFO until the hook opens it, after its `poll()`: the process is live by construction, not by a 0.1 s sleep |
| `test_passing_no_on_spawn_behaves_as_before:365` | moved | `L::test_passing_no_on_spawn_behaves_as_before` | |
| `test_an_on_spawn_that_raises_kills_the_child_and_propagates:379` | moved | `L::test_an_on_spawn_that_raises_kills_the_child_and_propagates` | a second row, a `KeyboardInterrupt`; the child's exit status is SIGKILL and the clock is read once |
| `test_kill_tree_is_public_and_the_old_name_is_an_alias:400` | reshaped | `L::test_kill_tree_never_signals_the_callers_own_process_group` | the kill half; the alias half has no counterpart, `_kill_tree` is not brought over |
| `test_only_the_grandchild_kill_launcher_test_is_soak:412` | left | — | it tests `am`'s soak markers; `unlit` has no soak marker, a test's tier is its folder, and the grandchild test runs on every gate in the unit tier |
| `test_wrap_argv_bwrap_is_the_design_form_then_the_argv:450` | reshaped | `W::test_wrap_argv[bwrap]` | a table row; no `cwd` argument |
| `test_wrap_argv_unshare_is_the_design_form_then_the_argv:455` | reshaped | `W::test_wrap_argv[unshare]` | a table row; no `cwd` argument |
| `test_wrap_argv_direct_is_an_equal_new_list:462` | moved | `W::test_direct_gives_an_equal_new_list` | |
| `test_wrap_argv_does_not_mutate_its_input:470` | moved | `W::test_the_input_argv_is_not_changed` | |
| `test_wrap_argv_passes_awkward_elements_through_one_for_one:480` | moved | `W::test_awkward_elements_pass_through_one_for_one` | |
| `test_wrap_argv_neither_uses_nor_validates_cwd:488` | reshaped | `W::test_wrap_argv[bwrap]`, `W::test_wrap_argv[unshare]`, `W::test_wrap_argv[direct]` | the `cwd` parameter is not brought over; the whole list is compared, so no `--chdir` or path is added |
| `test_wrap_argv_refuses_an_empty_argv_for_every_mode:498` | reshaped | `W::test_an_empty_argv_is_refused_first_whatever_the_mode` | rows `container` and `docker` added: the empty argv is checked before the mode; the whole message |
| `test_wrap_argv_refuses_container_as_the_seam_it_is:505` | reshaped | `W::test_a_mode_that_cannot_run_is_refused[container-is-a-seam]` | the whole message, `.kind` and `.reason` |
| `test_wrap_argv_refuses_an_unknown_mode_naming_all_four:514` | reshaped | `W::test_a_mode_that_cannot_run_is_refused[docker-is-unknown]` | the whole message, `.kind` and `.reason` |
| `test_the_isolating_launchers_hand_run_direct_the_wrapped_argv:549` | reshaped | `I::test_the_isolating_launcher_hands_the_direct_launcher_the_wrapped_argv` | a real `DirectLauncher` over a stub `ChildProcesses`, in place of a monkeypatched `run_direct`: the wrapped argv, `cwd`, log, timeout and the spawn hook reach it |
| `test_the_outcome_argv_is_the_wrapped_argv:585` | moved | `I::test_the_outcome_argv_is_the_wrapped_argv` | |
| `test_the_isolating_launchers_receive_the_bridge_spawn_hook:597` | reshaped | `I::test_run_takes_the_spawn_hook_and_has_the_launcher_call_shape`, `I::test_the_isolating_launcher_hands_the_direct_launcher_the_wrapped_argv` | `am` asks `dispatch._spawn_kwargs` (milestone 4); here `on_spawn` is keyword-only with default `None`, and a given hook is called once with the process |
| `test_get_launcher_returns_each_implemented_mode:604` | moved | `G::test_each_implemented_mode_gives_its_launcher` | |
| `test_the_launchers_map_is_exactly_the_four_modes:610` | reshaped | `G::test_the_four_modes_agree_with_the_runs_launcher_names` | `LAUNCHERS` is not exposed; what it mapped is what `get` answers |
| `test_an_empty_argv_never_reaches_run_direct:620` | moved | `I::test_an_empty_argv_never_reaches_the_direct_launcher` | nothing started and the clock never read |
| `test_a_probe_that_exits_zero_means_available:667` | reshaped | `R::test_resolve_isolation[bwrap-works]`, `R::test_resolve_isolation[unshare-works]`, `R::test_an_explicit_mode_that_starts_probes_only_itself` | through the controller: `IsolationResolved`; the probe argv is the one run |
| `test_a_probe_that_exits_non_zero_names_the_argv_and_the_code:673` | reshaped | `R::test_resolve_isolation[bwrap-exits-non-zero]`, `R::test_resolve_isolation[unshare-exits-non-zero]` | the reason read whole as `IsolationUnavailable.detail` |
| `test_a_probe_that_cannot_start_is_a_reason_not_an_exception:686` | reshaped | `R::test_resolve_isolation[bwrap-cannot-start]`, `R::test_resolve_isolation[bwrap-permission-denied]` | the reason read whole as `IsolationUnavailable.detail` |
| `test_a_probe_that_times_out_is_a_reason:692` | reshaped | `R::test_resolve_isolation[bwrap-times-out]` | the runner raises `ProbeTimedOutError(10.0)`, the port's timeout; the reason read whole |
| `test_any_other_runner_error_propagates_and_is_not_cached:699` | moved | `R::test_a_runner_bug_propagates_and_is_not_remembered` | |
| `test_a_probe_result_is_cached_per_process_including_a_failure:707` | reshaped | `R::test_a_cached_failure_is_answered_again_without_a_probe` | the cache is per `IsolationService`: one service asks once, a new one asks again (`clear_probe_cache` is not brought over) |
| `test_only_the_isolating_modes_can_be_probed:725` | left | — | no caller of the controller can reach `probe` with another mode: `resolve` probes only `bwrap` and `unshare`. The guard stays. Finding 2 |
| `test_probe_without_a_runner_uses_the_default_runner:732` | left | — | `unlit` has no default runner: the runner is a constructor argument of `IsolationService`; the production runner is proved by `S` |
| `test_the_default_runner_returns_the_exit_code:744` | moved | `S::test_the_exit_code_is_returned` | |
| `test_the_default_runner_lets_a_missing_binary_raise:750` | moved | `S::test_a_missing_binary_raises` | |
| `test_auto_takes_bwrap_without_probing_unshare:755` | reshaped | `R::test_resolve_isolation[auto-takes-bwrap]`, `R::test_auto_takes_bwrap_without_probing_unshare` | the result is a table row; which probes ran is its own test |
| `test_auto_falls_back_to_unshare_without_a_warning:763` | reshaped | `R::test_resolve_isolation[auto-falls-back-to-unshare]`, `R::test_auto_falls_back_through_both_probes` | the result is a table row; which probes ran is its own test |
| `test_auto_lands_on_direct_with_the_design_warning:772` | reshaped | `R::test_resolve_isolation[auto-lands-on-direct-with-the-warning]` | a table row; the warning compared whole |
| `test_none_is_direct_and_probes_nothing:782` | reshaped | `R::test_resolve_isolation[none-is-direct]`, `R::test_none_probes_nothing` | the result is a table row; which probes ran is its own test |
| `test_an_explicit_mode_that_cannot_start_raises_and_never_falls_back:794` | reshaped | `R::test_resolve_isolation[bwrap-exits-non-zero]`, `R::test_resolve_isolation[unshare-exits-non-zero]`, `R::test_an_explicit_mode_that_cannot_start_probes_only_itself` | the error is the result `IsolationUnavailable` through the controller |
| `test_an_explicit_mode_that_starts_is_used_and_probes_only_itself:805` | reshaped | `R::test_resolve_isolation[unshare-works]`, `R::test_an_explicit_mode_that_starts_probes_only_itself` | the result is a table row; which probes ran is its own test, for `bwrap` and `unshare` |
| `test_an_unknown_isolation_request_is_refused:814` | moved | `R::test_an_unknown_request_is_refused_and_probes_nothing` | through the controller: the `ValueError` propagates, not a result; the whole message |
| `test_resolving_twice_probes_each_mode_once_in_total:823` | moved | `R::test_resolving_twice_probes_each_mode_once_in_total` | |
| `test_a_probe_killed_by_a_signal_is_unavailable:830` | reshaped | `R::test_resolve_isolation[unshare-killed-by-a-signal]` | a table row; the reason read whole |
| `test_a_runner_that_mutates_its_argv_does_not_change_the_reason:837` | moved | `R::test_a_runner_that_changes_its_argv_does_not_change_the_detail` | |
| `test_the_default_runner_runs_in_root_with_stdin_at_eof:848` | moved | `S::test_the_probe_runs_in_root_with_stdin_at_eof` | |
| `test_the_default_runner_gives_up_on_a_hung_probe:858` | reshaped | `S::test_a_hung_probe_raises_probe_timed_out` | a 0.1 s timeout injected, not monkeypatched; `TimeoutExpired` becomes `ProbeTimedOutError`; no elapsed-time assertion |
| `test_the_default_runner_puts_the_probe_in_a_session_of_its_own:870` | moved | `S::test_the_probe_runs_in_a_session_of_its_own` | |
| — | added | `L::test_run_direct_satisfies_the_launcher_call_shape` | `run_direct`'s first four parameters are `LauncherFn`'s, by name, kind and type; `on_spawn` defaults to `None` |
| — | added | `L::test_kill_tree_falls_back_to_the_process_when_its_group_is_gone` | a process already reaped: `kill()` and `wait()`, nothing raised |
| — | added | `L::test_the_first_failed_check_is_the_one_raised` | `argv` is checked before `cwd`, `cwd` before `timeout` |
| — | added | `L::test_the_outcome_holds_a_copy_of_the_argv` | a new list equal to the one given; changing the given list afterwards changes nothing |
| — | added | `P::test_the_none_warning_is_its_whole_text` | `ISOLATION_NONE_WARNING`, whole |
| — | added | `P::test_isolation_is_a_frozen_value_equal_by_value` | `Isolation` is frozen and equal by value |
| — | added | `P::test_the_modes_and_the_requests_are_four_names_each` | `LauncherMode` and `IsolationRequest`, each its four names in order |
| — | added | `E::test_probe_timed_out_names_the_seconds_and_is_a_timeout` | `ProbeTimedOutError`: `.seconds`, the message, a `TimeoutError` and so an `OSError` |
| — | added | `S::test_the_default_timeout_is_ten_seconds` | `PROBE_TIMEOUT` is 10 s and is `SubprocessProbeRunner`'s default |
| — | added | `tests/modules/harness/domain/test_launcher_form.py::test_a_form_puts_its_prefix_before_a_new_list` | a form's prefix, then a new list; the input unchanged |

## Added

The ten `added` rows of `## Tests`: none has an `am` test behind it.
