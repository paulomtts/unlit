# Test map: `am` `tests/test_control.py`

Source: `am` at `74cc2a0`, `tests/test_control.py`. Card `ec1565e2`.

## Findings

1. The live control is an adapter (`unlit/modules/runstore/adapters/live_control.py`), not a service: it runs a thread
   and an event loop around `DbRunStore` and has no `Result`, so the controller has nothing to map. The `runs` module
   will reach it through a runstore port or contract that the card adding that use adds. Milestone 5.
2. No port comes with this card: no application code uses the process probe or the store yet. The probe is
   `LocalProcesses` in `unlit/infra/processes.py`, not in `adapters/`: an adapter file must reach `infra/`, a
   `contract/` or an outside package (`parts.adapters.imports.must`), and the probe needs only `os` and `socket`; the
   `infra/` litmus (a technology client that knows no module's types) fits it, as `SystemClock` and `RandomIds`.
   `infra/` has no test tier, so `alive`, `host` and `pid` are proved through `Lease` wired to the real probe
   (`L::test_a_lease_on_the_local_processes_judges_a_same_host_holder_by_its_pid`,
   `L::test_a_lease_on_the_local_processes_records_this_host_and_pid`). `Lease` takes any object with `host()`,
   `pid()` and `alive(pid)` (the private `Protocol` `_Processes`). Closed by card `67137ec6`.
3. `lease_is_live` is `LeaseRow.is_live(now=, here=, pid_alive=, stale_after=)` in `domain/`: adapters cannot import
   `application/logic/`, and `guards.no-callbacks` forbids calling an `alive` callable there. So `Lease` asks the probe
   about the row's pid before the rule runs, also for a row of another host, whose answer is then ignored;
   `os.kill(pid, 0)` sends no signal, so nothing is observable but the extra probe. Milestone 2, the maintainer's
   call.
4. `clock` (`unlit.kernel.time.Clock`), `ids` (`unlit.kernel.identifiers.IdSource`) and `processes` are required by
   `Lease`, and `clock` by `LiveControl`; `am` defaulted them to the real clock, `uuid4`, `os.getpid` and
   `socket.gethostname`. An adapter builds no adapter and reads no clock by default. Milestone 2, the maintainer's
   call.
5. `DbLeases.pending_controls` takes a keyword-only `connection`, as card `8842d47a` did for the checkpoint and outbox
   readers, so the store reads it on the read connection
   (`tests/modules/runstore/adapters/test_db_leases.py::test_pending_controls_reads_through_a_given_connection`).
   Milestone 2, the maintainer's call.
6. `apply_pending`, `watch` and `controlled` are methods of `LiveControl(store, stop, *, clock, interval)`:
   `parts.adapters.holds` refuses a public function at the top level of `adapters/`. `apply_pending(token)`,
   `watch(token)` and `controlled(work, *, lease)` do what `am`'s functions did. Milestone 2, the maintainer's call.
7. `card_claim` and `branch_claim` are static methods of `ClaimRow`: `parts.domain.holds` refuses a function at the
   top level of `domain/`. The key formats `card:<id>` and `branch:<name>` are `am`'s. Milestone 2, the maintainer's
   call.
8. `am`'s `Wrapped` proxies are reshaped: a busy or broken write goes through a `DbLeases` subclass and the real
   `BusyRetry` (`_BusyLeases`), or a `DbRunStore` subclass overrides one method and calls `super()`; an order is
   proved by what a collaborator sees when it is called (the lease row still in place when claims are released, the
   `accepting` each poll sees), not by a list of calls. No hook is replaced. Milestone 2, the maintainer's call.
9. `:356`'s check that `control.py` imports no `sqlite3` is left: no rule pins it. `live_control.py` imports none.
   Milestone 2, the maintainer's call.
10. The heartbeat thread is `unlit-lease-heartbeat`; the warnings are on `unlit.modules.runstore.adapters.live_control`
    (`am`: `agent_manager.control`). None, by design.
11. In `am`, a heartbeat error other than `StoreBusyError` ended the heartbeat thread silently and the lease went stale
    under a live run; `Lease` now logs it as an error naming the token and keeps beating, and only a `LeaseLostError`
    ends the thread. Changes a log line only, no recorded output. Closed by
    `L::test_a_raw_error_is_logged_and_the_next_beat_moves_the_heartbeat`; see
    [engine-deviations.md](../engine-deviations.md).
12. In `am`, `apply_pending` and the close of the window ran synchronously on the event loop, so a busy database
    stalled the run's own tasks. `LiveControl.watch` and `controlled` now run every database call in a worker thread
    (`apply_pending_off_loop`, `asyncio.to_thread`) and keep the order: request then mark each row, watcher stopped,
    window closed, one final sweep; the `StopSignal` is still called on the loop. Closed by
    `L::test_controls_touch_the_database_off_the_event_loop_thread`; see
    [engine-deviations.md](../engine-deviations.md).

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `pid_alive` | `LocalProcesses.alive` in `unlit/infra/processes.py` (Finding 2) |
| `os.getpid()`, `socket.gethostname()` in `Lease` | `LocalProcesses.pid`, `LocalProcesses.host`, injected as `processes` (Findings 2, 4) |
| `lease_is_live` | `LeaseRow.is_live` in `unlit/modules/runstore/domain/lease_row.py` (Finding 3) |
| `LEASE_STALE_SECONDS` | `unlit/modules/runstore/domain/lease_row.py` |
| `CONTROL_POLL_SECONDS`, `HEARTBEAT_SECONDS`, `Lease`, `_logged_if_busy`, `_log` | `unlit/modules/runstore/adapters/live_control.py` |
| `apply_pending`, `watch`, `controlled` | `LiveControl.apply_pending`, `LiveControl.watch`, `LiveControl.controlled` (Finding 6) |
| `card_claim`, `branch_claim` | `ClaimRow.card_claim`, `ClaimRow.branch_claim` (Finding 7) |
| `_utcnow` | an injected `Clock` (Finding 4) |
| `uuid4().hex` | `IdSource.new().hex` (Finding 4) |
| `Store` | `DbRunStore` |
| `store_db.StoreBusyError` | `StoreBusyError` in `unlit/modules/runstore/domain/errors.py` |
| `Wrapped`, `_BusyCleanup`, `_BusyRelease` | `_BusyLeases` and `DbRunStore` subclasses in `L` (Finding 8) |
| `root`, `opened_store` | `_store` in `L` |
| `_send`, `_read_lease`, `_requests`, `_plant`, `_held`, `_all_claims`, `_within`, `_until`, `_heartbeat_threads`, `FakeAgent` | test-local helpers of `L` |
| `_events`, `_control_warnings` | `_handled` and `_warnings` in `L` |
| `_lease_row`, `_at` | `_LEASE` and `_after` in `H` |

## Tests

`L` is `tests/modules/runstore/adapters/test_live_control.py`; `H` is `tests/modules/runstore/domain/test_lease_row.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_pid_alive_true_for_self_false_for_missing_pid_true_on_permission_error:261` | reshaped | `L::test_a_lease_on_the_local_processes_judges_a_same_host_holder_by_its_pid` | rows `this-process`, `init`, `a-reaped-child`: a real reaped child and pid 1 instead of a patched `os.kill`, judged through `Lease` (Finding 2) |
| `test_pid_alive_is_false_for_non_positive_pids_without_signalling:277` | reshaped | `L::test_a_lease_on_the_local_processes_judges_a_same_host_holder_by_its_pid` | rows `pid-zero`, `a-negative-pid`: taken over, so never judged alive (`os.kill(0, 0)` would succeed) |
| `test_lease_is_live_within_stale_window_same_host_live_pid:286` | reshaped | `H::test_is_live` | row `fresh-same-host-live-pid` |
| `test_lease_is_stale_past_window:291` | reshaped | `H::test_is_live` | rows `at-the-boundary`, `just-past-the-boundary`, `a-shorter-stale-after` |
| `test_lease_on_same_host_with_dead_pid_is_not_live:307` | reshaped | `H::test_is_live` | row `same-host-dead-pid`; the probe's answer is `pid_alive` (Finding 3) |
| `test_lease_on_other_host_is_live_regardless_of_pid:319` | reshaped | `H::test_is_live` | rows `other-host-dead-pid`, `other-host-stale` |
| `test_control_constants_match_the_design:327` | reshaped | `H::test_lease_stale_seconds_is_thirty`, `L::test_the_control_constants` | split by where each constant lives |
| `test_control_module_imports_no_cli_orchestrate_or_grafo:333` | left | | source scan; `xarch check --strict` holds what a part may import |
| `test_control_does_not_import_sqlite3:356` | left | | source scan; no rule pins it (Finding 9) |
| `test_card_claim_and_branch_claim_name_their_keys:372` | reshaped | `H::test_claim_keys` | static methods of `ClaimRow` (Finding 7) |
| `test_lease_acquires_on_enter_and_releases_on_exit:383` | reshaped | `L::test_a_lease_holds_the_run_while_entered_and_releases_it_on_exit` | the default pid and host are `_Host`'s; the real ones are `L::test_a_lease_on_the_local_processes_records_this_host_and_pid` |
| `test_lease_releases_on_exception_and_reraises:405` | reshaped | `L::test_a_lease_releases_on_an_exception_and_re_raises_it` | |
| `test_lease_close_window_stops_accepting:414` | reshaped | `L::test_lease_close_window_stops_accepting` | |
| `test_lease_heartbeat_thread_beats_and_stops_on_exit:421` | reshaped | `L::test_the_heartbeat_thread_beats_and_stops_on_exit` | a `DbRunStore` subclass for `Wrapped` |
| `test_lease_heartbeat_survives_a_store_busy_error:444` | reshaped | `L::test_a_missed_heartbeat_is_logged_and_the_next_beat_moves_it` | `_BusyLeases` through the real retry; the thread alive after the busy beats |
| `test_a_missed_heartbeat_is_logged_and_the_next_beat_moves_it:466` | reshaped | `L::test_a_missed_heartbeat_is_logged_and_the_next_beat_moves_it` | `_BusyLeases` with `2 * RETRY_ATTEMPTS` busy calls for the patched `beat` |
| `test_lease_heartbeat_ends_on_a_raw_operational_error:499` | reshaped | `L::test_a_raw_error_is_logged_and_the_next_beat_moves_the_heartbeat` | a raw `disk I/O error`, which the real retry does not retry, for `database is locked`, which it would; `unlit` logs it and keeps beating where `am` ended the thread (Finding 8) |
| `test_a_lease_fences_its_store_only_while_it_is_held:527` | reshaped | `L::test_a_lease_fences_its_store_only_while_it_is_held` | the takeover by an observer `UPDATE`; a fenced `submit` for `record_run` |
| `test_a_lease_takes_its_claims_and_displaces_nothing_on_a_fresh_run:555` | reshaped | `L::test_a_lease_takes_its_claims_and_displaces_nothing_on_a_fresh_run` | |
| `test_a_lease_takes_over_a_holder_that_is_stale_at_its_own_clock:568` | reshaped | `L::test_a_lease_takes_over_a_holder_that_is_stale_at_its_own_clock` | |
| `test_a_lease_refuses_a_live_holder_and_leaves_no_trace:581` | reshaped | `L::test_a_lease_refuses_a_live_holder_and_leaves_no_trace` | the store unbound afterwards too |
| `test_a_lease_refuses_a_key_another_live_run_claims:601` | reshaped | `L::test_a_lease_refuses_a_key_another_live_run_claims` | |
| `test_lease_exit_releases_claims_then_lease_even_on_exception:622` | reshaped | `L::test_lease_exit_releases_claims_while_the_lease_still_stands_then_the_lease` | the order is what `release_claims` sees, the lease row still in place (Finding 8); the exception half is `L::test_a_lease_releases_on_an_exception_and_re_raises_it` |
| `test_lease_exit_leaves_a_new_holders_lease_and_claims_alone:656` | reshaped | `L::test_lease_exit_leaves_a_new_holders_lease_and_claims_alone` | |
| `test_busy_releases_on_a_failing_exit_are_logged_and_the_error_kept:677` | reshaped | `L::test_busy_releases_on_a_failing_exit_are_logged_and_the_error_kept` | `_BusyLeases`; the binding seen by a fenced write after a steal, not `_token` |
| `test_a_busy_release_on_a_clean_exit_still_raises:701` | reshaped | `L::test_a_busy_release_on_a_clean_exit_still_raises` | the attempts counted by `_BusyLeases` |
| `test_a_non_busy_release_error_on_a_failing_exit_keeps_todays_behaviour:714` | reshaped | `L::test_a_non_busy_release_error_on_a_failing_exit_propagates` | |
| `test_a_handed_off_lease_stops_beating_unbinds_and_releases_nothing:741` | reshaped | `L::test_a_handed_off_lease_stops_beating_unbinds_and_releases_nothing` | |
| `test_an_adopting_lease_keeps_the_token_and_claims_and_releases_both_on_exit:770` | reshaped | `L::test_an_adopting_lease_keeps_the_token_and_claims_and_releases_both_on_exit` | a `DbRunStore` subclass whose `take_lease` fails the test |
| `test_an_adopting_lease_refuses_a_token_that_no_longer_holds_the_run:800` | reshaped | `L::test_an_adopting_lease_refuses_a_token_that_no_longer_holds_the_run` | |
| `test_apply_pending_requests_each_row_in_order_and_marks_handled:817` | reshaped | `L::test_apply_pending_requests_each_row_in_order_and_marks_it_handled` | `LiveControl.apply_pending` (Finding 6) |
| `test_a_request_under_an_old_lease_token_is_never_applied:847` | reshaped | `L::test_a_request_under_an_old_lease_token_is_never_applied` | |
| `test_watch_swallows_store_busy_error_and_keeps_polling:863` | reshaped | `L::test_watch_swallows_store_busy_and_keeps_polling`, `L::test_watch_ends_on_any_other_error` | split; rows `runtime-error`, `raw-operational-error` |
| `test_controlled_returns_work_result_and_applies_a_request_sent_mid_run:912` | reshaped | `L::test_controlled_returns_the_works_result_and_applies_a_request_sent_mid_run` | |
| `test_controlled_cancels_work_and_reraises_when_the_watcher_crashes:932` | reshaped | `L::test_controlled_cancels_the_work_and_re_raises_when_the_watcher_crashes` | |
| `test_controlled_closes_the_window_then_sweeps_once_on_exit:958` | reshaped | `L::test_controlled_closes_the_window_then_sweeps_once_on_exit` | the order is the `accepting` each poll saw, `[True, False]` (Finding 8) |
| `test_controlled_cancels_work_on_exception_and_always_stops_the_watcher:993` | reshaped | `L::test_controlled_cancels_the_work_on_an_exception_and_always_stops_the_watcher` | |
| `test_busy_cleanup_writes_after_a_failed_work_are_logged_not_raised:1031` | reshaped | `L::test_busy_cleanup_after_a_failed_work_is_logged_not_raised` | `_BusyLeases` for `_BusyCleanup` |
| `test_busy_cleanup_writes_never_replace_a_cancellation:1063` | reshaped | `L::test_busy_cleanup_never_replaces_a_cancellation` | |
| `test_a_busy_final_sweep_after_work_returned_still_raises:1092` | reshaped | `L::test_a_busy_final_sweep_after_the_work_returned_still_raises` | |

Counts: Tests 40, Mapped 38 (moved 0, reshaped 38), Left 2, Added 2.

## Added

- `L::test_a_lease_refuses_a_same_host_holder_only_while_its_pid_lives`: rows `pid-alive` (refused), `pid-dead`
  (taken over): the probe's answer about the holder's pid decides (Finding 3).
- `L::test_a_lease_on_the_local_processes_records_this_host_and_pid`: the row carries `os.getpid()` and
  `socket.gethostname()` (Finding 2).
