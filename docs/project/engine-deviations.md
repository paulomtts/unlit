# Deviations of `unlit` from `am`

Each section is a place where `unlit` deliberately prints or does something other than `am` (`agent-manager`, commit
`74cc2a0`), because `am` has a defect the maintainer chose to fix. The recordings of milestone 0 stay as `am` made them,
in `tests/recordings/`; milestone 5's replay of them expected each difference below. That replay, the scenario tier
(`tests/scenario/`), left with milestone M11 on 2026-12-22, so each section's **Milestone 5.** bullet and
`tests/scenario/` paths are history, and a section written from now on has the first four bullets (**`am`.**,
**`unlit`.**, **Differs from.**, **Commit.**). A deviation that changes a recorded value also changes the `unlit` test
that pinned the old value, and that edit is the deviation, not a weakened test.

## The writer's busy timeout is 250 ms

- **`am`.** The writer connection waits `BUSY_TIMEOUT_SECONDS = 30.0` inside SQLite for a lock. A contended `BEGIN
  IMMEDIATE` blocks about 30 s, so `BusyRetry` sees its 10 s deadline passed after one try and raises `StoreBusyError`
  ('1 attempt(s) over 30.0 s'); the 5-attempt budget never fires, and the stalled single writer thread makes a queued
  `beat` land late against `LEASE_STALE_SECONDS = 30`.
- **`unlit`.** The writer connection sets `PRAGMA busy_timeout` to `WRITER_BUSY_TIMEOUT_SECONDS = 0.25`
  (`unlit/modules/runstore/adapters/db_run_store.py`), so `BusyRetry`'s tries and backoff do the waiting. A write that
  stays blocked is tried 5 times and raises '5 attempt(s) over N s'. `RunsDatabase`'s 30 s stays for opening the file
  and for reads.
- **Differs from.** The recording `store_busy_exit_3` (its envelope and cleanup messages say '1 attempt(s)') and `am`'s
  pin of the 30 s write wait; the `unlit` pin is `test_the_writer_waits_for_a_lock_a_quarter_second_so_the_retries_do_the_waiting`.
- **Commit.** `78fa7bf`.
- **Milestone 5.** The replay ran `store_busy_exit_3`'s own checks only (replay map Findings 6), until the replay
  left with the scenario tier (milestone M11, owner decision 12-09): its stderr's heartbeat lines are not reproducible.
  Were its form compared, it would expect 'through 5 attempt(s)' where the recording says '1 attempt(s)'.

## Every datetime prints as ISO 8601 with a `T`

- **`am`.** The envelope serialiser dumps with `default=str`, so a `datetime` prints as `2026-10-07 05:48:08+00:00`
  (space) in `runs` `started_at` and in the `status` tree's `started_at` and `ended_at`, while `lease_fields`,
  `control_view` and events print `2026-10-07T05:48:08+00:00` (`T`).
- **`unlit`.** `unlit/cli/terminal.py` prints every `datetime` with `.isoformat()`; offsets stay `+00:00`, no `Z`.
- **Differs from.** The recordings that mask those values as `<time:N:space-offset>`: `contract_runs`, `contract_status`
  and the other `contract_*` and `board_*` recordings holding a `runs` or `status` read (3,593 values in all), and
  `one_card_run` (`one_card_run.json:2595`) and `wiring_card_run` (`wiring_card_run.json:291`), 30 values each. The
  lane-form recordings, whose times the mask writes unranked as `<lane-time:space-offset>`: `integrate_clean`
  (`integrate_clean.json:507`, 58 values), `integrate_conflict_resolved` (`integrate_conflict_resolved.json:549`,
  62 values) and `integrate_red_suite` (`integrate_red_suite.json:519`, 58 values).
- **Commit.** `265c5ed`.
- **Milestone 5.** The replay must expect the `T` form where a recording holds the space form for `started_at` and
  `ended_at`, in both the ranked `<time:N:...>` and the unranked `<lane-time:...>` placeholders (`replay_expected.py`,
  `iso-datetime`).

## `highest_attempt` reads like `recorded_attempts`

- **`am`.** `highest_attempt` creates the run's folder and counts a plain file named `<phase>.N` as an attempt, while
  `recorded_attempts` creates nothing and counts only folders.
- **`unlit`.** `LocalRunTree.highest_attempt` counts the folders `recorded_attempts` lists and creates nothing; a plain
  file stops the count. Nothing in `unlit` calls it outside tests.
- **Differs from.** `am`'s pin of the plain file counted and of the run folder made. No recording holds an output that
  depends on it (searched `tests/recordings/*.json`; no command reaches the function).
- **Commit.** `6e3be04`.
- **Milestone 5.** The replay need expect nothing.

## A naive `now` given to `backup_path` is UTC

- **`am`.** A naive datetime is read as local time, so the backup stamp depends on the machine's zone.
- **`unlit`.** `StoreLayout.backup_path` reads a naive datetime as UTC, like the rest of the module.
- **Differs from.** No `am` test and no recording pins it; production passes an aware clock time.
- **Commit.** `a375939`.
- **Milestone 5.** The replay need expect nothing.

## `review_blockers_gate` renders blockers as JSON

- **`am`.** A non-string blocker is rendered with Python `str`: `review left 2 unresolved blocker(s): 1; {'a': 1}`.
- **`unlit`.** It is rendered with `_js_text`, as `critic_blockers_gate` renders a reason: `1; {"a":1}`, `true`, `null`.
- **Differs from.** `am`'s `test_non_string_blockers_are_rendered_not_raised_on:886`; the `unlit` pin is
  `test_review_blockers_gate[non-string blockers are rendered as json, like the critic's reason]`. The recordings hold only
  string blockers (`review left 1 unresolved blocker(s): the review-fail marker names ...`), so none changes.
- **Commit.** `8e5f470`.
- **Milestone 5.** The replay need expect nothing for the recordings; a run with a non-string blocker shows JSON.

## `review_blockers_gate` judges an `unresolved_blockers` that cannot be iterated

- **`am`.** A truthy `unresolved_blockers` with no iteration (`5`, `True`) raises `TypeError`, unlike every other gate.
- **`unlit`.** Such a value is one blocker: the verdict is `{"blocked": "review", "detail": "review left 1 unresolved
  blocker(s): 5"}` (`true` for `True`).
- **Differs from.** `am` has no test of it; `unlit` pinned the `TypeError` and now pins the verdict
  (`test_an_unresolved_blockers_value_with_no_iteration_is_judged_as_one_blocker`). No recording holds such a value.
- **Commit.** `31d6921`.
- **Milestone 5.** The replay need expect nothing.

## A `COMMIT` that fails rolls back in `immediate`

- **`am`.** `immediate` committed outside its `try`, so a `COMMIT` that failed (a deferred foreign key refused at
  `COMMIT`) left the transaction open, and the writer's next job ran inside it.
- **`unlit`.** `immediate` (`unlit/infra/sql/transactions.py`) commits inside its `try` and rolls back when the commit
  fails, so the next job starts clean.
- **Differs from.** `am` has no test of it; the `unlit` pin is
  `tests/modules/runstore/adapters/test_runs_database.py::test_immediate_rolls_back_when_the_commit_itself_fails`. No
  recording holds an output that depends on it (searched `tests/recordings/*.json`).
- **Commit.** `300f085`.
- **Milestone 5.** The replay need expect nothing.

## A heartbeat error other than `StoreBusyError` keeps the heartbeat beating

- **`am`.** A heartbeat error other than `StoreBusyError` ended the heartbeat thread silently, and the lease went stale
  under a live run.
- **`unlit`.** `Lease` (`unlit/modules/runstore/adapters/live_control.py`) logs such an error as an error naming the
  token and keeps beating; only a `LeaseLostError` ends the thread.
- **Differs from.** A log line only; the `unlit` pin is
  `tests/modules/runstore/adapters/test_live_control.py::test_a_raw_error_is_logged_and_the_next_beat_moves_the_heartbeat`.
  No recording holds an output that depends on it (searched `tests/recordings/*.json`; the `missed a
  heartbeat` message of `store_busy_exit_3` is a `StoreBusyError`, which this does not change).
- **Commit.** `300f085`.
- **Milestone 5.** The replay need expect nothing.

## `LiveControl` runs every database call off the event loop thread

- **`am`.** `apply_pending` and the close of the control window ran synchronously on the event loop, so a busy
  database stalled the run's own tasks.
- **`unlit`.** `LiveControl.watch` and `controlled` (`unlit/modules/runstore/adapters/live_control.py`) run every
  database call in a worker thread (`apply_pending_off_loop`, `asyncio.to_thread`) and keep the order: request then mark
  each row, watcher stopped, window closed, one final sweep; the `StopSignal` is still called on the loop.
- **Differs from.** The `unlit` pin is
  `tests/modules/runstore/adapters/test_live_control.py::test_controls_touch_the_database_off_the_event_loop_thread`.
  The order of the steps is unchanged, so no recording holds an output that depends on it (searched
  `tests/recordings/*.json`).
- **Commit.** `300f085`.
- **Milestone 5.** The replay need expect nothing.

## `replay` and `diverging` skip a line outside `NODE_KINDS`

- **`am`.** `replay` folded any line that was not a run, story, subtask or phase upsert as an attempt.
- **`unlit`.** `replay` and `diverging` (`unlit/modules/runstore/adapters/run_replay.py`) skip a line outside
  `NODE_KINDS` (`lease_acquired`, `control_handled`, and the rest), so a caller that passes every event of a run gets
  the same tree.
- **Differs from.** `am`'s callers pass only `NODE_KINDS` lines, so no recording holds an output that depends on it
  (searched `tests/recordings/*.json`); the `unlit` pins are
  `tests/modules/runstore/adapters/test_run_replay.py::test_replay_skips_the_events_that_are_not_nodes_of_the_tree` and
  `::test_diverging_skips_the_events_that_are_not_nodes_of_the_tree`.
- **Commit.** `300f085`.
- **Milestone 5.** The replay need expect nothing.

## `DbRunStore.read` runs a read in one `read_snapshot`

- **`am`.** `Store.read` ran multi-statement reads on an autocommit connection, so `load_run` could return a tree that
  matched no committed state while the writer committed.
- **`unlit`.** `DbRunStore.read` (`unlit/modules/runstore/adapters/db_run_store.py`) runs its query inside one
  `read_snapshot`, so `load_run`, `latest_open_checkpoint` and every reader built on it see one state.
- **Differs from.** The `unlit` pin is
  `tests/modules/runstore/adapters/test_db_run_store.py::test_one_read_sees_one_committed_state_whatever_the_writer_commits_meanwhile`.
  No recording holds an output that depends on it (searched `tests/recordings/*.json`): a recorded read never
  raced a commit.
- **Commit.** `300f085`.
- **Milestone 5.** The replay need expect nothing.

## `Detach` opens the log before it forks

- **`am`.** `fork_detacher(body, log)` assumes `log` exists. When it does not, the child's redirect fails (the log is
  opened `O_WRONLY|O_APPEND`, without `O_CREAT`), its traceback goes to the parent's inherited stderr instead of a
  log, and it exits 1 without running the body; a log whose mode changed after it was created is used as it is.
- **`unlit`.** `HarnessController.detach` (`DetachService.detach`) first opens the log as a run log is opened (created
  when missing, content kept, mode exactly 0600), then forks; when that open fails, nothing is forked and the result
  is `DetachRefused`.
- **Differs from.** No recording and no `am` test: every `am` caller created the log first, and its fork tests `touch`
  it. The `unlit` pins are
  `tests/modules/harness/application/test_detach.py::test_detach_result[detached]` and `[refused-open]`.
- **Commit.** `90f014c`.
- **Milestone 5.** The replay need expect nothing: every recorded detached run created its log before the fork.

## A failed fork closes the go pipe

- **`am`.** When `os.fork` raises (`EAGAIN`, `ENOMEM`), the pipe's read and write ends stay open in the parent: two
  descriptors leak per failed detach.
- **`unlit`.** `fork_session` (`unlit/infra/process_fork.py`) closes both ends and lets the `OSError` propagate; the
  controller returns `DetachRefused`.
- **Differs from.** No recording and no `am` test. The `unlit` pin is
  `tests/modules/harness/adapters/test_fork_detacher.py::test_a_failed_fork_leaves_no_pipe_end_open`.
- **Commit.** `161cb5d`.
- **Milestone 5.** The replay need expect nothing: no recording holds a failed fork.

## A detached child's output comes before its traceback

- **`am`.** When the body raises, `_child` prints the traceback to stderr (line-buffered) before it flushes stdout. When
  stdout is block-buffered, as it is when the process did not start on a terminal, the body's last output lands in
  the log after the traceback.
- **`unlit`.** The child flushes stdout before it prints the traceback, so the log holds the body's output, then the
  traceback, whatever the buffering.
- **Differs from.** No recording and no `am` test (`am`'s test asserts only that the traceback is in the log). The
  `unlit` pin is
  `tests/modules/harness/adapters/test_fork_detacher.py::test_a_child_whose_body_raises_leaves_its_traceback_in_the_log`.
- **Commit.** `161cb5d`.
- **Milestone 5.** The replay need expect nothing: the recordings do not hold a detached child's log.

## A hung probe raises `ProbeTimedOutError`

- **`am`.** `default_probe_runner` lets `subprocess.TimeoutExpired` out after its fixed `PROBE_TIMEOUT` of 10 s.
- **`unlit`.** `SubprocessProbeRunner` (`unlit/modules/harness/adapters/subprocess_probe_runner.py`) kills the probe and
  raises `ProbeTimedOutError(seconds)` (`probe timed out after <seconds>s`), the timeout injected;
  `IsolationService.probe` reports it as the same reason text as `am` (`... timed out after 10s`).
- **Differs from.** The seam case `default_runner_gives_up_on_a_hung_probe`; the `unlit` pins are
  `tests/modules/harness/adapters/test_subprocess_probe_runner.py::test_a_hung_probe_raises_probe_timed_out` and
  `tests/modules/harness/adapters/test_launcher_replay.py::test_the_probe_runner_answers_what_am_recorded[default_runner_gives_up_on_a_hung_probe]`.
- **Commit.** `b0e2f49`.
- **Milestone 5.** The replay need expect nothing: no outer recording holds the runner's exception, and the probe's
  reason text is unchanged.

## An interrupted wait on a harness process kills its tree

- **`am`.** `run_direct` waits on the child unguarded: a `KeyboardInterrupt`, or any exception a signal handler raises,
  leaves the process group running unsupervised.
- **`unlit`.** `DirectLauncher.run_direct` kills the process tree on any `BaseException` out of the wait and re-raises it,
  as it already does for a failing `on_spawn`.
- **Differs from.** No recording: the seam cases never interrupt a wait. The `unlit` pin is
  `tests/modules/harness/adapters/test_direct_launcher.py::test_a_wait_that_raises_kills_the_tree_and_propagates`.
- **Commit.** `19cc642`.
- **Milestone 5.** The replay need expect nothing: no recording holds an interrupted wait.

## `kill_tree` does not signal a reaped process

- **`am`.** `_kill_tree` reads the process group of `process.pid` and kills it even when the process was already reaped,
  so a recycled pid could take a stranger's group down.
- **`unlit`.** `ChildProcesses.kill_tree` returns without signalling when `process.returncode` is set.
- **Differs from.** No recording: `kill_tree_spares_the_own_group` has an unreaped stand-in, and its answer is
  unchanged. The `unlit` pin is
  `tests/modules/harness/adapters/test_direct_launcher.py::test_kill_tree_does_not_signal_a_process_that_is_already_reaped`.
- **Commit.** `dde3827`.
- **Milestone 5.** The replay need expect nothing: no recorded case reaps the process before `kill_tree`.

## A probe timeout kills the probe's whole group

- **`am`.** `default_probe_runner` uses `subprocess.run(timeout=)`, which kills only the direct child; what the probe
  started in its own session lives on.
- **`unlit`.** `ChildProcesses.run_silently` starts the probe, waits, and on a timeout (or any exception) calls
  `kill_tree` before re-raising, so the probe's group dies with it.
- **Differs from.** The seam case `default_runner_gives_up_on_a_hung_probe` observes only the exception, which is
  unchanged. The `unlit` pin is
  `tests/modules/harness/adapters/test_subprocess_probe_runner.py::test_a_timeout_kills_what_the_probe_started`.
- **Commit.** `a5b5ca7` and `adb8638` (the test), `8f0429d` (the test's final form).
- **Milestone 5.** The replay need expect nothing: no recording holds a process the probe started.

## A forked child holds no pipe end of an earlier fork

- **`am`.** A second overlapping detach inherits the write end of the first child's pipe, so the first never sees EOF
  while the second lives and the "runs nothing if its parent dies first" guarantee fails.
- **`unlit`.** `fork_session` tracks the open write ends and the child closes every one before it reads its pipe.
- **Differs from.** No recording and no `am` test. The `unlit` pin is
  `tests/modules/harness/adapters/test_fork_detacher.py::test_a_dropped_parent_end_frees_its_child_while_a_later_child_lives`.
- **Commit.** `43864f5`.
- **Milestone 5.** The replay need expect nothing: the recordings hold no overlapping detaches.

## A stem or run id that is not one path component is refused

- **`am`.** `board_report_path` and `create_board_log` join the stem as given, and a run id is joined into the run
  tree as given, so `../x`, `a/b` or an absolute path leaves the folder.
- **`unlit`.** `OpenBoardLog` and `OpenRunLog` answer `DetachRefused("UnsafeNameError", "<name!r> is not a single path
  component")` before any folder or file is made, for an empty name, `.`, `..`, or one holding `/` or a NUL.
  `StoreLayout` itself still joins as given.
- **Differs from.** No recording. The `unlit` pins are
  `tests/modules/harness/application/test_open_board_log.py::test_a_stem_that_is_not_one_path_component_is_refused_before_anything_opens`,
  `tests/modules/harness/application/test_open_run_log.py::test_a_run_id_that_is_not_one_path_component_is_refused_before_anything_opens`
  and `tests/modules/harness/application/logic/test_detach_files.py::test_a_stem_that_is_not_one_path_component_is_refused`;
  the `am` test `test_a_stem_is_joined_as_given` was replaced by them.
- **Commit.** `ac59ed0`.
- **Milestone 5.** The replay must expect a refusal where `am` accepted such a name; the recordings hold none.

## The re-exec flushes stdout and stderr first

- **`am`.** `os.execve` replaces the process without flushing, so buffered output is lost on a successful re-exec.
- **`unlit`.** `InterpreterReexec.exec` flushes `sys.stdout` then `sys.stderr` before replacing the process, ignoring
  `OSError` and `ValueError` from a stream that cannot be flushed.
- **Differs from.** No recording. The `unlit` pins are
  `tests/modules/harness/adapters/test_interpreter_reexec.py::test_the_output_buffered_so_far_is_flushed_before_the_process_is_replaced`
  and `...::test_a_stream_that_cannot_be_flushed_does_not_stop_the_exec`.
- **Commit.** `e5aa608`.
- **Milestone 5.** The replay need expect nothing visible except output `am` lost now being present.

## The stale-branch ref and the scratch folder are named for unlit

- **`am`.** Preserves a stale branch at `refs/am/stale/<branch>/<sha8>-<stamp>` and writes rebuilt commits under a
  temporary folder named `agent-manager-docs-commit-...`.
- **`unlit`.** `refs/unlit/stale/<branch>/<sha8>-<stamp>` and `unlit-docs-commit-...`: the engine speaks as `unlit`.
- **Differs from.** The `stale_base` cases `a_branch_holding_only_an_older_plans_commits_is_preserved_and_recreated` and
  `a_stale_branch_is_recreated_on_the_fetched_base` (their returned `preserved_ref` and observed refs) and the
  `docs_commit` cases `the_step_runs_no_forbidden_git_verb_unstamped_drafts` and
  `the_backfill_moves_the_ref_once_and_records_it_in_the_reflog` (the `hash-object` path in their recorded calls). The
  `unlit` pins are
  `tests/modules/workflow/application/logic/test_docs_commit.py::test_the_stale_ref_names_the_branch_the_tip_and_the_time`
  and `tests/modules/workflow/adapters/test_temp_scratch.py::test_the_file_is_alone_in_a_folder_named_for_unlit`.
- **Commit.** `4ac17e9`.
- **Milestone 5.** The replay must expect `refs/unlit/stale/` where the recordings say `refs/am/stale/`, also inside the
  `stale_branch_gate` warning that names the ref; the scratch path is masked in the recordings apart from its prefix.

## A verification command has a timeout and its tree dies with it

- **`am`.** `run_command` runs a verification command with `subprocess.run` and waits for it forever; its stdin is the
  engine's, it shares the engine's process group, and its output is decoded with the locale's encoding.
- **`unlit`.** `SubprocessCommandRunner.run` (`unlit/modules/workflow/adapters/subprocess_command_runner.py`) runs it
  through `ChildProcesses.run_captured` in a session of its own, stdin at EOF, output read as UTF-8 with undecodable bytes
  replaced. After `VERIFY_TIMEOUT` (3600 s) the whole group is killed and the command reads as red:
  `CommandResult.timed_out`, exit `-9 (signal SIGKILL)`, its stderr ending `unlit: timed out after 3600s; the command and
  what it started were killed`. A command that exits but leaves a process holding its output open also times out.
- **Differs from.** No recording and no `am` test holds a hung command, a command reading stdin, or a non-UTF-8 locale.
  The `unlit` pins are `tests/modules/workflow/adapters/test_subprocess_command_runner.py::test_a_timeout_kills_what_the_command_started`,
  `...::test_stdin_is_at_eof`, `...::test_the_command_runs_in_a_session_of_its_own` and
  `...::test_the_default_timeout_is_an_hour`.
- **Commit.** `98fec1a`.
- **Milestone 5.** The replay need expect nothing: no recording runs a verification command that hangs or reads stdin.

## An Explore command's program is never resolved against the engine's own working folder

- **`am`.** `_explore_command_runnable` calls `shutil.which(head)`, which resolves a relative name holding a `/` against
  the engine's working folder, so a file there can make an Explore command run (and then fail to launch in the worktree,
  escalating the run).
- **`unlit`.** `SubprocessCommandRunner.resolves` resolves such a name only against the worktree, an absolute one as
  given, and a bare name against the given environment's `PATH`, then the worktree.
- **Differs from.** No recording and no `am` test. The `unlit` pin is
  `tests/modules/workflow/adapters/test_subprocess_command_runner.py::test_resolves`.
- **Commit.** `98fec1a`.
- **Milestone 5.** The replay need expect nothing: no recording resolves an Explore program from the engine's folder.

## `BoardError` carries no `argv` and no `exit_code`

- **`am`.** `BoardError(message, *, argv, exit_code=None, error_type=None)`; `str(error)` is
  `"<message> (argv=[...], exit_code=...)"`, and the rollup's depth guard sets `argv` to `brd show <current>`.
- **`unlit`.** `BoardError(message, *, error_type=None)` (`unlit/modules/workflow/domain/errors.py`); `str(error)` is
  the bare message, and the depth guard carries no argv. An in-process board has no command line and no exit code.
- **Differs from.** The cases `rollup.a_nonexistent_card_raises_board_error`, `rollup.an_empty_card_id_raises_board_error`,
  `rollup.a_failed_rollup_releases_the_board_lock` and `rollup.the_walk_is_capped_at_sixteen_ancestors` of the steps
  seam recording (`tests/recordings/seams/steps.json`). The `unlit` pins are
  `tests/modules/workflow/domain/test_errors.py::test_a_board_error_carries_its_message_and_error_type_and_no_command_line`
  and `tests/modules/workflow/application/services/test_rollup_replay.py::test_each_rollup_case_answers_what_am_recorded`.
- **Commit.** `4be87e2`.
- **Milestone 5.** A recorded `BoardError` message ends without ` (argv=..., exit_code=...)`.

## A project lock is taken by the use case; its timeout is a result

- **`am`.** `board.write_lock(repo_dir)` and `worktree.git_lock(root)` return the unheld `ProcessLock`; `with` takes it
  and raises `LockTimeoutError` (and `LockOrderError`) at entry.
- **`unlit`.** `HoldProjectLock` takes the lock before it answers: `LockHeld(handle)`, whose `with` neither waits nor
  raises on entry and whose exit releases the hold, `LockTimedOut(path, timeout)`, or `LockRefused(kind, message)`; a
  name that is not one path component is refused before any folder or file is made.
- **Differs from.** No recording (the steps seam has no lock step). The `unlit` pins are
  `tests/modules/harness/application/test_hold_project_lock.py::test_hold_project_lock`,
  `tests/modules/harness/application/test_hold_project_lock.py::test_a_name_that_is_not_one_path_component_is_refused_before_the_port_is_asked`,
  `tests/modules/harness/application/test_hold_project_lock.py::test_an_exception_in_the_body_propagates_and_releases_the_hold`,
  `tests/modules/harness/adapters/test_process_project_locks.py::test_a_hold_is_held_until_its_with_block_is_left`
  and `tests/modules/harness/adapters/test_process_project_locks.py::test_a_timeout_reports_the_wait_and_leaves_nothing_held`.
- **Commit.** `49e8e5f`.
- **Milestone 5.** The replay must expect a lock timeout as a result variant of the caller's use case where `am` printed
  the `LockTimeoutError` text; how each caller words it is that caller's card.

## The board's write lock fails as `BoardLockError`

- **`am`.** `board.write_lock(repo_dir)` returned a `ProcessLock`; `with` raised `LockTimeoutError` (`timed out after
  <timeout>s waiting for the lock <path>`) when the wait ran out, and `LockOrderError` when the thread held another
  project's lock.
- **`unlit`.** `BoardModuleBoard.write_lock` raises `BoardLockError(message, kind=...)` on entry, holding nothing:
  `kind` is `LockTimeoutError` with the same text for a timeout, or the class name of the error that refused the lock
  (`LockOrderError` among them) with that error's text. It is not a `BoardError`.
- **Differs from.** No recording (the steps seam has no lock step). The `unlit` pins are
  `tests/modules/workflow/adapters/test_board_module_board.py::test_a_lock_not_had_raises_a_board_lock_error_on_entry_holding_nothing`,
  `tests/modules/workflow/adapters/test_board_module_board.py::test_set_status_sends_nothing_when_the_lock_is_not_had`
  and `tests/modules/workflow/domain/test_errors.py::test_a_board_lock_error_carries_its_message_and_kind_and_is_no_board_error`.
- **Commit.** `7902f7e`.
- **Milestone 5.** A caller that catches the board's lock failure catches `BoardLockError`; the printed text is
  unchanged.

## `show` of an issue or a document is refused

- **`am`.** `brd show <issue-id>` answered the issue, which `board.py` validated as a `Card` (an issue has an id, a
  title and a status), so `board.show` of an issue id answered a card.
- **`unlit`.** `BoardModuleBoard.show` of an issue's or a document's id raises `BoardError("no card with id <id>",
  error_type="CardNotFoundError")`.
- **Differs from.** No recording. The `unlit` pins are
  `tests/modules/workflow/adapters/test_board_module_board.py::test_a_board_failure_becomes_a_board_error` (its rows
  `show of an issue's id` and `show of a document's id`) and
  `tests/acceptance/test_workflow_board.py::test_show_of_an_issue_is_refused`.
- **Commit.** `7902f7e`.
- **Milestone 5.** A run started on an issue's id fails at the card read.

## A launch probes its isolating mode before it starts anything

- **`am`.** Dispatch never probed: it called the recorded mode's launcher, so on a host where `bwrap` or `unshare`
  cannot start, the launch gave either `FileNotFoundError` out of the launcher or a non-zero exit judged a
  `harness_error` and retried.
- **`unlit`.** `Launch` under `bwrap` or `unshare` probes the mode first (at most once per mode in a process, the same
  cache `ResolveIsolation` uses) and answers `IsolationUnavailable(mode, detail)`, with the probe's detail, before
  anything starts.
- **Differs from.** No recording. The `unlit` pins are
  `tests/modules/harness/application/services/test_launch_service.py::test_an_unavailable_isolation_is_raised_before_anything_is_launched`
  and `tests/modules/harness/application/test_launch.py::test_launch` (rows `bwrap-unavailable` and
  `unshare-unavailable`).
- **Commit.** `d871076`.
- **Milestone 5.** A replay on a host without the recorded tool expects `IsolationUnavailable`, not an attempt.

## `next_attempt` counts attempt folders only

- **`am`.** `next_attempt` is `paths.highest_attempt + 1`, which counts anything at `<phase>.N` (a plain file too) and
  creates the run's folder.
- **`unlit`.** `AttemptService.next_attempt` counts only the `<phase>.N` folders that exist in a row in the card's
  folder, and creates nothing, as `LocalRunTree.highest_attempt` already does (section "`highest_attempt` reads like
  `recorded_attempts`").
- **Second user.** The checkpoint floor (`CheckpointService.save`) counts a phase's attempts by the same rule:
  `next_attempt` less one.
- **Differs from.** `am`'s `test_next_attempt_equals_highest_attempt_plus_one_on_disk`, whose setup makes folders only,
  so no `am` test pins the plain-file case. No recording reaches it. The `unlit` pin is
  `tests/modules/workflow/application/services/test_attempt_service.py::test_next_attempt` (row `a plain file is not an
  attempt`).
- **Commit.** `c6eaa7b`.
- **Milestone 5.** The replay need expect nothing.

## A launch carries a handle, not an `on_spawn` hook

- **`am`.** `AgentRunner` inspects its launcher's signature (`_spawn_kwargs`) and, when the launcher declares
  `on_spawn`, passes `bridge.current_spawn_hook()`, or `None` outside a bridge call.
- **`unlit`.** `HarnessLauncher` (`unlit/modules/workflow/adapters/harness_launcher.py`) hands each `Launch` the
  running bridge call's `LaunchHandle` (`ThreadBridge.current_handle()`), so every launch of one call shares it, or a
  new `LaunchHandle` outside a bridge call; the adapter never kills it, and nothing inspects a signature.
- **Differs from.** `am`'s `test_dispatch.py:2350`, `:2366` and `:2378`; the `unlit` pins are
  `tests/modules/workflow/adapters/test_harness_launcher.py::test_every_launch_gets_a_fresh_unkilled_handle` and
  `tests/modules/workflow/adapters/test_harness_launcher.py::test_a_launch_inside_a_bridge_call_carries_the_calls_handle`.
  No recording sees the hook.
- **Commit.** `57db376`, `cbe54df`.
- **Milestone 5.** The replay need expect nothing.

## A launch that cannot start is `LaunchFailed`

- **`am`.** The launcher's own exception (`UnsupportedLauncherError`, `IsolationUnavailableError`, `ValueError`,
  `OSError`) propagates out of `AgentRunner`, and the phase's recorded detail is that class and its text.
- **`unlit`.** `HarnessLauncher` turns each refusal (`CommandRefused`, `LauncherUnsupported`, `IsolationUnavailable`,
  `LaunchRefused`) into `LaunchFailed(kind, message)`, so the phase's detail is `LaunchFailed: <kind>: <message>`.
- **Differs from.** `am`'s `test_dispatch.py:1324` and `:1879`; the `unlit` pins are
  `tests/modules/workflow/adapters/test_harness_launcher.py::test_launch_refuses` and
  `tests/modules/workflow/application/services/test_agent_runner.py::test_run_raises` (row `a launcher raising
  LaunchFailed`).
- **Commit.** `57db376`.
- **Milestone 5.** A recording whose phase failed to launch shows the `LaunchFailed:` prefix in its phase detail.

## A limit wait asks a stop check it is given

- **`am`.** `AgentRunner.stop_requested` defaults to `None`, and then the usage-limit wait reads the `StopSignal` of
  `runtime.state.current_run`.
- **`unlit`.** `AgentRunnerService` is always given a `StopCheck` (`unlit/modules/workflow/application/ports/stop_check.py`)
  and asks it between the slices of a wait; `StopSignal.stop_requested()` answers its `triggered`, so a `StopSignal` is a
  `StopCheck`, and nothing looks up the running subtask. Handing the runner the running subtask's signal is the runtime's
  wiring (card `e12a99f9`).
- **Differs from.** `am`'s `test_dispatch.py:3044`; the `unlit` pin is
  `tests/modules/workflow/application/services/test_agent_runner.py::test_a_stop_interrupts_the_wait` and
  `tests/kernel/test_stop.py::test_stop_requested_after_a_stop`.
- **Commit.** `7f5b1ab`.
- **Milestone 5.** The replay need expect nothing.

## A model is decoded in JSON mode

- **`am`.** `decode` calls `cls.model_validate(data)` on the `mode="json"` dump, so a model with `strict=True` and a
  field JSON carries as a string or a list (a `Path`, a `datetime`, a tuple) cannot be read back: `ValidationError`.
- **`unlit`.** `ContextCodec.decode` (`unlit/modules/workflow/domain/context_codec.py`) validates the data in JSON mode
  (`model_validate_json(json.dumps(data))`), so such a model round-trips; a lax model and every result model of
  `unlit/modules/workflow/domain/results.py` decode as before.
- **Differs from.** `am`'s `runtime/context.py:52-57`; no `am` test covers it. The `unlit` pin is
  `tests/modules/workflow/domain/test_context_codec.py::test_a_strict_model_with_path_datetime_and_tuple_fields_round_trips`.
- **Commit.** `986ccb4`.
- **Milestone 5.** The replay need expect nothing.

## A model tag that names no loaded model is an `EngineError`

- **`am`.** `decode` imports the module a `$model` tag names and lets whatever Python raises escape (`ValueError` for a
  tag without one `:`, `ModuleNotFoundError`, `AttributeError`), and calls `model_validate` on any attribute the tag
  reaches, model or not.
- **`unlit`.** `ContextCodec.model` looks the module up among the modules already loaded and imports nothing (the
  profile refuses a dynamic import); a tag that is not `<module>:<qualname>`, whose module is not loaded, whose qualname
  the module does not hold, or that names anything but a `BaseModel` subclass raises `EngineError` whose `reason` holds
  the tag, and nothing is called on it. Every result model is in `unlit/modules/workflow/domain/results.py`, which the
  declared workflows load.
- **Differs from.** `am`'s `runtime/context.py:52-57`; no `am` test covers it. The `unlit` pin is
  `tests/modules/workflow/domain/test_context_codec.py::test_decode_refuses_a_tag_that_names_no_model`.
- **Commit.** `986ccb4`.
- **Milestone 5.** The replay need expect nothing: no recording holds a broken checkpoint.

## The bridge kills through the call's `LaunchHandle`

- **`am`.** Each `call_agent` keeps its own `_Call` list of `Popen`s, filled through a per-thread `on_spawn` hook
  (`current_spawn_hook()`) that the launcher calls, and kills each with `launcher.kill_tree`; a module global,
  `last_spawned_for_tests()`, exposes the last process any call spawned, for tests.
- **`unlit`.** Each `ThreadBridge.call_agent` (`unlit/modules/workflow/adapters/thread_bridge.py`) makes one
  `LaunchHandle` (`harness` contract) and binds it for its runner; `ThreadBridge.current_handle()` reads it; the
  cancel is `handle.kill()`; the launcher attaches what it starts to the handle. The observable behaviour is the same
  (killed on cancel, killed at once when started after the cancel, another call untouched). No test-only global exists:
  tests record the processes they attach.
- **Differs from.** `am`'s `runtime/bridge.py:28-91`; `am`'s tests `tests/runtime/test_bridge.py:21`, `:46` and `:81`,
  which read `last_spawned_for_tests` and spawn real sleepers. The `unlit` pins are
  `tests/modules/workflow/adapters/test_thread_bridge.py::test_cancelling_a_call_kills_its_process`,
  `tests/modules/workflow/adapters/test_thread_bridge.py::test_cancelling_one_call_leaves_another_calls_process_alone`
  and
  `tests/modules/workflow/adapters/test_thread_bridge.py::test_a_process_attached_after_the_call_was_cancelled_is_killed_at_once`.
- **Commit.** `3227f22`.
- **Milestone 5.** The replay need expect nothing: no recording sees the hook or the handle.

## A step's attempt folder that cannot be made is an `EngineError`

- **`am`.** `_with_log_dir` calls `paths.attempt_dir`, whose `OSError` is caught by `run_one_step`'s catch-all and
  recorded as `"<OSError class>: <text>"` (for example `"FileExistsError: ..."`).
- **`unlit`.** The folder is made by `AttemptService.open_attempt`, the agent runner's own
  (`unlit/modules/workflow/application/services/attempt_service.py`), which raises `EngineError` naming the phase and the
  folder, from the `OSError`; `StepRunnerService.run` records the phase `failed` with `"EngineError: phase '<p>': cannot
  make the attempt folder <path>: <class>: <text>"`. Same outcome (`failed`, the step not called), a more specific
  text, and one numbering rule for both phase kinds.
- **Differs from.** `am`'s `runtime/walk.py:441-446`; no `am` test covers it. The `unlit` pin is
  `tests/modules/workflow/application/services/test_step_runner.py::test_an_attempt_folder_that_cannot_be_made_fails_the_phase`.
- **Commit.** `c2d9a2c`.
- **Milestone 5.** The replay need expect nothing: no recording holds a step whose attempt folder could not be made.


## Checkpoints are saved through `runstore`'s contract

- **`am`.** `runtime/checkpoint.py`'s `save` calls `deps.store.save_checkpoint` on the run's store object.
- **`unlit`.** `CheckpointService` (`unlit/modules/workflow/application/services/checkpoint_service.py`) writes through
  the `CheckpointJournal` port, whose adapter `RunstoreJournal.save_checkpoint` sends `runstore`'s `SaveCheckpoint`;
  a `StoreBusyError` refusal is `JournalBusy`, any other refusal an `EngineError`; a process with no run refuses
  (`NoRunOpenError`, from `ClosedRunJournal`).
- **Differs from.** `am`'s `runtime/checkpoint.py:50-63`. The `unlit` pins are
  `tests/modules/workflow/adapters/test_runstore_journal.py::test_a_checkpoint_is_sent_as_a_save_checkpoint_command`
  and `tests/modules/runstore/application/test_save_checkpoint.py::test_save_checkpoint_result`.
- **Commit.** `d63adc6`, `ea08e98`.
- **Milestone 5.** The rows written are the same.

## `Parked` names the turn in flight when there is one

- **`am`.** `on_pause` reads `queue[0]` only. An agent restored with a turn in flight (`Agent.from_dict` keeps
  `current_turn`) and paused before it runs is parked "before" the queue's next phase, the wrong one, or raises
  `IndexError` when its queue is empty.
- **`unlit`.** `on_pause` (`unlit/modules/workflow/adapters/checkpoint_hooks.py`) names the next turn by the same rule as
  the floor, `NextTurn.of`: the turn in flight, else the queue head. With no turn at all it raises
  `EngineError("paused with no turn to run")` after the save.
- **Differs from.** `am`'s `runtime/checkpoint.py:104-113`; no `am` test covers it. The `unlit` pins are
  `tests/modules/workflow/adapters/test_checkpoint_hooks.py::test_a_restored_turn_in_flight_is_the_one_parked_before`
  and `tests/modules/workflow/adapters/test_checkpoint_hooks.py::test_a_pause_with_no_turn_to_run_is_an_engine_error`.
- **Commit.** `680a5be`.
- **Milestone 5.** The replay need expect nothing: no recording under `tests/recordings/` holds a `"parked"`
  row.

## The checkpoint's wall clock is injected

- **`am`.** `save` reads `walk._utcnow()` for `saved_at`.
- **`unlit`.** `CheckpointService` is given a second `Clock`, `wall_clock`, separate from the run's `clock`, and reads it
  once per save; the run's `clock` is never called. In production it is `unlit.infra.clock.SystemClock`, the same
  stamp.
- **Differs from.** `am`'s `runtime/checkpoint.py:61`. The `unlit` pin is
  `tests/modules/workflow/application/services/test_checkpoint_service.py::test_a_checkpoint_is_stamped_by_the_wall_clock_never_the_run_clock`.
- **Commit.** `8271ae5`.
- **Milestone 5.** The replay need expect nothing.

## The hooks reach the run's writer through `RunDeps.checkpoints`

- **`am`.** The hooks read `deps.store`, `deps.workflow` and `paths` directly.
- **`unlit`.** The hooks hand the agent's state to `deps.checkpoints`, the run's `CheckpointService`; a run with no
  writer (`checkpoints` `None`) saves nothing but still parks. They are static members of `CheckpointHooks`
  (`save`, `before_turn`, `on_pause`), because the profile's `adapters/` holds classes, not bare functions.
- **Differs from.** `am`'s `runtime/checkpoint.py:50-113`. The `unlit` pins are
  `tests/modules/workflow/adapters/test_checkpoint_hooks.py::test_save_without_a_run_does_nothing` and
  `tests/modules/workflow/adapters/test_checkpoint_hooks.py::test_a_pause_with_no_writer_still_parks`.
- **Commit.** `680a5be`.
- **Milestone 5.** The replay need expect nothing.

## Compile reaches the run's runners and renderer through `RunDeps`

- **`am`.** `runtime/compile.py` imports `walk.run_one_step` and `prompt.render_prompt`, hands each step the store, the
  story, the subtask and the clock, reads `turn_allowance` off the agent runner, and calls the runner itself.
- **`unlit`.** The tools call `deps.steps.run(phase, table)` (the run's `StepRunnerService`), `deps.render(phase,
  table)` and `deps.agent_runner.run(...)`, and grow every agent turn by `deps.turn_allowance`. A run with no step
  runner or no prompt renderer is refused with an `EngineError` naming the phase, which `am` could not lack.
- **Differs from.** `am`'s `runtime/compile.py:166-283`. The `unlit` pins are
  `tests/modules/workflow/adapters/test_workflow_compiler.py::test_a_step_phase_with_no_step_runner_raises_an_engine_error`,
  `tests/modules/workflow/adapters/test_workflow_compiler.py::test_an_agent_phase_with_no_renderer_raises_an_engine_error`
  and `tests/modules/workflow/adapters/test_workflow_compiler.py::test_the_turn_allowance_grows_every_agent_turn`.
- **Commit.** `bace800`, `76c4988`.
- **Milestone 5.** The replay need expect nothing: the events written are the step runner's and the agent runner's,
  unchanged.

## The walk is the workflow controller's `WalkSubtask`

- **`am`.** `run_subtask` and `run_subtask_async` take a store and raise `EngineError`, `CheckpointMismatch` and
  `StoreBusyError`; a store with no `run_id` names the agent `run:<card_id>`; a caller running an event loop awaits
  `run_subtask_async`.
- **`unlit`.** `WalkSubtask` names the workflow (`task`, `integrate`, or `repair`, the walk of section "A configured
  checker adds a check and fix loop") and carries a required `RunPlace`, so the agent is always `<run_id>:<card_id>`;
  `WorkflowController.walk_subtask` answers `SubtaskWalked`, `WalkRefused`, `CheckpointMismatched` or `WalkBusy`. There is no async entry:
  `PygentsEngine.walk` runs its own `asyncio.run`, and a caller with a running loop calls it on a worker thread.
- **Differs from.** `am`'s `runtime/engine.py:79-256`. The `unlit` pins are the rows of
  `tests/modules/workflow/application/test_walk_subtask.py::test_walk_subtask`.
- **Commit.** `df93a57`.
- **Milestone 5.** `runs` maps the three refusals back to the envelope errors `am` printed; the replay expects the same
  event lines.

## A resume checks its worktree before the workflow is compiled

- **`am`.** `run_subtask_async` compiles the workflow, then checks the digest and the worktree, calling an injected
  `ensure_worktree` on a worker thread.
- **`unlit`.** `WalkService` checks the digest and the worktree before the engine is asked, through `Files.is_folder`
  and `WorktreeService.ensure`; the engine compiles only what it walks. No observable difference but that a refused or
  declined resume compiles nothing.
- **Differs from.** `am`'s `runtime/engine.py:183-207,258-300`. The `unlit` pins are the resume rows of
  `tests/modules/workflow/application/test_walk_subtask.py::test_walk_subtask`.
- **Commit.** `4cbfd6f`, `df93a57`.
- **Milestone 5.** The replay need expect nothing.

## A busy journal after the agent's run still triggers the stop

- **`am`.** `_run` triggers the stop on a `StoreBusyError` raised inside `agent.run()` only; one raised by the
  `escalated` or `done` checkpoint save, or by the subtask's status row after the run, propagates without triggering
  the stop.
- **`unlit`.** Any `JournalBusy` of the walk, inside the run or after it, triggers the run's stop (when it has one)
  and propagates; nothing more is written for the subtask.
- **Differs from.** `am`'s `runtime/engine.py:339-371`. The `unlit` pins are
  `tests/modules/workflow/adapters/test_pygents_engine.py::test_a_busy_done_checkpoint_triggers_the_stop_and_records_no_status`,
  `tests/modules/workflow/adapters/test_pygents_engine.py::test_a_busy_escalated_checkpoint_triggers_the_stop_and_records_no_escalation`,
  `tests/modules/workflow/adapters/test_pygents_engine.py::test_a_busy_status_record_triggers_the_stop` and
  `tests/modules/workflow/adapters/test_pygents_engine.py::test_a_busy_stopped_status_propagates_and_keeps_the_first_primary`.
- **Commit.** `8e4d09b`.
- **Milestone 5.** The replay expects the stop's `primary` set to the story in a run whose last write of a subtask
  stayed busy; no recording of milestone 0 holds such a run, so no event line differs.

## The walk's summary carries the agent runner's warnings

- **`am`.** `run_subtask` returns only the walk's own warnings (`deps.warnings`); its caller, `cli.drive_subtask`,
  appends the `AgentRunner`'s out-of-band warnings (a gate's warning, a one-shot redispatch, a usage-limit wait, a
  reused or declined recorded attempt) after them.
- **`unlit`.** `WalkService` builds the walk's agent runner, so `WalkService.walk` appends the runner's warnings to the
  engine's summary before returning it; a caller reads every warning off `SubtaskSummary.warnings`, in the same order.
- **Differs from.** `am`'s `runtime/engine.py:382` and `cli.py:859-863`. The `unlit` pins are
  `tests/modules/workflow/application/test_walk_subtask.py::test_the_summary_carries_the_agent_runners_warnings_after_the_walks`
  and the reuse and decline tests of `tests/modules/workflow/application/test_walk_exactly_once.py`.
- **Commit.** `74abc11`.
- **Milestone 5.** `runs` must not append the runner's warnings a second time; the warnings it records are the ones
  `am`'s `SubtaskDrive.warnings` held, in that order.

## The walk seeds `repo_documents` through the reader

- **`am`.** `_repo_docs` reads `CLAUDE.md` and `AGENTS.md` from the filesystem each time a prompt that declares the
  `repo_docs` input is rendered, from the worktree when its folder exists at that moment, else `repo_dir`.
- **`unlit`.** `WalkService` reads them once, through `RepoDocReader`, when it builds the walk's binding, and binds the
  result as `repo_documents`; the prompt only formats it. `ContextCodec` tags and restores `RepoDocuments` and
  `RepoDocument`, so the checkpoint that carries the context serialises. A fresh walk reads `repo_dir` (its worktree is
  made later); a kept resume reads the worktree.
- **Differs from.** `am`'s lazy read; a later phase of a fresh walk no longer sees the worktree's copy of the documents.
  The pins are `test_the_binding_carries_the_repository_documents_the_reader_found` and
  `test_repo_documents_round_trip_through_json`.
- **Milestone 5.** The replay expects the documents as they were when the walk started; a recording whose worktree
  holds documents that differ from the repository's would show the repository's. When a fresh walk finds no documents,
  the brief's `## repo_docs` line names the repository (`--repo-dir`) where the recording names the worktree
  (`one_card_run.json:2076`, `wiring_card_run.json:2199`; `replay_expected.py`, `repo-docs-root`).

## A cancelled step turn kills its command and the abandoned worker writes nothing

- **`am`.** A step turn's timeout is 3600 s for the whole step, the same as one verification command's, so a hung
  command never reaches its own timeout: the turn times out first and the walk escalates with a turn timeout, not the
  red `CommandResult.timed_out`. `call_step` binds no handle, so the abandoned worker thread keeps the command's
  process tree and, when the command ends, writes the phase and journal rows after the subtask was recorded escalated.
  A cancelled agent turn is the same: its runner thread reads the kill as `harness_error` and redispatches.
- **`unlit`.** `STEP_TIMEOUT` is `STEP_COMMANDS` (8) times `VERIFY_TIMEOUT` plus `STEP_MARGIN` (600 s), so a command's
  own timeout fires first. `ThreadBridge.call_step` binds a `LaunchHandle` as `call_agent` does and kills it on cancel;
  `SubprocessCommandRunner.run` attaches the command to it, so the whole tree dies. `ThreadBridge.cancelled()` reads the
  handle, and `AgentRunnerService` and `StepRunnerService` take it as `cancelled`: once it answers `True` they open no
  attempt folder, launch nothing and write nothing, raising `WalkCancelled` (a `BaseException`, so never recorded or
  retried) instead.
- **Differs from.** `am`'s `STEP_TIMEOUT` and `runtime/bridge.py`'s `call_step`. The pins are
  `test_a_step_turn_outlasts_the_commands_it_may_run`, `test_cancelling_a_step_call_kills_its_process_and_marks_the_worker_cancelled`,
  `test_cancelling_the_call_that_runs_a_command_kills_what_the_command_started`,
  `test_a_cancelled_step_writes_nothing_after_the_cancel`
  and `test_a_cancelled_call_stops_the_runner`; the old pins `STEP_TIMEOUT == 3600` and "no handle is bound inside a step"
  changed with it.
- **Milestone 5.** The composition root must give the walk's runners `cancelled=ThreadBridge.cancelled`. The replay
  expects a hung verification command to end red with `timed_out`, not a turn timeout; no recording holds one.

## A phase finished in a relaunch is adopted from the relaunch

- **`am`.** `_floor` returns the carried floor (naming the run the resume was read from) unchanged for the turn it was
  carried for. After run-1 dies mid-`spec`, run-2 (resumed from run-1) saves that floor, finishes `spec` ok and dies before
  its next checkpoint, the next resume reads only run-1, finds no `ok` attempt there and dispatches `spec_author` again,
  silently.
- **`unlit`.** `CheckpointService` is given the recorded runs and keeps the carried floor only while its source run
  still holds an `ok` attempt above that floor (or cannot be read: it then holds none). Otherwise the floor is the
  current run's own, with the highest attempt its folder holds, so a phase this run records `ok` is what the next resume
  adopts. A carried floor that can still adopt is kept, as in `am`.
- **Differs from.** `am`'s `runtime/checkpoint.py` floor choice; no recording holds a relaunch that dies twice. The pin
  is `tests/modules/workflow/application/test_walk_exactly_once.py::test_a_phase_finished_in_the_relaunch_is_adopted_from_it_not_dispatched_again`.
- **Milestone 5.** The composition root must give `CheckpointService` the same `RecordedRuns` as the agent runner. The
  replay expects the floor of a relaunch's first checkpoint to name the relaunch when the earlier run recorded no `ok`
  attempt; no recording holds one.

## A re-added worktree's warning says when nothing is left to run

- **`am`.** The warning ends `; resuming at '<phase>'` and prints `resuming at 'None'` when the saved agent holds no
  turn (`runtime/engine.py:298`).
- **`unlit`.** `worktree_readded` ends `; nothing is left to run` when there is no pending phase; with one, the text is
  unchanged.
- **Differs from.** `am`'s warning text. The pins are the row `a re-added worktree with no turn left says nothing is left to run` of
  `tests/modules/workflow/application/test_walk_subtask.py::test_walk_subtask` and `test_worktree_warnings`.
- **Milestone 5.** The replay expects `nothing is left to run` where `am` printed `resuming at 'None'`; no recording
  holds one.

## A killed command's streams are read for a bounded time

- **`am`.** After a timeout `run_command` kills the group and reads the streams to their end; a descendant that left the
  group (`setsid`) and holds a pipe open blocks that read, and the walk with it, forever.
- **`unlit`.** `ChildProcesses.run_captured` reads the streams of a killed child for at most `DRAIN_TIMEOUT` (2 s);
  when a stream is still open then, both are closed and what was read is returned, with the exit code `None`.
- **Differs from.** `am`'s unbounded read; no recording holds such a descendant. The pin is
  `tests/modules/workflow/adapters/test_subprocess_command_runner.py::test_a_descendant_that_left_the_group_and_holds_the_streams_does_not_block_the_timeout`.
- **Milestone 5.** The replay need expect nothing: no recording holds a command that leaves its group.

## A retired branch keeps the documents it had rewritten

- **`am`.** `retire_stale_branch` checks the worktree is clean apart from the spec and the plan, then runs `reset --hard`
  (`steps/docs_commit.py:373`). When an older plan's commit already tracks those two files and the worktree holds new
  versions, the reset restores the base, which lacks them: both are deleted from disk and the step's `git add -- spec
  plan` fails with `pathspec ... did not match any files`.
- **`unlit`.** `DocsBackfillService.retire_stale_branch` writes each document present in the worktree into git's object
  store (`hash-object -w`) before the reset, and writes it back after (`update-index --add --cacheinfo`, `checkout-index
  -f`), byte for byte; a document `hash-object` finds missing (exit 128) is skipped. A restored document is left staged,
  which the step's own `git add` would do next.
- **Differs from.** `am`'s deletion; no recording holds a retirement over tracked documents. The pins are the rows
  `a document missing from the worktree is not restored`, `a document that cannot be saved stops the retirement before the reset`
  of `tests/modules/workflow/application/services/test_docs_backfill_service.py::test_retire_stale_branch` and the git
  tests `test_a_reset_to_a_base_without_the_documents_deletes_them_and_a_later_add_finds_nothing` and
  `test_documents_saved_before_a_reset_are_written_back_byte_for_byte_after_it` of
  `tests/git/modules/workflow/adapters/test_git_cli.py`.
- **Milestone 5.** The replay of a retirement expects a `hash-object -w -- <path>` for each document before the `reset`,
  and an `update-index` and a `checkout-index` after it for each document that existed; no recording holds one.

## Output that is not UTF-8 is carried as surrogate escapes

- **`am`.** `subprocess.run(..., text=True)` decodes strictly, so a committed file named `b'\xff.md'`, or a commit with an
  `encoding ISO-8859-1` header, makes the git call raise `UnicodeDecodeError` instead of a `GitError`; the docs backfill
  re-encodes the raw commit it read as strict UTF-8 for `hash-object`.
- **`unlit`.** `CommandRuns.run` captures bytes and decodes with `errors="surrogateescape"`, so every byte survives;
  `DocsBackfillService.backfill` encodes the rebuilt commit with the same handler, writing back the bytes git printed. A
  path given to `subprocess` as such a string reaches the program as the original bytes.
- **Differs from.** `am`'s crash. The pins are `test_output_that_is_not_utf8_is_decoded_byte_for_byte_with_surrogate_escapes`
  (`tests/modules/workflow/adapters/test_command_runs.py`), the row `a commit message that is not utf-8 is rewritten byte for byte`
  of `test_backfill`, and the git tests `test_a_name_that_is_not_utf8_comes_back_as_the_bytes_it_was` and
  `test_a_commit_in_another_encoding_comes_back_as_the_bytes_it_was`.
- **Milestone 5.** The replay need expect nothing: no recording holds a command that prints non-UTF-8 bytes.

## A verification command reads `UNLIT_RUN_ID` and `UNLIT_CARD_ID`, from a parent environment copied once

- **`am`.** `steps/verify.py` names the variables `AM_RUN_ID` and `AM_CARD_ID`. `_child_environment` strips both from
  `os.environ` and applies the overlay, and it reads `os.environ` again for every command, so a variable the process
  set after the runner was built reaches the next command.
- **`unlit`.** `domain/child_environment.py` names them `UNLIT_RUN_ID` and `UNLIT_CARD_ID`. A gate script that reads
  `AM_RUN_ID` or `AM_CARD_ID` gets nothing. `ChildEnvironment` strips the two `UNLIT_*` names from the parent it is
  given; a stale `AM_RUN_ID` or `AM_CARD_ID` in that parent is not stripped and reaches the child as any other variable
  does (`am` itself, run under `am`, is the case; the child never reads them for a run, since only `UNLIT_*` names carry
  ids, so they are left as the parent's own). The parent is copied once, when `SubprocessCommandRunner` is built, so a
  variable set in the process afterwards does not reach a command; `unlit` never mutates `os.environ`, and the composition
  root builds the runner after the environment it passes is final.
- **Differs from.** The recordings `verify.run_command_*`, `verify.both_ids_reach_every_planned_command_including_explore_extras`
  and the others that read `AM_RUN_ID`/`AM_CARD_ID` (read through `translate`, `tests/modules/workflow/verify_recording.py`,
  which renames them), and `am`'s per-command read of `os.environ`. The pins are
  `tests/modules/workflow/domain/test_child_environment.py::test_child_environment_leaves_its_inputs_alone` and
  `tests/modules/workflow/adapters/test_subprocess_command_runner.py::test_the_parent_environment_is_never_changed`
  (a variable added to the parent after construction does not reach the second command).
- **Milestone 5.** The replay must expect the `UNLIT_` names where a recording says `AM_`, and a command to see only the
  environment the runner was built with. The composition root passes `os.environ` at the end of its start-up, not
  before.

## The board adapter's message says `unlit tree`

- **`am`.** `board.py` `tree` raises `brd tree <id> returned N where exactly one root was expected`.
- **`unlit`.** `BoardModuleBoard.tree` (`unlit/modules/workflow/adapters/board_module_board.py`) raises `unlit tree <id>
  returned N where exactly one root was expected`; there is no `brd` program, and the command that shows a tree is
  `unlit tree`.
- **Differs from.** `am`'s message text; the `unlit` pins are the rows `tree answered by no root` and `tree answered by two
  roots` of `tests/modules/workflow/adapters/test_board_module_board.py`. No recording holds the message.
- **Milestone 5.** The replay expects `unlit tree` where `am` printed `brd tree`; no recording holds one.

## The plan check looks in the worktree the plan phase writes to

- **`am`.** `plan_check.find_validated_plan` lists `<repo_dir>/.claude/plans` for a card's plan. The `plan` phase writes
  `docs/superpowers/plans/{stem}.md` in the task worktree, so a plan the engine itself wrote is never found there, and
  the step's skip to `docs_commit` fires only for a plan placed by hand.
- **`unlit`.** `PlanCheckService.find_validated_plan` takes the walk's `worktree` (bound by name, as `card` and
  `repo_dir` are) and, when no `plans_dir` is given and `worktree` is not blank, lists
  `<worktree>/docs/superpowers/plans`; `<repo_dir>/.claude/plans` stays the last resort when no worktree is given. A card
  whose worktree already holds a validated plan of its short id therefore skips `spec`, `validate_spec`, `plan` and
  `validate_plan` and goes to `docs_commit`.
- **Differs from.** `am`'s folder and the recording's `.claude/plans` cases, which pass `repo_dir` alone and still answer
  as recorded. The pins are `test_a_plan_the_plan_phase_wrote_in_the_worktree_is_found`,
  `test_the_step_is_bound_by_name_with_the_worktree_the_walk_holds` and `test_a_plans_dir_wins_over_the_worktree` of
  `tests/modules/workflow/application/services/test_plan_check_service.py`. In the walk rig the spec author's and the
  planner's launches now write the spec and the plan, so a walk no longer starts with a validated plan in its
  worktree; `test_a_carried_adoption_does_not_outlive_a_step_head` removes the plan the first walk wrote, as a fresh
  worktree would be.
- **Milestone 5.** `contract_resume` holds such a case: its run L of s3 reuses K's worktree, finds K's validated plan
  there and skips `spec`, `validate_spec`, `plan`, `validate_plan` and `mark_validated`; its done comment names the
  found plan's path, absolute, and no spec, as `am`'s own comment does for a plan `plan_check` found. `am` re-planned.
  The events, heads and comment differ over the whole of run L, which no rewrite of the recording expresses, so the
  replay ran `contract_resume` against `unlit` and its own checks until the replay left with the scenario tier
  (milestone M11, owner decision 12-09), and the replay map leaves its form.
  Three more scenarios hold the same case, each a relaunched or resumed card that finds its own validated plan in its
  reused worktree and skips `spec` to `validate_plan`, where `am` re-planned and its done comment names a spec:
  `milestone_review_fail_relaunch` (b1, `milestone_review_fail_relaunch.json:93`), `milestone_parked_continues` (b1,
  `milestone_parked_continues.json:62`) and `parallel_relaunch_after_escalation` (b2,
  `parallel_relaunch_after_escalation.json:102`). Their launches, sequence numbers and the sha ranks of `git log` shift
  with the skipped phases, so the replay ran each against `unlit` and its own checks
  until the replay left with the scenario tier (milestone M11, owner decision 12-09), and the replay map leaves their
  form.

## `resume`'s refusals name `unlit status`

- **`am`.** `select_resumable`'s two refusals end ``; `agent-manager status <run>` shows the run as it stands`` and
  ``; `agent-manager status <run>` shows all of them``.
- **`unlit`.** They name `` `unlit status <run>` ``: the engine speaks as `unlit` (P3 §5); `as_unlit` renames only the
  word `am`.
- **Differs from.** `contract_resume` (`commands[7]`, the refusal of a run with nothing in flight). The `unlit` pin is
  `tests/modules/runs/application/logic/test_resume_selection.py::test_select_resumable_refuses_a_run_with_nothing_in_flight`.
- **Commit.** `ed109fb`.
- **Milestone 5.** The replay must expect `` `unlit status <run:1>` `` where the recording says `` `agent-manager status
  <run:1>` ``.

## `escalated_payload`'s unnamed primary is a lane's

- **`am`.** `escalated_payload` picks the first escalated outcome whose `story` equals `primary_story`; with
  `primary_story=None` that is an escalation tied to no story (a foreign error) when one is listed, even after a lane's
  escalation.
- **`unlit`.** `None` names no story: the primary is the first escalated outcome in census order.
- **Differs from.** No recording (a foreign error is not recorded). The pin is
  `tests/modules/runs/application/logic/test_escalated_payload.py::test_an_unnamed_primary_is_never_the_escalation_tied_to_no_story`.
- **Commit.** `2f62ae6`.
- **Milestone 5.** The replay expects nothing different: no scenario reaches this case.


## The resumed run's unknown-run refusal names `unlit runs`

- **`am`.** `resumable_milestone_run`'s refusal ends ``(`agent-manager runs` lists the ones that are)``.
- **`unlit`.** It names `` `unlit runs` ``: the engine speaks as `unlit` (P3 §5); `as_unlit` renames only the word `am`.
- **Differs from.** `contract_resume` (the refusal of `no-such-run`). The `unlit` pin is
  `tests/modules/runs/domain/test_errors.py::test_an_unknown_run_names_the_run_the_repository_and_unlit_runs`.
- **Commit.** `adace35`.
- **Milestone 5.** The replay must expect `` `unlit runs` `` where the recording says `` `agent-manager runs` ``.

## A fresh milestone preflight refuses a missing milestone, base or prefix before anything runs

- **`am`.** `preflight_milestone(None, ...)` on a fresh run looks for a milestone named `"None"`; a fresh run with
  `base_branch` or `branch_prefix` `None` plans, refreshes git (fetch and prune), then fails building the `Run` record
  (a pydantic `ValidationError`), so a fetch runs for a run that could never start.
- **`unlit`.** A fresh preflight with any of the three `None` raises `ValueError` naming each missing one before
  anything is read or run.
- **Differs from.** No recording: the command line always passes all three on a fresh run. The pin is
  `tests/modules/runs/application/services/test_milestone_preflight_service.py::test_a_fresh_run_missing_an_input_or_with_a_relative_root_is_refused_before_anything`.
- **Commit.** `3a82cb2`.
- **Milestone 5.** The replay expects nothing different.

## A refused board lock is a counted outbox failure

- **`am`.** `comments.flush` counts a `board.BoardError` or a `locks.LockTimeoutError` as a failed post of the row and
  goes on; any other failure to take the board's write lock propagates out of the flush and can end the run.
- **`unlit`.** `CommentOutboxService.flush` counts every `BoardLockError`, a timeout (`kind` `LockTimeoutError`) or a
  refusal (`kind` the refusing error's class name), as one failed post with one warning, then tries the next row: the
  board contract (`docs/project/board-contract.md` §5) gives both as the one lock failure, and a board failure never
  escalates or changes a run.
- **Differs from.** No recording is known to reach a refused board lock. The pin is
  `tests/modules/runs/application/services/test_comment_outbox_service.py::test_flush`, row `a refused board lock is a
  counted board failure`.
- **Commit.** `52de42d`.
- **Milestone 5.** The replay expects nothing new, unless a recording shows a refused board lock ending a run.

## An escalated drive with no phase still posts its escalation comment

- **`am`.** `lane` passes a drive's `failed_phase` to `compose_escalated` as it is: a walk that escalated with no
  phase renders `phase: None` in the comment and `--phase None` in its logs command, though the parameter is a `str`.
- **`unlit`.** `LaneService` passes `failed_phase or ""`, as `card_outcome_comment` does: the comment's line reads
  `phase:` with no value and the logs command `--phase` with none; the lane's outcome keeps `failed_phase` `None`.
- **Differs from.** No recording is known to reach an escalated drive with no phase, and the real walk names a phase for
  every escalation (`?` before any), so no test drives `LaneService` there. The pin of the rule is
  `tests/modules/runs/application/logic/test_card_outcome_comment.py::test_the_outcome_comment_is_chosen_by_the_walk_s_status_first`,
  row `escalated-with-no-phase`.
- **Commit.** `8d6391d`.
- **Milestone 5.** The replay must expect `phase:` with no value in that comment.

## A refused detach raises `DetachRefusedError`

- **`am`.** A run log that cannot be created, or a fork that fails, propagates its `OSError` (`PermissionError`,
  `BlockingIOError`, ...) out of `detach_card`, `_detach_recorded` and `detach_board`, after releasing the claims and
  the lease where one is held.
- **`unlit`.** `harness` answers `DetachRefused`, and `runs` raises `DetachRefusedError(kind, message)`, its text
  `<kind>: <message>`, after the same releases; the `Run` use case lets it propagate.
- **Differs from.** `test_cli` `t:15741` and `t:15761` assert `isinstance(result.exception, OSError)`. The pins are
  `tests/modules/runs/application/services/test_detach_run_service.py::test_a_run_log_that_cannot_be_opened_releases_through_the_recorded_stage`
  and
  `tests/modules/runs/application/services/test_hand_off_service.py::test_a_refused_detach_releases_the_handed_off_lease_and_raises`.
- **Commit.** `9829045`.
- **Milestone 5.** No recording holds a failed fork; the replay expects nothing.

## A run's git or walk failure is an envelope

- **`am`.** A `GitError` (and a `VerifyError` or `MergeInProgressError`) escaping a run was not in `HANDLED`: the
  command crashed with a traceback and no envelope (`test_cli` `t:4130`). A refused walk was an `EngineError` envelope.
- **`unlit`.** `WorkflowStepFailed` is the envelope `{"type": "WorkflowStepError", ...}` and `WalkFailed` is
  `SubtaskWalkError`, both exit 3, foreground and in a detached child's report alike. A journal write that gives up
  mid-walk is the store's `StoreBusyError`, as in `am` (`store_busy_exit_3.json:205-212`).
- **Differs from.** The pins are `tests/cli/commands/test_run.py::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning`
  rows `workflow-step-failed` and `walk-failed`, and
  `tests/modules/runs/application/logic/test_report_text.py::test_an_error_report_names_the_errors_own_class_and_its_text`
  rows `a-step-failure-keeps-its-class` and `a-walk-failure-keeps-its-class`.
- **Commit.** `6d69374`.
- **Milestone 5.** No recording holds either type; the replay expects nothing.

## The run tree lies in `unlit`'s data folder

- **`am`.** Keeps a run's files (the journal, each attempt's `prompt.txt`, `result.json`, `stdout.log`, the stand-in's
  `fake-claude.log`) under `$XDG_DATA_HOME/agent-manager/runs/<run>`.
- **`unlit`.** Under `$XDG_DATA_HOME/unlit/runs/<run>` (`StoreLayout.runs_path`, data folder from
  `unlit/bootstrap/settings.py`), decided by the phase design (P3 §5, §6 `runstore`: the store is `unlit`'s own).
- **Differs from.** Every recording that names a run file: `one_card_run` (`one_card_run.json:1020`, 139 lines),
  `wiring_card_run` (`wiring_card_run.json:317`, 146 lines), and the other recordings that read logs or the stand-in's
  log.
- **Commit.** `300f085` (milestone 2, which made `StoreLayout`).
- **Milestone 5.** The replay expects `<tmp>/sandbox/data/unlit/` where a recording says
  `<tmp>/sandbox/data/agent-manager/` (`replay_expected.py`, `run-tree`); the replay's sandbox links
  `data/agent-manager` to `data/unlit` so the scenarios' own `run_dir` finds the tree.

## A result schema's descriptions state the contract

- **`am`.** A result model's docstring is the `description` of the JSON schema embedded in every agent brief, and those
  docstrings carry `am`'s implementation notes: `reducers.review_gate ... (lines 187-188)`, `walk._document_paths`,
  `addendum R1`, `D6`. An agent is shown notes about the engine's code that mean nothing to it.
- **`unlit`.** The models of `unlit/modules/workflow/domain/results.py` state the contract only (this repository's
  docstring rule), so the embedded schemas carry those texts.
- **Differs from.** Every brief of every recording with a phase result: `one_card_run.json:2005` (8 lines),
  `wiring_card_run.json:2128` (8 lines). P3 §5 l. 118-119 ("No other word changes") speaks of the role files; the
  embedded schema is text shown to agents too, so this is flagged for the maintainer (card `77cfa7d5`'s spec, section
  10, call 3).
- **Commit.** `48ae9e1` (milestone 1, which made the result models).
- **Milestone 5.** The replay expects each `unlit` description where the recording holds `am`'s
  (`replay_expected.py`, `SCHEMA_DESCRIPTIONS`).

## Every refusal names the `unlit` command

- **`am`.** The read and control commands' refusals name the distribution, where every other refusal names `am`:
  ``(`agent-manager runs` lists the ones that are)``, ``(`agent-manager runs --all-projects` lists the ones that
  are)``, ``(`agent-manager status <run>` lists the cards that are)`` and ``; `agent-manager status <run>` shows the run
  as it stands``.
- **`unlit`.** Each names `` `unlit `` (`` `unlit runs` ``, `` `unlit status <run>` ``): the engine speaks as `unlit`
  (P3 §5), and `as_unlit` renames only the word `am`. This generalises
  [`resume`'s refusals name `unlit status`](#resumes-refusals-name-unlit-status) and
  [The resumed run's unknown-run refusal names `unlit runs`](#the-resumed-runs-unknown-run-refusal-names-unlit-runs).
- **Differs from.** `contract_status.json:283` (11 refusals), `contract_logs.json:228,307`, `contract_watch.json:240`
  (10), `contract_events` (4), `contract_runs` (2), `contract_resume.json:515`, `contract_run.json:1819`,
  `contract_pause`, `contract_cancel` and `contract_reset` (1 each). The `unlit` pin is
  `tests/modules/runs/domain/test_errors.py::test_an_unknown_run_names_the_run_the_repository_and_unlit_runs`.
- **Commit.** `300f085` (milestone 2, the read commands), `adace35` and `ed109fb` (milestone 5, `resume`).
- **Milestone 5.** The replay expects `` `unlit `` where a recording says `` `agent-manager `` (`replay_expected.py`,
  `refusals-name-unlit`); a check written for `am` reads the `unlit` text back through `replay_seams.READ_RENAMES`.

## The board's no-project refusal names `unlit init`

- **`am`.** A board command run outside a registered project fails with `brd`'s text, ``no registered project at or
  above <dir>; run `brd init` there``, carried in a `BoardError`.
- **`unlit`.** The board is `unlit`'s own: the refusal ends ``run `unlit init` there``
  (`unlit/modules/workflow/adapters/board_module_board.py`, as `unlit/cli/commands/board.py` and `projects.py` say it).
- **Differs from.** `contract_run.json:1595` (the `git-only` row). The `unlit` pin is
  `tests/modules/workflow/adapters/test_board_module_board.py::test_a_board_failure_becomes_a_board_error`, row `tree
  outside a project`.
- **Commit.** `480520c`.
- **Milestone 5.** The replay expects ``run `unlit init` there`` where the recording says ``run `brd init` there``
  (`replay_expected.py`, `board-init-names-unlit`); the recordings' commit subjects `brd init` are left.

## The run database is `runs.db`

- **`am`.** Keeps its store at `$XDG_DATA_HOME/agent-manager/am.db`.
- **`unlit`.** Keeps it at `$XDG_DATA_HOME/unlit/runs.db` (`StoreLayout.database_path`,
  `unlit/modules/runstore/domain/store_layout.py`), beside the board's `unlit.db` (P3 §6 l. 144).
- **Differs from.** `contract_backup.json:190` (the `no_database` refusal names the store; after `as_unlit`, which
  renames the word `am` in `am.db`, and `run-tree`, the expected form reads `<tmp>/sandbox/data/unlit/unlit.db`).
- **Commit.** `300f085` (milestone 2, which made `StoreLayout`).
- **Milestone 5.** The replay expects `<tmp>/sandbox/data/unlit/runs.db` (`replay_expected.py`, `store-file`). Three
  frozen attributes name `am.db` and are replaced while a replay runs (`replay_seams.SEAMS`):
  `contract_reads.STORE_ENTRY` for `contract_status` (the store's creation), `store_contention.STORE_NAME` for
  `contract_status` and `store_busy_exit_3` (the write lock another process holds), and
  `feed_contract.Feed.replace_database` for `feed_replaced_larger` and
  `feed_replaced_smaller` (which remove the store and its `-wal` and `-shm` files).

## The default backup is named for `unlit`

- **`am`.** `am backup` with no `--out` writes `$XDG_DATA_HOME/agent-manager/backups/am-<UTC stamp>.db`.
- **`unlit`.** `unlit backup` writes `$XDG_DATA_HOME/unlit/backups/unlit-<UTC stamp>.db` (`StoreLayout.backup_path`).
- **Differs from.** `contract_backup.json:292`.
- **Commit.** `300f085`.
- **Milestone 5.** The replay masks `unlit-<UTC stamp>.db` to `unlit-<stamp>.db` (`replay_subject.mask_unlit_backups`,
  the `as_unlit` image of `masking.BACKUP_STAMP`) and expects `<tmp>/sandbox/data/unlit/backups/unlit-<stamp>.db`
  (`replay_expected.py`, `backup-name`). `contract_reads.stamp_near` reads the path with `/backups/unlit-` as
  `/backups/am-`, and `contract_reads.DATA_FOLDER` is `unlit` while `contract_backup` runs, so the recorded backups
  folder is `unlit`'s (`replay_seams.SEAMS`).
  The backup's `size_bytes` is not expected: the store records absolute paths, so the size of `runs.db` follows the
  length of the replay's temporary folder (`253952`, `262144` and `270336` bytes in three folders), where the recording
  holds `am.db`'s `258048` unmasked. `contract_backup` is therefore not compared with its recording; its own checks
  ran against `unlit` (`replay_subject.CHECKED_ONLY`) until the replay left with the scenario tier (milestone M11,
  owner decision 12-09).

## The follower's hello carries `unlit`'s version under the key `am`

- **`am`.** `watch --follow`'s first line is `{"event": "watch", "schema": 2, "am": "<am's version>", ...}`.
- **`unlit`.** The key stays `am`, part of the frozen stream shape (line 41 of
  `git show c5930d8b~1:tests/scenario/feed_contract.py`); its value is `unlit`'s installed version, which `bootstrap/`
  hands to `WatchService`.
- **Differs from.** `feed_cursor_above_head.json:3578`, `feed_replaced_larger.json:3230`, `feed_snapshot_race.json:2379`,
  and the hellos of `feed_cursor_at_head`, `feed_from_now`, `feed_replaced_smaller`, `feed_since_seq_resume` (two),
  `detached_board_pause_resume` and `detached_milestone_pause_resume`, which hold `am`'s `0.2.0` unmasked. The `unlit`
  pin is `tests/modules/runstore/application/logic/test_watch.py::test_watch_hello_is_schema_2`.
- **Commit.** `24d38c1` (milestone 2, `watch`).
- **Milestone 5.** `as_unlit` renames every key, so the expected hello holds `unlit`; the replay expects the key `am`
  again with `importlib.metadata.version("unlit")` (`replay_expected.py`, `hello-version`).

## Help and usage text is `unlit`'s own

- **`am`.** Its help is `am`'s program, rendered by Typer 0.27.2.
- **`unlit`.** Its help is `unlit`'s, rendered by Typer 0.29: the root help is the whole program, board and engine
  (`A dark software factory.`; `contract_am.json:141`); a type column shows `<bool>` on a flag
  (`contract_pause.json:246`); options backed by the profile say "Omitted: the profile's ..." and show no
  `[default: ...]` (`contract_run.json:199`, `run --help`); `brd board` reads `unlit board`; an optional argument's row in the Arguments panel shows its
  bare name, `RUN_ID`, as `am`'s `events` already showed `RUN` (`contract_status.json:272`); a repeatable option shows
  `<list[str]>` where `am` showed `<str>` (`resume --help`'s `--verify`); `backup`'s help names `runs.db` and
  `unlit-<UTC stamp>.db`; the root help also lists `check` (`Check that the board has the shape a run accepts, and
  plan nothing.`), a command `am` does not have; and Rich re-wraps and re-pads lines the longer
  name lengthens (`contract_logs.json:216`, `logs --help`). In a usage error, Rich pads the box to the terminal's 100
  characters, where the rename (`AM_VERIFY_JSON` to `UNLIT_VERIFY_JSON`) lengthened the recorded line past it
  (`contract_run`'s `--verify-from-env` refusals).
- **Differs from.** Every `--help` command of `contract_am`, `contract_run`, `contract_status`, `contract_runs`,
  `contract_events`, `contract_logs`, `contract_watch`, `contract_pause`, `contract_cancel`,
  `contract_reset`, `contract_backup` and `contract_resume`, and the usage errors above. The replay pinned every one of
  these help texts whole, and a scenario test pinned the help of `contract_backup` and `contract_resume`, whose form the
  replay did not compare (replay map Findings 1 and 2). Since the replay left with the scenario tier (milestone M11,
  owner decision 12-09), nothing pins these help texts whole; only fragments are checked, among them the root help's
  `check` row (`tests/acceptance/test_composition.py::test_the_root_help_lists_check`), `backup`'s help
  (`tests/acceptance/test_backup.py::test_backup_help_speaks_as_unlit`) and `resume`'s options
  (`tests/cli/commands/test_resume.py`).
- **Commit.** `8c48462` (phase 01, the root help); each command's help since; milestone M05.2 for the root help's
  `check` row.
- **Milestone 5.** Until milestone M11, the replay expected the pinned help of `tests/scenario/replay_help.py` for
  each help command (`help-text`; a change to any help failed the replay until the pin and this section were updated),
  and a usage error's box line trimmed of the spaces past 100 characters (`usage-width`). Each scenario's own check ran
  over every help entry: exit 0, no envelope, `Usage: am` after the read renaming, and every fragment `am`'s check
  requires.

## A released run's context writes into no other run

- **`am`.** A run's writes go through the `Store` object the code was handed, so work that outlives its run writes into
  that run's closed store and fails.
- **`unlit`.** `DbRunHolds` picks the store by the calling context. A context that took or adopted holds of which none is
  still open is refused with `NoRunOpenError`, whatever other runs this process still holds, so a thread left over from
  one milestone of a board run writes nothing into a sibling's run. Only a context that never held a run writes into the
  newest hold open.
- **Differs from.** No recording: no scenario releases a run while its threads still work. The `unlit` pins are
  `tests/modules/runstore/adapters/test_db_run_holds.py::test_an_abandoned_worker_of_a_released_run_writes_nothing_into_a_sibling_run`
  and `::test_a_context_whose_hold_was_released_writes_into_no_other_hold`.

## An interrupted run kills its agents and keeps its lease until its threads return

- **`am`.** A milestone's lanes are tasks of one event loop: a Ctrl-C, a crashed control watcher or a lane's
  `BaseException` cancels them where they stand, and the lease is released after that.
- **`unlit`.** A lane is a worker thread, which cannot be cancelled. A run torn down that way calls `StopSignal.abort()`:
  each walk's task is cancelled on its own loop, so the running turn's `LaunchHandle` kills the harness process group
  and the verification command's tree, as a cancelled step turn does. `SuperviseService`, `DbRunHolds.controlled` (a
  card run and a task resume) and the Integrate wait then wait for their threads, and the lease and claims are released
  only after the last one returned; a further Ctrl-C does not shorten that wait. A `kill -9` leaves a lease whose pid is
  dead, which a resume takes over.
- **Not killed.** A git command and a verification command that runs outside a walk (a merged base's, Integrate's final
  suite) run to their end, the latter for at most its timeout once it holds its gate slot (the abort ends its wait for
  the slot, nothing run), and the run holds its lease until then.
- **Differs from.** No recording: no scenario interrupts a run. The `unlit` pins are
  `tests/modules/runs/application/services/test_supervise_service.py::test_a_cancelled_supervise_stops_its_lanes_agents_and_ends_only_after_their_threads`,
  `::test_a_base_exception_in_one_lane_stops_the_others_agents_and_waits_for_its_thread`,
  `tests/modules/runstore/adapters/test_db_run_holds.py::test_a_controlled_work_that_is_abandoned_is_aborted_and_waited_for`,
  `tests/modules/runs/application/services/test_milestone_engine_service.py::test_a_cancel_during_integrate_aborts_its_resolver_before_the_hold_is_released`
  and `tests/modules/workflow/adapters/test_pygents_engine.py::test_an_abort_kills_the_running_turns_process_and_writes_nothing_more`.

## A subtask recorded done is never rewritten escalated

- **`am`.** `lane` keeps the subtask in hand after it records it `done`, so a failure of the done comment's outbox (a
  busy store) or of a later story write records that finished subtask `escalated`. Its card is already done on the board,
  so no resume reopens it.
- **`unlit`.** `LaneService.run` lets go of the subtask once it is recorded `done`: such a failure escalates the story
  and the lane, naming no subtask, and the subtask stays `done`.
- **Differs from.** No recording: no scenario fails a write after a subtask finished. The `unlit` pins are
  `tests/modules/runs/application/services/test_lane_service.py::test_a_failure_after_a_subtask_is_recorded_done_leaves_it_done`
  and `::test_a_story_row_failing_after_the_last_subtask_leaves_every_subtask_done`.

## A resume reads the run again under its lease

- **`am`.** A resume refuses a canceled run on a read made before it takes the lease, then writes that stale copy back
  `started`: an `am reset` that lands between the two reports `canceled` and the resume drives the run anyway.
- **`unlit`.** Under the hold `TaskResumeService.resume` and `MilestoneEngineService.recorded` read the run again and
  refuse one that was canceled or finished meanwhile (`NotResumableError`), with nothing written.
- **Differs from.** No recording: no scenario resets a run while it is being resumed. The `unlit` pins are
  `tests/modules/runs/application/services/test_task_resume_service.py::test_a_run_that_ended_before_the_hold_was_taken_is_refused_with_nothing_written`
  and
  `tests/modules/runs/application/services/test_milestone_engine_service.py::test_a_resumed_run_that_ended_before_the_hold_was_taken_is_refused_with_nothing_written`.

## A stopped lane of a board run does not wait for a shared slot

- **`am`.** A lane queued on the board's shared semaphore looks at its stop only once it holds a slot, which another
  milestone's lanes may keep for hours: until then a paused or canceled milestone records nothing and keeps its lease.
- **`unlit`.** On slots handed to `SuperviseService.supervise`, a stop that fires (a pause, a cancel or an escalation)
  ends the wait: the lane records `stopped` without a slot. A run with slots of its own waits as before.
- **Differs from.** No recording: no board scenario stops a milestone while its lane is queued. The `unlit` pin is
  `tests/modules/runs/application/services/test_supervise_service.py::test_a_lane_queued_on_a_slot_another_run_holds_ends_stopped_without_it`.

## A milestone's board and git calls run off the event loop

- **`am`.** A milestone's preflight, its start flush, its stale-story re-roll and its closing comments run synchronously
  on the loop a board run's milestones share, so no sibling's control watcher runs while one of them waits on the board
  or on a fetch.
- **`unlit`.** `MilestoneRunService.run_async` runs the preflight, and `MilestoneEngineService.run` the flush, the
  re-roll and the comments, on worker threads. Start-ups still take turns, in dispatch order; a cancellation waits for a
  call made under the hold before the hold is released.
- **Differs from.** No recording: the replays see the same calls in the same order. The `unlit` pins are
  `tests/modules/runs/application/services/test_milestone_run_service.py::test_the_loop_keeps_turning_while_a_milestones_board_or_git_call_blocks`,
  `::test_a_cancel_during_a_call_under_the_hold_waits_for_it_before_the_hold_is_released` and
  `tests/modules/runs/application/services/test_board_run_service.py::test_milestones_start_up_one_at_a_time_in_the_order_they_are_dispatched`.

## `git fetch origin` has a timeout

- **`am`.** The refresh waits for `git fetch origin` with no limit, so a hung remote stalls the run for good, holding
  the repository's git lock.
- **`unlit`.** The fetch gets `FETCH_TIMEOUT` (600 s); a git that does not finish is killed and the refresh fails with
  `git did not finish within 600s`, as any other fetch failure does. What git itself started (an `ssh`) is not killed
  with it, so that the fetch can still prompt on the terminal.
- **Differs from.** No recording: no scenario has a remote that hangs. The `unlit` pins are
  `tests/modules/workflow/application/test_refresh_repository.py::test_only_the_fetch_is_given_a_time_limit` and
  `tests/modules/workflow/adapters/test_git_cli.py::test_the_timeout_reaches_the_run_and_a_git_that_does_not_finish_is_a_git_error`.


## Every ready lane starts, however many roots the graph has

- **`am`.** `grafo.TreeExecutor` begins with one worker per root and adds some only when its queue outgrows them: with two
  roots, two stories a finished one unblocks can leave one of them idle while the others run.
- **`unlit`.** `GrafoGraphRunner` gives the executor every node as a root, each holding itself back until its blockers
  returned, so a ready story or milestone starts at once.
- **Differs from.** No recording: no scenario has that shape. The `unlit` pin is
  `tests/modules/runs/adapters/test_grafo_graph_runner.py::test_every_ready_node_starts_at_once_however_many_roots_the_graph_has`.

## `--repo-dir` is located before the isolation is probed

- **`am`.** `run` probes the isolation mode first and locates `--repo-dir` second, inside `resolve_base_branch`
  (`cli.py:2223-2227`), so a bad `--repo-dir` with a named mode this host cannot start is refused as
  `IsolationUnavailableError`.
- **`unlit`.** `RunFlagsService.settle` locates the repository and reads its profile first, since the profile decides the
  mode to probe, so the same two faults are refused as `RepoDirError` and nothing is probed. A dry run probes nothing in
  either.
- **Differs from.** No recording: no scenario holds both faults at once. The pin is
  `tests/modules/runs/application/services/test_run_flags_service.py::test_a_refused_locate_reads_no_profile_probes_nothing_and_runs_no_git`.
- **Commit.** `a9dc3a5`.
- **Milestone 5.** The replay expects nothing different.

## A board preflight derives every prefix and looks up every branch before it judges any

- **`am`.** `board_prefixes` checks each card's prefix as it derives it, and `milestone_bases` looks a blocker's branch up
  while it judges one milestone, so the first milestone's refusal (a blank or shared prefix, `MilestoneBlockersError`)
  ends the preflight before a later card is derived or a later branch looked up.
- **`unlit`.** `BoardPreflightService` derives every prefix before it checks any, and looks up every needed branch before
  it judges any milestone's blockers, so a later derivation that raises wins over an earlier card's blank or shared
  prefix, and a later lookup's `WorkflowStepError` wins over an earlier milestone's `MilestoneBlockersError`.
- **Differs from.** No recording: no scenario fails a derivation or a lookup. The pins are
  `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_later_milestones_failing_lookup_wins_over_an_earlier_milestones_two_blockers`
  and `::test_a_later_cards_failing_derivation_wins_over_an_earlier_cards_blank_prefix`.
- **Commit.** `68e960a`.
- **Milestone 5.** The replay expects nothing different.

## A misshapen milestone is refused before anything starts

- **`am`.** A run drives a story's live subtasks in `order_siblings` order and stacks them in that order
  (`stack_bases`), so two subtasks with no edge between them run one on the other in creation order; an open story with
  no subtask is in no level and is reported as already done; an open card below a subtask is in no plan, while
  `milestone_is_open` counts it, so a board run calls that milestone open for ever.
- **`unlit`.** A milestone, story or board run, fresh or resumed, and the milestone, story and board dry runs refuse
  such a board with `CardShapeError` before any claim check, clock read, git refresh, write or launch (a board run or
  board preview whose board holds a finished milestone that is not landed first reads the live milestone runs, the
  clock read once, as the section "A milestone whose own run is live is open for the board" says), the text `card
  shape: milestone "<title>" (<id>) has <n> problem(s) — <problem>; <problem> — a run drives the subtasks of a story,
  in the one order their blocked_by edges give; fix the board and run again`. A milestone run, fresh or resumed, and a
  milestone preview judge every story of their milestone, a cycle among the stories or among one story's subtasks
  refused first; a story run, fresh or resumed, and a story preview judge their own story only, a misshapen sibling
  being no refusal; a board run and a board preview judge every open milestone in level order, the first misshapen one
  the refusal, a finished milestone never judged. Through the controller the refusal is `RunRefused` or
  `ResumeRefused` with the type `CardShapeError`, exit 3, and the data folder is left as it was.
- **Differs from.** The recording `contract_run` (`tests/recordings/contract_run.json`): its row
  `dry-run-creates-nothing` previews the contract milestone, whose one story holds four subtasks with no edge between
  them; it was recorded with the plan and exit 0, and `unlit` answers it with the refusal and exit 3, still creating
  nothing. No recorded milestone, story or board run has such a board. The pins are
  `tests/modules/runs/application/services/test_milestone_preflight_service.py::test_a_misshapen_milestone_is_refused_leaving_nothing_behind`
  and `::test_a_resumed_story_run_is_refused_for_its_own_story_alone`,
  `tests/modules/runs/application/services/test_story_census_service.py::test_a_misshapen_story_is_refused_before_any_git`,
  `tests/modules/runs/application/services/test_story_preflight_service.py::test_a_misshapen_story_is_refused_leaving_nothing_behind`,
  `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_misshapen_open_milestone_is_refused_before_the_claim_check`,
  `tests/modules/runs/application/services/test_dry_run_service.py::test_a_story_preview_refuses_a_misshapen_story_before_any_lookup`,
  `::test_a_milestone_preview_refuses_a_misshapen_milestone_reading_and_writing_nothing`,
  `::test_a_milestone_preview_names_every_misshapen_story_in_one_refusal` and `::test_a_cycle_wins_over_a_misshapen_story`,
  `tests/acceptance/test_engine_commands.py::test_a_milestone_dry_run_refuses_unchained_subtasks_and_creates_nothing`,
  `::test_a_milestone_dry_run_stacks_chained_subtasks_one_on_the_next`, and the rows
  `a misshapen story`, `a misshapen milestone`, `a misshapen board milestone` of
  `tests/modules/runs/application/test_run.py::test_run` and
  `tests/modules/runs/application/test_resume.py::test_a_misshapen_resume_records_nothing_and_launches_nothing`.
- **Commit.** `1b5a32a`, `aaefbdf`, `52f07f4`, `cfefa62`, `3e4b9f6`.
- **Milestone 5.** The replay expects `contract_run`'s `dry-run-creates-nothing` refused with `CardShapeError` at exit 3
  (the expectation `card-shape-refusal`), and the scenario's own check expects that refusal through the seam on
  `contract_run.RUN_EXPECTS`, still checking the command created nothing.

## A reader of a settled run database takes SQLite's locks

- **`am`.** A reader that finds no `-wal` or `-shm` beside the database opens it `immutable=1` (`store/db.py`,
  `_read_only_uri`): no lock is taken, so a writer that starts right after the check is not seen, and its checkpoint can
  rewrite pages under the reader.
- **`unlit`.** `open_read_only` opens such a file `mode=rw` with `PRAGMA query_only=ON` when the file and its folder can
  be written: every write is refused, each later commit is seen, and the two files are removed again on close. Where
  they cannot be written it reads `immutable=1` as before, so a reader still needs no write access.
- **Differs from.** No recording: no scenario starts a writer between the check and the open. The pin is
  `tests/modules/runstore/adapters/test_runs_database.py::test_a_reader_opened_before_a_writers_first_write_sees_it`.

## Only a refused value is a refusal

- **`am`.** The command line turns every `ValueError`, whatever raised it, into an `ok: false` envelope.
- **`unlit`.** `RunstoreController` catches `RefusedValueError`: a refused argument or a stored record that does not read
  back, under the class name and text of the error first raised, so every such envelope is as before. A `ValueError`
  raised anywhere else in the module propagates.
- **Differs from.** No recording: no scenario raises one outside a read. The pin is
  `tests/modules/runstore/application/test_record_phase.py::test_a_value_error_from_the_journal_propagates`, and
  `tests/modules/runstore/adapters/test_runs_database.py::test_reading_turns_a_value_error_into_a_refusal_that_keeps_its_name`
  for the refusal side.

## A run that cannot be resumed is told its own relaunch

- **`am`.** A canceled run is refused with `am run --milestone` whatever its workflow, and a story run (a `milestone` run
  that names a story) is told the same when it is finished or its workflow changed, in its cancel comment and in its
  run-end comment's next command.
- **`unlit`.** Each names the command that starts this run's work again: `unlit run --card` for a `task` run,
  `unlit run --story` for a story run (the comments with the story's id), `unlit run --milestone` for any other.
- **Differs from.** `contract_cancel`, `contract_reset` and `contract_resume`, whose refused `task` runs the replay
  expects with `unlit run --card` (the `task-relaunch` expectation). No recording cancels a story run. The pins are
  `tests/modules/runs/application/logic/test_relaunch_command.py::test_relaunch_command` and
  `tests/modules/runs/application/services/test_milestone_engine_service.py::test_a_story_run_ends`.

## A resumed card run leaves its outcome comment

- **`am`.** A resumed `task` run posts the run's leftover comments before the walk and nothing after it, so a card that
  finished, escalated or was canceled on a resume says nothing of it.
- **`unlit`.** `TaskResumeService.resume` queues and posts the comment a fresh card run does, a done one naming the phase
  it resumed at; the board's refusals are warnings after the drive's.
- **Differs from.** `contract_cancel` and `milestone_card_killed_in_plan`, which resume a `task` run: the replay expects
  the comment on their card (the `resumed-card-comment` expectation). The pin is
  `tests/modules/runs/application/services/test_task_resume_service.py::test_the_outcome_comment_is_posted_after_the_walk`.

## A resolver that cannot be continued is refused in unlit's words

- **`am`.** A resume of a merged base's resolver with none to continue it says that continuing it "needs a store, a story
  id and a runner factory".
- **`unlit`.** It says "no resolver is available"; `unlit` has no runner factory.
- **Differs from.** No recording. The pins are the rows of
  `tests/modules/runs/application/logic/test_merged_base.py::test_each_text_is_whole` and
  `tests/modules/runs/application/services/test_bases_service.py::test_build`.

## A missing story tip escalates before anything is merged

- **`am`.** Integrate finds a story tip that does not exist only when it merges it: git's error propagates after the
  earlier tips were merged, and the run is left `started` behind an error envelope.
- **`unlit`.** `IntegrationService.integrate` looks every tip up first, as a merged base does, and escalates naming the
  first such story and every missing tip, with no branch cut and nothing merged; the run ends `escalated`.
- **Differs from.** No recording: no scenario deletes a story's branch before Integrate. The pin is the row `a missing
  story tip escalates before anything is merged` of
  `tests/modules/runs/application/services/test_integration_service.py::test_integrate`.

## A staged change says so in the merge verdict

- **`am`.** The merge gate strips each `git status --porcelain` line, so a staged modification and an unstaged one differ
  in the verdict only by a second space.
- **`unlit`.** A change that is only staged reads `M b.js (staged)`; every other line is as `am` writes it.
- **Differs from.** No recording: no recorded status holds a change that is only staged. The pin is
  `tests/modules/workflow/application/logic/test_merge_gate.py::test_dirty_paths_say_which_changes_are_only_staged`.

## A card is measured against the ref it was cut from

- **`am`.** A card's branch is cut from `origin/<base>` when that resolves, but the coder's and the reviewer's briefs
  name `<base>`, so with a local base behind origin that cannot be fast-forwarded the upstream commits count as the
  card's and the card escalates at review. A stale branch is recreated from a local base that is not an ancestor of
  `origin/<base>`, which for a diverged base drops the upstream commits. With a base only origin holds, the docs commit
  neither backfills nor recreates.
- **`unlit`.** `WorktreeService.cut_ref` (`origin/<base>` when it resolves, else `<base>`) is the ref the branch is cut
  from, the ref every prompt that takes `base_branch` names, and the ref a stale branch is recreated from, also when the
  local base is only ahead of origin. `DocsBackfillService` runs when either `<base>` or `origin/<base>` resolves.
- **Differs from.** No recording: no recorded run has a remote, and no seam case recreates a branch from a local base
  that left origin. The pins are
  `tests/modules/workflow/application/test_walk_task.py::test_the_coder_and_the_reviewer_measure_the_card_against_the_ref_it_was_cut_from`,
  the rows `a local base that left origin is not the new base`, `a stale branch on a base only origin holds is recreated
  on it` and `a base only origin holds is stamped against it` of
  `tests/modules/workflow/application/services/test_docs_backfill_service.py`.

## An agent phase declared without a timeout passes the launcher check

- **`am`.** `AgentPhase.timeout` defaults to 30 minutes, the launcher's own default timeout, and `validate` refuses a
  turn timeout that does not exceed the launcher timeout, so an agent phase declared without `timeout=` is always
  refused.
- **`unlit`.** The default is `DEFAULT_AGENT_TIMEOUT` (`unlit/modules/workflow/domain/phases.py`): dispatch's
  `DEFAULT_TIMEOUT` plus `LAUNCHER_MARGIN`, 35 minutes, which passes against the default launcher timeout.
- **Differs from.** No recording: every declared phase passes its own `timeout=`, so no digest or printed value changes.
  `am`'s pin of the 30 minutes became
  `tests/modules/workflow/domain/test_phases.py::test_defaults_match_the_declared_shape`; the new pin is
  `test_a_phase_declared_without_a_timeout_passes_against_the_default_launcher_timeout` there.
- **Commit.** `54a7499`.
- **Milestone 5.** The replay need expect nothing.

## A card run is refused on a branch that does not fit its base

- **`am`.** `run --card` reuses an existing task branch whatever base it is given. A branch a milestone run stacked on
  other cards, run again on `main`, is taken as stale at the docs commit and reset to `main`; a branch cut from `main`
  and run again on a predecessor's branch is used without that predecessor's work.
- **`unlit`.** The card run's preflight refuses with `CardBranchError`, nothing written, when the existing branch has
  another stack branch's tip on it that is not on the base, naming the nearest as the base to run on, and when the base
  is a stack branch (`<prefix>/task-*`, `<prefix>/base-*`, `*-integrate`) the branch does not hold. Any other base may
  have moved since the branch was cut and is not checked. Milestone, story and board runs make no such check.
- **Differs from.** No recording: no recorded card run reuses a stacked branch. The pins are
  `tests/acceptance/test_card_recovery.py` and the rows of
  `tests/modules/runs/application/services/test_card_branch_service.py::test_refuse_misfit`.
- **Commit.** `f46c8c2`.
- **Milestone 5.** The replay need expect nothing.

## A stale branch holding another branch's commits is not reset

- **`am`.** A branch whose commits since the base all carry another plan's hash is preserved and reset to the base,
  whoever's commits they are.
- **`unlit`.** When such a branch has the tip of another local branch on it that is not on the base,
  `DocsBackfillService.retire_stale_branch` raises `SharedStaleBranchError`, nothing preserved or reset, and the card
  escalates at the docs commit with the branches named. A branch holding the older commits of a predecessor that was
  itself recreated is reset as before, since no branch's tip is among them.
- **Differs from.** No recording. The pin is
  `tests/modules/workflow/application/services/test_docs_backfill_service.py::test_a_stale_branch_holding_another_branchs_commits_is_refused_and_left_as_it_is`.
- **Commit.** `d712b17`.
- **Milestone 5.** The replay need expect nothing.

## An escalated card run is resumed

- **`am`.** `resume` of a `task` run picks up only a subtask recorded `started` or `stopped`, so an escalated card run
  is refused, although its card comment says `next: ... resume <run>`.
- **`unlit`.** An escalated subtask is picked up too, from the card's newest turn, so the failed phase runs again, as a
  milestone resume does. It is refused when the card is `done`, `merged`, `canceled` or `archived` since, and when the
  walk has neither a verification suite nor the opt-out: a continued walk keeps the suite it was saved with, so it would
  escalate at the same gate. That refusal, and such a run's escalation comment, name the `run --card` that passes a
  suite. A `started` or `stopped` subtask whose newest checkpoint an escalation ended, with no turn in it, is continued
  from the run's newest turn too, where `am` refuses it with `no turn left to run`.
- **Differs from.** `contract_run`, whose `no-verify-resume` is refused with the longer message and whose escalation
  comment names the relaunch (the `escalated-resume` expectation). `am`'s
  `test_a_pygents_resume_refuses_a_phase_escalation_and_writes_nothing` and its two `select_resumable` refusals of an
  escalated subtask are not kept. The pins are `tests/acceptance/test_card_recovery.py` (kept in the acceptance tier so
  every card runs it: the maintainer's call of 2026-12-08) and, in
  `tests/modules/runs/application/services/test_task_resume_service.py`,
  `test_an_escalated_card_is_continued_from_its_newest_turn` and
  `test_a_started_card_whose_walk_ended_escalated_is_continued_from_its_newest_turn`.
- **Commit.** `f46c8c2`.
- **Milestone 5.** The replay expects `escalated-resume` in `contract_run`.

## A relaunch comment carries the branch prefix and the base

- **`am`.** A cancel or run-end comment says to relaunch with `run --card <id>` or `run --milestone <id>`, which is
  refused for lack of `--branch-prefix`.
- **`unlit`.** The command carries `--branch-prefix` and `--base-branch` as the run recorded them. The verification
  suite is not repeated: it comes from `unlit.toml` or from `--verify`.
- **Differs from.** `contract_cancel`, `contract_reset`, `contract_resume`, `integrate_red_suite` and
  `live_cancel_relaunch` (the `relaunch-flags` expectation). The pin is
  `tests/modules/runs/application/logic/test_relaunch_command.py::test_with_run_flags`.
- **Commit.** `f46c8c2`.
- **Milestone 5.** The replay expects `relaunch-flags` where a recording
  holds a cancel or run-end relaunch.

## A pause after a cancel says the cancel covers it

- **`am`.** `pause` of a run asked to cancel answers `pause was already requested`, though it never was.
- **`unlit`.** It answers that a cancel was already requested, covers a pause, and nothing was recorded.
- **Differs from.** No recording. The pin is the row `pause-covered-by-cancel` of
  `tests/modules/runs/application/logic/test_control_payload.py`.
- **Commit.** `f7d1979`.
- **Milestone 5.** The replay need expect nothing.

## A card a person has closed is neither run nor resumed

- **`am`.** `run --card` and `resume` of a `task` run drive a card whatever status the board shows, so a card marked
  `merged`, `canceled` or `archived` is built again and gets a `done` comment.
- **`unlit`.** `run --card` refuses such a card with `ClosedCardError`, and `resume` with `NotResumableError`, nothing
  written. A `done` card still runs again, and a `started` or `stopped` subtask of a `done` card is still resumed, since
  only its final records may be missing.
- **Differs from.** No recording. The pins are
  `tests/modules/runs/application/services/test_card_preflight_service.py::test_a_card_a_person_has_closed_is_refused_before_its_parent_or_the_clock_is_read`
  and `tests/modules/runs/application/services/test_task_resume_service.py::test_a_card_a_person_has_closed_is_not_resumed`.
- **Commit.** `472c7f3`.
- **Milestone 5.** The replay need expect nothing.

## A harness process works in a temp folder of its own

- **`am`.** A harness process inherits the engine's temp folder, and nothing removes what an agent writes there. Where
  `/tmp` is held in memory, the repositories and virtualenvs agents build there fill it until the kernel kills the run.
- **`unlit`.** Each launch makes a folder `<data folder>/tmp/<8 characters>` and hands it to the harness process as both
  `TMPDIR` and `CLAUDE_CODE_TMPDIR`. The folder is removed when the launch ends, however it ends. The launch holds a
  `flock` on the file `<name>.lock` beside it, and the harness process inherits the descriptor: a later launch removes
  every folder whose lock is free, so what a killed engine left goes once its agents are gone too. A folder that cannot
  be removed stays for a later launch and fails nothing; one that cannot be made refuses the launch. Verification
  commands keep the engine's temp folder.
- **Differs from.** No recording: no recorded output carries an agent's temp folder. The pins are
  `tests/acceptance/test_agent_temp.py` and
  `tests/modules/harness/adapters/test_local_process_launcher.py`.
- **Commit.** `6f39a854`.
- **Milestone 5.** The replay need expect nothing.

## A followed stream ends once its reader is gone

- **`am`.** `watch --follow` and `logs --follow` notice a closed pipe only when a write fails, so a stream with nothing
  to print runs for ever after its reader died, and each one stays in memory.
- **`unlit`.** Before each pause between polls, a stdout that is a pipe or a socket nobody can read from any more ends
  the stream: nothing is printed and the exit code is 0. A file, a terminal or the null device never ends it. A TCP
  socket whose peer closed is noticed only by the write that fails, as in `am`.
- **Differs from.** No recording: every recorded stream is read until it is ended. The pins are
  `tests/acceptance/test_follow_reader_gone.py` and
  `tests/modules/runstore/adapters/test_sleeping_polls.py::test_polling_stops_once_nobody_can_read_the_output`.
- **Commit.** `4cc63de1`.
- **Milestone 5.** The replay need expect nothing.

## A card run refuses a card that is not a subtask

- **`am`.** `run --card` drives any card that has a parent: a story (a card under a root card) is run as a subtask
  with the root card as its story, and a card below a subtask, at any depth, is run with its own parent as its story.
- **`unlit`.** `run --card` and its `--detach` form refuse both with `CardShapeError`, nothing written and the clock
  unread, before the claim is checked. A story is refused after two board reads, its parent's parent not read; a card
  below a subtask after three, its text naming the card's own parent; a parent's parent the board does not show is the
  board's `BoardError`. No card's status and no child is read for the rule, so a story with no children is refused
  too. The CLI prints the `CardShapeError` envelope and exits 3.
- **Differs from.** No `am` test and no recording: no recorded `--card` command names a story or a card below a
  subtask. The pins are
  `tests/modules/runs/application/services/test_card_preflight_service.py::test_a_story_is_refused_before_a_third_card_or_the_clock_is_read`,
  `tests/modules/runs/application/services/test_card_preflight_service.py::test_a_card_below_a_subtask_is_refused_leaving_nothing_written`,
  `tests/modules/runs/application/services/test_card_preflight_service.py::test_a_parents_parent_the_board_does_not_show_is_a_board_error`,
  `tests/modules/runs/application/services/test_card_preflight_service.py::test_a_misplaced_card_is_refused_before_a_claim_is_asked`,
  the rows `a card run of a story` and `a card run of a card below a subtask` of
  `tests/modules/runs/application/test_run.py::test_run`, the row `a story` of
  `tests/modules/runs/application/services/test_detach_run_service.py::test_a_card_preflight_refusal_opens_and_detaches_nothing`,
  and `tests/acceptance/test_engine_commands.py::test_a_card_run_of_a_story_is_refused_and_creates_nothing`.
- **Commit.** `8938a5f4`.
- **Milestone 5.** The replay need expect nothing.

## A configured checker adds a check and fix loop

- **`am`.** A step's failure cannot be sent back to an earlier phase, and there is no checker: a run has no check and no
  fixer, and the first failing gate escalates.
- **`unlit`.** A repository whose `unlit.toml` names `check.commands` gets `check`, `fix` and `recheck` between `review`
  and `verify`. The fixer runs at most `check.max_fixes` times for one subtask, then the subtask escalates at `recheck`;
  a changed protected path or an uncommitted fix escalates at `fix`. After Integrate, a milestone run checks the
  integrated branch and walks its findings through the fixer before the final verification.
  The fingerprint of the protected paths holds, per path at or under an entry that the `.gitignore` files held at
  `HEAD` do not ignore (a rule of `.git/info/exclude`, a global excludes file, or a `.gitignore` `HEAD` does not hold,
  self-ignoring ones included, hides nothing, so a tool's self-ignoring cache folder there counts even when `HEAD`'s
  rules name it), the working file's hash or a link's target and the mode and object
  `HEAD` holds; the `.gitignore` of every folder above an entry is protected with it, and git is asked with replace
  refs ignored. The recheck step also runs the commit gate, so a resume at `recheck` refuses a hand fix left
  uncommitted, and the repair escalation tells a person to commit the fix. The
  commit gate also refuses an index entry marked `skip-worktree` or `assume-unchanged`. The spec's fingerprint (section
  6.2: the hash of every regular file, links followed) let a link swap, a change hidden by the index, and a planted
  file under a protected folder through, and escalated for ever on a `__pycache__` file a fixer's test run left.
  The check of the integrated branch refuses a worktree holding uncommitted work, and a resume of a milestone run
  continues the repair walk from its checkpoint (the spec's section 8 never resumed it, so a resume re-fingerprinted
  the fixer's change and accepted it, and accepted an uncommitted fix), so its escalation now says to commit the fix
  and resume, not to relaunch.
- **Differs from.** No recording: a run with no checker is unchanged and no recorded run has one. The pins are
  `tests/acceptance/test_checker_loop.py`, `tests/modules/workflow/application/test_walk_checked.py`,
  `tests/modules/workflow/application/services/test_check_service.py`,
  `tests/modules/workflow/application/test_check_worktree.py`,
  `tests/modules/workflow/application/services/test_checked_declared.py`,
  `tests/modules/runs/application/services/test_milestone_engine_service.py::test_a_checked_resume_reads_the_repair_walk_s_checkpoint_and_integrate_resumes_it`,
  `tests/modules/runs/application/services/test_integration_service.py::test_a_saved_repair_walk_is_resumed_and_no_new_check_is_made`
  and
  `tests/modules/runs/application/services/test_integration_service.py::test_without_a_checker_integrate_makes_the_calls_it_made`.
- **Commit.** `13bbb79` (a step loops back), `3f8025f` (the checked task), `f80cbc7` (the check after Integrate),
  `a51fccb` (the fingerprint through git, the hidden index entries, the committed Integrate check and its resumed
  repair), `0f3bd68` (the in-tree ignore rules, the `.gitignore` files above an entry, replace refs), `c035a24` (the
  commit gate on `recheck`), `123ae4d` (only the `.gitignore` files `HEAD` holds hide a file).
- **Milestone 5.** The replay need expect nothing.

## A new run after an escalation at `fix` takes a new fingerprint

- **`am`.** There is no checker and no fingerprint.
- **`unlit`.** Only `unlit resume` holds a run to the fingerprint its first check took. A fresh `unlit run --card` or
  `unlit run --milestone` after a protected path changed is a new run: it reads no checkpoint of another run, and its
  `check` (or the check of the integrated branch) fingerprints the branch as it stands, the fixer's committed change
  included, so that change is accepted unless a person put it back first. It is not closed because a new run has no
  sound baseline to compare with: the store reads checkpoints run by run, and git marks no commit as the fixer's, so
  the branch cannot tell a fixer's change from the coder's. The README says so under "A new run takes a new
  fingerprint", and the escalation tells a person to put the paths back and resume.
- **Differs from.** Spec section 6.3's guarantee holds within a run and across its resumes, not across a new run. No
  recording; the resume half is pinned by `tests/acceptance/test_checker_loop.py`, both
  `test_a_resume_after_the_integrated_branch_s_...` tests.
- **Commit.** None: a limit, recorded.
- **Milestone 5.** The replay need expect nothing.

## The check and repair after Integrate cannot be paused or canceled

- **`am`.** Integrate runs after the control window closes: "Integrate itself cannot be paused or canceled" (`am`'s
  README; `tests/test_orchestrate.py:5275` pins the closed window).
- **`unlit`.** The same window now also spans the check of the integrated branch and its repair walk, up to
  `check.max_fixes` fixer agents: `unlit pause` and `unlit cancel` are refused with `run <id> is finishing and no longer
  accepts pause or cancel`, and the run goes on. Stopping the process still aborts the run's stop and kills the fixer's
  agent, and `unlit resume` continues the repair walk from its checkpoint. Opening the window again around the repair is
  not a contained change: a lease's window only closes (`DbRunStore.close_window`, no write reopens it), Integrate has no
  outcome for a parked walk to end the run `stopped` or `canceled`, and
  `tests/modules/runs/application/services/test_milestone_engine_service.py::test_a_clean_milestone_run_drives_closes_the_window_integrates_then_records_done_and_releases_last`
  pins the window closed before the first merge.
- **Differs from.** `am` had no fixer after Integrate, so its closed window covered the merges and one verification.
  The README says so under "After Integrate". No recording.
- **Commit.** None: a limit, recorded.
- **Milestone 5.** The replay need expect nothing.

## A repository's profile states the flows of `task`, with its own steps and prompts

- **`am`.** `task` is one fixed tuple of phases (`TASK` in `src/agent_manager/workflow/task.py`), each with its role's
  bundled prompt and model. A repository cannot remove a phase, add one, change a prompt, a model or an input list,
  or name another flow for a run.
- **`unlit`.** Every table under `[workflow]` of `unlit.toml` is a flow; `task` is the one a run uses unless
  `unlit run --workflow NAME` names another, and the run records it, so a resume keeps it. A flow lists its work steps
  (`steps`) or removes built-in ones (`remove`), and a step table changes a built-in step (`prompt`, `instructions`,
  `model`, `inputs`, `on_fail`, `max_loops`, `timeout_minutes`) or describes an own step: an agent step with a prompt
  file, or a command step with `run`, answering `{ok, feedback}` and blocking or advising. A prompt file is read once,
  when the run starts, and its text is recorded with the run. `unlit workflow show` prints a flow phase by phase.
  With no `[workflow]` table, a run is the fourteen phases of `task`, digests and briefs unchanged.
- **Differs from.** No `am` test and no recording: no recorded run has a `[workflow]` table. The pins are
  `tests/acceptance/test_workflow_profile.py`, `tests/modules/workflow/application/logic/test_read_flow.py`,
  `tests/modules/workflow/application/logic/test_compose_flow.py::test_an_empty_flow_is_the_bundled_tables`,
  `tests/modules/workflow/application/logic/test_compose_flow.py::test_an_own_agent_step_becomes_a_phase_table` and
  `tests/modules/workflow/application/logic/test_compose_flow.py::test_a_command_step_becomes_a_step_table`.
- **Commit.** `393371ee` (the workflow table), `cacf189e` (a table of flows), `3a50f322` (the prompt files),
  `872fb020` (a flow's document is read), `fed981f6` (the run's task from a flow), `73c79f86` (a run chooses its
  flow), `c8bcc3f0` (profile check judges the table), `15765e1b` (`unlit workflow show`).
- **Milestone 5.** The replay need expect nothing.

## The root help lists `unlit workflow`

- **`am`.** `am`'s root `--help` has no command for a repository's flows: `task` is one fixed tuple of phases, so there
  is nothing to show.
- **`unlit`.** The root `--help` lists `workflow` (`The flows of the repository profile, phase by phase.`) between
  `profile` and `issue`; its one command, `unlit workflow show`, prints a flow phase by phase.
- **Differs from.** The recording `contract_am`, whose root `--help` (`contract_am.json:141`) is `am`'s own, listing
  `am`'s commands (ending `backup`, `export`) with no `profile`, `issue` or `workflow` row. The replay expected
  `unlit`'s root help in its place, pinned whole (see "Help and usage text is `unlit`'s own"), with the `workflow` row,
  `│ workflow  The flows of the repository profile, phase by phase.`, between `profile` and `issue`. Since the replay
  left with the scenario tier (milestone M11, owner decision 12-09), nothing pins the `workflow` row. No `am` test pins
  it.
- **Commit.** `15765e1b` (`unlit workflow show`, which adds the command).
- **Milestone 5.** Until milestone M11, the replay expected the pinned root help of `tests/scenario/replay_help.py`
  (`help-text`), with the `workflow` row.

## A built-in step adapts to the flow it is in

- **`am`.** Every phase of `TASK` (`src/agent_manager/workflow/task.py`) reads a fixed input list and holds fixed
  gates. `plan_check` skips to `docs_commit` when a validated plan is found, `mark_validated` stamps the plan, and
  `docs_commit` (`src/agent_manager/steps/docs_commit.py`) commits a spec and a plan, both required, tagged with the
  plan's `Plan-Hash`.
- **`unlit`.** The engine places its own steps around the work steps a flow keeps: `plan_check` and `mark_validated`
  only when the flow has `validate_plan`, `docs_commit` whenever it has `spec` or `plan`. A built-in step whose input
  comes from a step not before it reads a stand-in (`card` and `parent_story` for `spec_path`; `spec_path`, or those
  two, for `plan_path`) or nothing, and is told so by an engine note (`no_explore`, `no_spec`, `no_plan`,
  `no_plan_hash`). The `plan_hash` gate does not apply without `docs_commit`, the `review` gate becomes
  `review_commits`, and `verification` moves to `worktree` without `explore`. `docs_commit` commits a plan alone
  (`commit_plan`) or a spec alone (`commit_spec`), the spec's hash being the `Plan-Hash` when there is no plan. A
  validator whose subject is removed is left out with it. A step with the repository's prompt gets the engine notes
  its place in the flow needs.
- **Differs from.** No `am` test and no recording: the built-in flow is unchanged and no recorded run has another. The
  pins are `tests/modules/workflow/application/logic/test_compose_flow.py::test_the_quick_flow`,
  `tests/modules/workflow/application/logic/test_compose_flow.py::test_without_explore_spec_loses_the_input_and_is_told`,
  `tests/modules/workflow/application/logic/test_compose_flow.py::test_without_plan_the_spec_is_committed_and_the_tags_stay`,
  `tests/modules/workflow/application/logic/test_compose_flow.py::test_a_removed_subject_takes_its_validator_with_it`,
  `tests/modules/workflow/application/logic/test_compose_flow.py::test_the_notes_of_an_own_prompt`,
  `tests/modules/workflow/application/logic/test_engine_notes.py` and
  `tests/acceptance/test_workflow_profile.py::test_a_spec_without_a_plan_lands_on_the_branch`.
- **Commit.** `07d174c3` (the steps and gates a shortened flow needs), `e3540460` (a built-in step adapts to its flow),
  `6b8fbccf` (the work steps ordered, the bookkeeping placed), `8fc5d45c` (the engine notes).
- **Milestone 5.** The replay need expect nothing.

## `verify` can be left out of a flow

- **`am`.** `Step("verify", verify.run_suite, …)` is a fixed phase of `TASK` (`src/agent_manager/workflow/task.py`):
  every subtask runs the suite, and only `allow_no_verification` (`src/agent_manager/cli.py`) runs without one.
- **`unlit`.** A flow with `verify = false` has no `verify` step: no suite runs on its subtasks, `check` skips to
  `mark_done`, and the `verification` gate does not apply. It says so in `unlit workflow show`'s `warnings`, in each
  subtask's `warnings` in the run's report, and in the done comment (`verified: nothing (this flow has no verify
  step)`). Merged bases and Integrate still verify with `verify.commands`.
- **Differs from.** No `am` test and no recording: no recorded run has a flow. The pins are
  `tests/modules/workflow/application/logic/test_compose_flow.py::test_check_skips_to_mark_done_without_verify`,
  `tests/modules/workflow/application/logic/test_compose_flow.py::test_without_verify_the_verification_gate_does_not_apply`,
  `tests/modules/runs/application/logic/test_comments.py::test_a_done_comment_says_when_nothing_was_verified` and
  `tests/acceptance/test_workflow_profile.py::test_a_flow_without_verify_says_so`.
- **Commit.** `6b8fbccf` (`verify` placed only when the flow has it), `6fee5d58` (the done comment says what was not
  verified).
- **Milestone 5.** The replay need expect nothing.

## An input that names an earlier phase renders its result

- **`am`.** `render_prompt` (`src/agent_manager/prompt.py`) resolves an input only from its fixed `_TABLE` and raises
  `EngineError` for any other name, so a phase cannot read another phase's result unless the table has an entry for
  it.
- **`unlit`.** An input that names an earlier phase of the walk renders that phase's result; a flow's step may name
  a step before it that always leaves an answer as an input, and an own step's answer reaches a later step that way.
  A step that may leave none is refused as an input: one between `plan_check` and `docs_commit`, which `plan_check`
  skips when the card has a validated plan (`'<input>' may leave '<step>' no answer: plan_check skips it when the card
  has a validated plan`), and one that does not block, either an own step with `blocks = false` or a best-effort
  built-in step such as `mark_in_progress` (`'<input>' may leave '<step>' no answer: it does not block, so a failure
  gives none`).
- **Differs from.** No `am` test and no recording: no built-in phase names another phase as an input, so the built-in
  briefs are unchanged. The pins are
  `tests/modules/workflow/application/logic/test_prompt.py::test_an_input_naming_an_earlier_phase_renders_its_result`,
  `tests/modules/workflow/application/logic/test_prompt.py::test_an_earlier_phase_result_renders_even_when_empty` and
  `tests/modules/workflow/application/logic/test_compose_flow.py::test_written_inputs_are_judged_as_written`.
- **Commit.** `07d174c3` (a phase as an input), `7f31c962` (an own step's answer), `8f0713c9` (an input that may
  leave no answer is refused).
- **Milestone 5.** The replay need expect nothing.

## A card's done comment carries the advice of its own steps

- **`am`.** `compose_done` (`src/agent_manager/comments.py`) writes "facts only, no agent text": the branch, the
  commit count, the `Plan-Hash`, the documents, the `verified:` commands and the review findings fixed.
- **`unlit`.** The done comment also gains one `advice (<step>): <feedback>` line for each own step whose `feedback`
  is not blank, in the order the steps ran, on one line with every `[[` broken; an advisory step that failed still
  advises. These lines are the only agent text the comment holds.
- **Differs from.** `am`'s `tests/test_comments.py::test_done_carries_no_agent_text:280`, which pins that the done
  comment holds no agent text; `unlit`'s `test_done_carries_no_agent_text` still holds for a card with no own step,
  whose results hold no advice. No recording: no recorded run has an own step, so no recorded done comment changes.
  The pins are
  `tests/modules/runs/application/logic/test_comments.py::test_a_done_comment_carries_the_advice_of_its_own_steps`,
  `tests/modules/runs/application/logic/test_comments.py::test_advice_of_a_failed_advisory_step_still_reaches_the_card`,
  `tests/modules/runs/application/logic/test_comments.py::test_advice_cannot_open_a_board_link` and
  `tests/acceptance/test_workflow_profile.py::test_advice_reaches_the_card`.
- **Commit.** `7f31c962` (an own step's answer), `15971e4c` (the advice in the done comment), `6fee5d58` (the advice
  and the no-verify line).
- **Milestone 5.** The replay need expect nothing.

## A step's time limit is the launcher's

- **`am`.** The launcher's time for an attempt is `AgentRunner.timeout_for(phase_name)`
  (`src/agent_manager/dispatch.py`): the phase's override, else the run's default, else `DEFAULT_TIMEOUT` (1800 s). A
  phase's own `timeout` (`agent_timeout` in `src/agent_manager/workflow/task.py`) is the turn's, raised above the
  launcher's floor; it never sets the launcher's time.
- **`unlit`.** A step's `timeout_minutes` is its launcher time: `timeout_for` takes the run's entry for the phase,
  else the step's declared limit, else the run's default, else 1800 s. A step with no declared limit gets what it got
  before.
- **Differs from.** `am`'s
  `tests/test_dispatch.py::test_timeout_for_prefers_the_phase_override_then_the_run_default_then_1800:1119`, which
  pins the phase override, then the run default, then 1800 s, with no declared limit between them. No recording: no
  recorded phase declares a limit, so every recorded timeout stays 1800. The pin is
  `tests/modules/workflow/application/logic/test_dispatch.py::test_timeout_for` (its rows `an override beats the
  declared limit`, `the declared limit beats the run default`, `the declared limit beats 1800` and `another phase's
  override does not beat it`).
- **Commit.** `3c482c59` (a phase's limit is its turn's launcher timeout), `e8a6a33b` (the declared limit between the
  run's entry and the run's default), `8fc5d45c` (a step's time limit).
- **Milestone 5.** The replay need expect nothing.

## A story run stacks on a blocker left open with every subtask done

- **`am`.** `_story_plan` (`src/agent_manager/orchestrate.py`) judges a story run's blockers by their own status alone:
  a blocker neither finished nor out of play is open and refuses the run with `StoryBlockedError`. A story whose every
  subtask is done but whose card stayed `todo` or `in_progress` (its last subtask set `done` with `unlit update`, which
  does not roll up, or a best-effort `mark_done` whose rollup was lost) blocks every story behind it, although the
  stale-story re-roll a run makes before it drives would set it `done`: the refusal comes first.
- **`unlit`.** A stale blocker (`stale_story_anchors`: not closed, no remaining subtask, a done subtask) counts as
  `done` in `blocker_tips`: it is not open, and its last subtask's branch is its tip. When that tip is a local branch
  that the ref the story is cut from does not already hold, the blocker is in the story run's plan, and the run's stale-story re-roll sets its
  card `done` before any lane drives. A stale blocker whose tip is not local is refused with `StoryBlockedError` (`unlanded_stale_blockers`),
  which says its last subtask's branch is not local: its card is not `done`, so a missing tip does not mean its work
  has landed, and the owner sets the card `done` by hand or restores the branch. Only a `done` or `merged` blocker
  keeps the rule that a missing tip means its work has landed. A canceled or archived story is out of play, stale or
  not, and never a blocker.
- **Differs from.** `am` has no test of a stale blocker. The pins are
  `tests/modules/runs/application/logic/test_story_blockers.py::test_a_blocker_whose_every_subtask_is_done_is_not_open_and_gives_its_tip`,
  `tests/modules/runs/application/logic/test_story_blockers.py::test_a_stale_blocker_whose_tip_is_not_local_is_refused_naming_its_branch_and_a_done_one_is_not`,
  `tests/modules/runs/application/services/test_story_run_service.py::test_behind_a_blocker_left_in_progress_with_every_subtask_done_the_blocker_is_rolled_up_and_stacked_on`
  and
  `tests/modules/runs/application/services/test_story_run_service.py::test_behind_a_blocker_left_in_progress_whose_last_branch_is_not_local_the_run_is_refused`.
- **Commit.** `c4631d8d` (a stale blocker is stacked on), `2cbe7fd1` (refused when its last branch is not local),
  `56844123` (the refusal names each missing branch).
- **Milestone 5.** The replay need expect nothing: no recording runs a story behind a stale blocker.

## A story run claims its story, and a milestone run claims every story

- **`am`.** `story_claims` (`src/agent_manager/orchestrate.py:1561`) starts with `card:<milestone>`, so two story
  runs of one milestone refuse each other with `ClaimedError` while either is live: the stories of one milestone
  cannot run as separate runs. `milestone_claims` claims the milestone card, the remaining subtasks and the
  integration branch, but no story card.
- **`unlit`.** `story_claims` (`unlit/modules/runs/application/logic/claim_keys.py`) is the story card, the card of
  each remaining subtask, then each of those subtasks' branches; never the milestone card. `milestone_claims` adds the
  card of every story it plans, right after the milestone card. So two story runs of one milestone run side by side,
  while a milestone run (or a board run, which claims each milestone's keys) and a story run of every story the
  milestone run plans still refuse each other on the story card, even when that story has nothing left to run. Two
  stories are not claimed: a `canceled` or `archived` story, which the milestone run does not plan, and whose story run
  plans nothing; and a story added after the milestone run started, since claims are fixed at the preflight, which the
  running milestone run does not integrate. Nothing else they share
  needs the old key: each story has its own subtask branches and merged base, a story run never integrates, the start
  flush posts a comment once under the board's write lock, and a `worktree add` holds the repository's `git` lock.
- **Differs from.** `am`'s `tests/test_orchestrate.py::test_story_claims_lists_milestone_story_remaining_subtasks_then_their_branches:467`,
  `::test_story_claims_of_a_closed_story_are_the_milestone_and_story_cards_only:495` and
  `::test_milestone_claims_lists_milestone_remaining_subtasks_then_integration_branch:431`, and the claims every
  recorded milestone, board and story run holds. The story-run keys of
  `::test_preflight_story_returns_nothing_to_run_for_a_finished_story:9072`,
  `::test_preflight_story_returns_an_empty_plan_for_an_out_of_play_story:9093`,
  `::test_preflight_story_claims_are_story_claims_and_never_the_integration_branch:9113`,
  `::test_preflight_story_is_refused_while_a_live_run_claims_one_of_its_keys:9136` (its param `milestone`),
  `::test_preflight_story_roots_on_a_done_blockers_tip_when_its_branch_exists:9193` and
  `::test_a_resumed_story_run_cuts_its_plan_to_the_recorded_story:10561` hold the milestone card; they follow from
  the same key change, and their rows in `engine-test-map/test_orchestrate.md` link here. The pins are
  `tests/modules/runs/application/logic/test_claim_keys.py::test_milestone_claims_lists_the_milestone_every_story_the_remaining_subtasks_then_the_integration_branch`,
  `::test_story_claims_lists_the_story_the_remaining_subtasks_then_their_branches_and_never_the_milestone`,
  `::test_story_claims_of_a_closed_or_finished_story_are_the_story_card_only`,
  `::test_two_stories_of_one_milestone_share_no_key_and_each_shares_its_card_with_the_milestone_run`,
  `tests/modules/runs/application/services/test_story_preflight_service.py::test_a_live_claim_on_the_milestone_card_alone_does_not_refuse_the_story`,
  `tests/modules/runs/application/services/test_comment_outbox_service.py::test_two_story_runs_flushing_one_milestone_comment_at_once_post_it_once`
  and
  `tests/modules/workflow/application/services/test_worktree_service.py::test_two_story_runs_on_one_repository_add_their_worktrees_one_at_a_time_under_its_git_lock`.
- **Commit.** `047e0848` (the keys, their tests and the replay's rewrite), `eaf0a5f6` (two story runs flush and add
  worktrees side by side).
- **Milestone 5.** Until milestone M11 removed the scenario tier (owner decision 12-09), the replay expected it as the
  rewrite `story-cards-claimed` (`git show 047e0848:tests/scenario/replay_expected.py`): in a recorded claim list that
  held an integration branch, every live story of each milestone card listed followed that card, in census order; in
  one that held none, the milestone card was dropped; a status control block stayed sorted. Of the replayed scenarios
  it changed the 21 whose replay map row links here; those rows are now `left`, and the recordings stay in
  `tests/recordings/`.

## An open blocker in another milestone refuses the run

- **`am`.** A story's `blocked_by` id outside its milestone is ignored everywhere a run plans: `topological_levels`
  places the story as if it had no blocker, `blocker_tips` drops the id, and the story-run preflight never looks it
  up. A story blocked by an open story of another milestone is dispatched at once, before its blocker is done.
- **`unlit`.** `assert_no_open_outside_blockers` (`unlit/modules/runs/application/logic/outside_blockers.py`) reads
  the board's root cards the preflight already holds. A story the run would dispatch whose direct blocker is a card
  outside its milestone that still holds it back refuses the run with `StoryBlockedError`. Its message ends "they are
  in another milestone; run them first" when every such blocker sits under a root card, else "they are outside this
  milestone; run them first". A blocker is read as the board reads it: it no longer holds back when it is `done`,
  `merged`, `canceled` or `archived`, or when it has children and each of them no longer holds back; an ancestor's
  status is not read, so a `todo` card under a canceled milestone still holds back, as the board shows its dependent
  `blocked`. The alternative, a blocker inheriting out of play from a canceled or archived ancestor as the census
  does, was rejected: the run would start a story the board still shows blocked. An id naming no card of the board is
  still ignored.
- **Where it is judged.** A fresh or resumed milestone run, a fresh or resumed story run, the milestone and story dry
  runs, and the board preflight and board dry run, each before any write. The board judges every open milestone up
  front, so its preview and its run agree; a blocker under an open milestone the judged one waits for through
  `blocked_by`, directly or through other open milestones, is not judged there, since the board runs that milestone
  first and runs the judged one only once it ended `done`. A milestone that is not open is never waited for, so an
  open story under a milestone marked `done` or `merged` by hand still refuses its dependents.
- **Not built.** A board run does not order milestones by blocks between their stories: two milestones the board would
  run side by side, one with a story blocked by an open story of the other, refuse the board run. Ordering board
  milestones by story-level blocks is a design the owner has not asked for; until then, add a milestone-level block
  (`unlit block <milestone> --by <milestone>`).
- **Limit: a `done` outside blocker stacks nothing.** A `done` blocker inside the milestone is the base its dependent
  stacks on; a `done` blocker outside it only lets the story run, and the story still starts from the run's base
  branch, without the blocker's code unless that code is already in the base. This is no regression: `am` stacked
  nothing either. The owner can set the blocker `merged` once its milestone's integrate branch is in the base, or
  add a milestone-level block so the board stacks the dependent milestone on the blocker milestone's integrate
  branch.
- **Open.** A subtask blocked from outside its story's milestone, and a card run's own outside blockers, are not
  judged.
- **Differs from.** `am`'s `tests/test_orchestrate.py::test_preflight_story_ignores_a_blocker_outside_the_milestone:9388`
  (its outside blocker is open; test map row `deviation`). No recording has a blocker outside its milestone. The
  `unlit` pins are `tests/modules/runs/application/logic/test_outside_blockers.py`,
  `test_milestone_preflight_service.py::test_a_story_blocked_by_an_open_story_of_another_milestone_is_refused_before_git`,
  `test_story_preflight_service.py::test_an_open_blocker_outside_the_milestone_refuses_before_any_lookup_or_claim_leaving_nothing_behind`,
  `test_board_preflight_service.py::test_a_story_blocked_by_an_open_story_of_a_milestone_run_beside_it_is_refused`,
  `test_board_preflight_service.py::test_a_story_blocked_by_a_story_of_the_milestone_it_waits_for_is_not_refused`,
  `test_board_preflight_service.py::test_a_story_blocked_by_an_open_story_of_a_closed_milestone_it_names_is_refused`,
  `test_board_preflight_service.py::test_a_story_blocked_by_a_story_of_a_milestone_it_waits_for_through_another_is_not_refused` and
  `test_dry_run_service.py::test_a_preview_refuses_an_open_blocker_in_another_milestone`; the reshaped
  `test_a_blocker_outside_the_milestone_is_ignored_without_a_lookup` now holds a `done` outside blocker.
- **Commit.** `ce05911a` (an open blocker in another milestone refuses the run), `f576d652` (the board judges outside
  blockers up front), `4b352419` (the board waits only for open milestones; a blocker is read as the board reads it).
- **Milestone 5.** The replay need expect nothing: no recording has a blocker outside its milestone.

## A story run does not stack on a done blocker the base branch already holds

- **`am`.** A story run keeps a `done` blocker whenever its tip is a local branch (`_restricted_stories` in
  `src/agent_manager/orchestrate.py`, whose blockers `dag.stack_bases` in `src/agent_manager/dag.py` then stacks on):
  the story is cut from that tip even when the blocker was merged into
  `--base-branch` by hand and the base has moved on, so the story's merge conflicts with the base's later fixes.
- **`unlit`.** `StoryCensusService.without_landed` asks `merge-base --is-ancestor refs/heads/<tip> <cut>` for each
  kept blocker, where `<cut>` is the ref a story's worktree is cut from: `origin/<base>` when it resolves, else
  `<base>`. A fresh story run asks after its git refresh, so it judges the refs the cut will use. A tip the cut already
  holds drops the blocker, and the story is cut from the base branch. A tip the cut does not hold (a blocker merged
  into the local base but not pushed included), or a check git cannot answer, keeps the blocker and the story still
  stacks on its tip. A dry run fetches nothing and judges the refs as they are. A stale blocker the run would stack
  on (the section "A story run stacks on a blocker left open with every subtask done") is judged the same way: one
  whose tip the cut holds is dropped, so this story run does not re-roll its card, which stays as it is on the board.
- **Limits.** A resumed story run judges in its preflight, before the engine's own refresh, and keeps that judgment
  on purpose: judging again after a fetch could flip the decision while the story's first subtask branch already sits
  on the blocker's tip. So a blocker merged on `origin` between the escalation and the resume, with no fetch between,
  is still stacked on. `merge-base --is-ancestor` sees only a true merge: a blocker whose work reached the base by
  squash or rebase is still stacked on; the owner then sets that blocker's card `merged`, which drops it. No test runs
  a resumed story run with an `origin`.
- **Differs from.** `am`'s `tests/test_orchestrate.py::test_preflight_story_roots_on_a_done_blockers_tip_when_its_branch_exists:9193`
  only for a tip inside the cut; no recording has one. The pins are
  `tests/modules/runs/application/services/test_story_census_service.py::test_a_done_blocker_whose_tip_is_merged_into_the_base_is_dropped_and_the_story_roots_on_the_base`,
  `test_a_merged_blocker_is_judged_against_origins_base_when_origin_has_it`,
  `test_of_two_done_blockers_only_the_one_the_base_lacks_is_kept_and_the_story_roots_on_its_tip` (same file),
  `tests/modules/runs/application/services/test_story_preflight_service.py::test_a_blocker_merged_on_origin_before_the_refresh_fetches_it_is_dropped`,
  `test_a_blocker_merged_into_the_local_base_only_is_kept_once_the_refresh_fetches_origin` (same file) and
  `tests/modules/runs/application/services/test_story_run_service.py::test_behind_a_done_blocker_already_merged_into_the_base_the_story_roots_on_the_base`
  and `test_behind_a_blocker_left_in_progress_already_merged_into_the_base_the_story_roots_on_the_base_and_the_card_stays`
  (same file).
- **Commit.** `03176086` (a done blocker the base holds is dropped), `50fae21d` (judged against the ref the story is
  cut from), `d2fe0aec` (judged after the story run's git refresh).
- **Milestone 5.** The replay need expect nothing.

## An agent step that used most of its time limit is flagged

- **`am`.** An attempt that finishes under its launcher timeout leaves no trace of how close it came
  (`src/agent_manager/dispatch.py`, `AgentRunner`): only a timed-out attempt is reported.
- **`unlit`.** `near_limit_warning` (`unlit/modules/workflow/application/logic/near_limit.py`,
  `NEAR_LIMIT_SHARE = 0.8`): an attempt that did not time out and ran at least 80% of its timeout, whatever its
  outcome, adds the warning `phase '<phase>': attempt <n> ran <m> of <limit> min (<p>% of its limit)` (minutes to one
  decimal, the percent whole) to the runner's warnings, so to the subtask's and the run's report, and
  `AgentRunner` (`unlit/modules/workflow/application/services/agent_runner.py`) records a `warning` event with the
  code `step_near_limit`, that text, its `duration` and its `timeout` in seconds, under the story, the card, the phase
  and the attempt's number. A timed-out attempt is not flagged; a store that refuses the event changes nothing else.
  Every workflow's phases are flagged alike; limits, their precedence and the digests do not change.
- **New event kinds.** M08 adds three notice kinds to `EventKind` (`unlit/modules/runstore/domain/journal.py`,
  `NOTICE_KINDS`): `warning`, `governor_limit` and `step_cost`, written by `record_notice` as one event row and no node
  of the run tree. They are recorded in the `events` table only, never in a journal file; an older `unlit` refuses
  them in `unlit watch` and `unlit events`.
- **Differs from.** `am` has no test of a near-limit flag. The pins are
  `tests/modules/workflow/application/logic/test_near_limit.py::test_near_limit_warning`,
  `::test_the_share_is_eighty_percent` (same file),
  `tests/modules/workflow/application/services/test_agent_runner.py::test_an_attempt_that_used_most_of_its_limit_is_flagged_and_recorded`,
  `tests/modules/runstore/adapters/test_db_run_store.py::test_a_notice_is_one_event_row_with_its_coordinates_and_no_node_row`,
  `::test_a_kind_that_is_not_a_notice_is_refused` (same file) and
  `tests/modules/runstore/application/test_watch.py::test_a_notice_is_streamed_with_its_kind_and_payload`.
- **Commit.** `e76129ad` (`EventKind` lists the three notices), `44b75947` (`record_notice` writes one event and no
  node), `0e964ce3` (a run records the three events), `bc9f6b8c` (the near-limit rule), `89a050a4` (the run journal
  records a notice), `6c9777ba` (an attempt that used 80% of its limit is flagged).
- **Milestone 5.** The replay need expect nothing.

## A resume can change how many stories run at once and the limit wait

- **`am`.** `am resume` keeps the run's recorded `max_concurrent_stories` and `max_limit_wait_hours`
  (`src/agent_manager/cli.py`): no option changes them.
- **`unlit`.** `unlit resume RUN_ID` (`unlit/cli/commands/resume.py`) takes `--max-concurrent N`, for a milestone
  run, one a board run started included, and `--max-limit-wait HOURS`, for every run. Each replaces the recorded value
  (`with_resume_settings`, `unlit/modules/runs/application/logic/resume_settings.py`) and is recorded in the run row
  the resume writes, so a later resume without it keeps it; a value not given keeps the recorded one, so a run
  recorded with `0.0` keeps 0 unless the option is given. Before anything is read, `RunFlagsService.resume_bounds`
  (`unlit/modules/runs/application/services/run_flags_service.py`) refuses `--max-concurrent must be at least 1, got
  <n>` and `--max-limit-wait must be 0 or more, got <hours>`. After the run is loaded and before anything is held or
  written, `ResumeService` (`unlit/modules/runs/application/services/resume_service.py`, through
  `refuse_unbounded_run`) refuses `--max-concurrent` on a one-story run with `applies only to a milestone run; run
  <id> drives one story`, and on a one-card run with `... drives one card`.
- **Differs from.** `am` has no test of a resume option for these bounds. The pins are
  `tests/modules/runs/application/logic/test_resume_settings.py::test_no_value_given_answers_the_run_itself`,
  `::test_the_given_values_replace_the_recorded_ones_and_the_run_is_not_changed`,
  `::test_one_value_given_keeps_the_other_recorded_one`, `::test_a_run_of_one_card_or_story_refuses_a_concurrency`,
  `::test_a_milestone_run_and_no_value_are_not_refused` (same file),
  `tests/modules/runs/application/services/test_run_flags_service.py::test_resume_bounds`,
  `tests/modules/runs/application/services/test_resume_service.py::test_a_concurrency_for_one_card_or_story_is_refused_before_anything_is_probed`,
  `::test_a_resume_records_the_given_bounds` (same file),
  `tests/cli/commands/test_resume.py::test_a_max_concurrent_that_is_not_a_whole_number_is_refused_in_typers_words` and
  `::test_the_resume_help_shows_the_concurrency_and_the_limit_wait` (same file).
- **Commit.** `054e628b` (the rules of a resume's bounds), `6c9bc443` (a milestone resume plans and records them),
  `e29e82a4` (a concurrency for one card or story refused, the bounds recorded), `228f1b22` (a resume replaces the
  recorded values), `87a378ca` (the CLI options).
- **Milestone 5.** The replay need expect nothing.

## A story that escalates stops alone

- **`am`.** A lane whose drive escalates, or whose merged base fails, calls `stop.trigger(story.id)`
  (`src/agent_manager/orchestrate.py`, the lane loop of lines 1078-1353): running sibling lanes park, no new lane
  starts, and the run ends `escalated` once the running phases finish.
- **`unlit`.** `LaneService` (`unlit/modules/runs/application/services/lane_service.py`) and `BaseOnlyLaneService`
  (`unlit/modules/runs/application/services/base_only_lane_service.py`) leave the stop as it was on an escalated drive
  and on a failed base: the story is recorded `escalated`, its comment posted, and `LaneEscalated` raised. Any other
  `Exception` in a lane still triggers the stop for the story, and `unlit pause` and `unlit cancel` still stop the whole
  run. `GrafoGraphRunner` (`unlit/modules/runs/adapters/grafo_graph_runner.py`) withholds only the dependents,
  transitively, of a node that raised; every other node starts when its blockers answer. The run ends `escalated`,
  with no Integrate, once no story runs and none can start; a watcher sees the stuck story at once, as its
  `story_upsert` with `"status": "escalated"`.
- **Limits.** A cause that hits every story escalates each on its own; each resumes from its own checkpoint.
- **Differs from.** `am`'s
  `tests/test_orchestrate.py::test_an_escalation_parks_the_other_lane_and_its_dependent_stays_pending:2837`,
  `::test_an_escalation_parks_running_lanes_and_blocks_new_ones:3559`,
  `::test_a_failed_base_escalates_the_story_at_base_and_parks_a_running_sibling:4168` and
  `::test_a_lane_escalation_leaves_an_escalated_run_end_comment_naming_the_parked:6323` (their test map rows
  `deviation`). The recordings `milestone_parked_continues` and `parallel_relaunch_after_escalation`, whose sibling
  parks, stay in `tests/recordings/` as `am` made them. The pins are
  `tests/modules/runs/adapters/test_grafo_graph_runner.py::test_a_node_whose_blocker_raised_never_runs`,
  `::test_two_failures_each_withhold_only_their_own_dependents`,
  `::test_after_an_error_a_node_that_does_not_depend_on_it_still_starts` (same file),
  `tests/modules/runs/application/services/test_supervise_service.py::test_an_escalation_leaves_the_running_lane_to_finish_and_its_dependent_pending`,
  `::test_a_lane_waiting_for_a_slot_when_a_sibling_escalates_gets_the_slot_and_runs` (same file),
  `tests/modules/runs/application/services/test_lane_service.py::test_an_escalated_drive_escalates_at_its_phase_and_leaves_the_stop_alone`,
  `::test_a_failed_base_escalates_the_story_at_base` (same file),
  `tests/modules/runs/application/services/test_base_only_lane_service.py::test_a_failed_base_escalates_at_base_and_leaves_the_stop_alone`,
  `tests/modules/runs/application/services/test_milestone_run_service.py::test_a_lane_escalation_comments_its_subtask_and_its_sibling_runs_to_done`,
  `tests/modules/runs/application/test_run.py::test_a_stuck_story_stops_alone_and_the_run_ends_when_nothing_can_start`
  and `tests/modules/runs/application/test_resume.py::test_a_resume_finishes_the_stuck_story_and_its_dependents`.
- **Commit.** `c2dde878` (a failed node withholds only its dependents), `d233fbba` (a story that escalates stops
  alone), `d79176f3` (a lane waiting for a slot runs when its sibling escalates), `eae1728f` (the run ends at once and
  a resume picks the stuck story up).
- **Milestone 5.** The replay need expect nothing: the recordings that park a sibling no longer replay.

## A usage limit is waited out by default, for up to five hours

- **`am`.** `DEFAULT_MAX_LIMIT_WAIT_HOURS = 0.0` (`src/agent_manager/models.py`): by default a usage-limit hit
  escalates at once. With a wait on, `MAX_LIMIT_WAITS = 6`, and a hit with no reset time backs off
  `UNKNOWN_RESET_BACKOFF = 900.0` s, at most `UNKNOWN_RESET_RETRIES = 4` times (`src/agent_manager/dispatch.py`
  lines 366-375).
- **`unlit`.** `DEFAULT_MAX_LIMIT_WAIT_HOURS = 5.0` (`unlit/modules/runs/domain/models.py`), so `RunConfig` and a new
  run's settings default to five hours; `MAX_LIMIT_WAITS = 5`, `UNKNOWN_RESET_BACKOFF = 3600.0` and
  `UNKNOWN_RESET_RETRIES = 5` (`unlit/modules/workflow/domain/dispatch.py`). In `limit_deadline`
  (`unlit/modules/workflow/application/logic/limit_wait.py`), a hit stating its reset waits to the reset plus 60 s
  (`LIMIT_MARGIN`) when that is at most the cap away, a hit without one waits an hour and dispatches again, and the
  sixth hit of one phase call escalates with `the limit was still hit after 5 waits`. `--max-limit-wait 0`, or a
  recorded 0, never waits. `turn_allowance` grows with the constants. `RunnerSettings.max_limit_wait_hours` and each
  service's own parameter default stay `0.0`: the settled value always comes from the new run's settings or the run
  record. A usage-limit wait runs between attempts and holds no governor slot.
- **Differs from.** `am`'s
  `tests/test_models.py::test_run_config_max_limit_wait_defaults_to_never_waiting_and_is_bounded_below:1253` (its test
  map row `deviation`). The `am` tests of `tests/test_dispatch.py` read the constants by name and keep their mapping,
  `test_by_default_a_limit_hit_escalates_at_once_without_spending_any_budget:3088` included: it pins the runner's own
  default, still 0. The recordings that hold the old default and help stay in `tests/recordings/` as `am` made them.
  The pins are
  `tests/modules/runs/domain/test_models.py::test_run_config_max_limit_wait_defaults_to_five_hours_and_is_bounded_below`,
  `tests/modules/workflow/application/logic/test_limit_wait.py::test_limit_deadline`, `::test_turn_allowance` (same
  file), `tests/modules/workflow/application/services/test_agent_runner.py::test_limit_waits` (row `an unknown reset
  backs off a fixed time`), `::test_a_limit_hit_escalates` (rows `an unknown reset that keeps coming back escalates`
  and `a limit hit after five waits escalates`) (same file),
  `tests/modules/runs/application/services/test_card_preflight_service.py::test_a_card_run_records_the_launcher_and_its_warning`,
  `tests/modules/runs/application/services/test_milestone_preflight_service.py::test_a_fresh_run_records_the_launcher_and_its_warning`
  and
  `tests/modules/runs/application/services/test_story_preflight_service.py::test_a_story_run_records_the_launcher_and_its_warning`.
- **Commit.** `5a20afa0` (a limit with no reset retried hourly, five waits at most), `f1d6b5b6` (the wait defaults to
  five hours), `b553cf74` (the preflight and run services keep a 0.0 wait).
- **Milestone 5.** The replay need expect nothing: the recordings that hold the old default no longer replay.

## The machine limits how many agent steps and suites run at once

- **`am`.** Nothing bounds the steps of the machine: each run bounds only its own concurrent stories
  (`max_concurrent_stories`), so two runs, or two projects, start as many agents and suites as their bounds allow.
- **`unlit`.** The module `unlit/modules/resources/` is a machine-wide governor shared by every run of every project
  of the user. An agent launch holds an `agent` slot; a heavy step (the suite steps) and the base and integrated
  verifications hold a `gate` slot. Slots are `flock` slot files, freed by the kernel when a holder dies. The limit of
  each class is adaptive (`mode = "adaptive"`, the default; `fixed` keeps the ceilings): it starts at one, rises
  after 4 calm samples in which the class was full (about a minute), halves on pressure (memory, swap and low memory
  cut both classes; IO, CPU and load cut gates only), then cools down (after a cut a rise needs 12 calm samples and
  stays 20 samples away from the cut), replayed from a ring of samples taken at the gate at most every 15 s. The ceilings come from the machine file (`config.toml` in `$XDG_CONFIG_HOME/unlit/`, else in
  `~/.config/unlit/`), whose `auto` caps at 8
  agents and 4 gates, and from a repository's `unlit.toml` `[resources]` keys (`agents_max`, `gates_max`), which can
  only lower them. A step waiting for a slot is recorded `started` with the detail `waiting for a <class> slot: <n>
  running, limit <limit> (<reason>)`, claims again every 5 s (`SLOT_POLL`), and a stop ends the wait and parks the
  walk before that step. A base or integrated verification also claims again every 5 s, but records no detail while
  it waits for its `gate` slot. The base and integrated verifications run outside a walk and are given the run's stop:
  a stop ends their wait with nothing run. The base build parks (`unlit pause` and `unlit cancel` reach it). Integrate
  is reached only when the run task is aborted (an interrupt or a teardown): the wait ends, the escalation is dropped
  and the run is left for `unlit resume`. Each limit change is a
  `governor_limit` event on the run. `unlit status` of a live run gains
  the key `resources`: the limits, the counts and the pressure. `UNLIT_RESOURCES=off` turns the governor off: every
  claim is granted and nothing is read or locked.
- **Limits.** Only new starts are withheld: a running step is never killed or slowed. No fairness between waiting
  runs.
- **Differs from.** `am` has no test of a machine-wide limit;
  `tests/test_orchestrate.py::test_at_most_max_concurrent_lanes_run:2434` keeps its mapping (the run's own bound
  still applies). The pins are
  `tests/modules/resources/application/test_claim_slot_adaptive.py::test_the_first_step_of_a_class_starts_at_once_and_the_second_waits`,
  `::test_a_calm_minute_with_the_class_full_lets_the_second_step_start`,
  `::test_memory_pressure_halves_the_limit_and_names_the_reason`, `::test_a_running_step_is_never_asked_to_stop`
  (same file),
  `tests/modules/resources/application/test_show_resources.py::test_show_the_governors_live_numbers`,
  `tests/modules/workflow/application/services/test_slot_wait.py::test_a_free_slot_is_held_for_the_block_and_given_back`,
  `::test_a_withheld_step_polls_every_five_seconds_until_the_limit_rises`,
  `::test_each_limit_change_is_recorded_on_the_run`, `::test_a_stop_ends_the_wait` (same file),
  `tests/modules/workflow/application/services/test_agent_runner.py::test_a_launch_holds_an_agent_slot_and_gives_it_back`,
  `::test_a_usage_limit_wait_holds_no_slot`,
  `::test_the_runner_s_agent_ceiling_withholds_a_launch_the_machine_would_grant` (same file),
  `tests/modules/workflow/application/services/test_step_runner.py::test_a_heavy_step_takes_a_gate_slot_and_gives_it_back`,
  `::test_a_light_step_takes_none` (same file),
  `tests/modules/workflow/adapters/test_workflow_compiler.py::test_a_step_whose_slot_wait_was_interrupted_is_queued_again`,
  `tests/modules/workflow/application/test_walk_task.py::test_a_pause_while_verify_waits_for_a_slot_parks_before_verify_and_the_resume_runs_it`,
  `tests/modules/workflow/application/test_verify_suite.py::test_a_governed_suite_holds_a_gate_slot_and_gives_it_back`,
  `::test_a_stop_while_the_slots_are_full_is_suite_stopped_with_nothing_run` (same file),
  `tests/modules/runs/application/services/test_bases_service.py::test_a_stop_while_the_gate_slots_are_full_parks_the_base`,
  `tests/modules/runs/application/services/test_integration_service.py::test_a_stop_while_the_gate_slots_are_full_escalates_before_the_suite_runs`,
  `tests/cli/commands/test_status.py::test_status_of_a_live_run_shows_the_governors_view` and
  `::test_status_of_a_run_that_is_not_live_has_no_resources_and_asks_nothing` (same file).
- **Commit.** `1a5b0c9a`, `3549bace`, `216c390d` (slot files, machine-wide), `f0a5d6ee`, `6e83b67e` (the machine's
  facts and live load), `1cf6b6cd`, `3b46d05e` (the sample ring), `aae332e1`, `1ebd8fa8`, `3fc847a6`, `e5855755` (the
  machine file and the ceilings), `df3f6757`, `fd32421d` (the control law), `8fc3f2c3`, `1db72595`, `d5ab8fdc` (the
  adaptive limit), `b1b55e87` (the view), `c4b15815`, `55f9f368` (the slot wait), `ee42df1f`, `42a86898` (the agent
  slot), `147e8ea6`, `90ba2fc0`, `e9525a9d` (the gate slot; a stop or pause during its wait), `1253c638` (the base
  and integrated verifications), `6e6d84a8`, `4b3dac7c`, `6f95d376` (a repository's ceilings), `8f63f992`
  (`unlit status`).
- **Milestone 5.** The replay need expect nothing.

## A step's cost is recorded, and verification commands run under nice

- **`am`.** An attempt records no CPU time or memory (its old usage keys are retired), and a suite's commands run at
  the caller's priority.
- **`unlit`.** A step's process is reaped with `wait4` (`unlit/infra/child_processes.py`): `Outcome`
  (`unlit/modules/harness/domain/outcome.py`) and `CommandResult` (`unlit/modules/workflow/domain/command_result.py`)
  carry an optional `usage`, a `ResourceUse` of `cpu_seconds`, `peak_rss_kb` and `wall_seconds`, `None` when not
  measured. Each agent attempt with a usage records a `step_cost` event of class `agent` under its story, card, phase
  and attempt; a suite records one of class `gate` for all its commands, at the card, CPU and wall seconds summed and
  the largest peak kept (`cost_payload` and `suite_use`, `unlit/modules/workflow/application/logic/step_cost.py`). The
  governor's cost of a class (`class_cost`, `unlit/modules/resources/application/logic/step_cost.py`) is the 90th
  percentile of the newest measured needs, or the default (1024 MB agent, 2048 MB gate) while fewer than 5
  (`COST_MINIMUM`) exist. A command of a suite step runs as `nice -n <gate_nice> ...` when `gate_nice` is above 0 and
  `nice` is on the `PATH`; the command is reported as written. The verification of a merged base or of the integrated
  branch (`SuiteVerdictService.judge`) runs at the caller's priority, whatever `gate_nice` says. `gate_nice` is the repository's `unlit.toml`
  `[resources]` value, else the machine file's, default 10. `SCHEMA_VERSION` stays 1: the costs are events plus one
  index by kind, no new column.
- **Differs from.** `am` has no test of a step's cost or of `nice`. The pins are
  `tests/modules/workflow/application/logic/test_step_cost.py::test_cost_payload`, `::test_suite_use` (same file),
  `tests/modules/workflow/application/services/test_verify.py::test_the_suite_passes_the_niceness_to_every_command`,
  `::test_a_suite_records_one_cost_for_all_its_commands` (same file),
  `tests/modules/workflow/application/services/test_agent_runner.py::test_an_attempt_with_a_usage_records_its_cost`,
  `tests/modules/workflow/application/services/test_step_runner.py::test_the_repositorys_niceness_wins_over_the_machines`,
  `tests/modules/harness/adapters/test_direct_launcher.py::test_a_finished_process_reports_its_cpu_seconds_and_peak_memory`,
  `::test_a_process_killed_at_its_timeout_still_has_an_outcome` (same file),
  `tests/modules/workflow/adapters/test_subprocess_command_runner.py::test_a_command_reports_its_resource_use`,
  `::test_a_command_runs_under_nice_and_is_reported_as_written`,
  `::test_without_nice_on_the_path_the_command_runs_as_it_is` (same file),
  `tests/modules/resources/application/logic/test_step_cost.py::test_fewer_than_the_minimum_give_the_default`,
  `::test_ten_give_the_ninth_smallest` (same file) and
  `tests/modules/runstore/adapters/test_db_step_costs_reader.py::test_the_newest_come_first_up_to_the_limit`.
- **Commit.** `1206e849` (the newest step costs of a class across runs), `5886f394` (the cost is the 90th
  percentile), `6c8e6ba9`, `1abd7929` (an agent process reports its CPU seconds and peak memory), `8681d908`,
  `118a80d6` (a command reports its usage), `634e267e` (each attempt and each suite records its cost), `0057b0ba`,
  `4c829829`, `858b3b1f`, `f8950e49`, `6762ccd2` (verification commands run under nice).
- **Milestone 5.** The replay need expect nothing.

## A mark the board missed is applied again at the end of the story

- **`am`.** `mark_in_progress` and `mark_done` are best-effort steps (`src/agent_manager/workflow/task.py` lines 54
  and 118): a failed mark is a warning and the walk goes on, so the run record says `done` while the board says
  `in_progress`, and the next run's census does the subtask again.
- **`unlit`.** At the end of every lane with a pending entry (`done`, `escalated` or `stopped`), `LaneService`
  (`unlit/modules/runs/application/services/lane_service.py`) runs `MarkRepairService.repair`
  (`unlit/modules/runs/application/services/mark_repair_service.py`) once over every subtask of the story. It reads
  the run's own subtask rows and the board (`missing_marks`,
  `unlit/modules/runs/application/logic/missing_marks.py`): a subtask the record says `done` and the board does not,
  and not a status only a person sets (`merged`, `canceled`, `archived`), is written `done`, rolled up; one the record
  says `started`, `escalated` or `stopped` and the board says `todo` is written `in_progress`. Each mark written is a
  lane warning `re-applied the mark '<status>' on <card>: the board said '<was>'` and a `warning` event with the code
  `mark_repaired`; a mark the board refuses again is the warning `could not re-apply the mark '<status>' on <card>:
  <error>` with the code `mark_not_repaired`, and the lane's outcome is otherwise unchanged. A second repair writes
  nothing. A story with nothing left runs no repair.
- **Differs from.** `am`'s `tests/workflow/test_task.py::test_the_rollup_phases_are_best_effort_with_their_status:146`
  keeps its mapping (the step stays best-effort); `am` has no test of a repair. The pins are
  `tests/modules/runs/application/services/test_mark_repair_service.py::test_a_missed_done_mark_is_written_rolled_up_and_recorded`,
  `::test_a_second_repair_writes_nothing`, `::test_a_board_that_refuses_again_is_a_warning`,
  `::test_a_repair_with_no_run_held_still_writes_and_warns`, `::test_a_card_gone_from_the_board_is_left_out`,
  `::test_a_story_the_record_lacks_reads_and_writes_nothing` (same file),
  `tests/modules/runs/application/services/test_lane_service.py::test_a_done_lane_re_applies_a_missed_done_mark_and_warns`,
  `::test_an_escalated_lane_re_applies_marks_and_its_outcome_carries_the_warnings`,
  `::test_a_stopped_lane_re_applies_marks`, `::test_a_story_with_nothing_left_runs_no_repair`,
  `::test_a_story_row_failing_after_the_repair_runs_no_second_repair` (same file),
  `tests/modules/runs/application/services/test_supervise_service.py::test_a_lane_waiting_for_a_slot_when_the_stop_fires_ends_stopped`
  and, at the real edge,
  `tests/modules/runs/application/test_missed_marks.py::test_a_mark_done_the_board_refused_is_applied_again_at_the_end_of_the_story`
  and `::test_the_next_run_does_not_plan_the_repaired_subtask_again` (same file).
- **Commit.** `7b98a92e` (the marks found from the run record and applied again), `f3ced26b` (the notice carries its
  story), `56821ac2` (a lane ends by re-applying them), `b3cf0659` (no second repair), `c1d7504a` (a lane stopped
  before its first mark reports the mark it re-applied), `080f65dd` (a board locked during `mark_done`, repaired at
  the end of the story).
- **Milestone 5.** The replay need expect nothing.

## A board run re-reads a blocker that did not end `done`

- **`am`.** `run_board` never dispatches a milestone whose blocker did not finish `done` in the board's own process and
  reports it `blocked` at once, so a blocker escalated, fixed by hand and resumed in another process (`unlit resume`)
  never lets its dependents run in that board run.
- **`unlit`.** `BoardRunService.engine` re-reads such a blocker through the `MilestoneStatuses` port (its card on the
  board, then its newest milestone run): a card `done` or `merged` whose newest run, if any, is `done` satisfies it,
  and the dependent runs on its own base and prefix. While a blocker is not satisfied the dependent re-reads it every
  `BLOCKER_POLL_SECONDS`, or as soon as a milestone run of the board ends, but only while some other milestone of the
  board is inside its own run; with none, it is `blocked` as before. A re-read that raises counts as not satisfied.
  A blocker that ended `done` is never re-read.
- **Differs from.** No recording: no board scenario resumes a milestone from another process. The `unlit` pins are
  `tests/modules/runs/application/services/test_board_run_service.py::test_a_blocker_resumed_elsewhere_lets_its_dependent_run_once_after_the_re_read`,
  `::test_an_unresumed_blocker_keeps_its_dependent_waiting_while_another_milestone_runs_then_blocks_it`,
  `::test_a_blocker_that_ended_done_is_never_re_read`, `::test_a_re_read_that_raises_counts_as_not_landed`,
  `::test_a_chain_behind_a_blocker_resumed_elsewhere_runs_in_order` and
  `::test_the_program_s_own_re_read_blocks_a_dependent_whose_blocker_card_is_open` (same file).
- **Commit.** 3742074c, `fix(runs): a board run re-reads a blocker that did not end done`.

## A board run adopts a milestone whose own run is live

- **`am`.** `run_board` makes one `cli.refuse_claimed` over every open milestone's claims before any milestone starts:
  a key that any other live run holds refuses the whole board with `ClaimedError`, even when that run is the
  milestone's own run, resumed by hand in another process.
- **`unlit`.** `BoardPreflightService.preflight` adopts an open milestone whose claims are held by that milestone's own
  milestone run (its `milestone_id` is the milestone and it has no story) when no other run holds any of its keys;
  `BoardPreflight.adopted` maps each adopted milestone, in level order, to the id of the run that holds its keys.
  `BoardRunService.engine` never starts or claims an adopted milestone: its node starts at once, whatever its blockers,
  reads `MilestoneStatuses.run_is_live` of that run by its id every `BLOCKER_POLL_SECONDS` while the run is live,
  counting as running for the milestones that wait on other blockers, and then reports `"adopted": true` with `done`
  (that run's `MilestoneStatuses.run_status` is `done` and the card is `done` or `merged`) or that run's `escalated`,
  `stopped` or `canceled`, else `escalated`; another run of the milestone, newer or older, is never read for it.
  `UNREADABLE_POLLS` reads in a row that raise end the wait `escalated`. A card run, a story run, another milestone's
  run, or the adopted run holding a key of another open milestone still refuses the whole board, at launch
  (`preflight`) only. At a re-read (`BoardPreflightService.reread`, `_judged_claims`) such a foreign claim sets only
  that milestone aside, its reason `"ClaimedError: <message>"`, and the milestone is judged again at each pick; a
  started milestone is left out of the claim check. A `ClaimedError` at dispatch (`BoardMilestoneService.dispatch`)
  whose holder is the milestone's own milestone run is an adoption of that run, not an escalation.
- **Differs from.** No recording: no board scenario holds a live run of one of its milestones. The `unlit` pins are
  `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_live_run_of_an_open_milestone_adopts_it_and_the_others_stay_as_they_are`,
  `::test_a_live_run_that_is_not_the_milestones_own_run_still_refuses_the_board`,
  `::test_another_run_on_a_key_of_a_milestone_with_its_own_live_run_refuses_the_board` and
  `::test_a_milestone_run_holding_a_key_of_another_open_milestone_refuses_the_board`, and
  `tests/modules/runs/application/services/test_board_run_service.py::test_an_adopted_milestone_is_never_run_and_an_independent_one_runs`,
  `::test_a_dependent_of_an_adopted_milestone_waits_while_its_run_is_live_then_runs`,
  `::test_an_adopted_older_run_is_waited_for_while_a_newer_run_of_its_milestone_has_ended`,
  `::test_an_adopted_milestone_starts_waiting_before_its_open_blocker_is_run`,
  `::test_an_adopted_run_that_ends_unclean_blocks_its_dependent_when_nothing_else_runs`,
  `::test_an_adopted_run_that_cannot_be_read_ends_the_wait_after_a_bounded_number_of_reads`,
  `::test_the_program_s_own_reader_judges_a_run_by_its_id` and
  `::test_the_program_s_own_reader_lets_a_dependent_run_once_the_adopted_run_ended_done` (same file). At a re-read
  and at dispatch they are
  `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_reread_leaves_a_started_milestone_out_of_the_claim_check`,
  `::test_a_reread_adopts_a_milestone_whose_own_run_went_live` and
  `::test_a_foreign_claim_sets_its_milestone_aside_and_the_others_join` (same file), and
  `tests/modules/runs/application/services/test_live_board_service.py::test_a_claim_by_the_milestones_own_run_at_dispatch_is_an_adoption`
  and `::test_a_foreign_claim_at_a_reread_sets_one_milestone_aside` (same file).
- **Commit.** 7eb8f7d0, `feat(runs): a board preflight adopts an open milestone whose own run is live`; 8e2259e9,
  `feat(runs): MilestoneStatuses says whether a milestone's newest run is live`; 8e0cd077, `feat(runs): a board run
  waits for an adopted milestone instead of starting it`; 6799ace7, `test(runs): the adoption engine cases run on the
  program's own reader over real run rows`; 2580ecc0, `fix(runs): a board run waits for the adopted run by its id, not
  the milestone's newest run`; fc1658ea, `feat(runs): a claim by the milestone's own run at dispatch is an adoption`;
  258344b3, `feat(runs): LiveBoardService waits for a milestone the re-read adopts`.

## A milestone whose own run is live is open for the board

- **`am`.** `run_board` plans only the milestones with open work under them (`_milestone_is_open`); a milestone whose
  every card is finished drops out of the plan whatever runs, so a dependent of a milestone still in its integrate step
  stacks on that half-built integrate branch, or on the base branch, and starts at once.
- **`unlit`.** `MilestoneStatuses.live_milestone_runs` lists each milestone whose own run (no story) holds a live lease.
  `BoardPreflightService` reads it once right after the board, in `read`, `preflight` and every `reread`, when the
  board holds a root that is neither landed nor open whose own card is `done` or that has a card in play under it, all
  finished; it passes those ids to `board_levels`, `bases_lookups` and `milestone_bases` as `also_open`, and
  `milestone_is_open` counts such a root open unless it is `merged`, `canceled` or `archived`, its own card `done`
  included. The milestone is adopted with the existing adoption, or with the run the listing names when that run holds
  none of its keys; its dependents stack on its `<prefix>-integrate` and wait for the adopted run to end `done`. A
  board preview lists it too. `ShapeCheckService` (`unlit check`) passes no `also_open` and reads no run. The listing
  goes through the run store, which reads its clock once to judge the leases, so a preflight or preview of such a
  board reads the clock once more than before, refusals included.
- **Differs from.** No recording: no board scenario holds a live run of a milestone whose cards are all finished. The
  `unlit` pins are
  `tests/modules/runs/application/logic/test_milestone_is_open.py::test_a_root_with_a_live_run_and_every_card_finished_is_open_unless_landed`;
  `tests/modules/runs/application/logic/test_board_levels.py::test_a_finished_milestone_named_also_open_is_placed_and_holds_its_dependent_back`;
  `tests/modules/runs/application/logic/test_milestone_bases.py::test_a_done_blocker_named_also_open_is_an_open_blocker_stacked_on_without_a_lookup`,
  `::test_a_merged_blocker_named_also_open_stays_landed` (same file);
  `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_finished_milestone_with_its_own_live_run_is_adopted_and_its_dependent_stacks_on_it`,
  `::test_a_finished_milestone_without_its_own_live_run_or_landed_stays_closed`,
  `::test_a_reread_adopts_a_finished_milestone_whose_own_run_went_live_and_drops_it_once_that_run_ended`,
  `::test_of_two_live_own_runs_of_a_finished_milestone_the_newest_is_adopted`,
  `::test_a_reread_adopts_a_finished_milestone_through_its_own_live_run_holding_none_of_its_keys`,
  `::test_read_refuses_what_preflight_refuses_before_the_claim_check` (row
  `a-misshapen-milestone-beside-a-done-unlanded-one`) (same file);
  `tests/modules/runs/application/services/test_board_run_service.py::test_a_dependent_of_a_finished_milestone_with_its_own_live_run_waits_for_that_run_then_stacks_on_it`;
  `tests/modules/runs/application/services/test_live_board_service.py::test_a_finished_milestone_with_its_own_live_run_is_adopted_at_launch_and_its_dependent_waits_for_it`.
- **Commit.** `289e7d7e` `feat(runs): a milestone with a live run of its own counts as open for the board levels and
  bases`; `bc6063ed` `feat(runs): the board preflight reads the milestones whose own run is live and adopts them`;
  `c23a5bf7` `test(runs): a finished milestone with its own live run is adopted, waited for and stacked on by the
  board`.

## A board run re-reads the board at each pick

- **`am`.** `run_board` reads the board once, at launch: a milestone added, canceled or re-linked while the board
  runs is not seen until the next `run_board`.
- **`unlit`.** `LiveBoardService` re-reads the board through `BoardPreflightService.reread` at each pick: at launch,
  when a milestone run or an adopted wait ends, and every `BLOCKER_POLL_SECONDS` while a milestone runs. A new open
  milestone that passes every launch check joins; one canceled, archived or closed before it started drops out with
  its edges; a `blocked_by` change of a milestone not started takes effect at the next pick; a dependent not started
  of a blocker marked `merged` moves to the base branch. A started milestone keeps the prefix and base it started with
  and is never interrupted. A milestone that fails one check of its own is set aside alone and judged again at each
  pick; only an unreadable board or a cycle freezes the whole board, keeping the last good plan. `board_plan_diff`
  gives the report's `changes` (`joined`, `dropped`, `edges`, `base`), the loop adds `set_aside` and `frozen`, each
  distinct reason once, and `board_change_comment` words one `unlit` comment on the milestone card for each `joined`,
  `base` and `set_aside` change. With nothing running and nothing to start the loop ends; each milestone not started
  is `blocked`, with `blocked_by` or `reason`. The report's `levels` are the launch levels, as the fixed engine and
  the detached start report them, then one level per milestone that joined later, in join order, its number following
  the last.
- **Differs from.** No recording: no board scenario changes the board while it runs. The `unlit` pins are
  `tests/modules/runs/application/logic/test_board_plan_diff.py::test_board_plan_diff`;
  `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_reread_holds_a_milestone_added_since`,
  `::test_a_reread_drops_a_milestone_canceled_since`,
  `::test_a_reread_moves_a_dependent_to_the_base_branch_once_its_blocker_is_merged`,
  `::test_a_started_milestone_keeps_its_prefix_and_base_after_a_title_edit`,
  `::test_a_fresh_dependent_stacks_on_a_started_milestone_under_its_first_prefix`,
  `::test_a_started_milestone_is_not_judged_for_the_blockers_it_gained`,
  `::test_a_started_id_without_a_first_prefix_is_judged_as_a_fresh_milestone`,
  `::test_a_reread_leaves_a_started_milestone_out_of_the_claim_check`,
  `::test_a_reread_adopts_a_milestone_whose_own_run_went_live`,
  `::test_a_reread_keeps_the_adopted_run_of_a_started_milestone`, `::test_a_reread_writes_nothing`,
  `::test_a_misshapen_new_milestone_is_set_aside_and_the_others_join`,
  `::test_a_milestone_with_an_open_outside_blocker_is_set_aside_alone`,
  `::test_a_new_milestone_whose_prefix_clashes_with_a_started_one_is_set_aside`,
  `::test_a_milestone_with_two_blockers_to_stack_on_is_set_aside_alone`,
  `::test_a_foreign_claim_sets_its_milestone_aside_and_the_others_join`,
  `::test_a_dependent_of_a_milestone_set_aside_keeps_its_edge`, `::test_a_cycle_between_milestones_still_raises`,
  `::test_an_unreadable_board_still_raises`,
  `::test_a_dependent_of_a_milestone_set_aside_for_its_prefix_is_set_aside_and_no_claim_is_asked`,
  `::test_a_closed_blocker_root_without_a_prefix_sets_aside_only_the_dependents_that_need_it` (same file);
  `tests/modules/runs/application/services/test_live_board_service.py::test_a_milestone_added_while_another_runs_joins_and_runs`,
  `::test_a_not_started_milestone_canceled_meanwhile_is_never_run`,
  `::test_a_started_milestone_canceled_on_the_board_keeps_its_entry`,
  `::test_a_blocker_set_aside_by_the_reread_holds_its_dependent`,
  `::test_a_running_blocker_closed_on_the_board_holds_its_dependent_until_its_run_ends_done`,
  `::test_with_nothing_running_and_nothing_to_start_the_loop_ends_blocked`,
  `::test_the_reread_runs_off_the_loop_while_a_milestone_runs`, `::test_a_started_milestone_is_dispatched_once`,
  `::test_two_runs_ending_in_one_wake_are_both_recorded_before_the_next_pick`,
  `::test_a_pause_left_pending_when_a_run_ends_is_cancelled_before_the_next_pick`,
  `::test_a_base_exception_ends_the_loop_and_propagates`,
  `::test_a_new_milestone_blocked_by_a_running_one_starts_after_it`,
  `::test_an_edge_removed_meanwhile_lets_the_milestone_start`,
  `::test_a_dependent_of_a_done_blocker_not_merged_stacks_on_its_integrate_branch`,
  `::test_every_milestone_shares_one_semaphore`,
  `::test_a_dependent_of_a_blocker_marked_merged_meanwhile_is_cut_from_the_base_branch`,
  `::test_a_dependent_whose_blocker_did_not_end_done_is_blocked_when_nothing_runs`,
  `::test_an_edge_added_meanwhile_holds_the_dependent_back`,
  `::test_two_dependents_of_one_escalated_blocker_out_of_the_plan_ask_its_landing_once`,
  `::test_a_blocker_that_did_not_end_done_keeps_its_dependent_blocked`,
  `::test_a_claim_by_the_milestones_own_run_at_dispatch_is_an_adoption`,
  `::test_a_misshapen_new_milestone_is_set_aside_and_the_rest_runs`,
  `::test_a_set_aside_is_recorded_once_and_commented_on_its_card`,
  `::test_a_milestone_repaired_meanwhile_joins_at_the_next_pick`,
  `::test_a_foreign_claim_at_a_reread_sets_one_milestone_aside`,
  `::test_a_comment_the_board_refuses_is_dropped_and_the_change_kept`,
  `::test_a_pick_writes_its_comments_before_it_starts_a_milestone`,
  `::test_a_set_aside_milestone_canceled_meanwhile_gets_no_entry`,
  `::test_an_unreadable_board_keeps_the_last_good_plan_and_is_recorded_once`,
  `::test_a_frozen_board_with_nothing_running_ends_blocked_with_the_reason`,
  `::test_a_milestone_whose_own_run_went_live_meanwhile_is_adopted_not_started`,
  `::test_a_dependent_of_an_adopted_milestone_still_waits_for_its_run`,
  `::test_a_milestone_adopted_at_launch_is_waited_for_not_started` (same file);
  `tests/modules/runs/application/logic/test_board_change_comment.py::test_board_change_comment`;
  `tests/modules/runs/application/services/test_board_run_service.py::test_the_live_payload_lists_the_changes_and_the_joined_milestone_last`,
  `::test_engine_without_a_prefix_reader_is_the_fixed_engine`,
  `::test_run_takes_a_milestone_added_while_the_board_runs`,
  `::test_milestones_joined_one_after_another_each_get_a_level_after_the_launch_levels`,
  `::test_a_milestone_that_joins_and_ends_blocked_keeps_its_level` (same file);
  `tests/modules/runs/application/services/test_detach_board_service.py::test_a_detached_board_run_is_live`.
- **Commit.** `cd38da85` `feat(runs): board_plan_diff lists the board-level changes between two board plans`;
  `aca4b9ea` `feat(runs): reread runs the board preflight again, started milestones kept`; `e8f410cb` `feat(runs):
  reread sets an unsound milestone aside alone`; `5e8d29d8` `refactor(runs): move the milestone waits out of
  BoardRunService`; `e4afd5f1` `feat(runs): LiveBoardService re-reads the board at every pick`; `3daeb995`
  `feat(runs): LiveBoardService cancels its running milestones on a BaseException`; `91cae00c` `test(runs):
  LiveBoardService takes edges, base and prefix at each pick and shares one semaphore`; `0c01cb6a` `feat(runs):
  LiveBoardService holds a dependent on a blocker that left the board unlanded`; `b5c6543f` `feat(runs):
  board_change_comment words the card comment of a board change`; `fc1658ea` `feat(runs): a claim by the milestone's
  own run at dispatch is an adoption`; `72db6319` `feat(runs): LiveBoardService records, comments and reports a
  milestone the re-read sets aside`; `f229cd8c` `feat(runs): LiveBoardService freezes on a re-read that raises and
  records it once`; `258344b3` `feat(runs): LiveBoardService waits for a milestone the re-read adopts`; `0034d6fd`
  `feat(runs): BoardRunService.engine runs the live loop when given a prefix reader`; `92c5fdab` `feat(runs): run and
  the detached board run use the live loop`; `b1e90664` `fix(runs): the live board report keeps the launch levels and
  adds a level per joined milestone`; `7447d5e8` `docs: narrow the stale checkpoint to story and milestone runs and
  name every freeze cause`.

## A plan or checkpoint of another card text is not reused

- **`am`.** A plan that holds the validated marker is reused, and a saved checkpoint is continued, whatever the card's
  title and description say now.
- **`unlit`.** `mark_validated` signs a plan with the line `<!-- task-pipeline: card-text <8 hex> -->`, the first 8 hex
  digits of the SHA-256 of the card's title, a NUL and its description (`card_text_digest`). On a fresh walk
  `PlanCheckService.find_validated_plan` keeps a plan of the card only when it holds the validated marker and its
  card-text line matches the card now or it has none; every other plan of the card, an unreadable one included, is
  deleted, and so is every spec of the card that no kept plan shares a name with. `DocsCommitService.commit_documents`,
  `commit_plan` and `commit_spec` stage those deletions in the one documents commit: the paths the `plan_check` answer
  discarded, and every plan or spec of the card that git tracks and the worktree no longer holds, so a deletion an
  earlier `plan_check` made is committed even when a second `plan_check` of a fresh walk discarded nothing. In a story
  or milestone run (`LaneService`), a checkpoint saved for another title or description is not continued: the walk
  starts fresh and the lane records a `warning` notice `stale_checkpoint_dropped` naming the checkpoint's `seq`, the
  card and the differing fields. `unlit resume` of a card run (`TaskResumeService`) still continues the saved
  checkpoint, whatever the card text is now.
- **Differs from.** No recording: no scenario rewords a card between two attempts. The `unlit` pins are
  `tests/modules/workflow/application/logic/test_plan_check.py::test_card_text_digest`,
  `::test_a_mapping_and_an_object_give_the_same_digest`, `::test_card_text_of`, `::test_is_current`,
  `::test_the_suffix_with_a_digest_adds_the_card_text_line_once`, `::test_the_suffix_with_a_digest_is_applied_once`,
  `::test_a_digest_that_is_not_eight_lowercase_hex_is_refused`,
  `::test_card_documents_keeps_the_cards_plans_and_specs_in_listing_order` (same file);
  `tests/modules/workflow/application/services/test_plan_check_service.py::test_mark_validated_writes_the_card_text_line_once`,
  `::test_a_plan_signed_for_another_text_is_discarded_with_its_spec`, `::test_a_draft_never_validated_is_discarded`,
  `::test_a_plan_signed_for_this_text_is_kept_and_skips_to_docs_commit`,
  `::test_a_plan_signed_before_the_digest_is_kept`, `::test_only_this_cards_documents_are_removed`,
  `::test_without_a_worktree_nothing_is_removed`,
  `::test_a_stale_plan_beside_a_current_plan_is_discarded_and_the_current_one_found`,
  `::test_an_unreadable_plan_is_discarded`, `::test_a_worktree_with_no_documents_folders_answers_not_found`,
  `::test_a_folder_named_like_a_plan_is_left_alone`, `::test_a_bad_card_id_raises_before_anything_is_removed`,
  `::test_the_step_is_bound_by_name_with_the_card_details_the_walk_holds`,
  `::test_two_current_plans_of_one_card_are_both_kept_and_the_later_name_found` (same file);
  `tests/modules/workflow/adapters/test_disk_files.py::test_remove_deletes_a_file`,
  `::test_remove_of_a_missing_file_raises` (same file);
  `tests/modules/workflow/application/services/test_docs_commit_service.py::test_discarded_tracked_documents_are_deleted_in_the_documents_commit`,
  `::test_a_discarded_path_the_reset_removed_is_skipped`, `::test_without_discarded_paths_the_commit_is_as_before`,
  `::test_ignored_documents_leave_the_discarded_paths_alone`,
  `::test_an_index_check_that_fails_propagates_before_any_add` (same file);
  `tests/modules/workflow/application/services/test_stale_documents.py::test_a_stale_plan_committed_by_an_earlier_attempt_leaves_a_clean_tree_at_review`,
  `::test_a_stale_spec_with_another_file_name_is_deleted_by_the_commit`,
  `::test_a_deletion_an_earlier_plan_check_made_is_committed_after_a_second_plan_check`,
  `::test_a_flow_without_a_spec_commits_the_deletions_with_the_plan` (same file);
  `tests/modules/workflow/application/services/test_task_declared.py::test_plan_check_skips_forward_to_docs_commit_when_a_plan_exists`,
  `::test_docs_commit_takes_discarded_from_the_plan_check_result` (same file);
  `tests/modules/runs/application/logic/test_checkpoint_card_text.py::test_checkpoint_card_text`,
  `::test_stale_fields` (same file);
  `tests/modules/runs/application/services/test_lane_service.py::test_a_checkpoint_saved_for_another_description_is_not_continued`,
  `::test_a_resume_starts_a_reworded_card_afresh_and_records_why`,
  `::test_a_checkpoint_of_the_same_text_is_continued_as_before`,
  `::test_a_checkpoint_that_holds_no_card_is_continued_as_before` (same file).
- **Commit.** `27e36c6b` `feat(workflow): plan_check.card_text_digest digests a card's title and description`;
  `cd3ec6f9` `feat(workflow): plan_check reads a plan's card-text line and tells a current plan`; `98e1ce8c`
  `feat(workflow): plan_check.marker_suffix signs a plan for a card-text digest once`; `3adbd67f` `feat(workflow):
  Files.remove deletes a file and raises for a missing one`; `91a761e5` `feat(workflow): mark_validated signs a plan
  for the card's title and description`; `c7f205b5` `feat(workflow): plan_check discards the card's stale plans and
  specs on a fresh walk`; `c1151be7` `feat(workflow): discarded_paths reads the paths a plan_check answer discarded`;
  `52407992` `feat(workflow): docs_commit stages the deletions plan_check left in its one documents commit`;
  `16106c11` `test(workflow): on the real git a stale walk leaves a clean tree at review`; `06a31b82` `feat(runs):
  checkpoint_card_text and stale_fields read the card a checkpoint was saved for`; `c5f403cd` `feat(runs): the lane
  drops a checkpoint saved for another card text and records why`; `6fb63d8e` `fix(workflow): docs_commit finds the
  card's deleted documents in git on every call`; `7447d5e8` `docs: narrow the stale checkpoint to story and milestone
  runs and name every freeze cause`; `3361f542` `test(workflow): pin plan_check's card_details on the skip test and
  keep two current plans`.

## A card that shows its note may end with no commit

- **`am`.** A clean branch with zero commits always blocks at `implement` ("implementation produced nothing to
  ship").
- **`unlit`.** A card whose description has exactly one line `Output: note <path>` (`note_path`; a path that starts
  with `/` or has a `..` or `.git` segment is no declaration) declares a note. Both review gates block a dirty tree
  first, whatever the card declares. With zero commits, a note that exists in the worktree, is not empty and that git
  does not track (`git ls-files --error-unmatch` fails) gives the warning `note card: no commit, note at <path>`; a
  note git tracks blocks at `implement` (a file the card did not produce is no note), and so does a missing or empty
  note. When `plan_check` discards a stale plan or spec on a fresh walk, it also deletes the card's note when git does
  not track it, so an earlier attempt's note cannot stand in for this walk's. A card with commits is judged
  by its trailers as any card. The walk's results hold `"note": {"path": "<worktree>/<path>"}`, and the done comment
  names it on the line `note: <absolute path>`. The note stays in the card's worktree.
- **Differs from.** No recording: every recorded card ends with commits. The `unlit` pins are
  `tests/modules/workflow/application/logic/test_note_card.py::test_note_path`;
  `tests/modules/workflow/application/logic/test_gates.py::test_the_note_rule_in_both_review_gates`;
  `tests/modules/workflow/application/services/test_agent_runner.py::test_the_review_gates_get_the_note_read_in_the_worktree`,
  `::test_an_unreadable_note_reads_as_missing_and_nothing_raises`,
  `::test_adopting_a_recorded_review_reads_the_note_again`,
  `::test_the_note_file_says_whether_git_tracks_the_note` (same file);
  `tests/modules/workflow/application/services/test_plan_check_service.py::test_a_stale_walk_removes_an_earlier_attempts_note`;
  `tests/modules/workflow/application/services/test_walk_service.py::test_the_summary_names_the_declared_note`;
  `tests/modules/runs/application/logic/test_comments.py::test_a_done_comment_names_the_note_after_the_commits`;
  `tests/modules/runs/application/services/test_card_run_service.py::test_a_card_run_judges_the_declared_note`,
  `::test_the_done_comment_of_a_note_card_names_the_note`,
  `::test_an_ignored_note_is_still_in_the_worktree_after_the_card_is_done`,
  `::test_a_note_card_cannot_name_a_file_it_did_not_produce` (same file).
- **Commit.** `b63c1929` `feat(workflow): note_path reads the one Output: note line of a card`; `dbc8c0b2`
  `feat(workflow): the review gates pass a present note in place of commits`; `1c711e68` `feat(runs): the done comment
  names the note of a note card`; `62bc2819` `feat(workflow): the review gates get the declared note, read in the
  worktree`; `c7658440` `feat(workflow): the walk's results name the note a card declares`; `020c39c6` `test(runs): a
  note card's run reads its note, warns, and names it in the done comment`; `c16f767f` `test(workflow): an unreadable
  note is a real refused file, not a mocked port`; `3ff41e54` `fix(workflow): a note card's note must be its own
  untracked output`.
