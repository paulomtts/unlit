# 1.2 runstore: the newest step costs of the machine — design

## 0. Step limit (read first)

In every step of this card (spec, plan, implement, review) never run the whole suite (no `uv run pytest -q -n 4`) and
never a whole folder such as `tests/` or `tests/modules`: a step has a 30-minute limit, and the whole suite with the
run's temp folder on disk does not fit in it. Run only the test files this spec names (section 6), plus
`uv run ruff check` and `uv run xarch check --strict`. The run's own verify step runs the full gate after review.

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

Implement and review obey that line even where a methodology text says to run the project's whole suite.

## 1. What it delivers

The run store answers one new question: "what did the newest steps of class `kind` cost, on this machine?". The
answer is the newest `step_cost` events whose payload's `class` is `kind`, of every run and every project in
`runs.db`, newest first, as typed entries. The read is backed by a new index on `events (kind, seq)`, so it does not
scan the table.

The caller (later, the governor of task 6.4) sends `ShowStepCosts(kind, limit=50)` to `RunstoreController` and gets
`StepCostsShown(costs)` or `StepCostsRefused(kind, message)`.

## 2. Inherited constraints (parent design and plan)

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

## 3. Observable behavior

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

## 4. Files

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

## 5. Error paths

| Condition | Observable result |
|---|---|
| No `runs.db` | `StepCostsShown(())`; no file or folder created. |
| `runs.db` written by a newer `unlit` (`user_version` above 1) | `StepCostsRefused("StoreSchemaError", <the store's message>)`. |
| Database locked past `BUSY_TIMEOUT_SECONDS` | `StepCostsRefused("StoreBusyError", ...)` (mapping already pinned by `reading()`'s tests in `test_runs_database.py`). |
| Other SQLite read error | `StepCostsRefused("StoreReadError", ...)`. |
| `limit` 0, negative, or above 500 | `StepCostsRefused("ValueError", <message>)` from the controller; `RefusedValueError` (a `ValueError`) from the service; nothing read. |
| A `step_cost` payload that is invalid JSON or not an object | Skipped by the reader; no error. |
| A `step_cost` payload of the class with a missing or non-positive field | Dropped by the service; others returned. |

## 6. Tests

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

## 7. Review Focus (inputs the table does not cover)

1. A `limit` of 0 or above 500 from a future caller: refused as `ValueError`, nothing read (test in 6.1).
2. A payload that is valid JSON but not an object (`[1]`, `3`) stored as a `step_cost`: skipped, not a crash (6.2).
3. A `warning` or `governor_limit` whose payload happens to carry `class`: never counted as a cost (6.1, 6.2).
4. `peak_rss_kb` sent as `true` or as a fraction, `cpu_seconds` as NaN or infinity (JSON `NaN`/`Infinity` that
   Python's `json` accepts): dropped. The plan adds `NaN` and `Infinity` payloads to the 6.1 `not a cost` row.
5. An old `runs.db` read only by readers before any writer opens it: the read still answers, without the index
   (3.1); no test needed beyond the existing reading tests, since the query is correct without it.

## 8. Out of scope

- Computing a class cost (the need per step, the 90th percentile, the defaults 2048/1024 MB, `COST_MINIMUM`): task
  6.4.
- Writing `step_cost` events (measuring with `wait4`, `Outcome.usage`, `CommandResult.usage`, recording after a
  step): task 9.3 and the tasks before it.
- `RecordNotice` and the `step_cost` `EventKind`: card 1.1, already in this branch.
- Any CLI command or `unlit status` output for step costs; any project or run filter on the read.
- Any change to `open_db_for_reading`'s current-schema check, to `SCHEMA_VERSION`, or to `_REFUSED`.

## 9. Commit

One commit: `feat(runstore): the newest step costs of a class, across runs and projects`, with the `Plan-Hash`
trailer the workflow requires and the `Co-Authored-By` trailer. All three gates green (the full suite by the verify
step, section 0).
