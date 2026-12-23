# 11.3 runs: the proof of the mark repair at the real edge — design

## 0. Step limit (read first)

In every step of this card (spec, plan, implement, review) **never run the whole suite** (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/` or `tests/modules`: a step has a 30-minute limit, and the whole suite with
the run's temp folder on disk does not fit in it. Run only:

```
uv run pytest -q tests/modules/runs/application/test_missed_marks.py
uv run ruff check
uv run xarch check --strict
```

The run's own `verify` step runs the full gate after review. The plan must open with this exact first line:

`STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.`

Implement and review obey that line even where a methodology text says to run the project's whole suite.

## 1. What this card delivers

One new test file, `tests/modules/runs/application/test_missed_marks.py`, with two integration tests. They prove,
through the real controller and with the failure made at the real edge, that a `mark_done` the board refused is
written again at the end of the story (parent design, section 11 "The proof", lines 530-535 of
`docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` on `docs/m08-recut-spec`; plan Task 11.3,
lines 1191-1215 of `docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`).

This is a **test-only card**: no production code changes, and no stand-in for `unlit`'s own code. The production code
it proves is already on the branch: `MarkRepairService` (11.1,
`unlit/modules/runs/application/services/mark_repair_service.py`) and the end-of-lane repair in `LaneService` (11.2,
commit `56821ac2`).

## 2. The behavior the tests fix

### 2.1 The board under test

A board seeded the way `tests/modules/runs/application/test_run.py` seeds one (`boarded`, lines 137-142;
`a_story`, lines 127-134): the milestone `MILESTONE_TITLE` (`tests/modules/runs/application/services/board_seeds.py`),
one story `Story 1` under it with two subtasks, `Story 1 subtask 1` and `Story 1 subtask 2`, the second blocked by the
first. Ids come from `SPREAD_UUIDS`, so the milestone is card 1, the story card 2, subtask 1 card 3, subtask 2 card 4
(same rule as `test_run.card`, line 78). The worktrees held through `directories=` are the two subtask branches
(`subtask_branch(PREFIX, SubtaskPlan(<id>, <title>, "todo"))` under `worktree_for(REPO, ...)`) and
`integration_branch(PREFIX)`. `REPO` is located with `w.app.ports.runs.records.locate(REPO)`.

No test module imports from another `test_` module, so the new file defines its own small seeds; it may import from
`tests/fakes/` and `tests/modules/runs/` (non-`test_` modules, e.g. `wired.py`, `board_seeds.py`), per
`uv run xarch where`.

The run is `w.runs.run(StartRun(RunMilestone(<milestone id>, PREFIX), root=REPO, base_branch="main",
commands=("true",)))`, as `test_run.asked` builds it (line 211).

### 2.2 The failure at the real edge

- A holder shared by two `Acts` effects (`tests/fakes/scripted_agent.py`, lines 99-106) owns one real
  `sqlite3` connection to the sandbox's board database `DATA / "unlit" / "unlit.db"` (`DATA` from
  `tests/fakes/edges.py`, line 36).
- **Lock:** the effect of subtask 1's `review` opens the connection with `isolation_level=None` and
  `check_same_thread=False` and runs `BEGIN IMMEDIATE`. `check_same_thread=False` is required: the agent plays from
  whatever thread the launcher uses, and the release may run on another thread than the lock.
- **Release:** the effect of subtask 2's `explore` runs `ROLLBACK` and closes the connection.
- Plays, counted per phase with the last play repeating: `review: [Acts(lock), Passes()]`,
  `explore: [Passes(), Acts(release)]`. Each `Acts` plays `Passes()` after its effect, so both subtasks pass every
  agent phase.
- Between lock and release, the board writes of the walk are subtask 1's `mark_done` (a best-effort
  `set_card_status`, `unlit/modules/workflow/application/logic/bundled_workflows.py`, line 85) and its done comment.
  Each waits the board's busy timeout (`_BUSY_TIMEOUT = 10.0`, `unlit/infra/sql/client.py`, line 12) and fails. The
  board database runs in WAL, so the board's reads (`show`) are not blocked; the run store is the separate
  `runs.db`, so the run's own writes are not blocked.
- The test closes the holder's connection in a `finally` (or fixture teardown) whatever happens, so a test that fails
  before subtask 2's `explore` does not leave the lock held.

### 2.3 What the first run must show

- The controller answers `RunReported(report)`; `report["warnings"]` holds:
  - an entry containing `best-effort phase 'mark_done' failed` (text from
    `unlit/modules/workflow/adapters/workflow_compiler.py`, line 249);
  - the exact entry `re-applied the mark 'done' on <subtask 1 id>: the board said 'in_progress'` (text from
    `mark_repair_service.py`, lines 44-48; `<subtask 1 id>` is the card id, not its title).
  Membership and substring checks only: the detail of the failure (sqlite's message) and other warnings (for example
  a queued comment) are not pinned.
- `w.statuses()` (`tests/modules/runs/application/wired.py`, line 209) reads `done` for `Story 1 subtask 1`,
  `Story 1 subtask 2` and `Story 1`.
- The run store holds exactly one `warning` event whose payload `code` is `mark_repaired` (parent design section 12,
  lines 537-541). Read through `w.app.run_store.connect()` as `wired.events` does (line 439), selecting `payload` of
  the rows with `kind = 'warning'` and decoding the JSON.

### 2.4 What a second run must show

After the first run, the fake clock is advanced (for example `w.fakes.clock.advance(60)`) so the second run gets a run
id of its own (`mint_run_id` is the milestone id and the clock's time). A second run of the same milestone in the same
wired program launches no agent for subtask 1: no launch appended to `w.agent.launches` after the first run has
subtask 1's id among the parts of its `brief` path (briefs live under `RUNS/<run id>/<card id>/<phase>.<n>/`) or
subtask 1's worktree as its `cwd`. The second run's answer is not a refusal (`RunRefused`): the test asserts the type
of result the controller answers for a milestone whose cards are all done, so the test cannot pass because the second
run was refused for an unrelated reason (a run id clash, a live lease).

### 2.5 Error paths the test must not mask

- If the lock surfaces as an uncaught error (the lane escalates, or the run fails) instead of the best-effort
  warning, that is a production fault outside this test-only card: the implementer stops and reports it, and does not
  loosen the test or patch production code here.
- If a board write other than the two named ones falls between lock and release, the run takes one more busy
  timeout; the assertions above still hold. The implementer notes it in the commit body if it happens.

## 3. Tests

| Test | Tier | Why this tier |
|---|---|---|
| `test_a_mark_done_the_board_refused_is_applied_again_at_the_end_of_the_story` | integration (`tests/modules/runs/application/`, mirrors `runs/application/controller.py`) | The claim spans the controller, the lane, the workflow's best-effort step, the board's real SQLite and the run store; only the agent process is scripted. |
| `test_the_next_run_does_not_plan_the_repaired_subtask_again` | integration, same file | The claim is about the next run's census reading the real board the first run repaired. |

Both tests run the locked first run, so each waits about 20 s of real time (two busy timeouts); about 40 s for the
file, run on separate `xdist` workers in the gate. The parent design accepted the wait for this proof (section 13,
question 2, line 553); the alternative it names, a shorter constructor busy timeout, changes production wiring and
is out of scope. Neither test asserts on the wall clock, sleeps, or uses `wait_until`
(`tests/architecture/test_no_wall_clock.py`).

**Fails with:** before 11.2 (`56821ac2`), the board reads `in_progress` for subtask 1, and the second run launches
subtask 1's `explore`. That commit is already on the branch, so the implementer cannot show this failure by running
the test on `HEAD`; instead the implementer confirms the lock really works: the `best-effort phase 'mark_done'
failed` warning is in the report, and the `mark_repaired` event is there. Optionally, running the file on a checkout
of `56821ac2^` shows the stated failure; that is not required.

## 4. Constraints inherited

From the plan's Global Constraints (plan lines 20-43) and the card:

- All three gates green before the commit; in this card's steps only the commands of section 0 are run.
- At most about 300 changed lines; the card is green on its own.
- `uv run xarch where tests/modules/runs/application/test_missed_marks.py` before creating the file.
- No `#` comments in `tests/` (tool directives stay); docstrings state the contract only.
- Tests run real code and fake only the edges. No new `Fake*` class; `architecture/unlit/unlit.yaml`, the guards and
  `tests/architecture/` are not edited.
- Nothing under `tests/scenario/` is edited; no workflow digest change; `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`; never `/tmp` or
  `/dev/shm` by name. The board database is inside the sandbox.
- No test renamed or removed, so no row of `docs/project/engine-test-map/` changes.
- No test asserts on the wall clock.
- Commit message: `test(runs): a board locked during mark_done is repaired at the end of the story`.

## 5. Out of scope

- Any production code, including a configurable busy timeout (parent section 13, question 2).
- The `mark_not_repaired` path (a repair the board refuses again) and the `in_progress` re-mark for
  `started`/`escalated`/`stopped` rows: pinned by the unit and service tests of 11.1 and 11.2
  (`tests/modules/runs/application/services/test_mark_repair_service.py`, `test_lane_service.py`).
- The repair on an escalated or stopped lane: covered by 11.2's tests.
- The deviations and test-map rows of M08: Task 12.1.
- `tests/scenario/`, the recordings, the profile, the guards.
