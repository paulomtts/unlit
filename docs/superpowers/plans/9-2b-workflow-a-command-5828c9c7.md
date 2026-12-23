STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# 9.2b workflow: a command reports what it used — design spec

Card `5828c9c7`, second half of plan Task 9.2 (9.2a did the niceness). Parent design:
`docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` on branch `docs/m08-recut-spec` (cited as
"design §N, line L"); parent plan: `docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md` on the same branch
(cited as "plan, line L").

## 0. Step limit rule (read first)

In every step of this card (spec, plan, implement, review) never run the whole suite (no `uv run pytest -q -n 4`) and
never a whole folder such as `tests/` or `tests/modules`: a step has a 30-minute limit and the whole suite with the
run's temp folder on disk does not fit in it. Run only the test files this spec names, plus `uv run ruff check` and
`uv run xarch check --strict`. The run's own verify step runs the full gate after review.

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

The test files this card may run:

- `tests/modules/workflow/adapters/test_subprocess_command_runner.py`
- `tests/modules/workflow/adapters/test_verify_command_replay.py`
- `tests/modules/workflow/domain/test_command_result.py`

## 1. What it delivers

A verification command run through `SubprocessCommandRunner` reports what it used on `CommandResult.usage`: CPU
seconds and peak resident memory as `ChildProcesses.run_measured` reaped them, and the wall seconds the runner measured
with the monotonic clock it was given.

Inherited: "`Outcome` (an agent) and `CommandResult` (a command) gain an optional `usage` (`cpu_seconds`,
`peak_rss_kb`, `wall_seconds`)" and "when it is not called the usage is `None` and nothing is recorded" (design §10,
lines 484-487). Produces list (plan, lines 1062-1064): "`CommandResult.usage: ResourceUse | None = None` (kept by
`timed_out`)" and "it measures the wall time with the `monotonic` it is given and fills `usage`".

## 2. Observable behavior

### 2.1 `CommandResult` (`unlit/modules/workflow/domain/command_result.py`)

- Gains a fourth field, last: `usage: ResourceUse | None = None`, with `ResourceUse` from `unlit/kernel/usage.py`
  (the domain may import `kernel/`; `xarch where` confirms it). Fields in order: `exit_code`, `stdout`, `stderr`,
  `usage`.
- Still frozen and equal by value; `usage` takes part in equality. Every existing three-argument construction
  (`CommandResult(code, out, err)`) keeps working and has `usage is None`.
- `CommandResult.timed_out(seconds, stdout, stderr, usage=None)`: same exit code (`TIMED_OUT_EXIT_CODE`), same stdout
  and same stderr-plus-notice as today, and `usage` exactly as given. With no `usage` argument the result's `usage` is
  `None`: a timed-out result never carries a usage nobody measured.
- The class docstring and the `timed_out` docstring state the new contract (what `usage` is, and that it is `None`
  when nothing was measured).

### 2.2 `SubprocessCommandRunner` (`unlit/modules/workflow/adapters/subprocess_command_runner.py`)

- Constructor gains a last parameter `monotonic: Callable[[], float] = time.monotonic`, after `timeout`, so every
  existing positional caller (`unlit/bootstrap/edges.py:80`, `test_verify_command_replay.py:34,46`, the `_runner`
  helper and `test_a_descendant_that_left_the_group...` in `test_subprocess_command_runner.py`) is unchanged. This
  follows the convention of `unlit/modules/harness/adapters/process_lock.py:60`. `edges.py` keeps the default.
- `run(argv, cwd, env, nice=0)` calls `ChildProcesses.run_measured` (not `run_captured`) with the same argv (niced as
  9.2a does), cwd, environment, timeout and `on_spawn`.
- It reads `monotonic()` exactly once just before `run_measured` and exactly once just after it returns, on both the
  finished and the timed-out path. `wall_seconds` is the second reading minus the first.
- When `run_measured` answers a usage pair `(cpu_seconds, peak_rss_kb)`, `usage` is
  `ResourceUse(cpu_seconds, peak_rss_kb, wall_seconds)`; when it answers `None`, `usage` is `None` (the wall time
  alone is not a usage).
- Finished command: `CommandResult(code, stdout, stderr, usage)`.
- Timed-out command (`code is None`): `CommandResult.timed_out(self._timeout, stdout, stderr, usage)`: it keeps the
  usage measured for the killed child (`kill_tree` reaps it, so `run_measured` answers a pair), and only that.
- Error paths are unchanged: `FileNotFoundError`, `PermissionError`, `NotADirectoryError` from starting the command
  propagate (no result, no usage); a cancelled bridge call still kills the tree and answers the signal's exit code (now
  with the usage of the killed child).
- The class docstring names the `monotonic`; the `run` docstring says the result carries the command's usage, its wall
  seconds measured with that `monotonic`, and `None` when no wait recorded one.

## 3. Tests

All three files are the **unit tier** (`xarch where` names `tests/modules/workflow/adapters/test_subprocess_command_runner.py`
and `tests/modules/workflow/domain/test_command_result.py` as the unit tier of the two touched files). The adapter tests
run real child processes; the only edge faked is the clock, injected as a plain callable such as
`iter([10.0, 12.5]).__next__` (no `Fake*` class). No assertion reads the wall clock.

### 3.1 New tests (in `tests/modules/workflow/adapters/test_subprocess_command_runner.py`)

1. `test_a_command_reports_its_resource_use` — unit, because it pins the adapter's contract with a real child.
   A runner built with `monotonic=iter([10.0, 12.5]).__next__` runs a Python child that burns a little CPU and
   allocates some memory (for example `bytearray(32 * 1024 * 1024)` and a short loop) and exits 0. Asserts: the result
   with `usage` set to `None` equals `CommandResult(0, <expected stdout>, "")`; `usage` is a `ResourceUse`;
   `usage.wall_seconds == 2.5`; `usage.cpu_seconds >= 0`; `usage.peak_rss_kb > 0`.
2. `test_a_timed_out_command_keeps_no_usage_it_does_not_have` — unit, real hung child.
   A runner with `timeout=1.0` and `monotonic=iter([10.0, 11.5]).__next__` runs a child that prints `ready` and sleeps
   30 s. Asserts: the result with `usage` set to `None` equals `CommandResult.timed_out(1.0, "ready\n", "")`; `usage`
   is a `ResourceUse` with `wall_seconds == 1.5`, `cpu_seconds >= 0` and `peak_rss_kb > 0` (the usage of the killed
   child, measured, not invented); and `CommandResult.timed_out(1.0, "ready\n", "").usage is None` (a timed-out result
   given no usage keeps none).

Expected failure before the change: `AttributeError: 'CommandResult' object has no attribute 'usage'`.

### 3.2 Existing tests adapted, meaning kept

Once every run fills `usage`, equality with a three-field `CommandResult` no longer holds, so these assertions compare
the result with `usage` cleared. This keeps exactly what each test proved (exit code and streams) and loosens nothing;
the usage itself is pinned by 3.1.

- `tests/modules/workflow/adapters/test_subprocess_command_runner.py`: add a module-level helper
  `_without_usage(result: CommandResult) -> CommandResult` returning `dataclasses.replace(result, usage=None)`, and
  apply it to the left side of every `== CommandResult(...)` / `== CommandResult.timed_out(...)` assertion on a runner
  result (including `results == [CommandResult.timed_out(2.0, "before\n", "")]` and
  `test_a_timeout_kills_what_the_command_started`). Assertions that read only `.exit_code` stay as they are.
- `tests/modules/workflow/adapters/test_verify_command_replay.py:48`: compare
  `dataclasses.replace(result, usage=None)` with the recorded `CommandResult(...)`. Line 35 reads named fields and stays.
- `tests/modules/workflow/domain/test_command_result.py::test_a_command_result_is_a_frozen_value`: the field list
  becomes `["exit_code", "stdout", "stderr", "usage"]` and the test also asserts `result.usage is None` for a
  three-argument construction. `test_a_timed_out_result_is_red_and_says_so` stays as it is. Add one test asserting
  that `CommandResult.timed_out(2.0, "", "", ResourceUse(1.0, 2, 3.0)).usage == ResourceUse(1.0, 2, 3.0)` (the
  usage is kept by `timed_out`), named `test_a_timed_out_result_keeps_the_usage_it_is_given`.

No test is renamed or removed, so no row of `docs/project/engine-test-map/` changes.

## 4. Constraints inherited

From the card and the plan's Global Constraints (plan, lines 20-42):

- All three gates green before the commit, but in this card's steps run only the files of §0; the verify step runs
  the gate.
- At most about 300 changed lines of code and tests; this change is expected well under 120.
- `uv run xarch where <path>` before creating or moving a file (no file is created or moved here).
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; each touched docstring is updated.
- Tests fake only edges (here: the clock). No new `Fake*` class; `architecture/unlit/unlit.yaml`, the guards and
  `tests/architecture/` are not edited. Nothing under `tests/scenario/`. No workflow digest change. `SCHEMA_VERSION`
  stays 1.
- Temporary files only through `tmp_path`/`tempfile`.
- No test asserts on the wall clock (the injected monotonic is the clock edge).
- Commit message: `feat(workflow): a verification command reports what it used`.

## 5. Out of scope

- Recording a `step_cost` event, `suite_use`, `cost_payload`, `VerifyService` changes, `Outcome.usage`/`ProcessEnd.usage`
  (Task 9.3, design §10 lines 489-496).
- `nice` (9.2a, done): `_niced` and its tests stay as they are.
- The `CommandRunner` port, `FakeCommandRunner`, `verify.py`, `step_runner.py`: unchanged (the port's `run` signature
  and the `CommandResult` it returns are already compatible because `usage` has a default).
- `ChildProcesses` and `ResourceUse` (Task 9.1, done): consumed, not changed.
- `unlit/bootstrap/edges.py`: unchanged; the default `time.monotonic` applies.

---

# 9.2b workflow: a command reports what it used — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A verification command run through `SubprocessCommandRunner` reports its CPU seconds, peak resident memory
and wall seconds on `CommandResult.usage`.

**Architecture:** `CommandResult` (workflow domain) gains a last field `usage: ResourceUse | None = None` (the
`ResourceUse` of `unlit/kernel/usage.py`), kept by `CommandResult.timed_out`. `SubprocessCommandRunner` (workflow
adapter) switches from `ChildProcesses.run_captured` to `ChildProcesses.run_measured`, reads an injected
`monotonic` once before and once after, and builds `ResourceUse(cpu_seconds, peak_rss_kb, wall_seconds)` when
`run_measured` answers a usage pair.

**Tech Stack:** Python 3, frozen dataclasses, pytest, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/9-2b-workflow-a-command-5828c9c7.md` (prepended above, verbatim).

## Global Constraints

- In every step never run the whole suite (`uv run pytest -q -n 4`) nor a whole folder; run only these files:
  `tests/modules/workflow/adapters/test_subprocess_command_runner.py`,
  `tests/modules/workflow/adapters/test_verify_command_replay.py`,
  `tests/modules/workflow/domain/test_command_result.py`, plus `uv run ruff check` and `uv run xarch check --strict`.
- At most about 300 changed lines of code and tests; expected well under 120.
- No file is created or moved.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; each touched docstring is updated.
- Tests fake only edges (here: the clock, as a plain callable such as `iter([10.0, 12.5]).__next__`). No new `Fake*`
  class; `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` are not edited. Nothing under
  `tests/scenario/`. No workflow digest change. `SCHEMA_VERSION` stays 1.
- Temporary files only through `tmp_path`/`tempfile`.
- No test asserts on the wall clock.
- `unlit/bootstrap/edges.py`, the `CommandRunner` port, `FakeCommandRunner`, `verify.py`, `step_runner.py`,
  `ChildProcesses`, `ResourceUse` and `_niced` are not changed.
- Final commit message (Task 2): `feat(workflow): a verification command reports what it used`.

## Review Focus

1. A three-positional-argument `CommandResult(code, out, err)` (every existing caller and `FakeCommandRunner`) keeps
   working and has `usage is None` — pinned in Task 1, `test_a_command_result_is_a_frozen_value`.
2. Two results that differ only in `usage` are not equal (usage takes part in equality, so a recorded result is never
   silently equal to a measured one) — pinned in Task 1, an added assertion in `test_a_command_result_is_a_frozen_value`.
3. The clock is read exactly twice per run, on the finished and the timed-out path: the injected clock is a
   two-value iterator, so a third read raises `StopIteration` and a single read gives a wrong `wall_seconds` —
   pinned in Task 2 by both new tests.
4. A timed-out command keeps the measured usage of the killed child, never an invented one, and a `timed_out` given
   no usage keeps `None` — pinned in Task 2, `test_a_timed_out_command_keeps_no_usage_it_does_not_have`, and in Task 1,
   `test_a_timed_out_result_keeps_the_usage_it_is_given`.
5. Existing positional constructions (`edges.py`'s three arguments, `_runner`'s four, the
   `ChildProcesses(drain_timeout=0.2)` test's four) keep working because `monotonic` is last and defaulted — pinned by
   every existing test in `test_subprocess_command_runner.py` and `test_verify_command_replay.py`, which run through
   those constructions unchanged.

---

### Task 1: `CommandResult` carries an optional usage

**Files:**
- Modify: `unlit/modules/workflow/domain/command_result.py` (whole file, 29 lines)
- Test: `tests/modules/workflow/domain/test_command_result.py`

**Interfaces:**
- Consumes: `ResourceUse(cpu_seconds: float, peak_rss_kb: int, wall_seconds: float)` from `unlit/kernel/usage.py`
  (exists, unchanged).
- Produces: `CommandResult(exit_code: int, stdout: str, stderr: str, usage: ResourceUse | None = None)`;
  `CommandResult.timed_out(seconds: float, stdout: str, stderr: str, usage: ResourceUse | None = None) -> CommandResult`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/workflow/domain/test_command_result.py`, add the import after the existing `command_result` import
line:

```python
from unlit.kernel.usage import ResourceUse
```

The import block becomes (ruff's isort order: `unlit.kernel` before `unlit.modules`):

```python
import dataclasses

import pytest

from unlit.kernel.usage import ResourceUse
from unlit.modules.workflow.domain.command_result import TIMED_OUT_EXIT_CODE, CommandResult
```

Replace `test_a_command_result_is_a_frozen_value` with:

```python
def test_a_command_result_is_a_frozen_value():
    result = CommandResult(2, "out\n", "err\n")
    assert [field.name for field in dataclasses.fields(CommandResult)] == ["exit_code", "stdout", "stderr", "usage"]
    assert (result.exit_code, result.stdout, result.stderr) == (2, "out\n", "err\n")
    assert result.usage is None
    assert result == CommandResult(exit_code=2, stdout="out\n", stderr="err\n")
    assert result != CommandResult(exit_code=0, stdout="out\n", stderr="err\n")
    assert result != CommandResult(2, "out\n", "err\n", ResourceUse(1.0, 2, 3.0))
    with pytest.raises(dataclasses.FrozenInstanceError):
        result.exit_code = 0
```

Leave `NOTICE` and `test_a_timed_out_result_is_red_and_says_so` exactly as they are. Append at the end of the file:

```python
def test_a_timed_out_result_keeps_the_usage_it_is_given():
    assert CommandResult.timed_out(2.0, "", "", ResourceUse(1.0, 2, 3.0)).usage == ResourceUse(1.0, 2, 3.0)
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/workflow/domain/test_command_result.py -q`
Expected: FAIL — `test_a_command_result_is_a_frozen_value` fails on the field list (`["exit_code", "stdout",
"stderr"]` vs the four-name list), and `test_a_timed_out_result_keeps_the_usage_it_is_given` fails with
`TypeError: CommandResult.timed_out() takes 4 positional arguments but 5 were given`. The five
`test_a_timed_out_result_is_red_and_says_so` cases pass.

- [ ] **Step 3: Write the implementation**

Replace the whole of `unlit/modules/workflow/domain/command_result.py` with:

```python
"""The record of a finished command."""

import signal
from dataclasses import dataclass

from unlit.kernel.usage import ResourceUse

TIMED_OUT_EXIT_CODE = -signal.SIGKILL
"""The exit code of a command killed because it ran past its timeout: a kill by `SIGKILL`."""


@dataclass(frozen=True)
class CommandResult:
    """A command that ran to its end: its exit code, its captured streams and what it used.

    Equal by value, `usage` included, and immutable. A non-zero `exit_code` is a value, never an error. `usage` is the
    `ResourceUse` measured for the command, or `None` when nothing was measured.
    """

    exit_code: int
    stdout: str
    stderr: str
    usage: ResourceUse | None = None

    @classmethod
    def timed_out(
        cls, seconds: float, stdout: str, stderr: str, usage: ResourceUse | None = None
    ) -> "CommandResult":
        """A command killed, with everything it started, after `seconds`: exit code `TIMED_OUT_EXIT_CODE`, `stdout` as
        given, `stderr` followed by the line `unlit: timed out after <seconds:g>s; the command and what it started
        were killed`, on a line of its own, and `usage` exactly as given: `None` when no usage is given."""
        separator = "\n" if stderr and not stderr.endswith("\n") else ""
        notice = f"unlit: timed out after {seconds:g}s; the command and what it started were killed\n"
        return cls(TIMED_OUT_EXIT_CODE, stdout, stderr + separator + notice, usage)
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/workflow/domain/test_command_result.py tests/modules/workflow/adapters/test_subprocess_command_runner.py tests/modules/workflow/adapters/test_verify_command_replay.py -q`
Expected: all PASS (the runner still builds three-argument results, so `usage` is `None` everywhere and every
existing equality holds).

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/workflow/domain/command_result.py tests/modules/workflow/domain/test_command_result.py
git commit -m "feat(workflow): a command result carries an optional usage"
```

(If the card's history must hold a single commit with the spec's message, skip this commit and commit both tasks
together at the end of Task 2.)

---

### Task 2: `SubprocessCommandRunner` fills the usage

**Files:**
- Modify: `unlit/modules/workflow/adapters/subprocess_command_runner.py` (imports at lines 1-11, class docstring and
  `__init__` at lines 26-41, `run` at lines 59-82)
- Test: `tests/modules/workflow/adapters/test_subprocess_command_runner.py`
- Test: `tests/modules/workflow/adapters/test_verify_command_replay.py:48`

**Interfaces:**
- Consumes: `CommandResult(exit_code, stdout, stderr, usage=None)` and `CommandResult.timed_out(seconds, stdout,
  stderr, usage=None)` from Task 1; `ChildProcesses.run_measured(argv, *, cwd, env, timeout, on_spawn) ->
  tuple[int | None, str, str, tuple[float, int] | None]` (exists in `unlit/infra/child_processes.py:144`);
  `ResourceUse` from `unlit/kernel/usage.py`.
- Produces: `SubprocessCommandRunner(processes, environment, files, timeout=VERIFY_TIMEOUT, monotonic=time.monotonic)`;
  `run(argv, cwd, env, nice=0) -> CommandResult` whose `usage` is filled.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/workflow/adapters/test_subprocess_command_runner.py`:

1. Add `import dataclasses` to the standard-library imports (alphabetical: after `import asyncio`, before
   `import inspect`), and `from unlit.kernel.usage import ResourceUse` to the project imports (after
   `from unlit.infra.files import LocalFiles`, before the `unlit.modules...` imports). The import block becomes:

```python
import asyncio
import dataclasses
import inspect
import json
import os
import select
import shutil
import signal
import sys
import threading

import pytest

from unlit.infra.child_processes import ChildProcesses
from unlit.infra.files import LocalFiles
from unlit.kernel.usage import ResourceUse
from unlit.modules.workflow.adapters.subprocess_command_runner import VERIFY_TIMEOUT, SubprocessCommandRunner
from unlit.modules.workflow.adapters.thread_bridge import ThreadBridge
from unlit.modules.workflow.domain.command_result import CommandResult
```

2. Add these constants after `EXITING_UNDER_A_GRANDCHILD` (before `def _python`):

```python
BURNING = (
    "block = bytearray(32 * 1024 * 1024)\n"
    "total = sum(range(200000))\n"
    "print(len(block), total)\n"
)

HANGING = "import time\nprint('ready', flush=True)\ntime.sleep(30)\n"
```

3. Add the helper after `_runner`:

```python
def _without_usage(result: CommandResult) -> CommandResult:
    return dataclasses.replace(result, usage=None)
```

4. Add the two new tests right after `test_the_exit_code_and_both_streams_are_returned`:

```python
def test_a_command_reports_its_resource_use(tmp_path):
    runner = SubprocessCommandRunner(ChildProcesses(), PARENT, LocalFiles(), monotonic=iter([10.0, 12.5]).__next__)
    result = runner.run(_python(BURNING), str(tmp_path), None)
    assert _without_usage(result) == CommandResult(0, f"{32 * 1024 * 1024} {sum(range(200000))}\n", "")
    assert isinstance(result.usage, ResourceUse)
    assert result.usage.wall_seconds == 2.5
    assert result.usage.cpu_seconds >= 0
    assert result.usage.peak_rss_kb > 0


def test_a_timed_out_command_keeps_no_usage_it_does_not_have(tmp_path):
    runner = SubprocessCommandRunner(
        ChildProcesses(), PARENT, LocalFiles(), timeout=1.0, monotonic=iter([10.0, 11.5]).__next__
    )
    result = runner.run(_python(HANGING), str(tmp_path), None)
    assert _without_usage(result) == CommandResult.timed_out(1.0, "ready\n", "")
    assert isinstance(result.usage, ResourceUse)
    assert result.usage.wall_seconds == 1.5
    assert result.usage.cpu_seconds >= 0
    assert result.usage.peak_rss_kb > 0
    assert CommandResult.timed_out(1.0, "ready\n", "").usage is None
```

(The clock is a two-value iterator: a third read inside `run` raises `StopIteration`, so these tests also pin that the
clock is read exactly twice.)

5. Wrap the left side of every runner-result equality in `_without_usage`. The exact replacements, in file order:

`test_the_exit_code_and_both_streams_are_returned`:

```python
    assert _without_usage(_runner().run(_python(code), str(tmp_path), None)) == CommandResult(3, "out\n", "err\n")
```

`test_the_command_runs_in_its_cwd`:

```python
    assert _without_usage(result) == CommandResult(0, f"{LocalFiles().real_path(tmp_path)}\n", "")
```

`test_undecodable_output_is_replaced`:

```python
    assert _without_usage(result) == CommandResult(0, "ok � done\n", "")
```

`test_crlf_output_reads_as_newlines`:

```python
    assert _without_usage(result) == CommandResult(0, "one\ntwo\nthree\n", "")
```

`test_a_signal_kill_is_a_negative_code`:

```python
    assert _without_usage(result) == CommandResult(-signal.SIGKILL, "", "")
```

`test_shell_metacharacters_are_argv_words`:

```python
    assert _without_usage(result) == CommandResult(0, f"[';', 'touch', '{marker}']\n", "")
```

`test_a_command_runs_under_nice_and_is_reported_as_written`:

```python
    assert _without_usage(result) == CommandResult(0, RAISED, "")
```

`test_without_nice_on_the_path_the_command_runs_as_it_is`:

```python
    assert _without_usage(result) == CommandResult(0, OWN, "")
```

`test_a_niceness_of_zero_runs_the_command_as_it_is`:

```python
    assert _without_usage(result) == CommandResult(0, OWN, "")
```

`test_an_overlay_path_without_nice_still_starts_the_command`:

```python
    assert _without_usage(result) == CommandResult(0, RAISED, "")
```

`test_the_child_environment`:

```python
    assert _without_usage(result) == CommandResult(0, json.dumps(seen) + "\n", "")
```

`test_a_timeout_kills_what_the_command_started`:

```python
    assert _without_usage(result) == CommandResult.timed_out(2.0, stdout, "")
```

`test_a_descendant_that_left_the_group_and_holds_the_streams_does_not_block_the_timeout` (last line):

```python
    assert [_without_usage(result) for result in results] == [CommandResult.timed_out(2.0, "before\n", "")]
```

Leave unchanged: assertions that read only `.exit_code` (`test_stdin_is_at_eof`,
`test_the_command_runs_in_a_session_of_its_own`, `test_cancelling_the_call_that_runs_a_command_kills_what_the_command_started`),
`test_the_parent_environment_is_never_changed` (reads `.stdout`), `test_the_default_timeout_is_an_hour`,
`test_a_command_that_cannot_start_raises`, `test_a_missing_bare_program_still_raises_under_nice`, `test_is_directory`,
`test_resolves`, `_niced`-related constants.

In `tests/modules/workflow/adapters/test_verify_command_replay.py`, add `import dataclasses` as the first standard
import (before `import os`), and replace line 48:

```python
    assert result == CommandResult(run.exit_code, expand(run.stdout, masks), expand(run.stderr, masks))
```

with:

```python
    assert dataclasses.replace(result, usage=None) == CommandResult(run.exit_code, expand(run.stdout, masks), expand(run.stderr, masks))
```

Line 35 (reads named fields) stays.

- [ ] **Step 2: Run the new tests to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/workflow/adapters/test_subprocess_command_runner.py -q -k "reports_its_resource_use or keeps_no_usage"`
Expected: FAIL. `test_a_command_reports_its_resource_use` fails with `TypeError: SubprocessCommandRunner.__init__()
got an unexpected keyword argument 'monotonic'` (with Task 1 not yet done it would be `AttributeError:
'CommandResult' object has no attribute 'usage'`); the timed-out test fails the same way.

- [ ] **Step 3: Write the implementation**

In `unlit/modules/workflow/adapters/subprocess_command_runner.py`:

Imports (lines 1-11) become:

```python
import os
import shutil
import subprocess
import time
from collections.abc import Callable, Mapping
from pathlib import Path

from unlit.infra.child_processes import ChildProcesses
from unlit.infra.files import LocalFiles
from unlit.kernel.usage import ResourceUse
from unlit.modules.workflow.adapters.thread_bridge import ThreadBridge
from unlit.modules.workflow.domain.child_environment import ChildEnvironment
from unlit.modules.workflow.domain.command_result import CommandResult
```

Class docstring and `__init__` become:

```python
class SubprocessCommandRunner:
    """Runs a verification command as a real child process in a session of its own, under a copy of `environment` (the
    parent environment every child is given), for at most `timeout` seconds, and measures its wall seconds with
    `monotonic`."""

    def __init__(
        self,
        processes: ChildProcesses,
        environment: Mapping[str, str],
        files: LocalFiles,
        timeout: float = VERIFY_TIMEOUT,
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        self._processes = processes
        self._environment = ChildEnvironment(environment)
        self._path = environment.get("PATH", os.defpath)
        self._files = files
        self._timeout = timeout
        self._monotonic = monotonic
```

`run` becomes (docstring extended by the last two sentences; body switched to `run_measured`):

```python
    def run(self, argv: list[str], cwd: str, env: Mapping[str, str] | None, nice: int = 0) -> CommandResult:
        """Run `argv` in `cwd` with no shell, under the parent environment less any inherited `UNLIT_RUN_ID` and
        `UNLIT_CARD_ID`, with `env` laid over it, and return its `CommandResult`. With `nice` above 0, `nice` found on
        the environment's `PATH` (else `os.defpath`) and the command's program found as it will be started (a name on
        the child's `PATH`, a path as a file under `cwd`), the child is that `nice`, by its absolute path, with
        `-n <nice>` before `argv`; otherwise it is `argv` as given. The result never names `nice`. A command still
        running after the timeout is killed with everything it started and answered with `CommandResult.timed_out`.
        `FileNotFoundError`, `PermissionError` or `NotADirectoryError` propagates when it cannot be started. Called
        inside a bridge call, the command is attached to the call's `LaunchHandle`: cancelling the call kills the
        command and everything it started, and a command started after the cancel is killed at once; it then answers
        the signal's exit code. The result, timed out or not, carries the command's usage: its CPU seconds and peak
        resident memory as reaped, and its wall seconds measured with `monotonic` around the run; it is `None` when no
        wait recorded one."""
        handle = ThreadBridge.current_handle()

        def attach(process: subprocess.Popen[str]) -> None:
            if handle is not None:
                handle.attach(_TreeKill(self._processes, process))

        child = self._environment.with_overlay(env)
        argv = self._niced(argv, cwd, child, nice)
        started = self._monotonic()
        code, stdout, stderr, measured = self._processes.run_measured(
            argv, cwd=Path(cwd), env=child, timeout=self._timeout, on_spawn=attach
        )
        wall_seconds = self._monotonic() - started
        usage = ResourceUse(measured[0], measured[1], wall_seconds) if measured is not None else None
        if code is None:
            return CommandResult.timed_out(self._timeout, stdout, stderr, usage)
        return CommandResult(code, stdout, stderr, usage)
```

Notes for the implementer:
- `self._niced(...)` is computed before the first clock read, so the clock reading brackets only the child's run.
  `_niced` itself is not changed.
- When `run_measured` raises (`FileNotFoundError`, `PermissionError`, `NotADirectoryError`), the exception propagates
  before the second clock read; no result is built.
- `unlit/bootstrap/edges.py` is not touched: it keeps the default `time.monotonic`.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/workflow/adapters/test_subprocess_command_runner.py tests/modules/workflow/adapters/test_verify_command_replay.py tests/modules/workflow/domain/test_command_result.py -q`
Expected: all PASS.

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean. (If ruff reports an unsorted import block, run `uv run ruff check --fix` on the two test files
and re-run.)

Check the size: `git diff --stat HEAD~1` (or `git diff --stat` before committing) stays well under 300 changed lines.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/workflow/adapters/subprocess_command_runner.py tests/modules/workflow/adapters/test_subprocess_command_runner.py tests/modules/workflow/adapters/test_verify_command_replay.py
git commit -m "feat(workflow): a verification command reports what it used"
```

---

## Self-review against the spec

- §0 step limit: first line of this plan; every run command names only the three files, ruff and xarch.
- §2.1 `CommandResult`: fourth field last, default `None`, equality includes it, `timed_out(..., usage=None)` keeps
  it, docstrings updated — Task 1 Step 3; tests Task 1 Step 1.
- §2.2 runner: `monotonic` last param with `time.monotonic` default, `run_measured`, two clock reads on both paths,
  `ResourceUse` or `None`, `timed_out` with usage, error paths unchanged, docstrings updated — Task 2 Step 3.
- §3.1 new tests 1 and 2 — Task 2 Step 1, item 4, with the spec's exact names, clocks and assertions.
- §3.2 adaptations: `_without_usage` helper and every runner-result equality wrapped (13 sites listed);
  `test_verify_command_replay.py:48`; `test_command_result.py` field list, `usage is None`, and
  `test_a_timed_out_result_keeps_the_usage_it_is_given` — Task 1 Step 1 and Task 2 Step 1.
- §4 constraints: Global Constraints. §5 out of scope: nothing in it is touched.
- No test renamed or removed; no engine-test-map row changes.
<!-- task-pipeline: validated -->
