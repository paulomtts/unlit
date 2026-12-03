# Seam map: the launcher's recorded cases

Source: card `5b8bca8a`; the launcher's seam recording, `tests/scenario/recordings/seams/launcher.json`, made by `am`
at `74cc2a0` (format 1); design l. 193-199. The card names no `am` test file, so this page has no `am` test rows: one
row per recorded case, in the recording's order.

Each replay undoes the recording's masks per case, with the case folder `tmp_path / <id>`: `<python>` is
`sys.executable`, `<case>` and `<tmp>/work/<id>` are the case folder, a `"nan"` timeout is `float("nan")`. A masked
`<duration>` is not compared as a value: the launcher is given a clock whose two readings are `100.0` and `101.5`, and
`duration` is `1.5`. A raised case is asserted by its class name and its whole message.

## Findings

1. **The real isolation tools.** The isolated runs under the real `bwrap` and `unshare` (the log, the ready file and
   the tree kill of `bwrap_exit_zero_captures_stdout`, `unshare_exit_zero_captures_stdout`,
   `bwrap_timeout_kills_the_tree` and `unshare_timeout_kills_the_tree`) are proved by no gate test: CI's
   `ubuntu-latest` installs no `bwrap` and may refuse unprivileged user namespaces, and a test may be neither skipped
   nor conditional on the machine. The wrapped argv `am` handed its child is proved to be the one `unlit` hands its
   child, and the tree kill is proved for the direct launcher. Milestone 3, the maintainer's call.

## Tests

Abbreviations: `A` is `tests/modules/harness/adapters/test_launcher_replay.py`; `WR` is
`tests/modules/harness/application/logic/test_wrap_replay.py`; `PR` is
`tests/modules/harness/application/services/test_probe_replay.py`; `RR` is
`tests/modules/harness/application/test_resolve_replay.py`.

`A::test_every_recorded_case_is_replayed` fails the gate when the recording's cases change: 72 unique ids, and per
`call` `run_direct` 18, `kill_tree` 1, `get_launcher` 5, `launchers` 1, `wrap_argv` 11, `run_bwrap` 3, `run_unshare`
3, `probe` 13, `default_probe_runner` 5 and `resolve_isolation` 12.

| case | verdict | `unlit` test | note |
|---|---|---|---|
| `direct_exit_zero_captures_stdout` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_exit_zero_captures_stdout]` | |
| `direct_stderr_is_merged_into_the_log` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_stderr_is_merged_into_the_log]` | |
| `direct_non_zero_exit_is_a_value` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_non_zero_exit_is_a_value]` | |
| `direct_timeout_keeps_the_partial_log` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_timeout_keeps_the_partial_log]` | |
| `direct_timeout_kills_the_tree` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_timeout_kills_the_tree]` | `tree_gone`: a blocking `flock` on the grandchild's lock file, taken after the call, returns |
| `direct_runs_in_its_cwd` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_runs_in_its_cwd]` | the child's `os.getcwd()` compared as text with the case folder |
| `direct_missing_cwd_is_refused` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_missing_cwd_is_refused]` | |
| `direct_file_cwd_is_refused` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_file_cwd_is_refused]` | `given.files` writes the file first |
| `direct_zero_timeout_is_refused` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_zero_timeout_is_refused]` | |
| `direct_negative_timeout_is_refused` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_negative_timeout_is_refused]` | |
| `direct_nan_timeout_is_refused` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_nan_timeout_is_refused]` | |
| `direct_empty_argv_is_refused` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_empty_argv_is_refused]` | |
| `direct_missing_executable_raises` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_missing_executable_raises]` | the empty log is created before the start |
| `direct_stdin_is_at_eof` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_stdin_is_at_eof]` | `given.stdin` is not fed: `ChildProcesses.start` gives the child `/dev/null` whatever the caller's stdin is |
| `direct_old_log_is_truncated` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_old_log_is_truncated]` | `given.files` writes the old log first |
| `direct_on_spawn_sees_the_live_process` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_on_spawn_sees_the_live_process]` | `on_spawn` `record`: calls, `poll() is None`, `args[0]`, `returncode` after the call |
| `direct_no_on_spawn_is_plain` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_no_on_spawn_is_plain]` | |
| `direct_raising_on_spawn_kills_the_child` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_raising_on_spawn_kills_the_child]` | `on_spawn` `raise`: calls, and `poll() is not None` after the call |
| `kill_tree_spares_the_own_group` | replayed | `A::test_kill_tree_spares_the_callers_own_group[kill_tree_spares_the_own_group]` | a stand-in process with this process's pid |
| `get_launcher_direct` | replayed | `A::test_get_answers_the_launcher_am_named[get_launcher_direct]` | `get` returns the bound method `direct.run_direct`, not a module function |
| `get_launcher_bwrap` | replayed | `A::test_get_answers_the_launcher_am_named[get_launcher_bwrap]` | `get` returns the bound method `bwrap.run` of the `bwrap` launcher, not a module function |
| `get_launcher_unshare` | replayed | `A::test_get_answers_the_launcher_am_named[get_launcher_unshare]` | `get` returns the bound method `unshare.run` of the `unshare` launcher, not a module function |
| `get_launcher_container_is_refused` | replayed | `A::test_get_answers_the_launcher_am_named[get_launcher_container_is_refused]` | |
| `get_launcher_unknown_is_refused` | replayed | `A::test_get_answers_the_launcher_am_named[get_launcher_unknown_is_refused]` | |
| `launchers_map` | replayed | `A::test_the_launchers_map_is_what_get_answers[launchers_map]` | no `LAUNCHERS` map: each named entry is what `get` answers; `container`'s `null` is `UnsupportedLauncherError` with `SEAM_REASON` |
| `wrap_bwrap` | replayed | `WR::test_wrap_argv_answers_what_am_recorded[wrap_bwrap]` | no `cwd` parameter: the recorded `<case>/missing` is dropped |
| `wrap_unshare` | replayed | `WR::test_wrap_argv_answers_what_am_recorded[wrap_unshare]` | no `cwd` parameter: the recorded `<case>/missing` is dropped |
| `wrap_direct` | replayed | `WR::test_wrap_argv_answers_what_am_recorded[wrap_direct]` | no `cwd` parameter: the recorded `<case>/missing` is dropped |
| `wrap_awkward_bwrap` | replayed | `WR::test_wrap_argv_answers_what_am_recorded[wrap_awkward_bwrap]` | no `cwd` parameter: the recorded `<case>/missing` is dropped |
| `wrap_awkward_unshare` | replayed | `WR::test_wrap_argv_answers_what_am_recorded[wrap_awkward_unshare]` | no `cwd` parameter: the recorded `<case>/missing` is dropped |
| `wrap_awkward_direct` | replayed | `WR::test_wrap_argv_answers_what_am_recorded[wrap_awkward_direct]` | no `cwd` parameter: the recorded `<case>/missing` is dropped |
| `wrap_empty_argv_bwrap` | replayed | `WR::test_wrap_argv_answers_what_am_recorded[wrap_empty_argv_bwrap]` | no `cwd` parameter: the recorded `<case>/missing` is dropped |
| `wrap_empty_argv_unshare` | replayed | `WR::test_wrap_argv_answers_what_am_recorded[wrap_empty_argv_unshare]` | no `cwd` parameter: the recorded `<case>/missing` is dropped |
| `wrap_empty_argv_direct` | replayed | `WR::test_wrap_argv_answers_what_am_recorded[wrap_empty_argv_direct]` | no `cwd` parameter: the recorded `<case>/missing` is dropped |
| `wrap_container_is_refused` | replayed | `WR::test_wrap_argv_answers_what_am_recorded[wrap_container_is_refused]` | no `cwd` parameter: the recorded `<case>/missing` is dropped |
| `wrap_unknown_is_refused` | replayed | `WR::test_wrap_argv_answers_what_am_recorded[wrap_unknown_is_refused]` | no `cwd` parameter: the recorded `<case>/missing` is dropped |
| `bwrap_exit_zero_captures_stdout` | left | `A::test_an_isolated_run_answers_what_am_recorded[bwrap_exit_zero_captures_stdout]` | the real `bwrap` is not a gate: Not replayed |
| `unshare_exit_zero_captures_stdout` | left | `A::test_an_isolated_run_answers_what_am_recorded[unshare_exit_zero_captures_stdout]` | the real `unshare` is not a gate: Not replayed |
| `bwrap_timeout_kills_the_tree` | left | `A::test_an_isolated_run_answers_what_am_recorded[bwrap_timeout_kills_the_tree]` | the real `bwrap` is not a gate: Not replayed |
| `unshare_timeout_kills_the_tree` | left | `A::test_an_isolated_run_answers_what_am_recorded[unshare_timeout_kills_the_tree]` | the real `unshare` is not a gate: Not replayed |
| `bwrap_empty_argv_is_refused` | replayed | `A::test_an_isolated_run_answers_what_am_recorded[bwrap_empty_argv_is_refused]` | nothing started, no log |
| `unshare_empty_argv_is_refused` | replayed | `A::test_an_isolated_run_answers_what_am_recorded[unshare_empty_argv_is_refused]` | nothing started, no log |
| `probe_available_bwrap` | replayed | `PR::test_each_probe_step_answers_what_am_recorded[probe_available_bwrap]` | |
| `probe_available_unshare` | replayed | `PR::test_each_probe_step_answers_what_am_recorded[probe_available_unshare]` | |
| `probe_non_zero_names_argv_and_code` | replayed | `PR::test_each_probe_step_answers_what_am_recorded[probe_non_zero_names_argv_and_code]` | |
| `probe_missing_binary_is_a_reason` | replayed | `PR::test_each_probe_step_answers_what_am_recorded[probe_missing_binary_is_a_reason]` | the runner raises `FileNotFoundError(2, "No such file or directory", "bwrap")` |
| `probe_permission_denied_is_a_reason` | replayed | `PR::test_each_probe_step_answers_what_am_recorded[probe_permission_denied_is_a_reason]` | the runner raises `PermissionError(13, "Permission denied", "bwrap")` |
| `probe_timeout_is_a_reason` | replayed | `PR::test_each_probe_step_answers_what_am_recorded[probe_timeout_is_a_reason]` | `TimeoutExpired` is `ProbeTimedOutError(10.0)`, the `ProbeRunner` port's timeout error |
| `probe_other_error_propagates_uncached` | replayed | `PR::test_each_probe_step_answers_what_am_recorded[probe_other_error_propagates_uncached]` | one service across both steps |
| `probe_caches_a_failure` | replayed | `PR::test_each_probe_step_answers_what_am_recorded[probe_caches_a_failure]` | one service across both steps: the second makes no call |
| `probe_refuses_direct` | replayed | `PR::test_each_probe_step_answers_what_am_recorded[probe_refuses_direct]` | closes [test_launcher.md, Finding 2](test_launcher.md#findings) |
| `probe_refuses_container` | replayed | `PR::test_each_probe_step_answers_what_am_recorded[probe_refuses_container]` | closes [test_launcher.md, Finding 2](test_launcher.md#findings) |
| `probe_refuses_docker` | replayed | `PR::test_each_probe_step_answers_what_am_recorded[probe_refuses_docker]` | closes [test_launcher.md, Finding 2](test_launcher.md#findings) |
| `probe_killed_by_a_signal` | replayed | `PR::test_each_probe_step_answers_what_am_recorded[probe_killed_by_a_signal]` | |
| `probe_runner_mutating_argv` | replayed | `PR::test_each_probe_step_answers_what_am_recorded[probe_runner_mutating_argv]` | the runner appends to the argv it is handed; the reason is unchanged |
| `default_runner_returns_the_exit_code` | replayed | `A::test_the_probe_runner_answers_what_am_recorded[default_runner_returns_the_exit_code]` | |
| `default_runner_missing_binary_raises` | replayed | `A::test_the_probe_runner_answers_what_am_recorded[default_runner_missing_binary_raises]` | |
| `default_runner_root_and_stdin_eof` | replayed | `A::test_the_probe_runner_answers_what_am_recorded[default_runner_root_and_stdin_eof]` | |
| `default_runner_gives_up_on_a_hung_probe` | replayed | `A::test_the_probe_runner_answers_what_am_recorded[default_runner_gives_up_on_a_hung_probe]` | `ProbeTimedOutError` (`probe timed out after 0.1s`, the timeout injected), not `TimeoutExpired` after 10 s: [engine-deviations.md](../engine-deviations.md#a-hung-probe-raises-probetimedouterror) |
| `default_runner_own_session` | replayed | `A::test_the_probe_runner_answers_what_am_recorded[default_runner_own_session]` | |
| `auto_takes_bwrap` | replayed | `RR::test_each_resolve_step_answers_what_am_recorded[auto_takes_bwrap]` | |
| `auto_falls_back_to_unshare` | replayed | `RR::test_each_resolve_step_answers_what_am_recorded[auto_falls_back_to_unshare]` | |
| `auto_lands_on_direct_with_a_warning` | replayed | `RR::test_each_resolve_step_answers_what_am_recorded[auto_lands_on_direct_with_a_warning]` | |
| `none_probes_nothing` | replayed | `RR::test_each_resolve_step_answers_what_am_recorded[none_probes_nothing]` | |
| `explicit_bwrap_unavailable_raises` | replayed | `RR::test_each_resolve_step_answers_what_am_recorded[explicit_bwrap_unavailable_raises]` | the controller answers `IsolationUnavailable(mode, detail)`; `IsolationUnavailableError(mode, detail)` prints the recorded message |
| `explicit_unshare_unavailable_raises` | replayed | `RR::test_each_resolve_step_answers_what_am_recorded[explicit_unshare_unavailable_raises]` | the controller answers `IsolationUnavailable(mode, detail)`; `IsolationUnavailableError(mode, detail)` prints the recorded message |
| `explicit_bwrap_available` | replayed | `RR::test_each_resolve_step_answers_what_am_recorded[explicit_bwrap_available]` | |
| `unknown_request_direct` | replayed | `RR::test_each_resolve_step_answers_what_am_recorded[unknown_request_direct]` | the `ValueError` propagates from the controller |
| `unknown_request_container` | replayed | `RR::test_each_resolve_step_answers_what_am_recorded[unknown_request_container]` | the `ValueError` propagates from the controller |
| `unknown_request_empty` | replayed | `RR::test_each_resolve_step_answers_what_am_recorded[unknown_request_empty]` | the `ValueError` propagates from the controller |
| `unknown_request_upper_auto` | replayed | `RR::test_each_resolve_step_answers_what_am_recorded[unknown_request_upper_auto]` | the `ValueError` propagates from the controller |
| `resolve_twice_probes_once` | replayed | `RR::test_each_resolve_step_answers_what_am_recorded[resolve_twice_probes_once]` | one controller across both steps: the second makes no call |

## Not replayed

- `bwrap_exit_zero_captures_stdout`: it runs the real `bwrap`, which no gate machine is sure to have (Finding 1).
  `A::test_an_isolated_run_answers_what_am_recorded[bwrap_exit_zero_captures_stdout]` proves instead that the isolating
  launcher, over a real `DirectLauncher` and a stand-in `ChildProcesses` whose `wait` answers `0`, starts and returns
  the recorded wrapped argv, exit code `0`, not timed out, and the case's log path. Not proved: the log's `hello`.
- `unshare_exit_zero_captures_stdout`: it runs the real `unshare` in a new user namespace, which a gate machine may
  refuse (Finding 1). `A::test_an_isolated_run_answers_what_am_recorded[unshare_exit_zero_captures_stdout]` proves the
  recorded wrapped argv, exit code `0`, not timed out, and the case's log path, as above. Not proved: the log's `hello`.
- `bwrap_timeout_kills_the_tree`: it runs the real `bwrap` (Finding 1).
  `A::test_an_isolated_run_answers_what_am_recorded[bwrap_timeout_kills_the_tree]` proves, with a stand-in `wait` that
  answers `None`, the recorded wrapped argv, no exit code and `timed_out`. Not proved: the log, the ready file and the
  tree kill under `bwrap`; the tree kill is proved for the direct launcher by
  `A::test_a_direct_run_answers_what_am_recorded[direct_timeout_kills_the_tree]`, and the isolating launcher passes
  through `DirectLauncher.run_direct`
  (`tests/modules/harness/adapters/test_isolating_launcher.py::test_the_isolating_launcher_hands_the_direct_launcher_the_wrapped_argv`).
- `unshare_timeout_kills_the_tree`: it runs the real `unshare` (Finding 1).
  `A::test_an_isolated_run_answers_what_am_recorded[unshare_timeout_kills_the_tree]` proves the recorded wrapped argv,
  no exit code and `timed_out`, as above. Not proved: the log, the ready file and the tree kill under `unshare`; the
  direct launcher's tree kill and the pass-through are proved as for `bwrap_timeout_kills_the_tree`.
