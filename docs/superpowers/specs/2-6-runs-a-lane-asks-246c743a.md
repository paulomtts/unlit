# 2.6 runs: a lane asks the watch before each card

Card `246c743a`, plan card 3.6 (`docs/live-board-3-spec:docs/superpowers/plans/2026-12-28-live-board-3.md`,
`### Card 3.6`). Plan-Key `live-board-3/lane-watch`. About 240 counted lines, code and tests together.

**Goal:** a lane stops before its next card when the board has changed, and never touches the card in hand.

## Inherited constraints

From the design `docs/superpowers/specs/2026-12-28-live-board-3-design.md` (branch `docs/live-board-3-spec`):

- `R-INHAND` (requirements table, line 213): a card in hand is never stopped, paused or restarted because the board
  changed.
- `R-CANCEL` (line 210): a subtask or story that is `canceled` or `archived` before it starts is never driven. This card
  delivers the lane's half: a pick that answers `False` means the card is not started.
- `R-SCOPE` (line 227): every milestone run has the feature. This card only gives the lane the ability; the supervisor
  hands it the watch (card 2.8).
- Section 4, "The model" (lines 303-327): a subtask is *in hand* from the moment its lane starts it until its walk
  returns; nothing in hand is interrupted. *A pick* is the moment a lane, right before it starts a subtask, compares
  the board with the plan.
- Section 6.2, `S/story_recorder_service.py` (lines 545-546): `yielded(subtask_id) -> LaneOutcome`, the `stopped`
  outcome before that subtask; writes nothing.
- Section 6.2, `S/lane_service.py` (lines 548-552): before each subtask, the stop check, then `watch.pick(subtask.id)`,
  then the card read. On `False`: `LaneStopped(recorder.yielded(subtask.id))`, the stop not triggered, nothing read,
  written or driven. The mark repair at the lane's end runs as for any `LaneStopped`.
- `PlanWatchService` exists (`unlit/modules/runs/application/services/plan_watch_service.py`), built by card 2.4/2.5:
  `pick(subtask_id) -> bool`, `asked`, `taken`; a `BoardError` of its read propagates unchanged.

Where this card differs from the plan or the design, the card is right.

## Behavior

### `StoryRecorderService.yielded(self, subtask_id: str) -> LaneOutcome`

- Answers a `LaneOutcome` with `kind="stopped"`, `subtask=subtask_id`, `before_phase=None`, `failed_phase=None`,
  `detail=None`, and the recorder's running state as for any other outcome: `story`, `level`, `primary=False`,
  `completed` (the subtasks `subtask_done` counted so far, in order), `warnings` (kept so far, in order) and `base`
  (once `base_built` gave one).
- Writes nothing: no story row, no subtask row. The story's row stays as it is (normally `started`), because the story
  goes on after the replan.
- Never raises for an unknown `subtask_id` (it looks nothing up), and changes none of the recorder's state.
- The class docstring names `yielded` among the calls that write nothing.

### `LaneService.run(..., watch: PlanWatchService | None = None)`

`watch` is a new keyword-only argument, the last one.

Before each remaining subtask, in this order:

1. A stop already triggered raises `LaneStopped(recorder.stopped(subtask.id, None))`, exactly as today. The watch is
   not asked.
2. With a watch: `watch.pick(subtask.id)`. On `False` the lane raises `LaneStopped(recorder.yielded(subtask.id))`:
   - the stop is not triggered;
   - for that subtask nothing is read from the board (neither its card nor its story's card), nothing is recorded
     (no subtask row, no story row), nothing is driven, no checkpoint is read, no notice is written, no comment is
     posted;
   - the mark repair at the lane's end runs, as for any `LaneStopped`; its warnings are appended to the outcome.
3. The card and its story's card are read, and the subtask goes on as today.

A `BoardError` raised by the pick ends the lane as a `BoardError` of the card read does today: the stop is triggered
for the story, the planned row of that subtask is written `escalated`, the story row `escalated`, and `LaneEscalated`
is raised with that subtask, no phase, the detail `BoardError: <message>`, chained from the error, the mark repair's
warnings appended. No comment is posted.

A subtask that has started (its walk under `driver.drive`) is never seen by the watch: the watch is asked only before
the card is read, so the walk gets its card's text once and runs to its end whatever the board says.

The merged base (`_build_base`) does not ask the watch: that is card 2.7.

Without a watch (`watch=None`, the default) the lane does exactly what it does today: no board read more, no write more,
no outcome changed.

The docstring of `run` states the new argument: before each subtask, after the stop check and before the card is read,
a given watch is asked; its `False` raises `LaneStopped` at that subtask with the yielded outcome, nothing read,
written, driven or posted for it and the stop not triggered; a `BoardError` of the pick is handled as any other error
in hand.

### Stop condition

If the change would make a card in hand know the watch (the driver, the walk or `drive` taking it), stop and say so.
This design does not need it: the pick is in `_run_subtask` before the card read.

## Out of scope

- The merged base asking `watch.pick(None)` and being built only before the story's first card: card 2.7.
- The supervisor handing the watch to lanes, and `watch.settle()` on `LaneEscalated`: card 2.8.
- `BaseOnlyLaneService` (asks no watch, design 6.2 line 551), `ReplanService`, the engine, the CLI.
- No caller passes `watch` yet (`supervise_service.py`, `base_only_lane_service.py`, `bootstrap/app.py` are not
  touched).
- Nothing stored changes shape: no new field, table, event kind, run status, command, option or exit code.

## Files

- Modify `unlit/modules/runs/application/services/story_recorder_service.py`: `yielded`, class docstring.
- Modify `unlit/modules/runs/application/services/lane_service.py`: `run(..., watch=None)`, passed on to
  `_run_subtask`; the pick between the stop check and `self._board.show(subtask.id, ...)`; the `run` docstring. Import
  `PlanWatchService` from `unlit.modules.runs.application.services.plan_watch_service` (for the annotation only; the
  lane never builds one).
- Modify `tests/modules/runs/application/services/test_story_recorder_service.py`.
- Modify `tests/modules/runs/application/services/test_lane_service.py`: `HeldLane.run` gets
  `watch: PlanWatchService | None = None` and passes `watch=watch`; a helper `watching(lane)` (or similar) answers a
  real `PlanWatchService(w.app.ports.runs.board, w.repository, w.app.ports.runs.board.tree(w.ids["M"],
  repo_dir=w.repository))`, built inside `with held_lane(w) as lane` and before `lane.run`, so it holds the board as
  the plan was made.

No new file.

## Tests

All tests run real code wired as `bootstrap/` wires it (`wired`, `held_lane`), the real board and the real store; only
the agent (`CallingAgent`) and the clock (`CallingClock`) are faked. The board is changed through the program's own
commands (`added`, `marked`, `retitled`, `deleted` from `tests/modules/runs/application/wired.py`), from
`playing(w, calls={launch_at("s1", <phase>): ...})`, so the change happens while `s1` is in hand. No sleep, no wall
clock.

### Service tier, `tests/modules/runs/application/services/test_lane_service.py`

Tier: service. The behavior is the lane's order of steps over a real board and store; only `held_lane` gives a lane
wired as the engine builds it.

Board for all: `a_board()` (`M`, story `S`, `s1`, `s2` blocked by `s1`).

1. `test_a_lane_whose_board_changed_stops_before_its_next_card`
   - Arrange: during `s1`'s `implement` launch, a new subtask `s3` is added under `S` (`added(w, [CardSeed("s3",
     parent=S)])`): pending-work drift. Run with the watch.
   - Assert: `LaneStopped` is raised; its outcome equals `outcome(w, "stopped", "s2", completed=["s1"])`,
     `before_phase is None`; `lane.written() == [*STARTED, *walked("s1", "done")]` (no `(S, "stopped")`, no row for
     `s2`); `lane.stored() == {S: "started", "s1": "done", "s2": "pending"}`; `launched(w, agent) == phases("s1")`;
     `stop.triggered is False`; `finished` unchanged; only `s1`'s done comment is posted (`posted(w)`), none on `s2` or
     `S`; `watch.asked is True`; `watch.taken == {w.ids["s1"]}`.

2. `test_the_watch_is_asked_after_the_stop_and_before_the_card_is_read`
   - Part a, after the stop: the board drifted during `s1` (as in test 1) and the stop is triggered between `s1` and
     `s2` by `CallingClock(partial(stop.trigger, OTHER_STORY))` (as in
     `test_a_lane_between_subtasks_sees_the_stop_and_never_drives_the_next`). Assert the stop's outcome, not the
     yielded one: `lane.written()` ends with `(S, "stopped")`, `stop.primary == OTHER_STORY`, and `watch.asked is
     False` (a pick on a drifted board would have made it true), `watch.taken == {w.ids["s1"]}`.
   - Part b, before the card read: during `s1`, `s2` itself is deleted (`deleted(w, "s2")`). A card read first would
     raise `BoardError` and escalate the lane; the pick first answers `False`. Assert `LaneStopped` (not
     `LaneEscalated`) with `kind == "stopped"`, `subtask == w.ids["s2"]`, `before_phase is None`, `completed ==
     (w.ids["s1"],)`; `stop.triggered is False`; `launched == phases("s1")`. The outcome's warnings are not asserted
     beyond this (they carry whatever the end-of-lane repair says about a deleted card).
   - Two cases of one test, parametrized or as two arrangements; one test name as the card gives.

3. `test_a_card_in_hand_is_driven_to_its_end_whatever_the_board_says`
   - Arrange: the board changes before several launches of `s1`: at `implement` a subtask `s3` is added under `S`; at
     `review` `s1` is retitled and `s2` is marked `canceled`. Run with the watch.
   - Assert: `launched(w, agent) == phases("s1")` (every phase of `s1`, none skipped or repeated); `s1`'s rows are
     `walked("s1", "done")` with no `stopped` or `escalated` row of `s1`; `lane.stored()["s1"] == "done"`; `s1`'s done
     comment is posted; the lane then stops before `s2` (`LaneStopped`, subtask `s2`); `s2` is never launched.

4. `test_a_lane_with_no_watch_reads_nothing_more_than_before`
   - Arrange: the same drift as test 1 during `s1`; run with no watch (`lane.run(stop, finished)`).
   - Assert: exactly what `test_a_clean_lane_drives_each_subtask_in_order_and_answers_its_tip` asserts on the lane:
     the tip is `s2`'s branch; `lane.written() == [*STARTED, *walked("s1", "done"), ("s2", "started"),
     *walked("s2", "done"), (S, "done")]`; `launched == [*phases("s1"), *phases("s2")]`; `finished[w.ids[S]] ==
     outcome(w, "done", completed=["s1", "s2"])`; `stop.triggered is False`. The change on the board does not stop a
     lane that was handed no watch.

5. `test_a_board_error_of_the_pick_ends_the_lane_as_one_of_the_card_read` (Review Focus 1)
   - Arrange: during `s1`, the milestone `M` is deleted with its cards (`deleted(w, "M")`), so the pick's
     `board.tree` raises `BoardError`.
   - Assert: `LaneEscalated`; outcome `kind == "escalated"`, `subtask == w.ids["s2"]`, `failed_phase is None`,
     `detail` starts with `"BoardError: "`; `caught.value.__cause__` is a `BoardError`; `lane.written()` ends with
     `("s2", "escalated"), (S, "escalated")` and holds no `("s2", "started")`; `stop.triggered is True`, `stop.primary
     == w.ids[S]`; `launched == phases("s1")`.

### Service tier, `tests/modules/runs/application/services/test_story_recorder_service.py`

Tier: service. The recorder writes through the real `RunRecords`; whether it wrote is read back from the store.

6. `test_yielded_writes_nothing_and_keeps_what_was_completed`
   - Arrange with the file's `held`/`a_recorder(w)`: `started(subtask_id="s1", first=True)`, `subtask_done("s1",
     ...)`, `add_warnings(["w1"])`, then take `mark(w)`; call `yielded("s2")`.
   - Assert: `rows_since(w, <mark>) == []` (no row written); the outcome is `kind="stopped"`, `subtask="s2"`,
     `before_phase=None`, `failed_phase=None`, `detail=None`, `completed=("s1",)`, `warnings=("w1",)`, with the
     recorder's `story` and `level`, `primary=False`; the story row in the store is still `started`.

## Review Focus (for the planner)

1. A `BoardError` from the pick (milestone gone, board unreadable): ends as an error in hand at that subtask, not as a
   stop and not as an uncaught error. Test 5.
2. The subtask the pick names was deleted: the lane stops, it does not escalate on the card read. Test 2 part b.
3. A stop triggered and a drifted board at once: the stop wins and the watch is not asked (`asked` stays false), so a
   later replan is not owed for a lane that was stopped anyway. Test 2 part a.
4. The yielded outcome must leave the story row `started`, not `stopped`, or a later report would show the story
   stopped though it goes on. Tests 1 and 6.
5. A card's own changes while it is in hand (retitle, cancel of a sibling, new card) never cut or restart its walk.
   Test 3.

## Gates

Run in a step only:

- `uv run pytest -q tests/modules/runs/application/services/test_story_recorder_service.py tests/modules/runs/application/services/test_lane_service.py`
- `uv run ruff check`
- `uv run xarch check --strict`

The verify step runs `uv run pytest -q -n 4`. No `#` comments; docstrings state the contract only; no edit of an
existing assertion; nothing added to `tests/fakes/`. Stay under 300 changed lines (`git diff -M --numstat`); if it
would pass, split the tests of `test_lane_service.py` from the code and recorder test, and say so.
