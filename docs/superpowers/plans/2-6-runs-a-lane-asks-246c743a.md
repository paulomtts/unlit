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

---

# 2.6 runs: a lane asks the watch before each card — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** a lane given a `PlanWatchService` asks it before each subtask (after the stop check, before the card read) and stops with a write-nothing `stopped` outcome when the board drifted, never touching the card in hand.

**Architecture:** `StoryRecorderService` gains `yielded(subtask_id)`, the `stopped` outcome built from the recorder's running state with no write. `LaneService.run` gains a last keyword-only `watch: PlanWatchService | None = None`, handed on to `_run_subtask`, which calls `watch.pick(subtask.id)` between `if stop.triggered` and `self._board.show(...)`. A `False` raises `LaneStopped(recorder.yielded(subtask.id))`; a `BoardError` of the pick falls into the lane's existing `except Exception` arm with `current` already set to that subtask, so it escalates exactly like a failed card read. No caller passes `watch` yet.

**Tech Stack:** Python 3, pytest, ruff, xarch; the real board and run store wired as `bootstrap/` wires them (`tests/modules/runs/application/wired.py`).

**Spec:** `docs/superpowers/specs/2-6-runs-a-lane-asks-246c743a.md` (prepended above).

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (tool directives like `# noqa` stay); the `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only: no history, no implementation, no comparison with `am`.
- No edit of an existing assertion; nothing added to `tests/fakes/`; never loosen a guard, gate or test.
- Tests run real code (`wired`, `held_lane`, real board, real store); only the agent (`CallingAgent`) and the clock (`CallingClock`) are faked. Board changes go through `added`, `marked`, `retitled`, `deleted` of `tests/modules/runs/application/wired.py`. No sleep, no wall clock.
- Temporary files only through `tempfile` / `tmp_path`.
- Nothing stored changes shape: no new field, table, event kind, run status, command, option or exit code.
- `supervise_service.py`, `base_only_lane_service.py`, `bootstrap/app.py` and `_build_base` are not touched; `_build_base` does not ask the watch.
- Stay under 300 changed lines (`git diff -M --numstat`); if it would pass, split the tests of `test_lane_service.py` from the code and recorder test, and say so.
- Stop condition: if the change would make a card in hand know the watch (the driver, the walk or `drive` taking it), stop and say so.
- Step limit: never run the whole suite or whole folders in a step; run only the two named test files, `uv run ruff check` and `uv run xarch check --strict`. The verify step runs `uv run pytest -q -n 4`.

## Review Focus

1. A `BoardError` from the pick (milestone gone, board unreadable) ends as an error in hand at that subtask (`LaneEscalated`, planned row `escalated`, stop triggered), not as a stop and not uncaught. Pinned by Task 2, `test_a_board_error_of_the_pick_ends_the_lane_as_one_of_the_card_read`.
2. The subtask the pick names was deleted: the lane stops (`LaneStopped`), it does not escalate on the card read. Pinned by Task 2, `test_the_watch_is_asked_after_the_stop_and_before_the_card_is_read[before the card read]`.
3. A stop triggered and a drifted board at once: the stop wins and the watch is not asked (`asked` stays false), so no replan is owed for a lane stopped anyway. Pinned by Task 2, `test_the_watch_is_asked_after_the_stop_and_before_the_card_is_read[after the stop]`.
4. The yielded outcome leaves the story row `started`, not `stopped`, or a report would show the story stopped though it goes on. Pinned by Task 1, `test_yielded_writes_nothing_and_keeps_what_was_completed`, and Task 2, `test_a_lane_whose_board_changed_stops_before_its_next_card` (`lane.stored()[S] == "started"`).
5. A card's own changes while it is in hand (retitle, cancel of a sibling, a new card) never cut or restart its walk. Pinned by Task 2, `test_a_card_in_hand_is_driven_to_its_end_whatever_the_board_says`.

---

## File Structure

- Modify `unlit/modules/runs/application/services/story_recorder_service.py`: new method `yielded`; class docstring names it among the calls that write nothing.
- Modify `unlit/modules/runs/application/services/lane_service.py`: import `PlanWatchService`; `run(..., watch=None)` and its docstring; `_run_subtask(..., watch)` with the pick.
- Modify `tests/modules/runs/application/services/test_story_recorder_service.py`: one new test.
- Modify `tests/modules/runs/application/services/test_lane_service.py`: imports, `HeldLane.run` takes `watch`, four helpers, five new tests appended at the end of the file.

No new file.

---

### Task 1: `StoryRecorderService.yielded` — the stopped outcome that writes nothing

**Files:**
- Modify: `unlit/modules/runs/application/services/story_recorder_service.py` (class docstring lines 10-25; new method after `escalated`, before `base_built`, around line 112)
- Test: `tests/modules/runs/application/services/test_story_recorder_service.py` (append at the end of the file)

**Interfaces:**
- Consumes: the existing `StoryRecorderService._outcome(kind, subtask, *, failed_phase=None, detail=None, before_phase=None) -> LaneOutcome`.
- Produces: `StoryRecorderService.yielded(self, subtask_id: str) -> LaneOutcome` — a `LaneOutcome(kind="stopped", subtask=subtask_id, before_phase=None, failed_phase=None, detail=None, primary=False, ...)` with the recorder's `story`, `level`, `completed`, `warnings`, `base`; writes nothing, looks nothing up, raises nothing, changes no recorder state. Task 2 calls it.

- [ ] **Step 1: Write the failing test**

Append to `tests/modules/runs/application/services/test_story_recorder_service.py` (all names used — `a_recorder`, `mark`, `rows_since`, `with_status`, `FIRST`, `SECOND`, `UNPLANNED`, `STORY`, `LEVEL`, `LaneOutcome`, `RootPlan` — already exist or are imported in that file):

```python
def test_yielded_writes_nothing_and_keeps_what_was_completed(held):
    recorder, before, story, _ = a_recorder(held)
    recorder.started(subtask_id=FIRST, first=True)
    recorder.subtask_done(FIRST, "m3/t1")
    recorder.add_warnings(["w1"])
    base = RootPlan(kind="merged", branch="m3/s1-base", blockers=("a",))
    recorder.base_built(base)
    since = mark(held)

    outcome = recorder.yielded(SECOND)
    unknown = recorder.yielded(UNPLANNED)

    assert (rows_since(held, since), outcome) == ([], LaneOutcome(
        kind="stopped", story=STORY, level=LEVEL, subtask=SECOND, failed_phase=None, detail=None, before_phase=None,
        completed=(FIRST,), warnings=("w1",), primary=False, base=base,
    ))
    assert unknown == LaneOutcome(
        kind="stopped", story=STORY, level=LEVEL, subtask=UNPLANNED, completed=(FIRST,), warnings=("w1",), base=base,
    )
    assert [row for row in rows_since(held, before) if row[0] == "record_story"] == [
        ("record_story", with_status(story, "started")),
    ]
    assert (recorder.done().completed, recorder.done().warnings) == ((FIRST,), ("w1",))
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest -q tests/modules/runs/application/services/test_story_recorder_service.py::test_yielded_writes_nothing_and_keeps_what_was_completed`
Expected: FAIL with `AttributeError: 'StoryRecorderService' object has no attribute 'yielded'`.

- [ ] **Step 3: Write minimal implementation**

In `unlit/modules/runs/application/services/story_recorder_service.py`, add this method right after `escalated` (before `base_built`):

```python
    def yielded(self, subtask_id: str) -> LaneOutcome:
        """Answer the `stopped` outcome before `subtask_id`, with no phase. Writes nothing, raises nothing for any
        `subtask_id` and changes none of the recorder's state."""
        return self._outcome("stopped", subtask_id)
```

In the class docstring, replace the paragraph

```
    It holds the lane's running state: the subtasks completed so far, in the order `subtask_done` was called, the
    warnings in arrival order, and the merged base once `base_built` gives it. Every outcome has `story=story_id`,
    `level=level` and `primary=False`, and holds that state as tuples taken when the outcome is built; a later call
    never changes an outcome already returned. The recorder never triggers a stop and raises no lane exception.
```

with

```
    It holds the lane's running state: the subtasks completed so far, in the order `subtask_done` was called, the
    warnings in arrival order, and the merged base once `base_built` gives it. Every outcome has `story=story_id`,
    `level=level` and `primary=False`, and holds that state as tuples taken when the outcome is built; a later call
    never changes an outcome already returned. `yielded`, `base_built` and `add_warnings` write nothing. The recorder
    never triggers a stop and raises no lane exception.
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest -q tests/modules/runs/application/services/test_story_recorder_service.py`
Expected: PASS (all tests of the file).

- [ ] **Step 5: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/services/story_recorder_service.py tests/modules/runs/application/services/test_story_recorder_service.py
git commit -m "feat(runs): a story recorder yields a stopped outcome that writes nothing"
```

(If the repository's hooks want a `Plan-Hash` trailer on the card branch, add the trailer the run gave the plan.)

---

### Task 2: `LaneService.run(..., watch=None)` — the pick before each card

**Files:**
- Modify: `unlit/modules/runs/application/services/lane_service.py` (imports near line 19-23; `run` signature lines 70-81 and docstring lines 82-133; the `_run_subtask` call at lines 157-160; `_run_subtask` lines 222-240)
- Test: `tests/modules/runs/application/services/test_lane_service.py` (import line 18; `HeldLane.run` lines 102-108; new helpers and tests appended at the end of the file)

**Interfaces:**
- Consumes: `StoryRecorderService.yielded(subtask_id: str) -> LaneOutcome` (Task 1); `PlanWatchService(board: RunsBoard, root: Path, milestone: CardNode, built: Collection[str] = ())`, `PlanWatchService.pick(subtask_id: str | None) -> bool`, `.asked -> bool`, `.taken -> frozenset[str]` (existing, `unlit/modules/runs/application/services/plan_watch_service.py`); test helpers `added(w, cards)`, `marked(w, title, status)`, `retitled(w, title, new)`, `deleted(w, title)` (existing, `tests/modules/runs/application/wired.py`); in `test_lane_service.py`: `a_board`, `playing`, `launch_at`, `held_lane`, `CallingClock`, `launched`, `phases`, `walked`, `outcome`, `subtasks_of`, `posted`, `done_comment`, `STARTED`, `S`, `OTHER_STORY`, `OTHERS_OUTCOME`.
- Produces: `LaneService.run(story, *, plan, repo_dir, commands, allow_no_verification, task_digest, stop, finished, watch: PlanWatchService | None = None) -> str`. Card 2.8 (the supervisor) will pass `watch`.

- [ ] **Step 1: Give the test lane a watch and add the helpers**

In `tests/modules/runs/application/services/test_lane_service.py`:

Replace the import line

```python
from tests.modules.runs.application.wired import SPREAD_UUIDS, TASK_PHASES, CardSeed, Wired, git, wired
```

with

```python
from tests.modules.runs.application.wired import (
    SPREAD_UUIDS,
    TASK_PHASES,
    CardSeed,
    Wired,
    added,
    deleted,
    git,
    marked,
    retitled,
    wired,
)
```

and right after

```python
from unlit.modules.runs.application.services.lane_service import LaneService
```

add

```python
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
```

Replace `HeldLane.run`:

```python
    def run(self, stop: StopSignal, finished: dict[str, LaneOutcome], story: str = S) -> str:
        """Run the lane of the story titled `story`."""
        [planned] = [each for each in self.plan.stories if each.id == self.w.ids[story]]
        return self.service.run(
            planned, plan=self.plan, repo_dir=self.w.repository, commands=list(VERIFIED), allow_no_verification=False,
            task_digest=self.digest, stop=stop, finished=finished,
        )
```

with

```python
    def run(
        self, stop: StopSignal, finished: dict[str, LaneOutcome], story: str = S, watch: PlanWatchService | None = None,
    ) -> str:
        """Run the lane of the story titled `story`, handing it `watch`."""
        [planned] = [each for each in self.plan.stories if each.id == self.w.ids[story]]
        return self.service.run(
            planned, plan=self.plan, repo_dir=self.w.repository, commands=list(VERIFIED), allow_no_verification=False,
            task_digest=self.digest, stop=stop, finished=finished, watch=watch,
        )
```

Append at the end of the file:

```python
def watching(lane: HeldLane) -> PlanWatchService:
    """A watch over the real board of `lane`, holding `M` as the board gives it now, as the plan of `lane` was made."""
    board = lane.w.app.ports.runs.board
    return PlanWatchService(board, lane.w.repository, board.tree(lane.w.ids["M"], repo_dir=lane.w.repository))


def with_s3(w: Wired) -> None:
    """A subtask `s3` added under `S`: pending work the plan does not hold."""
    added(w, [CardSeed("s3", parent=S)])


def without_s2(w: Wired) -> None:
    """The card `s2` deleted from the board."""
    deleted(w, "s2")


def renamed_s1_and_canceled_s2(w: Wired) -> None:
    """The card `s1` retitled and the card `s2` marked `canceled`."""
    retitled(w, "s1", "s1 renamed")
    marked(w, "s2", "canceled")
```

- [ ] **Step 2: Write the failing test**

Append at the end of `tests/modules/runs/application/services/test_lane_service.py`:

```python
def test_a_lane_whose_board_changed_stops_before_its_next_card():
    w = a_board()
    agent = playing(w, calls={launch_at("s1", "implement"): partial(with_s3, w)})
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        watch = watching(lane)
        with pytest.raises(LaneStopped) as caught:
            lane.run(stop, finished, watch=watch)

    assert caught.value.outcome == outcome(w, "stopped", "s2", completed=["s1"])
    assert caught.value.outcome.before_phase is None
    assert lane.written() == [*STARTED, *walked("s1", "done")]
    assert lane.stored() == {S: "started", "s1": "done", "s2": "pending"}
    assert launched(w, agent) == phases("s1")
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}
    assert posted(w) == {"s1": [done_comment(lane, "s1")]}
    assert (watch.asked, watch.taken) == (True, frozenset({w.ids["s1"]}))
```

- [ ] **Step 3: Run test to verify it fails**

Run: `uv run pytest -q tests/modules/runs/application/services/test_lane_service.py::test_a_lane_whose_board_changed_stops_before_its_next_card`
Expected: FAIL with `TypeError: LaneService.run() got an unexpected keyword argument 'watch'`.

- [ ] **Step 4: Write minimal implementation**

In `unlit/modules/runs/application/services/lane_service.py`:

Add the import after the `MarkRepairService` import:

```python
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
```

Change the end of the `run` signature from

```python
        stop: StopSignal,
        finished: dict[str, LaneOutcome],
    ) -> str:
        """Run the lane of `story` under `plan` and answer the branch its stack ends on.
```

to

```python
        stop: StopSignal,
        finished: dict[str, LaneOutcome],
        watch: PlanWatchService | None = None,
    ) -> str:
        """Run the lane of `story` under `plan` and answer the branch its stack ends on.
```

In the `run` docstring, replace

```
        Before the base and before each subtask, a stop already triggered raises `LaneStopped` at that subtask (the
        first remaining one, for the base), nothing more built, read or driven and the stop not triggered again. For
        each remaining subtask in order, its card and its story's card are read from `board`, the subtask is recorded
```

with

```
        Before the base and before each subtask, a stop already triggered raises `LaneStopped` at that subtask (the
        first remaining one, for the base), nothing more built, read or driven and the stop not triggered again. Then,
        before each subtask and before any card is read, a given `watch` is asked `pick` with the subtask's id; the base
        never asks it, a lane given no `watch` reads nothing more, and a subtask once driven is never shown to it. A
        `False` raises `LaneStopped` at that subtask with the outcome `yielded` answers, no phase, nothing read,
        recorded, driven or posted for it and the stop not triggered; a `BoardError` of the pick is handled as any
        other error in hand at that subtask. For
        each remaining subtask in order, its card and its story's card are read from `board`, the subtask is recorded
```

Change the `_run_subtask` call in `run` from

```python
                    done = self._run_subtask(
                        recorder, story.id, subtask, position == 0, plan=plan, repo_dir=repo_dir, commands=suite,
                        allow_no_verification=allow_no_verification, task_digest=task_digest, stop=stop,
                    )
```

to

```python
                    done = self._run_subtask(
                        recorder, story.id, subtask, position == 0, plan=plan, repo_dir=repo_dir, commands=suite,
                        allow_no_verification=allow_no_verification, task_digest=task_digest, stop=stop, watch=watch,
                    )
```

Change the head of `_run_subtask` from

```python
        task_digest: str,
        stop: StopSignal,
    ) -> Comment:
        if stop.triggered:
            raise LaneStopped(recorder.stopped(subtask.id, None))
        card = self._board.show(subtask.id, repo_dir=repo_dir)
```

to

```python
        task_digest: str,
        stop: StopSignal,
        watch: PlanWatchService | None,
    ) -> Comment:
        if stop.triggered:
            raise LaneStopped(recorder.stopped(subtask.id, None))
        if watch is not None and not watch.pick(subtask.id):
            raise LaneStopped(recorder.yielded(subtask.id))
        card = self._board.show(subtask.id, repo_dir=repo_dir)
```

Do not pass `watch` to `self._driver.drive`, `_build_base` or `self._base_only.run`.

- [ ] **Step 5: Run test to verify it passes**

Run: `uv run pytest -q tests/modules/runs/application/services/test_lane_service.py::test_a_lane_whose_board_changed_stops_before_its_next_card`
Expected: PASS.

- [ ] **Step 6: Add the tests that pin the order, the card in hand, no watch and a board error**

These pin behavior the implementation of Step 4 already gives; they must pass on the first run. A failure here is a defect of Step 4 (or of an assumption below), not of the test: diagnose it, do not loosen the assertion.

Append at the end of `tests/modules/runs/application/services/test_lane_service.py`:

```python
@pytest.mark.parametrize("change, stopping, tail, triggered, asked", [
    pytest.param(with_s3, True, [(S, "stopped")], (True, OTHER_STORY), False, id="after the stop"),
    pytest.param(without_s2, False, [], (False, None), True, id="before the card read"),
])
def test_the_watch_is_asked_after_the_stop_and_before_the_card_is_read(change, stopping, tail, triggered, asked):
    w = a_board()
    agent = playing(w, calls={launch_at("s1", "implement"): partial(change, w)})
    stop = StopSignal()
    clock = CallingClock(partial(stop.trigger, OTHER_STORY)) if stopping else None

    with held_lane(w, clock=clock) as lane:
        watch = watching(lane)
        with pytest.raises(LaneStopped) as caught:
            lane.run(stop, {}, watch=watch)

    ended = caught.value.outcome
    assert (ended.kind, ended.subtask, ended.before_phase, ended.completed) == (
        "stopped", w.ids["s2"], None, (w.ids["s1"],),
    )
    assert lane.written() == [*STARTED, *walked("s1", "done"), *tail]
    assert (stop.triggered, stop.primary) == triggered
    assert launched(w, agent) == phases("s1")
    assert (watch.asked, watch.taken) == (asked, frozenset({w.ids["s1"]}))


def test_a_card_in_hand_is_driven_to_its_end_whatever_the_board_says():
    w = a_board()
    agent = playing(w, calls={
        launch_at("s1", "implement"): partial(with_s3, w),
        launch_at("s1", "review"): partial(renamed_s1_and_canceled_s2, w),
    })

    with held_lane(w) as lane:
        watch = watching(lane)
        with pytest.raises(LaneStopped) as caught:
            lane.run(StopSignal(), {}, watch=watch)

    assert launched(w, agent) == phases("s1")
    assert lane.written() == [*STARTED, *walked("s1", "done")]
    assert lane.stored()["s1"] == "done"
    assert posted(w)["s1"] == [done_comment(lane, "s1")]
    assert (caught.value.outcome.kind, caught.value.outcome.subtask) == ("stopped", w.ids["s2"])


def test_a_lane_with_no_watch_reads_nothing_more_than_before():
    w = a_board()
    agent = playing(w, calls={launch_at("s1", "implement"): partial(with_s3, w)})
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        tip = lane.run(stop, finished)

    assert tip == subtasks_of(w, lane.plan)["s2"].branch
    assert lane.written() == [
        *STARTED, *walked("s1", "done"), ("s2", "started"), *walked("s2", "done"), (S, "done"),
    ]
    assert launched(w, agent) == [*phases("s1"), *phases("s2")]
    assert finished == {OTHER_STORY: OTHERS_OUTCOME, w.ids[S]: outcome(w, "done", completed=["s1", "s2"])}
    assert (stop.triggered, stop.primary) == (False, None)


def test_a_board_error_of_the_pick_ends_the_lane_as_one_of_the_card_read():
    w = a_board()
    agent = playing(w, calls={launch_at("s1", "implement"): partial(deleted, w, "M")})
    stop = StopSignal()

    with held_lane(w) as lane:
        watch = watching(lane)
        with pytest.raises(LaneEscalated) as caught:
            lane.run(stop, {}, watch=watch)

    ended = caught.value.outcome
    written = lane.written()
    assert (ended.kind, ended.subtask, ended.failed_phase) == ("escalated", w.ids["s2"], None)
    assert str(ended.detail).startswith("BoardError: ")
    assert isinstance(caught.value.__cause__, BoardError)
    assert written[-2:] == [("s2", "escalated"), (S, "escalated")]
    assert ("s2", "started") not in written
    assert (stop.triggered, stop.primary) == (True, w.ids[S])
    assert launched(w, agent) == phases("s1")
```

Notes for the engineer, so a red test is read correctly:
- `launch_at("s1", "implement")` is the index of `s1`'s `implement` launch; `CallingAgent` runs the call before playing that launch, so the board changes while `s1` is in hand and after the pick of `s1` took it.
- `CallingClock` is the comment poster's clock: it is read when `s1`'s done comment is queued, which is after `s1` is recorded `done` and before `s2`'s stop check. That is how the "after the stop" case triggers the stop between the two subtasks (as `test_a_lane_between_subtasks_sees_the_stop_and_never_drives_the_next` does).
- In the board-error test the walk's own board marks (`mark_in_progress`, `mark_done`) are `best_effort` steps of the bundled workflow (`unlit/modules/workflow/application/logic/bundled_workflows.py`), and a board refusal of `s1`'s done comment is a warning; so `s1` still walks to `done` with `M` gone, and the first hard board read is the pick of `s2` (`board.tree` of the deleted milestone raises `BoardError`). `posted(w)` is not asserted there because the cards are gone.
- The outcome warnings of the "before the card read" case and of the card-in-hand test are deliberately not asserted (they carry whatever the end-of-lane mark repair says about a deleted or canceled card).

- [ ] **Step 7: Run the two test files**

Run: `uv run pytest -q tests/modules/runs/application/services/test_story_recorder_service.py tests/modules/runs/application/services/test_lane_service.py`
Expected: PASS (every existing test unchanged and green, plus the six new ones; the parametrized one counts twice).

- [ ] **Step 8: Lint, architecture and size**

Run: `uv run ruff check && uv run xarch check --strict && git diff -M --numstat`
Expected: ruff and xarch clean; the added plus deleted lines of the four files (Tasks 1 and 2 together, against the card's base) under 300. If they pass 300, move the five lane tests and the helpers of Step 1 into a follow-up card and say so in the result note.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/runs/application/services/lane_service.py tests/modules/runs/application/services/test_lane_service.py
git commit -m "feat(runs): a lane asks the watch before each card and stops when the board changed"
```

(If the repository's hooks want a `Plan-Hash` trailer on the card branch, add the trailer the run gave the plan.)

---

## Self-review against the spec

**Spec coverage**
- `yielded` contract (kind, subtask, phases `None`, running state, writes nothing, no lookup, no state change, class docstring): Task 1 Steps 1 and 3.
- `run(..., watch=None)` last keyword-only argument, handed to `_run_subtask`: Task 2 Step 4.
- Order stop check → pick → card read: Task 2 Step 4; pinned by test 2 (both cases).
- `False`: `LaneStopped(recorder.yielded(...))`, stop not triggered, nothing read/recorded/driven/posted, no checkpoint read or notice (the pick precedes `_open_checkpoint` and `_unless_stale`): Task 2 Step 4; tests 1, 2, 3.
- Mark repair runs and appends its warnings: unchanged outer `except (LaneEscalated, LaneStopped)` arm; test 1 asserts the full outcome (no repair warning expected there).
- `BoardError` of the pick → escalated planned row, story row escalated, stop triggered for the story, detail `BoardError: ...`, chained, no comment: existing `except Exception` arm with `current` set; test 5.
- A started subtask never sees the watch: `watch` is not passed to `drive`; test 3.
- `_build_base` does not ask: Step 4 leaves it untouched.
- `watch=None` behaves exactly as today: test 4.
- `run` docstring states the new argument: Task 2 Step 4.
- Imports `PlanWatchService` for the annotation only: Task 2 Step 4.
- Tests 1-6 of the spec: Task 2 Steps 2 and 6 (tests 1-5), Task 1 Step 1 (test 6). Test 2 is one test name with two parametrized cases.

**Placeholders:** none; every code step carries the code.

**Type consistency:** `yielded(self, subtask_id: str) -> LaneOutcome` is defined in Task 1 and called as `recorder.yielded(subtask.id)` in Task 2; `watch: PlanWatchService | None` in `run` (default `None`) and `_run_subtask` (no default, always passed); `HeldLane.run(..., watch: PlanWatchService | None = None)`; `watching(lane: HeldLane) -> PlanWatchService`; `PlanWatchService(board, root, milestone)` matches its constructor.

**Review Focus:** all five lines have a pinning test named in the owning task.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 513e98f6 -->
