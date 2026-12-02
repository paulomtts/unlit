# Deviations of `unlit` from `am`

Each section is a place where `unlit` deliberately prints or does something other than `am` (`agent-manager`, commit
`74cc2a0`), because `am` has a defect the maintainer chose to fix. The recordings of milestone 0 stay as `am` made them;
milestone 5's replay of them must expect each difference below. A deviation that changes a recorded value also changes
the `unlit` test that pinned the old value, and that edit is the deviation, not a weakened test.

## The writer's busy timeout is 250 ms

- **`am`.** The writer connection waits `BUSY_TIMEOUT_SECONDS = 30.0` inside SQLite for a lock. A contended `BEGIN
  IMMEDIATE` blocks about 30 s, so `BusyRetry` sees its 10 s deadline passed after one try and raises `StoreBusyError`
  ('1 attempt(s) over 30.0 s'); the 5-attempt budget never fires, and the stalled single writer thread makes a queued
  `beat` land late against `LEASE_STALE_SECONDS = 30`.
- **`unlit`.** The writer connection sets `PRAGMA busy_timeout` to `WRITER_BUSY_TIMEOUT_SECONDS = 0.25`
  (`unlit/modules/runstore/adapters/db_run_store.py`), so `BusyRetry`'s tries and backoff do the waiting. A write that
  stays blocked is tried 5 times and raises '5 attempt(s) over N s'. `RunsDatabase`'s 30 s stays for opening the file
  and for reads.
- **Differs from.** The recording `store_busy_exit_3` (its envelope and cleanup messages say '1 attempt(s)') and `am`'s
  pin of the 30 s write wait; the `unlit` pin is `test_the_writer_waits_for_a_lock_a_quarter_second_so_the_retries_do_the_waiting`.
- **Commit.** `78fa7bf`.
- **Milestone 5.** The replay of `store_busy_exit_3` must expect 'through 5 attempt(s)' where the recording says
  '1 attempt(s)'.

## Every datetime prints as ISO 8601 with a `T`

- **`am`.** The envelope serialiser dumps with `default=str`, so a `datetime` prints as `2026-10-07 05:48:08+00:00`
  (space) in `runs` `started_at` and in the `status` tree's `started_at` and `ended_at`, while `lease_fields`,
  `control_view` and events print `2026-10-07T05:48:08+00:00` (`T`).
- **`unlit`.** `unlit/cli/terminal.py` prints every `datetime` with `.isoformat()`; offsets stay `+00:00`, no `Z`.
- **Differs from.** The recordings that mask those values as `<time:N:space-offset>`: `contract_runs`, `contract_status`
  and the other `contract_*` and `board_*` recordings holding a `runs` or `status` read (3,593 values in all).
- **Commit.** `265c5ed`.
- **Milestone 5.** The replay must expect the `T` form where a recording holds the space form for `started_at` and
  `ended_at`.

## `highest_attempt` reads like `recorded_attempts`

- **`am`.** `highest_attempt` creates the run's folder and counts a plain file named `<phase>.N` as an attempt, while
  `recorded_attempts` creates nothing and counts only folders.
- **`unlit`.** `LocalRunTree.highest_attempt` counts the folders `recorded_attempts` lists and creates nothing; a plain
  file stops the count. Nothing in `unlit` calls it outside tests.
- **Differs from.** `am`'s pin of the plain file counted and of the run folder made. No recording holds an output that
  depends on it (searched `tests/scenario/recordings/*.json`; no command reaches the function).
- **Commit.** `6e3be04`.
- **Milestone 5.** The replay need expect nothing.

## A naive `now` given to `backup_path` is UTC

- **`am`.** A naive datetime is read as local time, so the backup stamp depends on the machine's zone.
- **`unlit`.** `StoreLayout.backup_path` reads a naive datetime as UTC, like the rest of the module.
- **Differs from.** No `am` test and no recording pins it; production passes an aware clock time.
- **Commit.** `a375939`.
- **Milestone 5.** The replay need expect nothing.

## `review_blockers_gate` renders blockers as JSON

- **`am`.** A non-string blocker is rendered with Python `str`: `review left 2 unresolved blocker(s): 1; {'a': 1}`.
- **`unlit`.** It is rendered with `_js_text`, as `critic_blockers_gate` renders a reason: `1; {"a":1}`, `true`, `null`.
- **Differs from.** `am`'s `test_non_string_blockers_are_rendered_not_raised_on:886`; the `unlit` pin is
  `test_review_blockers_gate[non-string blockers are rendered as json, like the critic's reason]`. The recordings hold only
  string blockers (`review left 1 unresolved blocker(s): the review-fail marker names ...`), so none changes.
- **Commit.** `8e5f470`.
- **Milestone 5.** The replay need expect nothing for the recordings; a run with a non-string blocker shows JSON.

## `review_blockers_gate` judges an `unresolved_blockers` that cannot be iterated

- **`am`.** A truthy `unresolved_blockers` with no iteration (`5`, `True`) raises `TypeError`, unlike every other gate.
- **`unlit`.** Such a value is one blocker: the verdict is `{"blocked": "review", "detail": "review left 1 unresolved
  blocker(s): 5"}` (`true` for `True`).
- **Differs from.** `am` has no test of it; `unlit` pinned the `TypeError` and now pins the verdict
  (`test_an_unresolved_blockers_value_with_no_iteration_is_judged_as_one_blocker`). No recording holds such a value.
- **Commit.** `31d6921`.
- **Milestone 5.** The replay need expect nothing.
