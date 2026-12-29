# 4.9 runs: the lanes of a run are driven in a coroutine of their own — design spec

Card `473bf8ad`, the first part of plan card 4.9. Card 4.9b adds the loop, the test support and the test.

## Goal

The lanes of a milestone run are driven in one private coroutine of `MilestoneEngineService`. That coroutine is the
work `run` hands to `RunRecords.controlled_async`. It answers the lane outcomes together with the preflight and the
rows they were made from, and the end of `run` reads that answer. Card 4.9b can then make the coroutine a loop
without touching the end of `run`. **Nothing a run does changes.**

## Inherited constraints

- Design D1 (`docs/superpowers/specs/2026-12-28-live-board-3-design.md`, line 331): the engine's lane stage becomes a
  loop inside the run, then Integrate once. This card makes only the place for that loop; the loop is card 4.9b.
- Design D6 (line 384): without `replans`, the engine behaves as today. This card adds no `replans`, so the engine
  behaves as today in every case.
- Design 6.2, `S/milestone_engine_service.py` (lines 593-610 of the design, the paragraph starting "For a run with
  `replans` and no story id, the work given to `controlled_async` is a loop over the preflight and rows in force"):
  one supervisor, one poster, one stop and one control window serve every round; after the loop every end reads the
  last preflight and rows. This card has one round, so the "last" preflight and rows are the ones `run` was given.
- Plan card 4.9 (`docs/superpowers/plans/2026-12-28-live-board-3.md`, `### Card 4.9`): "After the loop everything the
  end reads (the report, the cancel comments, Integrate, the total) reads the last preflight and rows" and "Move the
  loop into a private coroutine: `run` is long." The card text overrides the plan where they differ: no new argument,
  no watch, no second round, no docstring change.
- `CLAUDE.md`, "Rules for every card": no `#` comments in `unlit/` or `tests/`; docstrings state the contract only;
  never loosen a guard, gate or existing test. Gates: `uv run pytest -q -n 4`, `uv run ruff check`,
  `uv run xarch check --strict`.

## Observable behavior

`MilestoneEngineService.run(pre, recorded, *, commands=(), allow_no_verification=False, slots=None)` keeps its
signature, its docstring word for word, and every observable effect. In particular, for every end that exists today:

1. The start flush of the milestone's pending comments and the re-roll of stale stories run first, on worker threads,
   before the coroutine is made. Their warnings come first in the report, after the recorded stage's.
2. One comment poster (`self._posters(pre.run_id, recorded.token)`), one `StopSignal`, and one supervisor
   (`self._supervisors(pre.run_record, poster)`) are made once, in `run`, in that order, as today.
3. The `task` digest is resolved in `run` before the control window opens. An edit the workflow refuses still raises
   `CheckpointMismatchError` "before any lane is driven", outside the control window, with no supervisor plan built
   and no lane started.
4. The private coroutine is called with the preflight, the rows in force (`recorded.rows`), the checkpoints
   (`recorded.checkpoints`), the supervisor, the stop and the lane arguments (`commands` as a tuple,
   `allow_no_verification`, the digest, `pre.max_concurrent`, `slots`). It builds the supervisor plan with
   `supervisor_plan(pre.plan.stories, pre.levels, rows, branch_prefix=pre.branch_prefix, base_branch=pre.base_branch,
   checkpoints=...)` and awaits `supervise.supervise(...)` with exactly the arguments passed today. It answers
   `(outcomes, pre, rows)`: the outcomes, and the same preflight and rows it was given.
5. `run` passes the coroutine object to `self._records.controlled_async(..., token=recorded.token, stop=stop)`, as the
   supervise coroutine is passed today, and unpacks the answer.
6. After it, every read of the end uses the answered preflight and rows:
   - the total (`sum(len(story.subtasks) for story in pre.plan.stories)`), the run-row writes
     (`pre.run_record.model_copy(...)`), the reports (`_report`, `controlled_payload`, `escalated_payload`,
     `done_payload`, `integrate_escalated_payload`), Integrate (`pre.plan.stories`, `pre.root`, `pre.base_branch`,
     `pre.branch_prefix`, `pre.run_record.config.check`) and `_run_end` read the answered preflight;
   - the cancel comments read each parked subtask's recorded branch from the answered rows, not from
     `recorded.rows`.
   Values that belong to the hold and not to a plan (`recorded.token`, `recorded.took_over`, `recorded.repair_from`,
   `recorded.warnings`) are still read from `recorded`.
7. Errors are unchanged: an exception of `supervisor_plan`, of the supervisor or of a lane propagates unchanged
   through `controlled_async` (the store's `apply_controls_async` lets the work's error propagate), with no final run
   row and no run-end comment. A cancellation propagates as today.

Since the coroutine answers the preflight and rows it was given, the answered values equal the inputs, and every
report, comment, row and Integrate call is the same as before this card.

### Shape the implementer is free to choose

- The name and parameter order of the private coroutine (for example `_supervised`), as long as it is a private
  `async def` method of `MilestoneEngineService` and answers a 3-tuple `(list[LaneOutcome], MilestonePreflight,
  dict[str, tuple[StoryRun, dict[str, SubtaskRun]]])` (the type of `RecordedMilestoneRun.rows`, or `tuple` of
  `LaneOutcome` if that is what `supervise` returns; keep the type `supervise` answers).
- How the cancel comments get the answered rows: either pass the rows to `_comment_cancels` in place of reading
  `recorded.rows`, or rebind `recorded` with `dataclasses.replace(recorded, rows=rows)` (`RecordedMilestoneRun` is a
  frozen dataclass, `unlit/modules/runs/domain/preflight.py:40`). Passing the rows is preferred: it makes plain that
  the end reads the answered rows.
- The coroutine must do real work (it builds the supervisor plan), so the `xarch` guard `pass-through` does not apply.
  It is reached through `run`, so `dead-code.untested` does not apply. It must not duplicate four statements of `run`
  (`no-duplicates`).

## Error paths

| Condition | Behavior (unchanged) |
|---|---|
| Workflow refuses the task edits | `CheckpointMismatchError` from `run` before the coroutine is made; no lane, no plan built |
| `supervisor_plan` raises | Propagates unchanged out of `run` through `controlled_async`; no final run row, no run-end comment |
| Supervisor or lane raises | Same as today: propagates unchanged; no final run row, no run-end comment |
| Cancel requested | Run row `canceled`, cancel comments with branches from the answered rows, run-end comment |
| Lane escalated / pause | Run row `escalated` (with `control: pause` on a pause) / `stopped`, as today |
| Story run, nothing stopped | Run row `done`, no Integrate |
| Integrate escalates / succeeds | Run row `escalated` / `done`, as today |
| Cancellation during Integrate | Held until the thread returns, then propagates, as today |

The one difference in timing: `supervisor_plan` now runs inside the control window instead of just before it. It is
a pure function; an error from it still propagates unchanged, so no caller can see the difference.

## Tests

This card adds no test and changes no test. That is the card's rule, and the reason is that the behavior is not
changed: the existing tests already pin every end of `run`.

| Test file | Tier | Why it proves this card |
|---|---|---|
| `tests/modules/runs/application/services/test_milestone_engine_service.py` (54 tests) | application-service tier, real code wired as `bootstrap/` wires it, edges faked | Drives every end of `run` (done with Integrate, Integrate escalation, lane escalation, pause, cancel with cancel comments and branches, story run, resume with `resumed` and `took_over`, refused workflow edits, propagating errors, cancellation during Integrate) through the new coroutine. All must pass unedited. |

Gates, run by the verify step: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`. Inside a
step only:

- `uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py`
- `uv run ruff check`
- `uv run xarch check --strict`

If an existing test fails, stop and report it; do not edit an assertion.

## Files

- Modify: `unlit/modules/runs/application/services/milestone_engine_service.py` (`run`, a new private coroutine,
  and, if the rows are passed explicitly, `_comment_cancels`). Expected change: about 40 to 60 lines; the card's
  estimate is about 110. Stop at 400 changed lines (`git diff -M --numstat`, specs and plans not counted).

No new file. Nothing under `tests/` changes.

## Out of scope

- `replans`, `ReplanService`, the watch, the loop, a second round, `carried_outcomes`: card 4.9b.
- `joined` and every other test support in `tests/modules/runs/application/services/milestone_program.py` and
  `Wired.engine(..., replans=...)`: card 4.9b.
- The test `test_a_card_added_to_a_running_story_is_run_by_the_same_run`: card 4.9b.
- Any change to the docstring of `run` (the loop is stated there by card 4.9b), to its signature, or to
  `__init__`.
- The ends for `PlanRefused` and `None`: card 4.13. Wiring `replans` in `bootstrap/`: card 4.15.
- Every file the card forbids: `unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`, and in
  `unlit/modules/runs/application/`: `recorded_work.py`, `built_tree.py`, `built_work.py`, `stack_links.py`,
  `left_out.py`, `left_out_service.py`, `integration_service.py`, `live_board_service.py`,
  `board_preflight_service.py`, `board_milestone_service.py`, `board_run_service.py`, `milestone_preflight_service.py`.
- Stored shapes: no new field, table, column, migration, event kind, run status, command, option or exit code.

## Stop conditions

- The change passes 400 lines: stop and say where it would split.
- An existing test fails: stop and report it.
- The refactor seems to need a stored shape, a new argument of `run`, or a docstring change: stop and say so.

## Handoff to the planner

One task is enough: the refactor of `run` with the existing test file as its proof. The plan follows the
`writing-plans` format; its "failing test" step is replaced by running the existing file before and after the
change (green both times), since the card forbids new tests. Its Review Focus should name at least: the cancel
comments reading the answered rows (a canceled run with a parked subtask); the refused workflow edits still raising
before any lane and outside the window; an error from the supervisor still leaving no final row; the order of the
warnings in the report; and the resume report keeping `resumed` and `took_over`. Each is already pinned by a test in
the existing file; the plan names those tests by `-k`.
