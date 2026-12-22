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
