STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# 9.2a workflow: verification commands run under nice — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A verification suite's commands start as `<abs nice> -n <gate_nice> <argv...>` when a niceness above 0 applies and `nice` is on the runner's `PATH`; the niceness is the repository's `[resources] gate_nice`, else the machine's, else none.

**Architecture:** The resources view gains a `"gate_nice"` key (Task 1). The `CommandRunner` port and `SubprocessCommandRunner` take `nice: int = 0` and add the prefix inside the adapter only (Task 2). `VerifyService.run_suite` / `run_commands` take a keyword-only `nice` and pass it to every `run` (Task 3). The `StepSlots` port, `SlotWaitService` and `ResourcesStepSlots` answer the machine's niceness from one `ShowResources` (Task 4). `StepRunnerService` binds the engine value under the parameter `nice` (repository value from `StepSettings.gate_nice`, else the machine's), and `WalkService` forwards `caps.gate_nice` (Task 5).

**Tech Stack:** Python 3.13, `shutil.which`, `os.nice`, pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/9-2a-workflow-c19a8896.md` (prepended verbatim below).

## Global Constraints

- STEP LIMIT (first line): never `uv run pytest -q -n 4`, never `tests/` or any whole folder. Each step runs only the test file or `::test` id it names, plus `uv run ruff check` and `uv run xarch check --strict`. Prefix every pytest call with `timeout 600`.
- The files any step may run (one at a time or together):
  `tests/modules/resources/application/logic/test_resources_view.py`, `tests/modules/resources/application/test_show_resources.py`, `tests/modules/workflow/adapters/test_subprocess_command_runner.py`, `tests/modules/workflow/application/services/test_verify.py`, `tests/modules/workflow/adapters/test_resources_step_slots.py`, `tests/modules/workflow/application/services/test_step_runner.py`, `tests/modules/workflow/application/test_verify_suite.py`, and the single test id `tests/modules/workflow/application/test_walk_task.py::test_a_repository_with_gate_nice_runs_its_suite_at_that_niceness`.
- At most about 300 changed lines of code and tests; over 300 means stop and report, not grow. Expected 220-280.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only; each touched docstring is updated to the new contract (`CommandRunner.run`, `SubprocessCommandRunner.run`, `run_suite`, `run_commands`, `StepSettings`, `StepSlots`, `SlotWaitService`, `ResourcesStepSlots`, `resources_view`, `GovernorService.view`, `FakeCommandRunner`).
- No new file in `unlit/`. No new `Fake*` class. `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` are not edited. Nothing under `tests/scenario/`; no workflow digest change; `SCHEMA_VERSION` stays 1.
- `unlit/modules/workflow/domain/command_result.py`, `check_service.py` and `unlit/bootstrap/app.py` are not touched.
- Temporary files only through `tmp_path` or the sandbox of `tests/fakes/edges.py`.
- No test asserts on the wall clock.
- No test is renamed or removed, so `docs/project/engine-test-map/` does not change.
- The last commit's message is `feat(workflow): verification commands run under nice`.

## Review Focus

1. **A program that cannot be found, run with `nice > 0`.** Today `Popen` raises `FileNotFoundError` and the suite answers `VerifyError` / `SuiteUnrunnable("could not run …")`. With a bare `nice` prefix, `nice` itself would start, print `nice: 'x': No such file or directory` and exit 127: a red row whose output names `nice`, breaking spec 2.1 ("the `CommandResult` … never names `nice`") and the error path. The plan therefore adds the prefix only when the command's own program also resolves on the child's `PATH` (the overlaid environment's, as `Popen` looks it up) or, for a path, as a file under `cwd`; otherwise the command runs as written and the start error is raised as today. Pinned in Task 2 by `test_a_command_that_cannot_start_raises` run at `nice` 0 and 10, and `test_a_missing_bare_program_still_raises_under_nice`. This narrows spec 2.1's prefix rule by one condition; it is stated in Task 2 and in the self-review.
2. **An overlay `env` that replaces `PATH` with one holding no `nice`.** The command must still start under nice (nice is started by its absolute path). Pinned in Task 2 by `test_an_overlay_path_without_nice_still_starts_the_command`.
3. **The gate itself running niced.** Adapter tests compare with `min(19, os.nice(0) + 10)` of the test process, never a hard `10`. Pinned in Task 2 (the `RAISED` and `OWN` constants).
4. **A walk whose repository sets `gate_nice` but `WalkService` forgets to forward it.** Every step-runner test builds `StepSettings` by hand, so only a walk proves the forward. Pinned in Task 5 by `test_a_repository_with_gate_nice_runs_its_suite_at_that_niceness` in `test_walk_task.py`.
5. **A broken machine file (`ShowResources` refused) during a step that declares `nice`.** Must not raise or fail the step; it runs at the default. Pinned in Task 5 by `test_a_broken_machine_file_runs_the_suite_at_its_default_niceness`; the mapping itself in Task 4. The rule "the machine is asked only for a step that declares `nice`" is not observable through real ports (a show changes nothing); Task 5 pins its visible half (`test_a_step_that_does_not_declare_nice_is_called_without_it`), and the reviewer checks the code shape of `_nice`.

Not in this card, noted for the reviewer: `SuiteVerdictService` (`unlit verify` / `VerifySuite`, `suite_verdict_service.py:49`) calls `run_suite` outside the step runner and stays without nice; the spec's file list does not include it.

---

## Spec (prepended verbatim)

# 9.2a workflow: verification commands run under nice — design

Card `c19a8896`, first half of plan Task 9.2 (M08 re-cut). Parent design:
`docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` on branch `docs/m08-recut-spec` (cited below as
"design §N, line L"). Parent plan: `docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md` on the same branch
(cited as "plan, line L").

## 0. Step limit rule (read first, every step: plan, implement, review)

Never run the whole suite (no `uv run pytest -q -n 4`) and never a whole folder such as `tests/` or `tests/modules`.
A step has a 30-minute limit, and the whole suite with the run's temp folder on disk does not fit in it. Run only the
test files this spec names (section 6), plus `uv run ruff check` and `uv run xarch check --strict`. The run's own
verify step runs the full gate after review. Reviewers do not run the suite either.

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

## 1. What it delivers

A command of a verification suite (`VerifyService.run_suite`, `run_commands`) starts as
`nice -n <gate_nice> <argv...>` when `gate_nice` is above 0 and `nice` is on the runner's `PATH`. What is reported,
logged and shown stays the command as written. `gate_nice` is the repository's value (`[resources] gate_nice` in
`unlit.toml`, read as `StepCaps.gate_nice`), else the machine's value (`[resources] gate_nice` in the machine file,
shown by `ShowResources`), else no nice.

Inherited from: design §10 "Nice", lines 504-506; design §8.2, lines 212 and 221 (range 0 to 19, machine default 10,
the profile's value replaces the machine's); design §9.4, line 451 (`"gate_nice"` in the view, after `"costs"`, before
`"pressure"`); design §13 question 12, line 562 and §14, line 577 (`check.commands` get no nice); plan Task 9.2,
lines 1049-1077, and "Known soft spots", lines 1264-1266 (cut the niceness from the usage).

## 2. Observable behavior

### 2.1 The command runner

`CommandRunner.run(argv, cwd, env, nice: int = 0) -> CommandResult` (the port, and `SubprocessCommandRunner`):

- `nice > 0` and `nice` resolves on the runner's `PATH` (the same `PATH` that `resolves` uses: the injected
  environment's, else `os.defpath`): the child process is `[<nice>, "-n", str(nice), *argv]`, where `<nice>` is the
  absolute path `shutil.which("nice", path=<that PATH>)` returned. The card writes `"nice"`; the absolute path is
  used because `env` is laid over the environment and may replace `PATH`, and a bare `nice` would then fail to start
  a command that runs fine without it. The command's own process runs at its parent's niceness plus `nice` (the
  kernel caps it at 19).
- `nice <= 0`, or `nice` does not resolve on that `PATH`: the child is `argv`, exactly as today. No error, no warning.
- The `CommandResult` (exit code, output, timeout flag) is the command's own; it never names `nice`. Its fields do
  not change in this card.
- A timeout kills the whole process tree as today; `nice` exec's the command, so the tree is the same.
- `env` and `cwd` are applied as today. Whether `nice` resolves is decided on the runner's `PATH`, not on a `PATH`
  carried in `env`.

### 2.2 The verify service

`VerifyService.run_suite(commands, worktree, explore=None, *, log_dir, run_id, card, nice: int = 0)` and
`run_commands(step_commands, worktree, *, log_dir, run_id, card, nice: int = 0)`:

- every command of the suite is run with `nice=nice`; `run_commands` passes it through to `run_suite`;
- the suite log, the display text and the verdict name each command as written, never with a `nice` prefix (the
  prefix is added only inside the adapter);
- `nice` is keyword-only. `explore` stays the only positional option after `worktree`
  (`test_run_suite_takes_explore_before_the_keyword_only_options` keeps passing unchanged).

### 2.3 The step runner (engine value)

- `NICE_PARAMETER = "nice"` sits in `unlit/modules/workflow/domain/step_run.py` beside `LOG_DIR_PARAMETER` and
  `RUN_ID_PARAMETER`.
- `StepSettings` gains a trailing field `gate_nice: int | None = None`. Positional construction of the existing four
  fields stays valid.
- For a step whose function declares a parameter `nice`, the engine's value is bound with `with_engine_value`, as for
  `log_dir` and `run_id`: the engine's value wins over anything the workflow bound, and `None` leaves the function's
  default (0, no nice). A step that does not declare `nice` sees no change.
- The engine's value is `StepSettings.gate_nice` when it is not `None`; otherwise the machine's value, asked from the
  slots port (`StepSlots.gate_nice()`) only for a step that declares `nice`, at most once per run of that step.
- No workflow file and no workflow digest changes: the declared suites already call `run_suite` / `run_commands`.

### 2.4 The walk

`WalkService._deps` builds `StepSettings(..., gates_max=caps.gates_max, gate_nice=caps.gate_nice)`. It does nothing
else with the value and does not ask the machine.

### 2.5 The machine's value

- `StepSlots` (port) gains `gate_nice(self) -> int | None`: the niceness the machine sets for verification commands,
  `None` when the machine sets none.
- `SlotWaitService` passes `gate_nice()` through to its `StepSlots` unchanged (the step runner holds a
  `SlotWaitService`, not the port).
- `ResourcesStepSlots.gate_nice()` sends one `ShowResources()` through the resources controller (its `_Resources`
  protocol gains `show`):
  - `ResourcesShown(view)` with `view["gate_nice"]` an `int` (not a `bool`): that value;
  - `ResourcesShown(view)` without `"gate_nice"` (the governor is off: the view is `{"mode": "off"}`, design §9.4,
    line 457): `None`;
  - `ResourcesRefused(...)` (a broken machine file, slot locks unavailable): `None`. Rationale: the suite's `gate`
    claim already fails the step on a broken machine file (plan Review Focus 2); the niceness must not add a second
    failure path, and running without nice is the safe default.
- `resources_view(...)` gains an argument `gate_nice: int` and the key `"gate_nice"` placed after `"costs"` and before
  `"pressure"` (design §9.4, line 451); its docstring's key order says so. `GovernorService.view()` passes
  `config.gate_nice` (`MachineConfig.gate_nice`, default 10). `{"mode": "off"}` is unchanged.
- Consequence, stated as a decision: with the governor off (`UNLIT_RESOURCES=off`) the machine's value is not read,
  so only a repository value gives nice. The off switch turns off everything the governor adds.

## 3. Error paths

| Condition | Behavior |
|---|---|
| `nice` not on the runner's `PATH` | command runs as written, no warning |
| `nice == 0` or negative | command runs as written |
| repository value `0` in `unlit.toml` | `0` wins over the machine's value (it is not `None`): no nice |
| governor off | machine value `None`; repository value still applies |
| `ShowResources` refused | machine value `None`; the step goes on (its gate claim reports the real error) |
| view's `gate_nice` not an `int`, or a `bool` | `None` |
| a workflow binds `nice` itself | the engine's value replaces it; `None` from the engine drops the bound key and leaves the function default |

## 4. Out of scope

- `CommandResult.usage`, measuring a command's resource use, `run_measured`: card 9.2b (plan line 1061-1063, 1071).
  `unlit/modules/workflow/domain/command_result.py` is not touched.
- `check.commands` (`CheckService`, `check_service.py:158`) keep calling `run` without `nice` (design §13 question 12,
  line 562; §14, line 577).
- Recording a step's cost: Task 9.3.
- `unlit status` rendering beyond the new view key: the key reaches the envelope through the existing path.
- Validation of the range 0..19: already done where the profile and the machine file are parsed (8.8, 7.x).
- `unlit/bootstrap/app.py`: no change needed (the factory already hands `StepRunnerService` the `SlotWaitService`).
- No `docs/project/engine-deviations.md` entry: nothing here deviates from `am`.

## 5. Files

Modify:
- `unlit/modules/workflow/application/ports/command_runner.py` (`run(..., nice: int = 0)`, docstring)
- `unlit/modules/workflow/adapters/subprocess_command_runner.py` (prefix when `nice > 0` and `shutil.which("nice",
  path=self._path)`)
- `unlit/modules/workflow/application/services/verify.py` (`nice` on both methods, passed to every `run`)
- `unlit/modules/workflow/domain/step_run.py` (`NICE_PARAMETER`, `StepSettings.gate_nice`)
- `unlit/modules/workflow/application/services/step_runner.py` (bind `NICE_PARAMETER`)
- `unlit/modules/workflow/application/services/walk_service.py` (forward `caps.gate_nice`)
- `unlit/modules/workflow/application/ports/step_slots.py` (`gate_nice()`)
- `unlit/modules/workflow/application/services/slot_wait.py` (`gate_nice()` pass-through)
- `unlit/modules/workflow/adapters/resources_step_slots.py` (`show` on `_Resources`, `gate_nice()`)
- `unlit/modules/resources/application/logic/resources_view.py` (`gate_nice` argument and key)
- `unlit/modules/resources/application/services/governor_service.py` (pass `config.gate_nice`)
- `tests/fakes/fake_command_runner.py` (existing class: `run` takes `nice`, appends to `niceness: list[int]`; `calls`
  keeps its three fields; no new `Fake*` class)

Tests (section 6). No new file in `unlit/`; if one turns out to be needed, run `uv run xarch where <path>` first.
Expected size: about 200-260 changed lines; over 300 means stop and report, not grow.

## 6. Tests

Every test runs real code and fakes only the edges (child processes are real in the adapter tier; elsewhere
`FakeCommandRunner`, the existing edge fake). No test asserts on the wall clock.

### Adapter tier: `tests/modules/workflow/adapters/test_subprocess_command_runner.py`

Why this tier: only a real child process proves the kernel niceness and the `PATH` lookup.

1. `test_a_command_runs_under_nice_and_is_reported_as_written` — `run([sys.executable, "-c",
   "import os; print(os.nice(0))"], str(tmp_path), None, nice=10)` on a runner whose environment `PATH` holds a
   real `nice` (the test's own `PATH`): stdout is `str(min(19, os.nice(0) + 10))`, which is `10` when the test runs
   at niceness 0; exit code 0; stdout has no `nice` text. (The card says "stdout is 10"; the expression keeps the test
   true if the gate itself runs niced.)
2. `test_without_nice_on_the_path_the_command_runs_as_it_is` — the runner's environment `PATH` is an empty folder
   under `tmp_path`; the same child with `nice=10` prints `os.nice(0)` of the test process, exit code 0.
3. `test_a_niceness_of_zero_runs_the_command_as_it_is` — `nice=0` with `nice` on the `PATH`: prints the test's own
   niceness.
3a. `test_an_overlay_path_without_nice_still_starts_the_command` — `env={"PATH": <empty folder under tmp_path>}`,
   the runner's own `PATH` holds `nice`, absolute `sys.executable` argv, `nice=10`: exit code 0, stdout
   `str(min(19, os.nice(0) + 10))`.

Fails first with: `TypeError: run() got an unexpected keyword argument 'nice'`.

### Service tier: `tests/modules/workflow/application/services/test_verify.py`

Why this tier: the pass-through is a rule of `VerifyService`; the process edge is the fake.

4. `test_the_suite_passes_the_niceness_to_every_command` — two passing commands, `run_suite(..., nice=10)`:
   `runner.niceness == [10, 10]`; each `runner.calls[i][0]` is the command's argv as written; the suite log names
   the commands without `nice`.
5. `test_run_commands_passes_the_niceness_through` — `run_commands(..., nice=7)` over one command:
   `runner.niceness == [7]`.
6. Existing tests keep passing; one existing suite test (no `nice` given) also asserts `runner.niceness == [0, ...]`
   if it is a one-line addition, otherwise item 7 covers the default.

### Service tier: `tests/modules/workflow/application/services/test_step_runner.py`

Why this tier: the engine value, the `None` default and the machine fallback meet in `StepRunnerService`, which the
existing rig (`a_rig`, real ports over `wired`) runs with the real resources module behind `ports.slots`. `a_rig`
gains a `gate_nice=None` keyword passed as `StepSettings(..., gates_max, gate_nice)`.

7. `test_a_suite_step_gets_the_repositorys_niceness` — `gate_nice=10`, the `verify_step` suite over one passing
   command: `w.fakes.commands.niceness == [10]`.
8. `test_a_suite_step_with_no_niceness_runs_at_its_default` — `gate_nice=None`, governor off (the rig's default):
   `niceness == [0]`.
9. `test_a_suite_step_with_no_repository_value_gets_the_machines_niceness` — `gate_nice=None`, `governed` a machine
   file with `gate_nice = 7`: `niceness == [7]`.
10. `test_the_repositorys_niceness_wins_over_the_machines` — `gate_nice=15`, machine `gate_nice = 7`:
    `niceness == [15]`.

### Adapter tier: `tests/modules/workflow/adapters/test_resources_step_slots.py`

Why this tier: the mapping of the use case's answers is the adapter's contract; the controller is the stub the file
already uses (`StubResources`), extended with `show`.

11. `test_the_machines_niceness_is_read_from_the_view` — table: `ResourcesShown({..., "gate_nice": 10})` -> `10`;
    `ResourcesShown({"mode": "off"})` -> `None`; `ResourcesRefused("...")` -> `None`;
    `ResourcesShown({"gate_nice": True})` -> `None`; `ResourcesShown({"gate_nice": "10"})` -> `None`.

### Logic and use-case tier: resources view

Why: the view's key order is a contract (design §9.4).

12. `tests/modules/resources/application/logic/test_resources_view.py`: the existing key-order and value tests gain
    `"gate_nice"` after `"costs"`; a case passes `gate_nice=15` and reads `15`.
13. `tests/modules/resources/application/test_show_resources.py`: expected shown views gain `"gate_nice"` (10 by
    default, the machine file's value where it sets one); `{"mode": "off"}` cases unchanged.

### Commands to run in a step

```
timeout 600 uv run pytest -q tests/modules/workflow/adapters/test_subprocess_command_runner.py \
  tests/modules/workflow/application/services/test_verify.py \
  tests/modules/workflow/application/services/test_step_runner.py \
  tests/modules/workflow/adapters/test_resources_step_slots.py \
  tests/modules/resources/application/logic/test_resources_view.py \
  tests/modules/resources/application/test_show_resources.py
uv run ruff check
uv run xarch check --strict
```

Plus any other single file that `grep -rln '"costs"' tests` shows asserting a whole resources view (for example a
status test); update and run that file by name, never its folder.

## 7. Constraints (every card of M08; plan "Global Constraints", lines 20-40)

- Gates green before the commit (the verify step runs the full suite; steps obey section 0).
- At most about 300 changed lines of code and tests; the card is green on its own.
- `uv run xarch where <path>` before creating or moving a file.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only; each touched
  docstring is updated to the new contract (`CommandRunner.run`, `SubprocessCommandRunner.run`, `run_suite`,
  `run_commands`, `StepSettings`, `StepSlots`, `SlotWaitService`, `ResourcesStepSlots`, `resources_view`,
  `GovernorService.view`, `FakeCommandRunner`).
- Fake only the edges; no new `Fake*` class; `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` are
  not edited.
- Nothing under `tests/scenario/`; no workflow digest change; `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`.
- A renamed or removed test updates its rows in `docs/project/engine-test-map/` in this card (none planned).
- Commit message: `feat(workflow): verification commands run under nice`.

## 8. Review focus (inputs no listed test pins hardest)

1. A suite command whose `env` overlay sets its own `PATH` without `nice` (`ChildEnvironment.with_overlay` lets it
   replace `PATH`): the command must still start, under nice, because `nice` is started by its absolute path (2.1);
   the command itself is still looked up on the overlay's `PATH` by `nice`, as it is today by the kernel. The plan
   adds a test for this to the adapter task: `test_an_overlay_path_without_nice_still_starts_the_command` (`env`
   `{"PATH": <empty folder>}`, absolute `sys.executable` argv, `nice=10`: exit code 0, prints the raised niceness).
2. A test process already running niced (the gate under a niced parent): test 1 must not hard-code `10`.
3. The machine's value read for every non-suite step: it must be asked only for a step that declares `nice`.
4. A command that times out under `nice`: the tree kill must still reach the command (`nice` exec's, so the pid is
   the same); the existing timeout test with `nice` is not required, but no change to the kill path is allowed.
5. `ResourcesRefused` on `gate_nice()`: must not raise or fail the walk.

---

## File Structure

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/resources/application/logic/resources_view.py` | 1 | the view gains `gate_nice` after `costs` |
| `unlit/modules/resources/application/services/governor_service.py` | 1 | passes `config.gate_nice` |
| `tests/modules/resources/application/logic/test_resources_view.py` | 1 | key order and value |
| `tests/modules/resources/application/test_show_resources.py` | 1 | whole shown views |
| `unlit/modules/workflow/application/ports/command_runner.py` | 2 | `run(..., nice: int = 0)` contract |
| `unlit/modules/workflow/adapters/subprocess_command_runner.py` | 2 | the `nice` prefix |
| `tests/modules/workflow/adapters/test_subprocess_command_runner.py` | 2 | real child processes |
| `tests/fakes/fake_command_runner.py` | 3 | `run` takes `nice`, records `niceness` |
| `unlit/modules/workflow/application/services/verify.py` | 3 | `nice` on `run_suite` / `run_commands` |
| `tests/modules/workflow/application/services/test_verify.py` | 3 | pass-through |
| `unlit/modules/workflow/application/ports/step_slots.py` | 4 | `gate_nice()` |
| `unlit/modules/workflow/application/services/slot_wait.py` | 4 | `gate_nice()` pass-through |
| `unlit/modules/workflow/adapters/resources_step_slots.py` | 4 | `gate_nice()` from one `ShowResources` |
| `tests/modules/workflow/adapters/test_resources_step_slots.py` | 4 | the mapping |
| `unlit/modules/workflow/domain/step_run.py` | 5 | `NICE_PARAMETER`, `StepSettings.gate_nice` |
| `unlit/modules/workflow/application/services/step_runner.py` | 5 | binds the engine value |
| `unlit/modules/workflow/application/services/walk_service.py` | 5 | forwards `caps.gate_nice` |
| `tests/modules/workflow/application/services/test_step_runner.py` | 5 | engine value, default, machine fallback |
| `tests/modules/workflow/application/test_walk_task.py` | 5 | one walk test (the forward) |

No file is created.

---

### Task 1: The resources view shows the machine's gate niceness

**Files:**
- Modify: `unlit/modules/resources/application/logic/resources_view.py:13-39`
- Modify: `unlit/modules/resources/application/services/governor_service.py:69-90`
- Test: `tests/modules/resources/application/logic/test_resources_view.py`
- Test: `tests/modules/resources/application/test_show_resources.py`

**Interfaces:**
- Consumes: `MachineConfig.gate_nice: int` (default 10) from `unlit/modules/resources/domain/limits.py`.
- Produces: `resources_view(mode, reading, running, ceilings, costs, gate_nice: int, load, facts) -> dict[str, object]`, whose keys are `mode, state, sampled_at, limits, running, ceilings, costs, gate_nice, pressure, facts`. `ResourcesShown.view["gate_nice"]` is an `int` whenever the governor is on; `{"mode": "off"}` has no such key. Task 4 reads it.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/resources/application/logic/test_resources_view.py`:

Change the module docstring (line 1) to:

```python
"""Rule: the governor's view of the machine, from its mode, reading, slots running, ceilings, costs, gate niceness, load
and facts."""
```

Replace the `view` helper (lines 25-38) with:

```python
def view(mode: str, state: str, sampled_at: str | None, limits: dict[str, int], pressure: dict[str, object],
         gate_nice: int = 10) -> dict[str, object]:
    """The whole view of `RUNNING`, `CEILINGS`, `COSTS` and `FACTS` with the given mode, state, time, limits, pressure
    and gate niceness."""
    return {
        "mode": mode,
        "state": state,
        "sampled_at": sampled_at,
        "limits": limits,
        "running": {"agent": 1, "gate": 2},
        "ceilings": {"agent": 4, "gate": 2},
        "costs": {"agent_mb": 1024, "gate_mb": 2048},
        "gate_nice": gate_nice,
        "pressure": pressure,
        "facts": {"cores": 8, "ram_mb": 16384, "swap_mb": 0, "rotational": False, "temp_on_tmpfs": False},
    }
```

Add this row as the last row of the `test_resources_view` table (after the `id="fixed mode shows the ceilings as the limits"` row):

```python
    pytest.param({"mode": "fixed", "reading": None, "load": CALM_LOAD, "gate_nice": 15},
                 view("fixed", "fixed", None, {"agent": 4, "gate": 2}, CALM_PRESSURE, gate_nice=15),
                 id="the gate niceness is shown after the costs"),
```

Replace the call line in `test_resources_view` with:

```python
    shown = resources_view(
        given["mode"], given["reading"], RUNNING, CEILINGS, COSTS, given.get("gate_nice", 10), given["load"], FACTS)
```

In `tests/modules/resources/application/test_show_resources.py`:

Replace `fresh` (lines 52-57) with:

```python
def fresh(mode: str, facts: dict[str, object], ceilings: dict[str, int], costs: dict[str, int] = DEFAULT_COSTS, *,
          gate_nice: int = 10) -> dict[str, object]:
    """The whole view of a sandbox with no sample, no slot held and no readable load: `empty` in `adaptive` mode and
    `fixed` in `fixed` mode, the limits at the ceilings, the gate niceness `gate_nice`."""
    state = "empty" if mode == "adaptive" else "fixed"
    return {"mode": mode, "state": state, "sampled_at": None, "limits": ceilings, "running": {"agent": 0, "gate": 0},
            "ceilings": ceilings, "costs": costs, "gate_nice": gate_nice, "pressure": UNREAD_LOAD, "facts": facts}
```

Add this row to the `test_show_resources` table right after the row `id="a machine file of only the version is the defaults"`:

```python
    pytest.param({"governed": True, "files": MACHINE, "config": "version = 1\n[resources]\ngate_nice = 3\n"}, ShowResources(),
                 ResourcesShown(fresh("adaptive", SIXTEEN_CORES, {"agent": 8, "gate": 4}, gate_nice=3)),
                 id="the machine file's gate niceness is shown"),
```

Replace the body of `calm_view` (its `return` statement) with:

```python
    return {"mode": mode, "state": state, "sampled_at": sampled_at, "limits": limits, "running": running,
            "ceilings": ceilings, "costs": DEFAULT_COSTS, "gate_nice": 10, "pressure": CALM_PRESSURE, "facts": CALM_FACTS}
```

and its docstring with `"""The whole view on the calm host, its costs the defaults and its gate niceness 10."""`.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/resources/application/logic/test_resources_view.py tests/modules/resources/application/test_show_resources.py`
Expected: FAIL. `test_resources_view` rows fail with `TypeError: resources_view() takes 7 positional arguments but 8 were given`; the governed rows of `test_show_resources` and `test_show_the_governors_live_numbers` fail on the missing `"gate_nice"` key; the `{"mode": "off"}` rows pass.

- [ ] **Step 3: Write the implementation**

In `unlit/modules/resources/application/logic/resources_view.py` replace the whole `resources_view` function with:

```python
def resources_view(
    mode: Literal["adaptive", "fixed"],
    reading: Reading | None,
    running: Mapping[str, int],
    ceilings: Ceilings,
    costs: Costs,
    gate_nice: int,
    load: HostLoad,
    facts: HostFacts,
) -> dict[str, object]:
    """The governor's view, its keys in this order: `mode`; `state` (`"fixed"` when `reading` is `None`, else
    `reading.state`); `sampled_at` (`None` when there is no `reading` or no `reading.newest`, else that sample's `at`
    in UTC as `SAMPLED_AT_FORMAT`, the fraction of a second dropped); `limits` (`{"agent", "gate"}`: the ceilings when
    `reading` is `None`, or when `reading.newest` is `None` and `load` is not readable, else the limits of `reading`);
    `running` (the `"agent"` and `"gate"` counts of `running`); `ceilings` and `costs`, each by its field names;
    `gate_nice` as given (the niceness of a verification command); `pressure` (the fields of `load`, `None` kept) and
    `facts`, each by its field names. The same arguments always give an equal dict."""
    newest = reading.newest if reading is not None else None
    return {
        "mode": mode,
        "state": "fixed" if reading is None else reading.state,
        "sampled_at": None if newest is None else datetime.fromtimestamp(newest.at, UTC).strftime(SAMPLED_AT_FORMAT),
        "limits": _limits(reading, ceilings, load),
        "running": {"agent": running["agent"], "gate": running["gate"]},
        "ceilings": asdict(ceilings),
        "costs": asdict(costs),
        "gate_nice": gate_nice,
        "pressure": asdict(load),
        "facts": asdict(facts),
    }
```

In `unlit/modules/resources/application/services/governor_service.py`, in `view`, replace the last line

```python
        return resources_view(config.mode, reading, running, tops, costs, load, facts)
```

with

```python
        return resources_view(config.mode, reading, running, tops, costs, config.gate_nice, load, facts)
```

and in its docstring replace `` `machine.costs()`, `machine.load()` and those facts. `` with `` `machine.costs()`, the config's `gate_nice`, `machine.load()` and those facts. `` (the rest of the docstring unchanged).

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/resources/application/logic/test_resources_view.py tests/modules/resources/application/test_show_resources.py`
Expected: PASS.

Then run `grep -rln '"costs"' tests`: it lists only `test_resources_view.py` and `test_show_resources.py`. If it lists another file that asserts a whole resources view, add `"gate_nice"` there the same way and run that file by name.

- [ ] **Step 5: Lint, architecture, commit**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

```bash
git add unlit/modules/resources/application/logic/resources_view.py unlit/modules/resources/application/services/governor_service.py tests/modules/resources/application/logic/test_resources_view.py tests/modules/resources/application/test_show_resources.py
git commit -m "feat(resources): the view shows the machine's gate niceness"
```

---

### Task 2: The command runner can run a command under nice

**Files:**
- Modify: `unlit/modules/workflow/application/ports/command_runner.py:18-26`
- Modify: `unlit/modules/workflow/adapters/subprocess_command_runner.py:59-77`
- Test: `tests/modules/workflow/adapters/test_subprocess_command_runner.py`

**Interfaces:**
- Consumes: nothing from Task 1.
- Produces: `CommandRunner.run(self, argv: list[str], cwd: str, env: Mapping[str, str] | None, nice: int = 0) -> CommandResult` and the same on `SubprocessCommandRunner`. Task 3 calls `runner.run(argv, text, overlay or None, nice=nice)`.

Rule implemented (spec 2.1 plus Review Focus 1): the child is `[<abs nice>, "-n", str(nice), *argv]` exactly when `nice > 0`, `shutil.which("nice", path=self._path)` finds `nice`, and the command's own program is found as it will be started: a name without `/` by `shutil.which(name, path=<child environment's PATH, else os.defpath>)`, a name with `/` as `shutil.which(str(Path(cwd) / name))`. Otherwise the child is `argv` unchanged, so a program that cannot be started still raises `FileNotFoundError` / `PermissionError` and the result never names `nice`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/workflow/adapters/test_subprocess_command_runner.py`:

Add `import shutil` to the imports (between `import select` and `import signal`).

After the `EXITING_UNDER_A_GRANDCHILD` constant add:

```python
NICED = {"PATH": os.environ.get("PATH", os.defpath)}

SHOWS_THE_NICENESS = "import os\nprint(os.nice(0))\n"

OWN = f"{os.nice(0)}\n"

RAISED = f"{min(19, os.nice(0) + 10)}\n"
```

Change `test_a_command_that_cannot_start_raises` to run at both nicenesses: put `@pytest.mark.parametrize("nice", [0, 10])` directly above the existing `@pytest.mark.parametrize("make, error", [...])`, and replace the function with:

```python
def test_a_command_that_cannot_start_raises(tmp_path, make, error, nice):
    (tmp_path / "plain.sh").write_text("#!/bin/sh\n", encoding="utf-8")
    argv, cwd = make(tmp_path)
    with pytest.raises(error):
        _runner().run(argv, cwd, None, nice=nice)
```

After `test_a_command_that_cannot_start_raises` add:

```python
def test_a_missing_bare_program_still_raises_under_nice(tmp_path):
    with pytest.raises(FileNotFoundError):
        _runner(NICED).run(["no-such-tool-for-unlit"], str(tmp_path), None, nice=10)


def test_a_command_runs_under_nice_and_is_reported_as_written(tmp_path):
    assert shutil.which("nice", path=NICED["PATH"]) is not None
    result = _runner(NICED).run(_python(SHOWS_THE_NICENESS), str(tmp_path), None, nice=10)
    assert result == CommandResult(0, RAISED, "")


def test_without_nice_on_the_path_the_command_runs_as_it_is(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    result = _runner({"PATH": str(empty)}).run(_python(SHOWS_THE_NICENESS), str(tmp_path), None, nice=10)
    assert result == CommandResult(0, OWN, "")


def test_a_niceness_of_zero_runs_the_command_as_it_is(tmp_path):
    result = _runner(NICED).run(_python(SHOWS_THE_NICENESS), str(tmp_path), None, nice=0)
    assert result == CommandResult(0, OWN, "")


def test_an_overlay_path_without_nice_still_starts_the_command(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    result = _runner(NICED).run(_python(SHOWS_THE_NICENESS), str(tmp_path), {"PATH": str(empty)}, nice=10)
    assert result == CommandResult(0, RAISED, "")
```

(`_python` builds `[sys.executable, "-c", code]`; `sys.executable` is absolute, so the command starts under any `PATH`.)

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/adapters/test_subprocess_command_runner.py`
Expected: FAIL — every test passing `nice=` fails with `TypeError: SubprocessCommandRunner.run() got an unexpected keyword argument 'nice'`; the other tests pass.

- [ ] **Step 3: Write the implementation**

In `unlit/modules/workflow/application/ports/command_runner.py` replace `run` with:

```python
    def run(self, argv: list[str], cwd: str, env: Mapping[str, str] | None, nice: int = 0) -> CommandResult:
        """Run `argv` in `cwd`, with no shell, and return its `CommandResult`.

        `env` is an overlay of `UNLIT_RUN_ID` and `UNLIT_CARD_ID` on the environment the runner gives every child, or
        `None` for no overlay. With `nice` above 0 the command runs at its parent's niceness plus `nice` (the system caps
        it) when the runner can lower its priority, else as it is; `0` or less runs it as it is. The result is the
        command's own either way and never names the means. A non-zero exit is a value. A command that does not end
        within the runner's timeout is answered with `CommandResult.timed_out`. Raises `FileNotFoundError`,
        `PermissionError` or `NotADirectoryError` when the command cannot be started at all.
        """
        ...
```

In `unlit/modules/workflow/adapters/subprocess_command_runner.py` replace the whole `run` method with the following `run` and `_niced`:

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
        the signal's exit code."""
        handle = ThreadBridge.current_handle()

        def attach(process: subprocess.Popen[str]) -> None:
            if handle is not None:
                handle.attach(_TreeKill(self._processes, process))

        child = self._environment.with_overlay(env)
        code, stdout, stderr = self._processes.run_captured(
            self._niced(argv, cwd, child, nice), cwd=Path(cwd), env=child, timeout=self._timeout, on_spawn=attach
        )
        if code is None:
            return CommandResult.timed_out(self._timeout, stdout, stderr)
        return CommandResult(code, stdout, stderr)

    def _niced(self, argv: list[str], cwd: str, child: Mapping[str, str], nice: int) -> list[str]:
        if nice <= 0 or not argv:
            return argv
        program = shutil.which("nice", path=self._path)
        command = argv[0] if "/" not in argv[0] else str(Path(cwd) / argv[0])
        if program is None or shutil.which(command, path=child.get("PATH", os.defpath)) is None:
            return argv
        return [program, "-n", str(nice), *argv]
```

The kill path (`_TreeKill`, `run_captured`, `on_spawn`) is unchanged: `nice` exec's the command, so the killed tree is the same.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/adapters/test_subprocess_command_runner.py`
Expected: PASS.

- [ ] **Step 5: Lint, architecture, commit**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

```bash
git add unlit/modules/workflow/application/ports/command_runner.py unlit/modules/workflow/adapters/subprocess_command_runner.py tests/modules/workflow/adapters/test_subprocess_command_runner.py
git commit -m "feat(workflow): a command runner can run a command under nice"
```

---

### Task 3: A verification suite passes its niceness to every command

**Files:**
- Modify: `tests/fakes/fake_command_runner.py:9-52`
- Modify: `unlit/modules/workflow/application/services/verify.py:23-93`
- Test: `tests/modules/workflow/application/services/test_verify.py`

**Interfaces:**
- Consumes: `CommandRunner.run(argv, cwd, env, nice: int = 0)` from Task 2.
- Produces: `VerifyService.run_suite(commands, worktree, explore=None, *, log_dir=None, run_id=None, card=None, nice: int = 0) -> dict[str, object]` and `VerifyService.run_commands(step_commands, worktree, *, log_dir=None, run_id=None, card=None, nice: int = 0) -> dict[str, object]`. `FakeCommandRunner.niceness: list[int]`, one entry per `run` call, in order. Task 5 binds `nice` by name and reads `niceness`.

Two existing tests in `test_verify.py` pin the exact parameter lists and must be extended (not loosened) with `nice`; the spec says the first "keeps passing unchanged", which cannot hold once `run_suite` gains a parameter, so its expected shape gains one row. `LogsRemovedAtSecond`, a test's `CommandRunner`, must accept and forward `nice`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/workflow/application/services/test_verify.py`:

In `test_run_suite_takes_explore_before_the_keyword_only_options`, add the row `("nice", "KEYWORD_ONLY", 0),` after `("card", "KEYWORD_ONLY", None),`.

In `test_a_path_worktree_with_surrounding_spaces_is_stripped_then_checked`, add as its last line:

```python
    assert w.fakes.commands.niceness == [0]
```

Replace `LogsRemovedAtSecond.run` with:

```python
    def run(self, argv: list[str], cwd: str, env: Mapping[str, str] | None, nice: int = 0) -> CommandResult:
        if argv == ["second"]:
            self.removed = logged()
            shutil.rmtree(LOGS)
        return self.runner.run(argv, cwd, env, nice)
```

In `test_run_commands_never_runs_explores_commands`, replace the expected list with:

```python
    assert parameters == ["self", "step_commands", "worktree", "log_dir", "run_id", "card", "nice"]
```

Append at the end of the file:

```python
def test_the_suite_passes_the_niceness_to_every_command():
    w = program(logs=True)

    result = verify(w).run_suite(["uv run pytest", "uv run lint"], WT, log_dir=LOGS, nice=10)

    runner = w.fakes.commands
    assert (runner.niceness, [call[0] for call in runner.calls]) == (
        [10, 10], [["uv", "run", "pytest"], ["uv", "run", "lint"]])
    assert [row["command"] for row in result["verified"]] == ["uv run pytest", "uv run lint"]
    assert logged() == {
        LOGS / "stderr.log": "==> uv run pytest (exit 0)\n==> uv run lint (exit 0)\n",
        LOGS / "stdout.log": "==> uv run pytest (exit 0)\nfine\n==> uv run lint (exit 0)\nfine\n",
    }


def test_run_commands_passes_the_niceness_through():
    w = program()

    answer = verify(w).run_commands(["uv run lint"], WT, nice=7)

    assert (answer, w.fakes.commands.niceness) == ({"ok": True, "feedback": ""}, [7])
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/services/test_verify.py`
Expected: FAIL — the two signature tests fail on the missing `nice`; the two new tests fail with `TypeError: VerifyService.run_suite() got an unexpected keyword argument 'nice'` (and `run_commands()` likewise); the path-worktree test fails with `AttributeError: 'FakeCommandRunner' object has no attribute 'niceness'`.

- [ ] **Step 3: Write the implementation**

In `tests/fakes/fake_command_runner.py`:

Replace the class docstring with:

```python
    """`CommandRunner` over scripted `answers`, each a `(when, answer)` pair, then `passing`, each a `when`: `run`
    appends `(argv copy, cwd, env copy or None)` to `calls` and its `nice` to `niceness`, then answers with the first
    pair of `answers` whose every `when` token is an element of `argv`, raising the answer when it is an exception; an
    answer that is a `list` is played one element per call that pair answers, in order, its last element repeating once
    they run out. Else, by the same rule, the first `when` of `passing` answers `CommandResult(0, "", "")`; no match
    raises `AssertionError` naming the argv. `is_directory(path)` is `path in directories`; `resolves(program, cwd)`
    appends `(program, cwd)` to `resolved` and is `program not in unresolvable`."""
```

In `__init__`, after `self.calls: list[...] = []` add:

```python
        self.niceness: list[int] = []
```

Replace the first two lines of `run` with:

```python
    def run(self, argv: list[str], cwd: str, env: Mapping[str, str] | None, nice: int = 0) -> CommandResult:
        self.calls.append((list(argv), cwd, None if env is None else dict(env)))
        self.niceness.append(nice)
```

(the rest of `run` unchanged).

In `unlit/modules/workflow/application/services/verify.py`:

In `run_suite`'s signature add `nice: int = 0,` after `card: str | None = None,`.

In `run_suite`'s docstring, replace the sentence

```
        ids that are present, and no overlay when none is.
```

with

```
        ids that are present, and no overlay when none is. Every command is run with `nice` (`0`, the default, runs it as
        it is); the logs, the rows and `detail` name each command as written.
```

Replace `result = self._runner.run(argv, text, overlay or None)` with:

```python
                result = self._runner.run(argv, text, overlay or None, nice=nice)
```

In `run_commands`'s signature add `nice: int = 0,` after `card: str | None = None,`. In its docstring replace

```
        is accepted. The logs under `log_dir`, the `UNLIT_RUN_ID` and `UNLIT_CARD_ID` overlay and the refusals are
```

with

```
        is accepted. The logs under `log_dir`, the `UNLIT_RUN_ID` and `UNLIT_CARD_ID` overlay, the `nice` of every
        command and the refusals are
```

and keep the rest of that sentence (`` `run_suite`'s: a bad `worktree` … is `VerifyError`. ``); rewrap the lines to at most 140 characters. Replace its body's first line with:

```python
        report = self.run_suite(step_commands, worktree, None, log_dir=log_dir, run_id=run_id, card=card, nice=nice)
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/services/test_verify.py tests/modules/workflow/application/test_verify_suite.py`
Expected: PASS (`test_verify_suite.py` is run because it drives `run_suite` through `SuiteVerdictService` without `nice`).

- [ ] **Step 5: Lint, architecture, commit**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

```bash
git add tests/fakes/fake_command_runner.py unlit/modules/workflow/application/services/verify.py tests/modules/workflow/application/services/test_verify.py
git commit -m "feat(workflow): a verification suite passes its niceness to every command"
```

---

### Task 4: A step's slots answer the machine's gate niceness

**Files:**
- Modify: `unlit/modules/workflow/application/ports/step_slots.py`
- Modify: `unlit/modules/workflow/application/services/slot_wait.py:14-20`
- Modify: `unlit/modules/workflow/adapters/resources_step_slots.py`
- Test: `tests/modules/workflow/adapters/test_resources_step_slots.py`

**Interfaces:**
- Consumes: `ResourcesShown.view["gate_nice"]` from Task 1; `ResourcesController.show(cmd: ShowResources) -> ShowResourcesResult` (exists).
- Produces: `StepSlots.gate_nice(self) -> int | None`, `ResourcesStepSlots.gate_nice(self) -> int | None`, `SlotWaitService.gate_nice(self) -> int | None`. Task 5 calls `self._slots.gate_nice()` on the `SlotWaitService`.

- [ ] **Step 1: Write the failing test**

In `tests/modules/workflow/adapters/test_resources_step_slots.py`:

Replace the contract import with:

```python
from unlit.modules.resources.contract import (
    ClaimSlot,
    LimitChanged,
    ReleaseSlot,
    ResourcesRefused,
    ResourcesShown,
    ShowResources,
    SlotGranted,
    SlotRefused,
    SlotReleased,
    SlotUnknown,
    SlotWithheld,
)
```

Replace `StubResources` with:

```python
@dataclass
class StubResources:
    """The resources controller's three calls: each records the command it is given and answers `answer`."""

    answer: object
    received: list[object] = field(default_factory=list)

    def claim(self, cmd: ClaimSlot) -> object:
        self.received.append(cmd)
        return self.answer

    def release(self, cmd: ReleaseSlot) -> object:
        self.received.append(cmd)
        return self.answer

    def show(self, cmd: ShowResources) -> object:
        self.received.append(cmd)
        return self.answer
```

Append at the end of the file:

```python
@pytest.mark.parametrize("answer, nice", [
    pytest.param(ResourcesShown({"mode": "fixed", "costs": {}, "gate_nice": 10, "pressure": {}}), 10, id="the view's niceness"),
    pytest.param(ResourcesShown({"mode": "off"}), None, id="the governor off"),
    pytest.param(ResourcesRefused("MachineConfigError", REFUSAL), None, id="a refused show"),
    pytest.param(ResourcesShown({"gate_nice": True}), None, id="a boolean is no niceness"),
    pytest.param(ResourcesShown({"gate_nice": "10"}), None, id="a text is no niceness"),
])
def test_the_machines_niceness_is_read_from_the_view(answer, nice):
    resources = StubResources(answer)

    assert ResourcesStepSlots(resources).gate_nice() == nice
    assert resources.received == [ShowResources()]
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/adapters/test_resources_step_slots.py`
Expected: FAIL — the five new rows fail with `AttributeError: 'ResourcesStepSlots' object has no attribute 'gate_nice'`; the existing tests pass.

- [ ] **Step 3: Write the implementation**

In `unlit/modules/workflow/application/ports/step_slots.py` replace the class docstring and add the method:

```python
class StepSlots(Protocol):
    """Where a step claims a governor slot before it starts and gives it back when it ends, and where it learns the
    machine's niceness for verification commands."""
```

and, after `release`:

```python
    def gate_nice(self) -> int | None:
        """The niceness the machine sets for verification commands, `None` when it sets none or cannot say (the
        governor off, a machine file that cannot be read). Never raises for either."""
        ...
```

In `unlit/modules/workflow/application/services/slot_wait.py` replace the class docstring with

```python
    """Holds a governor slot around a step's work, waiting for it while it is withheld; starts no thread. Also answers
    the machine's niceness for verification commands, from its slots."""
```

and add after `holding` (before `_claim`):

```python
    def gate_nice(self) -> int | None:
        """The slots' `gate_nice()`, unchanged."""
        return self._slots.gate_nice()
```

In `unlit/modules/workflow/adapters/resources_step_slots.py`:

Replace the contract import with:

```python
from unlit.modules.resources.contract import (
    ClaimSlot,
    ClaimSlotResult,
    LimitChanged,
    ReleaseSlot,
    ReleaseSlotResult,
    ResourcesShown,
    ShowResources,
    ShowResourcesResult,
    SlotGranted,
    SlotKind,
    SlotRefused,
    SlotWithheld,
)
```

Add to `_Resources`, after `release`:

```python
    def show(self, cmd: ShowResources) -> ShowResourcesResult: ...
```

Replace the class docstring with:

```python
    """Claims and releases slots, and reads the machine's niceness for verification commands, through the resources
    module's controller, one command per call."""
```

Add after `release`:

```python
    def gate_nice(self) -> int | None:
        """Send one `ShowResources()`: a shown view's `"gate_nice"` when it is an `int` and not a `bool`; `None` for a
        view without it (the governor off), any other value, or a refused show."""
        match self._resources.show(ShowResources()):
            case ResourcesShown(view=view):
                value = view.get("gate_nice")
                if isinstance(value, int) and not isinstance(value, bool):
                    return value
        return None
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/adapters/test_resources_step_slots.py`
Expected: PASS.

- [ ] **Step 5: Lint, architecture, commit**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

```bash
git add unlit/modules/workflow/application/ports/step_slots.py unlit/modules/workflow/application/services/slot_wait.py unlit/modules/workflow/adapters/resources_step_slots.py tests/modules/workflow/adapters/test_resources_step_slots.py
git commit -m "feat(workflow): a step's slots answer the machine's gate niceness"
```

---

### Task 5: The step runner hands a suite step its niceness

**Files:**
- Modify: `unlit/modules/workflow/domain/step_run.py:9-37`
- Modify: `unlit/modules/workflow/application/services/step_runner.py:19, 47-78, 120-128, 156`
- Modify: `unlit/modules/workflow/application/services/walk_service.py:96-100, 230`
- Test: `tests/modules/workflow/application/services/test_step_runner.py`
- Test: `tests/modules/workflow/application/test_walk_task.py`

**Interfaces:**
- Consumes: `SlotWaitService.gate_nice() -> int | None` (Task 4); `VerifyService.run_suite(..., nice: int = 0)` (Task 3); `FakeCommandRunner.niceness` (Task 3); `StepCaps.gate_nice: int | None` (exists, `unlit/modules/workflow/domain/slots.py`); `with_engine_value(fn, kwargs, name, value)` (exists, `unlit/modules/workflow/application/logic/engine_arguments.py`).
- Produces: `NICE_PARAMETER = "nice"` in `unlit/modules/workflow/domain/step_run.py`; `StepSettings(story_id, subtask, run, gates_max=None, gate_nice: int | None = None)`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/workflow/application/services/test_step_runner.py`:

Replace `a_rig`'s signature and its `StepSettings(...)` argument so it reads:

```python
def a_rig(stack, *, run=True, folders=(), files=None, cancelled=None, commands=(), governed=None, stop=None,
          gates_max=None, sleeper=None, gate_nice=None):
```

and

```python
                               settings=StepSettings(STORY_ID, SUBTASK, place if run else None, gates_max, gate_nice),
```

(the rest of `a_rig` unchanged).

Append at the end of the file:

```python
NICE_MACHINE = fixed(2, 1) + "gate_nice = 7\n"


def nice_step(seen):
    def nice_step(nice=0):
        seen.append(nice)
        return {}

    return nice_step


def test_a_suite_step_gets_the_repositorys_niceness(stack):
    rig = a_rig(stack, commands=GREEN, gate_nice=10)

    outcome = rig.runner.run(verify_step(rig), SUITE)

    assert (outcome.ok, rig.w.fakes.commands.niceness) == (True, [10])


def test_a_suite_step_with_no_niceness_runs_at_its_default(stack):
    rig = a_rig(stack, commands=GREEN)

    outcome = rig.runner.run(verify_step(rig), SUITE)

    assert (outcome.ok, rig.w.fakes.commands.niceness) == (True, [0])


def test_a_suite_step_with_no_repository_value_gets_the_machines_niceness(stack):
    rig = a_rig(stack, commands=GREEN, governed=NICE_MACHINE)

    outcome = rig.runner.run(verify_step(rig), SUITE)

    assert (outcome.ok, rig.w.fakes.commands.niceness) == (True, [7])


@pytest.mark.parametrize("gate_nice", [15, 0])
def test_the_repositorys_niceness_wins_over_the_machines(stack, gate_nice):
    rig = a_rig(stack, commands=GREEN, governed=NICE_MACHINE, gate_nice=gate_nice)

    outcome = rig.runner.run(verify_step(rig), SUITE)

    assert (outcome.ok, rig.w.fakes.commands.niceness) == (True, [gate_nice])


def test_a_broken_machine_file_runs_the_suite_at_its_default_niceness(stack):
    rig = a_rig(stack, commands=GREEN, governed=BROKEN)

    outcome = rig.runner.run(verify_step(rig), SUITE)

    assert (outcome.ok, rig.w.fakes.commands.niceness) == (True, [0])


@pytest.mark.parametrize("gate_nice, seen", [
    pytest.param(10, [10], id="the engine's value"),
    pytest.param(None, [0], id="no value leaves the step's default"),
])
def test_the_engines_niceness_wins_over_args_and_the_table(stack, gate_nice, seen):
    found = []
    outcome = a_rig(stack, gate_nice=gate_nice).runner.run(Step("verify", nice_step(found), args={"nice": 3}), {"nice": 4})
    assert (outcome.ok, found) == (True, seen)


def test_a_step_that_does_not_declare_nice_is_called_without_it(stack):
    seen = []

    def step(**kwargs):
        seen.append(kwargs)
        return {}

    outcome = a_rig(stack, governed=NICE_MACHINE, gate_nice=15).runner.run(Step("verify", step), {"nice": 3})
    assert (outcome.ok, seen) == (True, [{}])
```

(`fixed` and `BROKEN` are already imported from `governed_host`; `GREEN`, `SUITE`, `verify_step` and `Step` are already defined or imported in this file. `verify_step` is a light step, so no gate slot is claimed and the broken machine file fails nothing.)

In `tests/modules/workflow/application/test_walk_task.py`, add right after `test_a_repository_whose_profile_cannot_be_read_walks_with_no_ceiling_and_one_warning`:

```python
def test_a_repository_with_gate_nice_runs_its_suite_at_that_niceness():
    w = tasking(files={REPO / "unlit.toml": "[resources]\ngate_nice = 12\n"})

    result, _ = walk(w)

    ran = [(argv, nice) for (argv, _, _), nice in zip(w.fakes.commands.calls, w.fakes.commands.niceness, strict=True)]
    assert (summary(result).status, ran) == ("done", [(["uv", "run", "pytest", "-q"], 12)])
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/services/test_step_runner.py tests/modules/workflow/application/test_walk_task.py::test_a_repository_with_gate_nice_runs_its_suite_at_that_niceness`
Expected: FAIL — every `test_step_runner.py` test errors in `a_rig` with `TypeError: StepSettings.__init__() takes from 4 to 5 positional arguments but 6 were given`; the walk test fails because the suite ran at `0`, not `12`.

- [ ] **Step 3: Write the implementation**

In `unlit/modules/workflow/domain/step_run.py`, after `RUN_ID_PARAMETER` and its docstring add:

```python
NICE_PARAMETER = "nice"
"""The parameter a step declares to be handed the niceness its verification commands run at."""
```

Replace `StepSettings` with:

```python
@dataclass(frozen=True)
class StepSettings:
    """What a step runner is bound to: the story, the subtask, the run, `None` when the walk has no run (then a step
    gets neither an attempt folder nor a run id), `gates_max`, the most `gate` slots the step runner's process may
    hold at once, `None` leaving the limit to the machine's governor, and `gate_nice`, the repository's niceness for a
    step's verification commands, `None` leaving it to the machine's."""

    story_id: str
    subtask: SubtaskFacts
    run: RunPlace | None
    gates_max: int | None = None
    gate_nice: int | None = None
```

In `unlit/modules/workflow/application/services/step_runner.py`:

Replace the `step_run` import with:

```python
from unlit.modules.workflow.domain.step_run import (
    LOG_DIR_PARAMETER,
    NICE_PARAMETER,
    RUN_ID_PARAMETER,
    StepOutcome,
    StepSettings,
)
```

In `run`'s docstring replace

```
        step's arguments are bound by name from `table` overlaid by `phase.args`; a step that declares `log_dir` gets a
        new attempt folder `<run folder>/<card>/<phase>.<n>` when there is a run, and a step that declares `run_id` gets
        the run's id; these win over `table` and `args`, and with no run the key is dropped so the step's default
        applies. No folder is made for a step that does not declare `log_dir`. A callable is named by its `__name__`,
        or its `repr` when it has none.
```

with

```
        step's arguments are bound by name from `table` overlaid by `phase.args`; a step that declares `log_dir` gets a
        new attempt folder `<run folder>/<card>/<phase>.<n>` when there is a run, a step that declares `run_id` gets
        the run's id, and a step that declares `nice` gets `settings.gate_nice`, else the machine's niceness from
        `slots.gate_nice()`, asked only for such a step and once per call; these win over `table` and `args`, and with
        no run (or no niceness) the key is dropped so the step's default applies. No folder is made for a step that does
        not declare `log_dir`. A callable is named by its `__name__`, or its `repr` when it has none.
```

In `_judge`, after the line `kwargs = with_engine_value(phase.run, kwargs, RUN_ID_PARAMETER, None if run is None else run.run_id)` add:

```python
        kwargs = with_engine_value(phase.run, kwargs, NICE_PARAMETER, self._nice(phase))
```

After `_attempt_folder` add:

```python
    def _nice(self, phase: Step) -> int | None:
        if NICE_PARAMETER not in inspect.signature(phase.run).parameters:
            return None
        if self._settings.gate_nice is not None:
            return self._settings.gate_nice
        return self._slots.gate_nice()
```

In `unlit/modules/workflow/application/services/walk_service.py`:

Replace

```python
            steps=self._steps(StepSettings(cmd.story_id, cmd.subtask, cmd.run, gates_max=caps.gates_max), cmd.stop),
```

with

```python
            steps=self._steps(
                StepSettings(cmd.story_id, cmd.subtask, cmd.run, gates_max=caps.gates_max, gate_nice=caps.gate_nice),
                cmd.stop,
            ),
```

In the `walk_subtask` docstring replace `` held by this process, and its heavy steps their `gate` slots with at most its `gates_max`; one not set is no
        project ceiling. `` with:

```
        held by this process, and its heavy steps their `gate` slots with at most its `gates_max`; one not set is no
        project ceiling. A step that declares `nice` runs at the profile's `gate_nice` when it sets one.
```

(keeping the next sentence, `The profile is read once per repository and process; …`, on the following line, rewrapped to at most 140 characters).

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/services/test_step_runner.py tests/modules/workflow/application/test_walk_task.py::test_a_repository_with_gate_nice_runs_its_suite_at_that_niceness`
Expected: PASS.

Then the whole card's file set once:

Run:
```
timeout 600 uv run pytest -q tests/modules/workflow/adapters/test_subprocess_command_runner.py \
  tests/modules/workflow/application/services/test_verify.py \
  tests/modules/workflow/application/services/test_step_runner.py \
  tests/modules/workflow/adapters/test_resources_step_slots.py \
  tests/modules/resources/application/logic/test_resources_view.py \
  tests/modules/resources/application/test_show_resources.py \
  tests/modules/workflow/application/test_verify_suite.py
```
Expected: PASS.

- [ ] **Step 5: Lint, architecture, size, commit**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

Run: `git diff --stat $(git merge-base HEAD dev)..HEAD -- unlit tests` plus the staged diff; the card's code and test lines must total at most about 300.

```bash
git add unlit/modules/workflow/domain/step_run.py unlit/modules/workflow/application/services/step_runner.py unlit/modules/workflow/application/services/walk_service.py tests/modules/workflow/application/services/test_step_runner.py tests/modules/workflow/application/test_walk_task.py
git commit -m "feat(workflow): verification commands run under nice"
```

---

## Self-review against the spec

**1. Spec coverage.**
- §0 step limit: first line of this file; Global Constraints; every run step names files or test ids only.
- §2.1 runner: Task 2 (prefix by absolute path, `nice <= 0` and no `nice` on the runner's `PATH` run as written, result is the command's own, kill path unchanged, `PATH` decided on the runner's environment). One added condition — the command's program must resolve — is Review Focus 1, so a start error stays a start error and the result never names `nice`.
- §2.2 verify: Task 3 (keyword-only `nice` on both, passed to every `run`, logs and rows as written). The spec's "test_run_suite_takes_explore_before_the_keyword_only_options keeps passing unchanged" cannot hold with a new parameter; Task 3 extends its expected shape by the one `nice` row and `explore` stays the only positional option.
- §2.3 step runner: Task 5 (`NICE_PARAMETER`, trailing `StepSettings.gate_nice`, `with_engine_value`, machine fallback only for a declaring step, once per call).
- §2.4 walk: Task 5 (forward `caps.gate_nice`), pinned by the walk test.
- §2.5 machine value: Task 4 (port, pass-through, adapter mapping) and Task 1 (view key and order, `GovernorService.view` passes `config.gate_nice`).
- §3 error table: no `nice` on PATH (Task 2 test 2), `nice` 0 (Task 2 test 3), repository `0` wins (Task 5 parametrized `0`), governor off (Task 4 `{"mode": "off"}` row; Task 5 default test), refused show (Task 4 row; Task 5 broken-file test), non-int/bool view value (Task 4 rows), a workflow binding `nice` (Task 5 `test_the_engines_niceness_wins_over_args_and_the_table`).
- §4 out of scope: `command_result.py`, `check_service.py`, `app.py`, deviations doc untouched.
- §6 tests 1-13: 1, 2, 3, 3a in Task 2; 4, 5, 6 in Task 3; 7-10 in Task 5; 11 in Task 4; 12, 13 in Task 1. `grep -rln '"costs"' tests` lists only those two files (checked).
- §7 commit message: Task 5's commit.

**2. Placeholder scan.** No TBD/TODO; every code step has its code.

**3. Type consistency.** `nice: int = 0` on `CommandRunner.run`, `SubprocessCommandRunner.run`, `FakeCommandRunner.run`, `LogsRemovedAtSecond.run`, `run_suite`, `run_commands`; `gate_nice() -> int | None` on `StepSlots`, `SlotWaitService`, `ResourcesStepSlots`; `StepSettings.gate_nice: int | None`; `resources_view(..., costs, gate_nice, load, facts)` in the function, the governor and the test.

**4. Review Focus.** Five lines above, each with its test in the owning task (1 and 2 and 3 in Task 2, 4 and 5 in Task 5).
<!-- task-pipeline: validated -->
