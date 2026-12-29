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
