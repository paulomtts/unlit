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

---

# 1.4 runstore: its adapters read its own records — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** No file of `unlit/modules/runstore/`, `tests/modules/runstore/` or `tests/soak/runstore/` imports
`unlit.modules.runs`; runstore's adapters and `RunReplay` build and return the records of
`unlit.modules.runstore.domain.run_tree` / `run_config`, and `RunReplay` lives in `unlit/modules/runstore/domain/run_replay.py`.

**Architecture:** A pure import repoint plus one `git mv` of `run_replay.py` (and its test) from `adapters/` to
`domain/`. No body, no assertion, no fixture changes. It is one task: the adapters and the tests must switch record
sets together, because the tests compare trees by equality and a `runs.Run` never equals a `runstore.Run`.

**Tech Stack:** Python 3.13, pydantic, pytest (+ xdist), ruff (isort rules `I`), xarch.

**Spec:** `docs/superpowers/specs/1-4-runstore-its-b2d56d81.md` (copied above this plan).

## Global Constraints

- No file of `unlit/modules/runstore/`, `tests/modules/runstore/` or `tests/soak/runstore/` imports `unlit.modules.runs`.
- Production: import lines and one move only; no body edit.
- Tests: import lines only, no assertion, no fixture body.
- No re-export of `RunReplay` at the old path `unlit.modules.runstore.adapters.run_replay`.
- `Attempt, Dispatch, PhaseRun, Run, Status, StoryRun, SubtaskRun` come from `unlit.modules.runstore.domain.run_tree`;
  `RunConfig, HarnessAssignment` from `unlit.modules.runstore.domain.run_config`.
- `unlit/bootstrap/app.py`: only line 183 (`RunReplay`) changes; its `unlit.modules.runs.*` imports stay.
- Not touched: `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/`,
  `tests/fakes/`, `unlit/bootstrap/runstore_run_records.py`.
- No `#` comments in `unlit/` or `tests/`. Never loosen a guard, gate or test.
- At most 300 changed lines (`git diff -M --numstat`), at most 10 non-test files. Expected: ~70 lines, 9 non-test files.
- Gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`, all green.
- Stop conditions (spec section 6): stop and report, do not work around, if a non-import line of a test must change, if a
  test fails because a `runs` record crosses into a runstore adapter (or the reverse) through a seam outside runstore,
  if `xarch check --strict` refuses `domain/run_replay.py` for anything other than an import this card repoints, or if
  the diff passes 300 changed lines.

## Review Focus

The spec forbids new tests ("No new test ... nothing new is observable"), so each line below is pinned by a check
command in Task 1 (Steps 1, 13, 14, 15), not by a new test file.

1. A leftover `runstore.adapters.run_replay` import anywhere (the soak test is not collected by the gate) → an
   `ImportError` at run time. Pinned by the grep in Step 13 and `ruff check` over `tests/soak/runstore/` in Step 14.
2. A test file that still builds `runs` records and compares them to a runstore adapter's answer → equality fails.
   Pinned by the done-grep in Step 13 (no `unlit.modules.runs` in any runstore test file) and the runstore test run in Step 15.
3. `RunConfig`/`HarnessAssignment` imported from `run_tree`, or `Status`/`Dispatch` from `run_config` → `ImportError`.
   Pinned by the import smoke in Step 12 and the runstore test run in Step 15.
4. Import order after the split lines → `ruff check` (isort) fails. Pinned by Step 14 (`uv run ruff check` with no `--fix`).
5. `bootstrap/app.py` must still build its three `RunReplay()` (lines 515, 528, 565) → pinned by the import smoke of
   `unlit.bootstrap.app` in Step 12 and by the full gate in Step 16.

---

### Task 1: Repoint runstore to its own records and move `RunReplay` to `domain/`

**Files:**
- Move: `unlit/modules/runstore/adapters/run_replay.py` → `unlit/modules/runstore/domain/run_replay.py` (line 4 changes)
- Move: `tests/modules/runstore/adapters/test_run_replay.py` → `tests/modules/runstore/domain/test_run_replay.py` (lines 9–10 change)
- Modify (imports only): `unlit/modules/runstore/adapters/db_run_holds.py:15,26`, `db_run_rows.py:6`,
  `db_run_store.py:19,28`, `db_status_reader.py:5,10`, `run_queries.py:9`, `store_run_journal.py:1`,
  `db_run_reads.py:11`, `unlit/bootstrap/app.py:183`
- Modify (imports only): `tests/modules/runstore/adapters/test_db_events_reader.py:14,25`, `test_db_logs_reader.py:13,24`,
  `test_db_run_holds.py:18,30`, `test_db_run_reads.py:15,27`, `test_db_run_rows.py:11,14`, `test_db_run_store.py:24,34`,
  `test_db_runs_reader.py:13,24`, `test_db_status_reader.py:14,25`, `test_db_watch_reader.py:13,24`,
  `test_live_control.py:33`, `test_recording_loads.py:26`, `test_run_queries.py:12`, `test_store_run_journal.py:10`,
  `tests/soak/runstore/test_lease_race.py:33`

**Interfaces:**
- Consumes (from card 1.3, already on this branch):
  - `unlit.modules.runstore.domain.run_tree`: `Attempt`, `Dispatch`, `PhaseRun`, `Run`, `Status`, `StoryRun`, `SubtaskRun`
  - `unlit.modules.runstore.domain.run_config`: `RunConfig`, `HarnessAssignment`
- Produces: `unlit.modules.runstore.domain.run_replay.RunReplay` (same class, constructor `RunReplay()`, methods
  `replay(lines: Iterable[JournalLine]) -> Run` and `diverging(lines: Iterable[JournalLine], projection: Run) -> list[Mismatch]`,
  now over `runstore.domain.run_tree` records). The old module path no longer exists.

**How import order works here (read once).** ruff's isort puts all first-party `from` imports in one block sorted by
module name, character by character, where `_` sorts before letters. So inside `unlit.modules.runstore.domain.*`:
`checkpoint_row < comment_row < errors < event_row < events_read < journal < lease_row < mismatch < published <
run_config < run_cursor < run_replay < run_summary < run_tree < runs_read < status_read < store_layout < watch_read`, and
every `unlit.modules.runstore.adapters.*` line comes before every `unlit.modules.runstore.domain.*` line. Every block
below is already written in that order; paste it as shown.

- [ ] **Step 1: Write the failing check (RED)**

There is no new pytest test (the spec forbids one). The failing check is the card's done condition plus the new module
path. Run:

```bash
grep -rnE "unlit\.modules\.runs\b" unlit/modules/runstore tests/modules/runstore tests/soak/runstore
grep -rn "adapters.run_replay" unlit tests
uv run python -c "import unlit.modules.runstore.domain.run_replay"
```

Expected: the first grep prints 19 lines (7 production adapter lines, 12 test lines); the second prints 17 lines; the
python command fails with `ModuleNotFoundError: No module named 'unlit.modules.runstore.domain.run_replay'`.

- [ ] **Step 2: Move the two files with git**

```bash
git mv unlit/modules/runstore/adapters/run_replay.py unlit/modules/runstore/domain/run_replay.py
git mv tests/modules/runstore/adapters/test_run_replay.py tests/modules/runstore/domain/test_run_replay.py
```

`tests/modules/runstore/domain/__init__.py` already exists; do not create one.

- [ ] **Step 3: Repoint `unlit/modules/runstore/domain/run_replay.py`**

Replace lines 4–7:

```python
from unlit.modules.runs.contract import Attempt, PhaseRun, Run, StoryRun, SubtaskRun
from unlit.modules.runstore.domain.errors import JournalError
from unlit.modules.runstore.domain.journal import NODE_KINDS, JournalLine
from unlit.modules.runstore.domain.mismatch import Mismatch
```

with:

```python
from unlit.modules.runstore.domain.errors import JournalError
from unlit.modules.runstore.domain.journal import NODE_KINDS, JournalLine
from unlit.modules.runstore.domain.mismatch import Mismatch
from unlit.modules.runstore.domain.run_tree import Attempt, PhaseRun, Run, StoryRun, SubtaskRun
```

Nothing else in the file changes (its docstrings name `RunReplay` by class only; leave them).

- [ ] **Step 4: Repoint the seven production adapters**

`unlit/modules/runstore/adapters/db_run_holds.py`: delete line 15
`from unlit.modules.runs.contract import Attempt, Run, StoryRun, SubtaskRun` and line 26
`from unlit.modules.runstore.adapters.run_replay import RunReplay`; then replace

```python
from unlit.modules.runstore.domain.published import CheckpointEntry, PhaseEntry, SubtaskEntry
```

with

```python
from unlit.modules.runstore.domain.published import CheckpointEntry, PhaseEntry, SubtaskEntry
from unlit.modules.runstore.domain.run_replay import RunReplay
from unlit.modules.runstore.domain.run_tree import Attempt, Run, StoryRun, SubtaskRun
```

`unlit/modules/runstore/adapters/db_run_rows.py`: replace line 6

```python
from unlit.modules.runs.contract import Attempt, PhaseRun, Run, StoryRun, SubtaskRun
```

with

```python
from unlit.modules.runstore.domain.run_tree import Attempt, PhaseRun, Run, StoryRun, SubtaskRun
```

`unlit/modules/runstore/adapters/db_run_store.py`: delete line 19
`from unlit.modules.runs.contract import Attempt, PhaseRun, Run, StoryRun, SubtaskRun` and line 28
`from unlit.modules.runstore.adapters.run_replay import RunReplay`; then replace

```python
from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow, LeaseTake
```

with

```python
from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow, LeaseTake
from unlit.modules.runstore.domain.run_replay import RunReplay
from unlit.modules.runstore.domain.run_tree import Attempt, PhaseRun, Run, StoryRun, SubtaskRun
```

`unlit/modules/runstore/adapters/db_status_reader.py`: replace lines 5–14 (the whole first-party block)

```python
from unlit.modules.runs.contract import Run
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.run_replay import RunReplay
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
from unlit.modules.runstore.domain.errors import JournalError
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.status_read import EventCheck, StatusRead
```

with

```python
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
from unlit.modules.runstore.domain.errors import JournalError
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.run_replay import RunReplay
from unlit.modules.runstore.domain.run_tree import Run
from unlit.modules.runstore.domain.status_read import EventCheck, StatusRead
```

`unlit/modules/runstore/adapters/run_queries.py`: replace lines 9–11

```python
from unlit.modules.runs.contract import Attempt, PhaseRun, Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runstore.domain.run_cursor import AllProjects, RunCursor
from unlit.modules.runstore.domain.run_summary import ProgressCount, ProgressCurrent, RunProgress, RunProject, RunSummary
```

with

```python
from unlit.modules.runstore.domain.run_config import RunConfig
from unlit.modules.runstore.domain.run_cursor import AllProjects, RunCursor
from unlit.modules.runstore.domain.run_summary import ProgressCount, ProgressCurrent, RunProgress, RunProject, RunSummary
from unlit.modules.runstore.domain.run_tree import Attempt, PhaseRun, Run, StoryRun, SubtaskRun
```

`unlit/modules/runstore/adapters/store_run_journal.py`: replace lines 1–4

```python
from unlit.modules.runs.contract import PhaseRun, SubtaskRun
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.domain.checkpoint_row import TurnFloor
from unlit.modules.runstore.domain.published import CheckpointEntry, PhaseEntry, SubtaskEntry
```

with

```python
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.domain.checkpoint_row import TurnFloor
from unlit.modules.runstore.domain.published import CheckpointEntry, PhaseEntry, SubtaskEntry
from unlit.modules.runstore.domain.run_tree import PhaseRun, SubtaskRun
```

`unlit/modules/runstore/adapters/db_run_reads.py`: delete line 11
`from unlit.modules.runstore.adapters.run_replay import RunReplay`; then replace

```python
from unlit.modules.runstore.domain.lease_row import LeaseRow
```

with

```python
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.run_replay import RunReplay
```

- [ ] **Step 5: Repoint `unlit/bootstrap/app.py`**

Delete line 183 `from unlit.modules.runstore.adapters.run_replay import RunReplay`; then replace line 200

```python
from unlit.modules.runstore.domain.store_layout import StoreLayout
```

with

```python
from unlit.modules.runstore.domain.run_replay import RunReplay
from unlit.modules.runstore.domain.store_layout import StoreLayout
```

Nothing else in `app.py` changes; the `RunReplay()` calls at lines 515, 528 and 565 (one line earlier after the delete)
stay as they are, and every `from unlit.modules.runs...` line stays.

- [ ] **Step 6: Repoint the moved test `tests/modules/runstore/domain/test_run_replay.py`**

Replace lines 9–13

```python
from unlit.modules.runs.contract import Attempt, Dispatch, PhaseRun, Run, StoryRun, SubtaskRun
from unlit.modules.runstore.adapters.run_replay import RunReplay
from unlit.modules.runstore.domain.errors import JournalError
from unlit.modules.runstore.domain.journal import JournalLine
from unlit.modules.runstore.domain.mismatch import Mismatch
```

with

```python
from unlit.modules.runstore.domain.errors import JournalError
from unlit.modules.runstore.domain.journal import JournalLine
from unlit.modules.runstore.domain.mismatch import Mismatch
from unlit.modules.runstore.domain.run_replay import RunReplay
from unlit.modules.runstore.domain.run_tree import Attempt, Dispatch, PhaseRun, Run, StoryRun, SubtaskRun
```

- [ ] **Step 7: Repoint the reader tests (events, logs, runs, status, watch)**

`tests/modules/runstore/adapters/test_db_events_reader.py`: delete line 14
`from unlit.modules.runs.contract import Run, RunConfig, StoryRun, SubtaskRun` and line 25
`from unlit.modules.runstore.adapters.run_replay import RunReplay`; then replace

```python
from unlit.modules.runstore.domain.journal import JOURNAL_NAME, EventKind
```

with

```python
from unlit.modules.runstore.domain.journal import JOURNAL_NAME, EventKind
from unlit.modules.runstore.domain.run_config import RunConfig
from unlit.modules.runstore.domain.run_replay import RunReplay
from unlit.modules.runstore.domain.run_tree import Run, StoryRun, SubtaskRun
```

`tests/modules/runstore/adapters/test_db_logs_reader.py`: delete line 13
`from unlit.modules.runs.contract import Attempt, Dispatch, PhaseRun, Run, RunConfig, StoryRun, SubtaskRun` and line 24
`from unlit.modules.runstore.adapters.run_replay import RunReplay`; then replace

```python
from unlit.modules.runstore.domain.errors import StoreSchemaError
```

with

```python
from unlit.modules.runstore.domain.errors import StoreSchemaError
from unlit.modules.runstore.domain.run_config import RunConfig
from unlit.modules.runstore.domain.run_replay import RunReplay
from unlit.modules.runstore.domain.run_tree import Attempt, Dispatch, PhaseRun, Run, StoryRun, SubtaskRun
```

`tests/modules/runstore/adapters/test_db_runs_reader.py`: delete line 13
`from unlit.modules.runs.contract import Attempt, Dispatch, PhaseRun, Run, RunConfig, StoryRun, SubtaskRun` and line 24
`from unlit.modules.runstore.adapters.run_replay import RunReplay`; then replace

```python
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.run_cursor import AllProjects, RunCursor
from unlit.modules.runstore.domain.run_summary import ProgressCount, ProgressCurrent, RunProgress, RunProject, RunSummary
from unlit.modules.runstore.domain.runs_read import RunsRead
```

with

```python
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.run_config import RunConfig
from unlit.modules.runstore.domain.run_cursor import AllProjects, RunCursor
from unlit.modules.runstore.domain.run_replay import RunReplay
from unlit.modules.runstore.domain.run_summary import ProgressCount, ProgressCurrent, RunProgress, RunProject, RunSummary
from unlit.modules.runstore.domain.run_tree import Attempt, Dispatch, PhaseRun, Run, StoryRun, SubtaskRun
from unlit.modules.runstore.domain.runs_read import RunsRead
```

`tests/modules/runstore/adapters/test_db_status_reader.py`: delete line 14
`from unlit.modules.runs.contract import Attempt, Dispatch, PhaseRun, Run, RunConfig, StoryRun, SubtaskRun` and line 25
`from unlit.modules.runstore.adapters.run_replay import RunReplay`; then replace

```python
from unlit.modules.runstore.domain.mismatch import Mismatch
from unlit.modules.runstore.domain.status_read import EventCheck, StatusRead
```

with

```python
from unlit.modules.runstore.domain.mismatch import Mismatch
from unlit.modules.runstore.domain.run_config import RunConfig
from unlit.modules.runstore.domain.run_replay import RunReplay
from unlit.modules.runstore.domain.run_tree import Attempt, Dispatch, PhaseRun, Run, StoryRun, SubtaskRun
from unlit.modules.runstore.domain.status_read import EventCheck, StatusRead
```

`tests/modules/runstore/adapters/test_db_watch_reader.py`: delete line 13
`from unlit.modules.runs.contract import Run, RunConfig, StoryRun, SubtaskRun` and line 24
`from unlit.modules.runstore.adapters.run_replay import RunReplay`; then replace

```python
from unlit.modules.runstore.domain.journal import JOURNAL_NAME
from unlit.modules.runstore.domain.watch_read import WatchPoll, WatchStart
```

with

```python
from unlit.modules.runstore.domain.journal import JOURNAL_NAME
from unlit.modules.runstore.domain.run_config import RunConfig
from unlit.modules.runstore.domain.run_replay import RunReplay
from unlit.modules.runstore.domain.run_tree import Run, StoryRun, SubtaskRun
from unlit.modules.runstore.domain.watch_read import WatchPoll, WatchStart
```

- [ ] **Step 8: Repoint the store tests (holds, reads, rows, store, queries, journal)**

`tests/modules/runstore/adapters/test_db_run_holds.py`: delete line 18
`from unlit.modules.runs.contract import Run, StoryRun, SubtaskRun` and line 30
`from unlit.modules.runstore.adapters.run_replay import RunReplay`; then replace

```python
from unlit.modules.runstore.domain.published import CheckpointEntry, PhaseEntry, SubtaskEntry
```

with

```python
from unlit.modules.runstore.domain.published import CheckpointEntry, PhaseEntry, SubtaskEntry
from unlit.modules.runstore.domain.run_replay import RunReplay
from unlit.modules.runstore.domain.run_tree import Run, StoryRun, SubtaskRun
```

`tests/modules/runstore/adapters/test_db_run_reads.py`: delete line 15
`from unlit.modules.runs.contract import Run, StoryRun, SubtaskRun` and line 27
`from unlit.modules.runstore.adapters.run_replay import RunReplay`; then replace

```python
from unlit.modules.runstore.domain.published import CheckpointEntry
```

with

```python
from unlit.modules.runstore.domain.published import CheckpointEntry
from unlit.modules.runstore.domain.run_replay import RunReplay
from unlit.modules.runstore.domain.run_tree import Run, StoryRun, SubtaskRun
```

`tests/modules/runstore/adapters/test_db_run_rows.py`: delete line 11
`from unlit.modules.runs.contract import Attempt, Dispatch, HarnessAssignment, PhaseRun, Run, RunConfig, StoryRun, SubtaskRun`;
then replace line 14

```python
from unlit.modules.runstore.adapters.runs_database import SCHEMA, SCHEMA_VERSION
```

with

```python
from unlit.modules.runstore.adapters.runs_database import SCHEMA, SCHEMA_VERSION
from unlit.modules.runstore.domain.run_config import HarnessAssignment, RunConfig
from unlit.modules.runstore.domain.run_tree import Attempt, Dispatch, PhaseRun, Run, StoryRun, SubtaskRun
```

`tests/modules/runstore/adapters/test_db_run_store.py`: delete line 24
`from unlit.modules.runs.contract import Attempt, Dispatch, HarnessAssignment, PhaseRun, Run, RunConfig, StoryRun, SubtaskRun`
and line 34 `from unlit.modules.runstore.adapters.run_replay import RunReplay`; then replace

```python
from unlit.modules.runstore.domain.mismatch import Mismatch
from unlit.modules.runstore.domain.store_layout import StoreLayout
```

with

```python
from unlit.modules.runstore.domain.mismatch import Mismatch
from unlit.modules.runstore.domain.run_config import HarnessAssignment, RunConfig
from unlit.modules.runstore.domain.run_replay import RunReplay
from unlit.modules.runstore.domain.run_tree import Attempt, Dispatch, PhaseRun, Run, StoryRun, SubtaskRun
from unlit.modules.runstore.domain.store_layout import StoreLayout
```

`tests/modules/runstore/adapters/test_run_queries.py`: replace lines 12–16

```python
from unlit.modules.runs.contract import Attempt, Dispatch, PhaseRun, Run, RunConfig, Status, StoryRun, SubtaskRun
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import SCHEMA
from unlit.modules.runstore.domain.run_cursor import ALL_PROJECTS, AllProjects, RunCursor
from unlit.modules.runstore.domain.run_summary import ProgressCount, ProgressCurrent, RunProgress, RunProject, RunStatus
```

with

```python
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import SCHEMA
from unlit.modules.runstore.domain.run_config import RunConfig
from unlit.modules.runstore.domain.run_cursor import ALL_PROJECTS, AllProjects, RunCursor
from unlit.modules.runstore.domain.run_summary import ProgressCount, ProgressCurrent, RunProgress, RunProject, RunStatus
from unlit.modules.runstore.domain.run_tree import Attempt, Dispatch, PhaseRun, Run, Status, StoryRun, SubtaskRun
```

`tests/modules/runstore/adapters/test_store_run_journal.py`: replace lines 10–15

```python
from unlit.modules.runs.contract import PhaseRun, SubtaskRun
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.adapters.store_run_journal import StoreRunJournal
from unlit.modules.runstore.domain.checkpoint_row import TurnFloor
from unlit.modules.runstore.domain.errors import StoreBusyError
from unlit.modules.runstore.domain.published import CheckpointEntry, FloorEntry, PhaseEntry, SubtaskEntry
```

with

```python
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.adapters.store_run_journal import StoreRunJournal
from unlit.modules.runstore.domain.checkpoint_row import TurnFloor
from unlit.modules.runstore.domain.errors import StoreBusyError
from unlit.modules.runstore.domain.published import CheckpointEntry, FloorEntry, PhaseEntry, SubtaskEntry
from unlit.modules.runstore.domain.run_tree import PhaseRun, SubtaskRun
```

- [ ] **Step 9: Repoint the `RunReplay`-only tests (live control, recordings)**

`tests/modules/runstore/adapters/test_live_control.py`: delete line 33
`from unlit.modules.runstore.adapters.run_replay import RunReplay`; then replace

```python
from unlit.modules.runstore.domain.lease_row import LEASE_STALE_SECONDS, ControlRow, LeaseRow, LeaseTake
```

with

```python
from unlit.modules.runstore.domain.lease_row import LEASE_STALE_SECONDS, ControlRow, LeaseRow, LeaseTake
from unlit.modules.runstore.domain.run_replay import RunReplay
```

`tests/modules/runstore/adapters/test_recording_loads.py`: delete line 26
`from unlit.modules.runstore.adapters.run_replay import RunReplay`; then replace

```python
from unlit.modules.runstore.domain.mismatch import Mismatch
from unlit.modules.runstore.domain.status_read import EventCheck
```

with

```python
from unlit.modules.runstore.domain.mismatch import Mismatch
from unlit.modules.runstore.domain.run_replay import RunReplay
from unlit.modules.runstore.domain.status_read import EventCheck
```

- [ ] **Step 10: Repoint the soak test `tests/soak/runstore/test_lease_race.py`**

The import is indented inside a function. Replace lines 33–35

```python
    from unlit.modules.runstore.adapters.run_replay import RunReplay
    from unlit.modules.runstore.adapters.runs_database import SCHEMA, SCHEMA_VERSION, RunsDatabase
    from unlit.modules.runstore.domain.errors import LeaseHeldError
```

with

```python
    from unlit.modules.runstore.adapters.runs_database import SCHEMA, SCHEMA_VERSION, RunsDatabase
    from unlit.modules.runstore.domain.errors import LeaseHeldError
    from unlit.modules.runstore.domain.run_replay import RunReplay
```

- [ ] **Step 11: Confirm only import lines changed**

```bash
git diff -M HEAD --stat
git diff -M HEAD | grep -E '^[+-]' | grep -vE '^(\+\+\+|---)' | grep -vE '^[+-]\s*from unlit\.' 
git diff -M HEAD --numstat | awk '{a+=$1; d+=$2} END {print a+d}'
```

Expected: the two moves show as renames (`=>`); the second command prints nothing (every added or removed line is a
`from unlit.` import); the third prints a number well under 300 (about 70). If the second command prints anything, undo
that non-import change. If the third passes 300, stop (spec section 6).

- [ ] **Step 12: Import smoke (Review Focus 3 and 5)**

```bash
uv run python -c "import unlit.modules.runstore.domain.run_replay as m; import unlit.bootstrap.app; from unlit.modules.runstore.domain.run_tree import Run; assert m.Run is Run; print('ok')"
uv run python -c "import unlit.modules.runstore.adapters.run_replay" ; echo "exit=$?"
```

Expected: the first prints `ok`; the second fails with `ModuleNotFoundError` and prints `exit=1` (no re-export at the
old path).

- [ ] **Step 13: Run the done checks (GREEN for Step 1; Review Focus 1 and 2)**

```bash
grep -rnE "unlit\.modules\.runs\b" unlit/modules/runstore tests/modules/runstore tests/soak/runstore
grep -rn "adapters.run_replay" unlit tests
```

Expected: both print nothing.

- [ ] **Step 14: Lint and architecture gates (Review Focus 4)**

```bash
uv run ruff check
uv run xarch check --strict
```

Expected: `All checks passed!` from ruff (do not run `--fix`; if isort complains, move the named line to the position
the "How import order works here" rule gives, in that file only); `xarch check --strict` passes. If xarch refuses
`unlit/modules/runstore/domain/run_replay.py` for anything other than an import this task repoints, stop (spec section 6).

- [ ] **Step 15: Run the runstore tests**

```bash
timeout 600 uv run pytest -q -n 4 tests/modules/runstore
```

Expected: all pass. If a test fails on equality between a `runs` record and a runstore record, find the file that still
takes a record from `runs` (Step 13's grep). If it fails across a seam outside runstore, stop and report it (spec
section 6); do not edit a non-import test line.

- [ ] **Step 16: Run the full gate**

```bash
timeout 1200 uv run pytest -q -n 4
uv run ruff check
uv run xarch check --strict
```

Expected: all green.

- [ ] **Step 17: Commit**

```bash
git add -A unlit/modules/runstore unlit/bootstrap/app.py tests/modules/runstore tests/soak/runstore
git commit -m "refactor(runstore): its adapters read its own records; RunReplay moves to domain

Plan-Hash: <the Plan-Hash of this plan's docs commit>"
```

Use the `Plan-Hash` trailer value of the docs commit that added this spec and plan (`git log -1 --format=%B -- docs/superpowers/plans/1-4-runstore-its-b2d56d81.md`).

---

## Self-review (done by the planner)

- **Spec coverage:** section 3 production table → Steps 3–5 (all 9 rows); tests list → Steps 6–10 (13 adapter test
  files, the moved `test_run_replay.py`, the soak test); section 4 done grep → Step 13; gates → Steps 14 and 16; no
  re-export → Step 12; size limit → Step 11; stop conditions → Global Constraints and Steps 11, 14, 15.
- **Placeholders:** none; every edit shows the exact old and new lines. The commit trailer value is read from git, not
  guessed.
- **Type consistency:** every name maps to the module the spec assigns: `RunConfig`/`HarnessAssignment` only from
  `run_config`; `Attempt`, `Dispatch`, `PhaseRun`, `Run`, `Status`, `StoryRun`, `SubtaskRun` only from `run_tree`;
  `RunReplay` only from `domain.run_replay`.
- **Callers outside runstore:** only `unlit/bootstrap/app.py` imports one of the touched runstore modules by path; it
  never hands a `runs` record to these adapters (it wires them; the record seam is `bootstrap/runstore_run_records.py`,
  dict-only, untouched).
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 93787c7d -->
