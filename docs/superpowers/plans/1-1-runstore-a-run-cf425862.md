# 1.1 runstore: a run records a notice — design

**Card:** `cf425862` (story 1 of M08 re-cut, "Run store: notices and step costs").
**Parent design:** `docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` on branch
`docs/m08-recut-spec` (read with `git show docs/m08-recut-spec:<path>`), sections 12 and 3 "Events".
**Parent plan:** `docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`, same branch, Task 1.1 (lines 121-152)
and Global Constraints (lines 20-42).

## 1. What it delivers

A run can record three new kinds of event, called *notices*: `warning`, `governor_limit` and `step_cost`. A notice is
one row of the `events` table of `runs.db`, written in the transaction of the run's writer, numbered like every other
event of the run, and visible to `unlit watch` and `unlit events`. A notice is not a node of the run's tree: it
writes no node row, no journal line, and no reader of the tree (replay, `read_recorded_run`, `unlit status`) changes
because of it.

This card only provides the means to record a notice. No caller records one yet: the near-limit flag (task 4.3), the
governor (stories 6-7), the step cost (task 1.2 and later) and the missed marks (story 11) are the callers, in their
own cards.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| `EventKind` gains `warning`, `governor_limit`, `step_cost`. None is a node kind. | design §12, line 539 |
| Each is written to `events` only, in the writer's transaction, through a new `runstore` command `RecordNotice`. | design §12, lines 539-540 |
| A `warning` payload is `{"code", "text", ...}`; codes `step_near_limit`, `mark_repaired`, `mark_not_repaired`. This card does not validate payload shape: the codes belong to the callers. | design §12, lines 540-541 |
| The non-node kinds are written to `events` only through `DbRunStore._insert_event`; a journal line of a kind this build does not know is skipped by `JournalLine.from_record`. | design §3 "Events", lines 78-80 |
| `governor_limit` events go to the `events` table only and `unlit watch` carries them as it carries every other. | design §9.3, lines 441-442 |
| An older `unlit` refuses the new kinds in `watch`/`events` and skips them in a journal file. Accepted; nothing to do here. | design §12, lines 543-545 |
| `SCHEMA_VERSION` stays 1; no column on `phases`; no SQL change. `events.kind` is plain `TEXT NOT NULL` (`unlit/infra/sql/tables/events.py:8`), so no migration is needed. | plan Global Constraints; design §10 line 492-494 |
| At most about 300 changed lines; gates `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict` green. | plan Global Constraints, lines 22-24 |
| No `#` comments in `unlit/` or `tests/`; docstrings state the contract only, and every touched docstring is updated to the new contract. | plan Global Constraints; `CLAUDE.md` |
| Tests run real code; no new `Fake*`; temp files only via `tmp_path`/`tempfile`/the sandbox of `tests/fakes/edges.py`. | plan Global Constraints |
| A test renamed or removed: every row of `docs/project/engine-test-map/` naming it is updated in this card. | plan Global Constraints |
| **Step limit rule:** no step of this card runs the whole suite or a whole folder; only the test files named in §6, plus `ruff` and `xarch`. | card description |

## 3. Observable behavior

### 3.1 The kinds

- `EventKind` lists thirteen kinds: the ten of today plus `warning`, `governor_limit`, `step_cost`.
- `NODE_KINDS` is unchanged (the five `*_upsert`s).
- A new constant `NOTICE_KINDS: frozenset[str]` in `unlit/modules/runstore/domain/journal.py` holds exactly
  `{"warning", "governor_limit", "step_cost"}`. `NOTICE_KINDS` and `NODE_KINDS` are disjoint; both are subsets of
  `EventKind`.
- `JournalLine` accepts a line whose `event` is a notice kind (it is in `EventKind`), so `EventRow.journal_line` of a
  notice row succeeds; that is what lets `unlit watch` show it.
- The `EventKind` docstring states the new split: five node upserts, five lease and control kinds, three notice kinds;
  none of the eight non-node kinds is folded by a tree reader or written to a journal file.

### 3.2 `DbRunStore.record_notice`

```
record_notice(kind: str, payload: Mapping[str, Any], *, story_id: str | None = None, card_id: str | None = None,
              phase: str | None = None, attempt: int | None = None) -> None
```

- With `kind` in `NOTICE_KINDS`: one fenced job of the writer inserts one row of `events` with that `kind`, the
  payload as a plain dict, the four coordinates as given, `source == "live"`, `run_seq` one past the run's highest,
  and `ts` from the store's clock read inside the job. Nothing else is written: no node row, no journal file line.
  The run's tree read afterwards equals the tree read before.
- With `kind` not in `NOTICE_KINDS` (a node kind, a lease/control kind, or any other string): raises `ValueError`
  naming the kind, before any job is submitted. No row is written and no `run_seq` is spent.
- Errors of the write reach the caller as with every fenced job: `StoreBusyError` after the store's retries,
  `LeaseLostError` once the bound token lost the lease; nothing is committed in either case.
- The class docstring, which today says each `record_*` records one node of the tree, is updated so that it stays
  true: `record_notice` records an event only.

### 3.3 `RunHolds.record_notice` and `DbRunHolds.record_notice`

- The `RunHolds` port gains `record_notice` with the same arguments as `DbRunStore.record_notice`.
- `DbRunHolds.record_notice` forwards to the store of the hold the calling context writes into. When this context
  holds no run it raises `NoRunOpenError` (as `_current()` already does for the other writers). A bad kind's
  `ValueError` propagates unchanged.

### 3.4 Contract command and controller

- `contract/commands.py` gains the frozen dataclass
  `RecordNotice(kind: str, payload: Mapping[str, object], story_id: str | None = None, card_id: str | None = None,
  phase: str | None = None, attempt: int | None = None)`, exported from `unlit.modules.runstore.contract`
  (import list and `__all__`). Its docstring states: record one notice event of `kind` with `payload` and the given
  coordinates in the run this process holds; `kind` is one of `warning`, `governor_limit`, `step_cost`.
- `HoldService.record_notice(cmd: RecordNotice) -> None` passes the command's fields to `RunHolds.record_notice`.
- `RunstoreController.record_notice(cmd: RecordNotice) -> RecordRowResult`:
  - `Recorded()` once the event is written;
  - `RecordRefused(kind="StoreBusyError" | "NoRunOpenError", message=str(error))` for those two errors;
  - every other exception propagates: `LeaseLostError`, and `ValueError` for a kind that is not a notice (a
    programming error of the caller, not a refusal).

### 3.5 `unlit watch` / `unlit events`

No code change. Because they read every row of `events` for the selected runs and build each line through
`EventRow.journal_line`, a recorded notice appears in the stream at its `(gseq, run_id, seq)` with its `event`
field equal to its kind.

## 4. Error paths, summarized

| Input / condition | Result |
|---|---|
| `kind` not in `NOTICE_KINDS` | `ValueError`; nothing written; via the controller, the `ValueError` propagates |
| No run held by the calling context | `NoRunOpenError` from holds; controller returns `RecordRefused("NoRunOpenError", ...)` |
| Store busy past its retries | `StoreBusyError`; controller returns `RecordRefused("StoreBusyError", ...)` |
| Lease lost | `LeaseLostError` propagates everywhere |
| Empty payload `{}` with a notice kind | accepted; one row with payload `{}` |
| Payload holding a value JSON cannot encode | whatever the event insert raises reaches the caller, nothing committed (same as every `_insert_event`) |

## 5. Out of scope

- The step-cost read (`newest 50 step_cost events of a class`) and the index `events_kind_seq` — task 1.2.
- Any new column on `phases`, any SQL or `SCHEMA_VERSION` change.
- Validating the payload of a notice (the `warning` codes, the `governor_limit` and `step_cost` shapes): owned by the
  callers in tasks 4.3, 6.x/7.x, 1.2 and story 11.
- Any caller that records a notice (workflow `notices.py` port, governor, near-limit flag, mark repair).
- Writing notices to a journal file; folding them in replay or status.
- Edits under `tests/scenario/`, `tests/recordings/`, `tests/architecture/`, `architecture/unlit/unlit.yaml`, guards.

## 6. Tests

All tests are in the files below; only these files are run in any step of the card (step limit rule).

| # | Test | File | Tier and why |
|---|---|---|---|
| 1 | `test_a_notice_is_one_event_row_with_its_coordinates_and_no_node_row`: on a store holding a run with at least one node recorded, read the tree; `record_notice("warning", {"code": "x", "text": "t"}, story_id="s", card_id="c", phase="implement", attempt=2)`; the newest event row has kind `warning`, that payload, those four coordinates, `source == "live"`, `run_seq` one past the previous highest; the tree read again equals the tree before. | `tests/modules/runstore/adapters/test_db_run_store.py` | Adapter tier: the behavior is a real SQLite write by `DbRunStore` on a `tmp_path` database; reuse that file's helpers for opening a store and reading events and the tree. |
| 2 | `test_a_kind_that_is_not_a_notice_is_refused`: `record_notice("run_upsert", {})` raises `ValueError`, and the run's event count is unchanged. | same | Adapter tier: the guard lives in the adapter; asserting no row was written needs the real table. |
| 3 | Row `a notice is recorded`: held run, `RecordNotice("warning", {"code": "x", "text": "t"})` → `Recorded()`. Add `RecordNotice: "record_notice"` to `CONTROLLER_METHOD` and `RecordNotice: ()` to `BEFORE`. | `tests/modules/runstore/application/test_record_row.py` | Application tier: proves the contract command → controller → service → holds → store chain through the real bootstrap, as the sibling rows do. |
| 4 | Row `a notice with no run held is refused`: no hold, same command → `RecordRefused("NoRunOpenError", NO_RUN)`. | same | Application tier: the refusal mapping is the controller's contract. |
| 5 | Row `a notice is a line of the stream`: seed a run, hold it, send `RecordNotice("governor_limit", {"class": "gate", "old": None, "new": 2, "reason": "start"})` through the controller; `_watch(run_id=<that run>)` shows the run's lines with the last one's `event == "governor_limit"`, placed by `(gseq, run_id, seq)` as the other rows are. | `tests/modules/runstore/application/test_watch.py` | Application tier: watch is the user-visible reader; this proves a notice passes `EventRow.journal_line` and reaches the stream. |
| 6 | Rename `test_the_event_kinds_are_the_ten_frozen_kinds` → `test_the_event_kinds_are_the_thirteen_frozen_kinds`, its set now thirteen kinds. | `tests/modules/runstore/domain/test_journal.py` | Domain tier: existing pin of the frozen kind list; must change with it. Update the row naming it in `docs/project/engine-test-map/test_journal.md:50`. |
| 7 | `test_notice_kinds_are_the_three_notices`: `NOTICE_KINDS == {"warning", "governor_limit", "step_cost"}`, `NOTICE_KINDS <= set(get_args(EventKind))`, `NOTICE_KINDS.isdisjoint(NODE_KINDS)`. | same | Domain tier: pure constant. |
| 8 | Extend the parametrized `test_a_journal_line_of_a_lease_or_control_kind_validates_and_is_no_node_kind` with a sibling over `NOTICE_KINDS` (`test_a_journal_line_of_a_notice_kind_validates_and_is_no_node_kind`). | same | Domain tier: `JournalLine` accepts the new kinds, the precondition for test 5. |

**Fails with (before the code):** test 1 and 2 with `AttributeError: 'DbRunStore' object has no attribute
'record_notice'`; tests 3-5 at import with `ImportError` for `RecordNotice`; tests 6-8 on the kind set /
`NOTICE_KINDS` import.

**Run per step:**
```
timeout 900 uv run pytest -q tests/modules/runstore/adapters/test_db_run_store.py \
  tests/modules/runstore/application/test_record_row.py tests/modules/runstore/application/test_watch.py \
  tests/modules/runstore/domain/test_journal.py
uv run ruff check
uv run xarch check --strict
```
No new file is created, so `uv run xarch where` is not needed. The new port method is named by `hold_service.py` in
this card (dead-code guard).

## 7. Review focus (inputs no row above pins, for the planner)

1. A node kind passed as a notice (`"phase_upsert"`) must be refused, not create a phantom node — test 2 covers
   `run_upsert`; the guard is a set membership, so one row suffices.
2. A notice recorded while the run has no nodes yet (fresh hold): must still be one row, numbered after the
   lease events. Test 1 may start from a run with a node; the planner may add the empty-tree case only if it fits
   the line budget.
3. Replay of the run after a notice (`read_recorded_run`, `unlit status`) must not change — test 1's tree equality.
4. A `ValueError` must not be turned into a `RecordRefused` by the controller — follows from catching only the two
   named errors.
5. A notice with `story_id` set but no story row: allowed (events carry no foreign key to nodes); test 1 uses
   coordinates `s`/`c` that need not exist as rows.

## 8. Commit

`feat(runstore): a run records warning, governor_limit and step_cost events` (made by the implement step, not by
this spec step).

---

# 1.1 runstore: a run records a notice — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A run can record `warning`, `governor_limit` and `step_cost` events ("notices") in its `events` table
through a new `runstore` command `RecordNotice`, without touching the run's tree.

**Architecture:** The domain adds the three kinds to `EventKind` and a `NOTICE_KINDS` constant. `DbRunStore` gains
`record_notice`, one fenced writer job that calls the existing `_insert_event` and writes no row. The command
`RecordNotice` travels the usual chain: `RunstoreController.record_notice` → `HoldService.record_notice` →
`RunHolds.record_notice` (port) → `DbRunHolds.record_notice` → `DbRunStore.record_notice`. `unlit watch` needs no
change: it already streams every `events` row through `EventRow.journal_line`.

**Tech Stack:** Python 3.13, pydantic, SQLite (`sqlite3`), pytest, ruff (line length 140), `xarch`.

**Spec:** `docs/superpowers/specs/1-1-runstore-a-run-cf425862.md` (prepended above).

## Global Constraints

- `EventKind` gains `warning`, `governor_limit`, `step_cost`. None is a node kind.
- `SCHEMA_VERSION` stays 1; no column on `phases`; no SQL change; no migration.
- At most about 300 changed lines (code and tests, plans not counted).
- Gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict` green at the end.
- **Step limit rule:** no step runs the whole suite or a whole folder. Run only these four test files, plus `ruff`
  and `xarch`:
  ```
  timeout 900 uv run pytest -q tests/modules/runstore/adapters/test_db_run_store.py \
    tests/modules/runstore/application/test_record_row.py tests/modules/runstore/application/test_watch.py \
    tests/modules/runstore/domain/test_journal.py
  uv run ruff check
  uv run xarch check --strict
  ```
- No `#` comments in `unlit/` or `tests/` (tool directives like `# noqa` stay). Docstrings state the contract only;
  every touched docstring is updated so it stays true.
- Tests run real code; no new `Fake*` class; temp files only via `tmp_path`, `tempfile`, or the sandbox of
  `tests/fakes/edges.py`.
- A test renamed or removed: every row of `docs/project/engine-test-map/` naming it is updated in the same task.
- Never edit `tests/recordings/`, `tests/architecture/`, `architecture/unlit/unlit.yaml`, or any guard.
- Never loosen the profile, a guard, a gate or an existing test.

## Review Focus

1. A node kind (`"run_upsert"`, `"phase_upsert"`) or a lease kind (`"lease_acquired"`) passed to `record_notice` must
   raise `ValueError` and write nothing — never create a phantom node. Pinned in Task 2 by the parametrized
   `test_a_kind_that_is_not_a_notice_is_refused` (node kind, lease kind, unknown string), which also proves no writer
   job started and no `run_seq` was spent.
2. A notice recorded in a freshly held run with no node yet must still be one row, numbered right after the lease
   event, with an empty payload accepted. Pinned in Task 2 by
   `test_a_notice_in_a_held_run_with_no_node_is_numbered_after_the_lease_event`.
3. After a notice, `load_run`, `replay_events` and the node lines (what `unlit status` and `read_recorded_run` read)
   must be unchanged, and no journal file appears. Pinned in Task 2 by
   `test_a_notice_is_one_event_row_with_its_coordinates_and_no_node_row`.
4. The controller must not turn a `ValueError` (bad kind) into a `RecordRefused`. Pinned in Task 3 by
   `test_a_kind_that_is_not_a_notice_propagates_out_of_the_controller`.
5. A notice whose `story_id`/`card_id` name no story or card row is accepted (events carry no foreign key). Pinned in
   Task 2 by test 1, whose coordinates `s`/`c` are not rows.

---

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/runstore/domain/journal.py` | Modify | `EventKind` + 3 kinds, new `NOTICE_KINDS`, docstring |
| `tests/modules/runstore/domain/test_journal.py` | Modify | kind-set pins (tests 6-8) |
| `docs/project/engine-test-map/test_journal.md` | Modify line 50 | renamed test |
| `tests/modules/runstore/adapters/test_db_events_reader.py` | Modify lines 102-103 (docstring only) | `_interleaved` docstring said "ten" kinds |
| `unlit/modules/runstore/adapters/db_run_store.py` | Modify | `record_notice`, class docstring |
| `tests/modules/runstore/adapters/test_db_run_store.py` | Modify (insert after line 3315) | tests 1, 2 and the empty-tree test |
| `unlit/modules/runstore/application/ports/run_holds.py` | Modify | port method |
| `unlit/modules/runstore/adapters/db_run_holds.py` | Modify | forwarding method |
| `unlit/modules/runstore/contract/commands.py` | Modify | `RecordNotice` |
| `unlit/modules/runstore/contract/__init__.py` | Modify | import + `__all__` |
| `unlit/modules/runstore/application/services/hold_service.py` | Modify | `HoldService.record_notice` |
| `unlit/modules/runstore/application/controller.py` | Modify | `RunstoreController.record_notice` |
| `tests/modules/runstore/application/test_record_row.py` | Modify | rows 3, 4 + ValueError propagation |
| `tests/modules/runstore/application/test_watch.py` | Modify | row 5 + kind check |

No new file is created, so `uv run xarch where` is not needed.

---

### Task 1: The three notice kinds in the domain

**Files:**
- Modify: `unlit/modules/runstore/domain/journal.py:9-28`
- Test: `tests/modules/runstore/domain/test_journal.py:7,25-41`
- Modify: `docs/project/engine-test-map/test_journal.md:50`
- Modify: `tests/modules/runstore/adapters/test_db_events_reader.py:102-103` (docstring only)

**Interfaces:**
- Consumes: nothing.
- Produces: `EventKind` (a `Literal` of 13 strings) and
  `NOTICE_KINDS: frozenset[str] = frozenset({"warning", "governor_limit", "step_cost"})`, both importable from
  `unlit.modules.runstore.domain.journal`. `JournalLine(event="warning", ...)` validates.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runstore/domain/test_journal.py`, change the import on line 7 to:

```python
from unlit.modules.runstore.domain.journal import JOURNAL_NAME, NODE_KINDS, NOTICE_KINDS, EventKind, JournalLine
```

Replace `test_the_event_kinds_are_the_ten_frozen_kinds` (lines 25-30) with:

```python
def test_the_event_kinds_are_the_thirteen_frozen_kinds():
    assert (set(get_args(EventKind)), JOURNAL_NAME) == (
        {"run_upsert", "story_upsert", "subtask_upsert", "phase_upsert", "attempt_upsert",
         "control_requested", "control_handled", "lease_acquired", "lease_taken_over", "claim_conflict",
         "warning", "governor_limit", "step_cost"},
        "journal.jsonl",
    )
```

Directly after `test_node_kinds_are_the_five_tree_upserts` (ends line 35), add:

```python
def test_notice_kinds_are_the_three_notices():
    assert NOTICE_KINDS == frozenset({"warning", "governor_limit", "step_cost"})
    assert NOTICE_KINDS <= set(get_args(EventKind))
    assert NOTICE_KINDS.isdisjoint(NODE_KINDS)
```

Directly after `test_a_journal_line_of_a_lease_or_control_kind_validates_and_is_no_node_kind` (ends line 41), add:

```python
@pytest.mark.parametrize("kind", [pytest.param(kind, id=kind) for kind in sorted(NOTICE_KINDS)])
def test_a_journal_line_of_a_notice_kind_validates_and_is_no_node_kind(kind):
    line = JournalLine(seq=1, ts=TS, run_id=RUN_ID, event=kind, payload={"code": "x", "text": "t"})
    assert (line.event, kind in NODE_KINDS) == (kind, False)
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 900 uv run pytest -q tests/modules/runstore/domain/test_journal.py`
Expected: collection error, `ImportError: cannot import name 'NOTICE_KINDS' from 'unlit.modules.runstore.domain.journal'`.

- [ ] **Step 3: Implement the kinds**

In `unlit/modules/runstore/domain/journal.py`, replace lines 9-28 (from `EventKind = Literal[` through the end of the
`NODE_KINDS` docstring) with:

```python
EventKind = Literal[
    "run_upsert",
    "story_upsert",
    "subtask_upsert",
    "phase_upsert",
    "attempt_upsert",
    "control_requested",
    "control_handled",
    "lease_acquired",
    "lease_taken_over",
    "claim_conflict",
    "warning",
    "governor_limit",
    "step_cost",
]
"""Every kind of event a run records. The five `*_upsert`s (`NODE_KINDS`) each record one node of the run tree: a status
transition is the same node recorded again with a new status. Five more record lease and control facts, and the three
notices (`NOTICE_KINDS`) record a warning, a governor limit or a step cost. These eight are recorded in the `events`
table only: no tree reader folds them, and none is ever written to a journal file."""

NODE_KINDS: frozenset[str] = frozenset({"run_upsert", "story_upsert", "subtask_upsert", "phase_upsert", "attempt_upsert"})
"""The event kinds that upsert one node of the run tree: the only events `replay` folds. Other kinds may be recorded for
a run; no tree reader reads them."""

NOTICE_KINDS: frozenset[str] = frozenset({"warning", "governor_limit", "step_cost"})
"""The event kinds a run records as notices: a warning, a governor limit, a step cost. None is a node kind; their
payloads are their callers' to shape."""
```

- [ ] **Step 4: Update the test map row and the stale docstring**

In `docs/project/engine-test-map/test_journal.md`, line 50, replace
`D::test_the_event_kinds_are_the_ten_frozen_kinds` with `D::test_the_event_kinds_are_the_thirteen_frozen_kinds`.
The line becomes:

```
| `test_journal_is_a_leaf_module_of_the_store_package:47` | reshaped | `D::test_the_event_kinds_are_the_thirteen_frozen_kinds`, `E::test_the_journal_errors_are_runtime_errors` | the `__module__` checks are held by the placement `xarch check` enforces |
```

In `tests/modules/runstore/adapters/test_db_events_reader.py`, the docstring of `_interleaved` (lines 102-103) counts
ten kinds, which is no longer true; make it count-free. Replace:

```python
    """`RUN_A`'s ten events in `repo`, one of each kind, each followed by a `RUN_B` event in `other`: `RUN_A`'s rows hold
    the odd `seq`s 1 to 19, `RUN_B`'s the even ones, and the head, 20, is `RUN_B`'s."""
```

with:

```python
    """`RUN_A`'s events in `repo`, one of each kind of `EventKind`, each followed by a `RUN_B` event in `other`:
    `RUN_A`'s rows hold the odd `seq`s, `RUN_B`'s the even ones, and the head is `RUN_B`'s."""
```

(Only the docstring changes; the tests in that file read `KINDS = get_args(EventKind)` and compare relatively, so they
hold for thirteen kinds. The step limit rule does not allow running that file here; the final gate run by the
workflow covers it.)

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 900 uv run pytest -q tests/modules/runstore/domain/test_journal.py`
Expected: PASS (all tests, including 3 new `test_a_journal_line_of_a_notice_kind_validates_and_is_no_node_kind` rows).

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean. (`NOTICE_KINDS` has no production caller until Task 2; if `xarch check --strict` reports it as
unused, continue to Task 2 and re-run there before committing — or fold Task 1's commit into Task 2's.)

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runstore/domain/journal.py tests/modules/runstore/domain/test_journal.py \
  docs/project/engine-test-map/test_journal.md tests/modules/runstore/adapters/test_db_events_reader.py
git commit -m "feat(runstore): EventKind lists the warning, governor_limit and step_cost notices"
```

---

### Task 2: `DbRunStore.record_notice`

**Files:**
- Modify: `unlit/modules/runstore/adapters/db_run_store.py` (imports lines 13 and 40, class docstring lines 92-96,
  new method after `record_attempt`, which ends at line 402)
- Test: `tests/modules/runstore/adapters/test_db_run_store.py` (insert after line 3315, the end of
  `test_a_lease_event_takes_a_run_seq_but_is_no_node_line`)

**Interfaces:**
- Consumes: `NOTICE_KINDS`, `EventKind` from `unlit.modules.runstore.domain.journal` (Task 1); the existing private
  `DbRunStore._insert_event(kind, payload, *, story_id, card_id, phase, attempt) -> EventRow` and
  `DbRunStore.submit(body, *, operation, fenced=False, ...)`.
- Produces:
  ```python
  def record_notice(self, kind: str, payload: Mapping[str, Any], *, story_id: str | None = None,
                    card_id: str | None = None, phase: str | None = None, attempt: int | None = None) -> None
  ```
  Raises `ValueError` (message starts `"'<kind>' is not a notice kind"`) for a kind outside `NOTICE_KINDS`, before any
  job; otherwise raises as `submit` does (`StoreBusyError`, `LeaseLostError`).

Test helpers already in `test_db_run_store.py` that these tests use: `_store(tmp_path, clock=...)`, `_Ticks`
(`.readings`, `.threads`), `_run(repo)`, `_STORY`, `_take(store)`, `_events(tmp_path) -> list[EventRow]`,
`_lines(tmp_path) -> list[JournalLine]` (node lines only), `_tables(tmp_path)` (every row of every table),
`_writer_threads(run_id)`, `StoreLayout`, `JournalLine`, `RUN_A`.

- [ ] **Step 1: Write the failing tests**

Insert after line 3315 of `tests/modules/runstore/adapters/test_db_run_store.py` (blank lines as ruff wants: two
before each top-level definition):

```python
WARNING = {"code": "x", "text": "t"}


def _without_events(tmp_path: Path) -> dict[str, list[tuple]]:
    return {name: rows for name, rows in _tables(tmp_path).items() if name != "events"}


def test_a_notice_is_one_event_row_with_its_coordinates_and_no_node_row(tmp_path):
    ticks = _Ticks()
    store = _store(tmp_path, clock=ticks)
    try:
        store.record_run(_run(tmp_path / "repo"))
        before = (store.load_run(RUN_A), store.replay_events(RUN_A), _lines(tmp_path), _without_events(tmp_path))
        store.record_notice("warning", WARNING, story_id="s", card_id="c", phase="implement", attempt=2)
        after = (store.load_run(RUN_A), store.replay_events(RUN_A), _lines(tmp_path), _without_events(tmp_path))
    finally:
        store.close()

    events = _events(tmp_path)
    newest = events[-1]
    assert (newest.kind, newest.payload, newest.story_id, newest.card_id, newest.phase, newest.attempt) == (
        "warning", WARNING, "s", "c", "implement", 2,
    )
    assert (newest.source, newest.run_seq, len(events)) == ("live", 2, 2)
    assert [event.ts for event in events] == [JournalLine.ts_text(reading) for reading in ticks.readings]
    assert ticks.threads[-1] == f"unlit-store-writer-{RUN_A}"
    assert after == before
    assert not StoreLayout(tmp_path / "data").journal_path(RUN_A).exists()


def test_a_notice_in_a_held_run_with_no_node_is_numbered_after_the_lease_event(tmp_path):
    store = _store(tmp_path)
    try:
        _take(store)
        store.record_notice("step_cost", {})
    finally:
        store.close()

    events = _events(tmp_path)
    assert [(event.kind, event.run_seq) for event in events] == [("lease_acquired", 1), ("step_cost", 2)]
    assert (events[-1].payload, _lines(tmp_path)) == ({}, [])


@pytest.mark.parametrize("kind", [
    pytest.param("run_upsert", id="a-node-kind"),
    pytest.param("lease_acquired", id="a-lease-kind"),
    pytest.param("no_such_kind", id="an-unknown-kind"),
])
def test_a_kind_that_is_not_a_notice_is_refused(tmp_path, kind):
    store = _store(tmp_path)
    try:
        with pytest.raises(ValueError, match=f"^'{kind}' is not a notice kind"):
            store.record_notice(kind, {})
        writers = _writer_threads(RUN_A)
        line = store.record_run(_run(tmp_path / "repo"))
    finally:
        store.close()

    assert writers == []
    assert (line.seq, [event.kind for event in _events(tmp_path)]) == (1, ["run_upsert"])
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 900 uv run pytest -q tests/modules/runstore/adapters/test_db_run_store.py -k "notice"`
Expected: 5 FAIL, each with `AttributeError: 'DbRunStore' object has no attribute 'record_notice'`.

- [ ] **Step 3: Implement `record_notice`**

In `unlit/modules/runstore/adapters/db_run_store.py`:

1. Line 7: `from collections.abc import Callable, Iterable, Iterator` becomes
   ```python
   from collections.abc import Callable, Iterable, Iterator, Mapping
   ```
2. Line 13: `from typing import Any` becomes
   ```python
   from typing import Any, cast
   ```
3. Line 40: `from unlit.modules.runstore.domain.journal import EventKind, JournalLine` becomes
   ```python
   from unlit.modules.runstore.domain.journal import NOTICE_KINDS, EventKind, JournalLine
   ```
4. In the class docstring, replace the paragraph that starts `Each \`record_*\` records one node` (lines 92-96):
   ```python
       Each `record_*` records one node of the run's tree as one fenced job that never batches: one live event of the
       node's kind, numbered one past the run's highest `run_seq` and stamped with the clock read inside the job, and the
       node's row, committed together; it returns the committed event as a journal line. A busy re-run reads the clock
       again and returns the committed attempt's line. Whatever the event insert or the row write raises reaches the caller
       unchanged, with neither committed and no `run_seq` spent. Nothing is written or read outside the database.
   ```
   with:
   ```python
       Each `record_*` but `record_notice` records one node of the run's tree as one fenced job that never batches: one
       live event of the node's kind, numbered one past the run's highest `run_seq` and stamped with the clock read inside
       the job, and the node's row, committed together; it returns the committed event as a journal line. A busy re-run
       reads the clock again and returns the committed attempt's line. Whatever the event insert or the row write raises
       reaches the caller unchanged, with neither committed and no `run_seq` spent. `record_notice` records no node: its
       one fenced job inserts one live event of a notice kind, numbered and stamped the same way, and writes no row.
       Nothing is written or read outside the database.
   ```
5. After `record_attempt` (its `return self.submit(job, operation="record_attempt", fenced=True)` is line 402),
   insert:
   ```python

       def record_notice(
           self,
           kind: str,
           payload: Mapping[str, Any],
           *,
           story_id: str | None = None,
           card_id: str | None = None,
           phase: str | None = None,
           attempt: int | None = None,
       ) -> None:
           """Record a notice: one live event of `kind` with `payload` as a plain dict at the given coordinates, and
           nothing else, no row of the run's tree. The coordinates need not name a recorded node.

           `kind` must be in `NOTICE_KINDS`: any other raises `ValueError` naming it before any job is submitted, so
           nothing is written and no `run_seq` is spent. Otherwise raises as `submit` does, `LeaseLostError` once the
           bound token lost the lease, with nothing committed.
           """
           if kind not in NOTICE_KINDS:
               raise ValueError(f"{kind!r} is not a notice kind: record_notice records one of {sorted(NOTICE_KINDS)}")
           notice = cast(EventKind, kind)
           body = dict(payload)

           def job(connection: sqlite3.Connection) -> None:
               self._insert_event(notice, body, story_id=story_id, card_id=card_id, phase=phase, attempt=attempt)

           self.submit(job, operation="record_notice", fenced=True)
   ```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 900 uv run pytest -q tests/modules/runstore/adapters/test_db_run_store.py -k "notice"`
Expected: 5 PASS.

Then the whole file plus the other named files (step limit rule):

```
timeout 900 uv run pytest -q tests/modules/runstore/adapters/test_db_run_store.py \
  tests/modules/runstore/application/test_record_row.py tests/modules/runstore/application/test_watch.py \
  tests/modules/runstore/domain/test_journal.py
uv run ruff check
uv run xarch check --strict
```
Expected: all PASS, ruff and xarch clean.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runstore/adapters/db_run_store.py tests/modules/runstore/adapters/test_db_run_store.py
git commit -m "feat(runstore): DbRunStore.record_notice writes one notice event and no node"
```

---

### Task 3: `RecordNotice` through the controller, the service and the holds

**Files:**
- Modify: `unlit/modules/runstore/application/ports/run_holds.py` (after `record_attempt`, lines 83-86)
- Modify: `unlit/modules/runstore/adapters/db_run_holds.py` (after `record_attempt`, lines 175-177)
- Modify: `unlit/modules/runstore/contract/commands.py` (after class `RecordAttempt`, which ends at line 248)
- Modify: `unlit/modules/runstore/contract/__init__.py` (import list lines 1-39, `__all__` near line 182)
- Modify: `unlit/modules/runstore/application/services/hold_service.py` (import list, after `record_attempt`)
- Modify: `unlit/modules/runstore/application/controller.py` (import list lines 15-~100, after `record_attempt`)
- Test: `tests/modules/runstore/application/test_record_row.py`
- Test: `tests/modules/runstore/application/test_watch.py`

**Interfaces:**
- Consumes: `DbRunStore.record_notice(kind, payload, *, story_id, card_id, phase, attempt) -> None` (Task 2).
- Produces:
  - `RunHolds.record_notice(self, kind: str, payload: Mapping[str, Any], *, story_id: str | None = None, card_id: str | None = None, phase: str | None = None, attempt: int | None = None) -> None`
  - `DbRunHolds.record_notice(...)` with the same signature.
  - `@dataclass(frozen=True) class RecordNotice: kind: str; payload: Mapping[str, object]; story_id: str | None = None; card_id: str | None = None; phase: str | None = None; attempt: int | None = None`, exported from `unlit.modules.runstore.contract`.
  - `HoldService.record_notice(self, cmd: RecordNotice) -> None`
  - `RunstoreController.record_notice(self, cmd: RecordNotice) -> RecordRowResult` (`Recorded()` or
    `RecordRefused(kind, message)` for `StoreBusyError`/`NoRunOpenError`; everything else propagates).

- [ ] **Step 1: Write the failing tests in `test_record_row.py`**

In `tests/modules/runstore/application/test_record_row.py`:

1. Replace the module docstring (line 1) with:
   ```python
   """Use cases: record the run, a story, a subtask row, an attempt and a notice of the run this process holds."""
   ```
2. Add `RecordNotice,` to the import from `unlit.modules.runstore.contract`, between `Recorded,` and `RecordPhase,`:
   ```python
       Recorded,
       RecordNotice,
       RecordPhase,
   ```
3. After `POSTED = MarkCommentPosted("k1", "cm-1", NOW)` (line 41), add:
   ```python
   NOTICE = RecordNotice("warning", {"code": "x", "text": "t"})
   ```
4. Add `RecordNotice: "record_notice",` as the last entry of `CONTROLLER_METHOD`, and `RecordNotice: (),` as the last
   entry of `BEFORE`.
5. In the `test_record_row_result` parametrize list, after the `id="refused no run attempt"` param, add:
   ```python
       pytest.param(True, NOTICE, Recorded(), id="a notice is recorded"),
       pytest.param(False, NOTICE, RecordRefused("NoRunOpenError", NO_RUN), id="a notice with no run held is refused"),
   ```
6. After `test_record_row_result`, add:
   ```python
   def test_a_kind_that_is_not_a_notice_propagates_out_of_the_controller():
       with pytest.raises(ValueError, match="^'run_upsert' is not a notice kind"):
           _record(True, RecordNotice("run_upsert", {}))
   ```

- [ ] **Step 2: Write the failing tests in `test_watch.py`**

In `tests/modules/runstore/application/test_watch.py`:

1. Add `RecordNotice,` to the import from `unlit.modules.runstore.contract`, between `Recorded,` and `RecordRun,`:
   ```python
       Recorded,
       RecordNotice,
       RecordRun,
   ```
2. After `def _no_such_kind() -> None:` and its body (lines 198-200), add:
   ```python
   GOVERNOR = {"class": "gate", "old": None, "new": 2, "reason": "start"}


   def _a_noticed() -> None:
       """`run-a` recorded, then held again and a `governor_limit` notice recorded into it: its line 4 is the new
       `lease_acquired`, its line 5 the notice."""
       program = wired(runs=(SEED_A,))
       held = program.runstore.hold_run(HoldRun(REPO, "run-a"))
       assert isinstance(held, RunHeld), held
       try:
           assert program.runstore.record_notice(RecordNotice("governor_limit", GOVERNOR)) == Recorded()
       finally:
           program.runstore.release_run(ReleaseRun(held.token))
   ```
3. In the `test_watch` parametrize list, after the `id="run"` param (first row), add:
   ```python
       pytest.param(
           _a_noticed, _watch(run_id="run-a"), WatchShown({"events": _ids(range(1, 6), "run-a", range(1, 6))}),
           id="a notice is a line of the stream",
       ),
   ```
4. After `test_watch` (and before `test_an_error_the_controller_does_not_handle_propagates`), add:
   ```python
   def test_a_notice_is_streamed_with_its_kind_and_payload(monkeypatch):
       monkeypatch.setenv("HOME", str(SANDBOX))
       _a_noticed()
       shown = controller().watch(_watch(run_id="run-a"))
       assert isinstance(shown, WatchShown), shown
       last = shown.data["events"][-1]
       assert (last["event"], last["payload"], last["seq"]) == ("governor_limit", GOVERNOR, 5)
   ```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 900 uv run pytest -q tests/modules/runstore/application/test_record_row.py tests/modules/runstore/application/test_watch.py`
Expected: both files error at collection with
`ImportError: cannot import name 'RecordNotice' from 'unlit.modules.runstore.contract'`.

- [ ] **Step 4: Add the command to the contract**

In `unlit/modules/runstore/contract/commands.py`, after class `RecordAttempt` (ends line 248), insert:

```python


@dataclass(frozen=True)
class RecordNotice:
    """Record one notice event of `kind` with `payload` and the given coordinates in the run this process holds;
    `kind` is one of `warning`, `governor_limit`, `step_cost`."""

    kind: str
    payload: Mapping[str, object]
    story_id: str | None = None
    card_id: str | None = None
    phase: str | None = None
    attempt: int | None = None
```

In `unlit/modules/runstore/contract/__init__.py`: add `RecordNotice,` to the `from unlit.modules.runstore.contract.commands import (...)`
list between `RecordCommentFailure,` and `RecordPhase,`; and add `"RecordNotice",` to `__all__` right after
`"RecordAttempt",` (line 182).

- [ ] **Step 5: Add the port method and the holds adapter method**

In `unlit/modules/runstore/application/ports/run_holds.py`, after `record_attempt` (lines 83-86, ending in `...`),
insert:

```python

    def record_notice(
        self,
        kind: str,
        payload: Mapping[str, Any],
        *,
        story_id: str | None = None,
        card_id: str | None = None,
        phase: str | None = None,
        attempt: int | None = None,
    ) -> None:
        """Record one notice event of `kind` (`warning`, `governor_limit` or `step_cost`) with `payload` at the given
        coordinates, and no row of the run's tree. Any other `kind` raises `ValueError` with nothing written."""
        ...
```

In `unlit/modules/runstore/adapters/db_run_holds.py`, after `record_attempt` (lines 175-177), insert:

```python

    def record_notice(
        self,
        kind: str,
        payload: Mapping[str, Any],
        *,
        story_id: str | None = None,
        card_id: str | None = None,
        phase: str | None = None,
        attempt: int | None = None,
    ) -> None:
        """Record the notice through the store of the hold the calling context writes into; `NoRunOpenError` when it
        writes into none, and a kind's `ValueError` propagates unchanged."""
        self._current().record_notice(kind, payload, story_id=story_id, card_id=card_id, phase=phase, attempt=attempt)
```

- [ ] **Step 6: Add the service method and the controller method**

In `unlit/modules/runstore/application/services/hold_service.py`, add `RecordNotice,` to the
`from unlit.modules.runstore.contract import (...)` list between `RecordCommentFailure,` and `RecordRun,`, and after
`record_attempt` (lines 78-80) insert:

```python

    def record_notice(self, cmd: RecordNotice) -> None:
        """Record the command's notice in the held run."""
        self._reader.record_notice(
            cmd.kind, cmd.payload, story_id=cmd.story_id, card_id=cmd.card_id, phase=cmd.phase, attempt=cmd.attempt
        )
```

In `unlit/modules/runstore/application/controller.py`, add `RecordNotice,` to the
`from unlit.modules.runstore.contract import (...)` list between `RecordedUnreadable,` and `RecordPhase,` (keep the
list's existing order style; ruff's isort check will say if it wants it elsewhere), and after `record_attempt` (lines 78-80) insert:

```python

    def record_notice(self, cmd: RecordNotice) -> RecordRowResult:
        """`Recorded()` once the notice event is written; `RecordRefused` when the store gave up after its retries or this
        process holds no run. Any other exception propagates: `LeaseLostError`, and `ValueError` for a kind that is not
        a notice."""
        try:
            self._holds.record_notice(cmd)
        except (StoreBusyError, NoRunOpenError) as error:
            return RecordRefused(kind=_kind(error), message=str(error))
        return Recorded()
```

- [ ] **Step 7: Run the tests to verify they pass**

Run:
```
timeout 900 uv run pytest -q tests/modules/runstore/adapters/test_db_run_store.py \
  tests/modules/runstore/application/test_record_row.py tests/modules/runstore/application/test_watch.py \
  tests/modules/runstore/domain/test_journal.py
uv run ruff check
uv run xarch check --strict
```
Expected: all PASS; ruff and xarch clean.

If the `a notice is a line of the stream` row fails because line 4 is not where the notice landed (for example the
second hold wrote two events), read the actual `events` of `run-a` (`controller().events(ShowEvents("run-a", False,
None, None, None, None, None))`) and fix the expected range and the `seq` in
`test_a_notice_is_streamed_with_its_kind_and_payload` to the notice's real place — never loosen the assertion to
skip the kind.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runstore/application/ports/run_holds.py unlit/modules/runstore/adapters/db_run_holds.py \
  unlit/modules/runstore/contract/commands.py unlit/modules/runstore/contract/__init__.py \
  unlit/modules/runstore/application/services/hold_service.py unlit/modules/runstore/application/controller.py \
  tests/modules/runstore/application/test_record_row.py tests/modules/runstore/application/test_watch.py
git commit -m "feat(runstore): a run records warning, governor_limit and step_cost events"
```

---

## Self-review against the spec

| Spec item | Task |
|---|---|
| §3.1 13 kinds, `NODE_KINDS` unchanged, `NOTICE_KINDS`, `JournalLine` accepts, docstring | Task 1 |
| §3.2 `record_notice`: one fenced job, one row, coordinates, `live`, `run_seq`, clock in job, no node/journal, tree unchanged | Task 2, test 1 |
| §3.2 bad kind → `ValueError` before any job, no `run_seq` spent | Task 2, `test_a_kind_that_is_not_a_notice_is_refused` |
| §3.2 class docstring updated | Task 2 Step 3.4 |
| §3.3 port + `DbRunHolds` forward, `NoRunOpenError`, `ValueError` unchanged | Task 3 Step 5; rows 3-4 and the propagation test |
| §3.4 `RecordNotice` exported, `HoldService`, controller mapping | Task 3 Steps 4, 6 |
| §3.5 watch shows a notice | Task 3, row 5 + kind test |
| §4 empty payload accepted | Task 2, empty-tree test (`{}`) |
| §6 tests 1-8, test map row | Tasks 1-3 |
| §5 out of scope: no SQL, no callers, no payload validation | none of the tasks touch them |

`StoreBusyError` and `LeaseLostError` for `record_notice` come from `submit(..., fenced=True)`, whose behavior is
pinned by the existing fenced-job tests; the spec names no new test for them.
<!-- task-pipeline: validated -->
