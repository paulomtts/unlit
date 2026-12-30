# 4.15 runs: a pause, a cancel or an escalation wins over a replan

Card `567c925c`, Plan-Key `live-board-3/engine-end-order`. Kind: behavior. Estimate: about 150 lines, tests and code
together.

## Goal

What a person asks of a run while it waits for its board, and what a lane ran into, decide how the run ends. A
refused board ends a run `escalated` only when no cancel, no escalated lane and no pause came first.

## Inherited constraints

- The design, section 6.2, `S/milestone_engine_service.py` (design lines 593-611). Step 3 of the loop: a requested
  stop or an escalated outcome ends the loop before `replans.replan` is asked. Step 4: `None` ends the loop. The
  ends are looked at in this order: a cancel, an escalated lane, a pause, a refused board, then Integrate. A cancel
  or a pause can arrive after the wait gave up, because the control window applies pending requests once more when
  the work returns. It then wins.
- The design, section 6.2, `S/replan_service.py`, step 1 of a read (design line 577): `stop.stop_requested()`
  answers `None`.
- The design, section 6.3, "Pause, cancel, kill" (design lines 702-707): a stop asked while the run waits for the
  board ends the run `stopped` or `canceled` with the usual report.
- The design, D4 (design lines 360-375): `BLOCKER_POLL_SECONDS` (60 s) between reads, and `BOARD_WAIT_POLLS = 30`
  reads with the same refusal. A `ClaimedError` is a refused read.
- Plan card 4.13 (its bullets two and three; this milestone's 4.15): `None` from the replan ends the run as a stop
  ends it today, on the outcomes carried so far. `LiveControl.controlled` sweeps pending requests once more, so a
  cancel or pause on the stop wins over `PlanRefused`.
- `CLAUDE.md` and the card's rules. No `#` comments. Docstrings state the contract only. Tests run real code over
  `wired`, and only edges are faked. Nothing is added to `tests/fakes/`. No test sleeps or asserts on the wall clock.
  No existing test or assertion is edited. Nothing stored changes shape.

## Current state (verified on HEAD `e52222a2`)

The behavior is already in the engine, from cards 4.9b and 4.14.
`unlit/modules/runs/application/services/milestone_engine_service.py`:

- `_supervised` (about lines 341-399): after each round, the loop returns `refused=None` when `stop.requested is not
  None` or an outcome escalated, before `replans.replan` is called. A `PlanRefused` answer returns as `refused`.
  `None`, or the preflight in force, returns `refused=None`.
- `run` (about lines 295-316) checks the ends in this order: `stop.requested == "cancel"`, an escalated outcome,
  `stop.requested == "pause"`, `refused is not None`, and then the story run or Integrate.
- `self._records.controlled_async` runs `LiveControl.controlled`
  (`unlit/modules/runstore/adapters/live_control.py`, about lines 257-293). After the work returns, it closes the
  window and makes one final `apply_pending_off_loop` sweep. A request recorded in the store during the last pause
  therefore lands on the stop before `run` looks at the ends.

So this card adds four tests that pin the behavior and makes one docstring sentence in `run` explicit. No engine
logic changes. If a test fails against the current engine, that is a real defect. Fix it in
`milestone_engine_service.py` only, and keep the order above.

## Behavior

1. **A stop asked during the wait.** The run's stop gets a pause or a cancel while `replans.replan` waits between
   two refused reads. The next read answers `None`, and the run ends `stopped` (pause) or `canceled` (cancel). It
   uses `controlled_payload` on the outcomes carried so far: the yielded lane is a `stopped` row before its next
   card. No Integrate runs and the integration is never built. The report has no `phase`, `escalated` or
   `failed_phase` key. On a cancel, each card a lane parked gets one `compose_canceled` comment with the branch
   recorded on its row. One run-end comment goes on the milestone.
2. **An escalated lane wins over a replan.** A lane escalates in a round in which the board also changed. The loop
   ends without calling `replans.replan`. No `board_replan` notice is written, the added card is never launched, and
   the run ends `escalated` with `escalated_payload` and no Integrate.
3. **A request recorded in the store as the wait gives up wins over the refusal.** A cancel is recorded in the store
   through the real controller path (`records.request_control`) during the last pause of the wait. The test does not
   touch the stop. The run ends `canceled`, not `escalated`, whether the watcher applied the request before the last
   read (the read then answers `None`) or the final sweep applied it after the read answered `PlanRefused`. The
   report is the cancel payload, with no `phase` key, and no Integrate runs.
4. **The order of the ends** stays: a cancel, an escalated lane (`control: pause` added on a pause), a pause, a
   refused board, then a story run's `done` or Integrate. The first that holds wins.

### Error paths

- With no pause scripted, a replan that waits fails the test (`w.replans()` defaults to `unscripted`). The test for
  point 2 relies on this, so a replan that is asked but should not be fails loudly.
- Every cross-thread wait in a test is bounded by `HANG_GUARD`, and its result is asserted `True`.

## Docstring of `run`

The order is already stated ("the first match winning: `canceled` on a cancel …, `escalated` when a lane escalated
…, `stopped` on a pause, then `escalated` when a replan answered `PlanRefused`"). Add one contract sentence beside
it: a replan that answers `None` (a stop was asked during its wait) ends the run on that stop, and a pause or cancel
that the control window applies after the work returned is on the stop when the ends are looked at, so it wins over
a `PlanRefused`. Contract only: no history, no card numbers.

## Tests

All four are in `tests/modules/runs/application/services/test_milestone_engine_service.py`, the engine's service
tier: real engine, real replan, real watch, real store and control window over `wired`, with only the agent, clock
and pause faked. They go there because what they check (which end wins) is decided in `MilestoneEngineService.run`
together with `LiveControl.controlled`, and no lower tier has both. Append them after
`test_a_preparation_never_possible_ends_the_run_escalated_with_its_report`, and reuse the file's helpers: `drive`,
`of_m`, `lifting`, `unchained_a3_while_a1_is_implemented`, `never_integrated`, `notices`, `run_rows`, `run_id`,
`posted`, `ended`, `branch`, `Steering`, `playing`, `joined`, `launched`, `phases`, `HANG_GUARD`, `BLOCKED`,
`BOARD_WAIT_POLLS`, `compose_canceled`, `PREFIX`. When two tests share four or more equal statements, put the shared
setup in a helper with a contract docstring (the `no-duplicates` guard).

1. `test_a_pause_while_the_board_is_waited_for_ends_the_run_stopped`
   - Board `a_board(a_story("A", "a1", "a2"))`; `steer = Steering(w)`; `unchained_a3_while_a1_is_implemented(w)`.
   - `drive(w, of_m(w), steer.supervisors, integrations=never_integrated, replans=w.replans(lifting(seconds,
     {1: lambda: steer.stop.request("pause")})))`.
   - Assert: `run_rows(w) == ["started", "stopped"]`; `report["paused"] is True`; `seconds == [60.0]`; no `phase` or
     `escalated` key in the report; `[parked] = report["stopped"]` with `parked["subtask"] == w.ids["a2"]`;
     `("a3", "implement") not in phases(w)`.
2. `test_a_cancel_while_the_run_waits_on_a_card_another_run_holds_ends_it_canceled_with_its_report_and_comments`
   - Board `a_board(a_story("A", "a1", "a2"))`; `steer = Steering(w)`. Under `contextlib.ExitStack()` the test owns,
     the effect of `("a1", "implement")` calls `joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))` and then
     `stack.enter_context(w.app.ports.runs.records.hold(EARLIER_RUN, [f"card:{w.ids['a3']}"]))`. Another run now
     holds a live claim on the card that was added. The lane drifts and yields before `a2`. Every read of the
     replan is refused with a `ClaimedError` (the run's own claims are no conflict, design 6.3 line 630).
   - The pause is `lifting(seconds, {1: lambda: steer.stop.request("cancel")})`, with `integrations=never_integrated`.
   - Assert: `run_rows(w) == ["started", "canceled"]`; `report["canceled"] is True`; `seconds == [60.0]`; the one
     `board_change_refused` notice's text starts with `"ClaimedError: "`; `[parked] = report["stopped"]` with
     `parked["subtask"] == w.ids["a2"]`; `(w.ids["a2"], compose_canceled(run_id=run_id(w), card_id=w.ids["a2"],
     before_phase=parked["before_phase"], branch=branch(w, "a2"), relaunch=f"unlit run --milestone {w.ids['M']}
     --branch-prefix {PREFIX} --base-branch main").body) in posted(w)`, as
     `test_a_cancel_after_a_replan_comments_with_the_branch_of_the_added_card` builds it; `posted(w)[-1] ==
     (w.ids["M"], ended(w, report, 2))`; `"a3" not in launched(w)`.
   - If `hold` cannot be entered on the lane's thread and left on the test's thread (a store connection bound to its
     thread), stop and report it. Do not fake the claim.
3. `test_an_escalation_in_a_card_in_hand_wins_over_a_replan`
   - Board `two_stories()` (`A`: `a1`, `a2`; `B`: `b1`), `of_m(w, max_concurrent=2)`, plays `{"review": [BLOCKED,
     Passes()]}` (plays are counted per phase, so the first review launched is blocked and every later one passes).
   - Order, with two `threading.Event`s and a `waits: list[bool]`:
     - `("a1", "implement")`: `joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))`, then `changed.set()`. One
       lane changes the board.
     - `("b1", "review")`: `waits.append(changed.wait(HANG_GUARD))`. `b1`'s review is launched only after the
       change.
     - `("a1", "review")`: `waits.append(settled.wait(HANG_GUARD))`, where `settled` is set by a wrapper of
       `PlanWatchService.settle` installed with `monkeypatch` (it calls the real `settle`, then sets the event). So
       `b1`'s review is the first review and takes `BLOCKED`, and `B`'s lane escalates.
   - `drive(w, pre, integrations=never_integrated, replans=w.replans())`. The default pause fails the test if a
     replan waits.
   - Assert: `waits == [True, True]`; `run_rows(w) == ["started", "escalated"]`; `report["escalated"] is True`;
     `notices(w, "board_replan") == []`; `"a3" not in launched(w)`.
4. `test_a_cancel_asked_as_the_wait_gives_up_ends_the_run_canceled`
   - Board `a_board(a_story("A", "a1", "a2"))`; `unchained_a3_while_a1_is_implemented(w)`. No `Steering`, and the
     test never touches the stop.
   - The pause is `lifting(seconds, {BOARD_WAIT_POLLS - 1: lambda: w.app.ports.runs.records.request_control(run_id(w),
     "cancel", REPO)})`: the last scripted pause records the request in the store through the real controller.
     `integrations=never_integrated`.
   - Assert: `run_rows(w) == ["started", "canceled"]`; `report["canceled"] is True`; `"phase" not in report` and
     `"escalated" not in report`; `seconds == [60.0] * (BOARD_WAIT_POLLS - 1)`; `posted(w)[-1][0] == w.ids["M"]`.

No new test is needed for "an escalated lane is checked before a replan is asked" in a single lane, or for "the
order of the ends" beyond these four. `test_a_round_that_escalates_or_is_stopped_is_not_planned_again` and
`test_a_board_never_fixed_ends_the_run_escalated_without_integrate_and_reports_what_was_built` already hold those
points, and this card does not edit them.

## Commands for a step

- `uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k "<name>"`
- `uv run ruff check`
- `uv run xarch check --strict`

The verify step runs the full gate (`uv run pytest -q -n 4`).

## Out of scope

- The story rows and the total at a run's end: cards 4.16 and 4.16b.
- The `PlanRefused` end itself, its payload and its comment: card 4.14 (done).
- Any change to `replan_service.py`, `plan_watch_service.py`, `live_control.py`, the lane or the supervisor.
- Any new field, notice code, event kind, run status, command or option.

## Stop conditions

- An end needs the control window opened a second time.
- A test of this card fails and the fix would need a file other than the two of the card.
- `git diff -M --numstat` shows more than 400 changed lines, specs and plans not counted. If it would split, split
  between tests 1-2 (a stop during the wait) and tests 3-4 (an escalation, and the request at the wait's end).
