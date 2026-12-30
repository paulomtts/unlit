# 4.13 runs: a store or a board that refuses while a round is prepared is waited for

Card `800d3f47`, milestone live-board-3, plan key `live-board-3/replan-prepare`. Plan card 4.12 of
`docs/superpowers/plans/2026-12-28-live-board-3.md` (branch `docs/live-board-3-spec`, l.726-760). It comes after card
4.12 `4b185122` (merged at `44c0f3e8`/`5a855189`), whose steps it moves.

Parent design: `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on branch `docs/live-board-3-spec` (read
with `git show docs/live-board-3-spec:<path>`). Line numbers below are of that file.

## Goal

A store or a board lock that is busy for a moment between two rounds of a milestone run that plans again is waited
for like a board that cannot be planned: told, counted, paused on and read again. It never ends the run with no
report.

## Inherited constraints

| Constraint | Source |
|---|---|
| `R-CLAIMS`: when a replan is accepted the run's claims become those of the new plan and of the cards it took, in one step under its lease. | design l.222 |
| `R-WAIT`: while the board cannot be planned no new card starts; the reason is recorded and commented once per distinct refusal; read again every `BLOCKER_POLL_SECONDS`; after `BOARD_WAIT_POLLS` reads with one refusal or `BOARD_WAIT_LIMIT` in all the replan gives up. | design l.223 |
| `R-CONTROL`: the lease, the heartbeat and the control window are never interrupted by a replan; the run row stays `started` from start to end. | design l.224 |
| A refused read raises `BoardError`, `CensusOrderError`, `DependencyCycleError`, `CardShapeError`, `StoryBlockedError`, `ClaimedError`, `NotResumableError`, `WorkflowStepError`, `RecordsRefusedError` or `BoardLockError` of `runs`. Any other exception propagates. | design D4 l.367-370 |
| The read covers the steps that prepare the next round (marks, stories opened again, plan rows, re-roll); one of those errors raised there is a refused read and the next read plans, swaps and prepares again. Every step writes what it would write a second time. | design D4 l.372-374 |
| `replan(pre, watch, stop, poster, *, accepted, prepare, waited, commands, allow_no_verification)` is the final signature; `prepare` is the engine's and makes the board and rows ready for the plan it is given. | design §6.2 l.569-572; plan rules l.75-76 |
| Step 5: `prepare(new)` inside `board.write_lock(pre.root)`, the lock taken and the call made in one `waited` call, so on one thread. Step 6: the notice `board_replan`, then `watch.replanned`, then the answer. A refused read from any of steps 2 to 5 makes every step again at the next read. | design §6.2 l.582-586 |
| The engine's `prepare` does `_board_caught_up(new)`, `record_plan`, `reroll_stale_stories`; the warnings of each step are kept as the step returns them; each text of `new.warnings` the run has not met is one `board_fault_known` notice, kept once. Rows in force: earlier rows with the new rows over them; levels in force: `carried_levels`. | design §6.2 l.600-605 |
| Without the outer lock a refused lock reaches the engine as `workflow`'s own error, which `runs` cannot name. A newer plan swaps the claims to it; rows of a replaced plan are `pending` rows of cards not started. | design §6.3 l.655-663 |

Where the design or the plan differs from the card, the card is right.

## Behavior

### B1. `ReplanService.replan` takes `prepare` and calls it under the board's write lock

File: `unlit/modules/runs/application/services/replan_service.py`.

- Signature, final: `replan(pre, watch, stop, poster, *, accepted, prepare, waited, commands, allow_no_verification)`
  with `prepare: Callable[[MilestonePreflight], None]`, placed between `accepted` and `waited`.
- One read that plans again (the pick did not answer `True`, the preflight answered, the swap succeeded) then does,
  in this order:
  1. builds the answer: `dataclasses.replace(pre, milestone_card=…, plan=…, levels=…, tips=…, warnings=…` of the new
     preflight`, keys=<swapped keys>)`, exactly the object today's `_adopt` returns;
  2. in exactly one `waited` call, enters `board.write_lock(pre.root)` and, inside it, calls `prepare(answer)`; so the
     lock is taken and every write of `prepare` is made on one worker thread;
  3. only when that call returned: the `board_replan` notice through `waited`, then `watch.replanned(...)`, then the
     answer is returned. The object returned is the very object `prepare` was handed (`is`).
- `prepare` is never called for a read that answers `pre` (nothing to plan), for a refused pick, preflight or swap, or
  after a stop was requested.
- `BoardLockError` of `runs` (`unlit/modules/runs/domain/errors.py:61`) joins the refused errors. A `BoardLockError`,
  `BoardError`, `RecordsRefusedError` or `WorkflowStepError` (or a subclass) raised by `write_lock` on entry or by
  `prepare` is a refused read like any other:
  - its text is `refusal_text(error)`; for a `BoardLockError` that is `BoardLockError: <the lock's message>`;
  - it is told (one `board_change_refused` notice and one `compose_board_refused` comment, in one `waited` call) when
    its text is not yet told in this call; counted toward `BOARD_WAIT_POLLS` and `BOARD_WAIT_LIMIT`; then
    `pause(BLOCKER_POLL_SECONDS)`, or `PlanRefused(text)` at the limit;
  - no `board_replan` notice is written and `watch.replanned` is not called for it; `watch.asked` stays true, so the
    next read makes the preflight, the swap and the preparation again;
  - the claims swapped by that read stay swapped; the next read swaps again to its own plan's keys.
- Any other exception of `prepare` (for example `LeaseLostError`, `ValueError`, `workflow`'s own `BoardLockError`
  raised by a lock lost in the middle) propagates unchanged and ends the call, with no notice and no
  `watch.replanned`. `asyncio.CancelledError` is never caught; a cancellation while `prepare` runs waits for the
  `waited` call to end, then propagates.
- When the board changed between two reads, each read plans from the board as it is then: the plan swapped, prepared
  and answered is the newer one. Rows an older, refused preparation wrote stay in the store as `pending` rows; nothing
  deletes them.
- Docstrings: the class docstring names the preparation among its writes (made by `prepare`, under the board's write
  lock, through `waited`); the `replan` docstring states `prepare`, steps 1-3 above, `BoardLockError` in the refused
  list, and that a refused preparation is read, swapped and prepared again at the next read.

### B2. The engine hands its preparation as `prepare`

File: `unlit/modules/runs/application/services/milestone_engine_service.py`, `_supervised` (l.329-383 today).

- The engine passes to `replans.replan(...)` a `prepare` that, given the answer preflight `new`, runs on the thread it
  is called on (already the worker thread, under the lock), in this order, each result taken into the engine's state as
  that step returns:
  1. `self._board_caught_up(new)`: its warnings appended to the round's `warnings`;
  2. `self._plans.record_plan(new.levels, root=new.root, branch_prefix=new.branch_prefix)`: its rows kept as the rows
     of the latest preparation (replacing any rows an earlier, refused preparation of this replan kept);
  3. `self._upkeep.reroll_stale_stories(new.plan.stories, new.root)`: its warnings appended;
  4. the faults: each text of `dict.fromkeys(new.warnings)` not in `known`, recorded by `_tell_known`, then added to
     `known` and appended to `warnings`.
- These steps run nowhere else: after `replan` answers a new preflight the engine no longer calls them, and no longer
  wraps each in `_to_completion`. It then only sets `rows = _rows_over(rows, <rows of the latest preparation>)`,
  `carried = carried_levels(carried, new.levels)` and `pre = new`.
- A preparation refused at a later step and made again keeps the warnings of the earlier steps of the refused attempt;
  the repeat of a step already done writes the same thing and answers no new warning (a mark already written is not
  written again, so `re-applied the mark …` is in the report once).
- The rows in force after a replan are the earlier rounds' rows with the rows of the answered plan's preparation over
  them. Rows of a refused attempt for an older plan are not in force.
- Answers `pre`, `None` and `PlanRefused` end the loop as today, with nothing more written.
- The `run` docstring (l.204-263) is updated: the steps of a new preflight run inside the replan, on one worker thread
  under the board's write lock; a `BoardLockError`, `BoardError`, `RecordsRefusedError` or `WorkflowStepError` of any
  of them is a refused read waited for, and the newer plan is the one prepared and answered; the warnings order is
  unchanged. The sentence on exceptions that propagate no longer lists those four refusals for the preparation steps.

### B3. What does not change

- `MilestoneEngineService.recorded` (the first preparation, at the start) is not changed: a refusal there propagates
  as today (`test_a_board_lock_refused_at_the_story_write_propagates_with_the_run_row_kept_and_no_plan_rows` stays
  green).
- No new field, table, event kind, run status, command, option or exit code. `ReplanService.__init__` and
  `tests/modules/runs/application/wired.py`'s `w.replans(pause)` keep their arguments. Nothing in `bootstrap/`.
- The preparation takes no other `ProcessLock` (no git refresh, no repository lock): `MarkRepairService.repair`,
  `RepositoryUpkeepService.reopen_stories`/`reroll_stale_stories` and `PlanRecordService.record_plan` take only the
  board's lock, re-entrantly, through `steps.set_card_status`, and the store.

## Tests

All in the two named files; tier: `tests/modules/runs/application/services/` (application tier: real services wired
as `bootstrap/` wires them, real store, real board, real git in the sandbox; only the agent, clock and pause are
faked). Each refusal is made by a real condition: the store busy because a `sqlite3` connection of the test's own
(`isolation_level=None`) holds `BEGIN IMMEDIATE` on `w.app.settings.data_dir / "runs.db"`, as
`test_a_refusal_the_store_could_not_take_is_told_at_the_next_read` does (l.802); the board's lock refused by
`board_lock_refused(w)` of `milestone_program.py` (l.304), lifted by `board_lock().rmdir()`.

Existing callers of `replan` (`replan_of` l.139 and the direct calls at l.374, l.481, l.563 of
`test_replan_service.py`) pass a `prepare`; `replan_of` gains `prepare: Callable[[MilestonePreflight], None] =
lambda _new: None`. No existing assertion is edited.

### In `test_milestone_engine_service.py` (whole-run behaviour of the engine's own `prepare`)

The wait between reads is a scripted coroutine given to `w.replans(pause)`: it appends the seconds asked and calls
the lift for that pause number, never sleeping.

1. `test_a_busy_store_while_the_plan_is_recorded_is_waited_for_and_the_run_goes_on`. Board `a_story("A", "a1",
   "a2")` plus a second story; while `a1` is implemented a card joins (`joined`). The store is made busy at the first
   `records.record_story` of the replan's preparation only: the program's `records.reclaim` (called only by the replan's
   swap) is wrapped once, and after the real call it arms a one-shot wrapper of `records.record_story` that takes the
   store's lock, calls the real method, and lets the lock go when that call has raised. Do not arm it from the agent's
   effect: the lanes still write story rows after the effect. Asserts: the run ends `done`
   (`run_rows(w)[-1] == "done"`); the added card's phases appear once each (`phases(w)`); exactly one
   `board_change_refused` notice and one `board_replan` notice; one pause of `60.0`.
2. `test_a_board_lock_held_while_a_round_is_prepared_is_waited_for_and_the_mark_is_written`. While `b1` is
   implemented `a1` is set back to `in_progress` and `b2` joins; `board_lock_refused(w)` is called after the swap of
   the replan (the program's `records.reclaim` wrapped once, calling it after the real call), the first pause lifts
   it. Asserts: the `board_change_refused` notice's text is `BoardLockError: ` followed by the lock's message
   (`[Errno 21] Is a directory: '<board_lock()>'`); the run ends `done` and no `RuntimeError` leaves `drive`;
   `w.statuses()["a1"] == "done"`; `b2` is launched once.
3. `test_a_mark_repaired_before_the_plan_rows_were_refused_is_warned_of_once`. As 2, but the board stays free and
   the store is busy at the first `record_story` after the mark repair wrote `done` on `a1` (armed by wrapping the
   program's `steps.set_card_status` after the real call for `a1`). Asserts: the report's `warnings` hold
   `re-applied the mark 'done' on <a1>: the board said 'in_progress'` exactly once; one `board_change_refused` notice;
   the run ends `done`.

### In `test_replan_service.py` (the service's contract with a `prepare` of the test's own)

4. `test_after_a_refused_preparation_the_claims_are_those_of_the_plan_that_was_answered`. Inside
   `w.engine().recorded(pre)`: a card joins (`with_a3`); the `prepare` records the plan through a real
   `PlanRecordService(w.app.ports.runs.records)` and appends the preflight it was handed; at the first call the store
   is held busy for its first `record_story` only. The first pause deletes the joined card and adds another
   (`deleted`, `added`). Asserts: the answer is a `MilestonePreflight` whose plan holds the second card and not the
   first; `prepare` was handed two preflights and the last `is` the answer; the run's claim keys in `claims(w)` equal
   `set(answer.keys)`, the deleted card's claim key is absent and the new card's present; one `board_change_refused`
   and one `board_replan` notice.
5. `test_a_preparation_never_possible_answers_refused_after_thirty_reads`. Inside `w.engine().recorded(pre)`: a card
   joins, then `board_lock_refused(w)`; `replan_of(w, pre, pause=Pauses(), prepare=<appends to a list>)`; the lock is
   lifted before the block ends. Asserts: the answer is `PlanRefused(text)` with `text` starting `BoardLockError: `;
   29 pauses of `60.0`; `prepare` never called (refused on entry); one `board_change_refused` notice; no
   `board_replan` notice.

## Review Focus (for the planner)

- A `WorkflowStepError` or `BoardError` raised inside `prepare` (not only on entry) is a refused read: pin with a
  `test_replan_service.py` test whose `prepare` raises the real error of a refused board write, or fold into test 4's
  assertions.
- A refused preparation followed by a stop request during the pause answers `None` and calls `prepare` no more.
- A `prepare` that raises an error outside the refused list (e.g. `ValueError`) propagates, with no notice and
  `watch.replanned` not called.
- Faults (`board_fault_known`) are told once even when the preparation that told them is followed by a refusal of a
  later attempt (faults are the last step; keep `known` updated as `_tell_known` returns).
- `recorded` keeps propagating refusals at the start (existing test, l.1471).

## Out of scope

- The report and run row of a run whose replan gave up (`PlanRefused` → `escalated`): card 4.14.
- Wiring `ReplanService` into `bootstrap/`: card 4.17.
- Any change to `milestone_preflight_service.py`, `models.py`, `runstore/domain/` or the files the card forbids.

## Stop conditions

Stop and say so if a preparation step is found that does not write the same thing a second time, or one that takes
another `ProcessLock` (`LockOrderError`); or if `git diff -M --numstat` (plans and specs not counted) passes 400 lines.
A natural split: B1 with tests 4 and 5, then B2 with tests 1-3.
