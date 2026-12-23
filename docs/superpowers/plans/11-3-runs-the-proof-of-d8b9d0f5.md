STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

## The spec

Copied verbatim from `docs/superpowers/specs/11-3-runs-the-proof-of-d8b9d0f5.md` (headings one level down).

## 11.3 runs: the proof of the mark repair at the real edge — design

### 0. Step limit (read first)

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

### 1. What this card delivers

One new test file, `tests/modules/runs/application/test_missed_marks.py`, with two integration tests. They prove,
through the real controller and with the failure made at the real edge, that a `mark_done` the board refused is
written again at the end of the story (parent design, section 11 "The proof", lines 530-535 of
`docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` on `docs/m08-recut-spec`; plan Task 11.3,
lines 1191-1215 of `docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`).

This is a **test-only card**: no production code changes, and no stand-in for `unlit`'s own code. The production code
it proves is already on the branch: `MarkRepairService` (11.1,
`unlit/modules/runs/application/services/mark_repair_service.py`) and the end-of-lane repair in `LaneService` (11.2,
commit `56821ac2`).

### 2. The behavior the tests fix

#### 2.1 The board under test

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

#### 2.2 The failure at the real edge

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

#### 2.3 What the first run must show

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

#### 2.4 What a second run must show

After the first run, the fake clock is advanced (for example `w.fakes.clock.advance(60)`) so the second run gets a run
id of its own (`mint_run_id` is the milestone id and the clock's time). A second run of the same milestone in the same
wired program launches no agent for subtask 1: no launch appended to `w.agent.launches` after the first run has
subtask 1's id among the parts of its `brief` path (briefs live under `RUNS/<run id>/<card id>/<phase>.<n>/`) or
subtask 1's worktree as its `cwd`. The second run's answer is not a refusal (`RunRefused`): the test asserts the type
of result the controller answers for a milestone whose cards are all done, so the test cannot pass because the second
run was refused for an unrelated reason (a run id clash, a live lease).

#### 2.5 Error paths the test must not mask

- If the lock surfaces as an uncaught error (the lane escalates, or the run fails) instead of the best-effort
  warning, that is a production fault outside this test-only card: the implementer stops and reports it, and does not
  loosen the test or patch production code here.
- If a board write other than the two named ones falls between lock and release, the run takes one more busy
  timeout; the assertions above still hold. The implementer notes it in the commit body if it happens.

### 3. Tests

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

### 4. Constraints inherited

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

### 5. Out of scope

- Any production code, including a configurable busy timeout (parent section 13, question 2).
- The `mark_not_repaired` path (a repair the board refuses again) and the `in_progress` re-mark for
  `started`/`escalated`/`stopped` rows: pinned by the unit and service tests of 11.1 and 11.2
  (`tests/modules/runs/application/services/test_mark_repair_service.py`, `test_lane_service.py`).
- The repair on an escalated or stopped lane: covered by 11.2's tests.
- The deviations and test-map rows of M08: Task 12.1.
- `tests/scenario/`, the recordings, the profile, the guards.

---

# 11.3 runs: the proof of the mark repair at the real edge Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One new integration test file, `tests/modules/runs/application/test_missed_marks.py`, proving through the
real controller that a `mark_done` the board's SQLite refused is written again at the end of the story, and that the
next run plans nothing for the repaired subtask.

**Architecture:** Test-only. The program is wired as `bootstrap/` wires it (`tests/modules/runs/application/wired.py`,
`wired(...)`), with only the agent process scripted (`tests/fakes/scripted_agent.py`). The board refuses subtask 1's
`done` through a SQLite trigger installed in the sandbox's real board database `DATA / "unlit" / "unlit.db"`. The
trigger is dropped by an `Acts` effect on subtask 2's `explore`. Production code (`MarkRepairService`, 11.1;
the end-of-lane repair in `LaneService`, 11.2, commit `56821ac2`) is not changed.

**Tech Stack:** Python 3.13, pytest, `sqlite3`, `uv`.

**Spec:** `docs/superpowers/specs/11-3-runs-the-proof-of-d8b9d0f5.md` (copied above).

## Global Constraints

- In this card's steps run only: `uv run pytest -q tests/modules/runs/application/test_missed_marks.py`,
  `uv run ruff check`, `uv run xarch check --strict`. Never `uv run pytest -q -n 4`, never a whole folder.
- No production code changes. No new `Fake*` class. `architecture/unlit/unlit.yaml`, the guards and
  `tests/architecture/` are not edited. Nothing under `tests/scenario/` or `tests/recordings/` is edited.
- No workflow digest change; `SCHEMA_VERSION` stays 1.
- No `#` comments in `tests/` (tool directives stay); docstrings state the contract only.
- A test module imports no other `test_` module; it may import from `tests/fakes/` and non-`test_` modules of
  `tests/modules/runs/` (`wired.py`, `services/board_seeds.py`).
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`; never `/tmp` or
  `/dev/shm` by name. The board database is inside the sandbox.
- No test renamed or removed, so no row of `docs/project/engine-test-map/` changes.
- No test asserts on the wall clock, sleeps, or uses `wait_until`.
- At most about 300 changed lines (this card adds about 100).
- Commit message: `test(runs): a board locked during mark_done is repaired at the end of the story`.

## Facts the planner checked by running the code on this branch

The planner built the test file below, ran it on `HEAD` (`c1d7504a`) and on `56821ac2^`, then removed it. The engineer
writes it again from this plan.

1. **The spec's lock (section 2.2) does not work on this branch. The plan uses a trigger instead.** With the holder's
   `BEGIN IMMEDIATE` on the board database, subtask 1's `mark_done` fails as a best-effort warning, as the spec says.
   But the lane then posts subtask 1's done comment (`LaneService.run` → `RunCommentService.post` →
   `CommentOutboxService.flush` → `BoardModuleBoard.comment_add`). That write also waits the 10 s busy timeout, and
   it raises a raw `sqlite3.OperationalError: database is locked`, not a `BoardError`. `flush` catches only
   `BoardError`/`BoardLockError`, so the error escapes and the lane escalates (`story_upsert ... "status":
   "escalated"`). Subtask 2's `explore` never runs, so the lock is never released, and the run-end comment fails
   in the same way. This is the production fault of spec section 2.5 ("the lock surfaces as an uncaught error").
   Fixing it is out of scope for this test-only card; it is reported in the run's result note.
2. **A SQLite trigger is a refusal at the same real edge, without the fault and without the wait.** The board's own
   SQLite database refuses the write:
   `CREATE TRIGGER refuse_the_mark BEFORE UPDATE OF status ON cards WHEN NEW.status = 'done' AND OLD.id = '<subtask 1 id>'
   BEGIN SELECT RAISE(ABORT, 'the board refuses the mark'); END`.
   Only that one write fails; the done comment and every other board write go through. `set_card_status` raises
   `sqlite3.IntegrityError: the board refuses the mark`, and the best-effort step turns it into the warning
   `best-effort phase 'mark_done' failed: IntegrityError: the board refuses the mark`. The run's report on `HEAD`:
   `warnings == ["best-effort phase 'mark_done' failed: IntegrityError: the board refuses the mark",
   "re-applied the mark 'done' on 00000004-0000-0000-0000-000000000004: the board said 'in_progress'"]`.
   Every seeded card reads `done`, and the store holds one `warning` event, code `mark_repaired`. The file runs in
   about 3 s, not the 40 s the spec expected.
3. **Ids.** `wired(cards=CARDS, uuids=SPREAD_UUIDS)` gives the milestone `SPREAD_UUIDS[1]`
   (`00000002-0000-0000-0000-000000000002`), `Story 1` `SPREAD_UUIDS[2]`, subtask 1 `SPREAD_UUIDS[3]`
   (`00000004-...`), subtask 2 `SPREAD_UUIDS[4]`. The board itself takes `SPREAD_UUIDS[0]`. This matches
   `test_run.card(n) == str(SPREAD_UUIDS[n])`.
4. **The second run.** After `w.fakes.clock.advance(60)`, a second `RunMilestone` run of the same milestone answers
   `RunReported` with `report["done"] is True`, `report["completed"] == []`, `report["levels"] == []`, and appends no
   launch to `w.agent.launches`.
5. **Each agent launch's brief** is `RUNS/<run id>/<card id>/<phase>.<n>/prompt.txt`, so the card id is one of
   `launch.brief.parts`. Its `cwd` is the subtask's worktree, `worktree_for(REPO, <branch>)`.
6. **Fails with (on `56821ac2^`, before 11.2):** the first test fails at `assert REPAIRED in warnings`
   (the warnings hold only the best-effort one). The second test fails because the second run plans subtask 1
   again. With the assertion order below, it fails on the launches list.
7. **The refusal really is what produces the warning:** with the `on_the_board(REFUSING)` line left out of
   `a_refusing_board`, the first test fails at the `best-effort phase 'mark_done' failed` assertion (`assert False`).
   Task 1 uses this as its RED step.

## Review Focus

1. **The trigger stays in place and the repair is refused too.** If the drop runs too late, or never, the
   end-of-lane repair would be refused and give `mark_not_repaired`. The tests pin this:
   `warning_codes(w) == ["mark_repaired"]` is exact (no `mark_not_repaired`), and every status reads `done`.
2. **The second run passes for the wrong reason (a refusal, a run-id clash or a live lease).** Pinned by
   `isinstance(result, RunReported)`, `report["done"] is True` and `report["completed"] == []` after
   `clock.advance(60)`.
3. **Subtask 1 is worked again under another phase name or folder.** Pinned by filtering new launches on both the brief
   path's parts and the `cwd`, for every phase, not only `explore`.
4. **The refusal is not what produced the warning** (for example, another board failure). Pinned by requiring the
   best-effort warning to contain `REFUSAL`, the trigger's own message, and by the RED step of Task 1.
5. **Order or detail of the warnings changes** (a queued comment's warning, sqlite's message wording). The tests use
   membership and substring checks only, so this does not break them. Only the repair warning is pinned exactly, as
   the spec requires.

---

### Task 1: `test_missed_marks.py`, the proof at the real edge

**Files:**
- Create: `tests/modules/runs/application/test_missed_marks.py`
- Read (do not modify): `tests/modules/runs/application/wired.py` (`wired`, `Wired`, `CardSeed`, `SPREAD_UUIDS`,
  `Wired.statuses`), `tests/fakes/scripted_agent.py` (`Acts`, `Passes`), `tests/fakes/edges.py` (`DATA`, `REPO`),
  `tests/modules/runs/application/services/board_seeds.py` (`MILESTONE_TITLE = "Milestone 3: orchestration"`,
  `PREFIX = "m3"`), `tests/modules/runs/application/conftest.py` (gives every test an empty sandbox, so the trigger
  never outlives its test).

**Interfaces:**
- Consumes: `wired(cards=..., plays=..., uuids=..., directories=...) -> Wired`; `Wired.runs.run(StartRun) -> RunResult`;
  `Wired.statuses() -> dict[str, str]`; `Wired.app.run_store.connect()` (rows by name); `Wired.agent.launches:
  list[AgentLaunch]` with `.brief: Path`, `.cwd: Path`; `Wired.fakes.clock.advance(seconds)`;
  `Acts(effect: Callable[[], None], then=Passes())`; `subtask_branch(prefix, SubtaskPlan(id, title, "todo")) -> str`;
  `worktree_for(repo, branch) -> Path`; `integration_branch(prefix) -> str`.
- Produces: nothing other modules use.

- [ ] **Step 1: Check where the file may live**

Run: `uv run xarch where tests/modules/runs/application/test_missed_marks.py`
Expected: `kind: test, integration tier`, `mirrors: application/controller.py in module 'runs'`, `fakes: may import
tests/fakes/`, `test code: from tests/modules/runs/ only`.

- [ ] **Step 2: Write the first test, with the refusal not yet installed (RED)**

Create `tests/modules/runs/application/test_missed_marks.py` with exactly this content. Note that `a_refusing_board`
does **not** yet call `on_the_board(REFUSING)`:

```python
"""Integration: a `mark_done` the board refused is written again at the end of its story, through the real controller,
with the refusal made in the board's own SQLite."""

import json
import sqlite3
from contextlib import closing

from tests.fakes.edges import DATA, REPO
from tests.fakes.scripted_agent import Acts, Passes
from tests.modules.runs.application.services.board_seeds import MILESTONE_TITLE, PREFIX
from tests.modules.runs.application.wired import SPREAD_UUIDS, CardSeed, Wired, wired
from unlit.modules.runs.application.logic.integration_order import integration_branch
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.contract import RunMilestone, RunReported, RunResult, StartRun
from unlit.modules.runs.domain.census import SubtaskPlan

BOARD_DB = DATA / "unlit" / "unlit.db"
MILESTONE, STORY, FIRST, SECOND = (str(SPREAD_UUIDS[n]) for n in range(1, 5))
"""The ids of the milestone, `Story 1` and its two subtasks, in the order `wired` mints them over `SPREAD_UUIDS`."""
FIRST_WORKTREE = worktree_for(REPO, subtask_branch(PREFIX, SubtaskPlan(FIRST, "Story 1 subtask 1", "todo")))
SECOND_WORKTREE = worktree_for(REPO, subtask_branch(PREFIX, SubtaskPlan(SECOND, "Story 1 subtask 2", "todo")))
CARDS = [
    CardSeed(MILESTONE_TITLE),
    CardSeed("Story 1", parent=MILESTONE_TITLE),
    CardSeed("Story 1 subtask 1", parent="Story 1"),
    CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"]),
]
REFUSAL = "the board refuses the mark"
REFUSING = (
    "CREATE TRIGGER refuse_the_mark BEFORE UPDATE OF status ON cards"
    f" WHEN NEW.status = 'done' AND OLD.id = '{FIRST}' BEGIN SELECT RAISE(ABORT, '{REFUSAL}'); END"
)
"""A trigger of the board's database that aborts every write of the status `done` on subtask 1, and nothing else."""
REPAIRED = f"re-applied the mark 'done' on {FIRST}: the board said 'in_progress'"
WHOLE = RunMilestone(MILESTONE, PREFIX)


def on_the_board(statement: str) -> None:
    """Run `statement` on the board's database through a connection of its own, closed after it."""
    with closing(sqlite3.connect(BOARD_DB, isolation_level=None)) as connection:
        connection.execute(statement)


def a_refusing_board() -> Wired:
    """The program over a board with the milestone, `Story 1` and its two subtasks, the second blocked by the first,
    whose database refuses subtask 1's `done` from the start of the run until subtask 2's `explore` launches."""
    w = wired(
        cards=CARDS,
        plays={"explore": [Passes(), Acts(lambda: on_the_board("DROP TRIGGER refuse_the_mark"))]},
        uuids=SPREAD_UUIDS,
        directories=[str(FIRST_WORKTREE), str(SECOND_WORKTREE), str(worktree_for(REPO, integration_branch(PREFIX)))],
    )
    w.app.ports.runs.records.locate(REPO)
    return w


def run(w: Wired) -> RunResult:
    return w.runs.run(StartRun(WHOLE, root=REPO, base_branch="main", commands=("true",)))


def warning_codes(w: Wired) -> list[str]:
    """The `code` of every `warning` event `w`'s run store holds, oldest first."""
    with w.app.run_store.connect() as connection:
        rows = connection.execute("SELECT payload FROM events WHERE kind = 'warning' ORDER BY seq").fetchall()
    return [json.loads(row["payload"])["code"] for row in rows]


def test_a_mark_done_the_board_refused_is_applied_again_at_the_end_of_the_story():
    w = a_refusing_board()

    result = run(w)

    assert isinstance(result, RunReported)
    warnings = result.report["warnings"]
    assert any("best-effort phase 'mark_done' failed" in each and REFUSAL in each for each in warnings)
    assert REPAIRED in warnings
    assert w.statuses() == {
        MILESTONE_TITLE: "done", "Story 1": "done", "Story 1 subtask 1": "done", "Story 1 subtask 2": "done",
    }
    assert warning_codes(w) == ["mark_repaired"]
```

How the pieces fit:
- The first `explore` launch is subtask 1's (`Passes()`); the second is subtask 2's (`Acts(drop)`, then it passes).
  Plays are counted per phase, and the last one repeats.
- `directories` names the three worktrees the run cuts (both subtask branches and `m3-integrate`), so the command runner
  holds them.
- `STORY` is unused by the tests but names the card for readers. If ruff flags it, remove `STORY` and write
  `MILESTONE, _, FIRST, SECOND`. (Ruff did not flag it when the planner ran it.)

- [ ] **Step 3: Run it to see it fail for the right reason**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/test_missed_marks.py`
Expected: `1 failed`, at
`assert any("best-effort phase 'mark_done' failed" in each and REFUSAL in each for each in warnings)` with
`assert False`. Without the trigger, the board takes the mark, so there is nothing to repair. This shows the test
detects a board that did not refuse.

- [ ] **Step 4: Install the refusal**

In `a_refusing_board`, add the `on_the_board(REFUSING)` line after the `locate` call, so the function reads:

```python
def a_refusing_board() -> Wired:
    """The program over a board with the milestone, `Story 1` and its two subtasks, the second blocked by the first,
    whose database refuses subtask 1's `done` from the start of the run until subtask 2's `explore` launches."""
    w = wired(
        cards=CARDS,
        plays={"explore": [Passes(), Acts(lambda: on_the_board("DROP TRIGGER refuse_the_mark"))]},
        uuids=SPREAD_UUIDS,
        directories=[str(FIRST_WORKTREE), str(SECOND_WORKTREE), str(worktree_for(REPO, integration_branch(PREFIX)))],
    )
    w.app.ports.runs.records.locate(REPO)
    on_the_board(REFUSING)
    return w
```

The trigger is installed after `wired` seeds the board through the CLI (seeding writes statuses), and before the run.

- [ ] **Step 5: Run it to see it pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/test_missed_marks.py`
Expected: `1 passed` in a few seconds.

If it fails instead with the story `escalated`, or the run failing with an uncaught error, that is the production
fault of spec section 2.5. Stop and report it. Do not loosen the test or patch production code.

- [ ] **Step 6: Add the second test**

Append to the end of `tests/modules/runs/application/test_missed_marks.py`:

```python


def test_the_next_run_does_not_plan_the_repaired_subtask_again():
    w = a_refusing_board()
    run(w)
    before = len(w.agent.launches)
    w.fakes.clock.advance(60)

    result = run(w)

    assert isinstance(result, RunReported)
    assert [
        launch for launch in w.agent.launches[before:] if FIRST in launch.brief.parts or launch.cwd == FIRST_WORKTREE
    ] == []
    assert result.report["done"] is True
    assert result.report["completed"] == []
```

(Two blank lines separate it from the first test, as in the rest of the file.) `clock.advance(60)` gives the second
run its own id (`mint_run_id` is the milestone id plus the clock's time). The launches check comes before the report
keys: before 11.2, the test then fails on its real claim (subtask 1 worked again) and not on a report key.

- [ ] **Step 7: Run the file**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/test_missed_marks.py`
Expected: `2 passed`.

This test cannot be RED on `HEAD`, because 11.2 (`56821ac2`) is already on the branch. Optionally, show the
"Fails with" of spec section 3 in a throwaway worktree, which must live under the session's scratchpad or
`tempfile.gettempdir()`, never `/tmp` by name:

```bash
W="$(python -c 'import tempfile; print(tempfile.mkdtemp())')/pre-11-2"
git worktree add -q --detach "$W" 56821ac2^
cp tests/modules/runs/application/test_missed_marks.py "$W/tests/modules/runs/application/"
(cd "$W" && timeout 300 uv run pytest -q tests/modules/runs/application/test_missed_marks.py)
git worktree remove --force "$W"
```

Expected there: `2 failed`. The first fails at `assert REPAIRED in warnings`; the second fails because subtask 1 is
launched again.

- [ ] **Step 8: Lint and architecture**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: exit code 0.

Check the file has no `#` comment lines: `grep -n '^\s*#' tests/modules/runs/application/test_missed_marks.py`
should print nothing.

- [ ] **Step 9: Commit**

```bash
git add tests/modules/runs/application/test_missed_marks.py
git commit -m "test(runs): a board locked during mark_done is repaired at the end of the story" -m "The board's own SQLite refuses subtask 1's done through a trigger that subtask 2's explore drops.

A held write lock (BEGIN IMMEDIATE), as the spec first proposed, also blocks subtask 1's done
comment. BoardModuleBoard.comment_add leaks the raw sqlite3.OperationalError, which
CommentOutboxService.flush does not catch, so the lane escalates before the lock is released.
That production fault is outside this test-only card and is reported in the run's notes." -m "Plan-Hash: <the plan_hash of this card's brief>"
```

Replace `<the plan_hash of this card's brief>` with the `## plan_hash` value given in the implement brief. If the brief
gives none, leave out the `-m "Plan-Hash: ..."` part.

---

## Self-review against the spec

1. **Spec coverage.**
   - §0 step limit: the first line of this file; every run step names only the file, ruff and xarch.
   - §1 one new file, two integration tests, no production code: Task 1.
   - §2.1 board, ids, worktrees, `locate`, the run command: `CARDS`, `MILESTONE/FIRST/SECOND` from `SPREAD_UUIDS`,
     `directories=`, `locate(REPO)`, `run()`.
   - §2.2 failure at the real edge: **changed on purpose.** The board's real SQLite refuses through a trigger, not
     through a held `BEGIN IMMEDIATE`, because the held lock triggers the §2.5 production fault (Facts 1–2). The
     `Acts` release on subtask 2's `explore` stays. The `finally` cleanup is not needed: a trigger holds no
     connection, and the conftest gives every test a fresh sandbox.
   - §2.3 report warnings (substring and exact), statuses `done`, exactly one `mark_repaired` event: test 1.
   - §2.4 clock advanced, no launch for subtask 1 by brief parts or `cwd`, result type not a refusal: test 2
     (`RunReported`, `done`, `completed == []`).
   - §2.5 escalation is a stop-and-report: Step 5. The fault was found while planning and is reported in the result
     note and the commit body.
   - §3 test names and tier: exact names used. The time estimate is now about 3 s, not 40 s.
   - §4 constraints: Global Constraints and Step 9's message.
   - §5 out of scope: nothing outside the one test file is touched.
2. **Placeholder scan:** the only fill-in is the `Plan-Hash` value, which comes from the brief at implement time.
3. **Type consistency:** `a_refusing_board() -> Wired`, `run(w) -> RunResult`, `warning_codes(w) -> list[str]`,
   `on_the_board(statement) -> None`, used the same way in both tests.
4. **Review Focus:** five lines, each pinned by an assertion of test 1 or test 2, or by Task 1's RED step.
<!-- task-pipeline: validated -->
