# 4.11 runs: what a replan writes before the next round starts

Card `a548b34e`, milestone live-board-3, plan key `live-board-3/engine-rounds`. First half of plan card 4.11: the
steps, the known faults, the rows in force. The checkpoints and the levels are card 4.12.

Parent design: `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on branch `docs/live-board-3-spec`
(read with `git show docs/live-board-3-spec:<path>`). Line numbers below are of that file.

## Goal

When a milestone run with `replans` plans again between two rounds, the next round starts on a board and with rows
that are ready for the new plan: the marks the board missed are written, the stories that gained an open card are
open, a story whose last open card was canceled is rolled up, and every row any outcome can name is still in the rows
in force. A fault the start accepted is told once, however many replans meet it.

## Inherited constraints

| Constraint | Source |
|---|---|
| `R-ONCE`: a card this run built is not built again because the board missed its `done` mark. | design l.215 |
| `R-REOPEN`: a card added under a `done` story is run; the story is opened on the board when the plan is accepted; a replan calls the same code as the resume. | design l.218 |
| `R-REPORT`: a run that planned again reports every completed card once (this card: and every warning of its rounds). | design l.226 |
| `R-KNOWN`: what the first plan accepted about untouched stories is a warning, recorded as `board_fault_known` and put in the report. | design l.229, D14 l.444-446 |
| The resume's catch-up is `_board_caught_up`: `MarkRepairService.repair` for each card of `missed_marks`, then `RepositoryUpkeepService.reopen_stories(reopened_stories(...))`. | design §3.1 l.259-262 |
| A story `done` at the start stays closed unless it gained an open card; then it is opened as a resume opens it. | design D14 l.447-451 |
| In every round: `_board_caught_up(new)`, `record_plan`, `reroll_stale_stories`; warnings kept as each step returns them; each new text of `new.warnings` one `board_fault_known` notice, kept once; rows in force are the earlier rounds' rows with the new rows over them. | design §6.2 l.593-605 |
| Repairs of marks and reopened stories run in every round; orphan attempts, `reopen_rows`, digest checks and git refresh do not. | design §6.3 l.635-636 |
| `board_fault_known`: no new event kind; a `warning` notice, once per run for each text; the text is in the report's `warnings`, once. | design l.749 |

Where the design differs from the card, the card is right. In particular the design's `prepare` argument of
`ReplanService.replan` (l.572, l.601) does not exist: the engine makes the three steps itself, after `replan`
answers a new preflight, each on a worker thread through `_to_completion`. `replan_service.py` is not changed.

## Behavior

All of it is in `MilestoneEngineService._supervised` (and what `run` makes of its answer), for a milestone run with
`replans` and no story id. A story run, and a run without `replans`, behave exactly as today.

### B1. The steps, in this order

When `replans.replan(...)` answers a `MilestonePreflight` `new` that is not the preflight in force:

1. `self._board_caught_up(new)`, on a worker thread (`_to_completion`). It is the very method the recorded stage
   calls: for each `(story, cards)` of `missed_marks(new.milestone_card, new.plan)` the marks are repaired, then the
   stories of `reopened_stories(new.milestone_card, new.plan)` are written `in_progress` on the board.
2. `self._plans.record_plan(new.levels, root=new.root, branch_prefix=new.branch_prefix)`, on a worker thread.
3. `self._upkeep.reroll_stale_stories(new.plan.stories, new.root)`, on a worker thread: a story of the new plan that
   is not closed and has no remaining subtask is rolled up to `done` through its last done subtask.
4. The fault texts (B2), recorded on a worker thread.

Then `new` is the preflight in force and the next round starts. The warnings a step answers are added to the run's
round warnings as soon as that step returns, before the next step starts.

When `replan` answers the preflight in force, `None` or `PlanRefused`, none of the steps runs: no mark, no story
write, no plan rows, no re-roll, no notice.

An exception of any step propagates unchanged out of `run`, as an exception of a plan's record does today (no final
run row, no run-end comment). A refusal while the steps run is card 4.13.

### B2. Faults the start accepted are told once

The run keeps, for its whole life, the set of fault texts it has met. Before the first replan the set is empty (the
first preflight of a run carries `warnings == ()`: a fresh run's start gives no `accepted`, and a resume's first
plan is the full judgment).

For each text of `new.warnings`, in order, that is not in the set: the text is added to the set, one notice
`record_notice("warning", {"code": "board_fault_known", "text": <the text>})` is recorded (no story id, no card
id), and the text is added once to the round warnings. A text already in the set, met in this round or an earlier
one, records nothing and adds nothing. The notices are recorded through `_to_completion`, so they run in the run's
copied context (the hold), as `ReplanService` records its own notices.

### B3. The report's warnings

The report's `warnings` (every end: cancel, lane escalation, pause, Integrate escalation, done) is one list, in this
order: the recorded stage's, the start flush's, the start re-roll's, then the round warnings of each replan in the
order the replans happened (for one replan: the catch-up's, then the re-roll's, then its new fault texts), then the
lanes' in wave order, then Integrate's, then the engine's comments'. A run that never plans again has no round
warnings, so its report is unchanged.

### B4. The rows in force

After a replan, the rows in force are the earlier rows with the rows `record_plan` answered over them:

- a story only in the earlier rows keeps its story row and its subtask rows as they were;
- a story in the new rows gets the new story row; its subtask rows are the earlier ones with the new ones over them,
  subtask by subtask (a subtask in both gets the new row; a subtask only in the earlier rows is kept);
- a story only in the new rows is the new entry.

The rows in force are what the next round's `supervisor_plan(..., rows=...)` is given, and what the end of the run
reads (`_comment_cancels` reads `rows[story][1][subtask].branch`). No row of the store is written or changed by the
merge: it is in memory only.

### B5. Docstrings

`run`'s docstring changes where it says "A new preflight has its plan recorded on a worker thread (story and subtask
rows only)" and where it lists the report's `warnings`: it states B1 to B4 as contract (the four steps and their
order, each on a worker thread; new fault texts one `board_fault_known` notice and one warning each per run; the
rows in force; the order of `warnings`).

## Tests

All five are in `tests/modules/runs/application/services/test_milestone_engine_service.py`, tier: application
service through the wired program (`a_board`, `drive`, `w.replans()`), because the behavior is the engine's loop
over a real board, real store and real `git` in the sandbox, with only the agent, the child processes and the clock
faked; no lower tier sees a round. Each test is red on the code before the change.

1. `test_a_card_added_under_a_done_story_is_built_and_the_story_is_in_progress_before_its_lane_starts`
   (`R-REOPEN`). Board `a_story("A", "a1")`, `a_story("B", "b1", done=["B", "b1"])`, with `finished(w, "b1")` so
   that `b1` is a real link when the replan judges `B` (touched). While `a1` is implemented, `joined` adds `b2` under
   `B`, blocked by `b1`. An effect on `("b2", "explore")` (the first of `TASK_PHASES`) records `w.statuses()["B"]`.
   Expected: the status read there is `in_progress`; `b2`'s phases are `TASK_PHASES` once; `b2` is in
   `report["completed"]`; `run_rows(w) == ["started", "done"]`. Today the story is never opened.
2. `test_a_story_whose_last_open_card_was_canceled_is_rolled_up`. Board `a_story("A", "a1")`,
   `a_story("B", "b1", "b2", blocked_by=["A"], done=["b1"])`, `finished(w, "b1")`. While `a1` is implemented,
   `marked(w, "b2", "canceled")`. `B`'s lane yields before `b2` (drift), the replan plans `B` with no remaining
   subtask. Expected: `"b2" not in launched(w)`; `w.statuses()["B"] == "done"` at the end; the run ends `done`.
   Today nothing re-rolls `B` after the start. If the board itself rolls `B` up on the cancel, so that the test is
   green before the change, the engineer stops and reports it instead of weakening the test.
3. `test_a_built_card_the_board_shows_in_progress_is_marked_before_the_next_round_and_not_driven` (`R-ONCE`).
   Board `a_story("A", "a1")`, `a_story("B", "b1", blocked_by=["A"])`. While `b1` is implemented (`a1` built and
   `done`), the effect does `marked(w, "a1", "in_progress")` and then `joined` adds `b2` under `B`, blocked by `b1`.
   An effect on `("b2", "explore")` records `w.statuses()["a1"]`. Expected: that status is `done`;
   `phases(w).count(("a1", "implement")) == 1`; the report's `warnings` holds
   `f"re-applied the mark 'done' on {w.ids['a1']}: the board said 'in_progress'"` exactly once.
4. `test_the_rows_of_a_story_the_new_plan_does_not_plan_are_still_there`. Board `a_story("A", "a1")`,
   `a_story("B", "b1", blocked_by=["A"])`. While `b1` is implemented, `joined` adds `b2` under `B`, blocked by `b1`.
   A supervisor subclass in the test file (shaped like `KeywordsSeen`, handed through `drive(..., supervisors)`)
   keeps the `plan.rows` of each `supervise` call. Expected: two calls; in the second, `rows[A]` is there and
   `rows[A][1][a1].branch == branch(w, "a1")` (story `A`, finished in round 1, is not planned again), and
   `rows[B][1]` holds both `b1` (from round 1) and `b2` (from round 2), with `b2`'s branch `branch(w, "b2")`. Today
   the second call's rows lack `A` and `b1`.
5. `test_a_fault_from_the_start_is_one_notice_and_one_warning_over_two_replans` (`R-KNOWN`). Board
   `a_story("A", "a1")`, `a_story("C", "c1", "c2", done=["C", "c1"])`, no branch for `c1`: the fresh start plans `C`
   closed and accepts the missing link. While `a1` is implemented `joined` adds `a2` (blocked by `a1`); while `a2` is
   implemented `joined` adds `a3` (blocked by `a2`): two replans, neither touching `C`, each answering the same
   warning that starts with `on the board since the run started: `. Expected: among `written(w, "warning")` exactly
   one payload has `code == "board_fault_known"`, and its `text` starts with that prefix; that text is in
   `report["warnings"]` exactly once; `c2` is never launched; `w.statuses()["C"] == "done"`;
   `report["completed"] == [a1, a2, a3]`.

Each board change is made from inside a phase with `playing(w, calls=...)`, one lane at a time (stories ordered by
`blocked_by`, `max_concurrent` 1), so no two effects change the board at once. `calls` is keyed by titles `w.ids`
holds when `playing` is called; an effect that needs a card added by `joined` (tests 1, 3, 5) adds it to the
agent's `calls` after the join, as `asked_at_a3` does. No test sleeps or reads the wall clock; `w.replans()` is
given no pause, so a run that waits fails the test.

## Out of scope

- The `checkpoints` of each round and the levels in force (`carried_levels`), and their tests
  `test_a_resumed_runs_checkpoint_is_continued_once_and_not_after_a_replan` and
  `test_the_reports_levels_hold_a_story_finished_before_the_replan`: card 4.12.
- A board, lock or store refusal while the steps run, and the design's `prepare` inside the board's write lock:
  card 4.13.
- The ends of a run after replans (`PlanRefused` end, `run_total`, D13): cards 4.14 to 4.16.
- Any change to `replan_service.py`, `milestone_preflight_service.py`, `built_tree.py`, `domain/` or `runstore`.

## Stop conditions

- A step needs a board or store call the recorded stage does not make. (Checked: the three steps call only
  `MarkRepairService.repair`, `RepositoryUpkeepService.reopen_stories`, `PlanRecordService.record_plan` and
  `RepositoryUpkeepService.reroll_stale_stories`, all made by the recorded stage or `run` today; `record_notice` is
  ordered by the card itself and already used by `ReplanService`. Not met.)
- An existing test fails, or a new test is green before the change.
- `git diff -M --numstat` shows more than 400 changed lines, specs and plans not counted. Split point: B1 to B3
  (steps, faults, warnings; tests 1, 2, 3, 5) in one card, B4 (rows; test 4) in another.

## For the planner

### Global constraints

- Files: only `unlit/modules/runs/application/services/milestone_engine_service.py` and
  `tests/modules/runs/application/services/test_milestone_engine_service.py`. About 170 lines; aim at 300 at most.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
- Nothing stored changes shape: no new field, table, event kind, run status, command, option or exit code.
- Tests run real code wired as `bootstrap/` wires it; nothing added to `tests/fakes/`; no sleep, no wall clock.
- The merge of rows is a module-level private function of the service file (like `_run_digests`), reached through
  the engine's tests; mind `xarch` `dead-code.untested`, `pass-through`, `no-duplicates`.
- `_supervised` gives `run` the round warnings (for example as one more element of its answer); `run` places them
  as B3 says.
- In a step run only: `uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py`
  (or `-k`), `uv run ruff check`, `uv run xarch check --strict`. Never the whole suite or a whole folder.

### Review Focus candidates

1. A replan that answers the preflight in force after an earlier new one: no step, no notice, no warning added.
2. Two different fault texts in one replan, then one of them again with a third in the next: three notices in all,
   each text once in the report, in the order met.
3. A subtask whose row is in both the earlier and the new rows: the new row wins (its branch and status).
4. A run ended by a cancel after a replan: the cancel comments and the report still carry the round warnings.
5. A story run or a run without `replans`: the report's `warnings` and the rows are exactly today's.

---

# 4.11 runs: What a Replan Writes Before the Next Round Starts — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** When a milestone run with `replans` plans again, the engine catches the board up, records the new plan,
re-rolls stale stories and tells each new start fault once before the next round, and keeps the earlier rounds' rows
in force under the new ones.

**Architecture:** Everything happens in `MilestoneEngineService._supervised` in
`unlit/modules/runs/application/services/milestone_engine_service.py`. It gets two module-level private functions,
`_rows_over` (the rows merge) and `_tell_known` (the `board_fault_known` notices), and answers one more element, the
round warnings, which `run` puts into the report's `warnings` right after the start re-roll's. Every step runs on a
worker thread through the file's own `_to_completion`.

**Tech Stack:** Python 3.13, asyncio, pytest (application tier through the wired program), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/4-11-runs-what-a-replan-a548b34e.md` (prepended above).

## Global Constraints

- Files: only `unlit/modules/runs/application/services/milestone_engine_service.py` and
  `tests/modules/runs/application/services/test_milestone_engine_service.py`. About 200 changed lines; 300 at most;
  stop and report above 400.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
- Nothing stored changes shape: no new field, table, event kind, run status, command, option or exit code.
- Tests run real code wired as `bootstrap/` wires it; nothing added to `tests/fakes/`, `milestone_program.py` or
  `wired.py`; no sleep, no wall clock.
- `replan_service.py`, `milestone_preflight_service.py`, `built_tree.py`, `domain/` and `runstore` are not changed.
- In a step run only: `uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py`
  (or with `-k`), `uv run ruff check`, `uv run xarch check --strict`. Never the whole suite or a whole folder.
- Every new test is red on the code before its task's change. If one is green before the change, stop and report.
- `test_a_story_whose_last_open_card_was_canceled_is_rolled_up`: if it is green before the change (the board rolled
  `B` up by itself), stop and report it; do not weaken the test.

## Measured before this plan was written

The planner ran every test below against today's code and against the code of this plan, in this worktree, and then
reverted both files:

- before the change all eight new tests fail, each on the assertion that pins this card's behavior (status
  `done` instead of `in_progress`, `todo` instead of `done`, `in_progress` instead of `done`, `KeyError` on `A`'s
  rows, no `board_fault_known` notice, a missing round warning);
- after the change all eight pass, the 114 tests already in the file pass, and `ruff check` and
  `xarch check --strict` are clean; `git diff --numstat` was 154 + 7 lines of tests and 29 + 7 lines of the service.

One deviation from the spec, measured: the spec's test 5 board (`C` with `c1` and `c2`, `C` and `c1` done, no
branch at all) ends **escalated at Integrate**, `story tip m3/task-c2-… does not exist`, because Integrate merges
every story of the plan, the closed `C` included, at its tip (`c2`'s branch). The report of that end has no
`completed`, so the spec's `report["completed"] == [a1, a2, a3]` cannot hold on that board, before or after this
card. The plan gives `c2` a branch (`finished(w, "c2")`); `c1` still has none, so the start still accepts the
missing link of `c1` and both replans still answer the same `on the board since the run started: ` warning. The
test stays red before the change (no notice) and pins everything the spec asks.

## Review Focus

1. A replan that answers the preflight in force after an earlier new one (the last replan of every run that planned
   again): no step, no notice, no warning added. Pinned by the counts of tests 3 and 5 (each text once, each mark
   once), since every run in them ends on a replan that answers `pre`.
2. Two different fault texts in one replan, met again in the next: one notice and one warning each, in the order
   met. Task 2 adds `test_two_faults_from_the_start_are_one_notice_each_in_the_order_met`.
3. A subtask whose row is in both the earlier and the new rows: the new row wins; a subtask only in the earlier rows
   is kept, before the new ones. Task 1 adds
   `test_a_subtask_planned_in_both_rounds_has_the_new_rounds_row_and_a_built_one_keeps_its_own`.
4. A run ended by a cancel after a replan: the report still carries the round warnings. Task 2 adds
   `test_a_cancel_after_a_replan_reports_the_replans_warnings`.
5. A story run or a run without `replans`: the report's `warnings` and the rows are exactly today's. Pinned by the
   existing `test_the_warnings_are_one_list_start_flush_lanes_then_comments`, `test_a_story_run_never_plans_again`
   and `test_an_engine_with_no_replans_plans_once`, which must stay green unchanged.

---

### Task 1: The rows in force are the earlier rows with the new ones over them (B4)

**Files:**
- Modify: `unlit/modules/runs/application/services/milestone_engine_service.py` (`run` docstring, lines 216-218;
  `_supervised`, lines 350-352; new function after `_run_digests`, after line 362)
- Test: `tests/modules/runs/application/services/test_milestone_engine_service.py` (append at the end of the file)

**Interfaces:**
- Consumes: `_Rows = dict[str, tuple[StoryRun, dict[str, SubtaskRun]]]` (line 65 of the service, unchanged);
  `PlanRecordService.record_plan(levels, *, root, branch_prefix) -> _Rows`; `SupervisorPlan.rows`.
- Produces: `_rows_over(earlier: _Rows, new: _Rows) -> _Rows` (module-level, private, in the service file); in the
  test file, `Rows`, `RowsSeen(SuperviseService)` and `rows_seen(w: Wired, seen: list[Rows]) -> SuperviseFactory`.

- [ ] **Step 1: Write the failing tests**

Append to the end of `tests/modules/runs/application/services/test_milestone_engine_service.py` (every name used is
already imported or defined in the file: `StoryRun`, `SubtaskRun`, `SuperviseService`, `GraphRunner`, `LaneService`,
`SupervisorPlan`, `LaneOutcome`, `SuperviseFactory`, `Any`, `Wired`, `CardSeed`, `a_board`, `a_story`, `playing`,
`joined`, `rechained`, `branch`, `drive`, `of_m`):

```python
Rows = dict[str, tuple[StoryRun, dict[str, SubtaskRun]]]


class RowsSeen(SuperviseService):
    """A supervisor that adds the rows of the plan of each `supervise` call to `seen` before it supervises."""

    def __init__(self, graph: GraphRunner, lane: LaneService, seen: list[Rows]) -> None:
        super().__init__(graph, lane)
        self.seen = seen

    async def supervise(self, plan: SupervisorPlan, **given: Any) -> list[LaneOutcome]:
        self.seen.append(plan.rows)
        return await super().supervise(plan, **given)


def rows_seen(w: Wired, seen: list[Rows]) -> SuperviseFactory:
    """The supervisors of `w`, each adding the rows of the plan of its calls to `seen`."""
    return lambda run, poster: RowsSeen(w.app.ports.runs.graph, w.lanes(run, poster), seen)


def test_the_rows_of_a_story_the_new_plan_does_not_plan_are_still_there():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    playing(w, calls={("b1", "implement"): lambda: joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))})
    seen: list[Rows] = []

    drive(w, of_m(w), rows_seen(w, seen), replans=w.replans())

    assert len(seen) == 2
    rows = seen[1]
    a, b = w.ids["A"], w.ids["B"]
    assert rows[a][1][w.ids["a1"]].branch == branch(w, "a1")
    assert set(rows[b][1]) == {w.ids["b1"], w.ids["b2"]}
    assert rows[b][1][w.ids["b2"]].branch == branch(w, "b2")


def test_a_subtask_planned_in_both_rounds_has_the_new_rounds_row_and_a_built_one_keeps_its_own():
    w = a_board(a_story("A", "a1", "a2"))

    def insert() -> None:
        joined(w, CardSeed("a2b", parent="A", blocked_by=["a1"]))
        rechained(w, "a2", "a2b")

    playing(w, calls={("a1", "implement"): insert})
    seen: list[Rows] = []

    drive(w, of_m(w), rows_seen(w, seen), replans=w.replans())

    a, a2 = w.ids["A"], w.ids["a2"]
    assert [rows[a][1][a2].base_branch for rows in seen] == [branch(w, "a1"), branch(w, "a2b")]
    assert list(seen[1][a][1]) == [w.ids["a1"], a2, w.ids["a2b"]]
    assert seen[1][a][0].tip_branch == branch(w, "a2")
```

Why these shapes: in the first test `A` is finished in round 1, so the replan plans only `B` and `record_plan`
answers rows for `B` with only `b2` (it records remaining subtasks only); today the second call's rows lack `A` and
`b1`. In the second, round 1 records `a1` and `a2` (base `a1`'s branch); the replan records `a2b` and `a2` again
(base `a2b`'s branch); the merged subtask rows keep the earlier order and put the new subtask last.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k "rows_of_a_story or planned_in_both"`
Expected: 2 failed — the first with `KeyError` on `A`'s id at `rows[a]`, the second at
`list(seen[1][a][1])` (today `[a2b, a2]`, no `a1`).

- [ ] **Step 3: Write the merge**

In `unlit/modules/runs/application/services/milestone_engine_service.py`, add after `_run_digests` (after line 362,
before `def _comment_cancels(`):

```python
def _rows_over(earlier: _Rows, new: _Rows) -> _Rows:
    merged = dict(earlier)
    for story_id, (story_row, subtasks) in new.items():
        kept = earlier[story_id][1] if story_id in earlier else {}
        merged[story_id] = (story_row, {**kept, **subtasks})
    return merged
```

In `_supervised`, replace

```python
            rows = await _to_completion(partial(
                self._plans.record_plan, new.levels, root=new.root, branch_prefix=new.branch_prefix,
            ))
```

with

```python
            rows = _rows_over(rows, await _to_completion(partial(
                self._plans.record_plan, new.levels, root=new.root, branch_prefix=new.branch_prefix,
            )))
```

In `run`'s docstring, replace

```
        `PlanRefused`. A new preflight has its plan recorded on a worker thread (story and subtask rows only) and is in
        force for the next round. No lease is taken or released between rounds;
```

with

```
        `PlanRefused`. A new preflight has its plan recorded on a worker thread (story and subtask rows only) and is in
        force for the next round. The rows in force are then the earlier rows with the recorded ones over them: a
        story the new plan records has its new story row and the earlier subtask rows with the new ones over them,
        subtask by subtask; a story it does not record keeps its rows. The merge is in memory only. No lease is taken
        or released between rounds;
```

(keep the rest of that docstring line, `the run row is written \`started\` once, ...`, as it is, reflowed to the
120-column limit if needed).

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k "rows_of_a_story or planned_in_both or replan or added or inserted or canceled_before"`
Expected: all selected PASS.

Then: `uv run ruff check` and `uv run xarch check --strict`. Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/services/milestone_engine_service.py tests/modules/runs/application/services/test_milestone_engine_service.py
git commit -m "feat(runs): the rows in force after a replan keep the earlier rounds' rows"
```

---

### Task 2: The replan's steps, the faults told once, and the report's warnings (B1, B2, B3, B5)

**Files:**
- Modify: `unlit/modules/runs/application/services/milestone_engine_service.py` (`run`: docstring lines 216-218
  as left by Task 1, 239-241, the `controlled_async` call at 255-262; `_supervised`: return type line 324, the
  locals at 328-329, the three `return` lines, the steps after `new`; new function `_tell_known` after
  `_rows_over`)
- Test: `tests/modules/runs/application/services/test_milestone_engine_service.py` (`asked_at_a3` at lines
  1517-1525 rewritten over a new helper `calling`; tests appended at the end)

**Interfaces:**
- Consumes: `_rows_over` (Task 1); `self._board_caught_up(pre: MilestonePreflight) -> list[str]` (line 184,
  unchanged); `RepositoryUpkeepService.reroll_stale_stories(stories, root) -> list[str]`;
  `RunRecords.record_notice(kind, payload, *, story_id=None, card_id=None) -> None`;
  `MilestonePreflight.warnings: tuple[str, ...]`.
- Produces: `_supervised(...) -> tuple[list[LaneOutcome], MilestonePreflight, _Rows, list[str]]`, the fourth
  element the round warnings; `_tell_known(records: RunRecords, faults: Sequence[str]) -> None`; in the test file,
  `calling(w: Wired, title: str, phase: str, call: Call) -> None` and `KNOWN`.

- [ ] **Step 1: Add the `calling` helper and rewrite `asked_at_a3` over it**

In the test file, replace

```python
def asked_at_a3(w: Wired, steer: Steering, command: Command) -> Call:
    """A call that, made once `a3` joined, has `command` asked of the run's own stop while the agent explores `a3`."""

    def ask() -> None:
        agent = w.fakes.launcher.agent
        assert isinstance(agent, CallingAgent)
        agent.calls[(w.ids["a3"], "explore")] = lambda: steer.stop.request(command)

    return ask
```

with

```python
def calling(w: Wired, title: str, phase: str, call: Call) -> None:
    """From now on the agent of `w` calls `call` before it plays a launch of `phase` for the card `title`, a title
    `w.ids` holds when this is called."""
    agent = w.fakes.launcher.agent
    assert isinstance(agent, CallingAgent)
    agent.calls[(w.ids[title], phase)] = call


def asked_at_a3(w: Wired, steer: Steering, command: Command) -> Call:
    """A call that, made once `a3` joined, has `command` asked of the run's own stop while the agent explores `a3`."""
    return lambda: calling(w, "a3", "explore", lambda: steer.stop.request(command))
```

Run: `uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k "cancel_after_a_replan or pause_in_a_round"`
Expected: 2 passed (the two users of `asked_at_a3` behave as before).

- [ ] **Step 2: Write the failing tests**

Append to the end of the test file (`finished`, `marked`, `launched`, `phases`, `written`, `run_rows`, `Steering`,
`TASK_PHASES` are already imported):

```python
def test_a_card_added_under_a_done_story_is_built_and_the_story_is_in_progress_before_its_lane_starts():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", done=["B", "b1"]))
    finished(w, "b1")
    seen: list[str] = []

    def add_b2() -> None:
        joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))
        calling(w, "b2", "explore", lambda: seen.append(w.statuses()["B"]))

    playing(w, calls={("a1", "implement"): add_b2})

    report = drive(w, of_m(w), replans=w.replans())

    assert seen == ["in_progress"]
    assert [phase for title, phase in phases(w) if title == "b2"] == list(TASK_PHASES)
    assert w.ids["b2"] in report["completed"]
    assert run_rows(w) == ["started", "done"]


def test_a_story_whose_last_open_card_was_canceled_is_rolled_up():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", "b2", blocked_by=["A"], done=["b1"]))
    finished(w, "b1")
    playing(w, calls={("a1", "implement"): lambda: marked(w, "b2", "canceled")})

    drive(w, of_m(w), replans=w.replans())

    assert "b2" not in launched(w)
    assert (w.statuses()["B"], run_rows(w)) == ("done", ["started", "done"])


def test_a_built_card_the_board_shows_in_progress_is_marked_before_the_next_round_and_not_driven():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    seen: list[str] = []

    def undo_a1_and_add_b2() -> None:
        marked(w, "a1", "in_progress")
        joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))
        calling(w, "b2", "explore", lambda: seen.append(w.statuses()["a1"]))

    playing(w, calls={("b1", "implement"): undo_a1_and_add_b2})

    report = drive(w, of_m(w), replans=w.replans())

    mark = f"re-applied the mark 'done' on {w.ids['a1']}: the board said 'in_progress'"
    assert (seen, phases(w).count(("a1", "implement")), report["warnings"].count(mark)) == (["done"], 1, 1)


KNOWN = "on the board since the run started: "


def joining_a2_then_a3(w: Wired) -> None:
    """While `a1` is implemented, `a2` joins the story `A`, blocked by `a1`; while `a2` is implemented, `a3` joins it,
    blocked by `a2`: two replans."""

    def add_a2() -> None:
        joined(w, CardSeed("a2", parent="A", blocked_by=["a1"]))
        calling(w, "a2", "implement", lambda: joined(w, CardSeed("a3", parent="A", blocked_by=["a2"])))

    playing(w, calls={("a1", "implement"): add_a2})


def test_a_fault_from_the_start_is_one_notice_and_one_warning_over_two_replans():
    w = a_board(a_story("A", "a1"), a_story("C", "c1", "c2", done=["C", "c1"]))
    finished(w, "c2")
    joining_a2_then_a3(w)

    report = drive(w, of_m(w), replans=w.replans())

    [told] = [payload for payload in written(w, "warning") if payload.get("code") == "board_fault_known"]
    assert told["text"].startswith(KNOWN)
    assert report["warnings"].count(told["text"]) == 1
    assert ("c2" not in launched(w), w.statuses()["C"]) == (True, "done")
    assert report["completed"] == [w.ids["a1"], w.ids["a2"], w.ids["a3"]]


def test_two_faults_from_the_start_are_one_notice_each_in_the_order_met():
    w = a_board(
        a_story("A", "a1"), a_story("C", "c1", "c2", done=["C", "c1"]), a_story("D", "d1", "d2", done=["D", "d1"]),
    )
    finished(w, "c2", "d2")
    joining_a2_then_a3(w)

    report = drive(w, of_m(w), replans=w.replans())

    told = [payload["text"] for payload in written(w, "warning") if payload.get("code") == "board_fault_known"]
    assert [text[:len(KNOWN)] for text in told] == [KNOWN, KNOWN]
    assert (w.ids["c1"] in told[0], w.ids["d1"] in told[1]) == (True, True)
    assert [text for text in report["warnings"] if text.startswith(KNOWN)] == told


def test_a_cancel_after_a_replan_reports_the_replans_warnings():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    steer = Steering(w)

    def undo_a1_and_add_b2() -> None:
        marked(w, "a1", "in_progress")
        joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))
        calling(w, "b2", "explore", lambda: steer.stop.request("cancel"))

    playing(w, calls={("b1", "implement"): undo_a1_and_add_b2})

    report = drive(w, of_m(w), steer.supervisors, replans=w.replans())

    mark = f"re-applied the mark 'done' on {w.ids['a1']}: the board said 'in_progress'"
    assert (run_rows(w), report["warnings"].count(mark)) == (["started", "canceled"], 1)
```

Notes for the engineer:
- `calling` must be called after the `joined` that adds the card it names: `w.ids` learns the new id in `joined`.
- The effect on `("b2", "explore")` runs before the lane's `mark_in_progress` step (the bundled `task` workflow marks
  the card after `explore`), so the status it reads is the one the replan left; neither `joined` nor `marked` (the
  board's own `add` and `update`) rolls a story up, only the workflow's `set_card_status` does.
- In the fault tests `c2` (and `d2`) get a branch so Integrate can merge the closed story `C` at its tip; `c1` (and
  `d1`) have none, which is the fault the fresh start accepts and each replan reports as
  `on the board since the run started: …` (see "Measured before this plan was written").

- [ ] **Step 3: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k "done_story_is_built or last_open_card or board_shows_in_progress or fault_from_the_start or two_faults or reports_the_replans"`
Expected: 6 failed —
- `done_story_is_built`: `['done'] == ['in_progress']` (the story is never opened today);
- `last_open_card`: `('todo', [...]) == ('done', [...])`;
- `board_shows_in_progress`: `(['in_progress'], 1, 0) == (['done'], 1, 1)`;
- `fault_from_the_start`: `ValueError: not enough values to unpack (expected 1, got 0)` at `[told] = ...`;
- `two_faults`: `[] == [KNOWN, KNOWN]`;
- `reports_the_replans`: `(['started', 'canceled'], 0) == (['started', 'canceled'], 1)`.

If `last_open_card` passes here, stop and report it (spec stop condition).

- [ ] **Step 4: Write the steps**

In `unlit/modules/runs/application/services/milestone_engine_service.py`:

(a) Add after `_rows_over` (from Task 1):

```python
def _tell_known(records: RunRecords, faults: Sequence[str]) -> None:
    for text in faults:
        records.record_notice("warning", {"code": "board_fault_known", "text": text})
```

(b) In `_supervised`, change the return annotation

```python
    ) -> tuple[list[LaneOutcome], MilestonePreflight, _Rows]:
```

to

```python
    ) -> tuple[list[LaneOutcome], MilestonePreflight, _Rows, list[str]]:
```

(c) Replace

```python
        outcomes: list[LaneOutcome] = []
        while True:
```

with

```python
        outcomes: list[LaneOutcome] = []
        warnings: list[str] = []
        known: set[str] = set()
        while True:
```

(d) Replace the tail of the loop, from the first `return` to the end of `_supervised`:

```python
            if replans is None or watch is None or stop.requested is not None:
                return outcomes, pre, rows
            if any(outcome.kind == "escalated" for outcome in outcomes):
                return outcomes, pre, rows
            new = await replans.replan(
                pre, watch, stop, poster, accepted=accepted, waited=_to_completion, commands=commands,
                allow_no_verification=allow_no_verification,
            )
            if not isinstance(new, MilestonePreflight) or new is pre:
                return outcomes, pre, rows
            rows = _rows_over(rows, await _to_completion(partial(
                self._plans.record_plan, new.levels, root=new.root, branch_prefix=new.branch_prefix,
            )))
            pre, checkpoints = new, None
```

with

```python
            if replans is None or watch is None or stop.requested is not None:
                return outcomes, pre, rows, warnings
            if any(outcome.kind == "escalated" for outcome in outcomes):
                return outcomes, pre, rows, warnings
            new = await replans.replan(
                pre, watch, stop, poster, accepted=accepted, waited=_to_completion, commands=commands,
                allow_no_verification=allow_no_verification,
            )
            if not isinstance(new, MilestonePreflight) or new is pre:
                return outcomes, pre, rows, warnings
            warnings.extend(await _to_completion(partial(self._board_caught_up, new)))
            rows = _rows_over(rows, await _to_completion(partial(
                self._plans.record_plan, new.levels, root=new.root, branch_prefix=new.branch_prefix,
            )))
            warnings.extend(await _to_completion(partial(self._upkeep.reroll_stale_stories, new.plan.stories, new.root)))
            faults = [text for text in dict.fromkeys(new.warnings) if text not in known]
            known.update(faults)
            await _to_completion(partial(_tell_known, self._records, faults))
            warnings.extend(faults)
            pre, checkpoints = new, None
```

(e) In `run`, replace

```python
        outcomes, pre, rows = await self._records.controlled_async(
```

with

```python
        outcomes, pre, rows, rounds = await self._records.controlled_async(
```

and right after that call's closing `)` (before `completed: list[str] = []`) add

```python
        warnings.extend(rounds)
```

(f) In `run`'s docstring, replace the Task 1 text

```
        `PlanRefused`. A new preflight has its plan recorded on a worker thread (story and subtask rows only) and is in
        force for the next round. The rows in force are then the earlier rows with the recorded ones over them: a
```

with

```
        `PlanRefused`, and then nothing more is written for that replan. A new preflight first has, in this order and
        each on a worker thread: the marks the board missed written and the stories that gained an open card written
        `in_progress`, as `recorded` writes them on a resume; its plan recorded (story and subtask rows only); its
        stale stories re-rolled; and each text of its `warnings` the run has not met before recorded as one `warning`
        notice `{"code": "board_fault_known", "text": <text>}` with no story id and no card id, so each text is one
        notice and one warning per run however many replans meet it. Then it is in force for the next round. The
        rows in force are then the earlier rows with the recorded ones over them: a
```

and replace

```
        lease; both precede `bases`, and the run-end comment is composed after them. Its `warnings` is one list: the
        recorded stage's, the start flush's, the re-roll's, the lanes' in wave order, then Integrate's, then the engine's
        comments'. An exception of the supervisor, the lanes, a replan, a watch, a plan's record, the integration factory
```

with

```
        lease; both precede `bases`, and the run-end comment is composed after them. Its `warnings` is one list: the
        recorded stage's, the start flush's, the re-roll's, then for each replan in order the warnings of its marks and
        story writes, of its re-roll and its new fault texts, then the lanes' in wave order, then Integrate's, then the
        engine's comments'. An exception of the supervisor, the lanes, a replan, a watch, a replan's mark, story write,
        re-roll or notice, a plan's record, the integration factory
```

Reflow the touched paragraphs to the 120-column limit without changing their words.

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py`
Expected: every test passes (122: the 114 of the file before this card and the 8 new ones).

Then: `uv run ruff check` and `uv run xarch check --strict`. Expected: `All checks passed!` and `OK: no violations`.
Then: `git diff -M --numstat HEAD~1 -- unlit tests` (Task 1's commit and this task's working tree together): the two
files under 300 changed lines in all (measured by the planner at about 200); above 400, stop and report.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/services/milestone_engine_service.py tests/modules/runs/application/services/test_milestone_engine_service.py
git commit -m "feat(runs): a replan catches the board up, re-rolls and tells each start fault once before the next round"
```

---

## Self-review

1. **Spec coverage.** B1 steps 1-4 and their order: Task 2 Step 4(d), tests `done_story_is_built` (catch-up opens
   the story), `board_shows_in_progress` (marks), `last_open_card` (re-roll), `fault_from_the_start` (notice). No step
   on `pre`/`None`/`PlanRefused`: the early `return` before the steps; Review Focus 1. Exceptions propagate: no
   `try` added. B2: `known` set over the run, `dict.fromkeys` keeps order and drops a repeat inside one replan,
   `_tell_known` through `_to_completion`; tests `fault_from_the_start`, `two_faults`. B3: `warnings.extend(rounds)`
   right after the start re-roll's warnings and before the lanes'; tests `board_shows_in_progress`,
   `reports_the_replans` (cancel end). B4: Task 1. B5: Task 1 Step 3 and Task 2 Step 4(f). Spec tests 1-5 all
   present (test 5 with `finished(w, "c2")`, the measured deviation).
2. **Placeholder scan.** Every code step carries its code; no TBD, no "similar to".
3. **Type consistency.** `_rows_over(earlier: _Rows, new: _Rows) -> _Rows` in both tasks; `_supervised` answers four
   elements in every `return` and `run` unpacks four; `calling(w, title, phase, call)` everywhere; `Rows`,
   `RowsSeen`, `rows_seen` defined once in Task 1 and not used by Task 2.
4. **Review Focus.** Five lines, each pinned by a named test (three new, the rest by counts or existing tests).
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 8602eac1 -->
