# 1.4 runstore: its adapters read its own records — design spec

Card: `b2d56d81-1856-496c-b204-fe79ac08ca6d`, Plan-Key `bootstrap-untangle/store-repoint`. Kind: refactor.

Parent spec: `docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md` on the local branch
`docs/bootstrap-untangle-spec` (read it with `git show docs/bootstrap-untangle-spec:<path>`). Parent plan:
`docs/superpowers/plans/2026-12-27-bootstrap-untangle.md`, section "`store-repoint`" and "Rules that bind every task",
same branch. Where this spec and the plan differ, the card (and so this spec) is right.

## 1. Goal

No file of `unlit/modules/runstore/`, of `tests/modules/runstore/` or of `tests/soak/runstore/` imports
`unlit.modules.runs`. Runstore's adapters and the replay build and return the records of runstore's own domain
(`runstore/domain/run_tree.py`, `runstore/domain/run_config.py`, added by card 1.3), not the twins in
`runs/domain/models.py`.

Inherited constraints:

- `R-CYCLE` (parent spec, line 44): no file of `unlit/modules/runstore/` or `tests/modules/runstore/` imports
  `unlit.modules.runs`. This card delivers the runstore half; the "no cycle" half waits for later cards.
- `R-SAME` (parent spec, line 51): every contract of section 8 (line 426 on) holds, pinned by tests none of which is
  edited but for the lines this spec names.
- Section 5.1 (parent spec, lines 257–278), its last three bullets: "The six adapters that import the records take them
  from `runstore/domain/`"; `run_replay.py` moves to `runstore/domain/` with its test, because it touches no database,
  file or clock and folds journal lines into a run tree (a state transition); repointing and the move are one task
  because the tests compare trees by equality.
- D1 (parent spec, lines 136–178): two record sets with the same fields, constraints, defaults and class names; they
  meet only through the dict mapping in `bootstrap/runstore_run_records.py` (`run.model_dump(mode="json")` in,
  `Run.model_validate(...)` out). That seam is already dict-only, so nothing outside runstore sees the class change.

## 2. Observable behaviour

Nothing a user, caller or stored file can observe changes:

- Every row written to the runs database, every journal line, every answer of every runstore service and every CLI
  output is byte-for-byte what it is before the card.
- Every `ValidationError` a malformed row or journal line raises reads the same (the 1.3 records carry the same class
  names, fields and constraints as `runs/domain/models.py`, parent spec 5.1 line 266).
- The `am` recordings in `tests/recordings/` still load to the same trees (`test_recording_loads.py`).
- `RunReplay` keeps its class name, constructor, methods (`replay`, `diverging`, ...) and errors (`JournalError`,
  `Mismatch`); only its module path changes, from `unlit.modules.runstore.adapters.run_replay` to
  `unlit.modules.runstore.domain.run_replay`. There is no re-export at the old path.
- The records an adapter returns are instances of `unlit.modules.runstore.domain.run_tree.*` (equal, field by field,
  to what the `runs` twins held). Within runstore and its tests, equality compares runstore records with runstore
  records only.

Error paths: unchanged. No new error, no new refusal. The one structural guard the card meets is xarch's
`parts.adapters.imports.must`: once `run_replay.py` imports no contract it is refused in `adapters/`, which is why it
moves to `domain/`. In `domain/` it must import only runstore's `domain/`, `kernel/` and `kernel/logic/`, and use none
of the `uses.never` names (no clock, no I/O); it already does neither.

## 3. Changes

Production (import lines and one move only; no body edit):

| File | Change |
|---|---|
| `unlit/modules/runstore/adapters/db_run_holds.py` | records from `runstore.domain.run_tree`; `RunReplay` from `runstore.domain.run_replay` |
| `unlit/modules/runstore/adapters/db_run_rows.py` | records from `runstore.domain.run_tree` |
| `unlit/modules/runstore/adapters/db_run_store.py` | records from `runstore.domain.run_tree`; `RunReplay` from `runstore.domain.run_replay` |
| `unlit/modules/runstore/adapters/db_status_reader.py` | `Run` from `runstore.domain.run_tree`; `RunReplay` from `runstore.domain.run_replay` |
| `unlit/modules/runstore/adapters/run_queries.py` | `Attempt, PhaseRun, Run, StoryRun, SubtaskRun` from `run_tree`; `RunConfig` from `run_config` |
| `unlit/modules/runstore/adapters/store_run_journal.py` | `PhaseRun, SubtaskRun` from `runstore.domain.run_tree` |
| `unlit/modules/runstore/adapters/db_run_reads.py` | `RunReplay` from `runstore.domain.run_replay` |
| `git mv unlit/modules/runstore/adapters/run_replay.py unlit/modules/runstore/domain/run_replay.py` | records from `runstore.domain.run_tree` |
| `unlit/bootstrap/app.py` (line 183) | `RunReplay` from `runstore.domain.run_replay`; its imports of `unlit.modules.runs.*` stay |

Records by module: `Attempt, Dispatch, PhaseRun, Run, Status, StoryRun, SubtaskRun` live in
`unlit.modules.runstore.domain.run_tree`; `RunConfig, HarnessAssignment` in `unlit.modules.runstore.domain.run_config`.
An import line that today takes names of both modules from `runs.contract` becomes two lines. Imports stay sorted as
`ruff check` (isort rules) wants them.

Tests (import lines only, no assertion, no fixture body):

- `tests/modules/runstore/adapters/test_<name>.py` for `db_events_reader`, `db_logs_reader`, `db_run_holds`,
  `db_run_reads`, `db_run_rows`, `db_run_store`, `db_runs_reader`, `db_status_reader`, `db_watch_reader`,
  `live_control`, `recording_loads`, `run_queries`, `store_run_journal`: records from runstore's domain (as above),
  `RunReplay` from `runstore.domain.run_replay`. `test_live_control.py` and `test_recording_loads.py` change only the
  `RunReplay` line.
- `git mv tests/modules/runstore/adapters/test_run_replay.py tests/modules/runstore/domain/test_run_replay.py`
  (`xarch where` confirms: unit tier, mirrors `domain/` of runstore, may import runstore `domain/`, `kernel/`,
  `kernel/logic/`). Its imports: records from `run_tree`, `RunReplay` from `domain.run_replay`.
- `tests/soak/runstore/test_lease_race.py`: the indented `RunReplay` import inside its function (line 33).

Size: about 70 counted lines; the two moves (238 + 392) are renames under `git diff -M` and not counted. Well under the
300-line and 10-file limits.

## 4. Tests that prove it

No new test (the card says so, and nothing new is observable). The proof is the existing suite, unedited but for import
lines:

| Test | Tier | Why it proves the card |
|---|---|---|
| `tests/modules/runstore/domain/test_run_replay.py` (moved) | unit: `RunReplay` is a pure state transition in `domain/`; the test builds it and asks it | folding journal lines yields equal runstore trees, every `JournalError`/`Mismatch` case unchanged |
| `tests/modules/runstore/adapters/test_db_run_store.py`, `test_db_run_rows.py`, `test_db_run_holds.py`, `test_db_run_reads.py`, `test_run_queries.py`, `test_store_run_journal.py` | integration (existing tier, unchanged): adapters over a real SQLite file in `tmp_path` | every stored row and loaded tree compares equal to runstore records built by the test |
| `test_db_status_reader.py`, `test_db_events_reader.py`, `test_db_logs_reader.py`, `test_db_runs_reader.py`, `test_db_watch_reader.py`, `test_live_control.py` | integration (unchanged) | readers' answers over the replayed tree are unchanged |
| `test_recording_loads.py` | integration (unchanged) | the `am` recordings still load and replay to the same trees |
| `tests/architecture/` (meta-tests, untouched) and `uv run xarch check --strict` | gate | `domain/run_replay.py` is accepted in `domain/`; no adapter imports `runs` |
| `uv run ruff check` | gate | import order and `tests/soak/runstore/test_lease_race.py` still lint |
| Done grep: `grep -rnE "unlit\.modules\.runs\b" unlit/modules/runstore tests/modules/runstore tests/soak/runstore` | done check | prints nothing |

Gates, all green with this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.

## 5. Out of scope

- Any change of a record, a field, a query, a stored row or the replay's logic.
- Moving any class out of `bootstrap/`, and the `unlit.modules.runs.*` imports of `bootstrap/app.py` and
  `bootstrap/runstore_run_records.py` (they stay).
- The schema twin test of parent spec 5.3 (another card), `workflow` publishing the board (5.2), moving the run store's
  adapters into `runs` (plan S2 `store-adapters`), and the "no cycle" half of `R-CYCLE`.
- Docstrings that name `RunReplay` by class only (`db_run_store.py` 551–566, `run_replay.py` itself) need no edit.
- `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/`,
  `tests/fakes/`: not touched.

## 6. Stop conditions

Stop and say so, do not work around it, if:

- an assertion (or any non-import line of a test) has to change for a test to pass;
- a test fails because a runstore adapter is handed a `runs` record (or the reverse) across a seam outside runstore:
  that seam is meant to be dict-only (D1), so a failure there is a finding, not a test to fix;
- `xarch check --strict` refuses `domain/run_replay.py` for anything other than an import this card repoints;
- the change passes 300 changed lines (`git diff -M --numstat`).

## 7. Review focus for the planner

1. Leftover old path: any `runstore.adapters.run_replay` import left anywhere (`grep -rn "adapters.run_replay" unlit
   tests`) breaks at import time; the soak test is not collected by the gate, so only `ruff` and the grep catch it.
2. Mixed record sets inside one test file: a test that builds `runs` records and compares them to an adapter's runstore
   records fails equality; every runstore test file must take every record from runstore.
3. `Status` and `HarnessAssignment`/`RunConfig` come from different runstore modules than the other records; a wrong
   split is an `ImportError`.
4. Import sorting after the split lines: `ruff check` (isort) must stay green without `--fix` reordering anything
   else.
5. `bootstrap/app.py` keeps working: the three `RunReplay()` constructions (lines 515, 528, 565) resolve through the
   new path, and nothing else in that file changes.
