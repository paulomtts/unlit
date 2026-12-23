STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# 9.1 harness: a finished child reports what it used — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A child started by `ChildProcesses.start` / `run_captured` is reaped with `os.wait4`, its CPU seconds and peak RSS are kept on the process, and `DirectLauncher.run_direct` answers an `Outcome` whose new `usage` field carries them with the launch's wall time.

**Architecture:** A new kernel value `ResourceUse` (`unlit/kernel/usage.py`). In `unlit/infra/child_processes.py` a private `subprocess.Popen` subclass `_MeasuredPopen` overrides `_try_wait` to call `os.wait4` and keep `(ru_utime + ru_stime, ru_maxrss)` on a public attribute `usage`; `ChildProcesses.usage(process)` reads it (or `None`), and `run_measured` returns it as a fourth value, with `run_captured` answering the first three. `Outcome` gains `usage: ResourceUse | None = None`, which `DirectLauncher.run_direct` fills from `ChildProcesses.usage` and the already-measured `duration`.

**Tech Stack:** Python 3.13 (`subprocess.Popen._try_wait(self, wait_flags) -> (pid, sts)`), `os.wait4`, pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/9-1-harness-a-finished-af1307bf.md` (copied in full below).

## Global Constraints

- STEP LIMIT (above): run only the test files listed below, plus `uv run ruff check` and `uv run xarch check --strict`. Never `uv run pytest -q -n 4`, never `tests/` or any whole folder.
- The only test command any step runs:
  `uv run pytest -q tests/kernel/test_usage.py tests/modules/harness/adapters/test_direct_launcher.py tests/modules/harness/adapters/test_launchers.py tests/modules/harness/adapters/test_isolating_launcher.py tests/modules/harness/adapters/test_local_process_launcher.py tests/modules/harness/adapters/test_launcher_replay.py tests/modules/harness/adapters/test_subprocess_probe_runner.py tests/modules/workflow/adapters/test_subprocess_command_runner.py tests/modules/workflow/adapters/test_verify_command_replay.py`
  (a step may narrow it to one file or one `::test` id of those files).
- At most about 300 changed lines of code and tests; the card is green on its own.
- `uv run xarch where <path>` before creating a file (already run for `unlit/kernel/usage.py` → part `kernel/`, may import only `kernel/`; test at `tests/kernel/test_usage.py`, unit tier).
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only; every touched docstring states the new contract.
- Tests run real code and fake only the edges (other processes, the clock); no new `Fake*` class. `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` are not edited.
- Nothing under `tests/scenario/`; no workflow digest change; `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile` or `tmp_path`.
- No test asserts on the wall clock; only `wait_until` waits on a deadline. (The `test_no_wall_clock.py` guard flags `x_seconds < literal` / `<=` as a budget; this plan only uses floors `>=` / `>` and `==` against `Ticks` readings, which the guard allows.)
- `run_silently`, `LocalProcessLauncher`, `IsolatingLauncher`, `subprocess_command_runner.py` are not changed.
- Commit message: `feat(harness): a finished agent process reports its CPU seconds and peak memory`, with the `Plan-Hash` trailer the workflow gives for hand commits on a card branch.

## Review Focus

1. **`os.wait4` raises `ChildProcessError`** (SIGCHLD ignored, child auto-reaped): `wait()` must answer exit code 0 like plain `Popen`, never raise, and keep no usage. Pinned by `test_a_child_reaped_elsewhere_exits_zero_with_no_usage` (Task 1, Step 1).
2. **A child reaped only by `poll()`**: CPython's `poll()` uses `waitpid` directly, so the usage must be `None`, not a stale or zero tuple. Pinned by `test_a_process_reaped_without_the_hook_has_no_usage` (extended with a polled `start` child and a still-running child).
3. **`run_measured` on its timeout path**: the usage is read after `kill_tree` reaps through the hook, so it is a tuple and the streams still come back. Pinned by `test_run_measured_still_reports_a_usage_after_a_timeout`.
4. **Non-blocking polls while the child runs** (`wait(timeout)` loops with `WNOHANG`): a `pid == 0` miss must keep nothing and must not break the eventual exit code. Covered by every `run_direct` test with a finite timeout (`wait(timeout=30.0)`), and by `test_a_finished_process_reports_its_cpu_seconds_and_peak_memory` whose child spins 0.2 s while the parent polls.
5. **Stand-in `ChildProcesses` without a kept usage**: `Outcome.usage is None` and the clock read exactly twice. Pinned by the updated stubs in `test_launchers.py` / `test_isolating_launcher.py` (their existing tests use `Ticks(100.0, 107.5)`, which fails on a third read) plus an assert on `outcome.usage is None` in `test_the_direct_launcher_runs_through_the_launcher_call_shape`.

---

## Spec (prepended verbatim)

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

---

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/kernel/usage.py` | create | `ResourceUse`, the frozen value of what a finished process used |
| `unlit/infra/child_processes.py` | modify | `_MeasuredPopen` (`os.wait4` reaping), `ChildProcesses.usage`, `ChildProcesses.run_measured`; `start` and `run_captured` use the subclass |
| `unlit/modules/harness/domain/outcome.py` | modify | `Outcome.usage: ResourceUse \| None = None` |
| `unlit/modules/harness/adapters/direct_launcher.py` | modify | `run_direct` fills `Outcome.usage` |
| `tests/kernel/test_usage.py` | create | unit tests of `ResourceUse` |
| `tests/modules/harness/adapters/test_direct_launcher.py` | modify | real-process tests of the hook, the fallback, `run_measured` |
| `tests/modules/harness/adapters/test_launchers.py` | modify | `StubChildProcesses.usage` answers `None`; one assert on `outcome.usage` |
| `tests/modules/harness/adapters/test_isolating_launcher.py` | modify | `StubChildProcesses.usage` answers `None` |

### Task 1: A finished agent process reports its CPU seconds and peak memory

**Files:**
- Create: `unlit/kernel/usage.py`
- Create: `tests/kernel/test_usage.py`
- Modify: `unlit/infra/child_processes.py` (class docstring at lines 13-14, `start` at 19-47, `run_captured` at 98-140, new `_MeasuredPopen` class and `usage` / `run_measured` methods)
- Modify: `unlit/modules/harness/domain/outcome.py` (whole file, 21 lines)
- Modify: `unlit/modules/harness/adapters/direct_launcher.py` (imports at 1-6, docstring at 27-37, the `return Outcome(...)` at 71-77)
- Modify: `tests/modules/harness/adapters/test_direct_launcher.py` (imports at 1-14, constants after line 42, new tests at the end)
- Modify: `tests/modules/harness/adapters/test_launchers.py` (`StubChildProcesses` at 34-55, `test_the_direct_launcher_runs_through_the_launcher_call_shape` at 74-80)
- Modify: `tests/modules/harness/adapters/test_isolating_launcher.py` (`StubChildProcesses` at 44-65)

**Interfaces:**
- Consumes: nothing from other tasks.
- Produces (card 9.2 relies on these names):
  - `unlit.kernel.usage.ResourceUse(cpu_seconds: float, peak_rss_kb: int, wall_seconds: float)`, frozen dataclass.
  - `ChildProcesses.usage(self, process: object) -> tuple[float, int] | None`
  - `ChildProcesses.run_measured(self, argv: list[str], *, cwd: Path, env: Mapping[str, str], timeout: float, on_spawn: Callable[[subprocess.Popen[str]], None] | None = None) -> tuple[int | None, str, str, tuple[float, int] | None]`
  - `Outcome.usage: ResourceUse | None = None` (last field).

- [ ] **Step 1: Write the failing kernel tests**

Create `tests/kernel/test_usage.py` with exactly:

```python
import dataclasses

import pytest

from unlit.kernel.usage import ResourceUse


def test_resource_use_keeps_its_fields_in_order():
    use = ResourceUse(1.5, 2048, 7.5)

    assert [field.name for field in dataclasses.fields(use)] == ["cpu_seconds", "peak_rss_kb", "wall_seconds"]
    assert (use.cpu_seconds, use.peak_rss_kb, use.wall_seconds) == (1.5, 2048, 7.5)


def test_resource_use_cannot_be_changed():
    use = ResourceUse(cpu_seconds=1.5, peak_rss_kb=2048, wall_seconds=7.5)

    with pytest.raises(dataclasses.FrozenInstanceError):
        use.cpu_seconds = 2.0


def test_equal_resource_uses_are_equal_and_hash_equal():
    one = ResourceUse(1.5, 2048, 7.5)
    other = ResourceUse(cpu_seconds=1.5, peak_rss_kb=2048, wall_seconds=7.5)

    assert (one == other, hash(one) == hash(other), one == ResourceUse(1.5, 2049, 7.5)) == (True, True, False)
```

- [ ] **Step 2: Write the failing launcher tests**

In `tests/modules/harness/adapters/test_direct_launcher.py`:

(a) Replace the import block (lines 1-14) with:

```python
import inspect
import os
import re
import signal
import subprocess
import sys
import typing
from collections.abc import Callable
from pathlib import Path

import pytest

from unlit.infra.child_processes import ChildProcesses
from unlit.kernel.usage import ResourceUse
from unlit.modules.harness.adapters.direct_launcher import DirectLauncher
from unlit.modules.harness.domain.launcher import LauncherFn
```

(b) Directly after the `CHILD_WITH_A_GRANDCHILD = (...)` constant (ends at line 42), add:

```python

SPIN = "import time\nwhile time.process_time() < 0.2:\n    pass\n"

TOUCH_64_MIB_THEN_SPIN = (
    "import time\n"
    "block = bytearray(64 * 1024 * 1024)\n"
    "for at in range(0, len(block), 4096):\n"
    "    block[at] = 1\n"
    "while time.process_time() < 0.2:\n"
    "    pass\n"
)

WAIT_FOR_A_SPINNING_GRANDCHILD = (
    "import subprocess, sys\n"
    f"subprocess.run([sys.executable, '-c', {SPIN!r}], check=True)\n"
)

BOTH_STREAMS = "import sys; print('to stdout'); sys.stderr.write('to stderr\\n')"
```

(The child spins on its own CPU clock, `time.process_time()`, never on the wall clock, inside a string: the test file itself imports no clock.)

(c) Append at the end of the file:

```python


def test_a_finished_process_reports_its_cpu_seconds_and_peak_memory(tmp_path):
    outcome = _launcher(Ticks(100.0, 107.5)).run_direct(
        _python(TOUCH_64_MIB_THEN_SPIN), cwd=tmp_path, timeout=30.0, stdout_path=tmp_path / "stdout.log"
    )

    assert (outcome.exit_code, isinstance(outcome.usage, ResourceUse)) == (0, True)
    assert outcome.usage.cpu_seconds >= 0.1
    assert outcome.usage.peak_rss_kb >= 60000
    assert outcome.usage.wall_seconds == outcome.duration == 7.5


def test_a_process_killed_at_its_timeout_still_has_an_outcome(tmp_path):
    fifo = _fifo(tmp_path)
    spawned: list = []

    outcome = _launcher(Ticks(5.0, 5.25)).run_direct(
        _python(PRINT_THEN_SIGNAL_THEN_SLEEP, str(fifo)),
        cwd=tmp_path, timeout=0.1, stdout_path=tmp_path / "stdout.log", on_spawn=_read_the_ready_byte(fifo, spawned),
    )

    assert (outcome.timed_out, outcome.exit_code, spawned[0].returncode) == (True, None, -signal.SIGKILL)
    assert outcome.usage is None or isinstance(outcome.usage, ResourceUse)


def test_the_usage_counts_a_grandchild_the_child_waited_for(tmp_path):
    outcome = _launcher().run_direct(
        _python(WAIT_FOR_A_SPINNING_GRANDCHILD), cwd=tmp_path, timeout=30.0, stdout_path=tmp_path / "stdout.log"
    )

    assert (outcome.exit_code, outcome.usage is not None) == (0, True)
    assert outcome.usage.cpu_seconds >= 0.1


def test_a_process_reaped_without_the_hook_has_no_usage(tmp_path):
    processes = ChildProcesses()
    plain = subprocess.Popen(_python("pass"), stdout=subprocess.DEVNULL)
    plain.wait()
    polled = processes.start(_python("pass"), cwd=tmp_path, stdout_path=tmp_path / "polled.log")
    os.waitid(os.P_PID, polled.pid, os.WEXITED | os.WNOWAIT)
    polled.poll()
    running = processes.start(_python("import time; time.sleep(30)"), cwd=tmp_path, stdout_path=tmp_path / "running.log")
    try:
        assert [processes.usage(each) for each in (plain, polled, running, RecordingProcess(1))] == [None] * 4
        assert polled.returncode == 0
    finally:
        processes.kill_tree(running)


def test_a_child_reaped_elsewhere_exits_zero_with_no_usage(tmp_path):
    processes = ChildProcesses()
    previous = signal.signal(signal.SIGCHLD, signal.SIG_IGN)
    try:
        process = processes.start(_python("raise SystemExit(3)"), cwd=tmp_path, stdout_path=tmp_path / "stdout.log")
        exit_code = process.wait()
    finally:
        signal.signal(signal.SIGCHLD, previous)

    assert (exit_code, processes.usage(process)) == (0, None)


def test_run_measured_reports_the_usage_with_the_captured_streams(tmp_path):
    processes = ChildProcesses()

    exit_code, stdout, stderr, usage = processes.run_measured(_python(BOTH_STREAMS), cwd=tmp_path, env={}, timeout=30.0)

    assert (exit_code, stdout, stderr) == (0, "to stdout\n", "to stderr\n")
    assert usage is not None and usage[0] >= 0.0 and usage[1] > 0
    assert processes.run_captured(_python(BOTH_STREAMS), cwd=tmp_path, env={}, timeout=30.0) == (
        0, "to stdout\n", "to stderr\n",
    )


def test_run_measured_still_reports_a_usage_after_a_timeout(tmp_path):
    fifo = _fifo(tmp_path)
    spawned: list = []

    exit_code, stdout, _, usage = ChildProcesses().run_measured(
        _python(PRINT_THEN_SIGNAL_THEN_SLEEP, str(fifo)), cwd=tmp_path, env={}, timeout=0.1,
        on_spawn=_read_the_ready_byte(fifo, spawned),
    )

    assert (exit_code, stdout, spawned[0].returncode) == (None, "before the sleep\n", -signal.SIGKILL)
    assert isinstance(usage, tuple)
```

Why these shapes:
- `os.waitid(..., WEXITED | WNOWAIT)` blocks until `polled` has exited without reaping it, so the following `poll()` is the call that reaps it — CPython's `poll()` reaps with `waitpid` directly, never through `_try_wait`, so the usage stays `None`. No wall-clock wait is needed.
- `SIGCHLD` set to `SIG_IGN` makes the kernel reap the child itself, so `os.wait4` raises `ChildProcessError`; plain `Popen` then reports exit 0, and so must the subclass (the real status 3 is lost, as in CPython). The handler is restored in `finally` before any assert.
- The CPU and memory asserts are floors (`>=`), which the `test_no_wall_clock.py` guard allows; `wall_seconds` comes from `Ticks`.

- [ ] **Step 3: Give the two test stubs a `usage` method**

In `tests/modules/harness/adapters/test_launchers.py`, replace the `StubChildProcesses` class (lines 34-55) with:

```python
class StubChildProcesses:
    """Stands in for `ChildProcesses`: `start` records `(argv, cwd, stdout_path)` and returns `process`; `wait` records
    the timeout and answers `0`; `kill_tree` records the process; `usage` answers `None`, as for a process whose use was
    not measured."""

    def __init__(self) -> None:
        self.process = StubProcess()
        self.started: list[tuple[list[str], Path, Path]] = []
        self.waited: list[float] = []
        self.killed: list[StubProcess] = []

    def start(self, argv: list[str], *, cwd: Path, stdout_path: Path) -> StubProcess:
        self.started.append((list(argv), cwd, stdout_path))
        return self.process

    def wait(self, process: StubProcess, timeout: float) -> int:
        self.waited.append(timeout)
        return 0

    def kill_tree(self, process: StubProcess) -> None:
        self.killed.append(process)

    def usage(self, process: StubProcess) -> None:
        return None
```

and in `test_the_direct_launcher_runs_through_the_launcher_call_shape` replace

```python
    assert (outcome.exit_code, outcome.argv) == (0, ["claude", "-p", "hi"])
```

with

```python
    assert (outcome.exit_code, outcome.argv, outcome.usage) == (0, ["claude", "-p", "hi"], None)
```

In `tests/modules/harness/adapters/test_isolating_launcher.py`, replace the `StubChildProcesses` class (lines 44-65) with the identical class shown just above (same docstring, same five methods).

- [ ] **Step 4: Run the tests to see them fail**

Run:
`uv run pytest -q tests/kernel/test_usage.py tests/modules/harness/adapters/test_direct_launcher.py tests/modules/harness/adapters/test_launchers.py tests/modules/harness/adapters/test_isolating_launcher.py`

Expected: `tests/kernel/test_usage.py` and `test_direct_launcher.py` fail at collection with
`ModuleNotFoundError: No module named 'unlit.kernel.usage'`; `test_the_direct_launcher_runs_through_the_launcher_call_shape`
fails with `AttributeError: 'Outcome' object has no attribute 'usage'`. Once Step 5 has created the kernel module, the new
launcher tests fail with that same `AttributeError` (or `'ChildProcesses' object has no attribute 'usage'`) until
Steps 6-8 land.

- [ ] **Step 5: Create `ResourceUse`**

Create `unlit/kernel/usage.py` with exactly:

```python
"""What a finished process used."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ResourceUse:
    """What one finished process used; no field is validated.

    `cpu_seconds` is the user plus system CPU time of the process and of every descendant it waited for;
    `peak_rss_kb` is the peak resident memory, in KiB, of the largest single one of them; `wall_seconds` is the
    elapsed time the caller measured.
    """

    cpu_seconds: float
    peak_rss_kb: int
    wall_seconds: float
```

Run: `uv run pytest -q tests/kernel/test_usage.py`
Expected: 3 passed.

- [ ] **Step 6: Reap through `os.wait4` in `ChildProcesses`**

In `unlit/infra/child_processes.py`:

(a) Directly after the `DRAIN_TIMEOUT` constant and its docstring (line 9), add:

```python


class _MeasuredPopen(subprocess.Popen[Any]):
    """A `Popen` reaped with `os.wait4`: `usage` is `(cpu_seconds, peak_rss_kb)` once a wait has reaped it, else `None`.

    A non-blocking wait that finds it running keeps nothing. When the process was already reaped elsewhere
    (`ChildProcessError`), its exit status is 0, as with `Popen`, and nothing is kept.
    """

    usage: tuple[float, int] | None = None

    def _try_wait(self, wait_flags: int) -> tuple[int, int]:
        try:
            pid, status, used = os.wait4(self.pid, wait_flags)
        except ChildProcessError:
            return self.pid, 0
        if pid != 0:
            self.usage = (used.ru_utime + used.ru_stime, used.ru_maxrss)
        return pid, status
```

(b) Replace the `ChildProcesses` class docstring (lines 13-14) with:

```python
    """Child processes of this one: each started as the leader of a session of its own, waited on with a timeout, and
    killed together with every process it started. A child of `start`, `run_captured` or `run_measured` that a wait
    reaps keeps what it used, read with `usage`."""
```

(c) In `start`, change `return subprocess.Popen(` to `return _MeasuredPopen(` (all arguments unchanged; the return annotation stays `subprocess.Popen[bytes]`), and add this sentence at the end of its docstring, after "...after the (empty) log is created.":

```
        When a wait (`wait`, `communicate` or `kill_tree`) reaps the process, what it used can be read with `usage`.
```

(d) Directly after `kill_tree` (before `run_silently`), add the method:

```python
    def usage(self, process: object) -> tuple[float, int] | None:
        """`(cpu_seconds, peak_rss_kb)` of `process` as the wait that reaped it reported them: the user plus system CPU
        seconds of it and of every descendant it waited for, and the peak resident memory, in KiB, of the largest single
        one of them.

        `None` when no wait recorded one: a process not started by `start`, `run_captured` or `run_measured` (any other
        object included), one not yet reaped, one reaped only by `poll()` or by garbage collection, or one already
        reaped elsewhere.
        """
        return process.usage if isinstance(process, _MeasuredPopen) else None
```

(e) Replace the whole `run_captured` method (lines 98-140) with these two methods:

```python
    def run_captured(
        self,
        argv: list[str],
        *,
        cwd: Path,
        env: Mapping[str, str],
        timeout: float,
        on_spawn: Callable[[subprocess.Popen[str]], None] | None = None,
    ) -> tuple[int | None, str, str]:
        """`(exit_code, stdout, stderr)`: the first three values `run_measured` answers for the same arguments, with
        the same streams, decoding, timeout, exceptions and `on_spawn`."""
        exit_code, stdout, stderr, _ = self.run_measured(argv, cwd=cwd, env=env, timeout=timeout, on_spawn=on_spawn)
        return exit_code, stdout, stderr

    def run_measured(
        self,
        argv: list[str],
        *,
        cwd: Path,
        env: Mapping[str, str],
        timeout: float,
        on_spawn: Callable[[subprocess.Popen[str]], None] | None = None,
    ) -> tuple[int | None, str, str, tuple[float, int] | None]:
        """Run `argv` in `cwd` as the leader of a new session, with no shell, exactly `env` as its environment and stdin
        on the null device, and return `(exit_code, stdout, stderr, usage)`; the exit code is negative when a signal
        ended it.

        Both streams are read to their end as UTF-8, undecodable bytes replaced by U+FFFD, `\\r\\n` and a lone `\\r`
        read as `\\n`. When `timeout` seconds pass before the child ends and both streams close, the child is killed
        together with every process it started that stayed in its group, and what is left of both streams is read for
        at most the drain timeout: a process that left the group and holds a stream open ends the read, both streams are
        then closed and what was read is returned. The exit code is `None`; the child is not reaped before that
        decision, so a child that exited but left a process holding a stream open still has its group killed. Any
        other exception while waiting kills the group and
        propagates. A missing executable, a non-executable file or a missing `cwd` raise the `OSError` of starting it,
        and leave no process. `on_spawn`, when given, is called with the started process before any wait.

        `usage` is what `usage(process)` answers once the child is reaped, on the timeout path after it is killed: a
        `(cpu_seconds, peak_rss_kb)` pair, or `None` when no wait recorded one.
        """
        with _MeasuredPopen(
            argv,
            cwd=cwd,
            env=dict(env),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            encoding="utf-8",
            errors="replace",
            start_new_session=True,
        ) as process:
            try:
                if on_spawn is not None:
                    on_spawn(process)
                stdout, stderr = process.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                self.kill_tree(process)
                stdout, stderr = self._drain(process)
                return None, stdout, stderr, self.usage(process)
            except BaseException:
                self.kill_tree(process)
                raise
            return process.returncode, stdout, stderr, self.usage(process)
```

(`communicate()` without timeout-expiry ends with `wait()`, and `kill_tree` ends with `process.wait()`; both go through `_try_wait`, so the usage is in place before it is read. `run_silently` keeps plain `subprocess.Popen`.)

Run: `uv run pytest -q tests/modules/workflow/adapters/test_subprocess_command_runner.py tests/modules/harness/adapters/test_subprocess_probe_runner.py`
Expected: all pass (behavior of `run_captured` and `start` unchanged).

- [ ] **Step 7: Give `Outcome` its `usage`**

Replace the whole of `unlit/modules/harness/domain/outcome.py` with:

```python
"""What one finished harness process is reported as."""

from dataclasses import dataclass
from pathlib import Path

from unlit.kernel.usage import ResourceUse


@dataclass(frozen=True)
class Outcome:
    """One finished harness process, before anything classifies it.

    `argv` is what ran; `duration` is in seconds; `stdout_path` is the log the process wrote. The launcher that builds
    an `Outcome` sets `exit_code` to `None` exactly when `timed_out` is true, and sets `usage` when the process's use
    could be measured, else `None`; when set, `usage.wall_seconds` equals `duration`. It holds no result payload and no
    log contents.
    """

    argv: list[str]
    exit_code: int | None
    timed_out: bool
    duration: float
    stdout_path: Path
    usage: ResourceUse | None = None
```

- [ ] **Step 8: Fill the usage in `DirectLauncher.run_direct`**

In `unlit/modules/harness/adapters/direct_launcher.py`:

(a) Replace the imports (lines 1-6) with:

```python
import subprocess
from collections.abc import Callable, Mapping
from pathlib import Path

from unlit.infra.child_processes import ChildProcesses
from unlit.kernel.usage import ResourceUse
from unlit.modules.harness.domain.outcome import Outcome
```

(b) In the `run_direct` docstring replace the sentence

```
        `None`; it also inherits the descriptors `pass_fds`.
```

with

```
        `None`; it also inherits the descriptors `pass_fds`. `usage` is the process's measured use, read once it is
        reaped (after the kill when `timeout` passed), with `wall_seconds` equal to `duration`, or `None` when it could
        not be measured.
```

(c) Replace the final block

```python
        timed_out = exit_code is None
        if timed_out:
            self._processes.kill_tree(process)
        return Outcome(
            argv=list(argv),
            exit_code=exit_code,
            timed_out=timed_out,
            duration=self._monotonic() - started,
            stdout_path=stdout_path,
        )
```

with

```python
        timed_out = exit_code is None
        if timed_out:
            self._processes.kill_tree(process)
        duration = self._monotonic() - started
        measured = self._processes.usage(process)
        return Outcome(
            argv=list(argv),
            exit_code=exit_code,
            timed_out=timed_out,
            duration=duration,
            stdout_path=stdout_path,
            usage=None if measured is None else ResourceUse(measured[0], measured[1], duration),
        )
```

(The clock is still read exactly twice; `wall_seconds` reuses `duration`. The exception paths above return before this block and are unchanged.)

- [ ] **Step 9: Run the named tests and both checks**

Run:
`uv run pytest -q tests/kernel/test_usage.py tests/modules/harness/adapters/test_direct_launcher.py tests/modules/harness/adapters/test_launchers.py tests/modules/harness/adapters/test_isolating_launcher.py tests/modules/harness/adapters/test_local_process_launcher.py tests/modules/harness/adapters/test_launcher_replay.py tests/modules/harness/adapters/test_subprocess_probe_runner.py tests/modules/workflow/adapters/test_subprocess_command_runner.py tests/modules/workflow/adapters/test_verify_command_replay.py`
Expected: all pass, the 3 kernel tests and the 7 new launcher tests included.

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: `OK: no violations`. If it reports a violation, follow its `fix:` and `hint:` lines; never loosen the profile or a guard.

Run: `git diff --stat` and confirm the change is well under 300 lines of code and tests.

- [ ] **Step 10: Commit**

```bash
git add unlit/kernel/usage.py unlit/infra/child_processes.py unlit/modules/harness/domain/outcome.py \
  unlit/modules/harness/adapters/direct_launcher.py tests/kernel/test_usage.py \
  tests/modules/harness/adapters/test_direct_launcher.py tests/modules/harness/adapters/test_launchers.py \
  tests/modules/harness/adapters/test_isolating_launcher.py
git commit -m "feat(harness): a finished agent process reports its CPU seconds and peak memory" -m "Plan-Hash: <the value the workflow gives for this card>"
```

(The implement step of the run supplies the exact `Plan-Hash` trailer; use it verbatim.)

---

## Self-review against the spec

- 3.1 `ResourceUse`: Step 5; tests Step 1 (order, frozen, equality/hash). Standard library only.
- 3.2 `ChildProcesses`: `_MeasuredPopen` and `start`/`run_captured` (Step 6 a, c, e); `wait4` reaping, `WNOHANG` miss, `ChildProcessError` (Step 6 a; tests: memory/CPU test, `test_a_child_reaped_elsewhere_exits_zero_with_no_usage`); `poll()`-only reaping gives `None` (`test_a_process_reaped_without_the_hook_has_no_usage`); `usage` (Step 6 d); `run_measured` and its timeout path (Step 6 e; two `run_measured` tests); `run_silently` unchanged; `subprocess_command_runner.py` unchanged.
- 3.3 `Outcome`: Step 7, last field with default `None`; `tests/fakes/scripted_agent.py` positional calls stay valid; re-exports untouched.
- 3.4 `run_direct`: Step 8; clock read twice (existing `Ticks` tests plus the new `Ticks(100.0, 107.5)` test); exception paths unchanged (`test_a_wait_that_raises_kills_the_tree_and_propagates`, `InterruptedWait` needs no `usage`).
- Section 4 error table: every row has a test (rows 1, 2: new tests; row 3: finite-timeout runs; rows 4, 5: timeout tests; row 6: stubs; row 7: existing tests).
- Section 5: both stubs gain `usage` (Step 3).
- Section 7: every named test is written in Steps 1-2 with the assertions the table gives; two extra tests pin Review Focus 1 and 3.
- Section 0/8: plan opens with the STEP LIMIT line; one task; commit message as given.
<!-- task-pipeline: validated -->
