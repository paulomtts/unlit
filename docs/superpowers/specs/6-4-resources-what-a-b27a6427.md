# 6.4 resources: what a step of a class costs — design

Card `b27a6427`, story `586536e9` (M08 re-cut), blocked by card `aee464a0` (6.3, done on this branch: commits
`fd32421d`, `9ed3429b`). Parent design:
`git show docs/m08-recut-spec:docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` (cited below as
"design"); parent plan: `git show docs/m08-recut-spec:docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`
(cited as "plan"), Task 6.4 at plan lines 644-672, Global Constraints at plan lines 20-42.

## 0. Step limit (read first)

**In every step of this card (spec, plan, implement, review) never run the whole suite (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/` or `tests/modules/`.** A step has a 30-minute limit, and the whole suite
with the run's temp folder on disk does not fit in it; steps of two earlier milestones were killed for this. Run only
the three test files this spec names (section 8), plus `uv run ruff check` and `uv run xarch check --strict`. The
run's own verify step runs the full gate after review. The reviewer does not run the suite either.

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

## 1. What this card delivers

The governor learns what one more step of a class costs in memory (MiB), from the `step_cost` events the run store
already keeps, and `unlit`'s resource view shows it. This is the **Read** paragraph of design section 10 (lines
498-502):

> The governor asks the run store for the newest 50 `step_cost` events of a class, of every run and project. The need
> of one step is `peak_rss_mb x max(1, ceil(cpu_seconds / wall_seconds))` [...] The cost of a class is the 90th
> percentile of those needs, or the default (2048 MB for `gate`, 1024 MB for `agent`) while fewer than 5 are recorded.

Already on the branch and consumed as is (task 1.2, design section 12 lines 537-545): the runstore command
`ShowStepCosts(kind, limit=50)`, its results `StepCostsShown(costs: tuple[StepCostEntry, ...])` (newest first) and
`StepCostsRefused(kind, message)`, and `StepCostEntry(kind, wall_seconds, cpu_seconds, peak_rss_kb)`, each value
above 0 (`unlit/modules/runstore/contract/commands.py:374`, `contract/results.py:393-407`,
`domain/published.py:118`). `RunstoreController.show_step_costs` reads every project and every run
(`unlit/modules/runstore/application/controller.py:512`). `Costs(agent_mb, gate_mb)` with `.of(kind)` already exists
in `unlit/modules/resources/domain/limits.py`.

Nothing in the app uses the cost to decide a limit yet (`read_limits` takes `Costs` as an argument; the caller comes
with story 7). This card makes the cost computable and visible.

## 2. Behavior

### 2.1 The need of one step

`need_mb(use: StepUse) -> int` is `ceil(peak_rss_kb / 1024) * max(1, ceil(cpu_seconds / wall_seconds))`
(plan line 658).

- 819200 KiB peak (800 MiB), 400 s CPU over 100 s wall: `800 * 4 = 3200`.
- A CPU time below the wall time (one process at a time) keeps the peak: 819200 KiB, 50 s CPU over 100 s wall is
  `800`.
- A peak that is not a whole MiB rounds up: 1025 KiB is 2 MiB.
- A CPU time a little above the wall time rounds the ratio up: 101 s CPU over 100 s wall doubles the peak.

`StepUse` values are each above 0 (the store guarantees it, `StepCostEntry.from_payload`); `need_mb` relies on that
and states it in its docstring. It does not validate.

### 2.2 The cost of a class

`class_cost(uses: Sequence[StepUse], default: int) -> int` (plan lines 659-660):

- fewer than `COST_MINIMUM` (5) uses: `default`, whatever the uses are;
- otherwise the 90th percentile **by nearest rank** of their needs: sort the needs ascending, the value at rank
  `r = ceil(9 * n / 10)` (1-based). Compute `r` in integers (`-(-9 * n // 10)`), never with `0.9 * n`.
  - 5 uses: rank 5, the largest;
  - 10 uses: rank 9, the ninth smallest;
  - 50 uses: rank 45.
- The order of `uses` does not matter.
- The cost may be below the default: measured steps replace the default, they are not a floor over it.

### 2.3 Constants (in `unlit/modules/resources/domain/limits.py`, one-line docstring each)

Verbatim from plan line 41:

| Constant | Value |
|---|---|
| `DEFAULT_COST_MB` | `{"agent": 1024, "gate": 2048}` (a `Mapping[SlotKind, int]`) |
| `COST_WINDOW` | `50` |
| `COST_MINIMUM` | `5` |

`StepUse(wall_seconds: float, cpu_seconds: float, peak_rss_kb: int)` is a frozen dataclass in the same file
(plan line 657).

### 2.4 Reading the recent steps of a class

A new port `StepCosts` (`application/ports/step_costs.py`) with one method,
`recent(kind: SlotKind) -> tuple[StepUse, ...]`: the newest `COST_WINDOW` measured steps of the class, of every run
and project on the machine, newest first; `()` when the store refuses (plan line 661).

Its adapter `RunstoreStepCosts(runstore)` (`adapters/runstore_step_costs.py`) sends
`ShowStepCosts(kind, COST_WINDOW)` and maps:

- `StepCostsShown(costs)`: each `StepCostEntry` to `StepUse(wall_seconds, cpu_seconds, peak_rss_kb)`, same order;
- `StepCostsRefused(...)` (a busy, unreadable or newer store): `()`. A refusal is never an error of the resource
  view: the class falls back to its default.

It declares a private `Protocol` naming only `show_step_costs`, imports only `unlit.modules.runstore.contract` from
`runstore`, and follows `unlit/modules/harness/adapters/runstore_run_folders.py` (a `match` on the result).

### 2.5 The service and the view

`MachineService(reader, machine_file, governed, temp_dir, step_costs)` gains:

- `costs() -> Costs`: `Costs(agent_mb=class_cost(step_costs.recent("agent"), DEFAULT_COST_MB["agent"]),
  gate_mb=class_cost(step_costs.recent("gate"), DEFAULT_COST_MB["gate"]))`, read at **every** call (a new step may
  have been recorded since), never cached.
- `view()`: with the governor off still `{"mode": "off"}`, reading nothing (no host file, no machine file, no store).
  Otherwise the view gains, after `"ceilings"`, `"costs": {"agent_mb": ..., "gate_mb": ...}` (`asdict(costs())`),
  the shape of design 9.4 (lines 451). With no step recorded it is `{"agent_mb": 1024, "gate_mb": 2048}`. The view's
  docstring is updated to name the new key. A refused store never turns the view into `ResourcesRefused`.

`ResourcesController` does not change. `unlit/bootstrap/app.py`: `_resources(*, settings, files, runstore)` builds
`RunstoreStepCosts(runstore)` with the `RunstoreController` that `_runstore(...)` already returns earlier in
`build_app`, and passes it to `MachineService`. `unlit/bootstrap/ports.py`: `ResourcesPorts` gains
`step_costs: StepCosts` (its docstring already says "the very objects it holds").

## 3. Files

- Create: `unlit/modules/resources/application/logic/step_cost.py` (`need_mb`, `class_cost`; pure, imports only own
  `domain/`), `unlit/modules/resources/application/ports/step_costs.py`,
  `unlit/modules/resources/adapters/runstore_step_costs.py`.
- Modify: `unlit/modules/resources/domain/limits.py`, `unlit/modules/resources/application/services/machine_service.py`,
  `unlit/bootstrap/app.py`, `unlit/bootstrap/ports.py`.
- Test: `tests/modules/resources/application/logic/test_step_cost.py` (new),
  `tests/modules/resources/adapters/test_runstore_step_costs.py` (new),
  `tests/modules/resources/application/test_show_resources.py` (modified), and one new support file beside it,
  `tests/modules/resources/application/run_events.py` (section 6).

Run `uv run xarch where <path>` before creating each file. The port is named by `machine_service.py` and the
adapter by `app.py` in this card (dead-code guard).

## 4. Inherited constraints (plan Global Constraints, lines 20-42)

- At most about 300 changed lines of code and tests; the card is green on its own.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only; each touched
  docstring is updated to the new contract.
- Tests run real code and fake only the edges. No new `Fake*` class; `architecture/unlit/unlit.yaml`, the guards and
  `tests/architecture/` are not edited.
- Nothing under `tests/scenario/` is edited. No workflow digest changes. `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`.
- A test renamed or removed updates every row of `docs/project/engine-test-map/` that names it (none is planned).
- No test asserts on the wall clock.
- Gates before the commit: `uv run ruff check`, `uv run xarch check --strict` and the named test files (section 0);
  the full `uv run pytest -q -n 4` is the verify step's.

## 5. Out of scope

- Measuring a step (`wait4`, `usage` on `Outcome`/`CommandResult`) and recording `step_cost` events: story 9
  (design 10 "Measured" and "Stored", lines 482-495).
- The `nice` of a gate command (design 10 "Nice"): story 9.
- Using the cost in a limit, a claim or `unlit status`: story 7 and later (`read_limits` already takes `Costs`).
- The runstore read itself (filtering by class, invalid payloads, the `limit` range): task 1.2, tested in
  `tests/modules/runstore/application/test_show_step_costs.py`.
- Validating `StepUse` values: the store hands only values above 0.

## 6. A deviation from the card, and why

The card says the integration row records `step_cost` notices with `RecordNotice` (task 1.1). The resources
integration tier may not import another module's `contract/`: a probe file in
`tests/modules/resources/application/` importing `unlit.modules.runstore.contract` fails `xarch check --strict`
("import here only what controller/ may; test contract/ of modules/runstore from the folder that mirrors it"), and
the profile may not be edited. That tier may touch "files and SQLite in the sandbox folder", and the runstore's own
tests already append raw `events` rows (`bad_event` in `tests/modules/runstore/application/wired.py:172`). So the
row's events are written as rows of the real run database:

- New support file `tests/modules/resources/application/run_events.py` with
  `RUNS_DB: Path = DATA / "unlit" / "runs.db"` (the run database of `wired_app()`) and
  `write_step_costs(resources: ResourcesController, events: Sequence[tuple[int, str, Mapping[str, object]]]) -> None`:
  makes `RUNS_DB`'s folder, creates `RUNS_DB` empty when missing, calls `resources.show(ShowResources())` once so the
  real store applies its schema to the empty file (`RunsDatabase.open_db_for_reading` stamps an older file through
  `open_db()`), then appends one `events` row per `(project_id, run_id, payload)`: kind `step_cost`, the payload as
  JSON text, `run_seq` one above that run's highest, `ts` `2026-01-01T00:00:00Z`, `schema` 1, `source` `live`.
  `sqlite3` connections leave foreign keys off, so no `projects` or `runs` row is needed: the reader reads `events`
  only, whatever the project.
- `newer_runs_db() -> None` in the same file: makes `RUNS_DB` with `PRAGMA user_version = 1000`, so the real store
  refuses every read (`StoreSchemaError`).

Imports of the support file: `tests.fakes.edges` (`DATA`), the resources controller and contract, `sqlite3`, `json`.
No runstore code is imported. Neither change of behavior nor a deviation from `am` follows, so
`docs/project/engine-deviations.md` is not touched.

## 7. Error paths

| Condition | Observable result |
|---|---|
| No run database at all (a new machine) | `costs` is the defaults `{"agent_mb": 1024, "gate_mb": 2048}`; no file is created |
| Fewer than 5 steps of a class recorded | that class shows its default; the other class is judged on its own steps |
| The store refuses (newer schema, busy, unreadable) | `ResourcesShown` with the default costs, never `ResourcesRefused` |
| Governor off | `{"mode": "off"}`; the store is not asked |
| A broken machine file | `ResourcesRefused("MachineConfigError", ...)` as before; the costs are not reached |

## 8. Tests

### 8.1 `tests/modules/resources/application/logic/test_step_cost.py` — unit tier (new)

Why unit: `need_mb` and `class_cost` are pure functions of `application/logic/`; the tier imports own logic and
domain only, no I/O.

- `test_the_need_multiplies_the_peak_by_the_processes_at_once`: `StepUse(100.0, 400.0, 819200)` needs `3200`.
- `test_a_cpu_time_below_the_wall_time_keeps_the_peak`: `StepUse(100.0, 50.0, 819200)` needs `800`.
- `test_a_partial_mebibyte_and_a_partial_process_round_up`: `StepUse(100.0, 101.0, 1025)` needs `4` (2 MiB x 2).
- `test_fewer_than_the_minimum_give_the_default`: four uses of needs 100..400 MiB with default 1024 give `1024`.
- `test_ten_give_the_ninth_smallest`: ten uses with needs 100, 200, ..., 1000 MiB, given shuffled, with default
  1024 give `900`.
- `test_five_give_the_largest`: five uses with needs 100..500 and default 1024 give `500` (rank 5; below the default).

### 8.2 `tests/modules/resources/adapters/test_runstore_step_costs.py` — unit tier (new)

Why unit: an adapter over another module's contract; the tier imports own adapters/ports/domain and any module's
`contract/`, and the adapter gets a stub of its client (a small class with `show_step_costs` that records the command
and returns a given result, like `_Answering` in `tests/modules/harness/adapters/test_runstore_run_folders.py`; not
named `Fake*`).

- `test_shown_costs_are_the_steps_newest_first`: the stub answers
  `StepCostsShown((StepCostEntry("gate", 2.0, 1.0, 4096), StepCostEntry("gate", 3.0, 6.0, 8192)))`; `recent("gate")`
  is `(StepUse(2.0, 1.0, 4096), StepUse(3.0, 6.0, 8192))` and the stub was asked `[ShowStepCosts("gate", 50)]`.
- `test_the_class_asked_is_the_class_sent`: `recent("agent")` sends `ShowStepCosts("agent", 50)`.
- `test_a_refused_store_gives_no_steps`: the stub answers `StepCostsRefused("StoreSchemaError", "newer")`;
  `recent("gate")` is `()`.

### 8.3 `tests/modules/resources/application/test_show_resources.py` — integration tier (modified)

Why integration: the use case "show resources" driven through the real controller, wired by `build_app` over the
real runstore and SQLite in the sandbox.

- Every existing `ResourcesShown` expectation whose mode is not `off` gains `"costs": DEFAULT_COSTS` with
  `DEFAULT_COSTS = {"agent_mb": 1024, "gate_mb": 2048}`: the rows `a machine of sixteen cores and 64 GiB`,
  `no proc at all gives the unknown machine`, `a spinning disk and the temp folder on tmpfs`,
  `fixed with numbers in the machine file`, `a machine file of only the version is the defaults`, and
  `test_an_unreadable_host_file_is_an_unknown_fact_and_no_refusal`. No test is renamed.
- `test_show_resources` reads an optional `given["step_costs"]` (the events of section 6) and an optional
  `given["newer_store"]`; it builds the controller once, seeds, then sends `when`.
- New row `the costs come from the recorded steps of every project`: governed, files `MACHINE`, events of two runs of
  two projects (`(1, "r1", ...)`, `(2, "r2", ...)`):
  - gate: r1 needs 1000, 2000, 3000 MiB (peak 1024000, 2048000, 3072000 KiB; CPU 1 s over wall 2 s); r2 needs
    4000 MiB (peak 4096000 KiB, CPU 1 s over 2 s) and 5000 MiB (peak 1280000 KiB, CPU 400 s over wall 100 s). Five
    steps, rank 5: `gate_mb` `5000`, a need of project 2 that only the CPU ratio makes the largest.
  - agent: r1 needs 500 MiB (peak 512000 KiB) and 100 MiB; r2 needs 200, 300, 400 MiB (CPU below wall). Five steps:
    `agent_mb` `500`, from project 1, below the default.
  - Expected: the `MACHINE` view of `a machine of sixteen cores and 64 GiB` with `"costs": {"agent_mb": 500,
    "gate_mb": 5000}`.
- New row `a refusing store gives the default costs`: governed, files `MACHINE`, `newer_store` set; expected the same
  view with `DEFAULT_COSTS` (a `ResourcesShown`, not a `ResourcesRefused`).
- The row `the governor off shows only the mode` keeps `ResourcesShown({"mode": "off"})`.

### 8.4 Fails with

Before implementation, `test_step_cost.py` fails with `ModuleNotFoundError: ...step_cost` (plan Task 6.4,
"Fails with"); `test_runstore_step_costs.py` with `ModuleNotFoundError: ...runstore_step_costs`; the modified rows of
`test_show_resources.py` with an assertion error (no `"costs"` key).

### 8.5 Commands a step runs

```
uv run pytest -q tests/modules/resources/application/logic/test_step_cost.py tests/modules/resources/adapters/test_runstore_step_costs.py tests/modules/resources/application/test_show_resources.py
uv run ruff check
uv run xarch check --strict
```

## 9. Commit

One commit: `feat(resources): the cost of a class is the 90th percentile of its measured steps`.

## 10. For the planner: what to watch

- The rank is integer arithmetic; a float `0.9 * n` with `math.ceil` is a review finding even where it happens to
  work.
- `costs()` is not cached: a second `show` after a new event sees it (a planner may add this as a row; it is cheap).
- The governor-off path must not reach the store: keep the early return before `costs()`.
- `write_step_costs` calls `show` once before writing rows; the seeding must not depend on any runstore code import.
- Keep the card near 300 changed lines: the existing rows change by one key each.
