# 4.5 runs: a board that cannot be planned is waited for, then given up

Card `d532f322`, plan key `live-board-3/replan-wait`, after 4.4. About 250 counted lines, code and tests together.

Parent design: `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on the branch `docs/live-board-3-spec`
(read it with `git show docs/live-board-3-spec:docs/superpowers/specs/2026-12-28-live-board-3-design.md`). Line
numbers below are of that file.

Where this card differs from the plan or the design, the card is right (card text, "This card stands alone").

## Goal

A misshapen board holds the replan of a running milestone for at most 30 reads with one refusal, and for at most 240
refused reads in all, one pause of `BLOCKER_POLL_SECONDS` (60 s) apart. A stop requested on the run's `StopSignal`
(a pause or a cancel) ends the wait with no plan.

Why wait at all: adding a card and chaining it are two commands, so in every ordinary edit the board is misshapen
for a moment (design D4, lines 360-378: "end the run at once (adding a card and chaining it are two commands)" is
rejected).

## Inherited constraints

| Constraint | Source |
|---|---|
| `BLOCKER_POLL_SECONDS` between reads; `BOARD_WAIT_POLLS = 30` reads with the same refusal; the count starts again when the refusal changes; `BOARD_WAIT_LIMIT = 240` refused reads in one wait whatever the texts | design D4, lines 362-365; `R-WAIT`, line 223 |
| The text of a refusal is `<error type name>: <message>` | design D4, line 366 |
| A pause or a cancel wins over a replan | `R-CONTROL`, line 224 |
| `stop.stop_requested()` before a read answers `None` | design 6.2, line 577 (step 1) |
| The wait is seen by a pause or cancel "after the pause in flight, at most 60 s later" | design 6.3, line 706 |
| `PlanRefused(detail)` is a new frozen value in `domain/preflight.py` | design 6.2, lines 569-571 |
| `ReplanService` is handed `pause` (the design also lists `clock`; this card does not add it) | design 6.2, line 563; card |
| Only these six errors are refused reads: `CensusOrderError`, `DependencyCycleError`, `CardShapeError`, `StoryBlockedError`, `ClaimedError`, `NotResumableError`. The design's further ones (`BoardError`, `WorkflowStepError`, `RecordsRefusedError`, `BoardLockError`) and the `ClaimedError` text without pid, host and heartbeat age belong to 4.6 | card (it is right over design D4, lines 366-371) |

## Behaviour

### `PlanRefused`

`PlanRefused(detail: str)` is a frozen dataclass in `unlit/modules/runs/domain/preflight.py`, in the shape of the
other values there (`MilestonePreflight`, `BoardReread`): a contract docstring, equal by value, assigning a field
raises `FrozenInstanceError`. Contract: the board could not be planned, and `detail` is why: the text
`<error type name>: <message>` of the last refused read.

### `ReplanService`

- Constructor: `ReplanService(preflight, board, records, pause: Pause, watches)`. `Pause` and `BLOCKER_POLL_SECONDS`
  (60.0) are imported from `unlit/modules/runs/application/services/board_milestone_service.py` (that file is not
  edited). Construction still reads and writes nothing.
- Module constants of `replan_service.py`, each with a docstring after the assignment (the module's style for
  `WatchFactory` and `Waited`):
  - `BOARD_WAIT_POLLS = 30`: the refused reads with one text after which a replan gives up;
  - `BOARD_WAIT_LIMIT = 240`: the refused reads of one replan, whatever their texts, after which it gives up.
- `async replan(pre, watch, stop: StopSignal, *, accepted, waited, commands, allow_no_verification) ->
  MilestonePreflight | PlanRefused | None`. `StopSignal` is `unlit.kernel.stop.StopSignal`; `stop` is positional,
  after `watch`.

`replan` is a loop of reads:

1. `stop.stop_requested()` is asked before every read, the first included. When it answers `True` the answer is
   `None`: nothing more is read, written, or paused.
2. One read is exactly what `replan` does today (4.3, 4.4): when `watch.asked` is false, `watch.pick(None)` on a
   worker thread, and `True` answers `pre`; otherwise the resume preflight on a worker thread, then the one
   `board_replan` notice through `waited`, then `watch.replanned(...)`, then the new `MilestonePreflight`. A read that
   succeeds ends the loop with that answer.
3. A refused read is a read whose pick or preflight raises `CensusOrderError`, `DependencyCycleError`,
   `CardShapeError`, `StoryBlockedError`, `ClaimedError` or `NotResumableError` (all of
   `unlit/modules/runs/domain/errors.py`). Its text is `f"{type(error).__name__}: {error}"`. A refused read writes no
   notice and does not call `watch.replanned`; the watch stays asked, so the next read goes straight to the preflight.
4. Two counts, local variables of the call (a second call starts from zero; the service keeps no state): the refused
   reads of the call, and the refused reads in a row with the current text. The second starts again at one when the
   text differs from the text of the refused read before it (a changed refusal means a person is at work on the
   board).
5. When the same-text count reaches `BOARD_WAIT_POLLS` (30) or the call's count reaches `BOARD_WAIT_LIMIT` (240), the
   answer is `PlanRefused(<the text of that last refused read>)`, with no pause after it. Before that,
   `await pause(BLOCKER_POLL_SECONDS)`, then back to 1.
6. Any other exception, of the pick, the preflight, the notice, `watch.replanned` or the pause, propagates unchanged
   and ends the call. `asyncio.CancelledError` is never caught.

Consequences a caller can rely on:

- A board never fixed: 30 reads, 29 pauses, `PlanRefused` of the refusal's text.
- Two refusals in turn: the same-text count never passes 1, so 240 reads, 239 pauses, `PlanRefused` of the 240th text.
- A board fixed during the k-th pause: k + 1 reads, k pauses, then the answer of a sound read (`pre` or a new plan).
- A stop requested during a pause: no read after that pause; the answer is `None`.
- The `seconds` handed to every pause are `60.0`.

The `replan` docstring is rewritten to this contract (return type, `stop`, the wait, `PlanRefused`, `None`, the
pause), keeping every sentence of the read that still holds (worker threads, the one notice through `waited`,
cancellation during the notice). The class docstring stays true: the only write is still the one `board_replan`
notice.

### `Wired.replans`

`tests/modules/runs/application/wired.py`: `Wired.replans(self, pause: Pause | None = None) -> ReplanService` hands
`pause` to `ReplanService` after `ports.records`. With none given, it hands a coroutine function that, when awaited,
**raises** `AssertionError` whose message names the `text` of the last event of the store, of any run and any kind,
whose payload has `code` `board_change_refused`, or says that there is no `board_change_refused` notice yet (4.6
writes them; today there is never one). A run that waits for its board in a test that did not script the wait is a
defect: it must fail the test, not hang the suite. `endless` is not used. The docstring of `replans` says this.

`Pause` is already imported in `wired.py` (from `board_run_service`); reading the events follows `events(w)` in the
same file (the `events` table, oldest first by `seq`; no rows while there is no table).

## The two existing tests that this contract replaces

Two tests of `tests/modules/runs/application/services/test_replan_service.py` assert the old contract, that a refused
preflight propagates out of `replan`:

- `test_a_refused_replan_propagates_and_the_watch_still_asks` (`pytest.raises(CardShapeError)`);
- `test_a_refused_replan_writes_no_notice` (`pytest.raises(CardShapeError)`).

Under this card a refusal is waited for, so both would fail (with the default pause, by `AssertionError`). The card
changes exactly this contract, so these two tests are rewritten to the new one, keeping every fact they pinned and
making them stricter, not looser:

- `test_a_refused_replan_answers_refused_and_the_watch_still_asks`: same board and change (`with_b3` on
  `an_open_card_before_a_finished_one`, `accepted=pre.milestone_card`), a scripted pause; the answer is
  `PlanRefused("CardShapeError: " + str(<the error of resume_of(w, pre, accepted=pre.milestone_card)>))`, its
  message starts with `"CardShapeError: stack: "`, and `watch.asked` is still `True`.
- `test_a_refused_replan_writes_no_notice`: the same refused replan with a scripted pause; `replan_notices(w) == []`.

Every other existing test changes only by handing `stop` (a fresh `StopSignal()`) to `replan` and, for the two
direct constructions of `ReplanService`, a `pause`; their assertions are not edited. The helpers `replan_of` and
`replanned` gain an optional `pause` (and `stop`) passed through. If any other existing test fails, stop and report.

## Tests

All in `tests/modules/runs/application/services/test_replan_service.py` unless named otherwise. Tier: application
service tests, because the contract is `ReplanService.replan`'s and the card's rule is real code wired as
`bootstrap/` wires it (`Wired`), with the real board, store and git in the sandbox; only the pause (an edge: the
sleep) is scripted. Each runs inside `with w.engine().recorded(pre):` as the existing ones do. No test sleeps or
reads the clock; the scripted pause is an `async def` that appends its `seconds` to a list and may change the board
or request the stop, so no test needs real seconds.

| Test | Board and pause | Expected |
|---|---|---|
| `test_an_unsound_board_is_read_again_after_each_pause_until_it_is_sound` | `two_stories`; inside the held run, a card `a3` added under `A` with no blocker (refused); the 2nd pause chains it (`rechained(w, "a3", "a2")`) | seconds `[60.0, 60.0]`; the answer is a `MilestonePreflight` whose story `A` holds `a1`, `a2`, `a3` |
| `test_a_board_never_fixed_answers_refused_after_thirty_reads` | the refused board of the test above, never fixed | 29 pauses, each `60.0`; the answer `== PlanRefused(<"CardShapeError: " + message of the direct resume preflight>)` |
| `test_a_refusal_that_changed_is_counted_from_one_again` | the refused board; at one chosen pause (say the 10th) the refusal changes to another refused shape (for example a second unchained card, or a cycle with `blocked_into_a_cycle`), then never changes again | 10 + 29 = 39 pauses; the detail is the second text, which differs from the first |
| `test_refusals_that_keep_changing_end_at_the_limit` | two refused texts in turn, one per read | 239 pauses; the detail is the 240th read's text |
| `test_a_stop_requested_during_the_wait_ends_it_with_no_plan` | the refused board; the 1st pause calls `stop.request("pause")` | answer `None`; seconds `[60.0]`; exactly one preflight read was made (count the reads by wrapping the preflight, as `Held` does) |
| `test_an_unexpected_error_propagates` | the board's `tree` (or the preflight) raises `RuntimeError("boom")` | `pytest.raises(RuntimeError, match="boom")`; no pause made |
| `test_a_wait_the_test_did_not_script_fails_it` | the refused board, `w.replans()` with no pause | `pytest.raises(AssertionError)` whose message says there is no `board_change_refused` notice yet |
| `test_a_refused_replan_answers_refused_and_the_watch_still_asks` | rewritten, above | above |
| `test_a_refused_replan_writes_no_notice` | rewritten, above | above |

In `tests/modules/runs/domain/test_preflight.py` (domain tier, a pure value): `test_a_plan_refused_is_frozen_and_equal_by_value`,
in the shape of `test_a_board_preflight_is_frozen_and_equal_by_value`: assigning `detail` raises
`FrozenInstanceError`; two values with one detail are equal; `detail` reads back.

For the 239-pause test, 240 real preflights over the sandbox board are the honest way; if they make the test slow,
the planner may wrap the service's preflight (as existing tests already wrap it with `monkeypatch.setattr(preflights,
"preflight", ...)`) so that every other read raises a second refused error (for example a `DependencyCycleError`) and
the rest call through to the real, refused preflight. The test must not depend on time in either case.

Before the tests are written, the planner checks that a subtask added with no blocker beside a chained one is refused
by the resume preflight with `CardShapeError` (it is the `stack:` / chain check of `milestone_preflight_service.py`
and `assert_card_shape.py`); if it is not, use the refused change of `test_a_refused_replan_...` (`with_b3` on
`an_open_card_before_a_finished_one`) and fix it by a later pause instead.

## Error paths

- Refused read: counted, paused, read again; `PlanRefused` at a limit.
- Any other exception: propagates at once, no pause after it, no `PlanRefused`.
- An exception of the pause propagates (this is how the default `Wired` pause fails an unscripted test).
- `asyncio.CancelledError` during the pause or a read propagates; the notice write keeps today's `waited` behaviour.

## Out of scope

- Telling a person: the `board_change_refused` notice and the `compose_board_refused` comment, once per distinct
  text; `BoardError`, `WorkflowStepError`, `RecordsRefusedError`, `BoardLockError` as refused reads; the board, git or
  store that cannot be read; the `ClaimedError` text without pid, host and age (4.6).
- The text of a held card (4.7).
- The engine's use of `replan` and of `PlanRefused` (the run row `escalated`, the report), the reclaim and `prepare`
  steps, and the wiring in `bootstrap/` (later cards; today nothing in `unlit/` calls `ReplanService`).
- No new field, table, column, migration, event kind, run status, command, option or exit code. No edit of
  `board_milestone_service.py`, `models.py`, or the other files the card lists as not to be edited.

## Size

About 40 lines of code (`PlanRefused`, two constants, the loop, the docstring), about 20 in `wired.py`, about 150 in
tests (seven new tests, two rewritten, `stop`/`pause` handed in the helpers). Under 300. If `git diff -M --numstat`
passes 300, stop and say so; the split is `PlanRefused` and the loop with the domain test and the two rewritten tests
first, the five count and stop tests second.

## Checks of a step

- `uv run pytest -q tests/modules/runs/domain/test_preflight.py tests/modules/runs/application/services/test_replan_service.py`
- `uv run ruff check`
- `uv run xarch check --strict`

The verify step runs the gate (`uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`).
