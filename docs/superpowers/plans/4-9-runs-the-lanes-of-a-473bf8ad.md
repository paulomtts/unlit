# 4.9 runs: the lanes of a run are driven in a coroutine of their own — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** the lanes of a milestone run are driven in one private coroutine of `MilestoneEngineService`, which answers
`(outcomes, pre, rows)`, and the end of `run` reads that answer, with nothing a run does changed.

**Architecture:** a new private `async def _supervised(...)` method builds the supervisor plan and awaits
`supervise.supervise(...)` with the arguments `run` passes today, then answers the outcomes with the preflight and rows
it was given. `run` hands that coroutine object to `self._records.controlled_async` and unpacks
`outcomes, pre, rows`; `_comment_cancels` takes the answered `rows` in place of `recorded`. The existing test file is
the proof: it is run green before and after, and not edited.

**Tech Stack:** Python 3.13, asyncio, pytest (`pytest-xdist`), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/4-9-runs-the-lanes-of-a-473bf8ad.md`, copied in full in the next section. It binds
design D1, D6 and 6.2 of `docs/superpowers/specs/2026-12-28-live-board-3-design.md` and plan card 4.9 of
`docs/superpowers/plans/2026-12-28-live-board-3.md`; where they differ from the card, the card is right.

---

## The spec (copied from `docs/superpowers/specs/4-9-runs-the-lanes-of-a-473bf8ad.md`)

## 4.9 runs: the lanes of a run are driven in a coroutine of their own — design spec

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

---

## Global Constraints

- Gates, all three green at the end of the task (the verify step runs them): `uv run pytest -q -n 4`,
  `uv run ruff check`, `uv run xarch check --strict`. Inside a step run only
  `uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py`, `uv run ruff check`
  and `uv run xarch check --strict`; never the whole suite or a whole folder.
- This card adds no test and changes no test. Nothing under `tests/` changes. If an existing test fails, stop and
  report it; do not edit an assertion.
- `MilestoneEngineService.run(pre, recorded, *, commands=(), allow_no_verification=False, slots=None)` keeps its
  signature and its docstring word for word; `__init__` is not touched.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay); the `xarch` guard `no-comments`
  enforces it. Docstrings state the contract only.
- The new coroutine is a private `async def` method of `MilestoneEngineService` that does real work (it builds the
  supervisor plan) and does not duplicate four statements of `run` (`pass-through`, `no-duplicates`).
- Only `unlit/modules/runs/application/services/milestone_engine_service.py` changes. Do not touch
  `unlit/modules/runs/domain/models.py` (importing from it is fine), `unlit/modules/runstore/domain/`, or in
  `unlit/modules/runs/application/`: `recorded_work.py`, `built_tree.py`, `built_work.py`, `stack_links.py`,
  `left_out.py`, `left_out_service.py`, `integration_service.py`, `live_board_service.py`,
  `board_preflight_service.py`, `board_milestone_service.py`, `board_run_service.py`, `milestone_preflight_service.py`.
- No stored shape: no new field, table, column, migration, event kind, run status, command, option or exit code.
- Stop at 400 changed lines (`git diff -M --numstat`, specs and plans not counted); the expected change is about 40 to
  60 lines.
- Stop and say so if the refactor seems to need a stored shape, a new argument of `run`, or a docstring change.
- Tests and agents write temporary files only through `tempfile` or `tmp_path`.
- Process safety: never `pkill`, `killall` or `kill` by pattern; stop a stuck test with `timeout`.

## Review Focus

Each line is already pinned by a test in the existing file; this card adds none (the card forbids new tests), so the
task runs each by `-k` before and after the change.

1. A canceled run with a parked subtask: the cancel comment names the branch of the answered rows, not of a stale
   copy. Pinned by `test_the_cancel_comment_names_the_branch_of_the_recorded_row` (it hands `run` a `recorded` whose
   `a1` row carries the branch `m3/elsewhere` and expects that branch in the comment; with the rows passed through the
   coroutine, the answered rows are those rows). `-k "cancel_comment_names_the_branch"`.
2. Task edits the workflow refuses still raise `CheckpointMismatchError` before any lane, outside the control window,
   with no coroutine made, no agent launched, no lease row left and no final run row. Pinned by
   `test_a_fresh_run_whose_edits_no_longer_resolve_drives_nothing` and
   `test_recorded_edits_that_no_longer_resolve_refuse_the_resume`. `-k "no_longer_resolve"`.
3. An error of the supervisor factory or of a lane (including `KeyboardInterrupt` and a plain `BaseException`)
   propagates unchanged with no final row and no comment. Pinned by
   `test_the_lanes_raising_leaves_no_final_row_and_no_comment`. `-k "lanes_raising"`.
4. The order of the warnings in the report: the recorded stage's, the start flush's, the lanes', then the comments'.
   Pinned by `test_the_warnings_are_one_list_start_flush_lanes_then_comments` and
   `test_a_story_the_board_refuses_to_open_again_is_the_first_warning_of_the_report`.
   `-k "warnings_are_one_list or first_warning_of_the_report"`.
5. A resumed run keeps `resumed` and `took_over` in every report shape (clean, paused, canceled, escalated,
   Integrate-escalated). Pinned by `test_a_resume_reports_resumed_and_took_over_on_every_shape`.
   `-k "resumed_and_took_over"`.

## File structure

- Modify `unlit/modules/runs/application/services/milestone_engine_service.py`:
  - import `StoryRun` and `SubtaskRun` beside `Run` from `unlit.modules.runs.domain.models`;
  - a module-level private alias `_Rows` for `dict[str, tuple[StoryRun, dict[str, SubtaskRun]]]`;
  - `run`: the supervisor-plan and `supervise` block becomes a call of the new coroutine, and the end reads the
    answered `pre` and `rows`;
  - a new private method `MilestoneEngineService._supervised` directly after `run`;
  - `_comment_cancels(pre, poster, rows, outcomes, payload)`: takes the answered rows in place of `recorded`.

No new file. Nothing under `tests/` changes.

---

### Task 1: the lanes of a run are driven in a private coroutine that answers the outcomes, the preflight and the rows

**Files:**
- Modify: `unlit/modules/runs/application/services/milestone_engine_service.py:45` (models import),
  `:61` (new `_Rows` alias after `_WORKFLOWS`), `:232-258` (`run`'s lane block and cancel end), a new method after
  `run` (after `:294`), `:306-320` (`_comment_cancels`)
- Test (unchanged, the proof): `tests/modules/runs/application/services/test_milestone_engine_service.py`

**Interfaces:**
- Consumes (unchanged, existing):
  - `supervisor_plan(stories, levels, rows, *, branch_prefix: str, base_branch: str, checkpoints: Mapping[str, Any] |
    None = None) -> SupervisorPlan` (`unlit/modules/runs/application/logic/supervisor_plan.py:10`);
  - `SuperviseService.supervise(plan, *, repo_dir: Path, commands: Sequence[str], allow_no_verification: bool,
    task_digest: str, max_concurrent: int, stop: StopSignal, slots: asyncio.Semaphore | None = None, watch=None) ->
    list[LaneOutcome]` (`unlit/modules/runs/application/services/supervise_service.py:37`); `watch` is not passed;
  - `RunRecords.controlled_async[T](work: Awaitable[T], *, token: str, stop: StopSignal) -> T`
    (`unlit/modules/runs/application/ports/run_records.py:83`);
  - `RecordedMilestoneRun.rows: dict[str, tuple[StoryRun, dict[str, SubtaskRun]]]`,
    `RecordedMilestoneRun.checkpoints: dict[str, RunCheckpoint] | None` (`unlit/modules/runs/domain/preflight.py:40`).
- Produces (card 4.9b turns its body into a loop):
  - `async def MilestoneEngineService._supervised(self, pre: MilestonePreflight, rows: _Rows, checkpoints:
    dict[str, RunCheckpoint] | None, supervise: SuperviseService, stop: StopSignal, *, commands: tuple[str, ...],
    allow_no_verification: bool, task_digest: str, slots: asyncio.Semaphore | None) -> tuple[list[LaneOutcome],
    MilestonePreflight, _Rows]`;
  - `_comment_cancels(pre: MilestonePreflight, poster: RunCommentService, rows: _Rows, outcomes:
    Sequence[LaneOutcome], payload: dict[str, Any]) -> None`;
  - `_Rows = dict[str, tuple[StoryRun, dict[str, SubtaskRun]]]` (module-level, private).

- [ ] **Step 1: Run the existing file to see it green before the change (the card's stand-in for a failing test)**

The card forbids new tests: the behavior does not change, and the existing 54 test functions (97 collected items)
pin every end of `run`. So the TDD cycle here is "green before, change, green after". Record the count.

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py`
Expected: `97 passed` (or the count collected today), no failure, no error. If anything fails before you change a line, stop and report
it: the card does not start on a red file.

- [ ] **Step 2: Run the five Review Focus tests by name, to see each selected and green**

Run:

```bash
timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py \
  -k "cancel_comment_names_the_branch or no_longer_resolve or lanes_raising or warnings_are_one_list or first_warning_of_the_report or resumed_and_took_over"
```

Expected: PASS, with at least 1 + 2 + 3 + 1 + 1 + 10 = 18 selected (the `lanes_raising` test has 3 parameters, the
resume-report test 5 x 2). If fewer are selected, a name changed: find it with
`grep -n "def test_" tests/modules/runs/application/services/test_milestone_engine_service.py` and use the right
substring; do not rename a test.

- [ ] **Step 3: Import `StoryRun` and `SubtaskRun`, and add the `_Rows` alias**

In `unlit/modules/runs/application/services/milestone_engine_service.py`, replace line 45:

```python
from unlit.modules.runs.domain.models import Run
```

with:

```python
from unlit.modules.runs.domain.models import Run, StoryRun, SubtaskRun
```

Then replace:

```python
_WORKFLOWS = (CARD_WORKFLOW, "integrate")
```

with:

```python
_WORKFLOWS = (CARD_WORKFLOW, "integrate")

_Rows = dict[str, tuple[StoryRun, dict[str, SubtaskRun]]]
```

- [ ] **Step 4: Make `run` hand the new coroutine to the control window and read the answered preflight and rows**

In `run`, replace exactly this block (lines 232-247 today):

```python
        poster = self._posters(pre.run_id, recorded.token)
        stop = StopSignal()
        supervise = self._supervisors(pre.run_record, poster)
        plan = supervisor_plan(
            pre.plan.stories, pre.levels, recorded.rows, branch_prefix=pre.branch_prefix,
            base_branch=pre.base_branch, checkpoints=recorded.checkpoints,
        )
        task_digest = _run_digests(self._workflow_digests, pre.run_record)[CARD_WORKFLOW]
        outcomes = await self._records.controlled_async(
            supervise.supervise(
                plan, repo_dir=pre.root, commands=tuple(commands), allow_no_verification=allow_no_verification,
                task_digest=task_digest, max_concurrent=pre.max_concurrent, stop=stop, slots=slots,
            ),
            token=recorded.token,
            stop=stop,
        )
```

with:

```python
        poster = self._posters(pre.run_id, recorded.token)
        stop = StopSignal()
        supervise = self._supervisors(pre.run_record, poster)
        task_digest = _run_digests(self._workflow_digests, pre.run_record)[CARD_WORKFLOW]
        outcomes, pre, rows = await self._records.controlled_async(
            self._supervised(
                pre, recorded.rows, recorded.checkpoints, supervise, stop, commands=tuple(commands),
                allow_no_verification=allow_no_verification, task_digest=task_digest, slots=slots,
            ),
            token=recorded.token,
            stop=stop,
        )
```

Why this order: the poster, the stop and the supervisor are made once, in that order, as today; the `task` digest is
resolved before the coroutine object exists, so a refused edit raises `CheckpointMismatchError` outside the control
window with no coroutine made (no "coroutine was never awaited" warning) and no lane driven.

Every read below the block already uses the name `pre`, which now holds the answered preflight; leave those reads as
they are. Then, in the cancel end, replace:

```python
            await _to_completion(partial(_comment_cancels, pre, poster, recorded, outcomes, payload))
```

with:

```python
            await _to_completion(partial(_comment_cancels, pre, poster, rows, outcomes, payload))
```

Leave every other `recorded.` read below the block unchanged: `recorded.token`, `recorded.took_over` (through
`_report` and `_run_end`), `recorded.repair_from` and `recorded.warnings` belong to the hold, not to a plan.

- [ ] **Step 5: Add the private coroutine `_supervised` directly after `run`**

Insert this method inside `MilestoneEngineService`, after the last line of `run` (the `))` that closes the final
`return await _to_completion(partial(_run_end, ...))`) and before the module-level `def _run_digests(`; keep two blank
lines before `def _run_digests(` and one blank line between `run` and `_supervised`:

```python
    async def _supervised(
        self,
        pre: MilestonePreflight,
        rows: _Rows,
        checkpoints: dict[str, RunCheckpoint] | None,
        supervise: SuperviseService,
        stop: StopSignal,
        *,
        commands: tuple[str, ...],
        allow_no_verification: bool,
        task_digest: str,
        slots: asyncio.Semaphore | None,
    ) -> tuple[list[LaneOutcome], MilestonePreflight, _Rows]:
        plan = supervisor_plan(
            pre.plan.stories, pre.levels, rows, branch_prefix=pre.branch_prefix,
            base_branch=pre.base_branch, checkpoints=checkpoints,
        )
        outcomes = await supervise.supervise(
            plan, repo_dir=pre.root, commands=commands, allow_no_verification=allow_no_verification,
            task_digest=task_digest, max_concurrent=pre.max_concurrent, stop=stop, slots=slots,
        )
        return outcomes, pre, rows
```

No docstring and no comment: it is private, like `_board_caught_up`. Keep the annotations: card 4.9b relies on
the answered type. `RunCheckpoint`, `SuperviseService`, `StopSignal`, `LaneOutcome`,
`MilestonePreflight` and `supervisor_plan` are already imported in this file.

- [ ] **Step 6: Make `_comment_cancels` read the branch from the rows it is given**

Replace the whole function (lines 306-326 today):

```python
def _comment_cancels(
    pre: MilestonePreflight,
    poster: RunCommentService,
    recorded: RecordedMilestoneRun,
    outcomes: Sequence[LaneOutcome],
    payload: dict[str, Any],
) -> None:
    for outcome in outcomes:
        if outcome.kind != "stopped" or outcome.subtask is None or outcome.story is None:
            continue
        comment = compose_canceled(
            run_id=pre.run_id,
            card_id=outcome.subtask,
            before_phase=outcome.before_phase,
            branch=recorded.rows[outcome.story][1][outcome.subtask].branch,
            relaunch=with_run_flags(
                f"{relaunch_command(pre.run_record)} {pre.run_record.config.story_id or pre.milestone_card.id}",
                pre.branch_prefix, pre.base_branch, flow_name(pre.run_record.config.task_edits),
            ),
        )
        payload["warnings"].extend(poster.post(comment, pre.root))
```

with:

```python
def _comment_cancels(
    pre: MilestonePreflight,
    poster: RunCommentService,
    rows: _Rows,
    outcomes: Sequence[LaneOutcome],
    payload: dict[str, Any],
) -> None:
    for outcome in outcomes:
        if outcome.kind != "stopped" or outcome.subtask is None or outcome.story is None:
            continue
        comment = compose_canceled(
            run_id=pre.run_id,
            card_id=outcome.subtask,
            before_phase=outcome.before_phase,
            branch=rows[outcome.story][1][outcome.subtask].branch,
            relaunch=with_run_flags(
                f"{relaunch_command(pre.run_record)} {pre.run_record.config.story_id or pre.milestone_card.id}",
                pre.branch_prefix, pre.base_branch, flow_name(pre.run_record.config.task_edits),
            ),
        )
        payload["warnings"].extend(poster.post(comment, pre.root))
```

`RecordedMilestoneRun` stays imported: `recorded`, `run`, `_report` and `_run_end` still use it.

- [ ] **Step 7: Check that the old block is gone and nothing else moved**

Run: `grep -n "supervisor_plan(\|supervise.supervise(\|recorded.rows\|_comment_cancels" unlit/modules/runs/application/services/milestone_engine_service.py`
Expected: `supervisor_plan(` and `supervise.supervise(` appear once each, inside `_supervised`; `recorded.rows`
appears once, in `run`'s call of `self._supervised(`; `_comment_cancels` appears twice (its call with `rows` and its
`def`).

Run: `git diff -M --numstat`
Expected: one line, `milestone_engine_service.py`, about 40 to 60 changed lines in all (stop at 400). No file under
`tests/` listed.

Run: `git diff -U0 unlit/modules/runs/application/services/milestone_engine_service.py | grep -n '"""'`
Expected: no output (no docstring line changed).

- [ ] **Step 8: Run the existing file to see it green after the change**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py`
Expected: the same count as Step 1, all pass. If a test fails, stop and report it with its output; do not edit an
assertion or a helper.

- [ ] **Step 9: Run the five Review Focus tests again by name**

Run:

```bash
timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py \
  -k "cancel_comment_names_the_branch or no_longer_resolve or lanes_raising or warnings_are_one_list or first_warning_of_the_report or resumed_and_took_over"
```

Expected: PASS, the same number selected as in Step 2.

- [ ] **Step 10: Lint and architecture**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no violation. If `pass-through` names `_supervised`, it was written without the `supervisor_plan` call:
put it back as in Step 5. If `no-duplicates` names `run` and `_supervised`, the old `supervisor_plan` and
`supervise.supervise` block was left in `run`: remove it as in Step 4.

- [ ] **Step 11: Commit**

```bash
git add unlit/modules/runs/application/services/milestone_engine_service.py
git commit -m "refactor(runs): the lanes of a run are driven in a coroutine of their own"
```

---

## Self-review

1. **Spec coverage.**
   - Observable 1 (flush and re-roll first, on worker threads, warnings after the recorded stage's): lines 228-231 are
     not touched; pinned by Review Focus 4.
   - Observable 2 (one poster, one stop, one supervisor, in that order, in `run`): Step 4 keeps the three lines in
     place.
   - Observable 3 (digest in `run`, before the window, refused edits before any lane, no plan built): Step 4 resolves
     `task_digest` before `self._supervised(...)` is called; `supervisor_plan` now lives inside the coroutine, so a
     refusal builds no plan; Review Focus 2.
   - Observable 4 (the coroutine's arguments, `supervisor_plan` and `supervise` with today's arguments, answers
     `(outcomes, pre, rows)`): Step 5; `max_concurrent=pre.max_concurrent` and `commands` as the tuple `run` built.
   - Observable 5 (coroutine object to `controlled_async` with `token` and `stop`, answer unpacked): Step 4.
   - Observable 6 (every end reads the answered `pre`; cancel comments read the answered rows; hold values from
     `recorded`): Step 4 rebinds `pre` and passes `rows` to `_comment_cancels`; Step 6; Review Focus 1 and 5.
   - Observable 7 (errors and cancellation unchanged): the coroutine raises inside `controlled_async`, which lets
     the work's error propagate; Review Focus 3, and `test_the_hold_is_released_on_every_exit` and the Integrate
     cancellation tests in the full file run (Steps 1 and 8).
   - Shape: private `async def` method, 3-tuple with `list[LaneOutcome]` (the type `supervise` answers), rows passed
     to `_comment_cancels` (the preferred option), real work, no duplication: Steps 3-6, checked in Steps 7 and 10.
   - Tests: no test added or changed; the existing file before and after: Steps 1, 2, 8, 9. Gates: Step 10 plus the
     verify step.
   - Files and out of scope: only `milestone_engine_service.py`; no `replans`, watch, loop, docstring, signature or
     `__init__` change; Step 7 checks the diff and the docstrings.
   - Stop conditions: Steps 1, 7 and 8 name them (400 lines, a failing test).
2. **Placeholder scan.** No "TBD", "TODO", "similar to", or step without its code or command.
3. **Type consistency.** `_Rows` is defined in Step 3 and used in Steps 5 and 6; `_supervised`'s parameters in
   Step 5 match the call in Step 4 (`pre, recorded.rows, recorded.checkpoints, supervise, stop` positional, then
   `commands=`, `allow_no_verification=`, `task_digest=`, `slots=` by keyword); `_comment_cancels(pre, poster, rows,
   outcomes, payload)` matches its call in Step 4.
4. **Review Focus.** The five lines the spec's handoff asks for are each pinned by an existing test, run by `-k` in
   Steps 2 and 9; no new test is added, by the card's rule.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text e48db2db -->
