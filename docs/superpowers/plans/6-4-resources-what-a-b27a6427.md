STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

> The spec this plan implements, `docs/superpowers/specs/6-4-resources-what-a-b27a6427.md`, is prepended verbatim below; the plan starts at "Implementation Plan".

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

# 6.4 resources: what a step of a class costs Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The governor computes what one more step of a class costs in MiB from the `step_cost` events the run store keeps, and `unlit`'s resource view shows it under `"costs"`.

**Architecture:** Two pure functions (`need_mb`, `class_cost`) in `resources/application/logic/step_cost.py` over a new frozen `StepUse` in `domain/limits.py`; a port `StepCosts` whose adapter `RunstoreStepCosts` wraps `RunstoreController.show_step_costs` (a refusal is `()`); `MachineService.costs()` reads both classes at every call and `view()` adds `"costs"` after `"ceilings"`. `bootstrap/app.py` hands the existing `RunstoreController` to the adapter.

**Tech Stack:** Python 3.13, pytest, SQLite (stdlib `sqlite3`, only in the integration support file), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/6-4-resources-what-a-b27a6427.md` (prepended above).

**One task, one commit.** The spec (section 9) asks for one commit, and the `xarch` dead-code guard fails on a
`step_cost.py`, port or adapter that no app code names yet, so a commit before `machine_service.py` and `app.py` use
them would not be green. The task keeps RED before GREEN for each of its three files of tests, and runs `xarch` only
after everything is wired (step 13).

## Global Constraints

- STEP LIMIT: never run `uv run pytest -q -n 4`, `tests/` or any whole folder; run only the three named test files, `uv run ruff check` and `uv run xarch check --strict`.
- At most about 300 changed lines of code and tests; the card is green on its own.
- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay).
- Docstrings state the contract only; each touched docstring is updated to the new contract.
- Tests run real code and fake only the edges. No new `Fake*` class; `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` are not edited.
- Nothing under `tests/scenario/` is edited. No workflow digest changes. `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py` (`DATA`, `SANDBOX`).
- No test asserts on the wall clock.
- `DEFAULT_COST_MB` = `{"agent": 1024, "gate": 2048}`, `COST_WINDOW` = `50`, `COST_MINIMUM` = `5`.
- The rank of the 90th percentile is integer arithmetic `-(-9 * n // 10)`; never `0.9 * n` with `math.ceil`.
- `resources` imports only `unlit.modules.runstore.contract` from `runstore`, and only in `adapters/`. The integration support file imports no runstore code.
- Commit message: `feat(resources): the cost of a class is the 90th percentile of its measured steps`.

## Review Focus

1. **A new machine with no run database:** the view shows the default costs and no `runs.db` is created by showing resources. Pinned by `test_no_run_database_gives_the_default_costs_and_makes_none` (Step 9).
2. **A step recorded between two shows:** the second show sees it; `costs()` is never cached. Pinned by `test_the_costs_are_read_at_each_show` (Step 9).
3. **The governor off with a store that would refuse:** `{"mode": "off"}` and the store is never asked. Pinned by the row `the governor off asks no store` (Step 9).
4. **One class with enough steps, the other with too few:** each class is judged on its own steps; the measured cost may be below the default. Pinned by the row `a class with too few steps keeps its default` (Step 9).
5. **Fifty steps (the full window):** rank 45, not 46 or 44. Pinned by `test_fifty_give_the_forty_fifth_smallest` (Step 1).

## File map

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/resources/domain/limits.py` | modify | `DEFAULT_COST_MB`, `COST_WINDOW`, `COST_MINIMUM`, `StepUse` |
| `unlit/modules/resources/application/logic/step_cost.py` | create | `need_mb`, `class_cost` (pure) |
| `unlit/modules/resources/application/ports/step_costs.py` | create | port `StepCosts.recent(kind)` |
| `unlit/modules/resources/adapters/runstore_step_costs.py` | create | `RunstoreStepCosts` over `show_step_costs` |
| `unlit/modules/resources/application/services/machine_service.py` | modify | `costs()`, `"costs"` in `view()` |
| `unlit/bootstrap/ports.py` | modify | `ResourcesPorts.step_costs` |
| `unlit/bootstrap/app.py` | modify | `_resources(..., runstore)` builds the adapter |
| `tests/modules/resources/application/logic/test_step_cost.py` | create | unit tier of the logic |
| `tests/modules/resources/adapters/test_runstore_step_costs.py` | create | unit tier of the adapter |
| `tests/modules/resources/application/run_events.py` | create | support: write `step_cost` rows, a newer `runs.db` |
| `tests/modules/resources/application/test_show_resources.py` | modify | integration tier: `"costs"` in every governed view, new rows |

---

### Task 1: The cost of a class is the 90th percentile of its measured steps

**Files:**
- Modify: `unlit/modules/resources/domain/limits.py` (after the `Costs` class, around line 45)
- Create: `unlit/modules/resources/application/logic/step_cost.py`
- Create: `unlit/modules/resources/application/ports/step_costs.py`
- Create: `unlit/modules/resources/adapters/runstore_step_costs.py`
- Modify: `unlit/modules/resources/application/services/machine_service.py` (imports, `__init__`, new `costs`, `view`)
- Modify: `unlit/bootstrap/ports.py:23-24` (import) and `:80-84` (`ResourcesPorts`)
- Modify: `unlit/bootstrap/app.py:99-102` (import), `:266` (call), `:325-333` (`_resources`)
- Test: `tests/modules/resources/application/logic/test_step_cost.py` (new)
- Test: `tests/modules/resources/adapters/test_runstore_step_costs.py` (new)
- Test: `tests/modules/resources/application/run_events.py` (new support file)
- Test: `tests/modules/resources/application/test_show_resources.py` (modified)

**Interfaces:**
- Consumes (already on the branch):
  - `unlit.modules.runstore.contract`: `ShowStepCosts(kind: str, limit: int = 50)`, `ShowStepCostsResult = StepCostsShown | StepCostsRefused`, `StepCostsShown(costs: tuple[StepCostEntry, ...])` (newest first), `StepCostsRefused(kind: str, message: str)`, `StepCostEntry(kind: str, wall_seconds: float, cpu_seconds: float, peak_rss_kb: int)`.
  - `RunstoreController.show_step_costs(cmd: ShowStepCosts) -> ShowStepCostsResult` (`unlit/modules/runstore/application/controller.py:512`); with no `runs.db` it reads an in-memory schema and creates no file; a `runs.db` with `PRAGMA user_version` above 1 gives `StepCostsRefused("StoreSchemaError", ...)`; an empty `runs.db` file is stamped with the schema on the first read.
  - `unlit.modules.resources.domain.limits`: `SlotKind = Literal["agent", "gate"]`, `Costs(agent_mb: int, gate_mb: int)`.
  - The store reads a `step_cost` row only when its payload is a JSON object with `"class"` equal to the kind and `wall_seconds`, `cpu_seconds` (numbers above 0) and `peak_rss_kb` (an int above 0).
- Produces:
  - `limits.DEFAULT_COST_MB: Mapping[SlotKind, int]`, `limits.COST_WINDOW: int`, `limits.COST_MINIMUM: int`, `limits.StepUse(wall_seconds: float, cpu_seconds: float, peak_rss_kb: int)` (frozen).
  - `step_cost.need_mb(use: StepUse) -> int`, `step_cost.class_cost(uses: Sequence[StepUse], default: int) -> int`.
  - `StepCosts` Protocol: `recent(self, kind: SlotKind) -> tuple[StepUse, ...]`.
  - `RunstoreStepCosts(runstore)` with `recent(kind) -> tuple[StepUse, ...]`.
  - `MachineService(reader, machine_file, governed, temp_dir, step_costs)`, `MachineService.costs() -> Costs`; `view()` gains `"costs": {"agent_mb": int, "gate_mb": int}`.
  - `ResourcesPorts(reader, machine_file, step_costs)`.
  - Test support: `run_events.RUNS_DB: Path`, `run_events.write_step_costs(resources, events) -> None`, `run_events.newer_runs_db() -> None`.

- [ ] **Step 1: Write the failing unit test of the logic**

Run first: `uv run xarch where tests/modules/resources/application/logic/test_step_cost.py` (unit tier; may import own `application/logic/` and `domain/` only).

Create `tests/modules/resources/application/logic/test_step_cost.py`:

```python
"""Unit: the memory one step needs, and the cost of a class as the 90th percentile of its measured steps."""
from unlit.modules.resources.application.logic.step_cost import class_cost, need_mb
from unlit.modules.resources.domain.limits import StepUse


def uses_of(*needs_mb: int) -> list[StepUse]:
    """One step per need in MiB, in the order given, each running one process at a time."""
    return [StepUse(10.0, 10.0, need * 1024) for need in needs_mb]


def test_the_need_multiplies_the_peak_by_the_processes_at_once():
    assert need_mb(StepUse(100.0, 400.0, 819200)) == 3200


def test_a_cpu_time_below_the_wall_time_keeps_the_peak():
    assert need_mb(StepUse(100.0, 50.0, 819200)) == 800


def test_a_partial_mebibyte_and_a_partial_process_round_up():
    assert need_mb(StepUse(100.0, 101.0, 1025)) == 4


def test_fewer_than_the_minimum_give_the_default():
    assert class_cost(uses_of(100, 200, 300, 400), 1024) == 1024


def test_ten_give_the_ninth_smallest():
    assert class_cost(uses_of(700, 100, 1000, 400, 900, 200, 600, 300, 800, 500), 1024) == 900


def test_five_give_the_largest():
    assert class_cost(uses_of(300, 500, 100, 400, 200), 1024) == 500


def test_fifty_give_the_forty_fifth_smallest():
    assert class_cost(uses_of(*range(500, 0, -10)), 1024) == 450
```

- [ ] **Step 2: Run it to verify it fails**

Run: `uv run pytest -q tests/modules/resources/application/logic/test_step_cost.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.resources.application.logic.step_cost'`.

- [ ] **Step 3: Add the constants and `StepUse`, and write the logic**

In `unlit/modules/resources/domain/limits.py`, change the imports at the top from

```python
from dataclasses import dataclass
from typing import Literal
```

to

```python
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal
```

and insert directly after the `Costs` class (after its `of` method, before `class LimitChange`):

```python
DEFAULT_COST_MB: Mapping[SlotKind, int] = {"agent": 1024, "gate": 2048}
"""The cost in MiB of one step of each class while fewer than `COST_MINIMUM` of its steps are measured."""

COST_WINDOW = 50
"""How many of the newest measured steps of a class its cost is judged on."""

COST_MINIMUM = 5
"""The fewest measured steps of a class that replace its default cost."""


@dataclass(frozen=True)
class StepUse:
    """What one measured step used: its wall and CPU seconds and its peak resident memory in KiB, each above 0."""

    wall_seconds: float
    cpu_seconds: float
    peak_rss_kb: int
```

Run: `uv run xarch where unlit/modules/resources/application/logic/step_cost.py` (pure; may import own `application/logic/` and `domain/`).

Create `unlit/modules/resources/application/logic/step_cost.py`:

```python
import math
from collections.abc import Sequence

from unlit.modules.resources.domain.limits import COST_MINIMUM, StepUse


def need_mb(use: StepUse) -> int:
    """The memory in MiB one step needs: its peak in whole MiB, rounded up, times the processes it ran at once, its CPU
    seconds over its wall seconds rounded up and at least 1. Every value of `use` must be above 0; it is not checked."""
    peak_mb = -(-use.peak_rss_kb // 1024)
    return peak_mb * max(1, math.ceil(use.cpu_seconds / use.wall_seconds))


def class_cost(uses: Sequence[StepUse], default: int) -> int:
    """`default` when fewer than `COST_MINIMUM` uses are given; otherwise the 90th percentile by nearest rank of their
    `need_mb`: of the `n` needs sorted ascending, the one at rank `ceil(9 * n / 10)` (1-based), whatever the order of
    `uses` and whether it is above `default` or below."""
    if len(uses) < COST_MINIMUM:
        return default
    needs = sorted(need_mb(use) for use in uses)
    return needs[-(-9 * len(needs) // 10) - 1]
```

- [ ] **Step 4: Run it to verify it passes**

Run: `uv run pytest -q tests/modules/resources/application/logic/test_step_cost.py`
Expected: `7 passed`.

- [ ] **Step 5: Write the failing unit test of the adapter**

Run first: `uv run xarch where tests/modules/resources/adapters/test_runstore_step_costs.py` (unit tier; may import own `adapters/`, `application/ports/`, `domain/` and any module's `contract/`; no fakes, so the client is a small stub not named `Fake*`).

Create `tests/modules/resources/adapters/test_runstore_step_costs.py`:

```python
"""Unit: `RunstoreStepCosts` asks `runstore` for the newest step costs of a class and turns a refusal into no steps."""
from unlit.modules.resources.adapters.runstore_step_costs import RunstoreStepCosts
from unlit.modules.resources.domain.limits import StepUse
from unlit.modules.runstore.contract import (
    ShowStepCosts,
    ShowStepCostsResult,
    StepCostEntry,
    StepCostsRefused,
    StepCostsShown,
)


class _Answering:
    def __init__(self, result: ShowStepCostsResult) -> None:
        self.result = result
        self.asked: list[ShowStepCosts] = []

    def show_step_costs(self, cmd: ShowStepCosts) -> ShowStepCostsResult:
        self.asked.append(cmd)
        return self.result


def test_shown_costs_are_the_steps_newest_first():
    runstore = _Answering(StepCostsShown((StepCostEntry("gate", 2.0, 1.0, 4096), StepCostEntry("gate", 3.0, 6.0, 8192))))

    recent = RunstoreStepCosts(runstore).recent("gate")

    assert (recent, runstore.asked) == ((StepUse(2.0, 1.0, 4096), StepUse(3.0, 6.0, 8192)), [ShowStepCosts("gate", 50)])


def test_the_class_asked_is_the_class_sent():
    runstore = _Answering(StepCostsShown(()))

    recent = RunstoreStepCosts(runstore).recent("agent")

    assert (recent, runstore.asked) == ((), [ShowStepCosts("agent", 50)])


def test_a_refused_store_gives_no_steps():
    runstore = _Answering(StepCostsRefused("StoreSchemaError", "newer"))

    assert RunstoreStepCosts(runstore).recent("gate") == ()
```

- [ ] **Step 6: Run it to verify it fails**

Run: `uv run pytest -q tests/modules/resources/adapters/test_runstore_step_costs.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.resources.adapters.runstore_step_costs'`.

- [ ] **Step 7: Write the port and the adapter**

Run: `uv run xarch where unlit/modules/resources/application/ports/step_costs.py` and
`uv run xarch where unlit/modules/resources/adapters/runstore_step_costs.py`.

Create `unlit/modules/resources/application/ports/step_costs.py`:

```python
from typing import Protocol

from unlit.modules.resources.domain.limits import SlotKind, StepUse


class StepCosts(Protocol):
    """The measured steps of this machine, of every run and project."""

    def recent(self, kind: SlotKind) -> tuple[StepUse, ...]:
        """The newest `COST_WINDOW` measured steps of the class `kind`, newest first; `()` when none is recorded or the
        store refuses."""
        ...
```

Create `unlit/modules/resources/adapters/runstore_step_costs.py`:

```python
from typing import Protocol

from unlit.modules.resources.domain.limits import COST_WINDOW, SlotKind, StepUse
from unlit.modules.runstore.contract import ShowStepCosts, ShowStepCostsResult, StepCostsRefused, StepCostsShown


class _Runstore(Protocol):
    def show_step_costs(self, cmd: ShowStepCosts) -> ShowStepCostsResult: ...


class RunstoreStepCosts:
    def __init__(self, runstore: _Runstore) -> None:
        self._runstore = runstore

    def recent(self, kind: SlotKind) -> tuple[StepUse, ...]:
        """The newest `COST_WINDOW` step costs of the class `kind` that `runstore` shows, newest first, as `StepUse`
        values; `()` when it refuses."""
        match self._runstore.show_step_costs(ShowStepCosts(kind, COST_WINDOW)):
            case StepCostsShown(costs):
                return tuple(StepUse(cost.wall_seconds, cost.cpu_seconds, cost.peak_rss_kb) for cost in costs)
            case StepCostsRefused():
                return ()
```

- [ ] **Step 8: Run it to verify it passes**

Run: `uv run pytest -q tests/modules/resources/adapters/test_runstore_step_costs.py`
Expected: `3 passed`.

- [ ] **Step 9: Write the support file and the failing integration rows**

Run first: `uv run xarch where tests/modules/resources/application/run_events.py` (integration support; may import the
resources controller and contract, `bootstrap/` and `tests/fakes/`; touches SQLite in the sandbox).

Why rows and not `RecordNotice`: this tier may not import `unlit.modules.runstore.contract` (spec section 6), so the
events are written as rows of the real run database, the way `bad_event` in
`tests/modules/runstore/application/wired.py:172` does. With foreign keys off (the `sqlite3` default) no `projects`
or `runs` row is needed; the store reads `events` only.

Create `tests/modules/resources/application/run_events.py`:

```python
"""The run database of the wired app, written as raw rows for the resources use case to read."""
import json
import sqlite3
from collections.abc import Mapping, Sequence
from pathlib import Path

from tests.fakes.edges import DATA
from unlit.modules.resources.application.controller import ResourcesController
from unlit.modules.resources.contract import ShowResources

RUNS_DB: Path = DATA / "unlit" / "runs.db"
"""The run database of `wired_app()`."""


def write_step_costs(resources: ResourcesController, events: Sequence[tuple[int, str, Mapping[str, object]]]) -> None:
    """Append to `RUNS_DB`'s `events` one `step_cost` row per `(project_id, run_id, payload)`, in the order given: the
    payload as JSON text, one `run_seq` above that run's highest, `ts` `2026-01-01T00:00:00Z`, `schema` 1, `source`
    `live`. `RUNS_DB` and its folder are made when missing, and one `show` of `resources`, which must be governed,
    lets the real store give the file its schema first."""
    RUNS_DB.parent.mkdir(parents=True, exist_ok=True)
    RUNS_DB.touch()
    resources.show(ShowResources())
    connection = sqlite3.connect(RUNS_DB)
    try:
        for project_id, run_id, payload in events:
            connection.execute(
                "INSERT INTO events (project_id, run_id, run_seq, ts, kind, schema, payload, source)"
                " SELECT ?, ?, COALESCE(MAX(run_seq), 0) + 1, '2026-01-01T00:00:00Z', 'step_cost', 1, ?, 'live'"
                " FROM events WHERE run_id = ?",
                (project_id, run_id, json.dumps(payload), run_id),
            )
        connection.commit()
    finally:
        connection.close()


def newer_runs_db() -> None:
    """Make `RUNS_DB` and its folder, marked as written by a newer `unlit` (`PRAGMA user_version = 1000`), so the
    real store refuses every read."""
    RUNS_DB.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(RUNS_DB)
    try:
        connection.execute("PRAGMA user_version = 1000")
        connection.commit()
    finally:
        connection.close()
```

Replace the whole of `tests/modules/resources/application/test_show_resources.py` with the file below. Compared with
the current file it: imports `run_events`; adds `DEFAULT_COSTS`, `step` and `COSTS_OF_TWO_PROJECTS`; adds
`"costs": DEFAULT_COSTS` to the six governed `ResourcesShown` expectations (no test renamed); adds the rows
`the costs come from the recorded steps of every project`, `a class with too few steps keeps its default`,
`a refusing store gives the default costs` and `the governor off asks no store`; builds the controller once in
`test_show_resources` and seeds it; and adds `test_no_run_database_gives_the_default_costs_and_makes_none` and
`test_the_costs_are_read_at_each_show`. Every other test is unchanged.

```python
"""Use case: show what the resource governor knows of the machine."""
from pathlib import Path

import pytest

from tests.fakes.edges import SANDBOX
from tests.modules.resources.application.host_files import HOST, write_host
from tests.modules.resources.application.run_events import RUNS_DB, newer_runs_db, write_step_costs
from tests.modules.resources.application.wired import controller, governed_controller_in
from unlit.modules.resources.contract import ResourcesRefused, ResourcesShown, ShowResources

MACHINE = {
    "sys/devices/system/cpu/online": "0-15\n",
    "proc/meminfo": "MemTotal:       67108864 kB\nSwapTotal:       8388608 kB\n",
}

UNREAD_LOAD = dict.fromkeys(
    ("load1", "cpu_some10", "mem_some10", "mem_some60", "mem_full10", "io_some10", "mem_available_mb", "swap_used_mb")
)

SPINNING_AND_TMPFS = MACHINE | {
    "sys/block/sda/queue/rotational": "1\n",
    "sys/block/loop0/queue/rotational": "0\n",
    "proc/mounts": "/dev/sda2 / ext4 rw,relatime 0 0\ntmpfs /tmp tmpfs rw,nosuid,nodev 0 0\n",
}

LOADED = MACHINE | {
    "proc/meminfo": "MemTotal:       67108864 kB\nMemAvailable:    2263040 kB\nSwapTotal:       8388608 kB\nSwapFree:        7864320 kB\n",
    "proc/loadavg": "0.52 0.58 0.59 1/1234 5678\n",
    "proc/pressure/cpu": "some avg10=31.00 avg60=20.00 avg300=10.00 total=1\nfull avg10=0.00 avg60=0.00 avg300=0.00 total=0\n",
    "proc/pressure/memory": "some avg10=14.20 avg60=6.00 avg300=2.00 total=1\nfull avg10=1.10 avg60=0.50 avg300=0.10 total=1\n",
    "proc/pressure/io": "some avg10=3.00 avg60=2.00 avg300=1.00 total=1\nfull avg10=1.00 avg60=0.50 avg300=0.20 total=1\n",
}

BUSIER = {
    "proc/meminfo": "MemTotal:       1048576 kB\nMemAvailable:     524288 kB\nSwapTotal:       8388608 kB\nSwapFree:        8388608 kB\n",
    "proc/loadavg": "3.25 1.00 0.50 2/1300 6000\n",
    "proc/pressure/memory": "some avg10=40.00 avg60=25.00 avg300=9.00 total=2\nfull avg10=12.50 avg60=4.00 avg300=1.00 total=2\n",
}

CONFIG: Path = SANDBOX / "config" / "config.toml"
"""The machine file of `wired_app()`."""

BROKEN = 'version = 1\n[resources]\ngates_max = "two"\n'

SIXTEEN_CORES = {"cores": 16, "ram_mb": 65536, "swap_mb": 8192, "rotational": False, "temp_on_tmpfs": False}

DEFAULT_COSTS = {"agent_mb": 1024, "gate_mb": 2048}


def step(kind: str, peak_mb: int, *, cpu_seconds: float = 1.0, wall_seconds: float = 2.0) -> dict[str, object]:
    """The payload of a `step_cost` event of the class `kind` whose peak is `peak_mb` MiB."""
    return {"class": kind, "wall_seconds": wall_seconds, "cpu_seconds": cpu_seconds, "peak_rss_kb": peak_mb * 1024}


COSTS_OF_TWO_PROJECTS = [
    (1, "r1", step("gate", 1000)),
    (1, "r1", step("gate", 2000)),
    (1, "r1", step("gate", 3000)),
    (2, "r2", step("gate", 4000)),
    (2, "r2", step("gate", 1250, cpu_seconds=400.0, wall_seconds=100.0)),
    (1, "r1", step("agent", 500)),
    (1, "r1", step("agent", 100)),
    (2, "r2", step("agent", 200)),
    (2, "r2", step("agent", 300)),
    (2, "r2", step("agent", 400)),
]


def write_config(text: str | None) -> None:
    """Write `text` as the machine file, making its folder; `None` writes nothing."""
    if text is not None:
        CONFIG.parent.mkdir(parents=True, exist_ok=True)
        CONFIG.write_text(text, encoding="utf-8")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"governed": False, "files": MACHINE}, ShowResources(), ResourcesShown({"mode": "off"}),
                 id="the governor off shows only the mode"),
    pytest.param({"governed": True, "files": MACHINE}, ShowResources(), ResourcesShown({"mode": "adaptive", "facts": {
        "cores": 16, "ram_mb": 65536, "swap_mb": 8192, "rotational": False, "temp_on_tmpfs": False}, "pressure": UNREAD_LOAD,
        "ceilings": {"agent": 8, "gate": 4}, "costs": DEFAULT_COSTS}),
                 id="a machine of sixteen cores and 64 GiB"),
    pytest.param({"governed": True, "files": {}}, ShowResources(), ResourcesShown({"mode": "adaptive", "facts": {
        "cores": 4, "ram_mb": 8192, "swap_mb": 0, "rotational": False, "temp_on_tmpfs": False}, "pressure": UNREAD_LOAD,
        "ceilings": {"agent": 2, "gate": 1}, "costs": DEFAULT_COSTS}),
                 id="no proc at all gives the unknown machine"),
    pytest.param({"governed": True, "files": SPINNING_AND_TMPFS}, ShowResources(), ResourcesShown({"mode": "adaptive", "facts": {
        "cores": 16, "ram_mb": 65536, "swap_mb": 8192, "rotational": True, "temp_on_tmpfs": True}, "pressure": UNREAD_LOAD,
        "ceilings": {"agent": 8, "gate": 2}, "costs": DEFAULT_COSTS}),
                 id="a spinning disk and the temp folder on tmpfs"),
    pytest.param({"governed": True, "files": MACHINE,
                  "config": 'version = 1\n[resources]\nmode = "fixed"\nagents_max = 3\ngates_max = 12\n'},
                 ShowResources(), ResourcesShown({"mode": "fixed", "facts": SIXTEEN_CORES, "pressure": UNREAD_LOAD,
                                                  "ceilings": {"agent": 3, "gate": 12}, "costs": DEFAULT_COSTS}),
                 id="fixed with numbers in the machine file"),
    pytest.param({"governed": True, "files": MACHINE, "config": BROKEN}, ShowResources(),
                 ResourcesRefused("MachineConfigError",
                                  f'{CONFIG}: resources.gates_max: must be an integer from 1 to 64 or "auto"'),
                 id="a broken machine file refuses naming the file and the key"),
    pytest.param({"governed": False, "files": MACHINE, "config": BROKEN}, ShowResources(),
                 ResourcesShown({"mode": "off"}),
                 id="the governor off reads no machine file"),
    pytest.param({"governed": True, "files": MACHINE, "config": "version = 1\n"}, ShowResources(),
                 ResourcesShown({"mode": "adaptive", "facts": SIXTEEN_CORES, "pressure": UNREAD_LOAD,
                                 "ceilings": {"agent": 8, "gate": 4}, "costs": DEFAULT_COSTS}),
                 id="a machine file of only the version is the defaults"),
    pytest.param({"governed": True, "files": MACHINE, "step_costs": COSTS_OF_TWO_PROJECTS}, ShowResources(),
                 ResourcesShown({"mode": "adaptive", "facts": SIXTEEN_CORES, "pressure": UNREAD_LOAD,
                                 "ceilings": {"agent": 8, "gate": 4}, "costs": {"agent_mb": 500, "gate_mb": 5000}}),
                 id="the costs come from the recorded steps of every project"),
    pytest.param({"governed": True, "files": MACHINE,
                  "step_costs": [(1, "r1", step("gate", 600))] * 5 + [(1, "r1", step("agent", 9000))]},
                 ShowResources(),
                 ResourcesShown({"mode": "adaptive", "facts": SIXTEEN_CORES, "pressure": UNREAD_LOAD,
                                 "ceilings": {"agent": 8, "gate": 4}, "costs": {"agent_mb": 1024, "gate_mb": 600}}),
                 id="a class with too few steps keeps its default"),
    pytest.param({"governed": True, "files": MACHINE, "newer_store": True}, ShowResources(),
                 ResourcesShown({"mode": "adaptive", "facts": SIXTEEN_CORES, "pressure": UNREAD_LOAD,
                                 "ceilings": {"agent": 8, "gate": 4}, "costs": DEFAULT_COSTS}),
                 id="a refusing store gives the default costs"),
    pytest.param({"governed": False, "files": MACHINE, "newer_store": True}, ShowResources(),
                 ResourcesShown({"mode": "off"}),
                 id="the governor off asks no store"),
])
def test_show_resources(given, when, then):
    write_host(HOST, given["files"])
    write_config(given.get("config"))
    if given.get("newer_store"):
        newer_runs_db()
    resources = controller(governed=given["governed"])
    if "step_costs" in given:
        write_step_costs(resources, given["step_costs"])

    assert resources.show(when) == then


def test_no_run_database_gives_the_default_costs_and_makes_none():
    write_host(HOST, MACHINE)

    shown = controller(governed=True).show(ShowResources())

    assert (shown.view["costs"], RUNS_DB.exists()) == (DEFAULT_COSTS, False)


def test_the_costs_are_read_at_each_show():
    write_host(HOST, MACHINE)
    resources = controller(governed=True)
    write_step_costs(resources, [(1, "r1", step("gate", 3000))] * 4)
    first = resources.show(ShowResources()).view["costs"]

    write_step_costs(resources, [(1, "r1", step("gate", 3000))])

    assert (first, resources.show(ShowResources()).view["costs"]) == (DEFAULT_COSTS, {"agent_mb": 1024, "gate_mb": 3000})


def test_the_facts_are_read_once():
    write_host(HOST, MACHINE)
    resources = controller(governed=True)
    first = resources.show(ShowResources())

    write_host(HOST, {"proc/meminfo": "MemTotal:       1048576 kB\n"})

    assert resources.show(ShowResources()) == first


def test_the_temp_folder_checked_is_the_one_of_the_settings():
    write_host(HOST, MACHINE | {"proc/mounts": "/dev/sda2 / ext4 rw 0 0\ntmpfs /run/user/1000 tmpfs rw 0 0\n"})

    shown = governed_controller_in(Path("/run/user/1000/scratch")).show(ShowResources())

    assert shown.view["facts"]["temp_on_tmpfs"] is True


def test_the_pressure_is_read_at_each_call():
    write_host(HOST, LOADED)
    resources = controller(governed=True)
    first = resources.show(ShowResources()).view

    write_host(HOST, BUSIER)
    second = resources.show(ShowResources()).view

    assert first["pressure"] == {
        "load1": 0.52, "cpu_some10": 31.0, "mem_some10": 14.2, "mem_some60": 6.0, "mem_full10": 1.1, "io_some10": 3.0,
        "mem_available_mb": 2210, "swap_used_mb": 512}
    assert second["pressure"] == {
        "load1": 3.25, "cpu_some10": 31.0, "mem_some10": 40.0, "mem_some60": 25.0, "mem_full10": 12.5, "io_some10": 3.0,
        "mem_available_mb": 512, "swap_used_mb": 0}
    assert second["facts"] == first["facts"]


def test_an_unreadable_host_file_is_an_unknown_fact_and_no_refusal():
    (HOST / "proc" / "meminfo").mkdir(parents=True)
    (HOST / "sys" / "devices" / "system" / "cpu" / "online").mkdir(parents=True)

    shown = controller(governed=True).show(ShowResources())

    assert not isinstance(shown, ResourcesRefused)
    assert shown == ResourcesShown({"mode": "adaptive", "facts": {
        "cores": 4, "ram_mb": 8192, "swap_mb": 0, "rotational": False, "temp_on_tmpfs": False}, "pressure": UNREAD_LOAD,
        "ceilings": {"agent": 2, "gate": 1}, "costs": DEFAULT_COSTS})


def test_a_machine_file_that_is_not_toml_refuses():
    write_host(HOST, MACHINE)
    write_config("version = ")

    shown = controller(governed=True).show(ShowResources())

    assert isinstance(shown, ResourcesRefused)
    assert shown.kind == "MachineConfigError"
    assert shown.message.startswith(f"{CONFIG}: is not TOML: ")


def test_a_fixed_machine_file_is_seen_at_the_next_show():
    write_host(HOST, MACHINE)
    write_config(BROKEN)
    resources = controller(governed=True)
    refused = resources.show(ShowResources())

    write_config('version = 1\n[resources]\nmode = "fixed"\n')

    assert isinstance(refused, ResourcesRefused)
    assert resources.show(ShowResources()).view["mode"] == "fixed"


def test_a_machine_file_changed_after_a_good_show_is_not_read_again():
    write_host(HOST, MACHINE)
    write_config('version = 1\n[resources]\nmode = "fixed"\n')
    resources = controller(governed=True)
    first = resources.show(ShowResources())

    write_config(BROKEN)

    assert resources.show(ShowResources()) == first
```

The numbers of `COSTS_OF_TWO_PROJECTS`: gate needs 1000, 2000, 3000 (r1, CPU 1 s over wall 2 s keeps the peak), 4000
and 1250 x ceil(400/100) = 5000 (r2); five steps, rank 5, so `gate_mb` 5000, a need of project 2 that only the CPU
ratio makes the largest. Agent needs 500, 100 (r1) and 200, 300, 400 (r2); rank 5, so `agent_mb` 500, from project 1,
below the default.

- [ ] **Step 10: Run it to verify it fails**

Run: `uv run pytest -q tests/modules/resources/application/test_show_resources.py`
Expected: FAIL. The six modified governed rows/tests, `a refusing store gives the default costs` and
`test_no_run_database_gives_the_default_costs_and_makes_none` fail with `AssertionError` / `KeyError: 'costs'` (no
`"costs"` key); the rows that seed steps and `test_the_costs_are_read_at_each_show` fail with
`sqlite3.OperationalError: no such table: events` (no `show` reaches the store yet, so the empty `runs.db` gets no
schema). The `off` rows, `the governor off asks no store` and the unchanged tests pass.

- [ ] **Step 11: Wire the cost into the service and the app**

In `unlit/modules/resources/application/services/machine_service.py`:

Replace the imports block

```python
from dataclasses import asdict

from unlit.modules.resources.application.logic.ceilings import ceilings
from unlit.modules.resources.application.logic.host_text import is_rotational, on_tmpfs, read_facts, read_load
from unlit.modules.resources.application.logic.machine_config import read_machine_config
from unlit.modules.resources.application.ports.host_reader import HostReader
from unlit.modules.resources.application.ports.machine_file import MachineFile
from unlit.modules.resources.domain.host import HostFacts, HostLoad
from unlit.modules.resources.domain.limits import MachineConfig
```

with

```python
from dataclasses import asdict

from unlit.modules.resources.application.logic.ceilings import ceilings
from unlit.modules.resources.application.logic.host_text import is_rotational, on_tmpfs, read_facts, read_load
from unlit.modules.resources.application.logic.machine_config import read_machine_config
from unlit.modules.resources.application.logic.step_cost import class_cost
from unlit.modules.resources.application.ports.host_reader import HostReader
from unlit.modules.resources.application.ports.machine_file import MachineFile
from unlit.modules.resources.application.ports.step_costs import StepCosts
from unlit.modules.resources.domain.host import HostFacts, HostLoad
from unlit.modules.resources.domain.limits import DEFAULT_COST_MB, Costs, MachineConfig
```

Replace `__init__`

```python
    def __init__(self, reader: HostReader, machine_file: MachineFile, governed: bool, temp_dir: str) -> None:
        self._reader = reader
        self._machine_file = machine_file
        self._governed = governed
        self._temp_dir = temp_dir
        self._facts: HostFacts | None = None
        self._config: MachineConfig | None = None
```

with

```python
    def __init__(
        self, reader: HostReader, machine_file: MachineFile, governed: bool, temp_dir: str, step_costs: StepCosts
    ) -> None:
        self._reader = reader
        self._machine_file = machine_file
        self._governed = governed
        self._temp_dir = temp_dir
        self._step_costs = step_costs
        self._facts: HostFacts | None = None
        self._config: MachineConfig | None = None
```

Insert this method between `load` and `view`:

```python
    def costs(self) -> Costs:
        """The cost in MiB of one step of each class: `class_cost` of the class's `recent` measured steps with its
        `DEFAULT_COST_MB` as the default, read at every call; a refusing store gives the defaults."""
        recent = self._step_costs.recent
        return Costs(
            agent_mb=class_cost(recent("agent"), DEFAULT_COST_MB["agent"]),
            gate_mb=class_cost(recent("gate"), DEFAULT_COST_MB["gate"]),
        )
```

Replace `view`

```python
    def view(self) -> dict[str, object]:
        """`{"mode": "off"}` when the governor is off, reading nothing; otherwise
        `{"mode": ..., "facts": {...}, "pressure": {...}, "ceilings": {"agent": ..., "gate": ...}}` with the mode of
        `config()`, the fields of `facts()` and of `load()`, and the ceilings of that config on those facts. Raises
        the `MachineConfigError` of `config()`."""
        if not self._governed:
            return {"mode": "off"}
        config = self.config()
        facts = self.facts()
        return {
            "mode": config.mode,
            "facts": asdict(facts),
            "pressure": asdict(self.load()),
            "ceilings": asdict(ceilings(config, facts)),
        }
```

with

```python
    def view(self) -> dict[str, object]:
        """`{"mode": "off"}` when the governor is off, reading nothing; otherwise `{"mode": ..., "facts": {...},
        "pressure": {...}, "ceilings": {"agent": ..., "gate": ...}, "costs": {"agent_mb": ..., "gate_mb": ...}}` with
        the mode of `config()`, the fields of `facts()` and of `load()`, the ceilings of that config on those facts and
        the fields of `costs()`. Raises the `MachineConfigError` of `config()`, before any cost is read."""
        if not self._governed:
            return {"mode": "off"}
        config = self.config()
        facts = self.facts()
        return {
            "mode": config.mode,
            "facts": asdict(facts),
            "pressure": asdict(self.load()),
            "ceilings": asdict(ceilings(config, facts)),
            "costs": asdict(self.costs()),
        }
```

In `unlit/bootstrap/ports.py`, after line 24
(`from unlit.modules.resources.application.ports.machine_file import MachineFile`) add

```python
from unlit.modules.resources.application.ports.step_costs import StepCosts
```

and change `ResourcesPorts` to

```python
@dataclass(frozen=True)
class ResourcesPorts:
    """The adapters the resources module's service runs on: the very objects it holds."""

    reader: HostReader
    machine_file: MachineFile
    step_costs: StepCosts
```

In `unlit/bootstrap/app.py`:

After `from unlit.modules.resources.adapters.folder_host_reader import FolderHostReader` (line 99) add

```python
from unlit.modules.resources.adapters.runstore_step_costs import RunstoreStepCosts
```

Change line 266 from

```python
    resources_ports, resources = _resources(settings=settings, files=files)
```

to

```python
    resources_ports, resources = _resources(settings=settings, files=files, runstore=runstore)
```

and replace `_resources`

```python
def _resources(*, settings: Settings, files: LocalFiles) -> tuple[ResourcesPorts, ResourcesController]:
    ports = ResourcesPorts(
        reader=FolderHostReader(files, settings.host_root),
        machine_file=TomlMachineFile(files, settings.config_dir),
    )

    return ports, ResourcesController(
        MachineService(ports.reader, ports.machine_file, settings.resources, str(settings.temp_dir))
    )
```

with

```python
def _resources(
    *, settings: Settings, files: LocalFiles, runstore: RunstoreController
) -> tuple[ResourcesPorts, ResourcesController]:
    ports = ResourcesPorts(
        reader=FolderHostReader(files, settings.host_root),
        machine_file=TomlMachineFile(files, settings.config_dir),
        step_costs=RunstoreStepCosts(runstore),
    )

    return ports, ResourcesController(
        MachineService(ports.reader, ports.machine_file, settings.resources, str(settings.temp_dir), ports.step_costs)
    )
```

(`RunstoreController` is already imported in `app.py` at line 168; `runstore` is the controller `_runstore(...)`
returns at line 258.)

- [ ] **Step 12: Run the three test files to verify they pass**

Run: `uv run pytest -q tests/modules/resources/application/logic/test_step_cost.py tests/modules/resources/adapters/test_runstore_step_costs.py tests/modules/resources/application/test_show_resources.py`
Expected: all pass (7 + 3 + 21 = 31 passed).

- [ ] **Step 13: Run ruff and xarch**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no violation. If it reports a docstring or import rule, fix the named file; never edit
`architecture/unlit/unlit.yaml`, a guard or `tests/architecture/`. Do not run the whole suite (the verify step does).

- [ ] **Step 14: Commit**

```bash
git add unlit/modules/resources/domain/limits.py \
  unlit/modules/resources/application/logic/step_cost.py \
  unlit/modules/resources/application/ports/step_costs.py \
  unlit/modules/resources/adapters/runstore_step_costs.py \
  unlit/modules/resources/application/services/machine_service.py \
  unlit/bootstrap/ports.py unlit/bootstrap/app.py \
  tests/modules/resources/application/logic/test_step_cost.py \
  tests/modules/resources/adapters/test_runstore_step_costs.py \
  tests/modules/resources/application/run_events.py \
  tests/modules/resources/application/test_show_resources.py
git commit -m "feat(resources): the cost of a class is the 90th percentile of its measured steps"
```

---

## Self-review against the spec

- **§0 step limit:** first line of this file; every run command names files; Global Constraints repeat it.
- **§2.1 `need_mb`:** Step 3; the four examples are the first three unit tests (the 101 s / 1025 KiB case covers both
  roundings at once, as the spec's §8.1 does).
- **§2.2 `class_cost`:** Step 3, integer rank `-(-9 * n // 10)`; 4 → default, 5 → largest (below the default), 10 →
  ninth, 50 → 45th (Review Focus 5), shuffled order.
- **§2.3 constants and `StepUse`:** Step 3, one-line docstring each, values verbatim.
- **§2.4 port and adapter:** Step 7; private `Protocol` naming only `show_step_costs`, imports only
  `unlit.modules.runstore.contract`, `match` on the result; tests of Step 5 match §8.2 exactly.
- **§2.5 service and view:** Step 11; `costs()` uncached (Review Focus 2), early return before `costs()` for off
  (Review Focus 3), `"costs"` after `"ceilings"`, docstring names the key; `ResourcesController` unchanged;
  `app.py` and `ports.py` changed as specified.
- **§6 support file:** Step 9; `RUNS_DB`, `write_step_costs` (touch, one `show`, rows with the given columns),
  `newer_runs_db` (`user_version = 1000`); imports `tests.fakes.edges`, the resources controller and contract,
  `sqlite3`, `json` only.
- **§7 error paths:** no database → defaults and no file (Review Focus 1); too few of one class (Review Focus 4);
  refusing store → `ResourcesShown` with defaults; governor off → `{"mode": "off"}` and no store; broken machine file
  → the existing refusal row, `config()` raises before `costs()`.
- **§8.3 rows:** the six named expectations gain `DEFAULT_COSTS`; no test renamed; the two named new rows plus the
  Review Focus rows and tests.
- **§8.4 fails with:** Step 2, Step 6, Step 10 (the seeding rows fail with `OperationalError`, noted).
- **§9 one commit:** Step 14, message verbatim.
- **Placeholders:** none; every code step has its code. **Types:** `StepUse`, `need_mb`, `class_cost`, `StepCosts.recent`,
  `RunstoreStepCosts`, `MachineService.costs`, `ResourcesPorts.step_costs` are named the same in every step.
- **Size:** about 30 lines in `unlit/` logic and domain, 30 in port and adapter, 20 in the service, 10 in bootstrap,
  about 45 + 40 + 50 new test lines and about 70 changed in `test_show_resources.py`: near 300.
<!-- task-pipeline: validated -->
