# Test map: `am` `tests/store/test_contention.py`

Source: `am` at `74cc2a0`, `tests/store/test_contention.py`. Card `36516290`.

## Findings

1. The tests drive `BusyRetry` and a `BEGIN IMMEDIATE` write with raw SQL on `runs.db`'s tables, not `am`'s `Store`.
   Through the store, card `fcd8d458` proves the `run_seq` of each write and the event line it returns after a busy
   re-run, after a failed row write and under concurrent callers (`tests/modules/runstore/adapters/test_db_run_store.py`:
   `test_a_busy_re_run_of_a_record_writes_one_event_and_one_row`,
   `test_a_failed_row_write_leaves_no_event_and_spends_no_run_seq`, `test_concurrent_record_calls_all_land`).
   `load_run` after a retried write and `replay_events == load_run` after a store is abandoned are proved by
   `test_load_run_after_a_busy_re_run_holds_one_row_and_agrees_with_the_events` and
   `test_replay_events_agrees_with_load_run_after_a_store_is_abandoned` (an abandoned store, `inherit_across_fork`
   without `close`, stands for the crash). Closed by card `599ac420`.
2. The soak tests are outside `uv run pytest -q` (`pyproject.toml` `norecursedirs`), as in `am` (design l. 203-204);
   they are run by hand with `uv run pytest tests/soak -q`. None, by design.
3. `am` patched `BUSY_TIMEOUT_SECONDS` before `Store.open`; here the test sets the write connection's `PRAGMA
   busy_timeout`. `RunsDatabase`'s 30 s stays as it is; `am`'s note that 30 s leaves no room for a retry inside the
   10 s deadline carries over unchanged, for the parent story. Flagged for the maintainer.
   Audit: the 30 s wait was real. A contended `BEGIN IMMEDIATE` blocked about 30 s inside SQLite, so `BusyRetry.run`
   saw `elapsed >= deadline_seconds` after one try and raised `StoreBusyError` ('1 attempt(s) over 30.0 s'); the retry
   budget never fired on lock contention, and the 30 s stall blocked the single writer thread, so a queued `beat`
   landed late against `LEASE_STALE_SECONDS = 30`. Closed by commit `78fa7bf`: the write connection's busy timeout is
   `WRITER_BUSY_TIMEOUT_SECONDS = 0.25`, proved by `test_a_write_against_a_held_lock_is_tried_every_attempt_of_the_budget`,
   `test_a_write_succeeds_when_the_lock_is_released_within_the_budget` and the renamed pin
   `test_the_writer_waits_for_a_lock_a_quarter_second_so_the_retries_do_the_waiting`. A deliberate deviation from `am`
   that differs from the recording `store_busy_exit_3`, listed in [engine-deviations.md](../engine-deviations.md).
4. A soak test may import only `adapters/` and `bootstrap/` (`architecture/unlit/unlit.yaml:344`). So the write is
   the test's own `_write_story` (`BEGIN IMMEDIATE`, insert, commit, roll back on any error) instead of `immediate`;
   "busy" is `sqlite_errorcode == SQLITE_BUSY` instead of `is_busy`; `StoreBusyError` is checked by its class name and
   attributes; `RunsDatabase` gets a local id source. `immediate` and `is_busy` themselves are proved by
   `test_runs_database.py` and `test_busy_retry.py` ([test_db.md](test_db.md)). Flagged for the maintainer; none if
   accepted.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `tests/storehelpers.py`: `DB_HOLDER` | `_HOLDER` in `S`: plain `sqlite3`, the database path in `argv[1]` |
| `tests/storehelpers.py`: `hold_db`, `release_db`, `reap` | `_hold` (the script an argument, not a patched global), `_release`, `_reap` in `S`; `_held` reaps the holder on every exit |
| `AttemptLog` | `AttemptLog` in `S`: `wrap(job)` returns the logged job handed to `BusyRetry.run`, instead of patching `run_with_retry` |
| the `attempts` fixture | none: each write wraps its own job |
| `_patch_budget` | `BusyRetry`'s arguments and the write connection's `PRAGMA busy_timeout` (Finding 3) |
| `CRASH_CHILD` | `_CRASH` in `S`: opens the file with `RunsDatabase.open_db`, inserts the event under `BEGIN IMMEDIATE`, kills itself before the `stories` row |
| `store_db.immediate`, `store_db.is_busy`, `StoreBusyError` in the test | `_write_story`, `sqlite_errorcode == SQLITE_BUSY`, the class name (Finding 4) |
| `Store.record_run`, `Store.record_story`, `store_events.head`, `_events`, `_node_seqs` | raw SQL on `projects` and `events` (Finding 1) |

## Tests

`S` is `tests/soak/runstore/test_contention.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_the_foreign_holder_reports_head_and_releases_on_request:82` | reshaped | `S::test_the_foreign_holder_reports_head_and_releases_on_request` | raw SQL seed, not `Store.record_run` |
| `test_hold_db_fails_the_test_when_the_child_never_reports_held:106` | reshaped | `S::test_hold_fails_the_test_when_the_child_never_reports_held` | the script is an argument |
| `test_a_foreign_hold_shorter_than_busy_timeout_is_waited_out_in_one_attempt:204` | reshaped | `S::test_a_foreign_hold_ends_in_exactly_one_write[waited-out-in-one-attempt]` | a row of the soak table |
| `test_a_foreign_hold_inside_the_retry_budget_succeeds_after_a_retry:233` | reshaped | `S::test_a_foreign_hold_ends_in_exactly_one_write[won-by-a-retry]` | a row of the soak table; the `Store` half is Finding 1 |
| `test_a_foreign_hold_past_the_retry_budget_raises_store_busy_error_and_spends_no_seq:277` | reshaped | `S::test_a_foreign_hold_ends_in_exactly_one_write[past-the-budget]` | a row of the soak table; the journal half is Finding 1 |
| `test_a_writer_killed_between_event_insert_and_row_write_leaves_no_partial_write:368` | reshaped | `S::test_a_writer_killed_between_event_insert_and_row_write_leaves_no_partial_write` | the `replay_events` and `load_run` half is Finding 1 |
