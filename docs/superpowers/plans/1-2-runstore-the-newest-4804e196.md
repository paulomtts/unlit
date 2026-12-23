STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

## The spec (copied from `docs/superpowers/specs/1-2-runstore-the-newest-4804e196.md`)

### 1.2 runstore: the newest step costs of the machine — design

### 0. Step limit (read first)

In every step of this card (spec, plan, implement, review) never run the whole suite (no `uv run pytest -q -n 4`) and
never a whole folder such as `tests/` or `tests/modules`: a step has a 30-minute limit, and the whole suite with the
run's temp folder on disk does not fit in it. Run only the test files this spec names (section 6), plus
`uv run ruff check` and `uv run xarch check --strict`. The run's own verify step runs the full gate after review.

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

Implement and review obey that line even where a methodology text says to run the project's whole suite.

### 1. What it delivers

The run store answers one new question: "what did the newest steps of class `kind` cost, on this machine?". The
answer is the newest `step_cost` events whose payload's `class` is `kind`, of every run and every project in
`runs.db`, newest first, as typed entries. The read is backed by a new index on `events (kind, seq)`, so it does not
scan the table.

The caller (later, the governor of task 6.4) sends `ShowStepCosts(kind, limit=50)` to `RunstoreController` and gets
`StepCostsShown(costs)` or `StepCostsRefused(kind, message)`.

### 2. Inherited constraints (parent design and plan)

Parent design: `git show docs/m08-recut-spec:docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md`.
Parent plan: `git show docs/m08-recut-spec:docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`.

| Constraint | Source |
|---|---|
| A `step_cost` payload is `{"class", "wall_seconds", "cpu_seconds", "peak_rss_kb"}`. | design §10 "Stored with the phase, as an event", line 490-491 |
| The only schema change is the additive index `events_kind_seq` on `events (kind, seq)`; `SCHEMA_VERSION` stays 1; no column on `phases`. | design §10, line 493-496; §13 question 4, line 554 |
| The read is "the newest 50 `step_cost` events of a class, of every run and project". | design §10 "Read", line 498 |
| `COST_WINDOW = 50` (the default `limit`). | plan Global Constraints, line 41; consumed as `StepCosts.recent` in plan line 660-661 |
| `step_cost` is an `EventKind`, written to `events` only, through `RecordNotice` (card 1.1, already in this branch). | design §12, line 539-541 |
| One card is at most about 300 changed lines of code and tests. | plan Global Constraints, line 22; `CLAUDE.md` "Cutting cards" |
| Before creating a file, `uv run xarch where <path>`; a new port is named by another app file in the same card. | plan Global Constraints, line 25-26 |
| No `#` comments in `unlit/` or `tests/`; docstrings state the contract only. | plan Global Constraints, line 27 |
| Tests run real code and fake only the edges; no new `Fake*` class; `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` are not edited. | plan Global Constraints, line 28-30 |
| Nothing under `tests/scenario/`; no workflow digest change; `SCHEMA_VERSION` stays 1. | plan Global Constraints, line 31 |
| Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`. | plan Global Constraints, line 32 |
| A renamed or removed test updates every row of `docs/project/engine-test-map/` naming it. | plan Global Constraints, line 33-34 |
| No test asserts on the wall clock. | plan Global Constraints, line 35 |
| The interfaces of section 4 are copied from plan Task 1.2, line 154-185. | plan Task 1.2 |

### 3. Observable behavior

### 3.1 The index

- `EVENTS` (`unlit/infra/sql/tables/events.py`) gains the statement
  `"CREATE INDEX IF NOT EXISTS events_kind_seq ON events (kind, seq)"`, after `events_project_seq`.
- After `RunsDatabase.open_db()`, `sqlite_master` holds an index `events_kind_seq` on table `events`, both for a new
  file and for an existing file stamped `SCHEMA_VERSION` that was made without it (the schema statements run on every
  `open_db`). The file's `user_version` stays `SCHEMA_VERSION` (1).
- A file read only through `open_db_for_reading()` is not required to gain the index (that path checks tables and
  columns, not indexes); the index is an optimisation, and the next writer adds it.
- The objects of `events` are now, sorted by name: indexes `events_kind_seq`, `events_project_seq`, `events_run_seq`,
  `sqlite_autoindex_events_1`; table `events`; triggers `events_no_delete`, `events_no_update`.

### 3.2 The reader port and adapter

`StepCostsReader.newest(kind: str, limit: int) -> list[Mapping[str, Any]]`, implemented by
`DbStepCostsReader(database: RunsDatabase)`:

- Returns the decoded payloads of the newest `limit` events whose `kind` column is `step_cost` and whose payload is
  valid JSON whose top-level `class` equals `kind`; newest means highest `seq` first. Every run and every project
  counts; there is no project or run filter.
- An event of another kind (for example a `warning` whose payload also carries `"class": kind`) is never returned.
- A `step_cost` row whose payload is not valid JSON, or is valid JSON but not an object, is not returned and does not
  raise.
- With no `runs.db` file, returns `[]` and creates no file and no folder.
- Writes nothing. Opens through `RunsDatabase.reading()`, so a busy database raises `StoreBusyError`, another
  `sqlite3.OperationalError` raises `StoreReadError`, a newer schema raises `StoreSchemaError`.
- `limit` is used as given; validating it is the service's job.

### 3.3 The domain value

`StepCostEntry(kind: str, wall_seconds: float, cpu_seconds: float, peak_rss_kb: int)`, a frozen dataclass in
`unlit/modules/runstore/domain/published.py`, re-exported by `unlit/modules/runstore/contract/__init__.py`. `kind` is
the class the entry was asked for (the payload's `class`).

### 3.4 The service

`StepCostsService(reader: StepCostsReader)` with `show(kind: str, limit: int) -> tuple[StepCostEntry, ...]`:

- A `limit` below 1 or above 500 is refused before anything is read: it raises `RefusedValueError("ValueError",
  <message naming the limit and the range 1 to 500>)`. `RefusedValueError` is a `ValueError`, so the card's "refuses
  with `ValueError`" holds, and the controller reports it as a refusal of kind `ValueError` (3.5).
- Otherwise it asks the reader for `newest(kind, limit)` and keeps, in the reader's order, each payload that is a
  cost:
  - `wall_seconds` and `cpu_seconds` are each an `int` or `float`, not a `bool`, finite, and above 0;
  - `peak_rss_kb` is an `int`, not a `bool`, and above 0.
- A payload that lacks any of the three fields, or holds a value that fails the rule above (zero, negative, a string,
  `null`, `true`, NaN, infinity, a fraction for `peak_rss_kb`), is dropped silently; the rest are still returned.
- Each kept payload becomes `StepCostEntry(kind=kind, wall_seconds=float(...), cpu_seconds=float(...),
  peak_rss_kb=int(...))`. Extra payload keys are ignored.
- Because the limit applies to the events read and payloads are dropped after, the answer may hold fewer than
  `limit` entries. That is the contract.
- The service needs no repository folder: the read is machine-wide.

### 3.5 Contract and controller

- `ShowStepCosts(kind: str, limit: int = 50)` in `contract/commands.py`.
- `StepCostsShown(costs: tuple[StepCostEntry, ...])` and `StepCostsRefused(kind: str, message: str)` in
  `contract/results.py`; `ShowStepCostsResult = StepCostsShown | StepCostsRefused`.
- All five names (`ShowStepCosts`, `StepCostsShown`, `StepCostsRefused`, `ShowStepCostsResult`, `StepCostEntry`)
  are importable from `unlit.modules.runstore.contract` and listed in its `__all__`.
- `RunstoreController.show_step_costs(cmd: ShowStepCosts) -> ShowStepCostsResult`:
  - success: `StepCostsShown(costs)`, `costs` as the service returns it (`()` when nothing matches or no file);
  - any error of `_REFUSED` (which already holds `StoreBusyError`, `StoreSchemaError`, `StoreReadError` and
    `RefusedValueError`): `StepCostsRefused(kind=_kind(error), message=str(error))`. `_REFUSED` is not widened.
- `RunstoreController.__init__` gains a keyword-only `step_costs: StepCostsService`.

### 3.6 Wiring

- `unlit/bootstrap/ports.py`: `RunstorePorts` gains `step_costs_reader: StepCostsReader` (this names the new port
  outside its module, which the dead-code guard needs).
- `unlit/bootstrap/app.py`: `RunstorePorts(..., step_costs_reader=DbStepCostsReader(database=database))` and
  `RunstoreController(..., step_costs=StepCostsService(ports.step_costs_reader))`. `app.runstore.show_step_costs` works
  in the wired program.

### 4. Files

- Create: `unlit/modules/runstore/adapters/db_step_costs_reader.py`,
  `unlit/modules/runstore/application/ports/step_costs_reader.py`,
  `unlit/modules/runstore/application/services/step_costs_service.py` (run `uv run xarch where <path>` for each
  first).
- Modify: `unlit/infra/sql/tables/events.py`, `unlit/modules/runstore/domain/published.py`,
  `unlit/modules/runstore/application/controller.py`, `unlit/modules/runstore/contract/commands.py`,
  `unlit/modules/runstore/contract/results.py`, `unlit/modules/runstore/contract/__init__.py`,
  `unlit/bootstrap/ports.py`, `unlit/bootstrap/app.py`.
- Test: `tests/modules/runstore/adapters/test_db_step_costs_reader.py` (new),
  `tests/modules/runstore/application/test_show_step_costs.py` (new),
  `tests/modules/runstore/adapters/test_runs_database.py` (modified).
- Docs: `docs/project/engine-test-map/test_db.md` gains an `added` row for `test_the_events_have_an_index_by_kind`,
  in the form of the existing `test_the_event_indexes_exist` row (line 158). No test is renamed or removed.

### 5. Error paths

| Condition | Observable result |
|---|---|
| No `runs.db` | `StepCostsShown(())`; no file or folder created. |
| `runs.db` written by a newer `unlit` (`user_version` above 1) | `StepCostsRefused("StoreSchemaError", <the store's message>)`. |
| Database locked past `BUSY_TIMEOUT_SECONDS` | `StepCostsRefused("StoreBusyError", ...)` (mapping already pinned by `reading()`'s tests in `test_runs_database.py`). |
| Other SQLite read error | `StepCostsRefused("StoreReadError", ...)`. |
| `limit` 0, negative, or above 500 | `StepCostsRefused("ValueError", <message>)` from the controller; `RefusedValueError` (a `ValueError`) from the service; nothing read. |
| A `step_cost` payload that is invalid JSON or not an object | Skipped by the reader; no error. |
| A `step_cost` payload of the class with a missing or non-positive field | Dropped by the service; others returned. |

### 6. Tests

Only these files are run in implement and review (section 0):
`tests/modules/runstore/adapters/test_db_step_costs_reader.py`,
`tests/modules/runstore/application/test_show_step_costs.py`,
`tests/modules/runstore/adapters/test_runs_database.py`, then `uv run ruff check` and `uv run xarch check --strict`.

The first run of the new application test fails with `ImportError: cannot import name 'ShowStepCosts'`.

### 6.1 Application tier: `tests/modules/runstore/application/test_show_step_costs.py` (new)

Tier: application. Why: the card's deliverable is a use case of the run store; this tier drives it through the real
`RunstoreController` of the wired program (`tests/modules/runstore/application/wired.py`: `wired`, `RecordedRunSeed`,
`bad_event`, `newer_store`, `RUNS_DB`) with only the edges faked, so it proves the wiring, the service rules and the
adapter together.

One `pytest.mark.parametrize` table, the ids exactly:

| id | Given | Expected |
|---|---|---|
| `the newest of every run and project` | two runs in two repositories (two projects), `step_cost` events of class `gate` interleaved between them (seeded with `bad_event(run_id, kind="step_cost", payload=json.dumps(...))`), more events than `limit` | `StepCostsShown` holding the newest `limit` of them across both runs, highest `seq` first, as `StepCostEntry` values |
| `another class is left out` | `step_cost` events of classes `gate` and `agent`, plus a `warning` whose payload carries `"class": "gate"` | asked for `gate`: only the `gate` `step_cost` entries |
| `a payload that is not a cost is skipped` | among good `gate` costs, `gate` payloads that lack `peak_rss_kb`, hold `cpu_seconds: 0`, hold `wall_seconds: "1"`, hold `peak_rss_kb: true`, and one payload that is invalid JSON | only the good entries, in order |
| `no database yet answers none` | the wired program with no run recorded and no `runs.db` | `StepCostsShown(())` and `RUNS_DB` does not exist afterwards |
| `a busy store is refused` | `newer_store()` (the module's convention for a store that refuses a read: the application tests' `refused busy` rows use it, because a real lock waits the 30 s `BUSY_TIMEOUT_SECONDS`) | `StepCostsRefused("StoreSchemaError", NEWER_REFUSAL)` |

Outside the table, one more test pins Review Focus 1:
`test_a_limit_outside_1_to_500_is_refused` parametrized over `0` and `501`: `StepCostsRefused` of kind `ValueError`
whose message names the given limit; and `1` and `500` are accepted (`StepCostsShown`).

### 6.2 Adapter tier: `tests/modules/runstore/adapters/test_db_step_costs_reader.py` (new)

Tier: adapter. Why: the SQL (kind filter, JSON class filter, order, limit, the no-file path) is the adapter's own
contract and is cheapest to pin against a real `RunsDatabase` over `tmp_path`, in the style of
`test_db_events_reader.py` (seed rows with `DbEvents`/`DbRunStore` or direct inserts on a connection from `open_db`).

- `test_the_newest_come_first_up_to_the_limit`: five `gate` costs, `limit` 3 → the payloads of the three highest
  `seq`, highest first.
- `test_only_step_costs_of_the_class_are_read`: a `warning` and a `governor_limit` with `"class": "gate"`, a
  `step_cost` of class `agent` → none returned for `gate`.
- `test_a_payload_that_is_not_a_json_object_is_not_read`: `step_cost` rows with payload `not json`, `[1]` and `3`
  beside one good row → only the good row; no error.
- `test_no_file_reads_none_and_makes_none`: `newest("gate", 50) == []` and the database path and its folder do not
  exist afterwards.
- `test_the_read_uses_the_kind_index`: `EXPLAIN QUERY PLAN` of the reader's query on a connection from `open_db`
  names `events_kind_seq` (pins design §10 "so the read below does not scan"). The plan exposes the query as a module
  constant of the adapter so the test reads the same text.

### 6.3 Adapter tier: `tests/modules/runstore/adapters/test_runs_database.py` (modified)

Tier: adapter. Why: the schema is `RunsDatabase`'s contract, already pinned in this file.

- `_EVENTS_OBJECTS` gains `("index", "events_kind_seq")` first, so `test_reopening_keeps_one_events_table_its_indexes_and_triggers`
  and `test_a_stamped_file_without_events_gains_it` expect the new index.
- `test_the_event_indexes_exist` expects `[("events_kind_seq", "events"), ("events_project_seq", "events"),
  ("events_run_seq", "events")]`. Not renamed.
- New `test_the_events_have_an_index_by_kind`, two cases: a new file after `open_db`; and a file made before the
  index (made with `open_db`, then `DROP INDEX events_kind_seq` committed, `user_version` still 1), opened again with
  `open_db`. In both, `sqlite_master` holds `("index", "events_kind_seq", "events")` and `user_version` is
  `SCHEMA_VERSION`.

### 7. Review Focus (inputs the table does not cover)

1. A `limit` of 0 or above 500 from a future caller: refused as `ValueError`, nothing read (test in 6.1).
2. A payload that is valid JSON but not an object (`[1]`, `3`) stored as a `step_cost`: skipped, not a crash (6.2).
3. A `warning` or `governor_limit` whose payload happens to carry `class`: never counted as a cost (6.1, 6.2).
4. `peak_rss_kb` sent as `true` or as a fraction, `cpu_seconds` as NaN or infinity (JSON `NaN`/`Infinity` that
   Python's `json` accepts): dropped. The plan adds `NaN` and `Infinity` payloads to the 6.1 `not a cost` row.
5. An old `runs.db` read only by readers before any writer opens it: the read still answers, without the index
   (3.1); no test needed beyond the existing reading tests, since the query is correct without it.

### 8. Out of scope

- Computing a class cost (the need per step, the 90th percentile, the defaults 2048/1024 MB, `COST_MINIMUM`): task
  6.4.
- Writing `step_cost` events (measuring with `wait4`, `Outcome.usage`, `CommandResult.usage`, recording after a
  step): task 9.3 and the tasks before it.
- `RecordNotice` and the `step_cost` `EventKind`: card 1.1, already in this branch.
- Any CLI command or `unlit status` output for step costs; any project or run filter on the read.
- Any change to `open_db_for_reading`'s current-schema check, to `SCHEMA_VERSION`, or to `_REFUSED`.

### 9. Commit

One commit: `feat(runstore): the newest step costs of a class, across runs and projects`, with the `Plan-Hash`
trailer the workflow requires and the `Co-Authored-By` trailer. All three gates green (the full suite by the verify
step, section 0).


---

# 1.2 runstore: the newest step costs of the machine Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The run store answers "what did the newest steps of class `kind` cost, on this machine?" through
`RunstoreController.show_step_costs(ShowStepCosts(kind, limit=50))`, backed by a new index `events_kind_seq`.

**Architecture:** One additive index on `events (kind, seq)`; a read port `StepCostsReader` with the SQLite adapter
`DbStepCostsReader` (kind and JSON class filter in SQL, newest first); a service `StepCostsService` that checks the
limit and keeps the payloads that are costs, turned into the domain value `StepCostEntry`; contract command and results;
the controller method; wiring in `bootstrap/`.

**Tech Stack:** Python 3.13, SQLite (stdlib `sqlite3`, JSON1 functions), pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/1-2-runstore-the-newest-4804e196.md`, copied in full above this header; the plan
argues from it.

## Global Constraints

- STEP LIMIT (above): never run `uv run pytest -q -n 4`, `tests/` or any whole folder. Run only
  `tests/modules/runstore/adapters/test_db_step_costs_reader.py`, `tests/modules/runstore/application/test_show_step_costs.py`,
  `tests/modules/runstore/adapters/test_runs_database.py`, plus `uv run ruff check` and `uv run xarch check --strict`.
- The only schema change is the additive index `events_kind_seq` on `events (kind, seq)`; `SCHEMA_VERSION` stays 1;
  no column on `phases`.
- A `step_cost` payload is `{"class", "wall_seconds", "cpu_seconds", "peak_rss_kb"}`.
- The default `limit` is 50 (`COST_WINDOW = 50` of the parent plan); a limit is accepted from 1 to 500.
- One card is at most about 300 changed lines of code and tests.
- Before creating a file, `uv run xarch where <path>` (already run for the three new source files: see Task 1 Files).
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` excepted); docstrings state the contract
  only.
- Tests run real code and fake only the edges; no new `Fake*` class; `architecture/unlit/unlit.yaml`, the guards and
  `tests/architecture/` are not edited.
- Nothing under `tests/scenario/`; no workflow digest change; `_REFUSED` is not widened; `open_db_for_reading` is not
  changed.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`.
- No test asserts on the wall clock.
- No test is renamed or removed; `docs/project/engine-test-map/test_db.md` gains one `added` row.
- One commit: `feat(runstore): the newest step costs of a class, across runs and projects`, with the `Plan-Hash`
  trailer and the `Co-Authored-By` trailer.

## Review Focus

1. A `limit` of 0 or above 500 from a future caller: refused as `ValueError` before anything is read. Pinned by
   `test_a_limit_outside_1_to_500_is_refused` (Task 1, Step 9): the refused rows run against a newer-schema store, so a
   read would have answered `StoreSchemaError` instead.
2. A `step_cost` payload that is valid JSON but not an object (`[1]`, `3`), or not JSON: skipped, no crash. Pinned by
   `test_a_payload_that_is_not_a_json_object_is_not_read` (Step 5) and the `a payload that is not a cost is skipped`
   row (Step 9).
3. A `warning` or `governor_limit` whose payload carries `"class": kind` and the full cost shape: never counted.
   Pinned by `test_only_step_costs_of_the_class_are_read` (Step 5) and the `another class is left out` row (Step 9).
4. `peak_rss_kb` as `true` or a fraction (`1.5`), `cpu_seconds` as `NaN`, `wall_seconds` as `Infinity`: dropped.
   Python's `json.dumps` writes `NaN`/`Infinity`, which SQLite's strict `json_valid` rejects, so the reader already
   skips those two rows; `StepCostEntry.from_payload` checks finiteness too, so the rule holds whatever reader is
   behind the port. All four are in the `not a cost` row (Step 9).
5. An old `runs.db` without the index, opened by a writer: gains it, `user_version` stays 1. Pinned by
   `test_the_events_have_an_index_by_kind` (Step 1). An old file read only by readers answers without the index; no
   test beyond the existing reading tests (spec 7.5).

## Design note (one placement choice)

The rule "this payload is a cost" (types, finite, above 0) is a validity rule, which `xarch where` places in `domain/`
("If it decides what is valid, it belongs in `domain/`"), not in a service. It is therefore the class method
`StepCostEntry.from_payload(kind, payload) -> StepCostEntry | None` in `domain/published.py` (a file the spec already
modifies). `StepCostsService.show` calls it and keeps the non-`None` entries in the reader's order, which is exactly
the behavior of spec 3.4.

---

## File map

| File | Change | Responsibility |
|---|---|---|
| `unlit/infra/sql/tables/events.py` | modify | the `events_kind_seq` index statement |
| `unlit/modules/runstore/domain/published.py` | modify | `StepCostEntry` and its `from_payload` rule |
| `unlit/modules/runstore/application/ports/step_costs_reader.py` | create | `StepCostsReader` Protocol |
| `unlit/modules/runstore/adapters/db_step_costs_reader.py` | create | `NEWEST_STEP_COSTS` query, `DbStepCostsReader` |
| `unlit/modules/runstore/application/services/step_costs_service.py` | create | `StepCostsService.show` |
| `unlit/modules/runstore/contract/commands.py` | modify | `ShowStepCosts` |
| `unlit/modules/runstore/contract/results.py` | modify | `StepCostsShown`, `StepCostsRefused`, `ShowStepCostsResult` |
| `unlit/modules/runstore/contract/__init__.py` | modify | re-export the five names |
| `unlit/modules/runstore/application/controller.py` | modify | `show_step_costs`, `step_costs` keyword |
| `unlit/bootstrap/ports.py` | modify | `RunstorePorts.step_costs_reader` |
| `unlit/bootstrap/app.py` | modify | wire adapter and service |
| `tests/modules/runstore/adapters/test_runs_database.py` | modify | index expectations, new index test |
| `tests/modules/runstore/adapters/test_db_step_costs_reader.py` | create | adapter tests |
| `tests/modules/runstore/application/test_show_step_costs.py` | create | use-case table |
| `docs/project/engine-test-map/test_db.md` | modify | one `added` row |

---

### Task 1: The newest step costs of a class, across runs and projects

One task, one commit (spec section 9). It runs three RED/GREEN cycles: the index, the adapter, the use case.

**Files:**
- Modify: `unlit/infra/sql/tables/events.py:17-18`
- Modify: `unlit/modules/runstore/domain/published.py` (imports at lines 1-10, append a class at the end)
- Create: `unlit/modules/runstore/application/ports/step_costs_reader.py` (`xarch where`: `application/ports/` of
  `runstore`, no I/O, no sqlite3)
- Create: `unlit/modules/runstore/adapters/db_step_costs_reader.py` (`xarch where`: `adapters/` of `runstore`)
- Create: `unlit/modules/runstore/application/services/step_costs_service.py` (`xarch where`:
  `application/services/` of `runstore`)
- Modify: `unlit/modules/runstore/contract/commands.py` (append), `unlit/modules/runstore/contract/results.py`
  (import line 5, append), `unlit/modules/runstore/contract/__init__.py`
- Modify: `unlit/modules/runstore/application/controller.py` (imports, `__init__`, new method after
  `pending_comments`)
- Modify: `unlit/bootstrap/ports.py` (import, `RunstorePorts`), `unlit/bootstrap/app.py` (imports near lines 138-173,
  `_runstore` near lines 452-562)
- Test: `tests/modules/runstore/adapters/test_runs_database.py:138-145`, `:674-682`, new test after line 683
- Test: `tests/modules/runstore/adapters/test_db_step_costs_reader.py` (new)
- Test: `tests/modules/runstore/application/test_show_step_costs.py` (new)
- Docs: `docs/project/engine-test-map/test_db.md` (after the row `` | — | added | `T::test_the_event_indexes_exist` | | ``)

**Interfaces:**
- Consumes (already in the branch): `RunsDatabase.reading()` (context manager yielding a `sqlite3.Connection` with
  `sqlite3.Row` rows; raises `StoreBusyError`, `StoreReadError`, `StoreSchemaError`; no file → in-memory, nothing
  created), `RunsDatabase.open_db()`, `RefusedValueError(kind: str, message: str)`, `_REFUSED` and `_kind` in the
  controller; test helpers `wired`, `controller`, `RecordedRunSeed`, `bad_event`, `newer_store`, `RUNS_DB`,
  `NEWER_REFUSAL` from `tests/modules/runstore/application/wired.py`; `SANDBOX` from `tests/fakes/edges.py`.
- Produces (task 6.4 relies on these):
  - `StepCostEntry(kind: str, wall_seconds: float, cpu_seconds: float, peak_rss_kb: int)`, frozen;
    `StepCostEntry.from_payload(kind: str, payload: Mapping[str, Any]) -> StepCostEntry | None`
  - `StepCostsReader.newest(kind: str, limit: int) -> list[Mapping[str, Any]]`
  - `DbStepCostsReader(database: RunsDatabase)`; module constant `NEWEST_STEP_COSTS: str`
  - `StepCostsService(reader: StepCostsReader).show(kind: str, limit: int) -> tuple[StepCostEntry, ...]`
  - `ShowStepCosts(kind: str, limit: int = 50)`
  - `StepCostsShown(costs: tuple[StepCostEntry, ...])`, `StepCostsRefused(kind: str, message: str)`,
    `ShowStepCostsResult = StepCostsShown | StepCostsRefused`
  - `RunstoreController.show_step_costs(cmd: ShowStepCosts) -> ShowStepCostsResult`
  - `RunstorePorts.step_costs_reader: StepCostsReader`

#### Cycle A: the index

- [ ] **Step 1: Write the failing index tests**

In `tests/modules/runstore/adapters/test_runs_database.py`, replace `_EVENTS_OBJECTS` (lines 138-145) with:

```python
_EVENTS_OBJECTS = [
    ("index", "events_kind_seq"),
    ("index", "events_project_seq"),
    ("index", "events_run_seq"),
    ("index", "sqlite_autoindex_events_1"),
    ("table", "events"),
    ("trigger", "events_no_delete"),
    ("trigger", "events_no_update"),
]
```

In `test_the_event_indexes_exist` (line 682), replace the assertion with:

```python
    assert indexes == [("events_kind_seq", "events"), ("events_project_seq", "events"), ("events_run_seq", "events")]
```

Directly after `test_the_event_indexes_exist` (two blank lines before and after), add:

```python
def _kind_index(connection: sqlite3.Connection) -> list[tuple[str, str, str]]:
    return [tuple(row) for row in connection.execute("SELECT type, name, tbl_name FROM sqlite_master WHERE name = 'events_kind_seq'")]


def _made_before_the_kind_index(path: Path) -> list[tuple[str, str, str]]:
    with closing(_db(path).open_db()) as connection:
        connection.execute("DROP INDEX events_kind_seq")
        connection.commit()
        return _kind_index(connection)


@pytest.mark.parametrize("given", [
    pytest.param(lambda path: [], id="a new file gains the index"),
    pytest.param(_made_before_the_kind_index, id="a stamped file made before the index gains it"),
])
def test_the_events_have_an_index_by_kind(tmp_path: Path, given: Callable[[Path], list[tuple[str, str, str]]]) -> None:
    path = _path(tmp_path)
    before = given(path)
    with closing(_db(path).open_db()) as connection:
        found = _kind_index(connection)
    assert (before, found, _user_version(path)) == ([], [("index", "events_kind_seq", "events")], SCHEMA_VERSION)
```

(`sqlite3`, `closing`, `Callable`, `Path`, `pytest`, `SCHEMA_VERSION`, `_db`, `_path`, `_user_version` are already
imported or defined in this file.)

- [ ] **Step 2: Run them to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/runstore/adapters/test_runs_database.py -k "events"`
Expected: FAIL — `test_the_event_indexes_exist`, `test_reopening_keeps_one_events_table_its_indexes_and_triggers`,
both `test_a_stamped_file_without_events_gains_it` cases miss `events_kind_seq`; both
`test_the_events_have_an_index_by_kind` cases fail (`found == []`; the second case raises
`sqlite3.OperationalError: no such index: events_kind_seq`).

- [ ] **Step 3: Add the index**

In `unlit/infra/sql/tables/events.py`, after the line
`    "CREATE INDEX IF NOT EXISTS events_project_seq ON events (project_id, seq)",` add:

```python
    "CREATE INDEX IF NOT EXISTS events_kind_seq ON events (kind, seq)",
```

- [ ] **Step 4: Run them to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/runstore/adapters/test_runs_database.py`
Expected: PASS (the whole file: the index changes no other expectation).

Then add the test-map row. In `docs/project/engine-test-map/test_db.md`, directly after the line
`` | — | added | `T::test_the_event_indexes_exist` | | `` add:

```markdown
| — | added | `T::test_the_events_have_an_index_by_kind` | the step-cost read's `events_kind_seq`, on a new file and on a stamped file made before it |
```

#### Cycle B: the reader port and adapter

- [ ] **Step 5: Write the failing adapter tests**

Create `tests/modules/runstore/adapters/test_db_step_costs_reader.py`:

```python
import json
from contextlib import closing
from pathlib import Path

from unlit.infra.ids import RandomIds
from unlit.modules.runstore.adapters.db_step_costs_reader import NEWEST_STEP_COSTS, DbStepCostsReader
from unlit.modules.runstore.adapters.runs_database import RunsDatabase

TS = "2026-10-07T12:00:00Z"


def _database(root: Path) -> RunsDatabase:
    return RunsDatabase(root / "data" / "runs.db", RandomIds())


def _cost(wall: float, kind: str = "gate") -> str:
    return json.dumps({"class": kind, "wall_seconds": wall, "cpu_seconds": 0.5, "peak_rss_kb": 2048})


def _reader(root: Path, *events: tuple[str, str]) -> DbStepCostsReader:
    """A reader of `root`'s database holding `events`, each `(kind, payload text)`, in that order, under one run."""
    database = _database(root)
    with closing(database.open_db()) as connection:
        project_id = connection.execute("INSERT INTO projects (repo_dir, created_at) VALUES ('/repo', ?)", (TS,)).lastrowid
        for run_seq, (kind, payload) in enumerate(events, start=1):
            connection.execute(
                "INSERT INTO events (project_id, run_id, run_seq, ts, kind, payload, source) VALUES (?, 'run-1', ?, ?, ?, ?, 'live')",
                (project_id, run_seq, TS, kind, payload),
            )
        connection.commit()
    return DbStepCostsReader(database=database)


def test_the_newest_come_first_up_to_the_limit(tmp_path: Path) -> None:
    reader = _reader(tmp_path, *[("step_cost", _cost(wall)) for wall in (1.0, 2.0, 3.0, 4.0, 5.0)])
    assert reader.newest("gate", 3) == [json.loads(_cost(wall)) for wall in (5.0, 4.0, 3.0)]


def test_only_step_costs_of_the_class_are_read(tmp_path: Path) -> None:
    reader = _reader(
        tmp_path,
        ("warning", _cost(1.0)),
        ("governor_limit", _cost(2.0)),
        ("step_cost", _cost(3.0, kind="agent")),
        ("step_cost", _cost(4.0)),
    )
    assert reader.newest("gate", 50) == [json.loads(_cost(4.0))]


def test_a_payload_that_is_not_a_json_object_is_not_read(tmp_path: Path) -> None:
    reader = _reader(tmp_path, ("step_cost", "not json"), ("step_cost", "[1]"), ("step_cost", "3"), ("step_cost", _cost(1.0)))
    assert reader.newest("gate", 50) == [json.loads(_cost(1.0))]


def test_no_file_reads_none_and_makes_none(tmp_path: Path) -> None:
    found = DbStepCostsReader(database=_database(tmp_path)).newest("gate", 50)
    assert (found, (tmp_path / "data").exists()) == ([], False)


def test_the_read_uses_the_kind_index(tmp_path: Path) -> None:
    with closing(_database(tmp_path).open_db()) as connection:
        plan = [row["detail"] for row in connection.execute(f"EXPLAIN QUERY PLAN {NEWEST_STEP_COSTS}", {"kind": "gate", "limit": 50})]
    assert plan == ["SEARCH events USING INDEX events_kind_seq (kind=?)"]
```

Notes for the engineer: `test_only_step_costs_of_the_class_are_read` holds one good `gate` cost beside the three that
must be left out, so it fails if the filter drops everything. The query plan asserted is the exact one SQLite 3.50
prints: a `SEARCH` on the index with no `USE TEMP B-TREE FOR ORDER BY`, which proves the index serves both the filter
and the order.

- [ ] **Step 6: Run them to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/runstore/adapters/test_db_step_costs_reader.py`
Expected: FAIL at collection with
`ModuleNotFoundError: No module named 'unlit.modules.runstore.adapters.db_step_costs_reader'`.

- [ ] **Step 7: Write the port and the adapter**

Create `unlit/modules/runstore/application/ports/step_costs_reader.py`:

```python
from collections.abc import Mapping
from typing import Any, Protocol


class StepCostsReader(Protocol):
    def newest(self, kind: str, limit: int) -> list[Mapping[str, Any]]:
        """The decoded payloads of the newest `limit` `step_cost` events whose payload is a JSON object whose `class` is
        `kind`, of every run and every project, newest first. A payload that is not a JSON object is never returned
        and raises nothing; an event of another kind is never returned. No database yet reads as none and creates
        nothing. Writes nothing. `limit` is used as given.

        A busy store raises `StoreBusyError`, another read error `StoreReadError`, a newer schema `StoreSchemaError`.
        """
        ...
```

Create `unlit/modules/runstore/adapters/db_step_costs_reader.py`:

```python
import json
from collections.abc import Mapping
from typing import Any

from unlit.modules.runstore.adapters.runs_database import RunsDatabase

NEWEST_STEP_COSTS = (
    "SELECT payload FROM events"
    " WHERE kind = 'step_cost'"
    " AND CASE WHEN json_valid(payload) THEN json_type(payload) = 'object' AND json_extract(payload, '$.class') = :kind END"
    " ORDER BY seq DESC LIMIT :limit"
)
"""The newest `:limit` payload texts of the `step_cost` events whose payload is a valid JSON object whose `class` is
`:kind`, highest `seq` first; served by the index `events_kind_seq`."""


class DbStepCostsReader:
    """The step costs of the run database, read through `database.reading()`: one connection, one snapshot, closed on
    every path. Nothing is written; with no database file nothing is created and nothing is read."""

    def __init__(self, database: RunsDatabase) -> None:
        self._database = database

    def newest(self, kind: str, limit: int) -> list[Mapping[str, Any]]:
        """The decoded payloads `NEWEST_STEP_COSTS` selects for `kind` and `limit`, newest first. Raises as
        `RunsDatabase.reading()` does."""
        with self._database.reading() as connection:
            texts = [row["payload"] for row in connection.execute(NEWEST_STEP_COSTS, {"kind": kind, "limit": limit})]
        return [json.loads(text) for text in texts]
```

(`CASE WHEN json_valid(...)` guards `json_type` and `json_extract`, which raise on text that is not JSON; SQLite does
not promise left-to-right evaluation of `AND`.)

- [ ] **Step 8: Run them to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/runstore/adapters/test_db_step_costs_reader.py`
Expected: PASS (5 passed).

#### Cycle C: the use case

- [ ] **Step 9: Write the failing use-case tests**

Create `tests/modules/runstore/application/test_show_step_costs.py`:

```python
"""Use case: show the newest step costs of a class, of every run and project on the machine."""
import json

import pytest

from tests.fakes.edges import SANDBOX
from tests.modules.runstore.application.wired import (
    NEWER_REFUSAL,
    RUNS_DB,
    RecordedRunSeed,
    bad_event,
    controller,
    newer_store,
    wired,
)
from unlit.modules.runstore.application.controller import RunstoreController
from unlit.modules.runstore.contract import ShowStepCosts, StepCostEntry, StepCostsRefused, StepCostsShown

OTHER = SANDBOX / "other"


def _payload(wall: float, kind: str = "gate", without: str | None = None, **changes: object) -> str:
    """A `step_cost` payload of class `kind` costing `wall` wall seconds, 0.5 CPU seconds and 2048 KiB, with `changes`
    applied and the key `without` left out."""
    payload = {"class": kind, "wall_seconds": wall, "cpu_seconds": 0.5, "peak_rss_kb": 2048, **changes}
    payload.pop(without, None)
    return json.dumps(payload)


def _entry(wall: float) -> StepCostEntry:
    return StepCostEntry("gate", wall, 0.5, 2048)


def _costs(*events: tuple[str, str, str], runs: tuple[RecordedRunSeed, ...] = (RecordedRunSeed("r1"),)) -> RunstoreController:
    """The wired program with `runs` recorded and then each of `events`, `(run id, kind, payload text)`, appended."""
    runstore = wired(runs=runs).runstore
    for run_id, kind, payload in events:
        bad_event(run_id, kind=kind, payload=payload)
    return runstore


def _two_projects() -> RunstoreController:
    events = [(run_id, "step_cost", _payload(wall)) for run_id, wall in (("r1", 1.0), ("r2", 2.0), ("r1", 3.0), ("r2", 4.0))]
    return _costs(*events, runs=(RecordedRunSeed("r1"), RecordedRunSeed("r2", repository=OTHER)))


def _classes() -> RunstoreController:
    return _costs(
        ("r1", "step_cost", _payload(1.0)),
        ("r1", "step_cost", _payload(2.0, kind="agent")),
        ("r1", "warning", _payload(3.0)),
        ("r1", "step_cost", _payload(4.0)),
    )


def _not_costs() -> RunstoreController:
    return _costs(
        ("r1", "step_cost", _payload(1.0)),
        ("r1", "step_cost", _payload(2.0, without="peak_rss_kb")),
        ("r1", "step_cost", _payload(3.0, cpu_seconds=0)),
        ("r1", "step_cost", _payload(4.0, wall_seconds="1")),
        ("r1", "step_cost", _payload(5.0, peak_rss_kb=True)),
        ("r1", "step_cost", _payload(6.0, peak_rss_kb=1.5)),
        ("r1", "step_cost", _payload(7.0, cpu_seconds=float("nan"))),
        ("r1", "step_cost", _payload(8.0, wall_seconds=float("inf"))),
        ("r1", "step_cost", "{not json"),
        ("r1", "step_cost", _payload(9.0)),
    )


def _newer() -> RunstoreController:
    runstore = controller()
    newer_store()
    return runstore


@pytest.mark.parametrize("given, when, then, made", [
    pytest.param(
        _two_projects, ShowStepCosts("gate", limit=3), StepCostsShown((_entry(4.0), _entry(3.0), _entry(2.0))), True,
        id="the newest of every run and project",
    ),
    pytest.param(_classes, ShowStepCosts("gate"), StepCostsShown((_entry(4.0), _entry(1.0))), True, id="another class is left out"),
    pytest.param(
        _not_costs, ShowStepCosts("gate"), StepCostsShown((_entry(9.0), _entry(1.0))), True,
        id="a payload that is not a cost is skipped",
    ),
    pytest.param(controller, ShowStepCosts("gate"), StepCostsShown(()), False, id="no database yet answers none"),
    pytest.param(_newer, ShowStepCosts("gate"), StepCostsRefused("StoreSchemaError", NEWER_REFUSAL), True, id="a busy store is refused"),
])
def test_show_step_costs_result(given, when, then, made) -> None:
    runstore = given()
    assert (runstore.show_step_costs(when), RUNS_DB.exists()) == (then, made)


def _limited(refused: bool) -> RunstoreController:
    """The wired program; with `refused`, over a newer store, so any read would answer `StoreSchemaError`."""
    return _newer() if refused else controller()


def _outside(limit: int) -> str:
    return f"limit {limit} is outside 1 to 500: the newest step costs are read 1 to 500 at a time"


@pytest.mark.parametrize("limit, refused, then", [
    pytest.param(0, True, StepCostsRefused("ValueError", _outside(0)), id="0 is refused before the store is read"),
    pytest.param(501, True, StepCostsRefused("ValueError", _outside(501)), id="501 is refused before the store is read"),
    pytest.param(1, False, StepCostsShown(()), id="1 is accepted"),
    pytest.param(500, False, StepCostsShown(()), id="500 is accepted"),
])
def test_a_limit_outside_1_to_500_is_refused(limit, refused, then) -> None:
    assert _limited(refused).show_step_costs(ShowStepCosts("gate", limit=limit)) == then
```

Notes for the engineer:
- `bad_event` appends a raw row of the given kind and payload text under the run's project; it is the module's way to
  seed events the journal would write through `RecordNotice`, with raw text the journal never writes (invalid JSON).
- The id `a busy store is refused` uses `newer_store()` by the module's convention (a real lock waits the 30 s
  `BUSY_TIMEOUT_SECONDS`); its answer is `StoreSchemaError`, as the spec's table says.
- `controller` with no runs does not create `RUNS_DB` (as `test_backup.py`'s `refused-no-database` row relies on), so
  the `no database yet` row checks that the read did not create it either.

- [ ] **Step 10: Run them to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/runstore/application/test_show_step_costs.py`
Expected: FAIL at collection with `ImportError: cannot import name 'ShowStepCosts' from 'unlit.modules.runstore.contract'`.

- [ ] **Step 11: Add the domain value**

In `unlit/modules/runstore/domain/published.py`, replace the module docstring and imports at the top (lines 1-10) with:

```python
"""The values the module hands out as they are: the records a run's journal writes, the answer to a control request,
the cost of a step, and the error a bound store raises when its lease is lost."""

import math
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Self

from unlit.kernel.stop import Command
from unlit.modules.runstore.domain.errors import LeaseLostError as LeaseLostError
from unlit.modules.runstore.domain.lease_row import ControlRow
```

Append at the end of the file:

```python
@dataclass(frozen=True)
class StepCostEntry:
    """What one step of class `kind` cost on this machine: its wall and CPU seconds and its peak resident memory in KiB,
    each above 0."""

    kind: str
    wall_seconds: float
    cpu_seconds: float
    peak_rss_kb: int

    @classmethod
    def from_payload(cls, kind: str, payload: Mapping[str, Any]) -> Self | None:
        """The entry of class `kind` a `step_cost` payload records, or `None` when it is not a cost: `wall_seconds` and
        `cpu_seconds` must each be an `int` or `float` (not a `bool`), finite and above 0, and `peak_rss_kb` an `int`
        (not a `bool`) above 0. Other keys are ignored."""
        wall, cpu, rss = payload.get("wall_seconds"), payload.get("cpu_seconds"), payload.get("peak_rss_kb")
        if not (_is_seconds(wall) and _is_seconds(cpu) and _is_kilobytes(rss)):
            return None
        return cls(kind, float(wall), float(cpu), int(rss))


def _is_seconds(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value) and value > 0


def _is_kilobytes(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0
```

- [ ] **Step 12: Add the service**

Create `unlit/modules/runstore/application/services/step_costs_service.py`:

```python
from unlit.modules.runstore.application.ports.step_costs_reader import StepCostsReader
from unlit.modules.runstore.domain.errors import RefusedValueError
from unlit.modules.runstore.domain.published import StepCostEntry


class StepCostsService:
    def __init__(self, reader: StepCostsReader) -> None:
        self._reader = reader

    def show(self, kind: str, limit: int) -> tuple[StepCostEntry, ...]:
        """The entries of the newest `limit` step costs of class `kind` on the machine, newest first, each payload that
        is not a cost (`StepCostEntry.from_payload`) dropped, so there may be fewer than `limit`.

        A `limit` below 1 or above 500 raises `RefusedValueError("ValueError", ...)` naming it, before anything is
        read. The reader's errors propagate.
        """
        if not 1 <= limit <= 500:
            raise RefusedValueError("ValueError", f"limit {limit} is outside 1 to 500: the newest step costs are read 1 to 500 at a time")
        entries = (StepCostEntry.from_payload(kind, payload) for payload in self._reader.newest(kind, limit))
        return tuple(entry for entry in entries if entry is not None)
```

- [ ] **Step 13: Add the contract**

Append to `unlit/modules/runstore/contract/commands.py`:

```python


@dataclass(frozen=True)
class ShowStepCosts:
    """Show the newest step costs of class `kind` on this machine, of every run and project, at most `limit` of them
    read; `limit` is 1 to 500."""

    kind: str
    limit: int = 50
```

In `unlit/modules/runstore/contract/results.py`, change line 5 to:

```python
from unlit.modules.runstore.domain.published import ClaimEntry, ControlRecord, HolderEntry, QueuedEntry, SavedEntry, StepCostEntry
```

and append:

```python


@dataclass(frozen=True)
class StepCostsShown:
    """The newest step costs of the class asked for, newest first; `()` when none is recorded."""

    costs: tuple[StepCostEntry, ...]


@dataclass(frozen=True)
class StepCostsRefused:
    """`show_step_costs` refused: `kind` is the refusing error's class name, `message` its text."""

    kind: str
    message: str


ShowStepCostsResult = StepCostsShown | StepCostsRefused
```

In `unlit/modules/runstore/contract/__init__.py`:
- in the `from unlit.modules.runstore.contract.commands import (...)` list, add `ShowStepCosts,` after `ShowStatus,`;
- in the `from unlit.modules.runstore.contract.results import (...)` list, add `ShowStepCostsResult,` after
  `ShowRunCheckpointResult,` and `StepCostsRefused,` and `StepCostsShown,` after `StatusShown,`;
- in the `from unlit.modules.runstore.domain.published import (...)` list, add `StepCostEntry,` after `SavedEntry,`;
- at the end of `__all__`, after `"PendingCommentsResult",`, add:

```python
    "ShowStepCosts",
    "StepCostsShown",
    "StepCostsRefused",
    "ShowStepCostsResult",
    "StepCostEntry",
```

(Ruff's `I` rule sorts the import names; run `uv run ruff check --fix` on this file if it reports an order.)

- [ ] **Step 14: Add the controller method**

In `unlit/modules/runstore/application/controller.py`:
- add the import `from unlit.modules.runstore.application.services.step_costs_service import StepCostsService` after the
  `status_service` import;
- in the contract import list add `ShowStepCosts,`, `ShowStepCostsResult,`, `StepCostsRefused,`, `StepCostsShown,`
  in sorted position (`ShowStepCosts` and `ShowStepCostsResult` after `ShowStatus`, `StepCostsRefused` and
  `StepCostsShown` after `StatusShown`);
- `__init__` gains a keyword-only parameter after `reads: RecordReadService,`:

```python
        step_costs: StepCostsService,
```

  and the body gains, after `self._reads = reads`:

```python
        self._step_costs = step_costs
```

- after `pending_comments`, before the module function `_until_refused`, add:

```python
    def show_step_costs(self, cmd: ShowStepCosts) -> ShowStepCostsResult:
        """`StepCostsShown` with the newest step costs of the class on the machine, newest first, `()` when none;
        `StepCostsRefused` with the error's class name and text for a limit outside 1 to 500 (`ValueError`) or a store
        refusal (busy, read, schema). Any other exception propagates."""
        try:
            costs = self._step_costs.show(cmd.kind, cmd.limit)
        except _REFUSED as error:
            return StepCostsRefused(kind=_kind(error), message=str(error))
        return StepCostsShown(costs)
```

- [ ] **Step 15: Wire it**

In `unlit/bootstrap/ports.py`, add after the `status_reader` import:

```python
from unlit.modules.runstore.application.ports.step_costs_reader import StepCostsReader
```

and add the last field of `RunstorePorts`, after `journal: RunJournal`:

```python
    step_costs_reader: StepCostsReader
```

In `unlit/bootstrap/app.py`:
- add `from unlit.modules.runstore.adapters.db_step_costs_reader import DbStepCostsReader` after the `db_status_reader`
  import, and `from unlit.modules.runstore.application.services.step_costs_service import StepCostsService` after the
  `status_service` import;
- in `_runstore`, in `RunstorePorts(...)`, after `journal=holds,` add:

```python
        step_costs_reader=DbStepCostsReader(database=database),
```

- in `RunstoreController(...)`, after the `reads=RecordReadService(...)` argument, add:

```python
            step_costs=StepCostsService(ports.step_costs_reader),
```

- [ ] **Step 16: Run the named tests to verify they pass**

Run: `timeout 900 uv run pytest -q tests/modules/runstore/application/test_show_step_costs.py tests/modules/runstore/adapters/test_db_step_costs_reader.py tests/modules/runstore/adapters/test_runs_database.py`
Expected: PASS (5 + 4 use-case cases, 5 adapter tests, the whole `test_runs_database.py`).

- [ ] **Step 17: Run ruff and xarch**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean. Fix every violation by its `fix:` line (never by loosening a rule). If `xarch` reports the new
port or service as unreached or forwarding-only, re-check that `RunstorePorts.step_costs_reader` names the port and the
controller calls the service; do not add a test file outside the three named ones without saying so in the report.

- [ ] **Step 18: Check the size**

Run: `git diff --stat HEAD -- unlit tests` (with the new files added: `git add -N` them first)
Expected: about 300 changed lines or fewer in total. If far above, shorten docstrings and test helpers, not tests.

- [ ] **Step 19: Commit**

The `Plan-Hash` trailer is the one the workflow's docs commit of this plan carries; read it with
`git log -1 --format='%(trailers:key=Plan-Hash,valueonly)' -- docs/superpowers/plans/1-2-runstore-the-newest-4804e196.md`.

```bash
git add unlit/infra/sql/tables/events.py \
  unlit/modules/runstore/domain/published.py \
  unlit/modules/runstore/application/ports/step_costs_reader.py \
  unlit/modules/runstore/adapters/db_step_costs_reader.py \
  unlit/modules/runstore/application/services/step_costs_service.py \
  unlit/modules/runstore/contract/commands.py \
  unlit/modules/runstore/contract/results.py \
  unlit/modules/runstore/contract/__init__.py \
  unlit/modules/runstore/application/controller.py \
  unlit/bootstrap/ports.py unlit/bootstrap/app.py \
  tests/modules/runstore/adapters/test_runs_database.py \
  tests/modules/runstore/adapters/test_db_step_costs_reader.py \
  tests/modules/runstore/application/test_show_step_costs.py \
  docs/project/engine-test-map/test_db.md
git commit -m "feat(runstore): the newest step costs of a class, across runs and projects" \
  -m "Plan-Hash: <the value read above>" \
  -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

## Self-review against the spec

- 0 Step limit: first line of this plan; Global Constraints; every run command names only the three files.
- 3.1 index: Step 3; tests Step 1 (new file, stamped file without the index, sorted `events` objects, index list,
  `user_version` 1). `open_db_for_reading` untouched.
- 3.2 reader: Step 7; tests Step 5 (newest first and limit, kind filter with `warning`/`governor_limit`, non-object
  payloads, no file, index used). Error mapping comes from `reading()` (pinned in `test_runs_database.py`) and the
  `a busy store is refused` row.
- 3.3 domain value: Step 11, re-exported in Step 13.
- 3.4 service: Step 12 (limit check before the read; the cost rule via `from_payload`, see Design note); tests Step 9.
- 3.5 contract and controller: Steps 13-14; `_REFUSED` unchanged; keyword-only `step_costs`.
- 3.6 wiring: Step 15; exercised by every Step 9 row through `wired`.
- 4 files and docs row: Step 4 (doc row), all files in the File map.
- 5 error paths: no file (row 4), newer schema (row 5), busy and read errors (`reading()`), limit (limit test),
  invalid payloads (adapter and `not a cost` rows), missing/non-positive fields (`not a cost` row).
- 6 tests: every named test and id is present with the spec's name; the first run of the application test fails with
  the `ImportError` the spec states (Step 10).
- 9 commit: Step 19.
<!-- task-pipeline: validated -->
