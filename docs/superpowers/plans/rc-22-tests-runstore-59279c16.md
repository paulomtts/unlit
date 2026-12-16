# RC.22 tests(runstore): pending_comments, record_subtask, show_checkpoint, show_run_checkpoint, record_phase, save_checkpoint, adopt_run run the real code: design

Card `59279c16` (milestone M09 Real-code tests, story SD Runstore onto real code). Plan: Story D, Task 22 of
`docs/superpowers/plans/2026-12-09-real-code-tests.md`, and its "The migration recipe". Parent spec:
`docs/superpowers/specs/2026-12-09-real-code-tests-design.md`, called **RCT** below. Neither file is in this checkout's
tree. Read them with `git show f649c345:<path>` (the branch `docs/real-code-tests-spec` points at the same commit).
Blocked by RC.21 (`c4f36589`), whose commits `f749fabf`..`cdf755b1` on this branch are the precedent to copy (in
particular `test_record_comment_failure.py` for a row that holds a run, and `test_show_open_checkpoint.py` /
`test_list_checkpoint_cards.py` for a `refused` row by `newer_store()`).

## 1. Goal

Move seven runstore application test files (262 lines, 29 ids) off the old rig (`helpers.controller` over
`FakeRunReads`, `FakeRunHolds`, `FakeRepoFolders` and `Mock(spec=RunJournal)`) onto `wired(...)` of
`tests/modules/runstore/application/wired.py`, so every row runs the real `RunstoreController` over the real
`DbRunReads`, `DbRunHolds` (which is also the journal `bootstrap/app.py` wires) and `LocalRepoFolders`, with real SQLite
and real folders in the sandbox. 26 ids are kept; 3 are dropped by name (section 3.1).

## 2. Inherited constraints

- RCT 4.3 (lines 255-279): `FakeRunHolds` and `FakeRunReads` are SQLite fakes of own code; their real implementations
  are `DbRunHolds(...)` and `DbRunReads(...)` (lines 273-274).
- RCT 4.4 (lines 280-298): `FakeRepoFolders` is a disk fake; the real `LocalRepoFolders` runs (line 293).
- RCT 4.5 (lines 300-308): `RunJournal` is an own fire-only port; its spec mock goes in these files (it stays the
  default of `helpers.py` until Task 28).
- RCT 5.3 (lines 364-401): paths are under `SANDBOX` (`DATA`, `REPO` of `tests/fakes/edges.py`); `wired(**given)` /
  `controller(**given)` write the starting state through the real controller.
- RCT 7 (lines 457-474): a test keeps its path, its function name and its row ids; an id that goes is named under
  `Dropped:` as `fake-only` or `moved to <test id>`; an assertion on an own-code fake becomes an assertion on the
  `Result` or on a real read.
- RCT 8 (lines 476-493): any test over 1 s is fixed or named in the report; suite budget 300 s.
- RCT 3.1 / 4.1 (lines 53-91, 215-228): only the ten edge fakes plus `Mock(spec=Reexec)`; no new `Fake*` class, no fake
  of own code, disk or SQLite.
- Plan, Story D interfaces paragraph; the plan's Global Constraints and Review Focus bind this card.
- Card rules: no `#` comments in `tests/`; docstrings state the contract only; no wall clock; `uv run xarch where
  <path>` before creating a file; the three gates green; the profile, `tests/architecture/test_rules.py`,
  `tests/scenario/`, `tests/soak/` are not edited.
- `xarch where` for these files (integration tier): they may import `bootstrap/`, the runstore `controller`,
  `contract/`, `domain/`, `tests/fakes/` and `tests/modules/runstore/`; never runstore `adapters/`.

## 3. Where the code and the plan disagree (the code wins)

1. **A busy write refusal cannot be made fast, and these three controller methods catch no schema error.**
   `record_subtask`, `record_phase` and `save_checkpoint` (`controller.py:258-286`) map only `StoreBusyError` and
   `NoRunOpenError` to `RecordRefused`; a `StoreSchemaError` from `newer_store()` propagates, so RC.21's trick does not
   reach the `refused busy` path. A real `StoreBusyError` needs another connection holding the write lock past
   `RETRY_ATTEMPTS` tries of `WRITER_BUSY_TIMEOUT_SECONDS` plus real `BusyRetry` pauses (`bootstrap/app.py` builds
   `BusyRetry()` over `time.sleep`/`time.monotonic`, not the edge sleeper and clock): well over 1 s per row. These ids
   are dropped:
   - `test_record_subtask.py::test_record_subtask_result[refused busy]`: moved to
     `tests/modules/runstore/adapters/test_store_run_journal.py::test_a_busy_store_error_propagates_as_the_same_object[a subtask]`
   - `test_record_phase.py::test_record_phase_result[refused busy]`: moved to
     `tests/modules/runstore/adapters/test_store_run_journal.py::test_a_busy_store_error_propagates_as_the_same_object[a phase]`
   - `test_save_checkpoint.py::test_save_checkpoint_result[refused busy]`: moved to
     `tests/modules/runstore/adapters/test_store_run_journal.py::test_a_busy_store_error_propagates_as_the_same_object[a checkpoint]`

   (busy production itself: `tests/modules/runstore/adapters/test_db_run_store.py::test_a_job_busy_past_the_budget_raises_store_busy_error`).
   The report names the gap this leaves (the controller's `StoreBusyError` -> `RecordRefused` mapping of these three
   methods has no integration row) and the `BusyRetry` real-clock wiring under Review Focus 4; both are out of scope
   here. If the implementer finds a real busy write that is fast (under 1 s) without a new fake, the ids are kept
   instead.
2. **The `refused` rows of the readers are a schema refusal, not a busy one.** `pending_comments[refused]` and
   `show_run_checkpoint_result[refused]` use `newer_store()` and expect `ReadRefused("StoreSchemaError", NEWER_REFUSAL)`
   (the RC.21 precedent).
3. **A fresh queued comment has 0 failed attempts** (the fake row had 1): `pending` expects
   `QueuedEntry("r1", "c1", "k1", "hello", 0)`.
4. **A real checkpoint's `seq` starts at 0** and its `saved_at` is the entry's own time.
5. **The real journal's value error is pydantic's `ValidationError`** (a `ValueError` subclass) for a `status` outside
   the run models' literal; its text names the field `status`, not `not a status`.
6. **`FakeRepoFolders`' `~/repo` -> `/home/me/repo` mapping has no real equivalent and `/nowhere` is outside the
   sandbox.** `adopt_run` rows use `REPO`, and the `refused` row uses `SANDBOX / "nowhere"`, with the message built from
   that path.
7. **`RecordedRunSeed` has no `lease`, `phases` or `events`** (`wired.py`); no field is added. Holds, hand-offs,
   enqueues and checkpoints the rows need are done in the test through the real controller, as
   `test_record_comment_failure.py` does.

The commit message and the report name each of these.

## 4. Observable behaviour, per file

All seven files import `controller` (or `wired`, `RecordedRunSeed`, `newer_store`, `NEWER_REFUSAL`) from
`tests.modules.runstore.application.wired` and `NOW`, `REPO`, `SANDBOX` from `tests.fakes.edges`, never from
`helpers`, and no longer import `FakeRunReads`, `FakeRunHolds`, `FakeRepoFolders`, `Mock`, `call`, `RunJournal`,
`CommentRow`, `Checkpoint` or `StoreBusyError`. The sandbox is emptied before each test by the autouse fixture in
`conftest.py`. "Held" below means: `hold_run(HoldRun(REPO, "r1"))` answers `RunHeld` (asserted at setup), the step runs,
and `release_run(ReleaseRun(token))` runs in `finally`. `NO_RUN` is the unchanged text `this process holds no run to
record into: a run's records are written by the process that runs it`.

### 4.1 `test_pending_comments.py` (4 ids, all kept)

Given a recorded `r1` (and `r2` where needed); comments are queued while held with
`enqueue_comment(EnqueueComment(run_id, key, card_id, NOW, body))`, each answering `Recorded()`.

| Id | Given | Then |
|---|---|---|
| `pending` | `r1`/`c1`/`k1`/`hello` queued | `CommentsPending((QueuedEntry("r1", "c1", "k1", "hello", 0),))` |
| `none` | `r1` recorded, nothing queued | `CommentsPending(())` |
| `refused` | `newer_store()` after wiring | `ReadRefused("StoreSchemaError", NEWER_REFUSAL)` |
| `test_the_filters_are_sent_as_given` | queued: `r1`/`c1`, `r1`/`c2`, `r2`/`c1` (distinct keys) | `PendingComments("r1", ("c1",))` answers only the `r1`/`c1` entry |

### 4.2 `test_record_subtask.py` (4 ids, 3 kept, `refused busy` dropped)

Given `RecordedRunSeed("r1", stories=({"card_id": "223f9973", "title": ..., "level": 0},))`; `ENTRY` unchanged.

| Id | When | Then |
|---|---|---|
| `recorded` | held, `RecordSubtask("223f9973", ENTRY)` | `Recorded()`; and `read_recorded_run(ReadRecordedRun("r1"))`'s story `223f9973` has a subtask `4957ac74` with status `escalated`, its branch, base branch and worktree path `/w` |
| `refused no run` | not held | `RecordRefused("NoRunOpenError", NO_RUN)`; the story has no subtask |
| `test_a_value_error_from_the_journal_propagates` | held, `ENTRY` with status `"bogus"` | raises `ValueError` (the real `ValidationError`) matching `status` |

### 4.3 `test_record_phase.py` (4 ids, 3 kept, `refused busy` dropped)

Given `r1` with story `223f9973` and its subtask `4957ac74` (`subtasks=(("223f9973", {"card_id": "4957ac74",
"branch": ..., "base_branch": ...}),)`); `ENTRY` unchanged.

| Id | When | Then |
|---|---|---|
| `recorded` | held, `RecordPhase("223f9973", "4957ac74", ENTRY)` | `Recorded()`; the recorded run's subtask `4957ac74` has one phase `verify`, status `failed`, its error text |
| `refused no run` | not held | `RecordRefused("NoRunOpenError", NO_RUN)`; the subtask has no phase |
| `test_a_value_error_from_the_journal_propagates` | held, a `PhaseEntry` with status `"bogus"` | raises `ValueError` matching `status` |

### 4.4 `test_save_checkpoint.py` (4 ids, 3 kept, `refused busy` dropped)

Given `RecordedRunSeed("r1")`; `CARD_ID`, `ENTRY` (with its `FloorEntry`) unchanged.

| Id | When | Then |
|---|---|---|
| `recorded` | held, `SaveCheckpoint(CARD_ID, ENTRY)` | `Recorded()`; `show_run_checkpoint(ShowRunCheckpoint("r1", CARD_ID))` gives `CheckpointShown(SavedEntry("r1", CARD_ID, 0, ENTRY))` (the floor round-trips) |
| `refused no run` | not held | `RecordRefused("NoRunOpenError", NO_RUN)`; `show_run_checkpoint` gives `CheckpointShown(None)` |
| `test_a_type_error_from_the_journal_propagates` | held, `ENTRY` with agent `{"x": {1}}` | raises `TypeError` matching `not JSON serializable`; `show_run_checkpoint` then gives `CheckpointShown(None)` (nothing written) |

### 4.5 `test_show_checkpoint.py` (4 ids, all kept)

| Id | Given | Then |
|---|---|---|
| `none` | `r1` recorded, no checkpoint; held | `CheckpointShown(None)` |
| `shown` | `r1` seeded with checkpoint `("c1", CheckpointEntry("task", "d1", "turn", {}, AT, None))`; held | `CheckpointShown(SavedEntry("r1", "c1", 0, CheckpointEntry("task", "d1", "turn", {}, AT, None)))` |
| `refused no run` | `r1` recorded; not held | `RecordRefused("NoRunOpenError", NO_RUN)` |
| `test_the_checkpoint_asked_for_is_the_cards_and_the_turn_only_flag` | `r1` seeded: `c1` turn (seq 0), `c1` parked (seq 1), `c2` turn; held | `ShowCheckpoint("c1", turn_only=True)` answers `c1` seq 0; `ShowCheckpoint("c1")` answers `c1` seq 1 |

### 4.6 `test_show_run_checkpoint.py` (5 ids, all kept; no hold)

| Id | Given | Then |
|---|---|---|
| `none` | `r1` recorded, no checkpoint | `CheckpointShown(None)` |
| `shown` | `r1` seeded with `("c1", CheckpointEntry("task", "d1", "turn", {}, NOW, None))`, `NOW` of `tests/fakes/edges.py` | `CheckpointShown(SavedEntry("r1", "c1", 0, ...))` |
| `refused` | `newer_store()` after wiring | `ReadRefused("StoreSchemaError", NEWER_REFUSAL)` |
| `test_the_checkpoint_asked_for_is_the_runs_the_cards_and_the_turn_only_flag[any-reason]` | `r1`: `c1` turn then `c1` parked; `r2`: `c9` turn then `c9` parked | `ShowRunCheckpoint("r1", "c1")` answers `r1`/`c1` seq 1 (parked) |
| `...[turn-only]` | same | `ShowRunCheckpoint("r2", "c9", turn_only=True)` answers `r2`/`c9` seq 0 (turn) |

Each row's `asked` becomes the expected `(run_id, card_id, seq, reason)` of the answer, so a wrong run, card or flag
answers a different entry.

### 4.7 `test_adopt_run.py` (4 ids, all kept)

A handed-off lease is made by: `hold_run(HoldRun(REPO, "r1"))` -> `hand_off_run(HandOffRun(token))` ->
`release_run(ReleaseRun(token))` (the sequence of `tests/modules/runstore/adapters/test_db_run_holds.py`). The test
releases any adopted hold in `finally` with `release_run(ReleaseRun(token))`, `token` being the hand-off token
(`RunAdopted()` carries none; releasing under the hand-off token after an adopt answers `Applied()` and a later
held-only step answers `NoRunOpenError`, checked against the real code).

| Id | When | Then |
|---|---|---|
| `adopted` | handed off; `AdoptRun(REPO, "r1", token)` | `RunAdopted()` |
| `lease not held` | `r1` recorded, nobody holds it; `AdoptRun(REPO, "r1", "t1")` | `LeaseNotHeld("LeaseLostError", "this process lost the lease of run 'r1': no process holds it now")` |
| `refused` | `AdoptRun(SANDBOX / "nowhere", "r1", "t1")` | `HoldRefused("RepoDirError", f"--repo-dir '{p}' is not a directory (resolved to {p})")` |
| `test_the_lease_is_adopted_in_the_located_repository_under_its_token` | handed off; adopt with `REPO` and the hand-off token | the adopted hold writes: after adopt, a held-only step answers success (e.g. `save_checkpoint` answers `Recorded()` and `show_run_checkpoint` shows it, or `show_checkpoint` answers `CheckpointShown(None)` not `NoRunOpenError`); adopting with another token (`"t1"`), done before the adopt under the right token, answers `LeaseNotHeld` of kind `LeaseLostError` (assert the kind, not the text: the real text names the hand-off holder's pid and host, e.g. `pid 328 on this-host holds it now`) |

## 5. Tests

All rows above are integration tier: the real `RunstoreController` from `wired_app` over real `DbRunReads` /
`DbRunHolds` / `LocalRepoFolders` and a real `runs.db` in the sandbox; the only fakes are the edges `wired` builds. No
unit or acceptance test is added.

Recipe step 4: in each file flip the `then` of one row per `Result` variant (`Recorded()` to a `RecordRefused`,
`RecordRefused` to `Recorded()`, `CheckpointShown(None)` to a `SavedEntry`, `seq` 0 to 1, `RunAdopted()` to
`LeaseNotHeld`, the pending entry's attempts 0 to 1, a `match` to other text), run it, see it fail on the real
outcome the id names, and put it back.

Recipe step 8: `uv run pytest -q --durations=10` over the seven files (no row over 1 s expected; a held row is about
0.3 s); `uv run pytest --collect-only -q` before and after: the diff is exactly the three `refused busy` ids of
section 3.1; `uv run pytest -q tests/architecture`.

## 6. Error paths

- A seed the store refuses fails `wired` with `AssertionError` naming the seed (RC.20's contract).
- A setup step (hold, hand-off, enqueue, checkpoint save) that does not answer its success variant fails the test at
  that step with the result shown, never later at the `then`.
- A `refused`/`no run` row must reach its refusal for real: a row whose setup accidentally holds or skips
  `newer_store()` answers the success variant, which step 4 catches.
- A held row releases its hold in `finally`, so a failing row leaves no live lease for the next test (the sandbox
  fixture also empties the store).

## 7. Out of scope

- The other batches of Story D (`test_load_run.py`, `test_show_live_lease.py`, `test_find_live_claim.py`,
  `test_held_run.py`, `test_hold_run.py`, `test_record_row.py` and Tasks 23-28): they stay on `helpers.py`.
- Deleting fakes: `FakeRunReads` (still used by `test_find_live_claim`, `test_load_run`, `test_show_live_lease`),
  `FakeRunHolds` (`test_held_run`, `test_hold_run`, `test_record_row`), `FakeRepoFolders` and the `RunJournal` mock of
  `helpers.py` all keep users; `LEGACY_RUNSTORE` and `LEGACY_MOCKS` in `tests/architecture/test_fakes_are_edges.py` are
  unchanged; `helpers.py` stays (Task 28 deletes it). Step 7's `grep -rlw` confirms this at the end.
- Making `BusyRetry` run on the edge clock and sleeper (reported, not done).
- `wired.py` gains no keyword; `tests/fakes/` is not edited.
- Any change of `unlit/` behaviour, unless a real-code row shows an obvious bug (then fixed with a test and written up
  in `docs/project/engine-deviations.md`).

## 8. Test map

`docs/project/engine-test-map/test_checkpoint.md:31,76` names `RS::test_save_checkpoint_result` and
`RS::test_a_type_error_from_the_journal_propagates`; `test_cli.md:216` and `README.md:1484-1487` name
`test_adopt_run.py` and `test_pending_comments.py` by file. All function names and files are kept, so no map row
changes; `tests/architecture/test_map_rows_name_real_tests.py` proves it.

## 9. Commit

One commit, as the precedent: `tests(runstore): seven runstore use cases run the real code`, a body naming the seven
use cases, the code-wins list of section 3, and

```
Dropped: test_record_subtask.py::test_record_subtask_result[refused busy]: moved to tests/modules/runstore/adapters/test_store_run_journal.py::test_a_busy_store_error_propagates_as_the_same_object[a subtask]
Dropped: test_record_phase.py::test_record_phase_result[refused busy]: moved to tests/modules/runstore/adapters/test_store_run_journal.py::test_a_busy_store_error_propagates_as_the_same_object[a phase]
Dropped: test_save_checkpoint.py::test_save_checkpoint_result[refused busy]: moved to tests/modules/runstore/adapters/test_store_run_journal.py::test_a_busy_store_error_propagates_as_the_same_object[a checkpoint]
```

then the `Co-Authored-By` and `Plan-Hash` trailers of the earlier card commits.


---

# RC.22 runstore: seven use cases run the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move `test_pending_comments.py`, `test_record_subtask.py`, `test_show_checkpoint.py`, `test_show_run_checkpoint.py`, `test_record_phase.py`, `test_save_checkpoint.py` and `test_adopt_run.py` off `helpers.controller` and its fakes onto `wired.controller`, so every row runs the real `RunstoreController` over real SQLite and real folders in the sandbox; 26 ids kept, 3 `refused busy` ids dropped by name.

**Architecture:** Each test file is rewritten whole. Starting state (runs, stories, subtasks, checkpoints) is a `RecordedRunSeed` passed to `controller(runs=...)`; holds, hand-offs and comment queues are made in the test through the real controller and released in `finally`. Write rows assert both the `Result` and a real read-back (`read_recorded_run` or `show_run_checkpoint`). Reader refusals use `newer_store()` (`StoreSchemaError`).

**Tech Stack:** Python 3, pytest, SQLite through `unlit`'s real runstore, `uv run` for every tool.

**Spec:** `docs/superpowers/specs/rc-22-tests-runstore-59279c16.md` (prepended below, verbatim). Parent docs, not in this tree: `git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md` and `git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md`.

## Global Constraints

- No `#` comments in `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay). The new files carry none.
- Docstrings state the contract only; the module docstrings of the seven files are kept word for word.
- Each test keeps its path, its function name and its row ids; the only ids that go are the three `refused busy` ids of spec 3.1.
- Only the ten edge fakes plus `Mock(spec=Reexec)` (all built by `wired`); no new `Fake*` class, no fake of own code, disk or SQLite; `wired.py` gains no keyword; `tests/fakes/` is not edited.
- The seven files import from `tests.modules.runstore.application.wired` and `tests.fakes.edges`, never from `helpers`, and never import runstore `adapters/`.
- No wall clock in a test; no row over 1 s; suite budget 300 s.
- The profile, `tests/architecture/test_rules.py`, `tests/scenario/`, `tests/soak/`, `helpers.py`, `LEGACY_RUNSTORE` / `LEGACY_MOCKS` of `tests/architecture/test_fakes_are_edges.py` are not edited.
- `xarch` scenario-coverage rule: a parametrized `*_result` test has a `then` column whose value is a `Result` variant, and no `if` in its body; extra read-backs go in a separate column (`written`) and branching goes in a helper.
- Gates, all green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- One commit for the whole card (spec 9), with the `Dropped:` lines, `Co-Authored-By` and `Plan-Hash` trailers.
- Never `pkill`/`killall`; stop a stuck test with `timeout`.

## Review Focus

1. **A held row that fails mid-way leaves a live lease.** A reasonable person expects the next row to start clean. Every held path in the plan goes through a `_held` helper whose `release_run` is in `finally`; the conftest sandbox reset also empties the store. Pinned by every held row of Tasks 1-3 (they run one after another in one process; a leaked lease would make the next row's `hold_run` answer `LeaseHeld` and fail at the setup assert).
2. **A `refused no run` row that writes anyway.** The refusal must also leave nothing behind. Pinned in Task 2 by the `written` column: `[]` subtasks, `[]` phases, `CheckpointShown(None)` after the refusal.
3. **A journal error that half-writes.** A `TypeError` from an unserializable agent must leave no checkpoint. Pinned in Task 2 by `test_a_type_error_from_the_journal_propagates`, which reads back `CheckpointShown(None)`.
4. **Reading the wrong run's or wrong card's checkpoint, or ignoring `turn_only`.** Pinned in Task 1: `test_show_checkpoint.py` seeds `c1` turn, `c1` parked, `c2` turn and expects seq 0 for turn-only and seq 1 otherwise; `test_show_run_checkpoint.py` seeds two runs and expects a distinct `(run, card, seq, reason)` per row.
5. **Adopting under a stale token takes the lease anyway.** Pinned in Task 3 by `test_the_lease_is_adopted_in_the_located_repository_under_its_token`: a wrong token answers `LeaseNotHeld`/`LeaseLostError` first, then the right token adopts and a held-only write (`save_checkpoint`) succeeds and is read back. Not pinned here (out of scope, named in the report): the controller's `StoreBusyError` -> `RecordRefused` mapping of `record_subtask`/`record_phase`/`save_checkpoint` and the `BusyRetry` real-clock wiring.

## Facts the engineer needs (all checked against the real code while planning)

- `wired.controller(runs=[RecordedRunSeed(...)])` records each seed under a hold it releases; after it returns nobody holds `r1`.
- `NO_RUN` text is `this process holds no run to record into: a run's records are written by the process that runs it`.
- A fresh queued comment has `0` failed attempts. Checkpoint `seq` counts per run from `0`, in save order across all cards of the run (so `c1` turn, `c1` parked, `c2` turn are seq 0, 1, 2).
- `read_recorded_run(ReadRecordedRun("r1")).run["stories"][i]["subtasks"][j]` is a dict with `card_id`, `branch`, `base_branch`, `status`, `worktree_path` (a `str`), `phases`; each phase dict has `name`, `kind`, `status`, `started_at`, `ended_at`, `detail`, `attempts`.
- A `status` of `"bogus"` in a `SubtaskEntry`/`PhaseEntry` raises pydantic's `ValidationError` (a `ValueError`) whose text names `status`.
- `controller()` called twice in one test writes into the same sandbox store twice: wire once per test.
- A handed-off lease: `hold_run` -> `hand_off_run(HandOffRun(token))` -> `release_run(ReleaseRun(token))`; adopting it with `AdoptRun(REPO, "r1", token)` answers `RunAdopted()`, and `release_run(ReleaseRun(token))` releases the adopted hold. Adopting with another token answers `LeaseNotHeld("LeaseLostError", ...)` whose text names the hand-off holder's pid and host.
- Collected before this card: 16064 tests. After: 16061, the diff being exactly the three `refused busy` ids.

## File Structure

All in `tests/modules/runstore/application/`, each rewritten whole, no file created or deleted:

| File | Responsibility | Task |
|---|---|---|
| `test_pending_comments.py` | list pending comments (read, no hold) | 1 |
| `test_show_checkpoint.py` | the held run's latest checkpoint | 1 |
| `test_show_run_checkpoint.py` | a named run's latest checkpoint (no hold) | 1 |
| `test_record_subtask.py` | write a subtask under a hold | 2 |
| `test_record_phase.py` | write a phase under a hold | 2 |
| `test_save_checkpoint.py` | write a checkpoint under a hold | 2 |
| `test_adopt_run.py` | adopt a handed-off lease | 3 |

Before Task 1, record the baseline: `timeout 300 uv run pytest --collect-only -q 2>/dev/null > /tmp/rc22-before.txt` (Task 3 diffs against it).

---

### Task 1: The three readers run the real code

**Files:**
- Modify (replace whole): `tests/modules/runstore/application/test_pending_comments.py`, `tests/modules/runstore/application/test_show_checkpoint.py`, `tests/modules/runstore/application/test_show_run_checkpoint.py`

**Interfaces:**
- Consumes: `tests.modules.runstore.application.wired`: `controller(runs: Sequence[RecordedRunSeed] = (), ...) -> RunstoreController`, `RecordedRunSeed(id, repository=REPO, status="started", stories=(), subtasks=(), checkpoints=())`, `newer_store() -> None`, `NEWER_REFUSAL: str`; `tests.fakes.edges`: `NOW`, `REPO`.
- Produces: nothing other tasks use. Each file defines its own private `_held(runstore, step)` / `_queue` / `_show` / `_runstore` helpers.

- [ ] **Step 0: Baseline**

Run: `timeout 300 uv run pytest --collect-only -q 2>/dev/null > /tmp/rc22-before.txt; tail -1 /tmp/rc22-before.txt`
Expected: `16064 tests collected ...`

- [ ] **Step 1: Replace `tests/modules/runstore/application/test_pending_comments.py` whole with this content**

```python
"""Use case: list the pending board comments."""
import pytest

from tests.fakes.edges import NOW, REPO
from tests.modules.runstore.application.wired import NEWER_REFUSAL, RecordedRunSeed, controller, newer_store
from unlit.modules.runstore.contract import (
    CommentsPending,
    EnqueueComment,
    HoldRun,
    PendingComments,
    QueuedEntry,
    ReadRefused,
    Recorded,
    ReleaseRun,
    RunHeld,
)

WHEN = PendingComments("r1", ("c1",))


def _queue(runstore, run_id, queued):
    hold = runstore.hold_run(HoldRun(REPO, run_id))
    assert isinstance(hold, RunHeld), hold
    try:
        for key, card_id, body in queued:
            assert runstore.enqueue_comment(EnqueueComment(run_id, key, card_id, NOW, body)) == Recorded()
    finally:
        runstore.release_run(ReleaseRun(hold.token))


def _runstore(queued, newer):
    runstore = controller(runs=[RecordedRunSeed("r1")])
    if queued:
        _queue(runstore, "r1", queued)
    if newer:
        newer_store()
    return runstore


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        ((("k1", "c1", "hello"),), False),
        WHEN,
        CommentsPending((QueuedEntry("r1", "c1", "k1", "hello", 0),)),
        id="pending",
    ),
    pytest.param(((), False), WHEN, CommentsPending(()), id="none"),
    pytest.param(((), True), WHEN, ReadRefused("StoreSchemaError", NEWER_REFUSAL), id="refused"),
])
def test_pending_comments_result(given, when, then):
    assert _runstore(*given).pending_comments(when) == then


def test_the_filters_are_sent_as_given() -> None:
    runstore = controller(runs=[RecordedRunSeed("r1"), RecordedRunSeed("r2")])
    _queue(runstore, "r1", (("k1", "c1", "one"), ("k2", "c2", "two")))
    _queue(runstore, "r2", (("k3", "c1", "three"),))
    assert runstore.pending_comments(WHEN) == CommentsPending((QueuedEntry("r1", "c1", "k1", "one", 0),))
```

- [ ] **Step 2: Run the file and see every row pass on the real code**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_pending_comments.py`
Expected: all pass, no row over 1 s.

- [ ] **Step 3: RED by a flip (recipe step 4): the pending entry's attempts 0 -> 1**

In `tests/modules/runstore/application/test_pending_comments.py` change

```python
CommentsPending((QueuedEntry("r1", "c1", "k1", "hello", 0),)),
```

to

```python
CommentsPending((QueuedEntry("r1", "c1", "k1", "hello", 1),)),
```

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_pending_comments.py`
Expected: FAIL; `test_pending_comments_result[pending]` fails showing the real entry with `0` attempts.

- [ ] **Step 4: Put the flip back and see the file green again**

Restore the exact line of Step 1. Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_pending_comments.py`
Expected: all pass. `git diff tests/modules/runstore/application/test_pending_comments.py` shows only the migration, nothing of the flip.

- [ ] **Step 5: Replace `tests/modules/runstore/application/test_show_checkpoint.py` whole with this content**

```python
"""Use case: show the held run's latest checkpoint of a card."""
from datetime import UTC, datetime

import pytest

from tests.fakes.edges import REPO
from tests.modules.runstore.application.wired import RecordedRunSeed, controller
from unlit.modules.runstore.contract import (
    CheckpointEntry,
    CheckpointShown,
    HoldRun,
    RecordRefused,
    ReleaseRun,
    RunHeld,
    SavedEntry,
    ShowCheckpoint,
)

AT = datetime(2026, 12, 4, 9, 0, tzinfo=UTC)
NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"
WHEN = ShowCheckpoint("c1", turn_only=True)
TURN = CheckpointEntry("task", "d1", "turn", {}, AT, None)
PARKED = CheckpointEntry("task", "d1", "parked", {}, AT, None)


def _held(runstore, step):
    hold = runstore.hold_run(HoldRun(REPO, "r1"))
    assert isinstance(hold, RunHeld), hold
    try:
        return step()
    finally:
        runstore.release_run(ReleaseRun(hold.token))


def _show(checkpoints, held, when):
    runstore = controller(runs=[RecordedRunSeed("r1", checkpoints=checkpoints)])
    if not held:
        return runstore.show_checkpoint(when)
    return _held(runstore, lambda: runstore.show_checkpoint(when))


@pytest.mark.parametrize("given, when, then", [
    pytest.param(((), True), WHEN, CheckpointShown(None), id="none"),
    pytest.param(
        ((("c1", TURN),), True), WHEN, CheckpointShown(SavedEntry("r1", "c1", 0, TURN)), id="shown",
    ),
    pytest.param(((), False), WHEN, RecordRefused("NoRunOpenError", NO_RUN), id="refused no run"),
])
def test_show_checkpoint_result(given, when, then):
    assert _show(*given, when) == then


def test_the_checkpoint_asked_for_is_the_cards_and_the_turn_only_flag() -> None:
    runstore = controller(runs=[RecordedRunSeed("r1", checkpoints=(("c1", TURN), ("c1", PARKED), ("c2", TURN)))])
    shown = _held(runstore, lambda: (
        runstore.show_checkpoint(ShowCheckpoint("c1", turn_only=True)),
        runstore.show_checkpoint(ShowCheckpoint("c1")),
    ))
    assert shown == (
        CheckpointShown(SavedEntry("r1", "c1", 0, TURN)),
        CheckpointShown(SavedEntry("r1", "c1", 1, PARKED)),
    )
```

- [ ] **Step 6: Run the file and see every row pass on the real code**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_show_checkpoint.py`
Expected: all pass, no row over 1 s.

- [ ] **Step 7: RED by a flip (recipe step 4): the `shown` row's seq 0 -> 1**

In `tests/modules/runstore/application/test_show_checkpoint.py` change

```python
((("c1", TURN),), True), WHEN, CheckpointShown(SavedEntry("r1", "c1", 0, TURN)), id="shown",
```

to

```python
((("c1", TURN),), True), WHEN, CheckpointShown(SavedEntry("r1", "c1", 1, TURN)), id="shown",
```

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_show_checkpoint.py`
Expected: FAIL; `test_show_checkpoint_result[shown]` fails showing the real `seq=0`.

- [ ] **Step 8: Put the flip back and see the file green again**

Restore the exact line of Step 5. Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_show_checkpoint.py`
Expected: all pass. `git diff tests/modules/runstore/application/test_show_checkpoint.py` shows only the migration, nothing of the flip.

- [ ] **Step 9: Replace `tests/modules/runstore/application/test_show_run_checkpoint.py` whole with this content**

```python
"""Use case: show a named run's latest checkpoint of a card, with no hold."""
import pytest

from tests.fakes.edges import NOW
from tests.modules.runstore.application.wired import NEWER_REFUSAL, RecordedRunSeed, controller, newer_store
from unlit.modules.runstore.contract import CheckpointEntry, CheckpointShown, ReadRefused, SavedEntry, ShowRunCheckpoint

WHEN = ShowRunCheckpoint("r1", "c1", turn_only=True)
TURN = CheckpointEntry("task", "d1", "turn", {}, NOW, None)
PARKED = CheckpointEntry("task", "d1", "parked", {}, NOW, None)
ENTRIES = {"turn": TURN, "parked": PARKED}


def _runstore(runs, newer):
    runstore = controller(runs=runs)
    if newer:
        newer_store()
    return runstore


@pytest.mark.parametrize("given, when, then", [
    pytest.param(((RecordedRunSeed("r1"),), False), WHEN, CheckpointShown(None), id="none"),
    pytest.param(
        ((RecordedRunSeed("r1", checkpoints=(("c1", TURN),)),), False),
        WHEN,
        CheckpointShown(SavedEntry("r1", "c1", 0, TURN)),
        id="shown",
    ),
    pytest.param(((), True), WHEN, ReadRefused("StoreSchemaError", NEWER_REFUSAL), id="refused"),
])
def test_show_run_checkpoint_result(given, when, then):
    assert _runstore(*given).show_run_checkpoint(when) == then


@pytest.mark.parametrize("when, asked", [
    pytest.param(ShowRunCheckpoint("r1", "c1"), ("r1", "c1", 1, "parked"), id="any-reason"),
    pytest.param(ShowRunCheckpoint("r2", "c9", turn_only=True), ("r2", "c9", 0, "turn"), id="turn-only"),
])
def test_the_checkpoint_asked_for_is_the_runs_the_cards_and_the_turn_only_flag(when, asked) -> None:
    runstore = controller(runs=[
        RecordedRunSeed("r1", checkpoints=(("c1", TURN), ("c1", PARKED))),
        RecordedRunSeed("r2", checkpoints=(("c9", TURN), ("c9", PARKED))),
    ])
    run_id, card_id, seq, reason = asked
    assert runstore.show_run_checkpoint(when) == CheckpointShown(SavedEntry(run_id, card_id, seq, ENTRIES[reason]))
```

- [ ] **Step 10: Run the file and see every row pass on the real code**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_show_run_checkpoint.py`
Expected: all pass, no row over 1 s.

- [ ] **Step 11: RED by a flip (recipe step 4): the `none` row's then to a `SavedEntry`**

In `tests/modules/runstore/application/test_show_run_checkpoint.py` change

```python
pytest.param(((RecordedRunSeed("r1"),), False), WHEN, CheckpointShown(None), id="none"),
```

to

```python
pytest.param(((RecordedRunSeed("r1"),), False), WHEN, CheckpointShown(SavedEntry("r1", "c1", 0, TURN)), id="none"),
```

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_show_run_checkpoint.py`
Expected: FAIL; `test_show_run_checkpoint_result[none]` fails showing the real `CheckpointShown(saved=None)`.

- [ ] **Step 12: Put the flip back and see the file green again**

Restore the exact line of Step 9. Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_show_run_checkpoint.py`
Expected: all pass. `git diff tests/modules/runstore/application/test_show_run_checkpoint.py` shows only the migration, nothing of the flip.

- [ ] **Step 13: Lint and architecture on the three files**

Run: `uv run ruff check tests/modules/runstore/application/test_pending_comments.py tests/modules/runstore/application/test_show_checkpoint.py tests/modules/runstore/application/test_show_run_checkpoint.py && uv run xarch check --strict`
Expected: `All checks passed!` and no `xarch` violation naming these files. If ruff reports `I001`, run `uv run ruff check --fix` on the file and re-run.

- [ ] **Step 14: Stage (the card's single commit is Task 3, spec 9)**

```bash
git add tests/modules/runstore/application/test_pending_comments.py tests/modules/runstore/application/test_show_checkpoint.py tests/modules/runstore/application/test_show_run_checkpoint.py
```

---

### Task 2: The three journal writes run the real code

**Files:**
- Modify (replace whole): `tests/modules/runstore/application/test_record_subtask.py`, `tests/modules/runstore/application/test_record_phase.py`, `tests/modules/runstore/application/test_save_checkpoint.py`

**Interfaces:**
- Consumes: `wired.controller`, `RecordedRunSeed` (as Task 1); `tests.fakes.edges.REPO`; the real `read_recorded_run(ReadRecordedRun) -> RunRecorded | RecordedUnreadable` and `show_run_checkpoint(ShowRunCheckpoint) -> CheckpointShown | ReadRefused` for read-back.
- Produces: nothing other tasks use.

Each `*_result` table has columns `given` (held: `bool`), `when`, `then` (the `Result` variant, as `xarch` scenario-coverage requires) and `written` (the real read-back). The `if held` branch lives in the `_record` helper, not in the test body (`xarch` rejects an `if` there). The `refused busy` row is removed from each table (spec 3.1).

- [ ] **Step 1: Replace `tests/modules/runstore/application/test_record_subtask.py` whole with this content**

```python
"""Use case: record one subtask of the run this process holds, without its phases."""
from dataclasses import replace
from pathlib import Path

import pytest

from tests.fakes.edges import REPO
from tests.modules.runstore.application.wired import RecordedRunSeed, controller
from unlit.modules.runstore.contract import (
    HoldRun,
    ReadRecordedRun,
    Recorded,
    RecordRefused,
    RecordSubtask,
    ReleaseRun,
    RunHeld,
    RunRecorded,
    SubtaskEntry,
)

ENTRY = SubtaskEntry("4957ac74", "m13/task-add-gateverdict-and-the-4957ac74", "m13/story-base", "escalated", Path("/w"))
NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"
STORY = {"card_id": "223f9973", "title": "Gate verdicts", "level": 0}
RECORDED = {
    "card_id": "4957ac74",
    "branch": "m13/task-add-gateverdict-and-the-4957ac74",
    "base_branch": "m13/story-base",
    "status": "escalated",
    "worktree_path": "/w",
}


def _runstore():
    return controller(runs=[RecordedRunSeed("r1", stories=(STORY,))])


def _held(runstore, step):
    hold = runstore.hold_run(HoldRun(REPO, "r1"))
    assert isinstance(hold, RunHeld), hold
    try:
        return step()
    finally:
        runstore.release_run(ReleaseRun(hold.token))


def _subtasks(runstore):
    recorded = runstore.read_recorded_run(ReadRecordedRun("r1"))
    assert isinstance(recorded, RunRecorded), recorded
    (story,) = [story for story in recorded.run["stories"] if story["card_id"] == "223f9973"]
    return [{key: subtask[key] for key in RECORDED} for subtask in story["subtasks"]]


def _record(runstore, held, when):
    if not held:
        return runstore.record_subtask(when)
    return _held(runstore, lambda: runstore.record_subtask(when))


@pytest.mark.parametrize("given, when, then, written", [
    pytest.param(True, RecordSubtask("223f9973", ENTRY), Recorded(), [RECORDED], id="recorded"),
    pytest.param(
        False, RecordSubtask("223f9973", ENTRY), RecordRefused("NoRunOpenError", NO_RUN), [], id="refused no run",
    ),
])
def test_record_subtask_result(given, when, then, written):
    runstore = _runstore()
    assert (_record(runstore, given, when), _subtasks(runstore)) == (then, written)


def test_a_value_error_from_the_journal_propagates():
    runstore = _runstore()
    with pytest.raises(ValueError, match="status"):
        _held(runstore, lambda: runstore.record_subtask(RecordSubtask("223f9973", replace(ENTRY, status="bogus"))))
```

- [ ] **Step 2: Run the file and see every row pass on the real code**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_record_subtask.py`
Expected: all pass, no row over 1 s.

- [ ] **Step 3: RED by a flip (recipe step 4): `Recorded()` to a `RecordRefused`**

In `tests/modules/runstore/application/test_record_subtask.py` change

```python
pytest.param(True, RecordSubtask("223f9973", ENTRY), Recorded(), [RECORDED], id="recorded"),
```

to

```python
pytest.param(True, RecordSubtask("223f9973", ENTRY), RecordRefused("NoRunOpenError", NO_RUN), [RECORDED], id="recorded"),
```

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_record_subtask.py`
Expected: FAIL; `test_record_subtask_result[recorded]` fails showing the real `Recorded()`.

- [ ] **Step 4: Put the flip back and see the file green again**

Restore the exact line of Step 1. Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_record_subtask.py`
Expected: all pass. `git diff tests/modules/runstore/application/test_record_subtask.py` shows only the migration, nothing of the flip.

- [ ] **Step 5: Replace `tests/modules/runstore/application/test_record_phase.py` whole with this content**

```python
"""Use case: record one phase of a subtask of the run this process holds."""
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from tests.fakes.edges import REPO
from tests.modules.runstore.application.wired import RecordedRunSeed, controller
from unlit.modules.runstore.contract import (
    HoldRun,
    PhaseEntry,
    ReadRecordedRun,
    Recorded,
    RecordPhase,
    RecordRefused,
    ReleaseRun,
    RunHeld,
    RunRecorded,
)

AT = datetime(2026, 9, 30, tzinfo=UTC)
ENTRY = PhaseEntry("verify", "deterministic", "failed", AT, AT + timedelta(seconds=5), "ValueError: gate blew up")
NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"
STORY = {"card_id": "223f9973", "title": "Gate verdicts", "level": 0}
SUBTASK = {"card_id": "4957ac74", "branch": "m13/task-add-gateverdict-and-the-4957ac74", "base_branch": "m13/story-base"}
RECORDED = {"name": "verify", "status": "failed", "detail": "ValueError: gate blew up"}


def _runstore():
    return controller(runs=[RecordedRunSeed("r1", stories=(STORY,), subtasks=(("223f9973", SUBTASK),))])


def _held(runstore, step):
    hold = runstore.hold_run(HoldRun(REPO, "r1"))
    assert isinstance(hold, RunHeld), hold
    try:
        return step()
    finally:
        runstore.release_run(ReleaseRun(hold.token))


def _phases(runstore):
    recorded = runstore.read_recorded_run(ReadRecordedRun("r1"))
    assert isinstance(recorded, RunRecorded), recorded
    (story,) = [story for story in recorded.run["stories"] if story["card_id"] == "223f9973"]
    (subtask,) = [subtask for subtask in story["subtasks"] if subtask["card_id"] == "4957ac74"]
    return [{key: phase[key] for key in RECORDED} for phase in subtask["phases"]]


def _record(runstore, held, when):
    if not held:
        return runstore.record_phase(when)
    return _held(runstore, lambda: runstore.record_phase(when))


@pytest.mark.parametrize("given, when, then, written", [
    pytest.param(True, RecordPhase("223f9973", "4957ac74", ENTRY), Recorded(), [RECORDED], id="recorded"),
    pytest.param(
        False, RecordPhase("223f9973", "4957ac74", ENTRY), RecordRefused("NoRunOpenError", NO_RUN), [],
        id="refused no run",
    ),
])
def test_record_phase_result(given, when, then, written):
    runstore = _runstore()
    assert (_record(runstore, given, when), _phases(runstore)) == (then, written)


def test_a_value_error_from_the_journal_propagates():
    runstore = _runstore()
    with pytest.raises(ValueError, match="status"):
        _held(runstore, lambda: runstore.record_phase(RecordPhase("223f9973", "4957ac74", replace(ENTRY, status="bogus"))))
```

- [ ] **Step 6: Run the file and see every row pass on the real code**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_record_phase.py`
Expected: all pass, no row over 1 s.

- [ ] **Step 7: RED by a flip (recipe step 4): the refusal to `Recorded()`**

In `tests/modules/runstore/application/test_record_phase.py` change

```python
        False, RecordPhase("223f9973", "4957ac74", ENTRY), RecordRefused("NoRunOpenError", NO_RUN), [],
```

to

```python
        False, RecordPhase("223f9973", "4957ac74", ENTRY), Recorded(), [],
```

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_record_phase.py`
Expected: FAIL; `test_record_phase_result[refused no run]` fails showing the real `RecordRefused(kind='NoRunOpenError', ...)`.

- [ ] **Step 8: Put the flip back and see the file green again**

Restore the exact line of Step 5. Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_record_phase.py`
Expected: all pass. `git diff tests/modules/runstore/application/test_record_phase.py` shows only the migration, nothing of the flip.

- [ ] **Step 9: Replace `tests/modules/runstore/application/test_save_checkpoint.py` whole with this content**

```python
"""Use case: save one checkpoint of a subtask of the run this process holds."""
from dataclasses import replace
from datetime import UTC, datetime

import pytest

from tests.fakes.edges import REPO
from tests.modules.runstore.application.wired import RecordedRunSeed, controller
from unlit.modules.runstore.contract import (
    CheckpointEntry,
    CheckpointShown,
    FloorEntry,
    HoldRun,
    Recorded,
    RecordRefused,
    ReleaseRun,
    RunHeld,
    SaveCheckpoint,
    SavedEntry,
    ShowRunCheckpoint,
)

CARD_ID = "921ed349"
AT = datetime(2026, 9, 26, tzinfo=UTC)
ENTRY = CheckpointEntry(
    "floors", "d1", "turn", {"name": "subtask-921ed349"}, AT, FloorEntry("explore", 0, "run-2026-09-26-02", 2)
)
NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"
SHOWN = ShowRunCheckpoint("r1", CARD_ID)


def _runstore():
    return controller(runs=[RecordedRunSeed("r1")])


def _held(runstore, step):
    hold = runstore.hold_run(HoldRun(REPO, "r1"))
    assert isinstance(hold, RunHeld), hold
    try:
        return step()
    finally:
        runstore.release_run(ReleaseRun(hold.token))


def _record(runstore, held, when):
    if not held:
        return runstore.save_checkpoint(when)
    return _held(runstore, lambda: runstore.save_checkpoint(when))


@pytest.mark.parametrize("given, when, then, written", [
    pytest.param(
        True, SaveCheckpoint(CARD_ID, ENTRY), Recorded(), CheckpointShown(SavedEntry("r1", CARD_ID, 0, ENTRY)),
        id="recorded",
    ),
    pytest.param(
        False, SaveCheckpoint(CARD_ID, ENTRY), RecordRefused("NoRunOpenError", NO_RUN), CheckpointShown(None),
        id="refused no run",
    ),
])
def test_save_checkpoint_result(given, when, then, written):
    runstore = _runstore()
    assert (_record(runstore, given, when), runstore.show_run_checkpoint(SHOWN)) == (then, written)


def test_a_type_error_from_the_journal_propagates():
    runstore = _runstore()
    unserializable = replace(ENTRY, agent={"x": {1}})
    with pytest.raises(TypeError, match="not JSON serializable"):
        _held(runstore, lambda: runstore.save_checkpoint(SaveCheckpoint(CARD_ID, unserializable)))
    assert runstore.show_run_checkpoint(SHOWN) == CheckpointShown(None)
```

- [ ] **Step 10: Run the file and see every row pass on the real code**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_save_checkpoint.py`
Expected: all pass, no row over 1 s.

- [ ] **Step 11: RED by a flip (recipe step 4): a `match` to other text**

In `tests/modules/runstore/application/test_save_checkpoint.py` change

```python
    with pytest.raises(TypeError, match="not JSON serializable"):
```

to

```python
    with pytest.raises(TypeError, match="not a checkpoint"):
```

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_save_checkpoint.py`
Expected: FAIL; `test_a_type_error_from_the_journal_propagates` fails with `Regex pattern did not match`, the real text being `... is not JSON serializable`.

- [ ] **Step 12: Put the flip back and see the file green again**

Restore the exact line of Step 9. Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_save_checkpoint.py`
Expected: all pass. `git diff tests/modules/runstore/application/test_save_checkpoint.py` shows only the migration, nothing of the flip.

- [ ] **Step 13: Lint and architecture on the three files**

Run: `uv run ruff check tests/modules/runstore/application/test_record_subtask.py tests/modules/runstore/application/test_record_phase.py tests/modules/runstore/application/test_save_checkpoint.py && uv run xarch check --strict`
Expected: `All checks passed!` and no `xarch` violation naming these files (in particular no `scenario-coverage` line: "names no variant in its then column" or "has an `if` expression in its body").

- [ ] **Step 14: Stage**

```bash
git add tests/modules/runstore/application/test_record_subtask.py tests/modules/runstore/application/test_record_phase.py tests/modules/runstore/application/test_save_checkpoint.py
```

---

### Task 3: adopt_run runs the real code; verify the card; commit

**Files:**
- Modify (replace whole): `tests/modules/runstore/application/test_adopt_run.py`

**Interfaces:**
- Consumes: `wired.controller`, `RecordedRunSeed`; `tests.fakes.edges`: `NOW`, `REPO`, `SANDBOX`; the real `hold_run`, `hand_off_run(HandOffRun) -> Applied`, `release_run(ReleaseRun) -> Applied`, `adopt_run(AdoptRun) -> RunAdopted | LeaseNotHeld | HoldRefused`, `save_checkpoint`, `show_run_checkpoint`.
- Produces: the card's single commit.

The table's `when` is a function of the hand-off token (`None` when the row hands nothing off), so the `adopted` row adopts under the real token; `_adopt` releases an adopted hold under that same token.

- [ ] **Step 1: Replace `tests/modules/runstore/application/test_adopt_run.py` whole with this content**

```python
"""Use case: adopt a handed-off run."""
import pytest

from tests.fakes.edges import NOW, REPO, SANDBOX
from tests.modules.runstore.application.wired import RecordedRunSeed, controller
from unlit.modules.runstore.contract import (
    AdoptRun,
    Applied,
    CheckpointEntry,
    CheckpointShown,
    HandOffRun,
    HoldRefused,
    HoldRun,
    LeaseNotHeld,
    Recorded,
    ReleaseRun,
    RunAdopted,
    RunHeld,
    SaveCheckpoint,
    SavedEntry,
    ShowRunCheckpoint,
)

NOWHERE = SANDBOX / "nowhere"
NOT_A_FOLDER = f"--repo-dir '{NOWHERE}' is not a directory (resolved to {NOWHERE})"
NOT_HELD = "this process lost the lease of run 'r1': no process holds it now"
ENTRY = CheckpointEntry("task", "d1", "turn", {}, NOW, None)


def _handed_off(runstore):
    hold = runstore.hold_run(HoldRun(REPO, "r1"))
    assert isinstance(hold, RunHeld), hold
    assert runstore.hand_off_run(HandOffRun(hold.token)) == Applied()
    assert runstore.release_run(ReleaseRun(hold.token)) == Applied()
    return hold.token


def _token(runstore, handed_off):
    if not handed_off:
        return None
    return _handed_off(runstore)


def _adopt(runstore, when):
    result = runstore.adopt_run(when)
    if isinstance(result, RunAdopted):
        runstore.release_run(ReleaseRun(when.token))
    return result


@pytest.mark.parametrize("given, when, then", [
    pytest.param(True, lambda token: AdoptRun(REPO, "r1", token), RunAdopted(), id="adopted"),
    pytest.param(
        False, lambda token: AdoptRun(REPO, "r1", "t1"), LeaseNotHeld("LeaseLostError", NOT_HELD), id="lease not held",
    ),
    pytest.param(
        False, lambda token: AdoptRun(NOWHERE, "r1", "t1"), HoldRefused("RepoDirError", NOT_A_FOLDER), id="refused",
    ),
])
def test_adopt_run_result(given, when, then):
    runstore = controller(runs=[RecordedRunSeed("r1")])
    assert _adopt(runstore, when(_token(runstore, given))) == then


def test_the_lease_is_adopted_in_the_located_repository_under_its_token() -> None:
    runstore = controller(runs=[RecordedRunSeed("r1")])
    token = _handed_off(runstore)
    refused = runstore.adopt_run(AdoptRun(REPO, "r1", "t1"))
    assert isinstance(refused, LeaseNotHeld) and refused.kind == "LeaseLostError", refused
    assert runstore.adopt_run(AdoptRun(REPO, "r1", token)) == RunAdopted()
    try:
        assert runstore.save_checkpoint(SaveCheckpoint("c1", ENTRY)) == Recorded()
    finally:
        runstore.release_run(ReleaseRun(token))
    assert runstore.show_run_checkpoint(ShowRunCheckpoint("r1", "c1")) == CheckpointShown(SavedEntry("r1", "c1", 0, ENTRY))
```

- [ ] **Step 2: Run the file and see every row pass on the real code**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_adopt_run.py`
Expected: all pass, no row over 1 s.

- [ ] **Step 3: RED by a flip (recipe step 4): `RunAdopted()` to `LeaseNotHeld`**

In `tests/modules/runstore/application/test_adopt_run.py` change

```python
    pytest.param(True, lambda token: AdoptRun(REPO, "r1", token), RunAdopted(), id="adopted"),
```

to

```python
    pytest.param(True, lambda token: AdoptRun(REPO, "r1", token), LeaseNotHeld("LeaseLostError", NOT_HELD), id="adopted"),
```

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_adopt_run.py`
Expected: FAIL; `test_adopt_run_result[adopted]` fails showing the real `RunAdopted()`.

- [ ] **Step 4: Put the flip back and see the file green again**

Restore the exact line of Step 1. Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_adopt_run.py`
Expected: all pass. `git diff tests/modules/runstore/application/test_adopt_run.py` shows only the migration, nothing of the flip.

- [ ] **Step 5: Durations over the seven files (recipe step 8)**

Run: `timeout 300 uv run pytest -q --durations=10 tests/modules/runstore/application/test_pending_comments.py tests/modules/runstore/application/test_show_checkpoint.py tests/modules/runstore/application/test_show_run_checkpoint.py tests/modules/runstore/application/test_record_subtask.py tests/modules/runstore/application/test_record_phase.py tests/modules/runstore/application/test_save_checkpoint.py tests/modules/runstore/application/test_adopt_run.py`
Expected: `26 passed`; no duration over 1 s (planning measured about 0.3-0.4 s per row). A row over 1 s is fixed or named in the report.

- [ ] **Step 6: Collection diff is exactly the three dropped ids**

Run: `timeout 300 uv run pytest --collect-only -q 2>/dev/null > /tmp/rc22-after.txt; diff /tmp/rc22-before.txt /tmp/rc22-after.txt`
Expected: exactly these removed lines, plus the count line `16064` -> `16061`:

```
< tests/modules/runstore/application/test_record_phase.py::test_record_phase_result[refused busy]
< tests/modules/runstore/application/test_record_subtask.py::test_record_subtask_result[refused busy]
< tests/modules/runstore/application/test_save_checkpoint.py::test_save_checkpoint_result[refused busy]
```

- [ ] **Step 7: The seven files no longer use the old rig; the fakes keep their other users**

Run: `grep -nE "helpers|FakeRunReads|FakeRunHolds|FakeRepoFolders|Mock|RunJournal|CommentRow|checkpoint_row|StoreBusyError" tests/modules/runstore/application/test_pending_comments.py tests/modules/runstore/application/test_show_checkpoint.py tests/modules/runstore/application/test_show_run_checkpoint.py tests/modules/runstore/application/test_record_subtask.py tests/modules/runstore/application/test_record_phase.py tests/modules/runstore/application/test_save_checkpoint.py tests/modules/runstore/application/test_adopt_run.py`
Expected: no output.

Run: `grep -rlw -e FakeRunReads -e FakeRunHolds -e FakeRepoFolders tests/modules/runstore/application/`
Expected: still lists `helpers.py` and other users (`test_find_live_claim.py`, `test_load_run.py`, `test_show_live_lease.py`, `test_held_run.py`, `test_hold_run.py`, `test_record_row.py`), so no fake is deleted and `tests/architecture/test_fakes_are_edges.py` is unchanged.

- [ ] **Step 8: The three gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green (`tests/architecture` included: `test_map_rows_name_real_tests.py` passes because every function name and file named in `docs/project/engine-test-map/` is kept; `test_no_wall_clock.py` passes).

- [ ] **Step 9: Commit (the card's single commit, spec 9)**

Find the plan's trailer: `git log -1 --format=%B -- docs/superpowers/plans/rc-22-tests-runstore-59279c16.md | grep Plan-Hash` (the docs commit that added this plan carries it). Use that value below in place of `<plan-hash>`. The `Co-Authored-By` line below is an example: use the attribution line your session gives for commits (the earlier card commits carry `Claude Sonnet 5.5`).

```bash
git add tests/modules/runstore/application/test_adopt_run.py
git status --short
git commit -F - <<'MSG'
tests(runstore): seven runstore use cases run the real code

pending_comments, record_subtask, show_checkpoint, show_run_checkpoint, record_phase, save_checkpoint and adopt_run run the real RunstoreController over DbRunReads, DbRunHolds and LocalRepoFolders, with real SQLite and folders in the sandbox. Holds, hand-offs, queued comments and checkpoints are made through the real controller; write rows also read back what was written.

Where the code and the plan disagree, the code wins:
- A busy write refusal cannot be made fast, and record_subtask, record_phase and save_checkpoint catch no StoreSchemaError; their refused busy ids are dropped (below). Not covered here: the controller's StoreBusyError -> RecordRefused mapping of these three methods, and BusyRetry running on the real clock.
- The refused rows of pending_comments and show_run_checkpoint are a schema refusal (newer_store, StoreSchemaError), not a busy one.
- A fresh queued comment has 0 failed attempts.
- A real checkpoint's seq starts at 0 and its saved_at is the entry's own time.
- The real journal's value error is pydantic's ValidationError naming the field status.
- FakeRepoFolders' ~/repo mapping has no real equivalent; adopt_run uses REPO, and its refused row SANDBOX/nowhere.
- RecordedRunSeed has no lease, phases or events; holds, hand-offs, enqueues and checkpoints are done in the test.

Dropped: test_record_subtask.py::test_record_subtask_result[refused busy]: moved to tests/modules/runstore/adapters/test_store_run_journal.py::test_a_busy_store_error_propagates_as_the_same_object[a subtask]
Dropped: test_record_phase.py::test_record_phase_result[refused busy]: moved to tests/modules/runstore/adapters/test_store_run_journal.py::test_a_busy_store_error_propagates_as_the_same_object[a phase]
Dropped: test_save_checkpoint.py::test_save_checkpoint_result[refused busy]: moved to tests/modules/runstore/adapters/test_store_run_journal.py::test_a_busy_store_error_propagates_as_the_same_object[a checkpoint]

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Plan-Hash: <plan-hash>
MSG
git show --stat HEAD
```

Expected: one commit, seven files changed under `tests/modules/runstore/application/`, nothing else.

- [ ] **Step 10: Report**

The report names: the seven use cases; the code-wins list (spec 3, as in the commit body); the three `Dropped:` ids; the uncovered gap (controller `StoreBusyError` -> `RecordRefused` mapping of the three writes has no integration row; `BusyRetry` runs on `time.sleep`/`time.monotonic`, not the edge clock) under Review Focus; the slowest durations of Step 5.

---

## Self-review (done while planning)

- Spec coverage: 4.1, 4.5, 4.6 -> Task 1; 4.2, 4.3, 4.4 -> Task 2; 4.7 -> Task 3; section 5 recipe step 4 -> the flip steps of each file; recipe step 8 -> Task 3 Steps 5-6 and 8; section 6 error paths -> setup asserts (`assert isinstance(hold, RunHeld), hold`, `== Recorded()`, `== Applied()`) and `finally` releases; section 7 -> Task 3 Step 7; section 8 -> Task 3 Step 8 (`test_map_rows_name_real_tests.py`); section 9 -> Task 3 Step 9.
- Deviations from the spec's tables, forced by the gates and the code: the write tables gain a `written` column (the `xarch` scenario-coverage rule wants a variant in `then`); `test_show_checkpoint.py`'s two-ask test wires once and asks twice under one hold (wiring twice in one sandbox doubles the seeds); `test_the_filters_are_sent_as_given` queues with distinct keys `k1`, `k2`, `k3`.
- Every file's content was run against the real code during planning: 26 passed, ruff clean, no `xarch` violation, collection diff exactly the three ids, `tests/architecture` green.
- Placeholders: only `<plan-hash>`, with the command that gives its value.

<!-- task-pipeline: validated -->
