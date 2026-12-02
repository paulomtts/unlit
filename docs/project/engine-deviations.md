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
