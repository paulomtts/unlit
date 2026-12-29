# 4.16 runs: a run that ended holds no story it left started — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** At every end of a milestone run that has `replans`, each story row of the board the store still shows `started` is written `done` or `stopped`, once, before the run row's end.

**Architecture:** A new pure rule `left_started(run, outcomes, stories)` in `unlit/modules/runs/application/logic/left_started.py` answers the `(story id, status)` pairs. One new private method `MilestoneEngineService._ended` loads the run, writes those story rows (the row in force from `rows`, else the stored row) and then writes the run row's end; every `record_run` of an end in `run` becomes a call of `_ended`. A story run and an engine with no `replans` skip the load, so they write exactly what they write today.

**Tech Stack:** Python 3, pydantic, pytest, asyncio, SQLite run store; `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/4-16-runs-a-run-that-c82dd64c.md` (reproduced in full below; executors read both).

---

## The spec (verbatim)

# 4.16 runs: a run that ended holds no story it left started

Card `c82dd64c`, after `567c925c` (4.15). Kind: behavior. Estimate: about 240 lines, code and tests together.

## Goal

After any end of a milestone run that has `replans`, `unlit status` shows no story of the board as `started`. A
story row the store still shows `started` when the run ends is written `done` or `stopped`, once, before the run
row's end.

## Inherited constraints

- Design D13 (design lines 423-430): at every end of a run that has `replans`, the engine loads the run and writes
  each row of a story of the board the store still shows `started`: `done` when its carried outcome is `done`, or
  when it has no outcome and the last plan holds the story with nothing remaining; else `stopped`. The rows
  `integrate` and `bases` are left as they are. A run whose board did not change and that no kill interrupted
  writes nothing more than today.
- Design 6.1 (design lines 504-506): `L/left_started.py`, `left_started(run, outcomes, stories) -> list[tuple[str,
  str]]`; `stories` are those of the last plan.
- Design 6.2 (design lines 593-611, the last sentence): "At every end: D13". The run-end total (`run_total`) of the
  same sentence is card 4.16b, not this card.
- Design `R-REPORT` (design line 226): "when it ends, no row of a story of the board is left `started`".
- Design `R-SAME` (design line 228): no event kind, run status, command, exit code or stored field changes; the only
  new row of a run whose board did not change is the one of a story a kill left `started` though every card of it
  was built.
- Design item 25 (design lines 95-97): `left_started` reads the last plan, so a complete planned story a kill left
  `started` is `done`, never `stopped`.
- Plan card 4.14, first part (plan, `### Card 4.14:`), as cut by this card: the rule, the engine step, the logic
  table and the engine test over four ends.
- `CLAUDE.md` and the card's rules: no `#` comments in `unlit/` or `tests/`; docstrings state the contract only;
  tests run real code over `wired`, only edges faked; nothing added to `tests/fakes/`; no test sleeps or asserts on
  the wall clock; no existing test or assertion edited; nothing stored changes shape.

## Current state (HEAD `58f984d5`)

- `unlit/modules/runs/application/services/milestone_engine_service.py`, `run` (lines 274-341): after
  `_supervised` returns `(outcomes, pre, rows, rounds, levels, refused)`, six branches each write the run row's end
  with `self._records.record_run(...)` and then build and post the report: cancel (298), lane escalated (303),
  pause (312), refused board (316), story run done (320), and after Integrate escalated (331) or done (334). No
  branch writes a story row.
- A lane that yields at a drift returns a `stopped` outcome and leaves its story row `started`. A lane a pause
  parked returns the same kind of outcome but has already written its row `stopped`. So the outcome alone cannot
  tell which rows are still open; the store can.
- `left_started.py` and its test file do not exist. `left_out.py` (same folder) is the model: it skips the rows
  `INTEGRATE_STORY_ID` (`unlit/modules/runs/domain/integration.py:4`) and `BASES_STORY_ID`
  (`unlit/modules/runs/domain/bases.py:3`) with `story.card_id not in (INTEGRATE_STORY_ID, BASES_STORY_ID)`.
- `remaining_subtasks(story: StoryPlan)` is in `unlit/modules/runs/application/logic/story_doneness.py:18`.

## Behavior

### 1. The rule `left_started`

`left_started(run: Run, outcomes: Sequence[LaneOutcome], stories: Sequence[StoryPlan]) -> list[tuple[str, str]]`,
a pure function in the new `unlit/modules/runs/application/logic/left_started.py`.

- It answers one pair `(story id, status)` for each story row of `run.stories` whose `status` is `started`, in the
  order of `run.stories`. No other row gives a pair: `pending`, `done`, `stopped`, `escalated`, `canceled` rows are
  left out.
- The rows whose `card_id` is `integrate` or `bases` never give a pair, whatever their status.
- The status of the pair, the first rule that applies:
  1. `done` when the outcome of that story (the first outcome of `outcomes` whose `story` is the row's `card_id`)
     has `kind` `done`;
  2. `done` when no outcome has that story and `stories` holds a story of that id with `remaining_subtasks` empty;
  3. else `stopped`. This covers an outcome `stopped`, `escalated` or `pending`, and a story with no outcome that
     `stories` does not hold or that has a remaining subtask.
- An outcome whose `story` is `None` matches no row. The kind of an outcome is read as given: a `stopped` outcome
  is `stopped` even when the plan shows the story with nothing remaining (rule 2 is only for a story with no
  outcome).
- The inputs are not changed; nothing is raised; an empty `run.stories` answers `[]`.

### 2. The engine step

In `MilestoneEngineService.run`, for a run with `replans` (the engine was given `replans` and `pre.run_record.config
.story_id` is `None`, the same condition `_supervised` uses on line 359):

- At every end that writes the run row's end (the six branches above: cancel, lane escalated, pause, refused board,
  Integrate escalated, Integrate done), immediately before that `record_run`:
  1. the run is loaded once with `self._records.load_run(pre.run_id)` (`pre` here is the last preflight);
  2. `left_started(loaded, outcomes, pre.plan.stories)` gives the pairs;
  3. for each pair, in order, one `self._records.record_story(...)`: when `rows` (the rows in force) holds the
     story, `rows[story_id][0]` with only `status` changed; else a `StoryRun` built from the loaded row's
     `card_id`, `title`, `level` and `tip_branch`, with the pair's status.
- `load_run` answering `None` writes nothing and is no error.
- These writes run where the other `record_*` calls of `run` run (directly in the coroutine, not on a worker
  thread). An exception of `load_run` or `record_story` propagates unchanged, as one of `record_run` does today.
- So the story rows are final before the run row's end is written and before the report and the run-end comment
  are built. On an exception path that writes no final run row (lanes, supervisor, replan, integration factory,
  Integrate raising; a cancellation during Integrate) no story row is written either.
- A story run, and a run of an engine with no `replans`, write exactly what they write today: no `load_run` is made
  for this step and no new row is written.
- A run whose board did not change and that was never killed leaves no story row `started`, so it writes exactly
  the rows it writes today (`R-SAME`). Only a story a kill left `started` gains a row.
- The report, the comments (the cancel comments read `rows`, not the store) and the run-end total do not change.
- The docstring of `run` says, in its paragraph on the ends: for a run with `replans`, at every end that writes the
  run row's end, each story row of the board the store still shows `started` is written first, `done` or
  `stopped` (`left_started`), the rows `integrate` and `bases` left as they are.

### Error paths

| Condition | Behavior |
|---|---|
| `load_run` answers `None` | nothing written by this step; the run ends as today |
| `load_run` or `record_story` raises | propagates unchanged; the run row's end is not written (the step runs before it) |
| a lane, a replan or Integrate raises | no story row written by this step (as today, no final run row) |
| `bases` row `started` | left `started` |
| two outcomes for one story | the first decides |

## Tests

### Unit tier: `tests/modules/runs/application/logic/test_left_started.py` (new)

Why unit: `left_started` is a pure function over domain objects (`xarch where` names this tier for the file). One
parametrized table over `a_run`, `a_story_run`, `a_subtask_run`, `a_lane_outcome`, `a_story_plan`,
`a_subtask_plan` of `tests/modules/runs/builders.py`; a `started` row is `a_story_run(...).model_copy(update=
{"status": "started"})`. Ids:

- `none_started`: rows `pending`, `done`, `stopped`, `escalated` → `[]`.
- `a_yielded_story_is_stopped`: row `started`, outcome `stopped`, plan holds it with a remaining subtask →
  `[(id, "stopped")]`.
- `a_story_with_nothing_left_is_done`: row `started`, outcome `done` → `[(id, "done")]`.
- `a_complete_story_a_kill_left_started_is_done`: row `started`, no outcome, the plan holds it with every subtask
  `done` → `[(id, "done")]`.
- `a_story_with_no_outcome_and_cards_left_is_stopped`: row `started`, no outcome, the plan holds it with a `todo`
  subtask → `[(id, "stopped")]`.
- `a_story_the_plan_does_not_hold_is_stopped`: row `started`, no outcome, `stories` empty → `[(id, "stopped")]`.
- `the_bases_and_integrate_rows_are_left`: rows `bases` and `integrate` `started`, with a `done` outcome for each
  id and a plan story of each id with nothing left → `[]`.

At least one row of the table holds two `started` stories in a known order, so the order of `run.stories` is pinned.

### Service tier: `tests/modules/runs/application/services/test_milestone_engine_service.py`

Why this tier: the rule's effect is the store's rows after a whole run through the engine as `bootstrap/` wires it
(`wired`, real git, fake agent); only there do the ends, the rows in force and the store meet.

`test_no_story_is_left_started_in_a_run_that_ended`, parametrized, added after the last test of the file. For each
case, after `drive(...)`: no story row of `stored(w).stories` other than `integrate` and `bases` has status
`started`; the story named by the case has the expected status; `run_rows(w)` ends with the expected run status.

| id | board and steering (models in the file) | expected story row | run row end |
|---|---|---|---|
| `a_pause` | `a_board(a_story("A", "a1", "a2"))`, `Steering(w)`, `unchained_a3_while_a1_is_implemented`, `w.replans(lifting(seconds, {1: lambda: steer.stop.request("pause")}))`, `integrations=never_integrated` (model: `test_a_pause_while_the_board_is_waited_for_ends_the_run_stopped`) | `A` `stopped` | `stopped` |
| `a_cancel` | the same with `"cancel"` | `A` `stopped` | `canceled` |
| `a_refused_board` | the same board, `w.replans(lifting(seconds))`, never fixed (model: `test_a_board_never_fixed_ends_the_run_escalated_without_integrate_and_reports_what_was_built`) | `A` `stopped` | `escalated` |
| `a_done_run_through_a_replan` | `a_board(a_story("A", "a1"), a_story("B", "b1", "b2", blocked_by=["A"], done=["b1"]))`, `finished(w, "b1")`, `a1` implement marks `b2` `canceled`, `w.replans()` (model: `test_a_story_whose_last_open_card_was_canceled_is_rolled_up`) | `A` `done` | `done` |

The case `a_done_run_through_a_replan` is expected green before the change: in a run that no kill interrupted, every
lane that ends `done` writes its own row, so a run that ends `done` leaves no row `started` for the step to write.
It pins that the `done` end writes no row it should not (`R-SAME`) and that the lane's own `done` row stands. The
story `B` of that board is rolled up on the board only; no lane starts it, so its store row stays `pending`, which
this card leaves as it is (the rule writes only `started` rows). The step's `done` write through the engine needs a
story a kill left `started`; that case is proved in 4.16b (below). An earlier draft expected `B` `done` here; a trial
run showed `B` `pending`, so the case was changed in the spec, not only in the plan.

The red step runs the test before the engine change and records which cases fail. Every case whose story row was
`started` before the change must fail then. A case green before the change is named in the report; it still pins
the rule and is kept.

No other existing test is expected to change: `run_rows` reads only `run_upsert`, and the tests that read every
story row (`recorded_rows`, the exact event-kind lists) run without `replans` or end on an exception. If one does
see a new row, other than for a story a kill left `started`, the card's stop condition applies.

### Proved only in 4.16b (out of scope here)

- A complete story a kill left `started` ends `done` through a whole resumed run.
- A run on a merged base whose board did not change writes no new row.

## Out of scope

- The `total` of the run-end comment and `run_total` (card 4.16b).
- The resume tests named above (4.16b).
- Any change to `carried_outcomes`, `_supervised`, the report payloads or the comments.
- No new event kind, status, field, command or exit code; no edit to files the card's rules forbid
  (`unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`, the listed `application/` files).

## Hand-off notes for the planner

- Files: new `unlit/modules/runs/application/logic/left_started.py`, new
  `tests/modules/runs/application/logic/test_left_started.py`, and the two existing files above. Four files.
- Six ends call the step: keep it one private method of the engine (for example one that closes the story rows and
  then writes the run row's end with a given status), so the six call sites do not repeat four equal statements
  (`no-duplicates`) and the method is not a pass-through.
- `left_started` imports only `application/logic/` and `domain/` of `runs` (`xarch where`).
- Size check: `git diff -M --numstat`, stop above 400 lines, aim at 300.

## Review Focus

1. A story the pause parked (row already `stopped`) next to a yielded one: only the yielded row is written.
2. A story replanned during the run: the row written is the row in force (`rows[id][0]`), its title and level from
   the newest plan, not the first.
3. The `bases` row stays `started` at every end.
4. A story with a `stopped` outcome whose plan story has nothing left: `stopped` (the outcome is read as given).
5. An escalated end with a sibling that yielded: the sibling's row is written `stopped`, the escalated row is left.

---

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay (the `xarch` guard `no-comments`).
- Docstrings state the contract only: no history, no card numbers, no comparison with `am`.
- Tests run real code over `wired`; only edges are faked (agent, clock, the replan's pause). Nothing is added to `tests/fakes/`.
- No test sleeps or asserts on the wall clock.
- No existing test or assertion is edited. Nothing stored changes shape. No new event kind, run status, field, command or exit code (`R-SAME`).
- `left_started` imports only `application/logic/` and `domain/` of `runs` (`xarch where`).
- Four files change: new `unlit/modules/runs/application/logic/left_started.py`, new `tests/modules/runs/application/logic/test_left_started.py`, `unlit/modules/runs/application/services/milestone_engine_service.py`, `tests/modules/runs/application/services/test_milestone_engine_service.py`.
- `git diff -M --numstat`: stop above 400 changed lines, aim at 300 (specs and plans not counted); this plan adds about 220.
- Lines are at most 120 characters (`ruff`).
- When two places share four or more equal statements, they go in one helper with a contract docstring (the `no-duplicates` guard). This is why the six ends call one method `_ended`.
- Temporary files only through `tempfile` or `tmp_path`; never `/tmp` or `/dev/shm` by name.
- STEP LIMIT: never run the whole suite or whole folders in a step; run the one test file or one test with `-k`. The verify step runs the full gate (`uv run pytest -q -n 4`).

## Commands for a step

- `uv run pytest -q tests/modules/runs/application/logic/test_left_started.py`
- `uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k "<name>"`
- `uv run ruff check`
- `uv run xarch check --strict`

## Stop conditions

- `git diff -M --numstat` shows more than 400 changed lines (specs and plans not counted).
- An existing test sees a new story row other than for a story a kill left `started` (the spec's `R-SAME`).
- A fix would need a file other than the four above, or a file the spec forbids (`unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`).

## Deviations from the spec, and why

1. **The story-run `done` end also calls `_ended`.** The spec lists six ends that run the step; the seventh
   `record_run` of `run` (a story run ends `done`) is also replaced by `_ended`, so every end writes the run row
   through one method. `_ended` makes no `load_run` and writes no story row when `pre.run_record.config.story_id` is
   not `None`, so a story run writes exactly what it writes today, as the spec requires.
2. **More unit rows than the spec names.** Besides the spec's seven ids, the table has `no_rows` (an empty
   `run.stories`), `a_stopped_outcome_is_stopped_though_nothing_is_left`, `the_first_outcome_of_a_story_decides`,
   `an_outcome_of_no_story_matches_no_row`, `an_escalated_or_a_pending_outcome_is_stopped` and
   `two_started_stories_in_the_order_of_the_run`. Each pins a sentence of Behavior 1; none changes the contract.

## Review Focus

1. **A story the pause parked (row already `stopped`) next to a yielded one:** only the yielded row is written —
   Task 1, row `none_started` (a `stopped` row gives no pair) and Task 2, case `a_pause` (the parked/yielded `A`
   ends `stopped`, nothing `started`).
2. **A story replanned during the run:** the row written is the row in force, `rows[id][0]`, with the newest plan's
   title and level — pinned by the code of `_in_force` in Task 2 (reviewer: check `rows` is the `rows` that
   `_supervised` returned, not `recorded.rows`); case `a_done_run_through_a_replan` runs through a replan and sees
   the lane's own `done` row of `A` stand.
3. **The `bases` row stays `started` at every end** — Task 1, row `the_bases_and_integrate_rows_are_left`.
4. **A story with a `stopped` outcome whose plan story has nothing left is `stopped`** (the outcome is read as given)
   — Task 1, row `a_stopped_outcome_is_stopped_though_nothing_is_left`.
5. **An escalated end with a sibling that yielded:** the sibling's row is written `stopped`, the escalated row is
   left — Task 1, row `an_escalated_or_a_pending_outcome_is_stopped` (a `started` row with an `escalated` outcome is
   `stopped`) and `none_started` (an `escalated` row gives no pair).

---

## File Structure

- Create: `unlit/modules/runs/application/logic/left_started.py` — the rule `left_started` and its private helper
  `_closed`. Imports only `runs` logic and domain.
- Create: `tests/modules/runs/application/logic/test_left_started.py` — one parametrized table (unit tier).
- Modify: `unlit/modules/runs/application/services/milestone_engine_service.py` — one import, the seven
  `self._records.record_run(...)` lines of `run` (about lines 298-335) replaced by `self._ended(...)`, the new
  method `_ended` placed directly after `run` (before `_supervised`), a module function `_in_force` placed after
  `_run_digests`, and one sentence in the docstring of `run`.
- Modify: `tests/modules/runs/application/services/test_milestone_engine_service.py` — two imports, three arrange
  helpers and one parametrized test appended after the file's last test
  (`test_a_cancel_asked_as_the_wait_gives_up_ends_the_run_canceled`).

Facts the plan relies on (verified on HEAD `58f984d5`):

- `RunRecords.load_run(run_id) -> Run | None` and `RunRecords.record_story(story: StoryRun) -> None`
  (`unlit/modules/runs/application/ports/run_records.py:90,112`).
- The lane writes its story row as `story_row.model_copy(update={"status": status})` of the row in `rows`
  (`story_recorder_service.py:123-126`); `PlanRecordService.record_plan` builds that row with `card_id`, `title`,
  `level`, `status="pending"`, `tip_branch` and no subtasks (`plan_record_service.py:33-40`).
- `StoryRun` fields: `card_id`, `title`, `level`, `status` (default `pending`), `tip_branch` (default `None`),
  `subtasks` (default `[]`) (`unlit/modules/runs/domain/models.py:119-127`).
- `LaneOutcome(kind, story, level, ...)`, `kind` one of `done`, `escalated`, `stopped`, `pending`
  (`unlit/modules/runs/domain/lane.py`).
- `remaining_subtasks(story: StoryPlan) -> list[SubtaskPlan]` is empty for a closed story and ignores finished,
  canceled and archived subtasks (`unlit/modules/runs/application/logic/story_doneness.py:18`).
- `INTEGRATE_STORY_ID` (`unlit/modules/runs/domain/integration.py`), `BASES_STORY_ID`
  (`unlit/modules/runs/domain/bases.py`).
- Builders in `tests/modules/runs/builders.py`: `a_run(stories)`, `a_story_run(card_id, subtasks)` (status
  `pending`, title `story <id>`, level 0), `a_lane_outcome(kind, story, level=0, **fields)`,
  `a_story_plan(id, blocked_by=None, status="todo", subtasks=None)`, `a_subtask_plan(id, status="todo")`.
- In the engine test file: `drive(w, pre, supervisors=None, integrations=None, workflow_digests=None, replans=None,
  **given)`, `of_m(w)`, `lifting(seconds, lifts=None)`, `unchained_a3_while_a1_is_implemented(w)`,
  `never_integrated`; from `milestone_program`: `a_board`, `a_story`, `Steering`, `finished`, `playing`, `run_rows`,
  `stored`; from `wired`: `Wired`, `marked`; `Command`, `partial`, `Any`, `Callable`, `pytest` already imported.

---

### Task 1: The rule `left_started`

**Files:**
- Create: `unlit/modules/runs/application/logic/left_started.py`
- Test: `tests/modules/runs/application/logic/test_left_started.py`

**Interfaces:**
- Consumes: `remaining_subtasks(story: StoryPlan) -> list[SubtaskPlan]`; `Run`, `StoryPlan`, `LaneOutcome`,
  `INTEGRATE_STORY_ID`, `BASES_STORY_ID`.
- Produces: `left_started(run: Run, outcomes: Sequence[LaneOutcome], stories: Sequence[StoryPlan]) -> list[tuple[str,
  str]]` in `unlit.modules.runs.application.logic.left_started`; the second item of each pair is `"done"` or
  `"stopped"`. Task 2 calls it.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/runs/application/logic/test_left_started.py`:

```python
import pytest

from tests.modules.runs.builders import a_lane_outcome, a_run, a_story_plan, a_story_run, a_subtask_plan
from unlit.modules.runs.application.logic.left_started import left_started
from unlit.modules.runs.domain.bases import BASES_STORY_ID
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID
from unlit.modules.runs.domain.models import StoryRun


def a_row(card_id: str, status: str = "started") -> StoryRun:
    return a_story_run(card_id, []).model_copy(update={"status": status})


OPEN = [a_story_plan("s1", subtasks=[a_subtask_plan("t1", "done"), a_subtask_plan("t2")])]
COMPLETE = [a_story_plan("s1", subtasks=[a_subtask_plan("t1", "done"), a_subtask_plan("t2", "done")])]


@pytest.mark.parametrize("rows, outcomes, stories, expected", [
    pytest.param([], [], [], [], id="no_rows"),
    pytest.param(
        [a_row("s1", "pending"), a_row("s2", "done"), a_row("s3", "stopped"), a_row("s4", "escalated"),
         a_row("s5", "canceled")],
        [a_lane_outcome("stopped", "s3"), a_lane_outcome("escalated", "s4")], [], [], id="none_started",
    ),
    pytest.param([a_row("s1")], [a_lane_outcome("stopped", "s1")], OPEN, [("s1", "stopped")],
                 id="a_yielded_story_is_stopped"),
    pytest.param([a_row("s1")], [a_lane_outcome("done", "s1")], OPEN, [("s1", "done")],
                 id="a_story_with_nothing_left_is_done"),
    pytest.param([a_row("s1")], [], COMPLETE, [("s1", "done")], id="a_complete_story_a_kill_left_started_is_done"),
    pytest.param([a_row("s1")], [], OPEN, [("s1", "stopped")], id="a_story_with_no_outcome_and_cards_left_is_stopped"),
    pytest.param([a_row("s1")], [], [], [("s1", "stopped")], id="a_story_the_plan_does_not_hold_is_stopped"),
    pytest.param(
        [a_row(BASES_STORY_ID), a_row(INTEGRATE_STORY_ID)],
        [a_lane_outcome("done", BASES_STORY_ID), a_lane_outcome("done", INTEGRATE_STORY_ID)],
        [a_story_plan(BASES_STORY_ID, subtasks=[]), a_story_plan(INTEGRATE_STORY_ID, subtasks=[])],
        [], id="the_bases_and_integrate_rows_are_left",
    ),
    pytest.param([a_row("s1")], [a_lane_outcome("stopped", "s1")], COMPLETE, [("s1", "stopped")],
                 id="a_stopped_outcome_is_stopped_though_nothing_is_left"),
    pytest.param([a_row("s1")], [a_lane_outcome("stopped", "s1"), a_lane_outcome("done", "s1")], COMPLETE,
                 [("s1", "stopped")], id="the_first_outcome_of_a_story_decides"),
    pytest.param([a_row("s1")], [a_lane_outcome("done", None, None)], [], [("s1", "stopped")],
                 id="an_outcome_of_no_story_matches_no_row"),
    pytest.param(
        [a_row("s1"), a_row("s2")], [a_lane_outcome("escalated", "s1"), a_lane_outcome("pending", "s2")],
        [*COMPLETE, a_story_plan("s2", subtasks=[])], [("s1", "stopped"), ("s2", "stopped")],
        id="an_escalated_or_a_pending_outcome_is_stopped",
    ),
    pytest.param(
        [a_row("s2"), a_row("s3", "done"), a_row("s1")], [a_lane_outcome("done", "s1")], OPEN,
        [("s2", "stopped"), ("s1", "done")], id="two_started_stories_in_the_order_of_the_run",
    ),
])
def test_left_started_closes_each_started_story_row_of_the_board(rows, outcomes, stories, expected):
    run = a_run(rows)
    before = run.model_copy(deep=True)

    assert (left_started(run, outcomes, stories), run) == (expected, before)
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_left_started.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.left_started'`.

- [ ] **Step 3: Write the rule**

Create `unlit/modules/runs/application/logic/left_started.py`:

```python
from collections.abc import Sequence

from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.domain.bases import BASES_STORY_ID
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID
from unlit.modules.runs.domain.lane import LaneOutcome
from unlit.modules.runs.domain.models import Run


def left_started(run: Run, outcomes: Sequence[LaneOutcome], stories: Sequence[StoryPlan]) -> list[tuple[str, str]]:
    """One pair `(story id, status)` for each story row of `run` whose status is `started`, in the order of
    `run.stories`; the rows of the stories `integrate` and `bases` never give a pair.

    The status is `done` when the first outcome of `outcomes` whose `story` is the row's story has kind `done`, or when
    no outcome has that story and `stories` holds a story of that id with no remaining subtask; else `stopped`. An
    outcome with no story matches no row. Nothing given is changed and nothing is raised.
    """
    kinds: dict[str, str] = {}
    for outcome in outcomes:
        if outcome.story is not None:
            kinds.setdefault(outcome.story, outcome.kind)
    planned = {story.id: story for story in stories}
    return [
        (row.card_id, _closed(kinds.get(row.card_id), planned.get(row.card_id)))
        for row in run.stories
        if row.status == "started" and row.card_id not in (INTEGRATE_STORY_ID, BASES_STORY_ID)
    ]


def _closed(kind: str | None, story: StoryPlan | None) -> str:
    if kind is not None:
        return "done" if kind == "done" else "stopped"
    return "done" if story is not None and not remaining_subtasks(story) else "stopped"
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_left_started.py`
Expected: PASS, 13 passed.

Then: `uv run ruff check` and `uv run xarch check --strict`. Expected: no findings. If `xarch` names a tier or an
import of the new file, run `uv run xarch where unlit/modules/runs/application/logic/left_started.py` and follow
what it says without loosening any guard.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/logic/left_started.py tests/modules/runs/application/logic/test_left_started.py
git commit -m "feat(runs): left_started tells each story row of the board a run left started, done or stopped"
```

---

### Task 2: Every end of a run with `replans` closes the story rows it left started

**Files:**
- Modify: `unlit/modules/runs/application/services/milestone_engine_service.py` (import; `run` lines ~298-335;
  new `_ended` after `run`; new `_in_force` after `_run_digests`; docstring of `run`)
- Test: `tests/modules/runs/application/services/test_milestone_engine_service.py` (two imports, three helpers and
  one test appended at the end)

**Interfaces:**
- Consumes: `left_started(run: Run, outcomes: Sequence[LaneOutcome], stories: Sequence[StoryPlan]) ->
  list[tuple[str, str]]` from Task 1.
- Produces: `MilestoneEngineService._ended(self, pre: MilestonePreflight, rows: _Rows, outcomes:
  Sequence[LaneOutcome], status: str) -> None` and `_in_force(rows: _Rows, run: Run, story_id: str) -> StoryRun`
  (both private to the engine module). No later task.

- [ ] **Step 1: Write the failing test**

In `tests/modules/runs/application/services/test_milestone_engine_service.py`, add these two imports next to the
other `unlit.modules.runs.domain` imports (keep the block sorted; `ruff` checks it):

```python
from unlit.modules.runs.domain.bases import BASES_STORY_ID
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID
```

Then append at the end of the file, two blank lines after
`test_a_cancel_asked_as_the_wait_gives_up_ends_the_run_canceled`:

```python
def stopped_while_waited_for(command: Command) -> tuple[Wired, dict[str, Any]]:
    """The board `A` (`a1`, then `a2`) whose `a3` joins unchained while `a1` is implemented, and the engine's arguments
    under which `command` is asked of the run's stop at the replan's first pause, with no integration ever built."""
    w = a_board(a_story("A", "a1", "a2"))
    steer = Steering(w)
    unchained_a3_while_a1_is_implemented(w)
    lifts = {1: lambda: steer.stop.request(command)}
    return w, {
        "supervisors": steer.supervisors, "integrations": never_integrated, "replans": w.replans(lifting([], lifts)),
    }


def never_fixed() -> tuple[Wired, dict[str, Any]]:
    """The board `A` (`a1`, then `a2`) whose `a3` joins unchained while `a1` is implemented and is never chained, and
    the engine's arguments under which the replan waits until it gives up, with no integration ever built."""
    w = a_board(a_story("A", "a1", "a2"))
    unchained_a3_while_a1_is_implemented(w)
    return w, {"integrations": never_integrated, "replans": w.replans(lifting([]))}


def losing_the_last_open_card_of_b() -> tuple[Wired, dict[str, Any]]:
    """The board `A` (`a1`) and `B` (`b1` built and `done`, then `b2`) blocked by `A`, where `b2` is canceled while
    `a1` is implemented, and the engine's arguments of a run that plans again and ends `done`."""
    w = a_board(a_story("A", "a1"), a_story("B", "b1", "b2", blocked_by=["A"], done=["b1"]))
    finished(w, "b1")
    playing(w, calls={("a1", "implement"): lambda: marked(w, "b2", "canceled")})
    return w, {"replans": w.replans()}


@pytest.mark.parametrize("arrange, story, status, ended_as", [
    pytest.param(partial(stopped_while_waited_for, "pause"), "A", "stopped", "stopped", id="a_pause"),
    pytest.param(partial(stopped_while_waited_for, "cancel"), "A", "stopped", "canceled", id="a_cancel"),
    pytest.param(never_fixed, "A", "stopped", "escalated", id="a_refused_board"),
    pytest.param(
        losing_the_last_open_card_of_b, "A", "done", "done", id="a_done_run_through_a_replan",
    ),
])
def test_no_story_is_left_started_in_a_run_that_ended(
    arrange: Callable[[], tuple[Wired, dict[str, Any]]], story: str, status: str, ended_as: str,
):
    w, engine = arrange()

    drive(w, of_m(w), **engine)

    rows = {
        row.card_id: row.status for row in stored(w).stories if row.card_id not in (INTEGRATE_STORY_ID, BASES_STORY_ID)
    }
    assert ([card for card, seen in rows.items() if seen == "started"], rows[w.ids[story]], run_rows(w)[-1]) == (
        [], status, ended_as,
    )
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k test_no_story_is_left_started_in_a_run_that_ended`

Expected: `a_pause`, `a_cancel` and `a_refused_board` FAIL on the first item of the tuple (the id of `A` is
listed as `started`: its lane yielded at the board change and left its row `started`). Record in the report which
cases fail and which pass. `a_done_run_through_a_replan` is expected to PASS before the change (the spec says
why: a run no kill interrupted leaves no row `started` when it ends `done`); name it in the report and keep it. If it
fails before the change, stop and report: the arrangement does not reach the `done` end with `A` `done`. If one of the first three passes, or a case fails on something
other than a `started` row (an exception, the run row's status), stop and report: the arrangement does not reach
the end the case names.

- [ ] **Step 3: Write the engine step**

In `unlit/modules/runs/application/services/milestone_engine_service.py`:

a. Add the import, in sorted place after the `integrated_payload` import:

```python
from unlit.modules.runs.application.logic.left_started import left_started
```

b. In `run`, replace each of the seven lines

```python
            self._records.record_run(pre.run_record.model_copy(update={"status": <STATUS>}))
```

with

```python
            self._ended(pre, rows, outcomes, <STATUS>)
```

keeping `<STATUS>` and the indentation of each line. The seven, in order, with their status: the cancel branch
(`CANCELED`), the lane-escalated branch (`"escalated"`), the pause branch (`"stopped"`), the refused-board branch
(`"escalated"`), the story-run branch (`"done"`), the Integrate-escalation branch (`"escalated"`), and the
Integrate-done `else` branch (`"done"`). Nothing else in `run`'s body changes. After the edit
`grep -n "record_run" unlit/modules/runs/application/services/milestone_engine_service.py` shows only two lines: the
run's start write in `recorded` (`self._records.record_run(pre.run_record)`, left as it is) and the one line inside
`_ended`.

c. Add this method directly after `run` (before `async def _supervised`):

```python
    def _ended(self, pre: MilestonePreflight, rows: _Rows, outcomes: Sequence[LaneOutcome], status: str) -> None:
        """Write the run row of `pre` with only its status changed to `status`. For a milestone run of an engine with
        `replans`, the run is loaded first and each story row of the board it still shows `started` is written with
        the status `left_started` gives over `outcomes` and the stories of `pre`'s plan, in its order: the row of
        `rows` when it holds the story, else the stored row's card id, title, level and tip branch. A run the store
        does not hold has no story row written. An exception of the load or of a write propagates unchanged, and the
        rows after it, the run row among them, are not written."""
        if self._replans is not None and pre.run_record.config.story_id is None:
            loaded = self._records.load_run(pre.run_id)
            for story_id, closed in [] if loaded is None else left_started(loaded, outcomes, pre.plan.stories):
                self._records.record_story(_in_force(rows, loaded, story_id).model_copy(update={"status": closed}))
        self._records.record_run(pre.run_record.model_copy(update={"status": status}))
```

If the type checker in `xarch` or `ruff` objects that `loaded` may be `None` inside the loop, write the loop as

```python
            if loaded is not None:
                for story_id, closed in left_started(loaded, outcomes, pre.plan.stories):
                    self._records.record_story(_in_force(rows, loaded, story_id).model_copy(update={"status": closed}))
```

d. Add this module function directly after `_run_digests`:

```python
def _in_force(rows: _Rows, run: Run, story_id: str) -> StoryRun:
    """The story row of `story_id` in `rows` when `rows` holds it, else a row with the card id, title, level and tip
    branch of `run`'s row of `story_id`, which `run` must hold."""
    if story_id in rows:
        return rows[story_id][0]
    row = next(story for story in run.stories if story.card_id == story_id)
    return StoryRun(card_id=row.card_id, title=row.title, level=row.level, tip_branch=row.tip_branch)
```

(`Run`, `StoryRun`, `LaneOutcome`, `MilestonePreflight` and `Sequence` are already imported in this module.)

e. In the docstring of `run`, in the paragraph that starts "The run row then ends with only its status changed",
insert this sentence directly before "One run-end comment is then posted on the milestone.":

```
For a milestone run with `replans`, at every end that writes the run row's end, each story row of the board the
store still shows `started` is written first, `done` or `stopped` (`left_started`), the rows `integrate` and `bases`
left as they are.
```

Reflow the paragraph's lines to at most 120 characters (indented as the paragraph), changing no other word.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k test_no_story_is_left_started_in_a_run_that_ended`
Expected: PASS, 4 passed.

Run: `uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py`
Expected: PASS, every test of the file (one file, not a folder). A failure of an existing test that sees a new
story row is the stop condition `R-SAME`: stop and report, do not edit the test.

Run: `uv run pytest -q tests/modules/runs/application/logic/test_left_started.py`, `uv run ruff check`,
`uv run xarch check --strict`. Expected: all green.

Run: `git diff -M --numstat HEAD~1` and check the total stays under 400 changed lines (about 220 expected for the
card).

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/services/milestone_engine_service.py tests/modules/runs/application/services/test_milestone_engine_service.py
git commit -m "feat(runs): every end of a run that plans again writes each story row it left started done or stopped"
```

---

## Self-review against the spec

1. **Spec coverage.**
   - Behavior 1 (the rule, its order, the `integrate`/`bases` rows, rules 1-3, a `None` story, the kind read as
     given, inputs unchanged, empty run): Task 1, rows `no_rows` … `two_started_stories_in_the_order_of_the_run`,
     and the `run == before` check.
   - Behavior 2 (the step at every end with `replans`, one load from the last `pre`, `left_started(loaded, outcomes,
     pre.plan.stories)`, the row in force or the stored row, `None` writes nothing, direct calls in the coroutine,
     exceptions propagate before the run row, no new rows for story runs or engines with no `replans`): Task 2,
     `_ended` and `_in_force`; the guard reuses `_supervised`'s condition.
   - Docstring sentence: Task 2, step 3e.
   - Error-path table: `load_run` `None` (the `[] if loaded is None` branch), raising load or write (no `try` in
     `_ended`; `record_run` is after the writes), a lane/replan/Integrate raising (`_ended` is only reached on the
     ends, unchanged), `bases` left (rule), two outcomes (row `the_first_outcome_of_a_story_decides`).
   - Tests: the unit table and the four engine cases with the spec's ids and expectations. The fourth case,
     `a_done_run_through_a_replan`, expects `A` `done` and is green before the change, as the spec states; the
     step's `done` write through the engine (a story a kill left `started`) is 4.16b's.
   - Out of scope (the run-end total, 4.16b resume tests, payloads, comments): not touched; `total` and the comment
     code in `run` are unchanged.
2. **Placeholders.** None; `<STATUS>` in step 3b is the literal status named for each of the seven lines.
3. **Type consistency.** `left_started(run, outcomes, stories) -> list[tuple[str, str]]` is defined in Task 1 and
   called with `(loaded, outcomes, pre.plan.stories)` in Task 2; `_ended(pre, rows, outcomes, status)` is called at
   all seven sites with the names `run` already has in scope; `_in_force(rows, run, story_id) -> StoryRun`.
4. **Review Focus.** Five lines, each mapped to a row or case above; line 2 is pinned by the code and named for the
   reviewer, because the engine tests cannot see which in-memory row was the source.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 7f16f773 -->
