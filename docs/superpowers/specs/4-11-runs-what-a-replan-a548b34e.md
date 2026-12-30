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
