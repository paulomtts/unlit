# 2.8 runs: the supervisor hands the watch on and settles it on an escalation: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** every lane of a run asks the same watch, and the first escalation settles it.

**Architecture:** `SuperviseService.supervise` gains a last keyword parameter `watch: PlanWatchService | None = None`.
Each lane partial gains `watch=watch`; when a watch is given the partial is wrapped by one module-level helper
`_settling(lane, watch)` that calls the lane and, on `LaneEscalated`, calls `watch.settle()` and re-raises with a bare
`raise`. The wrapped callable is what `_slotted` runs on the worker thread (or `_on_the_loop` runs on the loop), so the
settle runs on the lane's own thread. Nothing else in the module changes.

**Tech Stack:** Python 3, asyncio, `threading`, pytest (application-services tier, `tests/modules/runs/application/wired.py`),
`uv run pytest`, `uv run ruff check`, `uv run xarch check --strict`.

**Spec:** `docs/superpowers/specs/2-8-runs-the-supervisor-e9811311.md` (prepended below, verbatim).

---

## The spec (verbatim)

> # 2.8 runs: the supervisor hands the watch on and settles it on an escalation
>
> Card `e9811311`, plan card 3.8 (`docs/live-board-3-spec:docs/superpowers/plans/2026-12-28-live-board-3.md`,
> `### Card 3.8`). Plan-Key `live-board-3/supervise-watch`. About 210 counted lines, code and tests together. Blocked by
> card 2.7 (`dc1e4a1d`, a merged base is built only before the story's first card), which is merged into this branch.
>
> **Goal:** every lane of a run asks the same watch, and the first escalation settles it.
>
> ## Inherited constraints
>
> From the design `docs/superpowers/specs/2026-12-28-live-board-3-design.md` (branch `docs/live-board-3-spec`; read it
> with `git show docs/live-board-3-spec:<path>`):
>
> - `R-INHAND` (requirements table, line 213): "A card in hand is never stopped, paused or restarted because the board
>   changed." A lane that yields stops only before its next card; the cards other lanes hold run to their end.
> - `R-ESCALATED` (line 225): "Once a lane has escalated, no lane yields for drift; a lane stops only before a card now
>   out of play or finished."
> - D10 (lines 414-417): "When a lane escalates, the watch stops asking, also when it already asks. From then a pick
>   answers yes, except before a card that is now out of play or finished."
> - Section 6.2, `S/supervise_service.py` (lines 560-561): "`supervise(..., watch=None)`: hands the watch to every lane;
>   a lane that raises `LaneEscalated` calls `watch.settle()` before the exception goes on. The wait for a slot is not
>   touched."
> - Section 6.2, `S/plan_watch_service.py` (lines 527-541): `settle()` makes every later `pick(subtask_id)` answer
>   `False` only when that card is out of play, finished or gone from the tree, never sticky; `pick(None)` answers
>   `True`.
> - Section 6.2, `S/lane_service.py` (lines 548-554): a lane given a watch asks `pick` before each card and `pick(None)`
>   before a merged base; a `False` raises `LaneStopped` with the `yielded` outcome, the stop not triggered. A base-only
>   lane asks no watch.
> - D6 (lines 386-389): `SuperviseService.supervise(..., watch=None)` behaves as today without a watch.
> - Contract table (line 284): "A stopped lane keeps only its dependents from starting; every other lane goes on." —
>   `SuperviseService`, `collect_outcomes`. Line 763: `SuperviseService.supervise` "takes `watch`".
> - Plan, "Rules for every card" (lines 45-86 of the plan): gates green with this card alone; at most about 300 changed
>   lines; no `#` comments; docstrings state the contract only and are updated for every method whose contract changes;
>   tests run real code wired as `bootstrap/` wires it, only edges faked, nothing added to `tests/fakes/`; no existing
>   assertion edited; no test sleeps or asserts on the wall clock; protected files untouched.
>
> Where this card differs from the plan or the design, the card is right.
>
> ## Background (what is true today)
>
> - `LaneService.run` (`unlit/modules/runs/application/services/lane_service.py:77-89`) already takes
>   `watch: PlanWatchService | None = None` and asks it (cards 2.6 and 2.7). A base-only lane (`lane_service.py:156-162`,
>   handed to `BaseOnlyLaneService`) asks no watch, but raises `LaneEscalated` from inside `LaneService.run` when its
>   base fails.
> - `PlanWatchService.settle()` (`unlit/modules/runs/application/services/plan_watch_service.py:52-58`) is thread-safe,
>   idempotent, reads nothing and raises nothing.
> - `SuperviseService.supervise` (`unlit/modules/runs/application/services/supervise_service.py:35-83`) builds each lane
>   as `partial(self._lane.run, story, ..., stop=stop, finished=finished)` and hands it to `_slotted` (worker thread,
>   under a slot) or `_on_the_loop`. It hands no watch today.
> - The graph runner already treats any lane exception as keeping only that story's dependents from starting, and awaits
>   every node before it returns (existing test
>   `test_an_escalation_leaves_the_running_lane_to_finish_and_its_dependent_pending`).
> - The only production caller, `milestone_engine_service.py:241`, passes no watch and is not changed here.
>
> ## Behavior
>
> All of it is in `SuperviseService.supervise`.
>
> ### The signature
>
> `supervise(self, plan, *, repo_dir, commands, allow_no_verification, task_digest, max_concurrent, stop, slots=None,
> watch: PlanWatchService | None = None) -> list[LaneOutcome]`. `watch` is the last keyword parameter. Its type is
> imported from `unlit.modules.runs.application.services.plan_watch_service`, as `lane_service.py:22` does.
>
> ### With a watch
>
> 1. **Every lane gets it.** Every story's lane is called with `watch=watch`, the same instance for every lane of the
>    call, whether the lane runs on a worker thread under a slot, on the loop with no slot, or on the loop after a stop
>    ended its wait for a slot.
> 2. **An escalation settles it.** When a lane raises `LaneEscalated` — a lane that drives subtasks, a base-only lane,
>    or a lane that turned an unexpected `Exception` into `LaneEscalated` — `watch.settle()` is called on that lane's
>    own thread (the worker thread for a slotted lane, the loop for any other), after the lane raised and before the
>    exception reaches the graph. The same exception object then goes on to the graph unchanged, so `collect_outcomes`
>    sees it exactly as today (the first one `primary`).
> 3. **Nothing else settles it.** A `LaneStopped` (a stop, or a lane that yielded to the watch), a lane that answers its
>    tip, and a `BaseException` that is not an `Exception` leave the watch as it was. `supervise` itself never calls
>    `pick`, `replanned` or `settle`, and reads nothing from the board.
> 4. **A lane that yields** raises `LaneStopped` with the `yielded` (`stopped`) outcome. As for any `LaneStopped`, only
>    the stories that depend on it, directly or not, are kept from starting (they answer `pending`); every other story
>    still starts and runs; the run's stop is not triggered by it.
> 5. **Cards in hand end.** Every card another lane has in hand when a lane yields or escalates is driven to its end,
>    and `supervise` returns only after every lane has returned. No code change is expected for this; it is pinned by a
>    test. If the test shows that `supervise` could return with a card still in hand, and fixing that needs the graph
>    runner changed, stop (see "Stop condition").
> 6. **The slot wait is not changed.** `_slotted`, `_slot_unless_stopped`, `_SlotWait` and `_returned` are not edited.
>    The watch is not registered with the stop or the slots. A lane that waits for a slot asks the watch only once it has
>    its slot and runs, through `LaneService.run`.
>
> ### Without a watch
>
> `watch=None` (the default) behaves exactly as today: no lane is given a watch (each is called with `watch=None`),
> nothing is settled, and no exception is caught or re-raised by the supervisor. Every existing test of
> `test_supervise_service.py` passes unchanged.
>
> ### Shape of the change
>
> The lane partial gains `watch=watch`. When `watch` is not `None`, the partial is wrapped, before it is handed to
> `_slotted` or `_on_the_loop`, by one module-level helper of `supervise_service.py` (a name such as
> `_settling(lane, watch) -> Callable[[], str]`) that calls the lane, and on `LaneEscalated` calls `watch.settle()`
> and re-raises the same exception with a bare `raise`. Because the wrapped callable is what runs on the worker thread
> (or the loop), `settle` runs on the lane's own thread. When `watch` is `None`, no wrapper is applied.
>
> ### Docstrings
>
> - The class docstring of `SuperviseService` gains: a watch handed to `supervise` reaches every lane, and the first
>   lane that escalates settles it on its own thread before its exception reaches the graph.
> - The `supervise` docstring gains a paragraph, contract only: `watch`, when given, is handed to every lane of the
>   call; a lane that raises `LaneEscalated`, a base-only lane included, calls `watch.settle()` on its own thread before
>   the exception goes on to the graph unchanged, so no other lane yields for drift afterwards; no other ending settles
>   it; a lane that yields ends as any stopped lane: it keeps only its dependents from starting and does not fire the
>   run's stop; every card in hand ends before `supervise` returns; the wait for a slot does not ask the watch; without
>   a watch nothing changes.
>
> ## Stop condition
>
> Stop, and say so, if the graph runner (`unlit/modules/runs/application/ports/graph_runner.py` or its adapter) would
> have to change. Stop also when the change would pass 300 changed lines (`git diff -M --numstat`); it would split into
> the code change plus `test_every_lane_gets_the_watch` and `test_no_watch_is_as_before`, then the four ordering tests.
>
> ## Tests
>
> All in `tests/modules/runs/application/services/test_supervise_service.py`, the application-services tier: the
> behavior is `SuperviseService`'s, and that tier runs the real services wired by `tests/modules/runs/application/wired.py`
> (`wired`, the real board, the real run store, real `git` in the sandbox repository), with only the edges faked (the
> scripted agent, the clock, ids). Each test uses a real `PlanWatchService` and real lanes; nothing is added to
> `tests/fakes/`, no existing test or assertion changes.
>
> ### Test helpers (additions to the test file)
>
> - `Lanes.supervise` gains `watch: PlanWatchService | None = None`, last, passed through as `watch=watch`.
> - `watching(w) -> PlanWatchService`: `PlanWatchService(board, REPO, board.tree(w.ids["M"], repo_dir=REPO))` with
>   `board = w.app.ports.runs.board`, built inside `with recorded(w, "M")` before any board change, so it holds `M` as
>   the plan was made from it (as `test_lane_service.py:1498-1501` does).
> - `signaling_settle(watch, monkeypatch) -> threading.Event`: replaces `watch.settle` on the instance by a function that
>   calls the real `settle` and then sets the event. This orders a later card after the settle, never by time.
> - `signaling_a_yield(watch, monkeypatch) -> threading.Event`: replaces `watch.pick` on the instance by a function that
>   calls the real `pick` and sets the event when the answer is `False`.
> - The board is changed with the existing wired helpers `added`, `marked`, `retitled`
>   (`tests/modules/runs/application/wired.py:432-459`) from inside an agent hold. Those helpers `chdir` into the
>   repository, so each test makes its change while every other lane with work is parked in a hold or ended.
> - Holds are ordered by the file's `meets`/`waits` and `threading.Event`s; HANG_GUARD bounds every wait.
>
> ### The six tests
>
> 1. `test_every_lane_gets_the_watch` — `M` with `A: [a1, a2]`, `B: [b1]`, `C: [c1]`, `C` blocked by `A`. Supervise with
>    `watching(w)`. Expected: outcomes `[done A (a1, a2), done B (b1), done C (c1)]`; `watch.taken` is exactly the ids of
>    `a1, a2, b1, c1` (only a lane's pick takes an id, so every lane, the one that starts after its blocker included,
>    asked the one watch); `watch.asked` false; the stop not triggered.
> 2. `test_a_lane_that_yields_keeps_only_its_dependents_from_starting_and_the_stop_is_not_fired` — `A: [a1, a2]`,
>    `B: [b1]`, `C: [c1]`, `C` blocked by `A`. Holds: `b1` sets `b_in_hand` then waits `changed`; `a1` waits `b_in_hand`,
>    adds `a3` under `A` (pending work the plan does not hold: drift), sets `changed`. Expected: outcomes
>    `[LaneOutcome(kind="stopped", story=A, level=0, subtask=a2, completed=(a1,)), done B (b1), pending C at level 1]`;
>    `playing.driven` sorted is `["a1", "b1"]` (`a2` and `c1` never driven); `(stop.triggered, stop.primary) ==
>    (False, None)`; `watch.asked` true; `watch.taken` is `{a1, b1}`.
> 3. `test_a_card_in_hand_in_another_lane_ends_before_supervise_returns` — `A: [a1, a2]`, `B: [b1]`. Holds: `b1` sets
>    `b_in_hand`, then waits the event of `signaling_a_yield`; `a1` waits `b_in_hand`, retitles `b1` and adds `a3` under
>    `A`. So `b1` is in hand when `A` yields at `a2`, and is played only after. Expected: outcomes
>    `[stopped A at a2 completed (a1), done B (b1)]`; the store holds `b1` `done` and `B` `done` when `supervise`
>    returns; `b1`'s agent played its walk to the end (its last launch is the review); stop not triggered.
> 4. `test_after_one_lane_escalated_the_others_finish_their_stories_though_the_board_changed` — `A: [a1]` playing
>    `BLOCKED`, `B: [b1, b2]`. Holds: `b1` sets `b_in_hand` then waits the event of `signaling_settle`; `a1` waits
>    `b_in_hand`, then adds `b3` under `B` and retitles `b2` (drift) before its walk escalates. Expected: outcomes
>    `[lane_blocked(A, a1), done B (b1, b2)]`; `b2` driven (`playing.driven` sorted `["a1", "b1", "b2"]`), `b3` never;
>    `watch.asked` false; stop not triggered. Without the settle `b1`'s hold never returns and the test fails on
>    HANG_GUARD; with a settle after the escalation but the watch not handed to `B`, `watch.taken` would lack `b2`, so
>    also assert `watch.taken` holds `b2`.
> 5. `test_after_one_lane_escalated_a_lane_stops_before_a_card_canceled_since` — `A: [a1]` playing `BLOCKED`,
>    `B: [b1, b2]`. Holds: `b1` waits the event of `signaling_settle`, then marks `b2` `canceled`. Expected: outcomes
>    `[lane_blocked(A, a1), LaneOutcome(kind="stopped", story=B, level=0, subtask=b2, completed=(b1,))]`; `b2` never
>    driven; the store does not hold `b2` `started` or `done`; stop not triggered; `watch.taken` lacks `b2`.
> 6. `test_no_watch_is_as_before` — `A: [a1, a2]`, `B: [b1]` playing `BLOCKED`. Hold: `a1` adds `a3` under `A`. Supervise
>    with no watch. Expected: outcomes `[done A (a1, a2), lane_blocked(B, b1)]` (a changed board stops no lane, an
>    escalation with no watch raises nothing more); `a3` never driven; stop not triggered.
>
> A base-only lane is not a seventh test: the settling wrapper is applied to every lane node whatever the lane's kind,
> and a base-only lane's `LaneEscalated` leaves through `LaneService.run` like any other.
>
> ## Out of scope
>
> - The engine's loop that builds a watch, supervises with it and replans (card 4.9); `milestone_engine_service.py` is
>   not changed.
> - `LaneService`, `BaseOnlyLaneService`, `PlanWatchService` and the graph runner: not changed.
> - The slot wait (`_slotted`, `_slot_unless_stopped`, `_SlotWait`), the stop and `collect_outcomes`: not changed.
> - No stored shape changes: no new field, table, event kind, status, command, option or exit code.
>
> ## Files
>
> - Modify: `unlit/modules/runs/application/services/supervise_service.py`
> - Modify: `tests/modules/runs/application/services/test_supervise_service.py`
>
> ## Review Focus (for the planner)
>
> 1. Two lanes escalate at nearly the same time: `settle` is called twice, from two threads; it is idempotent, both
>    exceptions reach the graph, the first is `primary`.
> 2. A lane escalates while another waits for a slot: the waiting lane, once slotted, asks the settled watch and runs
>    (the slot wait is not changed and never asks the watch).
> 3. A lane's unexpected `Exception` becomes `LaneEscalated` and fires the stop: the watch is settled as well; the stop
>    still ends the other lanes `stopped` as today.
> 4. A `BaseException` that is not an `Exception` from a lane: not caught by the wrapper, the watch not settled, the
>    existing abort-and-wait path unchanged.
> 5. A lane stopped while waiting on shared slots runs on the loop: still wrapped, still handed the watch; its
>    `LaneStopped` does not settle.

---

## Global Constraints

- Gates, all three green after every task: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`
  (the verify step runs the whole suite; while implementing, run only the named tests or the one test file).
- At most about 300 changed lines, code and tests together, measured with `git diff -M --numstat b6beae77 -- unlit tests`
  (plans not counted). If the change would pass 300, stop and say so (spec, "Stop condition").
- Only two files change: `unlit/modules/runs/application/services/supervise_service.py` and
  `tests/modules/runs/application/services/test_supervise_service.py`.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay). The `xarch` guard `no-comments`
  enforces it.
- Docstrings state the contract only, and are updated for every method whose contract changes (the class docstring of
  `SuperviseService` and `supervise`).
- Tests run real code wired as `bootstrap/` wires it (`wired`, the real board, the real run store, real `git`); only
  edges are faked; nothing is added to `tests/fakes/`.
- No existing test or assertion of `test_supervise_service.py` is edited; every existing test passes unchanged.
- No test sleeps or asserts on the wall clock; holds are ordered by `threading.Event`, `threading.Barrier` and the
  file's `meets`/`waits`, every wait bounded by `HANG_GUARD`.
- `LaneService`, `BaseOnlyLaneService`, `PlanWatchService`, the graph runner, `_slotted`, `_slot_unless_stopped`,
  `_SlotWait`, `_returned`, `collect_outcomes` and `milestone_engine_service.py` are not changed. If the graph runner
  (`unlit/modules/runs/application/ports/graph_runner.py` or its adapter) would have to change, stop and say so.
- Tests write temporary files only through `tempfile` or `tmp_path`; never set `TMPDIR` to `/tmp` or `/dev/shm`.
- Never use `pkill`, `killall` or `kill` with a pattern; stop a stuck test with `timeout 300 uv run pytest ...`.

## Review Focus

1. A lane escalates while another waits for a slot and the board drifted meanwhile: the waiting lane, once slotted,
   asks the settled watch and runs its card to `done`. Pinned by
   `test_a_lane_waiting_for_a_slot_when_a_sibling_escalates_asks_the_settled_watch_and_runs` (Task 3).
2. A `BaseException` that is not an `Exception` from a lane: it propagates from `supervise`, the stop is aborted, and
   the watch is not settled. Pinned by `test_a_base_exception_from_a_lane_leaves_the_watch_unsettled` (Task 3).
3. Two lanes escalate at nearly the same time: `settle` is called from two threads; it is idempotent and locked, both
   escalations reach the graph and the first is `primary` (`collect_outcomes`, unchanged). Not pinned by a new test:
   the 300-line limit; `_settling` has no shared state, and `settle`'s thread safety is `PlanWatchService`'s, tested
   in its own file.
4. A lane's unexpected `Exception` becomes `LaneEscalated` and fires the stop: it leaves `LaneService.run` as a
   `LaneEscalated`, so `_settling` settles it exactly as in Task 2's escalation tests. Not pinned by a new test: the
   300-line limit.
5. A lane stopped while it waits on shared slots runs on the loop, wrapped and handed the watch; its `LaneStopped`
   does not settle. Not pinned by a new test: the 300-line limit; Task 3's mutation B shows `_settling` catches
   `LaneEscalated` only, and Task 2's yield tests show a `LaneStopped` leaves the watch unsettled (`asked` stays true).

## File structure

- `unlit/modules/runs/application/services/supervise_service.py`: the `watch` parameter, the partial's `watch=watch`,
  the module-level `_settling` helper, two docstring additions. About 25 changed lines.
- `tests/modules/runs/application/services/test_supervise_service.py`: one import, `Lanes.supervise` gains `watch`,
  three helpers (`watching`, `signaling_settle`, `signaling_a_yield`), eight tests. About 255 changed lines; the code
  and tests together come to about 285.

### Facts the engineer needs (read once)

- `LaneService.run(story, *, plan, repo_dir, commands, allow_no_verification, task_digest, stop, finished,
  watch: PlanWatchService | None = None) -> str` already exists and asks the watch: `watch.pick(subtask.id)` before
  each card (a `False` raises `LaneStopped(recorder.yielded(subtask.id))`: outcome `kind="stopped"`, that `subtask`,
  `before_phase=None`, `completed` the subtasks done so far), `watch.pick(None)` before a merged base.
- `PlanWatchService(board, root, milestone)`: `pick(subtask_id)` answers `False` on drift (pending work added, removed,
  moved) and sets `asked`; titles are never drift. `settle()` makes every later `pick(id)` answer `False` only when the
  card is canceled/archived, done/merged or gone, `True` otherwise; `asked` is then always false. `taken` is every id a
  pick answered `True` for.
- `collect_outcomes` marks the first `LaneEscalated` of the graph's errors `primary=True`; later ones keep
  `primary=False`. A story whose blocker raised (escalated or stopped) answers `pending` at its level.
- The test file's `LaneAgents` calls a subtask's hold at its first agent launch, which is after the lane's `pick` and
  after the card is read and recorded `started`: a parked hold means that card is in hand.
- `added`, `marked`, `retitled` (`tests/modules/runs/application/wired.py`) `chdir` into the repository, so each test
  changes the board only while every other lane with work is parked in a hold or has ended.

---

### Task 1: The supervisor hands the watch to every lane

**Files:**
- Modify: `unlit/modules/runs/application/services/supervise_service.py` (imports at lines 11-13, class docstring at
  lines 17-28, `supervise` at lines 35-83, new helper after `_on_the_loop` at lines 86-90)
- Test: `tests/modules/runs/application/services/test_supervise_service.py`

**Interfaces:**
- Consumes: `LaneService.run(..., watch: PlanWatchService | None = None) -> str`;
  `PlanWatchService.settle() -> None`; `LaneEscalated` from `unlit.modules.runs.domain.lane`.
- Produces: `SuperviseService.supervise(self, plan, *, repo_dir, commands, allow_no_verification, task_digest,
  max_concurrent, stop, slots=None, watch: PlanWatchService | None = None) -> list[LaneOutcome]`;
  module-level `_settling(lane: Callable[[], str], watch: PlanWatchService) -> Callable[[], str]`;
  test helpers `Lanes.supervise(self, stop, *, max_concurrent=3, slots=None, watch=None)` and
  `watching(w: Wired) -> PlanWatchService`.

- [ ] **Step 1: Add the import and the `watch` parameter to the test helper `Lanes.supervise`**

In `tests/modules/runs/application/services/test_supervise_service.py`, add after the line
`from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService`:

```python
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
```

Replace `Lanes.supervise` (the method inside `class Lanes`) with:

```python
    async def supervise(
        self,
        stop: StopSignal,
        *,
        max_concurrent: int = 3,
        slots: asyncio.Semaphore | None = None,
        watch: PlanWatchService | None = None,
    ) -> list[LaneOutcome]:
        supervising = self.service.supervise(
            self.plan, repo_dir=REPO, commands=VERIFIED, allow_no_verification=False, task_digest=self.digest,
            max_concurrent=max_concurrent, stop=stop, slots=slots, watch=watch,
        )
        return await asyncio.create_task(supervising, context=self.context)
```

Add the helper `watching` right after the function `titled` (before `def agents(`):

```python
def watching(w: Wired) -> PlanWatchService:
    """A watch over the real board of `w`, holding `M` as the board gives it now, as the plan of the run was made."""
    board = w.app.ports.runs.board
    return PlanWatchService(board, REPO, board.tree(w.ids["M"], repo_dir=REPO))
```

- [ ] **Step 2: Write the two failing tests**

Append to the end of `tests/modules/runs/application/services/test_supervise_service.py`:

```python
def test_every_lane_gets_the_watch():
    w = a_board(a_milestone("M", {"A": ["a1", "a2"], "B": ["b1"], "C": ["c1"]}, blocked_by={"C": ["A"]}))
    stop = StopSignal()
    with recorded(w, "M") as lanes:
        watch = watching(w)
        agents(w, lanes)

        outcomes = asyncio.run(lanes.supervise(stop, watch=watch))

    assert outcomes == [lane_done(w, "A", "a1", "a2"), lane_done(w, "B", "b1"), lane_done(w, "C", "c1", level=1)]
    assert watch.taken == {w.ids[subtask] for subtask in ("a1", "a2", "b1", "c1")}
    assert watch.asked is False
    assert (stop.triggered, stop.primary) == (False, None)


def test_no_watch_is_as_before():
    w = a_board(a_milestone("M", {"A": ["a1", "a2"], "B": ["b1"]}))
    changed = threading.Event()
    stop = StopSignal()

    def a1() -> None:
        added(w, [CardSeed("a3", parent="A")])
        changed.set()

    with recorded(w, "M") as lanes:
        playing = agents(w, lanes, holds={"a1": a1, "b1": waits(changed)}, plays={"b1": BLOCKED})

        outcomes = asyncio.run(lanes.supervise(stop))

    assert outcomes == [lane_done(w, "A", "a1", "a2"), lane_blocked(w, "B", "b1")]
    assert sorted(playing.driven) == ["a1", "a2", "b1"]
    assert (stop.triggered, stop.primary) == (False, None)
```

Change the import of `tests.modules.runs.application.wired` at the top of the file to also import `added`
(Task 2 adds `marked` and `retitled`; importing them now would be an unused import, ruff `F401`). The line becomes exactly:

```python
from tests.modules.runs.application.wired import SPREAD_UUIDS, CardSeed, Wired, added, git, wired
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_supervise_service.py -k "every_lane_gets_the_watch or no_watch_is_as_before"`
Expected: `test_every_lane_gets_the_watch` FAILS with
`TypeError: SuperviseService.supervise() got an unexpected keyword argument 'watch'`; `test_no_watch_is_as_before`
also FAILS with the same `TypeError` (the helper now always passes `watch=`). That is the RED for both.

- [ ] **Step 4: Implement the parameter, the partial's `watch=watch` and `_settling`**

In `unlit/modules/runs/application/services/supervise_service.py`:

Replace the imports

```python
from unlit.modules.runs.application.services.lane_service import LaneService
from unlit.modules.runs.domain.lane import LaneOutcome
```

with

```python
from unlit.modules.runs.application.services.lane_service import LaneService
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
from unlit.modules.runs.domain.lane import LaneEscalated, LaneOutcome
```

In the class docstring, replace its last sentence

```
    returns. Construction does nothing.
    """
```

with

```
    returns. A watch handed to `supervise` reaches every lane, and the first lane that escalates settles it on its own
    thread before its exception reaches the graph. Construction does nothing.
    """
```

In the signature of `supervise`, after `slots: asyncio.Semaphore | None = None,` add the line

```python
        watch: PlanWatchService | None = None,
```

In the `supervise` docstring, insert this paragraph between the paragraph that ends
"...after `stop.abort()` and the return of every lane's thread." and the paragraph that starts
"Every lane of one call shares one `finished` mapping...":

```
        `watch`, when given, is handed to every lane of the call, the same one whether the lane runs under a slot, on
        the loop, or on the loop after a stop ended its wait for a slot. A lane that raises `LaneEscalated`, a base-only
        lane included, calls `watch.settle()` on its own thread before the exception goes on to the graph unchanged, so
        no lane yields for drift afterwards; no other ending settles it, and `supervise` itself never picks, replans or
        settles. A lane that yields ends as any stopped lane: it keeps only its dependents from starting and does not
        fire the run's stop. Every card in hand ends before `supervise` returns. The wait for a slot does not ask the
        watch. Without a watch every lane is called with `watch=None` and nothing is settled.
```

(Keep the blank lines between paragraphs; every line at most 120 columns.)

Replace the loop body lines

```python
            lane = partial(
                self._lane.run, story, plan=plan, repo_dir=repo_dir, commands=commands,
                allow_no_verification=allow_no_verification, task_digest=task_digest, stop=stop, finished=finished,
            )
```

with

```python
            lane: Callable[[], str] = partial(
                self._lane.run, story, plan=plan, repo_dir=repo_dir, commands=commands,
                allow_no_verification=allow_no_verification, task_digest=task_digest, stop=stop, finished=finished,
                watch=watch,
            )
            if watch is not None:
                lane = _settling(lane, watch)
```

Add this helper right after `_on_the_loop` (before `class _SlotWait`):

```python
def _settling(lane: Callable[[], str], watch: PlanWatchService) -> Callable[[], str]:
    def settling() -> str:
        try:
            return lane()
        except LaneEscalated:
            watch.settle()
            raise

    return settling
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_supervise_service.py`
Expected: every test of the file PASSES (the two new ones and every existing one, unchanged).

- [ ] **Step 6: Lint and architecture check**

Run: `uv run ruff check unlit/modules/runs/application/services/supervise_service.py tests/modules/runs/application/services/test_supervise_service.py`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no findings.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/supervise_service.py tests/modules/runs/application/services/test_supervise_service.py
git commit -m "feat(runs): the supervisor hands the watch to every lane and settles it on an escalation"
```

---

### Task 2: A yield stops only its dependents; an escalation settles the watch for the others

**Files:**
- Test: `tests/modules/runs/application/services/test_supervise_service.py` (import line, two helpers, four tests)

**Interfaces:**
- Consumes: `Lanes.supervise(..., watch=None)`, `watching(w) -> PlanWatchService` (Task 1); `added`, `marked`,
  `retitled` from `tests.modules.runs.application.wired`; the file's `waits`, `lane_done`, `lane_blocked`, `stored`,
  `marks`, `BLOCKED`, `HANG_GUARD`.
- Produces: `signaling_settle(watch: PlanWatchService, monkeypatch: pytest.MonkeyPatch) -> threading.Event` and
  `signaling_a_yield(watch: PlanWatchService, monkeypatch: pytest.MonkeyPatch) -> threading.Event` (Task 3 uses
  `signaling_settle`).

These tests pin behavior Task 1 already gives (spec Behavior 2-5). Their RED check is the mutation in Step 3: with the
settle removed from `_settling`, the escalation tests fail; that proves they test the settle and not something else.

- [ ] **Step 1: Import `marked` and `retitled`, add the two signaling helpers**

Change the `wired` import line to:

```python
from tests.modules.runs.application.wired import SPREAD_UUIDS, CardSeed, Wired, added, git, marked, retitled, wired
```

Add right after `watching`:

```python
def signaling_settle(watch: PlanWatchService, monkeypatch: pytest.MonkeyPatch) -> threading.Event:
    """An event set right after `watch` settles, by the real `settle`."""
    settled = threading.Event()
    real = watch.settle

    def settle() -> None:
        real()
        settled.set()

    monkeypatch.setattr(watch, "settle", settle)
    return settled


def signaling_a_yield(watch: PlanWatchService, monkeypatch: pytest.MonkeyPatch) -> threading.Event:
    """An event set right after a pick of `watch`, the real `pick`, answers `False`."""
    yielded = threading.Event()
    real = watch.pick

    def pick(subtask_id: str | None) -> bool:
        answer = real(subtask_id)
        if not answer:
            yielded.set()
        return answer

    monkeypatch.setattr(watch, "pick", pick)
    return yielded
```

- [ ] **Step 2: Write the four tests**

Append to the end of the file:

```python
def test_a_lane_that_yields_keeps_only_its_dependents_from_starting_and_the_stop_is_not_fired():
    w = a_board(a_milestone("M", {"A": ["a1", "a2"], "B": ["b1"], "C": ["c1"]}, blocked_by={"C": ["A"]}))
    b_in_hand, changed = threading.Event(), threading.Event()
    stop = StopSignal()

    def a1() -> None:
        assert b_in_hand.wait(HANG_GUARD)
        added(w, [CardSeed("a3", parent="A")])
        changed.set()

    def b1() -> None:
        b_in_hand.set()
        assert changed.wait(HANG_GUARD)

    with recorded(w, "M") as lanes:
        watch = watching(w)
        playing = agents(w, lanes, holds={"a1": a1, "b1": b1})

        outcomes = asyncio.run(lanes.supervise(stop, watch=watch))

    assert outcomes == [
        LaneOutcome(kind="stopped", story=w.ids["A"], level=0, subtask=w.ids["a2"], completed=(w.ids["a1"],)),
        lane_done(w, "B", "b1"),
        LaneOutcome(kind="pending", story=w.ids["C"], level=1),
    ]
    assert sorted(playing.driven) == ["a1", "b1"]
    assert (stop.triggered, stop.primary) == (False, None)
    assert watch.asked is True
    assert watch.taken == {w.ids["a1"], w.ids["b1"]}


def test_a_card_in_hand_in_another_lane_ends_before_supervise_returns(monkeypatch):
    w = a_board(a_milestone("M", {"A": ["a1", "a2"], "B": ["b1"]}))
    b_in_hand = threading.Event()
    stop = StopSignal()

    def a1() -> None:
        assert b_in_hand.wait(HANG_GUARD)
        retitled(w, "b1", "b1 renamed")
        added(w, [CardSeed("a3", parent="A")])

    with recorded(w, "M") as lanes:
        watch = watching(w)
        yielded = signaling_a_yield(watch, monkeypatch)

        def b1() -> None:
            b_in_hand.set()
            assert yielded.wait(HANG_GUARD)

        playing = agents(w, lanes, holds={"a1": a1, "b1": b1})

        outcomes = asyncio.run(lanes.supervise(stop, watch=watch))
        held = stored(w, lanes)

    assert outcomes == [
        LaneOutcome(kind="stopped", story=w.ids["A"], level=0, subtask=w.ids["a2"], completed=(w.ids["a1"],)),
        lane_done(w, "B", "b1"),
    ]
    assert (held["b1"], held["B"]) == ("done", "done")
    assert playing.agents["b1"].launches[-1].phase == "review"
    assert (stop.triggered, stop.primary) == (False, None)


def test_after_one_lane_escalated_the_others_finish_their_stories_though_the_board_changed(monkeypatch):
    w = a_board(a_milestone("M", {"A": ["a1"], "B": ["b1", "b2"]}))
    b_in_hand = threading.Event()
    stop = StopSignal()

    def a1() -> None:
        assert b_in_hand.wait(HANG_GUARD)
        added(w, [CardSeed("b3", parent="B")])
        retitled(w, "b2", "b2 renamed")

    with recorded(w, "M") as lanes:
        watch = watching(w)
        settled = signaling_settle(watch, monkeypatch)

        def b1() -> None:
            b_in_hand.set()
            assert settled.wait(HANG_GUARD)

        playing = agents(w, lanes, holds={"a1": a1, "b1": b1}, plays={"a1": BLOCKED})

        outcomes = asyncio.run(lanes.supervise(stop, watch=watch))

    assert outcomes == [lane_blocked(w, "A", "a1"), lane_done(w, "B", "b1", "b2")]
    assert sorted(playing.driven) == ["a1", "b1", "b2"]
    assert watch.asked is False
    assert w.ids["b2"] in watch.taken
    assert (stop.triggered, stop.primary) == (False, None)


def test_after_one_lane_escalated_a_lane_stops_before_a_card_canceled_since(monkeypatch):
    w = a_board(a_milestone("M", {"A": ["a1"], "B": ["b1", "b2"]}))
    stop = StopSignal()

    with recorded(w, "M") as lanes:
        watch = watching(w)
        settled = signaling_settle(watch, monkeypatch)

        def b1() -> None:
            assert settled.wait(HANG_GUARD)
            marked(w, "b2", "canceled")

        playing = agents(w, lanes, holds={"b1": b1}, plays={"a1": BLOCKED})

        outcomes = asyncio.run(lanes.supervise(stop, watch=watch))
        written = marks(w, lanes)

    assert outcomes == [
        lane_blocked(w, "A", "a1"),
        LaneOutcome(kind="stopped", story=w.ids["B"], level=0, subtask=w.ids["b2"], completed=(w.ids["b1"],)),
    ]
    assert "b2" not in playing.driven
    assert [card for card, _ in written if card == "b2"] == []
    assert w.ids["b2"] not in watch.taken
    assert (stop.triggered, stop.primary) == (False, None)
```

Why each hold order is safe: in the yield tests `B` is parked in `b1`'s hold (its card in hand) while `a1`'s hold
changes the board, and `A` is parked in its own hold; in the escalation tests `B` is parked in `b1`'s hold until the
settle, and `A`'s thread raises and settles only after `a1`'s hold returned. In the last test `A` has ended (settled)
before `b1`'s hold changes the board.

- [ ] **Step 3: Run the four tests, then prove the settle is what they test**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_supervise_service.py -k "yields_keeps_only or card_in_hand_in_another or after_one_lane_escalated"`
Expected: 4 PASSED.

Mutation check (do not commit it): in `_settling`, temporarily replace the line `            watch.settle()` with
`            pass` and run:

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_supervise_service.py -k "after_one_lane_escalated"`
Expected: both FAIL (the `b1` hold's `assert settled.wait(HANG_GUARD)` fails after 30 s, so `B` escalates instead of
ending `done`/`stopped`). Then restore `            watch.settle()` and run the four tests again: 4 PASSED.

Confirm with `git diff unlit/` that `supervise_service.py` is exactly as committed in Task 1 (no output).

- [ ] **Step 4: Lint**

Run: `uv run ruff check tests/modules/runs/application/services/test_supervise_service.py`
Expected: `All checks passed!`

- [ ] **Step 5: Commit**

```bash
git add tests/modules/runs/application/services/test_supervise_service.py
git commit -m "test(runs): a yield stops only its dependents and an escalation settles the watch for every lane"
```

---

### Task 3: The settle at the edges: the slot wait and a BaseException

**Files:**
- Test: `tests/modules/runs/application/services/test_supervise_service.py` (two tests appended)

**Interfaces:**
- Consumes: `Lanes.supervise(..., watch=None)`, `watching(w)` (Task 1); `signaling_settle(watch, monkeypatch)`
  (Task 2); the file's `CountingSlots`, `Killed`, `lane_blocked`, `lane_done`, `BLOCKED`, `HANG_GUARD`, and
  `added`, `CardSeed` (imported in Task 1).
- Produces: nothing used later.

These pin the Review Focus lines 1 and 2. The mutations in Step 2 are their RED.

- [ ] **Step 1: Write the two tests**

Append to the end of the file:

```python
def test_a_lane_waiting_for_a_slot_when_a_sibling_escalates_asks_the_settled_watch_and_runs(monkeypatch):
    w = a_board(a_milestone("M", {"F": ["f1"], "N": ["n1"]}))
    slots = CountingSlots(1)
    stop = StopSignal()

    def f1() -> None:
        assert slots.someone_waits.wait(HANG_GUARD)
        added(w, [CardSeed("n2", parent="N")])

    with recorded(w, "M") as lanes:
        watch = watching(w)
        settled = signaling_settle(watch, monkeypatch)
        playing = agents(w, lanes, holds={"f1": f1}, plays={"f1": BLOCKED}, slots=slots)

        outcomes = asyncio.run(lanes.supervise(stop, slots=slots, watch=watch))

    assert outcomes == [lane_blocked(w, "F", "f1"), lane_done(w, "N", "n1")]
    assert playing.driven == ["f1", "n1"]
    assert settled.is_set()
    assert watch.taken == {w.ids["f1"], w.ids["n1"]}
    assert (slots.acquired, slots.held, slots.waiting) == (2, 0, 0)


def test_a_base_exception_from_a_lane_leaves_the_watch_unsettled(monkeypatch):
    w = a_board(a_milestone("M", {"A": ["a1"]}))
    raised = Killed()
    stop = StopSignal()

    def a1() -> None:
        raise raised

    with recorded(w, "M") as lanes:
        watch = watching(w)
        settled = signaling_settle(watch, monkeypatch)
        agents(w, lanes, holds={"a1": a1})

        with pytest.raises(Killed) as caught:
            asyncio.run(lanes.supervise(stop, watch=watch))

    assert caught.value is raised
    assert not settled.is_set()
    assert stop.aborted is True
```

Notes for the engineer:
- In the slot-wait test the board drifts (`n2` added) while `N` waits for the slot and `F` is parked in `f1`'s hold;
  without the settle `N`'s pick of `n1` would answer `False` and `N` would end `stopped`. `F` escalates on the review
  that follows the hold, settles, releases its slot, and `N` then asks the settled watch, which answers `True` for
  `n1` (status `todo`).
- In the BaseException test `Killed` (from `tests.modules.runs.graph_works`, already imported) leaves `LaneService.run`
  untouched and is not a `LaneEscalated`, so `_settling` does not catch it; `supervise` aborts the stop and re-raises.
- If an `outcomes ==` assertion differs only by a `warnings` tuple on a stopped outcome, read the warning; do not
  loosen the assertion. Report it instead: the spec fixes those outcomes.

- [ ] **Step 2: Run the two tests, then prove the settle and its scope are what they test**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_supervise_service.py -k "asks_the_settled_watch or leaves_the_watch_unsettled"`
Expected: 2 PASSED.

Mutation A (do not commit): in `_settling` replace `            watch.settle()` with `            pass`.
Run the same command. Expected: `test_a_lane_waiting_for_a_slot_when_a_sibling_escalates...` FAILS (`N` ends
`stopped` at `n1`); `test_a_base_exception_from_a_lane_leaves_the_watch_unsettled` PASSES. Restore the line.

Mutation B (do not commit): in `_settling` replace `        except LaneEscalated:` with `        except BaseException:`.
Run the same command. Expected: `test_a_base_exception_from_a_lane_leaves_the_watch_unsettled` FAILS (`settled` is set). Restore the line.

Run: `git diff unlit/`
Expected: no output.

- [ ] **Step 3: Run the whole file, lint, measure the size**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_supervise_service.py`
Expected: every test PASSES.

Run: `uv run ruff check tests/modules/runs/application/services/test_supervise_service.py`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no findings.

Run: `git diff -M --numstat b6beae77 -- unlit tests` (`b6beae77` is the branch's last code commit before this card)
Expected: the two files' added plus deleted lines sum to at most about 300. If they pass 300, stop and report it (spec,
"Stop condition").

- [ ] **Step 4: Commit**

```bash
git add tests/modules/runs/application/services/test_supervise_service.py
git commit -m "test(runs): a slotted lane asks the settled watch and a BaseException settles nothing"
```

---

## Self-review against the spec

**Spec coverage**

| Spec requirement | Task |
|---|---|
| Signature: `watch: PlanWatchService | None = None`, last, imported from `plan_watch_service` | Task 1 Step 4 |
| With a watch 1: every lane gets the same watch (slotted, loop, loop after a stopped wait) | Task 1 (`test_every_lane_gets_the_watch`), Task 3 (slot wait) |
| With a watch 2: `LaneEscalated` settles on the lane's own thread, same exception to the graph | Task 1 Step 4 (`_settling`), Task 2 escalation tests, the shape of `_settling` (a `LaneEscalated` of any origin) |
| With a watch 3: nothing else settles (`LaneStopped`, tip, `BaseException`) | Task 3 (BaseException), Task 2 yield tests (watch.asked true means unsettled) |
| With a watch 4: a yield keeps only dependents from starting, no stop | Task 2 `test_a_lane_that_yields...` |
| With a watch 5: cards in hand end before `supervise` returns | Task 2 `test_a_card_in_hand_in_another_lane...` |
| With a watch 6: slot wait unchanged, watch asked only once slotted | Task 1 (no edit of `_slotted` and friends), Task 3 slot-wait test |
| Without a watch: as today | Task 1 `test_no_watch_is_as_before`, every existing test unchanged |
| Shape: partial gains `watch=watch`, one module-level wrapper, bare `raise`, no wrapper without a watch | Task 1 Step 4 |
| Docstrings: class and `supervise` | Task 1 Step 4 |
| The six tests of the spec | Task 1 (tests 1, 6), Task 2 (tests 2-5) |
| Helpers `Lanes.supervise(watch)`, `watching`, `signaling_settle`, `signaling_a_yield` | Task 1 Step 1, Task 2 Step 1 |
| Stop condition (graph runner, 300 lines) | Global Constraints, Task 3 Step 3 |
| Spec's Review Focus 2 and 4 | Task 3 (pinned); 1, 3, 5 argued in the plan's Review Focus (300-line limit) |

Deviations from the spec, each deliberate:
- `test_no_watch_is_as_before` parks `B` in `b1`'s hold until `a1`'s hold changed the board, because `added` `chdir`s
  and the spec's own helper rule says a change is made while every other lane with work is parked.
- `watching(w)` takes `REPO` for the root, the repository every `recorded` run of this file uses; it is built inside
  `with recorded(w, "M")` before any board change, as the spec asks.
- Spec test 5 says "the store does not hold `b2` `started` or `done`"; the plan checks it through the file's `marks`
  (every `started`/`done` subtask event of the run).

- Of the spec's five Review Focus lines (for the planner), two get a test (Task 3); the other three are argued in the
  plan's Review Focus. With all five as tests the card came to about 345 changed lines, over the 300 limit; the spec
  sets that limit as a stop condition, and the three left out run through the same `_settling` path the other tests pin.

**Placeholder scan:** no "TBD", no "similar to", every code step carries its code.

**Type consistency:** `supervise(..., watch: PlanWatchService | None = None)`, `_settling(lane: Callable[[], str],
watch: PlanWatchService) -> Callable[[], str]`, `watching(w: Wired) -> PlanWatchService`,
`signaling_settle(watch, monkeypatch) -> threading.Event`, `signaling_a_yield(watch, monkeypatch) -> threading.Event`
are named the same in every task.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text f670f9d8 -->
