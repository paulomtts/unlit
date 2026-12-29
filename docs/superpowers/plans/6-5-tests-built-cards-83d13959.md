# 6.5 tests: built cards set back, planned twice, and marks the board missed — design spec

Card `83d13959` (plan card 6.5 of `docs/superpowers/plans/2026-12-28-live-board-3.md` on the local branch
`docs/live-board-3-spec`). Kind: behavior, tests only. Plan-Key `live-board-3/built-set-back`. Estimate about 220
counted lines; the shapes below need about 150. After card 6.4 (`c4a955c7`, merged at `c15588e2`: its three tests are
the last ones of the test file).

## 1. Goal

A card the run built is not built a second time because its `done` mark was missed, because it was set back to `todo`,
or because it was planned again and then canceled. Over a whole milestone run, wired as `bootstrap/` wires it, four
tests prove that:

1. a built card set back to `todo` while its story's lane still runs is marked `done` again when the lane ends
   (warning `mark_repaired`), with no replan, and is launched once;
2. a built card set back to `todo` after its lane ended, under a built card of its story, makes the next replan
   refused with the built-work text; once it is set `done` again the run plans, builds only the card added, and ends
   `done`;
3. a built card set back to `todo` after its lane ended, with no built card after it, is planned again; canceled
   before its lane starts it, it is planned out again and never launched a second time;
4. a card whose `done` mark the board refused, at the end of its walk and in the lane-end repair, is marked by the
   next replan and is launched once.

The tests are appended at the end of `tests/modules/runs/application/services/test_milestone_run_service.py`, after
`test_a_card_set_done_by_hand_is_refused_until_it_is_canceled_and_the_next_one_re_chained`, in this order:

1. `test_a_built_card_set_back_to_todo_while_its_lane_runs_is_marked_done_again_and_built_once`
2. `test_a_built_card_set_back_to_todo_under_a_built_one_after_its_lane_ended_is_refused_and_not_built_again`
3. `test_a_built_card_planned_again_and_then_canceled_is_not_built_a_second_time`
4. `test_a_card_whose_done_mark_was_missed_is_built_once`

with the helpers of section 6 in the same file. No file of `unlit/` changes. No other file changes.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| `R-ONCE`: a card this run built is not built again because the board missed its `done` mark. | design §2 l.215 |
| `R-BUILT`: a plan that would lose built or begun work is refused, by a replan and by `unlit resume` alike, with one text. | design §2 l.219 |
| `R-CANCEL`: a subtask or story that is `canceled` or `archived` before it starts is never driven. | design §2 l.210 |
| Settled: a taken card the new plan holds as remaining (a built card set back to `todo`) is not settled until its lane picks it again. A repaired mark is on a card the plan reads finished, or moves a card between `todo` and `in_progress`; no write of the run is drift. | design §4 l.308-311, l.322-327 |
| A card planned a second time: its row is written `pending`; it is taken but not settled, so canceling it is drift again and the run plans once more before its lane starts it. | design §6.3 l.650-653 |
| `recorded_work`: when both marks and the lane-end repair were refused, the card is unmarked, read `done`, and `_board_caught_up` writes the mark in every round. | design §6.3 l.641-648, l.636 |
| §9 row "Set a card the run built back to `todo`": while its story's lane runs, the run writes `done` again when the lane ends (warning `mark_repaired`); after that lane ended, at the next replan it is built again when no built or started card stands after it, else **refused**. | design §9 l.811 |
| §9 rows "Block a story that already started by another story" (the run plans again; its cards that have not started wait for the new blocker) and "Add a subtask under a story that is `done`" (it is built). | design §9 l.812, l.799 |
| The built-work text, rule 4: `card <open id> is open and stands before card <id>, which this run already built; set it done again, or move it after the built cards`. | `unlit/modules/runs/application/logic/built_work.py:38-40, 146-147` |
| `MarkRepairService.repair`: a written mark answers and records `re-applied the mark '<status>' on <card>: the board said '<was>'` with code `mark_repaired`; an error other than `CardStatusError` propagates. | `unlit/modules/runs/application/services/mark_repair_service.py:20-56` |
| A refused read waits 60 s (the injected pause is awaited with `60.0`) and reads again. | `unlit/modules/runs/application/services/replan_service.py`, design D4 |
| Card rules: tests only; no `#` comments; docstrings state the contract only; real code wired as `bootstrap/` wires it, only edges faked, `git` real in the sandbox repository; nothing added to `tests/fakes/`; no sleep, no wall clock; one card at a time changes the board; never loosen or edit an existing assertion; stop above 400 changed lines; a failing test is a defect of an earlier card: stop and report it, do not edit `unlit/`. | card description, "Rules", "Safety", "Stop" |

Where the card differs from the plan or the design, the card is right.

## 3. How every test steers the run

- The board is `a_board(...)` of `tests/modules/runs/application/services/milestone_program.py`. Test 1 has one story
  `A` (`a1`, `a2`). Tests 2, 3 and 4 have `A` (`a1`, `a2`) and `B` (`b1`) **blocked by `A`**: `a_then_b()` of section 6.
  With `B` blocked by `A`, `A`'s lane has ended before `b1` starts, so one lane at a time runs and no `Held` or event is
  needed; this is how "after its lane ended" is made exact. `b1` stacks on `branch(w, "a2")`.
- A board change in the middle of a run is made from inside an agent's phase: `playing(w, calls={(title, phase):
  effect})`. The effect runs on that lane's thread before the agent answers. Effects use only `joined` (milestone
  program), `marked`, `rechained` (`tests/modules/runs/application/wired.py`), and, in test 4, the local
  `on_the_board` (section 6).
- A call keyed by a card added during the run (test 3: `b2`) cannot be given to `playing`, whose keys are the titles
  `w.ids` holds when it is called. The effect that adds `b2` puts it into the playing agent's own `calls`, keyed by
  `(w.ids["b2"], "implement")`, after `joined`: `agent = w.fakes.launcher.agent`, `assert isinstance(agent,
  CallingAgent)`, `agent.calls[(w.ids["b2"], "implement")] = ...`. `CallingAgent` is imported from the milestone program;
  `test_milestone_engine_service.py:1215-1217` does the same.
- Test 2 runs `run_milestone(w, replans=w.replans(pause))` with a local pause. Tests 1, 3 and 4 run `run_milestone(w)`:
  the wired replan, whose pause fails the test if the run ever waits.
- All four shapes were tried against the code at `c15588e2` in lines appended to the test file and removed again; each
  passed with the expectations below. The first run of each test in the plan is therefore expected to pass.

## 4. Observable behavior the tests pin

Read after `report = run_milestone(...)`. "Notices of code X" means `noticed(w, "X")` (the existing helper: payloads
of `warning` events whose `code` is X, oldest first). "In the integration" means
`git(REPO, "merge-base", "--is-ancestor", branch(w, title), INTEGRATED_BRANCH) == ""`. "Built once each" means the
assertions of `a_then_b_built_once` (section 6).

### 4.1 Test 1: set back while its lane runs (`R-ONCE`, §9 l.811)

- Board: `a_board(a_story("A", "a1", "a2"))`.
- Effect on `("a2", "implement")`: `marked(w, "a1", "todo")`. `a1` is built and `done`; `A`'s lane is in `a2`.
- Expected:
  - `(report["done"], run_rows(w)) == (True, ["started", "done"])`.
  - `repaired = f"re-applied the mark 'done' on {w.ids['a1']}: the board said 'todo'"`; notices of code
    `mark_repaired`, as `text`: `[repaired]`; `report["warnings"] == [repaired]`.
  - No replan: `noticed(w, "board_replan") == []` and `noticed(w, "board_change_refused") == []`.
  - `[phases(w).count(("a1", phase)) for phase in TASK_PHASES] == [1] * len(TASK_PHASES)`.
  - `launched(w) == ["a1", "a2"]`; `driven(w) == [("a1", "main"), ("a2", branch(w, "a1"))]`.
  - `(w.statuses()["a1"], w.statuses()["A"]) == ("done", "done")`.
  - `a2` in the integration; `report["integrated"]["merged"] == [w.ids["A"]]`.

### 4.2 Test 2: set back under a built one after its lane ended (`R-BUILT`, §9 l.811)

- Board: `a_then_b()`.
- Effect on `("b1", "implement")`, in this order: `marked(w, "a1", "todo")`, then `joined(w, CardSeed("b2",
  parent="B", blocked_by=["b1"]))`. The added card is drift, so the run plans again; `a1` is open before the built
  `a2`.
- Pause: a local `async def pause(seconds: float) -> None` that appends `seconds` to `waited`; on its first call only,
  `marked(w, "a1", "done")`.
- Expected:
  - The refusal text is `refusal = f"CardShapeError: built work: card {w.ids['a1']} is open and stands before card
    {w.ids['a2']}, which this run already built; set it done again, or move it after the built cards"`.
  - `waited == [60.0]`.
  - Notices of code `board_change_refused`, as `text`: `[refusal]`.
  - Notices of code `board_replan`, as `(added, removed)`: `[([w.ids["b2"]], [])]`.
  - Built once each, merged `["A", "B"]`.
  - `w.statuses()["a1"] == "done"`; `b2` in the integration.

### 4.3 Test 3: planned again, then canceled (`R-CANCEL`, `R-ONCE`, §6.3 l.650-653)

- Board: `a_then_b()`.
- Effect on `("b1", "implement")`, in this order (one edit):
  1. `marked(w, "a2", "todo")`: `A` is finished, `a2` its last card; no built card stands after it.
  2. `joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))`.
  3. `rechained(w, "B")`, then `rechained(w, "A", "B")`: `A` is now blocked by `B`. `B`'s own blocker `A` must go
     first, or the two stories block each other. So the run plans `a2` again and `A`'s lane waits for `B`.
  4. The call `lambda: marked(w, "a2", "canceled")` put into the agent's `calls` at `(w.ids["b2"], "implement")`
     (section 3).
- Expected:
  - Built once each, merged `["B", "A"]` (`A` now stands after `B`).
  - `w.statuses()["a2"] == "canceled"`.
  - Notices of code `board_replan`, as `(added, removed)`: `[([w.ids["b2"]], []), ([], [])]`: one replan for the
    edit (`a2` is in both plans, so it is in neither list), one for the cancel. Notices of code
    `board_change_refused`: `[]`.
  - `a2`'s branch is in the integration (`b1` stands on it).

### 4.4 Test 4: a `done` mark the board missed (`R-ONCE`, §6.3 l.641-648)

- Board: `a_then_b()`, then `on_the_board(refusing(w, "a1"))`: a trigger of the board's database that aborts every
  write of the status `done` on `a1` with the message `"the board refuses the mark"`, as
  `tests/modules/runs/application/test_missed_marks.py:36-42` does. The walk's `mark_done` of `a1` and the lane-end
  repair of `A` are both refused; `a1` reads `in_progress`.
- Effect on `("b1", "implement")`, in this order: `on_the_board("DROP TRIGGER refuse_the_mark")`, then
  `joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))`, so the run plans again.
- Expected:
  - Built once each, merged `["A", "B"]`.
  - `repaired = f"re-applied the mark 'done' on {w.ids['a1']}: the board said 'in_progress'"`; notices of code
    `mark_repaired`, as `text`: `[repaired]`; `repaired in report["warnings"]`.
  - The mark was missed: `any("best-effort phase 'mark_done' failed" in each and "the board refuses the mark" in
    each for each in report["warnings"])`.
  - Notices of code `board_replan`, as `(added, removed)`: `[([w.ids["b2"]], [])]`; notices of code
    `board_change_refused`: `[]`.
  - `w.statuses()["a1"] == "done"`.

## 5. Error paths

- A run that waits for its board where the test scripted no wait (tests 1, 3, 4) fails the test through `w.replans()`'s
  `unscripted` pause; it does not hang.
- A card launched twice fails "built once each" (`phases(w).count((title, "implement")) == 1`) or `TASK_PHASES` counts.
- If any expectation fails on the first run, that is a defect of an earlier card: the executor stops and reports the
  test and what it shows, and edits no file of `unlit/`.

## 6. Helpers in the test file

All public names (no leading `_`), each reached by a test of this card, so `dead-code.untested` does not bite.

- `BOARD_DB = DATA / "unlit" / "unlit.db"`: the board's database under the sandbox data folder, where `a_board` puts it
  (`DATA` is already imported).
- `def on_the_board(statement: str) -> None`: runs `statement` on `BOARD_DB` through
  `contextlib.closing(sqlite3.connect(BOARD_DB, isolation_level=None))`. Needs `import sqlite3`; `contextlib` is already
  imported. Test files may not import from another `test_` module, so it is a local copy of the one in
  `test_missed_marks.py`.
- `def refusing(w: Wired, title: str) -> str`: the `CREATE TRIGGER refuse_the_mark BEFORE UPDATE OF status ON cards
  WHEN NEW.status = 'done' AND OLD.id = '<id of title>' BEGIN SELECT RAISE(ABORT, 'the board refuses the mark'); END`
  statement.
- `def a_then_b() -> Wired`: `a_board(a_story("A", "a1", "a2"), a_story("B", "b1", blocked_by=["A"]))`.
- `def a_then_b_built_once(w: Wired, report: dict[str, Any], merged: Sequence[str]) -> None`: asserts
  `(report["done"], run_rows(w)) == (True, ["started", "done"])`; `launched(w) == ["a1", "a2", "b1", "b2"]`;
  `[phases(w).count((title, "implement")) for title in ("a1", "a2", "b1", "b2")] == [1, 1, 1, 1]`;
  `driven(w) == [("a1", "main"), ("a2", branch(w, "a1")), ("b1", branch(w, "a2")), ("b2", branch(w, "b1"))]`;
  `report["integrated"]["merged"] == [w.ids[title] for title in merged]`. It keeps tests 2-4 under `no-duplicates`.
- `CallingAgent` is added to the existing import list from
  `tests.modules.runs.application.services.milestone_program`. No other import changes; `moved` and `deleted` are not
  needed.

## 7. Tests and their tier

All four are in the service tier, `tests/modules/runs/application/services/test_milestone_run_service.py`: the
behavior spans the milestone run service, its lanes, the mark repair, the replan, the watch and the integration, over
the real board and store wired as `bootstrap/` wires them, with only the agent, the command runner and the clock faked.
That is the file the card names and where the sibling cards 6.3 and 6.4 put their tests. No unit test is added: no
function of `unlit/` changes. No acceptance test: the CLI is not part of the behavior.

| Test | Proves |
|---|---|
| 1 | §9 l.811 first half; `R-ONCE`: the lane-end repair, no drift from the run's own write. |
| 2 | §9 l.811 "else refused"; `R-BUILT` rule 4 text in a replan; the run goes on once the card is `done` again. |
| 3 | §6.3 l.650-653 and `R-CANCEL`: a card planned again is not settled; its cancel is drift; it is never launched again. |
| 4 | §6.3 l.641-648 and `R-ONCE`: `_board_caught_up` in a replan writes a mark that both the walk and the lane missed. |

## 8. Out of scope

- Any change to `unlit/`, `tests/fakes/`, `tests/architecture/`, `architecture/`, `ruff.toml` or `tests/recordings/`.
- A built card set back and actually built again in a later round (§6.3 table row l.675), resumes after a kill around
  a replan (card 6.6), and claims across two live runs (§6.3 l.678-693): other cards.
- The cards added under a finished story and before the card in hand (card 6.3), finished cards the run cannot trust
  (card 6.4).
- Observed, not pinned: in test 4 the lane-end repair meets the trigger's `IntegrityError`, which is not a
  `CardStatusError`, so the report says `could not repair the marks of story <A>: IntegrityError: ...` instead of a
  `mark_not_repaired` notice. That is how `MarkRepairService.repair` documents a foreign error (it propagates) and the
  lane reports it; no test of this card asserts on that text, so a later fix of the board's error mapping does not
  break them.

## 9. Size

Four tests of about 25 lines each, helpers about 40 lines, imports 3 lines: about 150 counted lines, under the 300 aim.


# 6.5 tests: built cards set back, planned twice, and marks the board missed — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Four milestone-run tests that prove a card the run built is not built a second time because it was set back to `todo` (in its lane or after it), planned again and canceled, or because the board missed its `done` mark.

**Architecture:** Tests only. Five helpers (`BOARD_DB`, `on_the_board`, `refusing`, `a_then_b`, `a_then_b_built_once`) and four tests are appended at the end of `tests/modules/runs/application/services/test_milestone_run_service.py`, after `test_a_card_set_done_by_hand_is_refused_until_it_is_canceled_and_the_next_one_re_chained` (the file's last line, l.1388). Each test builds a board with `a_board`/`a_story`, changes the board from inside an agent's phase with `playing(w, calls=...)`, runs the whole milestone with `run_milestone`, and reads the report, the run rows, the launches, the stored bases, the `warning` notices, the board statuses and the git branches. The import changes are `import sqlite3` and `CallingAgent` added to the existing `milestone_program` import. No file of `unlit/` changes.

**Tech Stack:** Python 3, pytest (`pytest-xdist`), real `git` and the real board database (SQLite) in the sandbox, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/6-5-tests-built-cards-83d13959.md` (prepended above).

## Global Constraints

- Tests only: no file of `unlit/` changes; no other file than `tests/modules/runs/application/services/test_milestone_run_service.py` changes.
- No `#` comments in `unlit/` or `tests/` (tool directives stay); the `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only.
- Real code wired as `bootstrap/` wires it, only edges faked; nothing added to `tests/fakes/`; nothing imported from another `test_` module (so `on_the_board` is a local copy of the one in `tests/modules/runs/application/test_missed_marks.py`).
- No sleep, no wall clock; the pause of test 2 never sleeps.
- One card at a time changes the board: every board change is made from inside one lane's phase or the replan's pause.
- Never loosen or edit an existing assertion, test, guard or gate.
- Stop above 400 changed lines (`git diff -M --numstat`, plans and specs not counted).
- A failing test is a defect of an earlier card: stop and report the test and the failing assertion (for an unscripted wait, the `board_change_refused` text the wired pause names); do not edit `unlit/`.
- Steps run only this file's tests (`uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py`, or `-k` on one name), `uv run ruff check`, `uv run xarch check --strict`; never the whole suite. Wrap pytest in `timeout 900`.
- Line length is 140 (`ruff.toml`).
- Every helper is public (no leading `_`) and reached by a test of this card, so the guard `dead-code.untested` does not bite.

## Review Focus

1. A built card set back to `todo` must not have *any* phase run again, not only `implement`: the plan adds `[phases(w).count((title, phase)) for phase in TASK_PHASES] == [1] * len(TASK_PHASES)` for the set-back card to tests 2 (`a1`), 3 (`a2`) and 4 (`a1`); test 1 has it from the spec.
2. The run's own repair write (`todo` back to `done`) must not be read as drift and start a replan: test 1 pins `noticed(w, "board_replan") == []` and `noticed(w, "board_change_refused") == []`.
3. A refused replan must wait exactly once and then go on when the card is `done` again, not build the card added before the board is fixed: test 2 pins `waited == [60.0]`, one refusal notice, and the launch order of `a_then_b_built_once`.
4. A card planned a second time and then canceled must keep its built branch in the integration (canceling must not drop built work that a later card stands on): test 3 pins `a2`'s branch in the integration and `b1` driven on `branch(w, "a2")`.
5. A mark the board refused twice must be written once by the next replan, with one `mark_repaired` notice and no second build: test 4 pins one `mark_repaired` notice, `w.statuses()["a1"] == "done"`, and `a1`'s phases once.

The assertions of item 1 for tests 2, 3 and 4 were not part of the shapes tried at `c15588e2` (spec §3); they follow from "built once each" and `R-ONCE`. If one fails, it is a defect of an earlier card: stop and report it.

---

### Task 1: Helpers and four tests of built cards set back, planned twice, and marks the board missed

**Files:**
- Modify: `tests/modules/runs/application/services/test_milestone_run_service.py:1-6` (the standard-library imports)
- Modify: `tests/modules/runs/application/services/test_milestone_run_service.py:15-59` (the import list from `tests.modules.runs.application.services.milestone_program`)
- Modify: `tests/modules/runs/application/services/test_milestone_run_service.py` (append after the last line, l.1388, the end of `test_a_card_set_done_by_hand_is_refused_until_it_is_canceled_and_the_next_one_re_chained`)

**Interfaces:**
- Consumes (all exist and are already imported in the file, except `sqlite3` and `CallingAgent`):
  - From `tests.modules.runs.application.services.milestone_program`: `a_board(*stories) -> Wired`, `a_story(title, *subtasks, blocked_by=(), done=()) -> list[CardSeed]`, `joined(w, *seeds) -> None`, `playing(w, plays=None, calls=None) -> None` (keys `(title, phase)`, turned into `(card id, phase)` when called), `CallingAgent` (its `calls: dict[tuple[str, str], Callable[[], None]]` is keyed by `(card id, phase)`), `launched(w) -> list[str]`, `phases(w) -> list[tuple[str, str]]`, `branch(w, title) -> str`, `run_rows(w) -> list[str]`, `INTEGRATED_BRANCH`.
  - From `tests.modules.runs.application.wired`: `TASK_PHASES` (the seven agent phases), `CardSeed(title, parent=None, blocked_by=(), status=None)`, `git(repository, *args) -> str`, `marked(w, title, status) -> None`, `rechained(w, title, *blockers) -> None`, `Wired.statuses() -> dict[str, str]`, `Wired.replans(pause) -> ReplanService`, `Wired.ids: dict[str, str]`, `Wired.fakes.launcher.agent`.
  - From `tests.fakes.edges`: `DATA`, `REPO`.
  - In the test file itself: `run_milestone(w, supervisors=None, *, replans="wired", **overrides) -> dict[str, Any]`, `driven(w) -> list[tuple[str, str]]`, `noticed(w, code) -> list[dict[str, Any]]`.
- Produces: `BOARD_DB: Path`, `on_the_board(statement: str) -> None`, `refusing(w: Wired, title: str) -> str`, `a_then_b() -> Wired`, `a_then_b_built_once(w: Wired, report: dict[str, Any], merged: Sequence[str]) -> None`, and four test functions; nothing later tasks rely on.

- [ ] **Step 1: Add the imports**

In `tests/modules/runs/application/services/test_milestone_run_service.py`, replace

```python
import shlex
import threading
```

with

```python
import shlex
import sqlite3
import threading
```

and, in the import list from `tests.modules.runs.application.services.milestone_program`, replace

```python
    RED_SUITE,
    DoneClock,
```

with

```python
    RED_SUITE,
    CallingAgent,
    DoneClock,
```

- [ ] **Step 2: Append the helpers**

Append at the end of the file (two blank lines before it):

```python
BOARD_DB = DATA / "unlit" / "unlit.db"
"""The board's database under the sandbox data folder, where `a_board` puts it."""


def on_the_board(statement: str) -> None:
    """Run `statement` on the board's database through a connection of its own, closed after it."""
    with contextlib.closing(sqlite3.connect(BOARD_DB, isolation_level=None)) as connection:
        connection.execute(statement)


def refusing(w: Wired, title: str) -> str:
    """The statement that makes the trigger `refuse_the_mark` of the board's database, which aborts every write of the
    status `done` on the card `title` with the message `the board refuses the mark`, and nothing else."""
    return (
        "CREATE TRIGGER refuse_the_mark BEFORE UPDATE OF status ON cards"
        f" WHEN NEW.status = 'done' AND OLD.id = '{w.ids[title]}' BEGIN SELECT RAISE(ABORT, 'the board refuses the mark'); END"
    )


def a_then_b() -> Wired:
    """A board of the story `A` with `a1` then `a2`, and the story `B` with `b1`, blocked by `A`."""
    return a_board(a_story("A", "a1", "a2"), a_story("B", "b1", blocked_by=["A"]))


def a_then_b_built_once(w: Wired, report: dict[str, Any], merged: Sequence[str]) -> None:
    """Assert that `report` is of one run of `M` that ended `done`, its run rows `started` then `done`; that it launched
    `a1`, `a2`, `b1` and `b2` in that order, each for `implement` once and each on the branch of the one before it,
    `a1` on `main`; and that the integration merged the stories `merged`, in that order."""
    titles = ("a1", "a2", "b1", "b2")
    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert launched(w) == list(titles)
    assert [phases(w).count((title, "implement")) for title in titles] == [1, 1, 1, 1]
    assert driven(w) == [("a1", "main"), ("a2", branch(w, "a1")), ("b1", branch(w, "a2")), ("b2", branch(w, "b1"))]
    assert report["integrated"]["merged"] == [w.ids[title] for title in merged]
```

- [ ] **Step 3: Write test 1, a built card set back while its lane runs**

Append after the helpers (two blank lines before it). It runs on the wired replan, whose pause fails the test if the run ever waits.

```python
def test_a_built_card_set_back_to_todo_while_its_lane_runs_is_marked_done_again_and_built_once():
    w = a_board(a_story("A", "a1", "a2"))
    playing(w, calls={("a2", "implement"): lambda: marked(w, "a1", "todo")})

    report = run_milestone(w)

    repaired = f"re-applied the mark 'done' on {w.ids['a1']}: the board said 'todo'"
    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert [notice["text"] for notice in noticed(w, "mark_repaired")] == [repaired]
    assert report["warnings"] == [repaired]
    assert noticed(w, "board_replan") == []
    assert noticed(w, "board_change_refused") == []
    assert [phases(w).count(("a1", phase)) for phase in TASK_PHASES] == [1] * len(TASK_PHASES)
    assert launched(w) == ["a1", "a2"]
    assert driven(w) == [("a1", "main"), ("a2", branch(w, "a1"))]
    assert (w.statuses()["a1"], w.statuses()["A"]) == ("done", "done")
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "a2"), INTEGRATED_BRANCH) == ""
    assert report["integrated"]["merged"] == [w.ids["A"]]
```

- [ ] **Step 4: Run test 1**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k test_a_built_card_set_back_to_todo_while_its_lane_runs_is_marked_done_again_and_built_once`
Expected: PASS (1 passed). The code exists already (spec §3: the shape passed at `c15588e2`). If it fails, stop and report the test and the failing assertion; do not edit `unlit/`.

- [ ] **Step 5: Write test 2, a built card set back under a built one after its lane ended**

Append after test 1. The effect order is `marked` first, then `joined`. The pause sets `a1` `done` again on its first call only.

```python
def test_a_built_card_set_back_to_todo_under_a_built_one_after_its_lane_ended_is_refused_and_not_built_again():
    w = a_then_b()
    waited: list[float] = []

    def set_back_and_added() -> None:
        marked(w, "a1", "todo")
        joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))

    async def pause(seconds: float) -> None:
        waited.append(seconds)
        if len(waited) == 1:
            marked(w, "a1", "done")

    playing(w, calls={("b1", "implement"): set_back_and_added})

    report = run_milestone(w, replans=w.replans(pause))

    refusal = (
        f"CardShapeError: built work: card {w.ids['a1']} is open and stands before card {w.ids['a2']}, which this run "
        "already built; set it done again, or move it after the built cards"
    )
    a_then_b_built_once(w, report, ["A", "B"])
    assert waited == [60.0]
    assert [notice["text"] for notice in noticed(w, "board_change_refused")] == [refusal]
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == [([w.ids["b2"]], [])]
    assert [phases(w).count(("a1", phase)) for phase in TASK_PHASES] == [1] * len(TASK_PHASES)
    assert w.statuses()["a1"] == "done"
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "b2"), INTEGRATED_BRANCH) == ""
```

- [ ] **Step 6: Run test 2**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k test_a_built_card_set_back_to_todo_under_a_built_one_after_its_lane_ended_is_refused_and_not_built_again`
Expected: PASS (1 passed). If it fails, stop and report the test and the failing assertion; do not edit `unlit/`.

- [ ] **Step 7: Write test 3, a built card planned again and then canceled**

Append after test 2. One edit, in this order: `a2` set back, `b2` added, `B` unblocked, then `A` blocked by `B`; then the cancel of `a2` is put into the playing agent's own `calls` at `b2`'s implement, keyed by `b2`'s card id (it is not in `w.ids` when `playing` is called, so it cannot be a key of `playing`).

```python
def test_a_built_card_planned_again_and_then_canceled_is_not_built_a_second_time():
    w = a_then_b()

    def planned_again() -> None:
        marked(w, "a2", "todo")
        joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))
        rechained(w, "B")
        rechained(w, "A", "B")
        agent = w.fakes.launcher.agent
        assert isinstance(agent, CallingAgent)
        agent.calls[(w.ids["b2"], "implement")] = lambda: marked(w, "a2", "canceled")

    playing(w, calls={("b1", "implement"): planned_again})

    report = run_milestone(w)

    a_then_b_built_once(w, report, ["B", "A"])
    assert w.statuses()["a2"] == "canceled"
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == [
        ([w.ids["b2"]], []), ([], []),
    ]
    assert noticed(w, "board_change_refused") == []
    assert [phases(w).count(("a2", phase)) for phase in TASK_PHASES] == [1] * len(TASK_PHASES)
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "a2"), INTEGRATED_BRANCH) == ""
```

- [ ] **Step 8: Run test 3**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k test_a_built_card_planned_again_and_then_canceled_is_not_built_a_second_time`
Expected: PASS (1 passed). If it fails, stop and report the test and the failing assertion (for an unscripted wait, the `board_change_refused` text the wired pause names); do not edit `unlit/`.

- [ ] **Step 9: Write test 4, a `done` mark the board missed**

Append after test 3. The trigger is made before the run starts; the effect drops it first, then adds `b2`, so the next replan writes the mark.

```python
def test_a_card_whose_done_mark_was_missed_is_built_once():
    w = a_then_b()
    on_the_board(refusing(w, "a1"))

    def mark_allowed_and_added() -> None:
        on_the_board("DROP TRIGGER refuse_the_mark")
        joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))

    playing(w, calls={("b1", "implement"): mark_allowed_and_added})

    report = run_milestone(w)

    repaired = f"re-applied the mark 'done' on {w.ids['a1']}: the board said 'in_progress'"
    a_then_b_built_once(w, report, ["A", "B"])
    assert [notice["text"] for notice in noticed(w, "mark_repaired")] == [repaired]
    assert repaired in report["warnings"]
    assert any(
        "best-effort phase 'mark_done' failed" in each and "the board refuses the mark" in each for each in report["warnings"]
    )
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == [([w.ids["b2"]], [])]
    assert noticed(w, "board_change_refused") == []
    assert [phases(w).count(("a1", phase)) for phase in TASK_PHASES] == [1] * len(TASK_PHASES)
    assert w.statuses()["a1"] == "done"
```

- [ ] **Step 10: Run test 4**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k test_a_card_whose_done_mark_was_missed_is_built_once`
Expected: PASS (1 passed). If it fails, stop and report the test and the failing assertion; do not edit `unlit/`.

- [ ] **Step 11: Run the whole test file**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py`
Expected: PASS, every test of the file, the four new ones included. If an existing test fails, stop and report it.

- [ ] **Step 12: Lint, architecture and size**

Run: `uv run ruff check` — Expected: `All checks passed!` (fix only line length, import order or formatting in the new lines; never add a `# noqa`).
Run: `uv run xarch check --strict` — Expected: no violations. Never loosen a guard. If `no-duplicates` names two of the new tests, stop and report the lines it names; never loosen the guard.
Run: `git diff -M --numstat` — Expected: one file, `tests/modules/runs/application/services/test_milestone_run_service.py`, about 150 added lines and 0 deleted; well under 400. If over 400, stop and say it splits as tests 1 and 2 on one card, tests 3 and 4 with `on_the_board` and `refusing` on another.
Run: `git diff -U0 tests/modules/runs/application/services/test_milestone_run_service.py | grep -n "^+.*#"` — Expected: no output (no `#` comment among the new lines).

- [ ] **Step 13: Commit**

```bash
git add tests/modules/runs/application/services/test_milestone_run_service.py
git commit -m "test(runs): a built card set back, planned twice or with a missed mark is built once

Plan-Hash: <the Plan-Hash of this card's docs commit>"
```

The commit message carries the `Plan-Hash` trailer of the docs commit that added this spec and plan: read it with `git log -1 --format=%B -- docs/superpowers/plans/6-5-tests-built-cards-83d13959.md` and copy its `Plan-Hash:` line.

---

## Self-review against the spec

- §1 four tests with the exact names, in the given order, appended after the 6.4 test; helpers of §6 in the same file; no file of `unlit/` changes: Steps 2, 3, 5, 7, 9.
- §3 boards: test 1 one story `A`; tests 2-4 `a_then_b()` with `B` blocked by `A`; board changes from `playing(w, calls=...)` using only `joined`, `marked`, `rechained` and, in test 4, `on_the_board`; test 3's `b2` call put into the `CallingAgent`'s own `calls` by card id after `joined`; test 2 on `w.replans(pause)`, tests 1, 3, 4 on the wired replan: Steps 3, 5, 7, 9.
- §4.1: effect at `("a2", "implement")`; done and run rows; one `mark_repaired` text and `warnings == [repaired]`; no replan and no refusal; `a1` phases once; `launched`, `driven`; statuses; `a2` in the integration; merged `[A]`: Step 3.
- §4.2: effect order (`marked` a1 `todo`, then `joined` b2); pause sets `a1` `done` on its first call only; exact refusal text; `waited == [60.0]`; one refusal notice; one replan `([b2], [])`; built once each, merged `[A, B]`; `a1` `done`; `b2` in the integration: Step 5.
- §4.3: effect order (a2 `todo`, b2 joined, `rechained(B)`, `rechained(A, B)`, the cancel call at b2's implement); built once each, merged `[B, A]`; `a2` canceled; replans `[([b2], []), ([], [])]`; no refusal; `a2` in the integration: Step 7.
- §4.4: trigger before the run; effect drops it, then joins b2; built once each, merged `[A, B]`; one `mark_repaired` text in the notices and in `warnings`; the missed `mark_done` warning; one replan `([b2], [])`; no refusal; `a1` `done`: Step 9.
- §5 error paths: unscripted waits fail through the wired pause (tests 1, 3, 4); a second launch fails `a_then_b_built_once` or the `TASK_PHASES` counts; stop-and-report in Steps 4, 6, 8, 10, 11.
- §6 helpers: `BOARD_DB`, `on_the_board` (with `contextlib.closing`, `import sqlite3` added), `refusing`, `a_then_b`, `a_then_b_built_once` with exactly the spec's assertions; `CallingAgent` added to the existing import; no other import change: Steps 1, 2.
- §7 tier: service tier, the one file: Task 1 Files.
- §8 out of scope untouched; the `could not repair the marks of story` text of test 4 is not asserted.
- §9 size: about 150 lines; Step 12 checks it and names the split above 400.
- Review Focus: item 1 adds the `TASK_PHASES` counts to tests 2, 3, 4 (Steps 5, 7, 9); items 2-5 are pinned by the spec's own assertions (Steps 3, 5, 7, 9).
- Placeholder scan: the only `<...>` is the `Plan-Hash` value, which the docs commit creates after this plan; Step 13 says where to read it.
- Names and signatures match the file: `noticed`, `driven`, `run_milestone`, `w.replans`, `marked`, `rechained`, `joined`, `playing`, `CallingAgent`, `launched`, `phases`, `branch`, `run_rows`, `CardSeed`, `git`, `DATA`, `REPO`, `INTEGRATED_BRANCH`, `TASK_PHASES`.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text ffc39818 -->
