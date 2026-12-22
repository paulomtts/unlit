# 9.1 harness: a finished child reports what it used — design

## 0. Step limit (read first)

In every step of this card (spec, plan, implement, review) never run the whole suite (no `uv run pytest -q -n 4`) and
never a whole folder such as `tests/` or `tests/modules/`: a step has a 30-minute limit, and the whole suite with the
run's temp folder on disk does not fit in it. Run only the test files this spec names (section 7), plus
`uv run ruff check` and `uv run xarch check --strict`. The run's own verify step runs the full gate after review; the
reviewer does not run the suite either.

The plan written from this spec must open with this exact first line:

`STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.`

Implement and review obey that line even where a methodology text says to run the project's whole suite.

## 1. What it delivers

A child process started through `ChildProcesses.start` or `ChildProcesses.run_captured` is reaped with `os.wait4`,
and the CPU seconds and peak resident memory that reaping reports are kept on the process. An agent launch through
`DirectLauncher.run_direct` answers an `Outcome` whose new field `usage` carries them, with the launch's wall time.

Parent design: `docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` on branch
`docs/m08-recut-spec` (read with `git show docs/m08-recut-spec:<path>`), section 10 "What a step costs", paragraph
**Measured** (lines 482-487), and section 13, open question 5 (line 555). Parent plan:
`docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`, Task 9.1 (lines 1022-1047).

## 2. Inherited constraints

- `wait4` reports the child's use and that of every descendant it waited for: CPU seconds are `ru_utime + ru_stime`,
  memory is `ru_maxrss`, the peak of the largest single process (parent spec section 10, lines 482-484).
- `ChildProcesses` starts its children as a `Popen` subclass whose reaping call is `os.wait4`; the hook overrides one
  private method of `Popen`, `_try_wait` (section 10, lines 484-486).
- `Outcome` gains an optional `usage` with `cpu_seconds`, `peak_rss_kb`, `wall_seconds` (section 10, lines 485-486).
- When the hook is not called, the usage is `None` and nothing is recorded; a real-process test pins the hook
  (section 10, lines 486-487; section 13 q5, line 555: "pinned by a real-process test, with `usage = None` as the
  fallback").
- cgroups and any measurement that needs them are out of scope (section 14, line 572).
- Global constraints of the parent plan (lines 20-42), those that bind this card:
  - at most about 300 changed lines of code and tests; the card is green on its own;
  - `uv run xarch where <path>` before creating a file;
  - no `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract only, and every
    touched docstring states the new contract;
  - tests run real code and fake only the edges (other processes, the clock); no new `Fake*` class;
    `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` are not edited;
  - nothing under `tests/scenario/`; no workflow digest change; `SCHEMA_VERSION` stays 1;
  - temporary files only through `tempfile` or `tmp_path`;
  - a renamed or removed test updates its rows in `docs/project/engine-test-map/` (none is planned here);
  - no test asserts on the wall clock; only `wait_until` waits on a deadline.

## 3. Observable behavior

### 3.1 `ResourceUse` (new, `unlit/kernel/usage.py`)

- A frozen dataclass `ResourceUse(cpu_seconds: float, peak_rss_kb: int, wall_seconds: float)`, fields in that order.
- Assigning a field raises `dataclasses.FrozenInstanceError`. Two values with equal fields are equal and hash equal.
- It does no validation and imports only the standard library (`kernel/` may import only `kernel/`; `xarch where`
  says unit tier).
- Its docstring states: `cpu_seconds` is user plus system CPU time of the process and every descendant it waited
  for; `peak_rss_kb` is the peak resident memory, in KiB, of the largest single one of them; `wall_seconds` is the
  elapsed time the caller measured.

### 3.2 `ChildProcesses` (`unlit/infra/child_processes.py`)

- `start` and `run_captured` start their child as a private `Popen` subclass. Every call signature, return type
  annotation (`subprocess.Popen[bytes]`, `subprocess.Popen[str]` for `on_spawn`) and documented behavior they have
  today is unchanged. `run_silently` keeps a plain `Popen` (out of scope).
- The subclass's reaping step is `os.wait4(pid, flags)`. When that call reaps the child, the process keeps
  `(ru_utime + ru_stime, ru_maxrss)` as its usage. A non-blocking poll that finds the child still running records
  nothing and behaves as today. When `os.wait4` raises `ChildProcessError` (the child was reaped elsewhere), the
  process behaves as plain `Popen` does (exit status 0) and keeps no usage.
- Every path that waits — `wait()`, `wait(timeout)`, `communicate()`, `communicate(timeout)`, and `kill_tree`'s own
  `wait()` after a kill — goes through the hook, so a child reaped by any of them has a usage. `Popen.poll()` and
  `Popen.__del__` reap without the hook: a child reaped only by them has no usage. This is the known soft spot, and
  the code does not reap through `poll()`.
- `ChildProcesses.usage(process) -> tuple[float, int] | None`: the `(cpu_seconds, peak_rss_kb)` kept on `process`, or
  `None` when the hook did not record one, including for a plain `Popen`, a process not yet reaped, or any object
  without a kept usage.
- `ChildProcesses.run_measured(argv, *, cwd, env, timeout, on_spawn=None) -> tuple[int | None, str, str,
  tuple[float, int] | None]`: everything `run_captured` documents today (streams, decoding, timeout kill and drain,
  `None` exit code on timeout, exceptions, `on_spawn`), plus a fourth value, the usage read after the child is
  reaped. On the timeout path it is read after `kill_tree` (which reaps), so it is normally a value; it is `None`
  only when the hook recorded nothing.
- `run_captured` answers the first three values of `run_measured` with identical semantics. Its only caller
  (`unlit/modules/workflow/adapters/subprocess_command_runner.py:72`) is not changed.

### 3.3 `Outcome` (`unlit/modules/harness/domain/outcome.py`)

- Gains `usage: ResourceUse | None = None` as the last field, so the existing positional
  `Outcome(argv, exit_code, timed_out, duration, stdout_path)` calls (`tests/fakes/scripted_agent.py`) stay valid and
  answer `usage is None`.
- Its docstring states: the launcher sets `usage` when the process's use could be measured, else `None`; when set,
  `usage.wall_seconds` equals `duration`.
- `Outcome` stays re-exported unchanged by `harness/domain/published.py` and `contract/results.py`.

### 3.4 `DirectLauncher.run_direct` (`unlit/modules/harness/adapters/direct_launcher.py`)

- After the wait, and on the timeout path after `kill_tree`, it asks `ChildProcesses.usage(process)`. A tuple
  `(cpu, rss)` becomes `ResourceUse(cpu_seconds=cpu, peak_rss_kb=rss, wall_seconds=duration)`; `None` stays `None`.
- `duration` is still the second clock reading minus the first, and the clock is read exactly twice: `wall_seconds`
  reuses the same `duration`. (The `Ticks` clocks of the existing tests fail on a third read.)
- The refusals, `on_spawn`, the kill on an exception or on an interrupted wait, and `timed_out` / `exit_code` are
  unchanged. An exception path propagates as today and builds no `Outcome`.
- The docstring adds: `usage` is the process's measured use with `wall_seconds` equal to `duration`, or `None` when
  it could not be measured.

## 4. Error paths

| Condition | Behavior |
|---|---|
| `os.wait4` raises `ChildProcessError` | exit status 0 as in plain `Popen`; usage `None`; `Outcome.usage is None` |
| Child reaped by `poll()` / `__del__` only | usage `None` |
| Non-blocking poll while the child runs | nothing kept; waiting continues as today |
| Timeout in `run_direct` | killed and reaped by `kill_tree`; `timed_out` true, `exit_code` `None`, `usage` a `ResourceUse` or `None` |
| Timeout in `run_measured` | `(None, stdout, stderr, usage)` with the usage read after `kill_tree` |
| A stand-in `ChildProcesses` with no kept usage | `usage(process)` gives `None`, so `Outcome.usage is None` |
| Exception during `on_spawn` or the wait | killed, error propagates; no `Outcome` (unchanged) |

## 5. Existing tests that must stay green

Two test stubs stand in for `ChildProcesses` with no `usage` method: `StubChildProcesses` in
`tests/modules/harness/adapters/test_launchers.py:34` and in `tests/modules/harness/adapters/test_isolating_launcher.py:44`.
Each gains a method `usage(self, process) -> None` answering `None` (and its docstring says so). This edits existing
stubs; it adds no `Fake*` class. `InterruptedWait` in `test_direct_launcher.py` raises in `wait`, so `usage` is never
reached and it needs no change.

## 6. Out of scope

- Commands of a suite, `nice`, and `CommandResult.usage`: card 9.2 (parent plan Task 9.2, which consumes
  `run_measured` and `ResourceUse` from this card).
- Recording a `step_cost` event and reading step costs: card 9.3 and Story 1.
- `run_silently`, `LocalProcessLauncher`, `IsolatingLauncher` (it delegates to `DirectLauncher` and gains the usage
  without change).
- cgroups, `/proc` sampling, or any wrapper process around a step (parent spec 13 q5 alternative, not taken).
- Any change to `tests/scenario/`, the profile, the guards, `tests/architecture/`, a workflow digest or
  `SCHEMA_VERSION`.

## 7. Tests that prove it

All new tests run real code; the only stand-in is the `Ticks` clock (an edge). None asserts on the wall clock: CPU
seconds and resident memory are reported by the kernel, and `wall_seconds` comes from the fake clock.

| Test | File | Tier and why |
|---|---|---|
| `test_resource_use_keeps_its_fields_in_order` | `tests/kernel/test_usage.py` | unit: a pure kernel value, no I/O |
| `test_resource_use_cannot_be_changed` (assignment raises `FrozenInstanceError`) | `tests/kernel/test_usage.py` | unit: same |
| `test_equal_resource_uses_are_equal_and_hash_equal` | `tests/kernel/test_usage.py` | unit: same |
| `test_a_finished_process_reports_its_cpu_seconds_and_peak_memory` | `tests/modules/harness/adapters/test_direct_launcher.py` | adapter: a real `sys.executable -c` child that touches a 64 MiB `bytearray` page by page and spins until `time.process_time() >= 0.2` (CPU, not a sleep); asserts `usage.cpu_seconds >= 0.1`, `usage.peak_rss_kb >= 60000`, `usage.wall_seconds == 7.5` (from `Ticks(100.0, 107.5)`). It pins the private `_try_wait` hook against the real kernel, which only a real process can do |
| `test_a_process_killed_at_its_timeout_still_has_an_outcome` | same file | adapter: a real child that sleeps, `timeout=0.1`; asserts `timed_out`, `exit_code is None`, and `usage is None or isinstance(usage, ResourceUse)`; uses the file's ready-byte FIFO pattern (as `test_a_timeout_kills_the_child_and_returns_a_value`) so the kill happens after the child is running |
| `test_the_usage_counts_a_grandchild_the_child_waited_for` | same file | adapter: a real child that only `subprocess.run`s a grandchild spinning until `time.process_time() >= 0.2`; asserts the outcome's `usage.cpu_seconds >= 0.1`, which only holds if `wait4` counts the waited-for descendant |
| `test_a_process_reaped_without_the_hook_has_no_usage` | same file | adapter: `ChildProcesses().usage(p)` is `None` for a real plain `subprocess.Popen` that was waited for, and for a stub object; pins the `None` fallback of section 13 q5 |
| `test_run_measured_reports_the_usage_with_the_captured_streams` | same file | adapter: `ChildProcesses().run_measured` of a real child printing to both streams answers `(0, out, err, (cpu, rss))` with `cpu >= 0.0` and `rss > 0`, and `run_captured` of the same argv answers the first three |

Fails first with: `AttributeError: 'Outcome' object has no attribute 'usage'` (the launcher tests) and
`ModuleNotFoundError: No module named 'unlit.kernel.usage'` (the kernel tests).

Test files a step may run (and only these), with `uv run ruff check` and `uv run xarch check --strict`:

```
uv run pytest -q tests/kernel/test_usage.py tests/modules/harness/adapters/test_direct_launcher.py \
  tests/modules/harness/adapters/test_launchers.py tests/modules/harness/adapters/test_isolating_launcher.py \
  tests/modules/harness/adapters/test_local_process_launcher.py tests/modules/harness/adapters/test_launcher_replay.py \
  tests/modules/harness/adapters/test_subprocess_probe_runner.py \
  tests/modules/workflow/adapters/test_subprocess_command_runner.py \
  tests/modules/workflow/adapters/test_verify_command_replay.py
```

## 8. Handoff to the planner

- One task; the plan opens with the STEP LIMIT line of section 0.
- Steps: write the named tests, see them fail as stated, implement, run the named tests and the two checks, commit
  with `feat(harness): a finished agent process reports its CPU seconds and peak memory`. Hand commits on a card
  branch carry the `Plan-Hash` trailer the workflow gives.
- Python is 3.13: `Popen._try_wait(self, wait_flags)` returns `(pid, sts)`; on `ChildProcessError` CPython returns
  `(self.pid, 0)`. The override must keep both behaviors and return `(pid, sts)` from `os.wait4`'s first two values.
  A `WNOHANG` miss is `pid == 0`; keep nothing then.
- Expected size: well under 300 lines.
