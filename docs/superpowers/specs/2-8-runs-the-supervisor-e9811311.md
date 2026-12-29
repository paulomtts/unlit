# 2.8 runs: the supervisor hands the watch on and settles it on an escalation

Card `e9811311`, plan card 3.8 (`docs/live-board-3-spec:docs/superpowers/plans/2026-12-28-live-board-3.md`,
`### Card 3.8`). Plan-Key `live-board-3/supervise-watch`. About 210 counted lines, code and tests together. Blocked by
card 2.7 (`dc1e4a1d`, a merged base is built only before the story's first card), which is merged into this branch.

**Goal:** every lane of a run asks the same watch, and the first escalation settles it.

## Inherited constraints

From the design `docs/superpowers/specs/2026-12-28-live-board-3-design.md` (branch `docs/live-board-3-spec`; read it
with `git show docs/live-board-3-spec:<path>`):

- `R-INHAND` (requirements table, line 213): "A card in hand is never stopped, paused or restarted because the board
  changed." A lane that yields stops only before its next card; the cards other lanes hold run to their end.
- `R-ESCALATED` (line 225): "Once a lane has escalated, no lane yields for drift; a lane stops only before a card now
  out of play or finished."
- D10 (lines 414-417): "When a lane escalates, the watch stops asking, also when it already asks. From then a pick
  answers yes, except before a card that is now out of play or finished."
- Section 6.2, `S/supervise_service.py` (lines 560-561): "`supervise(..., watch=None)`: hands the watch to every lane;
  a lane that raises `LaneEscalated` calls `watch.settle()` before the exception goes on. The wait for a slot is not
  touched."
- Section 6.2, `S/plan_watch_service.py` (lines 527-541): `settle()` makes every later `pick(subtask_id)` answer
  `False` only when that card is out of play, finished or gone from the tree, never sticky; `pick(None)` answers
  `True`.
- Section 6.2, `S/lane_service.py` (lines 548-554): a lane given a watch asks `pick` before each card and `pick(None)`
  before a merged base; a `False` raises `LaneStopped` with the `yielded` outcome, the stop not triggered. A base-only
  lane asks no watch.
- D6 (lines 386-389): `SuperviseService.supervise(..., watch=None)` behaves as today without a watch.
- Contract table (line 284): "A stopped lane keeps only its dependents from starting; every other lane goes on." —
  `SuperviseService`, `collect_outcomes`. Line 763: `SuperviseService.supervise` "takes `watch`".
- Plan, "Rules for every card" (lines 45-86 of the plan): gates green with this card alone; at most about 300 changed
  lines; no `#` comments; docstrings state the contract only and are updated for every method whose contract changes;
  tests run real code wired as `bootstrap/` wires it, only edges faked, nothing added to `tests/fakes/`; no existing
  assertion edited; no test sleeps or asserts on the wall clock; protected files untouched.

Where this card differs from the plan or the design, the card is right.

## Background (what is true today)

- `LaneService.run` (`unlit/modules/runs/application/services/lane_service.py:77-89`) already takes
  `watch: PlanWatchService | None = None` and asks it (cards 2.6 and 2.7). A base-only lane (`lane_service.py:156-162`,
  handed to `BaseOnlyLaneService`) asks no watch, but raises `LaneEscalated` from inside `LaneService.run` when its
  base fails.
- `PlanWatchService.settle()` (`unlit/modules/runs/application/services/plan_watch_service.py:52-58`) is thread-safe,
  idempotent, reads nothing and raises nothing.
- `SuperviseService.supervise` (`unlit/modules/runs/application/services/supervise_service.py:35-83`) builds each lane
  as `partial(self._lane.run, story, ..., stop=stop, finished=finished)` and hands it to `_slotted` (worker thread,
  under a slot) or `_on_the_loop`. It hands no watch today.
- The graph runner already treats any lane exception as keeping only that story's dependents from starting, and awaits
  every node before it returns (existing test
  `test_an_escalation_leaves_the_running_lane_to_finish_and_its_dependent_pending`).
- The only production caller, `milestone_engine_service.py:241`, passes no watch and is not changed here.

## Behavior

All of it is in `SuperviseService.supervise`.

### The signature

`supervise(self, plan, *, repo_dir, commands, allow_no_verification, task_digest, max_concurrent, stop, slots=None,
watch: PlanWatchService | None = None) -> list[LaneOutcome]`. `watch` is the last keyword parameter. Its type is
imported from `unlit.modules.runs.application.services.plan_watch_service`, as `lane_service.py:22` does.

### With a watch

1. **Every lane gets it.** Every story's lane is called with `watch=watch`, the same instance for every lane of the
   call, whether the lane runs on a worker thread under a slot, on the loop with no slot, or on the loop after a stop
   ended its wait for a slot.
2. **An escalation settles it.** When a lane raises `LaneEscalated` — a lane that drives subtasks, a base-only lane,
   or a lane that turned an unexpected `Exception` into `LaneEscalated` — `watch.settle()` is called on that lane's
   own thread (the worker thread for a slotted lane, the loop for any other), after the lane raised and before the
   exception reaches the graph. The same exception object then goes on to the graph unchanged, so `collect_outcomes`
   sees it exactly as today (the first one `primary`).
3. **Nothing else settles it.** A `LaneStopped` (a stop, or a lane that yielded to the watch), a lane that answers its
   tip, and a `BaseException` that is not an `Exception` leave the watch as it was. `supervise` itself never calls
   `pick`, `replanned` or `settle`, and reads nothing from the board.
4. **A lane that yields** raises `LaneStopped` with the `yielded` (`stopped`) outcome. As for any `LaneStopped`, only
   the stories that depend on it, directly or not, are kept from starting (they answer `pending`); every other story
   still starts and runs; the run's stop is not triggered by it.
5. **Cards in hand end.** Every card another lane has in hand when a lane yields or escalates is driven to its end,
   and `supervise` returns only after every lane has returned. No code change is expected for this; it is pinned by a
   test. If the test shows that `supervise` could return with a card still in hand, and fixing that needs the graph
   runner changed, stop (see "Stop condition").
6. **The slot wait is not changed.** `_slotted`, `_slot_unless_stopped`, `_SlotWait` and `_returned` are not edited.
   The watch is not registered with the stop or the slots. A lane that waits for a slot asks the watch only once it has
   its slot and runs, through `LaneService.run`.

### Without a watch

`watch=None` (the default) behaves exactly as today: no lane is given a watch (each is called with `watch=None`),
nothing is settled, and no exception is caught or re-raised by the supervisor. Every existing test of
`test_supervise_service.py` passes unchanged.

### Shape of the change

The lane partial gains `watch=watch`. When `watch` is not `None`, the partial is wrapped, before it is handed to
`_slotted` or `_on_the_loop`, by one module-level helper of `supervise_service.py` (a name such as
`_settling(lane, watch) -> Callable[[], str]`) that calls the lane, and on `LaneEscalated` calls `watch.settle()`
and re-raises the same exception with a bare `raise`. Because the wrapped callable is what runs on the worker thread
(or the loop), `settle` runs on the lane's own thread. When `watch` is `None`, no wrapper is applied.

### Docstrings

- The class docstring of `SuperviseService` gains: a watch handed to `supervise` reaches every lane, and the first
  lane that escalates settles it on its own thread before its exception reaches the graph.
- The `supervise` docstring gains a paragraph, contract only: `watch`, when given, is handed to every lane of the
  call; a lane that raises `LaneEscalated`, a base-only lane included, calls `watch.settle()` on its own thread before
  the exception goes on to the graph unchanged, so no other lane yields for drift afterwards; no other ending settles
  it; a lane that yields ends as any stopped lane: it keeps only its dependents from starting and does not fire the
  run's stop; every card in hand ends before `supervise` returns; the wait for a slot does not ask the watch; without
  a watch nothing changes.

## Stop condition

Stop, and say so, if the graph runner (`unlit/modules/runs/application/ports/graph_runner.py` or its adapter) would
have to change. Stop also when the change would pass 300 changed lines (`git diff -M --numstat`); it would split into
the code change plus `test_every_lane_gets_the_watch` and `test_no_watch_is_as_before`, then the four ordering tests.

## Tests

All in `tests/modules/runs/application/services/test_supervise_service.py`, the application-services tier: the
behavior is `SuperviseService`'s, and that tier runs the real services wired by `tests/modules/runs/application/wired.py`
(`wired`, the real board, the real run store, real `git` in the sandbox repository), with only the edges faked (the
scripted agent, the clock, ids). Each test uses a real `PlanWatchService` and real lanes; nothing is added to
`tests/fakes/`, no existing test or assertion changes.

### Test helpers (additions to the test file)

- `Lanes.supervise` gains `watch: PlanWatchService | None = None`, last, passed through as `watch=watch`.
- `watching(w) -> PlanWatchService`: `PlanWatchService(board, REPO, board.tree(w.ids["M"], repo_dir=REPO))` with
  `board = w.app.ports.runs.board`, built inside `with recorded(w, "M")` before any board change, so it holds `M` as
  the plan was made from it (as `test_lane_service.py:1498-1501` does).
- `signaling_settle(watch, monkeypatch) -> threading.Event`: replaces `watch.settle` on the instance by a function that
  calls the real `settle` and then sets the event. This orders a later card after the settle, never by time.
- `signaling_a_yield(watch, monkeypatch) -> threading.Event`: replaces `watch.pick` on the instance by a function that
  calls the real `pick` and sets the event when the answer is `False`.
- The board is changed with the existing wired helpers `added`, `marked`, `retitled`
  (`tests/modules/runs/application/wired.py:432-459`) from inside an agent hold. Those helpers `chdir` into the
  repository, so each test makes its change while every other lane with work is parked in a hold or ended.
- Holds are ordered by the file's `meets`/`waits` and `threading.Event`s; HANG_GUARD bounds every wait.

### The six tests

1. `test_every_lane_gets_the_watch` — `M` with `A: [a1, a2]`, `B: [b1]`, `C: [c1]`, `C` blocked by `A`. Supervise with
   `watching(w)`. Expected: outcomes `[done A (a1, a2), done B (b1), done C (c1)]`; `watch.taken` is exactly the ids of
   `a1, a2, b1, c1` (only a lane's pick takes an id, so every lane, the one that starts after its blocker included,
   asked the one watch); `watch.asked` false; the stop not triggered.
2. `test_a_lane_that_yields_keeps_only_its_dependents_from_starting_and_the_stop_is_not_fired` — `A: [a1, a2]`,
   `B: [b1]`, `C: [c1]`, `C` blocked by `A`. Holds: `b1` sets `b_in_hand` then waits `changed`; `a1` waits `b_in_hand`,
   adds `a3` under `A` (pending work the plan does not hold: drift), sets `changed`. Expected: outcomes
   `[LaneOutcome(kind="stopped", story=A, level=0, subtask=a2, completed=(a1,)), done B (b1), pending C at level 1]`;
   `playing.driven` sorted is `["a1", "b1"]` (`a2` and `c1` never driven); `(stop.triggered, stop.primary) ==
   (False, None)`; `watch.asked` true; `watch.taken` is `{a1, b1}`.
3. `test_a_card_in_hand_in_another_lane_ends_before_supervise_returns` — `A: [a1, a2]`, `B: [b1]`. Holds: `b1` sets
   `b_in_hand`, then waits the event of `signaling_a_yield`; `a1` waits `b_in_hand`, retitles `b1` and adds `a3` under
   `A`. So `b1` is in hand when `A` yields at `a2`, and is played only after. Expected: outcomes
   `[stopped A at a2 completed (a1), done B (b1)]`; the store holds `b1` `done` and `B` `done` when `supervise`
   returns; `b1`'s agent played its walk to the end (its last launch is the review); stop not triggered.
4. `test_after_one_lane_escalated_the_others_finish_their_stories_though_the_board_changed` — `A: [a1]` playing
   `BLOCKED`, `B: [b1, b2]`. Holds: `b1` sets `b_in_hand` then waits the event of `signaling_settle`; `a1` waits
   `b_in_hand`, then adds `b3` under `B` and retitles `b2` (drift) before its walk escalates. Expected: outcomes
   `[lane_blocked(A, a1), done B (b1, b2)]`; `b2` driven (`playing.driven` sorted `["a1", "b1", "b2"]`), `b3` never;
   `watch.asked` false; stop not triggered. Without the settle `b1`'s hold never returns and the test fails on
   HANG_GUARD; with a settle after the escalation but the watch not handed to `B`, `watch.taken` would lack `b2`, so
   also assert `watch.taken` holds `b2`.
5. `test_after_one_lane_escalated_a_lane_stops_before_a_card_canceled_since` — `A: [a1]` playing `BLOCKED`,
   `B: [b1, b2]`. Holds: `b1` waits the event of `signaling_settle`, then marks `b2` `canceled`. Expected: outcomes
   `[lane_blocked(A, a1), LaneOutcome(kind="stopped", story=B, level=0, subtask=b2, completed=(b1,))]`; `b2` never
   driven; the store does not hold `b2` `started` or `done`; stop not triggered; `watch.taken` lacks `b2`.
6. `test_no_watch_is_as_before` — `A: [a1, a2]`, `B: [b1]` playing `BLOCKED`. Hold: `a1` adds `a3` under `A`. Supervise
   with no watch. Expected: outcomes `[done A (a1, a2), lane_blocked(B, b1)]` (a changed board stops no lane, an
   escalation with no watch raises nothing more); `a3` never driven; stop not triggered.

A base-only lane is not a seventh test: the settling wrapper is applied to every lane node whatever the lane's kind,
and a base-only lane's `LaneEscalated` leaves through `LaneService.run` like any other.

## Out of scope

- The engine's loop that builds a watch, supervises with it and replans (card 4.9); `milestone_engine_service.py` is
  not changed.
- `LaneService`, `BaseOnlyLaneService`, `PlanWatchService` and the graph runner: not changed.
- The slot wait (`_slotted`, `_slot_unless_stopped`, `_SlotWait`), the stop and `collect_outcomes`: not changed.
- No stored shape changes: no new field, table, event kind, status, command, option or exit code.

## Files

- Modify: `unlit/modules/runs/application/services/supervise_service.py`
- Modify: `tests/modules/runs/application/services/test_supervise_service.py`

## Review Focus (for the planner)

1. Two lanes escalate at nearly the same time: `settle` is called twice, from two threads; it is idempotent, both
   exceptions reach the graph, the first is `primary`.
2. A lane escalates while another waits for a slot: the waiting lane, once slotted, asks the settled watch and runs
   (the slot wait is not changed and never asks the watch).
3. A lane's unexpected `Exception` becomes `LaneEscalated` and fires the stop: the watch is settled as well; the stop
   still ends the other lanes `stopped` as today.
4. A `BaseException` that is not an `Exception` from a lane: not caught by the wrapper, the watch not settled, the
   existing abort-and-wait path unchanged.
5. A lane stopped while waiting on shared slots runs on the loop: still wrapped, still handed the watch; its
   `LaneStopped` does not settle.
