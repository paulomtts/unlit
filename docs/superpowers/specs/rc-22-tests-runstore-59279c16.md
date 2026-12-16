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
