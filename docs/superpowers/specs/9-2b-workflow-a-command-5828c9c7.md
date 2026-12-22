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
