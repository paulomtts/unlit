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
