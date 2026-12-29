# 4.4 runs: a replan shows in the event stream

Card `0c538825`, plan key `live-board-3/replan-notice`. Kind: behavior. Budget: about 170 changed lines, code and
tests together; the hard limit is 300 (`git diff -M --numstat`).

## Goal

`unlit watch` shows one `warning` for each replan the run makes. The warning names the cards that joined the plan and
the cards that left it. A cancellation of the task that makes the replan never cuts that write.

## Inherited constraints

- Design section 7, line 743: notices are `warning` events with `code` and `text`; no new event kind. Line 747: code
  `board_replan`, extra keys `added` and `removed`, written when the run planned again, **no comment**.
- Design section 6.2, lines 563-565: `ReplanService` holds no state of any run; one instance serves every run;
  `watches` is handed in (a service never builds another service).
- Design section 6.2, lines 572-576: `waited` runs a call on a worker thread with the context copied and awaits it to
  its end even when the awaiting task is cancelled; **every write** of the replan goes through it; the reads use
  `asyncio.to_thread`.
- Design section 6.2, lines 584-585: step 6 writes the notice `board_replan` (with `plan_changes`) through `waited`,
  then calls `watch.replanned(...)`, then answers.
- Design requirements `R-ADD` (line 209), `R-CONTROL` (line 224), `R-REPORT` (line 226).
- Plan card 4.4 (`## Card 4.4`) and the plan's `## Rules for every card` (line 45 on). Where they differ from the card,
  the card text wins. This card's numbers: the claim swap is 4.8, the comment 4.6, the preparation 4.13, the engine's
  `_to_completion` hand-over is 4.9.
- `CLAUDE.md`: no `#` comments in `unlit/` or `tests/`; docstrings state the contract only; tests write temporary
  files only through `tempfile` or `tmp_path`; never loosen a guard, gate, profile or existing test.

## Observable behavior

### B1. The constructor

`ReplanService(preflight, board, records, watches)`, where `records: RunRecords`
(`unlit/modules/runs/application/ports/run_records.py`). Construction reads and writes nothing.

### B2. The named type `Waited`

`replan_service.py` defines, at module level and with a docstring, the type

```python
Waited = Callable[[Callable[[], Any]], Awaitable[Any]]
```

Contract, as the docstring states it: it is given a call with no arguments; it runs the call on a worker thread with
the caller's context copied; it awaits the call to its end even when the awaiting task is cancelled; after the call
ends, the cancellation propagates. Its result is the call's result; an exception of the call propagates.

### B3. `replan` signature

`async replan(pre, watch, *, accepted, waited, commands, allow_no_verification)`. `waited: Waited` is required and has
no default.

### B4. The notice

- When the answer is `pre` itself (the pick answered `True`), nothing is recorded and `waited` is not called.
- Otherwise, after the resume preflight returns, and **before** `watch.replanned` is called, exactly one notice is
  written, through `waited`, by `records.record_notice("warning", payload)` with no story id and no card id. The
  payload is exactly:

  ```python
  {"code": "board_replan", "text": <one plain sentence>, "added": [...], "removed": [...]}
  ```

  `added` and `removed` are the two lists of `plan_changes(pre.plan, new.plan, watch.taken)`
  (`unlit/modules/runs/application/logic/pending_work.py:42`), read before `watch.replanned` changes `taken`'s meaning.
  Both lists are sorted ascending and may be empty.
- `text` is one plain English sentence, ending in a full stop, saying that the board changed and the run planned
  again, and naming how many cards joined and how many left, for example
  `The board changed while the run was driven, so it planned again: 1 card joined, 1 card left.` The exact wording is
  the implementer's; the tests assert only that it is a non-empty string.
- No comment is queued for a replan.
- The notice is recorded in the run that the calling context holds (`w.engine().recorded(pre)` in the tests), and in no
  other run. A write goes into the hold of the calling context; that is why `waited` copies the context.
- When the preflight raises (for example `CardShapeError`), no notice is written and `watch.replanned` is not called
  (the existing behavior, unchanged).
- When `record_notice` raises (`LeaseLostError`, `ValueError`), the exception propagates from `replan` and
  `watch.replanned` is not called. A store refusal is already swallowed by `record_notice` (its contract): the replan
  then goes on to `watch.replanned` and its answer.

### B5. Cancellation

When the task that awaits `replan` is cancelled while the notice is being written, the task stays not done until the
write has ended; the notice is then in the store, `watch.replanned` is not called, and the task ends with
`asyncio.CancelledError`.

### B6. Reads stay off the loop and unchanged

The pick and the preflight are reads: they stay on `asyncio.to_thread`, not on `waited`. Their existing behavior and
tests do not change.

### B7. Docstrings

The class docstring no longer says nothing is written to the store: it says the only write is the one notice of
B4, made through the `waited` given. The `replan` docstring states B3 to B5: the notice, its payload, its order before
`watch.replanned`, that no comment is written, that nothing is written when the answer is `pre`, and the cancellation
contract.

### B8. The rig: `tests/modules/runs/application/wired.py`

- `Wired.replans()` builds `ReplanService(self.milestone_preflights(), ports.board, ports.records, PlanWatchService)`,
  `ports = self.app.ports.runs`; its docstring names the program's records.
- A public module-level coroutine function `to_completion(work)` with the contract of `Waited`, with a docstring that
  states it. It is written in `wired.py` itself: `_to_completion` of
  `unlit/modules/runs/application/services/milestone_engine_service.py:353` is private to that file; do not import
  it and do not make it public. Behavior to copy: `run_in_executor(None, copy_context().run, work)`; await it under
  `asyncio.shield`; on `CancelledError`, wait on the future until it is done (ignoring further cancellations), retrieve
  its exception so none is left unobserved, then re-raise the cancellation. It takes no `stop` argument.

## Tests

All tests sit in `tests/modules/runs/application/services/test_replan_service.py`: the tier mirrors the service
(`unlit/modules/runs/application/services/replan_service.py`), runs real code wired as `bootstrap/` wires it through
`Wired`, with real `git` in the sandbox repository and only edges faked. They need the real store (to see the event
and its run id), the real board (to make the changes) and the real preflight (to make `new.plan`), so no lower tier
fits and no higher tier is needed. No test sleeps or asserts on the wall clock; the cancellation test holds the write
with `Held` (`tests/modules/runs/application/services/milestone_program.py:87`).

Helpers available: `written(w, *kinds)` (payloads of events of `kinds`, `milestone_program.py:219`), `events(w)`
(`(run_id, kind)` of every event, `wired.py:507`), `run_id(w)`, `branch(w, title)`, `finished(w, *titles)`,
`added`, `marked`, `moved`, `rechained`, and the `w = replace(w, ids={**w.ids, **added(...)})` pattern
(`test_plan_watch_service.py:404`) so that `branch(w, title)` and `finished` know a card added later.

### New tests

1. `test_a_replan_is_one_notice_that_names_only_cards_the_new_plan_will_build`
   Inside the held run, before the replan, one board change does all of:
   - a subtask added open under a story (it is in `added`);
   - a subtask added already `done`, with its branch cut by `finished` (it is not in `added`; without its branch the
     plan refuses it);
   - a subtask of the plan, never taken, marked `canceled` (it is in `removed`);
   - a subtask of the plan moved to another story, its `blocked_by` rechained so the story stays one chain (it is in
     neither list).
   Asserts: the store holds exactly one new `warning` event, and its run id is `run_id(w)` (stop condition below);
   its payload has exactly the keys `code`, `text`, `added`, `removed`; `code == "board_replan"`; `text` is a non-empty
   string; `added == [<id of the open card>]`; `removed == [<id of the canceled card>]`. No `comment` event (or queued
   comment) was written by the replan. A board that cannot hold all four changes at once (the preflight refuses it)
   may be split into two boards in one test, each with its own replan, asserting the same notice shape; say so in the
   report.

2. `test_a_change_that_moves_no_card_still_gives_one_notice_with_two_empty_lists`
   Two cards of the plan swapped in order (their `blocked_by` rechained), so the plan changes and no card joins or
   leaves. Asserts: the answer is not `pre`; exactly one new `warning` event of `run_id(w)` with
   `code == "board_replan"`, `added == []`, `removed == []`.

3. `test_a_cancellation_during_the_notice_is_held_until_the_notice_is_written`
   `w.app.ports.runs.records.record_notice` monkeypatched to `hold.before(<the real one>)`, `hold = Held(...)` that
   holds the call whose payload has `code == "board_replan"`. Inside `w.engine().recorded(pre)` after `with_a3`, an
   `asyncio.run` of a coroutine that: starts `service.replan(..., waited=to_completion, ...)` as a task; awaits
   `hold.entered` on `asyncio.to_thread(hold.entered.wait, HANG_GUARD)`; cancels the task; yields to the loop
   (`await asyncio.sleep(0)` a few times: a yield, not a wait on time) and reads `task.done()`; sets `hold.go`;
   awaits the task and catches `asyncio.CancelledError`. Asserts: entered is `True`; `task.done()` was `False` while
   held; the task ended cancelled; `hold.released == [True]`; the `board_replan` notice is in the store under
   `run_id(w)`; `watch.asked` is still `True` (`watch.replanned` was not called).

### Existing tests: unavoidable edits

- Every `service.replan(...)` call gets `waited=to_completion` (`replan_of`, `test_a_replan_reads_the_board_off_the_loop`,
  `test_a_replan_makes_the_preflight_off_the_loop`). Every hand-built `ReplanService(...)` gets
  `w.app.ports.runs.records` third (`test_a_resumed_run_whose_mark_was_repaired_has_nothing_to_plan`,
  `test_a_replan_makes_the_preflight_off_the_loop`). These are call-site edits, not assertion edits.
- **Conflict with the rule "edit no existing assertion":**
  `test_a_card_added_gives_a_plan_that_holds_it_and_keeps_the_runs_own_record` ends with
  `assert result.after == result.before`. B4 makes that replan write one event, so the assertion cannot stay as it is.
  The card's behavior is required by the card and by design section 7; the edit is made, and made **stricter, never
  looser**: the expected value becomes the events before plus exactly `(run_id(w), "warning")`, the statuses equal:
  `assert result.after == ([*result.before[0], (run_id(w), "warning")], result.before[1])`. The report names this edit.
  `test_a_settled_board_answers_the_very_preflight_and_records_nothing` and
  `test_a_resumed_run_whose_mark_was_repaired_has_nothing_to_plan` answer `pre` and stay unchanged and green; they now
  also pin "nothing recorded when the answer is `pre`". Any other existing test that fails is a stop: report it.

## Error paths

| Condition | Behavior |
|---|---|
| pick answers `True` | answer `pre`; no notice; `waited` not called |
| preflight raises | exception propagates; no notice; `watch.replanned` not called |
| `record_notice` raises `LeaseLostError`/`ValueError` | propagates through `waited`; `watch.replanned` not called |
| store refuses the notice (busy, no run held) | swallowed by `record_notice`; replan goes on and answers |
| task cancelled during the notice | the write ends; then `CancelledError`; `watch.replanned` not called |

## Out of scope

- The engine handing its own `_to_completion` as `waited`, and any engine call of `replan` (card 4.9).
- The comment of a refused board and `board_change_refused` (card 4.6, and 4.5 for the wait).
- The claim swap `records.reclaim` (card 4.8) and the preparation `prepare` (card 4.13).
- `stop`, `poster`, `pause`, `clock` and `prepare` parameters of design 6.2 line 569: not added by this card.
- `board_fault_known` notices (engine, later card).
- Any change to `RunRecords`, `plan_changes`, `PlanWatchService`, the runstore, event kinds, stored shapes, commands,
  options or exit codes. Nothing in `tests/fakes/`, `architecture/`, `tests/architecture/`, `ruff.toml`,
  `tests/recordings/`, `pyproject.toml` or `uv.lock`.

## Stop conditions

- The notice reaches another run's events (an event of `board_replan` whose run id is not `run_id(w)`): stop and say so.
- The change passes 300 changed lines: stop; the split would be the rig (`wired.py`, `to_completion` and `replans`)
  plus the signature edits first, then the notice and its three tests.
- An existing test other than the one named above fails: stop and report it.
- Anything that seems to need a new field, event kind, table or command: stop.

## Files

- Modify: `unlit/modules/runs/application/services/replan_service.py` (constructor, `Waited`, `replan`, docstrings;
  imports `Any`, `Awaitable`, `functools.partial`, `RunRecords`, `plan_changes`).
- Modify: `tests/modules/runs/application/wired.py` (`replans`, `to_completion`; import `copy_context`).
- Modify: `tests/modules/runs/application/services/test_replan_service.py` (call sites, the one assertion, three new
  tests).

No new file, so no `xarch where` is needed. Guards to mind: `dead-code.untested` (`Waited` and `to_completion` are
reached by the tests), `no-duplicates` (do not copy four equal statements between the three new tests: use a helper),
`private-imports` (never import `_to_completion`).

## Checks a step may run

- `uv run pytest -q tests/modules/runs/application/services/test_replan_service.py`
- `uv run ruff check`
- `uv run xarch check --strict`

The verify step runs the gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
