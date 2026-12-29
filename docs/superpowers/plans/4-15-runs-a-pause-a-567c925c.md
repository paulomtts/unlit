# 4.15 runs: a pause, a cancel or an escalation wins over a replan — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Pin, with four engine-tier tests and one docstring sentence, that a cancel, an escalated lane or a pause decides how a run ends before a refused board does.

**Architecture:** The behavior is already in `MilestoneEngineService` (`_supervised` returns before `replans.replan` on a stop or an escalation; `run` looks at the ends in the order cancel, escalated lane, pause, refused board, Integrate) and in `LiveControl.controlled` (one final sweep of pending control requests after the work returns). This card adds tests over the real engine, replan, watch, store and control window (`wired`), faking only the agent, the clock and the replan's pause, plus one contract sentence in the docstring of `run`.

**Tech Stack:** Python 3, pytest, asyncio, threading, SQLite run store; `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/4-15-runs-a-pause-a-567c925c.md` (reproduced in full below; executors read both).

---

## The spec (verbatim)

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

---

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay (the `xarch` guard `no-comments`).
- Docstrings state the contract only: no history, no card numbers, no comparison with `am`.
- Tests run real code over `wired`; only edges are faked (agent, clock, the replan's pause). Nothing is added to `tests/fakes/`.
- No test sleeps or asserts on the wall clock; every cross-thread wait is bounded by `HANG_GUARD` and its result is asserted `True`.
- No existing test or assertion is edited. Nothing stored changes shape. No new field, notice code, event kind, run status, command or option.
- Only two files change: `tests/modules/runs/application/services/test_milestone_engine_service.py` and `unlit/modules/runs/application/services/milestone_engine_service.py`.
- `git diff -M --numstat` stays under 400 changed lines (specs and plans not counted); this plan adds about 130.
- Temporary files only through `tempfile` or `tmp_path`; never `/tmp` or `/dev/shm` by name.
- Lines are at most 120 characters (`ruff`).
- When two tests share four or more equal statements, the shared setup goes in a helper with a contract docstring (the `no-duplicates` guard).
- STEP LIMIT: never run the whole suite or whole folders in a step; run the one test with `-k`. The verify step runs the full gate (`uv run pytest -q -n 4`).

## What "RED" means on this card

The engine already behaves as the spec says (cards 4.9b and 4.14). Each new test is therefore expected to **pass the
first time it runs**. That is the expected outcome of the "run it" step, not a sign that the test is weak: each test
is built so that it fails if the order of the ends is changed (check it by reading the assertion against the order in
`run`). If a test fails against the current engine, that is a real defect: fix it in
`unlit/modules/runs/application/services/milestone_engine_service.py` only, keeping the order cancel → escalated
lane → pause → refused board → story-run `done` / Integrate. If the fix would need any other file, or the control
window opened a second time, **stop and report** (the spec's stop conditions).

## Deviations from the spec, and why

1. **Test 2, the run-end comment.** The spec asserts `posted(w)[-1] == (w.ids["M"], ended(w, report, 2))`. `ended`
   with no token does `[token] = tokens(w)`, and `tokens` lists every `lease_acquired` event of every run; the hold
   the test takes for `EARLIER_RUN` adds a second one, so the unpacking would raise. The plan passes the run's own
   token: `ended(w, report, 2, tokens(w)[0])` (the run's lease is taken by `recorded`, before any lane, so it is the
   first). Same assertion, made computable.
2. **Test 3, one more ordering event.** The spec orders `a1`'s implement before `b1`'s review, and `b1`'s review
   before `a1`'s review. It leaves open whether `B`'s lane *picks* `b1` before or after `a1`'s implement adds `a3`. A
   pick made after the board changed sees drift, so `B` would yield instead of escalating and the test would be
   flaky. The plan adds a third event, `started`, set when `b1` is explored (which is after `b1`'s pick), and `a1`'s
   implement waits for it before it changes the board. `waits` is then `[True, True, True]`. This only strengthens
   the order the spec asks for.
3. **Test 1, `failed_phase`.** The spec's Behavior 1 says the report has no `phase`, `escalated` or `failed_phase`
   key; its test list names only `phase` and `escalated`. The plan asserts all three.

## Review Focus

1. **A stop asked during the wait must not leave Integrate running.** A pause or a cancel during the pause between
   two refused reads ends the run on the stop with no integration built — Task 1, tests 1 and 2 (`never_integrated`
   fails the test if Integrate is built).
2. **A cancel during the wait must still comment on the parked card with its branch,** so a person can find the work
   — Task 1, test 2 (`compose_canceled` with `branch(w, "a2")` in `posted(w)`).
3. **A refusal caused by another live run's claim (`ClaimedError`) behaves as any refused read** and yields to a
   cancel — Task 1, test 2 (the notice text starts with `"ClaimedError: "`).
4. **An escalated lane in one story must win even when another story changed the board in the same round:** no replan,
   no `board_replan` notice, the added card never launched — Task 2, test 3.
5. **A cancel typed in another terminal as the wait gives up** (recorded in the store, never touching the stop) must
   end the run `canceled`, not `escalated`, whichever side of the last read it lands — Task 2, test 4.

---

## File Structure

- Modify: `unlit/modules/runs/application/services/milestone_engine_service.py:244-246` — one contract sentence in
  the docstring of `MilestoneEngineService.run`. No logic change.
- Modify: `tests/modules/runs/application/services/test_milestone_engine_service.py` — one import (`Passes`) and four
  tests appended at the end of the file, after
  `test_a_preparation_never_possible_ends_the_run_escalated_with_its_report` (the file's last test, ending at line
  2215).

Helpers the tests reuse, all already in scope of the test file (do not redefine them):

| Name | Where | What it gives |
|---|---|---|
| `drive(w, pre, supervisors=None, integrations=None, workflow_digests=None, replans=None, **given) -> dict` | test file, line 150 | runs one engine over `pre` and answers the report |
| `of_m(w, **overrides) -> MilestonePreflight` | test file, line 143 | the preflight of a fresh run of `M` |
| `lifting(seconds: list[float], lifts: Mapping[int, Call] \| None = None) -> Pause` | test file, line 2031 | a pause that records each `seconds` and calls `lifts[n]` at pause number `n`, from 1 |
| `unchained_a3_while_a1_is_implemented(w) -> None` | test file, line 2152 | while `a1` is implemented, `a3` joins `A` with no blocker: every read is refused with `CardShapeError` |
| `never_integrated(run) -> IntegrationService` | test file, line 2158 | an integration factory that fails the test |
| `notices(w, code) -> list[dict]` | test file, line 2085 | the payload of each `warning` notice with `code` |
| `a_board`, `a_story`, `two_stories`, `Steering`, `playing`, `joined`, `launched`, `phases`, `posted`, `ended`, `branch`, `run_id`, `run_rows`, `tokens`, `HANG_GUARD`, `BLOCKED`, `EARLIER_RUN`, `PREFIX` | `tests/modules/runs/application/services/milestone_program.py` (imported) | board, agent and store helpers |
| `CardSeed`, `REPO`, `BOARD_WAIT_POLLS`, `compose_canceled`, `PlanWatchService`, `contextlib`, `threading`, `pytest` | already imported at the top of the test file | |

Facts the tests rely on (verified on HEAD `e52222a2`):

- `Steering(w).stop` is the `StopSignal` of the run whose supervisor started last; `steer.supervisors` is the
  supervisor factory to pass to `drive`.
- `w.replans()` with no pause pauses with `unscripted(w)`, which fails the test if the replan waits.
- `CallingAgent` makes the call for `(card, phase)` *before* it plays that launch; plays are counted per phase at
  play time, so the first review that is *played* takes `BLOCKED`.
- `BLOCKED` (`Answers({"unresolved_blockers": ["b1"]})`) makes the review gate fail and the lane escalate at once.
- A lane that raises `LaneEscalated` calls `watch.settle()` on its own thread (`supervise_service.py:105-112`);
  `ReplanService` builds its watch from the class `PlanWatchService`, so a `monkeypatch` of the class attribute
  `settle` reaches it.
- A lane of a story with pending subtasks takes a slot and runs on a worker thread, so with `max_concurrent=2` the
  lanes of `A` and `B` run at the same time.
- `records.hold(run_id, claims)` is a context manager over the run store's `hold_run`; a claim key of a card is
  `f"card:{card_id}"` (`unlit/modules/runs/application/logic/claim_keys.py:11`). The milestone preflight raises
  `ClaimedError` when another live run holds a claim on a planned card (`milestone_preflight_service.py:171`).
- `records.request_control(run_id, command, repo_dir)` records a control request in the store, as `unlit cancel`
  does.
- `controlled_payload` has `paused` or `canceled`, `run_id`, `stopped`, `completed`, `pending`, `warnings` (and
  `resume` on a pause), and never `escalated` or `failed_phase`.

---

### Task 1: A stop asked while the board is waited for ends the run on that stop

**Files:**
- Modify: `unlit/modules/runs/application/services/milestone_engine_service.py:244-246` (docstring of `run`)
- Test: `tests/modules/runs/application/services/test_milestone_engine_service.py` (append two tests)

**Interfaces:**
- Consumes: the helpers in the table above; `MilestoneEngineService.run` unchanged.
- Produces: nothing later tasks call. Task 2 appends after this task's two tests.

- [ ] **Step 1: Write the test of a pause during the wait**

Append to the end of `tests/modules/runs/application/services/test_milestone_engine_service.py` (two blank lines
before it):

```python
def test_a_pause_while_the_board_is_waited_for_ends_the_run_stopped():
    w = a_board(a_story("A", "a1", "a2"))
    steer = Steering(w)
    unchained_a3_while_a1_is_implemented(w)
    seconds: list[float] = []

    report = drive(
        w, of_m(w), steer.supervisors, integrations=never_integrated,
        replans=w.replans(lifting(seconds, {1: lambda: steer.stop.request("pause")})),
    )

    [parked] = report["stopped"]
    assert (run_rows(w), report["paused"], seconds, parked["subtask"]) == (
        ["started", "stopped"], True, [60.0], w.ids["a2"],
    )
    assert ({"phase", "escalated", "failed_phase"} & report.keys(), ("a3", "implement") in phases(w)) == (
        set(), False,
    )
```

Why each assertion holds: `a1` adds an unchained `a3`, so `A`'s lane yields before `a2` (a `stopped` row for `a2`)
and the replan's first read is refused; its first pause asks a pause of the run's stop; the next read answers `None`
(the stop is requested), and `run` ends the run `stopped` with `controlled_payload`. A refused board instead would end
`escalated` with `phase`, and would have paused `BOARD_WAIT_POLLS - 1` times.

- [ ] **Step 2: Run it**

Run: `uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k "test_a_pause_while_the_board_is_waited_for_ends_the_run_stopped"`
Expected: `1 passed` (the behavior is in the engine; see "What RED means on this card"). On a failure, read the
assertion's diff: it is a defect of `milestone_engine_service.py`, to fix there only.

- [ ] **Step 3: Write the test of a cancel during the wait on a card another run holds**

Append after the test of Step 1 (two blank lines between):

```python
def test_a_cancel_while_the_run_waits_on_a_card_another_run_holds_ends_it_canceled_with_its_report_and_comments():
    w = a_board(a_story("A", "a1", "a2"))
    steer = Steering(w)
    seconds: list[float] = []
    with contextlib.ExitStack() as stack:

        def join_a3_held_elsewhere() -> None:
            joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))
            stack.enter_context(w.app.ports.runs.records.hold(EARLIER_RUN, [f"card:{w.ids['a3']}"]))

        playing(w, calls={("a1", "implement"): join_a3_held_elsewhere})
        report = drive(
            w, of_m(w), steer.supervisors, integrations=never_integrated,
            replans=w.replans(lifting(seconds, {1: lambda: steer.stop.request("cancel")})),
        )

    [notice] = notices(w, "board_change_refused")
    [parked] = report["stopped"]
    canceled = compose_canceled(
        run_id=run_id(w), card_id=w.ids["a2"], before_phase=parked["before_phase"], branch=branch(w, "a2"),
        relaunch=f"unlit run --milestone {w.ids['M']} --branch-prefix {PREFIX} --base-branch main",
    ).body
    assert (run_rows(w), report["canceled"], seconds, parked["subtask"]) == (
        ["started", "canceled"], True, [60.0], w.ids["a2"],
    )
    assert (notice["text"].startswith("ClaimedError: "), "a3" in launched(w)) == (True, False)
    assert (w.ids["a2"], canceled) in posted(w)
    assert posted(w)[-1] == (w.ids["M"], ended(w, report, 2, tokens(w)[0]))
```

Notes for the engineer:
- `tokens(w)[0]` is the run's own lease token (taken by `recorded` before any lane); `tokens(w)` also lists the token
  of the `EARLIER_RUN` hold, so `ended(w, report, 2)` without a token would fail its own `[token] = tokens(w)`.
- `2` is the subtasks of the plan in force (`a1`, `a2`): the replan never answered a new plan.
- The hold is entered on the lane's worker thread and left by the `ExitStack` on the test's thread. If that raises
  (for example a store connection bound to its thread), **stop and report it**. Do not fake the claim.
- If the notice text is not a `ClaimedError` (the read was refused for another reason, or not refused), stop and
  report: the fix would be outside this card's two files.

- [ ] **Step 4: Run it**

Run: `uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k "test_a_cancel_while_the_run_waits_on_a_card_another_run_holds"`
Expected: `1 passed`.

- [ ] **Step 5: Add the contract sentence to the docstring of `run`**

In `unlit/modules/runs/application/services/milestone_engine_service.py`, replace the line (line 245)

```
        and no Integrate. Otherwise a story run (its row names a story) ends `done` with no Integrate. A milestone run
```

with these four lines (each at most 120 characters, eight spaces of indent):

```
        and no Integrate. A replan that answers `None` because a stop was asked while it waited ends the run on that
        stop, and a pause or a cancel the control window applies after the work returned is on the stop when these
        ends are looked at, so it wins over a `PlanRefused`. Otherwise a story run (its row names a story) ends `done`
        with no Integrate. A milestone run
```

The next line (`        builds its integration once from \`pre.run_record\` and integrates every story of the plan, given`)
stays as it is. No code changes.

- [ ] **Step 6: Run the two tests, ruff and xarch**

Run: `uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k "test_a_pause_while_the_board_is_waited_for or test_a_cancel_while_the_run_waits_on_a_card"`
Expected: `2 passed`.

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no violation. If `no-duplicates` reports the two new tests (they share `a_board(a_story("A", "a1",
"a2"))`, `Steering(w)` and `seconds: list[float] = []`, three statements), move the shared setup into a helper with
a contract docstring, for example:

```python
def stopped_while_waited_for(w: Wired, command: Command, seconds: list[float]) -> dict[str, Any]:
    """The report of a run of `M` over `w`, with no Integrate, whose replan's first pause asks `command` of the run's
    own stop, each pause's seconds added to `seconds`."""
    steer = Steering(w)
    return drive(
        w, of_m(w), steer.supervisors, integrations=never_integrated,
        replans=w.replans(lifting(seconds, {1: lambda: steer.stop.request(command)})),
    )
```

and call it from both tests (`Command` is already imported from `unlit.kernel.stop`; `steer` is then created
inside the helper and the tests no longer build their own).

- [ ] **Step 7: Commit**

```bash
git add tests/modules/runs/application/services/test_milestone_engine_service.py unlit/modules/runs/application/services/milestone_engine_service.py
git commit -m "test(runs): a pause or a cancel asked while the board is waited for ends the run on that stop"
```

---

### Task 2: An escalated lane, and a cancel recorded as the wait gives up, win over the replan

**Files:**
- Test: `tests/modules/runs/application/services/test_milestone_engine_service.py` (one import, two tests appended)

**Interfaces:**
- Consumes: the helpers in the table above; `Passes` from `tests.fakes.scripted_agent`;
  `PlanWatchService.settle(self) -> None`; `records.request_control(run_id: str, command: Command, repo_dir: Path)`.
- Produces: nothing.

- [ ] **Step 1: Import `Passes`**

In `tests/modules/runs/application/services/test_milestone_engine_service.py`, line 20, replace

```python
from tests.fakes.scripted_agent import Answers, Garbles, Play
```

with

```python
from tests.fakes.scripted_agent import Answers, Garbles, Passes, Play
```

- [ ] **Step 2: Write the test of an escalation that wins over a replan**

Append at the end of the file, after Task 1's tests (two blank lines between):

```python
def test_an_escalation_in_a_card_in_hand_wins_over_a_replan(monkeypatch: pytest.MonkeyPatch):
    w = two_stories()
    started, changed, settled = threading.Event(), threading.Event(), threading.Event()
    waits: list[bool] = []
    real = PlanWatchService.settle

    def settling(watch: PlanWatchService) -> None:
        real(watch)
        settled.set()

    def change_the_board() -> None:
        waits.append(started.wait(HANG_GUARD))
        joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))
        changed.set()

    monkeypatch.setattr(PlanWatchService, "settle", settling)
    playing(w, {"review": [BLOCKED, Passes()]}, calls={
        ("b1", "explore"): started.set,
        ("a1", "implement"): change_the_board,
        ("b1", "review"): lambda: waits.append(changed.wait(HANG_GUARD)),
        ("a1", "review"): lambda: waits.append(settled.wait(HANG_GUARD)),
    })

    report = drive(w, of_m(w, max_concurrent=2), integrations=never_integrated, replans=w.replans())

    assert (waits, run_rows(w), report["escalated"]) == ([True, True, True], ["started", "escalated"], True)
    assert (notices(w, "board_replan"), "a3" in launched(w)) == ([], False)
```

Why the order is fixed: `b1` is explored only after `B`'s lane picked it, so `a1`'s implement changes the board only
after that pick (no drift seen by `B`). `b1`'s review is played only after the change, and `a1`'s review only after
`B`'s lane escalated and settled the watch; so `b1`'s review is the first review played and takes `BLOCKED`, and
`a1`'s takes `Passes()`. The round ends with an escalated outcome in a round whose board changed; `_supervised`
returns before `replans.replan`, which `w.replans()` would fail on if it paused (it would not even pause here: `a3`
is chained, so a replan would answer a new plan and write a `board_replan` notice and launch `a3`, both asserted
absent).

- [ ] **Step 3: Run it**

Run: `uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k "test_an_escalation_in_a_card_in_hand_wins_over_a_replan"`
Expected: `1 passed`. A `waits` holding `False` means an order did not happen within `HANG_GUARD` (30 s): read which
one (index 0 `started`, 1 `changed`, 2 `settled`) before changing anything.

- [ ] **Step 4: Write the test of a cancel recorded in the store as the wait gives up**

Append after the test of Step 2 (two blank lines between):

```python
def test_a_cancel_asked_as_the_wait_gives_up_ends_the_run_canceled():
    w = a_board(a_story("A", "a1", "a2"))
    unchained_a3_while_a1_is_implemented(w)
    seconds: list[float] = []

    def cancel_through_the_store() -> None:
        w.app.ports.runs.records.request_control(run_id(w), "cancel", REPO)

    report = drive(
        w, of_m(w), integrations=never_integrated,
        replans=w.replans(lifting(seconds, {BOARD_WAIT_POLLS - 1: cancel_through_the_store})),
    )

    assert (run_rows(w), report["canceled"], seconds) == (
        ["started", "canceled"], True, [60.0] * (BOARD_WAIT_POLLS - 1),
    )
    assert ({"phase", "escalated"} & report.keys(), posted(w)[-1][0]) == (set(), w.ids["M"])
```

Why it holds either way: the request is recorded during the last pause of the wait. If the control window's watcher
applies it to the stop before the last read, that read answers `None`; if not, the last read answers `PlanRefused`
and the window's final sweep (`apply_pending_off_loop` in `LiveControl.controlled`) applies the cancel after the work
returned. In both cases `stop.requested == "cancel"` when `run` looks at the ends, and a cancel is looked at first.
The test never touches the stop, and it passes no `Steering`.

- [ ] **Step 5: Run it**

Run: `uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k "test_a_cancel_asked_as_the_wait_gives_up_ends_the_run_canceled"`
Expected: `1 passed`.

- [ ] **Step 6: Run the card's four tests, ruff and xarch**

Run: `uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k "test_a_pause_while_the_board_is_waited_for or test_a_cancel_while_the_run_waits_on_a_card or test_an_escalation_in_a_card_in_hand_wins_over_a_replan or test_a_cancel_asked_as_the_wait_gives_up"`
Expected: `4 passed`.

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no violation.

Run: `git diff -M --numstat HEAD~1 -- unlit tests` (after the Task 1 commit, this shows Task 2's lines; with Task 1's
about 60, the card stays far under 400).

- [ ] **Step 7: Commit**

```bash
git add tests/modules/runs/application/services/test_milestone_engine_service.py
git commit -m "test(runs): an escalated lane and a cancel recorded as the wait gives up win over a replan"
```

---

## Self-review against the spec

- Behavior 1 (stop during the wait: `stopped`/`canceled`, `controlled_payload`, `a2` a `stopped` row, no Integrate,
  no `phase`/`escalated`/`failed_phase`, `compose_canceled` with the branch, one run-end comment on `M`): Task 1,
  tests 1 and 2.
- Behavior 2 (an escalated lane wins, no `replans.replan`, no `board_replan`, `a3` never launched, `escalated`, no
  Integrate): Task 2, test 3.
- Behavior 3 (a cancel recorded through `records.request_control` during the last pause ends `canceled`, no `phase`,
  no Integrate, the stop never touched): Task 2, test 4.
- Behavior 4 (the order of the ends): held by the four tests together with the existing
  `test_a_round_that_escalates_or_is_stopped_is_not_planned_again` and
  `test_a_board_never_fixed_ends_the_run_escalated_without_integrate_and_reports_what_was_built`, which this card does
  not edit.
- Error paths: test 3 uses `w.replans()` (the unscripted pause fails a replan that waits); every cross-thread wait is
  `Event.wait(HANG_GUARD)` with its result asserted `True`.
- Docstring of `run`: Task 1, Step 5, contract only.
- Out of scope respected: no change to `replan_service.py`, `plan_watch_service.py`, `live_control.py`, the lane or
  the supervisor; nothing added to `tests/fakes/`.
- Stop conditions carried into the steps: a hold that cannot cross threads (Task 1, Step 3), a fix outside the two
  files (the "What RED means" section), the 400-line limit (Task 2, Step 6).
- Names checked against the code: `drive`, `of_m`, `lifting`, `unchained_a3_while_a1_is_implemented`,
  `never_integrated`, `notices`, `Steering.stop`/`.supervisors`, `playing(w, plays, calls)`, `joined`, `launched`,
  `phases`, `posted`, `ended(w, report, total, token)`, `branch`, `run_id`, `run_rows`, `tokens`, `two_stories`,
  `compose_canceled(run_id=, card_id=, before_phase=, branch=, relaunch=)`, `records.hold(run_id, claims)`,
  `records.request_control(run_id, command, repo_dir)`, `PlanWatchService.settle`, `BOARD_WAIT_POLLS`,
  `HANG_GUARD`, `BLOCKED`, `EARLIER_RUN`, `PREFIX`, `REPO`, `Passes`.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 91f804b9 -->
