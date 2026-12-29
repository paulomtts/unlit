# 6.3 tests: cards added under a story that is finished, and before the card in hand — design spec

Card `05bde8c3` (plan card 6.3 of `docs/superpowers/plans/2026-12-28-live-board-3.md` on the local branch
`docs/live-board-3-spec`). Kind: behavior, tests only. Plan-Key `live-board-3/reopened-stories`. Estimate about 220
counted lines; the shapes below need about 130. After card 6.2 (`fc15c32d`, merged: the behaviour 2 to 4 tests and the
helpers `first_brief`, `noticed`, `comments_on` are at the end of the test file).

## 1. Goal

Over a whole milestone run, wired as `bootstrap/` wires it, four tests prove that:

1. a card added under a story whose other cards are all closed (by the run, or before it started) is built by the same
   run, its story ends `done`, and its work is integrated;
2. two replans in a row, the first of which opens a `done` story again, still build that story's new card once;
3. a new card put before the card in hand is refused, with the built-work text, until the board is fixed; then the run
   goes on and ends `done`, and the card in hand is never built again.

The tests, appended at the end of `tests/modules/runs/application/services/test_milestone_run_service.py`, after the
behaviour 4 test:

1. `test_a_card_that_replaces_the_last_open_card_of_a_story_is_built`
2. `test_two_replans_in_a_row_over_a_reopened_story_build_its_card`
3. `test_a_card_under_a_story_finished_before_the_run_is_built`
4. `test_a_new_card_put_before_the_card_in_hand_is_refused_until_it_is_moved_after_it`

No file of `unlit/` changes. No other file changes.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| `R-ADD`: a subtask added to a running milestone is run by the same run once the cards in hand have ended. | design §2 l.209 |
| `R-REOPEN`: a card added under a `done` story is run; the story is opened on the board when the plan is accepted. | design §2 l.218 |
| `R-BUILT`: a plan that would lose built or begun work is refused, by a replan and by `unlit resume` alike, with one text. | design §2 l.219 |
| The replan calls the safe resume's plan (`recorded_work`, `built_tree`, `built_work_problems` ...); a `done` story with an open subtask reads `in_progress`. | design §3.1 l.237-276 |
| A refused read waits `BLOCKER_POLL_SECONDS` (60 s) and reads again; a `CardShapeError` is a refused read; the refusal text is `<error type name>: <message>`. | design D4 l.360-371 |
| `board_replan` carries `added`, `removed`; `board_change_refused` is told once per distinct refusal. | design §7 l.747-748 |
| §9 rows "Put a new card before the card being built, or before a built one" (refused: `card X is open and stands before card Y, which this run already built`; move it after the built cards) and "Add a subtask under a story that is `done`" (it is built; the story turns `in_progress` when the run plans, then `done` again). | design §9 l.797, l.799 |
| The refusal text itself: `card <open id> is open and stands before card <built id>, which this run already built; set it done again, or move it after the built cards`, raised as `CardShapeError("built work: ...")`. | `unlit/modules/runs/application/logic/built_work.py:146`, design §3.1 l.247 |
| Card rules: tests only; no `#` comments; docstrings state the contract only; real code wired as `bootstrap/` wires it, only edges faked; nothing added to `tests/fakes/`; no sleep, no wall clock; never loosen or edit an existing assertion; stop above 400 changed lines; a failing test is a defect of an earlier card: stop and report it, do not edit `unlit/`. | card description, "Rules", "Safety", "Stop" |

Where the card differs from the plan or the design, the card is right.

## 3. How every test steers the run

- The board is built with `a_board(a_story(...), ...)` of `tests/modules/runs/application/services/milestone_program.py`.
  `a_story(title, *subtasks, blocked_by=..., done=...)` chains the subtasks in order; `done` names cards set `done`.
  A card set `done` before the run gets a real branch with `finished(w, title)` (cut from `main`, one commit).
- A board change in the middle of a run is made from inside an agent's implement phase:
  `playing(w, calls={(title, "implement"): effect})`. The effect runs on that lane's thread before the agent answers.
  Every key names a title `w.ids` holds when `playing` is called. Effects use only `joined` (milestone program) and
  `marked`, `rechained` (`tests/modules/runs/application/wired.py`). In every test below, the lanes that make a change
  run in different rounds, so one card at a time changes the board; no `Held` or event is needed.
- Tests 1 to 3 run `run_milestone(w)`: the wired replan, whose pause fails the test if the run ever waits. None of
  these boards is unsound, so a wait is a defect of an earlier card.
- Test 4 runs `run_milestone(w, replans=w.replans(pause))` with a local pause (section 4.4).
- All four shapes were tried against the code at `d37597e2` in a throw-away file that was deleted again; each passed
  with the expectations below. The first run of each test in the plan is therefore expected to pass.

## 4. Observable behavior the tests pin

Read after `report = run_milestone(...)`. "Notices of code X" means `noticed(w, "X")` (payloads of `warning` events
whose `code` is X, oldest first). "In the integration" means
`git(REPO, "merge-base", "--is-ancestor", branch(w, title), INTEGRATED_BRANCH) == ""`.

Every test asserts, besides its own lines below: `report["done"] is True` and `run_rows(w) == ["started", "done"]`.

### 4.1 Test 1: a card that replaces the last open card of a story (`R-ADD`, `R-REOPEN`)

- Board: `a_board(a_story("A", "a1", "a2"), a_story("B", "b1", blocked_by=["A"]))`.
- Effects:
  - on `("a1", "implement")`: `marked(w, "a2", "canceled")`. After round 1 the run plans again without `a2`; `A` has
    no open card left, so it is closed (`done`) and `B` runs.
  - on `("b1", "implement")`: `joined(w, CardSeed("a3", parent="A", blocked_by=["a1"]))`, under the now closed story
    `A`, chained after its last built card.
- Expected:
  - `launched(w) == ["a1", "b1", "a3"]`; `a2` never launched and `w.statuses()["a2"] == "canceled"`.
  - `phases(w).count(("a3", "implement")) == 1`.
  - `driven(w) == [("a1", "main"), ("b1", branch(w, "a1")), ("a3", branch(w, "a1"))]`: `a3` is stacked on `a1`.
  - Notices of code `board_replan`, as `(added, removed)`: `[([], [w.ids["a2"]]), ([w.ids["a3"]], [])]`.
  - `w.statuses()["a3"] == "done"`, `w.statuses()["A"] == "done"`.
  - `a3` in the integration; `report["integrated"]["merged"] == [w.ids["A"], w.ids["B"]]`.

### 4.2 Test 2: two replans in a row over a reopened story (`R-ADD`, `R-REOPEN`)

- Board: `a_board(a_story("A", "a1"), a_story("C", "c1", blocked_by=["A"]), a_story("B", "b1", blocked_by=["C"],
  done=["B", "b1"]))`, then `finished(w, "b1")`. `B` is `done` before the run and waits for `C`, which waits for `A`.
- Effects:
  - on `("a1", "implement")`: `joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))`. Replan 1 opens `B` again;
    `b2` cannot start, because `B` waits for `C`.
  - on `("c1", "implement")`: `joined(w, CardSeed("c2", parent="C", blocked_by=["c1"]))`. Replan 2 comes after round 2,
    before `b2` starts, and must keep `b2` in the plan.
- Expected:
  - `launched(w) == ["a1", "c1", "c2", "b2"]`: `b2` starts only after the second replan and after `C` ended.
  - `phases(w).count(("b2", "implement")) == 1`.
  - `driven(w) == [("a1", "main"), ("c1", branch(w, "a1")), ("c2", branch(w, "c1")), ("b2", branch(w, "b1"))]`.
  - Notices of code `board_replan`, as `added`: `[[w.ids["b2"]], [w.ids["c2"]]]`, each `removed == []`.
  - `w.statuses()["b2"] == "done"`, `w.statuses()["B"] == "done"`.
  - `b2` in the integration; `report["integrated"]["merged"] == [w.ids["A"], w.ids["C"], w.ids["B"]]`.

### 4.3 Test 3: a card under a story finished before the run (`R-ADD`, `R-REOPEN`)

- Board: `a_board(a_story("A", "a1"), a_story("B", "b1", done=["B", "b1"]))`, then `finished(w, "b1")`.
- Effect on `("a1", "implement")`: `joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))`.
- Expected:
  - `launched(w) == ["a1", "b2"]`; `phases(w).count(("b2", "implement")) == 1`.
  - `driven(w) == [("a1", "main"), ("b2", branch(w, "b1"))]`: `b2` is stacked on the branch `finished` cut.
  - Notices of code `board_replan`, as `(added, removed)`: `[([w.ids["b2"]], [])]`.
  - `w.statuses()["b2"] == "done"`, `w.statuses()["B"] == "done"`.
  - `b2` in the integration; `report["integrated"]["merged"] == [w.ids["A"], w.ids["B"]]`.

### 4.4 Test 4: a new card before the card in hand (`R-BUILT`, `R-ADD`)

- Board: `a_board(a_story("A", "a1", "a2"))`.
- Effect on `("a1", "implement")`, in this order: `joined(w, CardSeed("a0", parent="A"))`, then
  `rechained(w, "a1", "a0")`. The board's chain is now `a0 -> a1 -> a2`: an open card stands before `a1`, which is in
  hand.
- Pause: a local `async def pause(seconds: float) -> None` that appends `seconds` to a list `waited`; on its first call
  only, it moves `a0` after `a1` with `rechained(w, "a1")`, `rechained(w, "a0", "a1")`, `rechained(w, "a2", "a0")`, in
  that order (unchaining `a1` first, so no cycle is made). Passed as `replans=w.replans(pause)`.
- Expected:
  - `waited == [60.0]`: the run waited exactly once.
  - Exactly one notice of code `board_change_refused`, whose `text ==
    f"CardShapeError: built work: card {w.ids['a0']} is open and stands before card {w.ids['a1']}, which this run
    already built; set it done again, or move it after the built cards"`.
  - The card in hand is built once: `[phases(w).count(("a1", phase)) for phase in TASK_PHASES] == [1] *
    len(TASK_PHASES)`.
  - `launched(w) == ["a1", "a0", "a2"]` and `driven(w) == [("a1", "main"), ("a0", branch(w, "a1")), ("a2", branch(w,
    "a0"))]`: no card started while the board was refused, and the moved card is built after the card in hand.
  - Notices of code `board_replan`, as `(added, removed)`: `[([w.ids["a0"]], [])]` (the refused read is no replan).
  - `w.statuses()["a0"] == "done"`, `w.statuses()["a1"] == "done"`.
  - `a2` in the integration; `report["integrated"]["merged"] == [w.ids["A"]]`.

### 4.5 Error paths

Only test 4 exercises one: the built-work refusal of a replan, its notice, one wait of 60 seconds, and the board read
again after the wait. A refusal in tests 1 to 3 fails the test through the wired pause, naming the last
`board_change_refused` text: a defect of an earlier card (section 7).

## 5. Tests and their tier

All four are in the tier `tests/modules/runs/application/services/`: the behaviour spans a whole milestone run (lanes
per round, read-again, replan, story opened again on the board, wait for a refused board, integration), so it needs
`MilestoneRunService` with the real engine and the real replan wired as `bootstrap/` wires them; only the agent
process, clock, sleep and random ids are faked, and `git` is real in the sandbox. The rules are pinned lower already
(`built_work` and `built_tree` logic tests, the engine tests of `test_milestone_engine_service.py` near l.1842, l.1861,
l.2163); only this tier shows them end to end through the run's report, the run rows and the integration branch.

| Test | Tier | Why |
|---|---|---|
| `test_a_card_that_replaces_the_last_open_card_of_a_story_is_built` | services (`test_milestone_run_service.py`) | `R-ADD` and `R-REOPEN` over two replans: a story the run itself closed (its last open card canceled) is opened again by a card added later and integrated |
| `test_two_replans_in_a_row_over_a_reopened_story_build_its_card` | services | `R-REOPEN` across a second replan that comes while the reopened story still waits for a blocker: its card is kept, built once, after the blocker |
| `test_a_card_under_a_story_finished_before_the_run_is_built` | services | `R-REOPEN` for a story `done` before the run, its card's branch real: the added card stacks on that branch and is integrated |
| `test_a_new_card_put_before_the_card_in_hand_is_refused_until_it_is_moved_after_it` | services | `R-BUILT` over a whole run: the replan refuses with the one built-work text, waits, reads again after the fix, and the card in hand is never built again |

## 6. Handed to the planner

- One task, one file: `tests/modules/runs/application/services/test_milestone_run_service.py`, the four tests at its
  end.
- Already imported there and used: `a_board`, `a_story`, `finished`, `joined`, `playing`, `launched`, `phases`,
  `branch`, `run_rows`, `INTEGRATED_BRANCH`, `REPO`, `TASK_PHASES`, `CardSeed`, `git`, `marked`, `rechained`; in the
  file itself: `run_milestone`, `driven`, `noticed`. No new import is expected.
- No new public helper is needed. If `no-duplicates` (four equal statements in two places) bites on the
  repeated tail of tests 1 to 3, factor it into one public helper with a contract-only docstring, for example
  `built_and_integrated(w, report, title, story) -> None`: asserts `report["done"]`, run rows `started`, `done`, the
  card `title` implemented once and `done`, the story `done`, and the card's branch in the integration. Do not reuse
  `one_run_with_one_replan`: it asserts exactly one replan and only `A` merged.
- The pause of test 4 is local to the test (a closure over `waited`); `lifting` of the engine test file is not
  imported (a test module is not imported by another).
- Model to copy: `test_behaviour_4_the_card_in_hand_canceled_keeps_its_work_in_the_stack_and_says_how_to_drop_it`
  (end of the file) for style, `test_an_unsound_board_is_waited_for_and_the_run_then_goes_on` of
  `test_milestone_engine_service.py` for the pause.
- Steps run only `uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py` (or with `-k`
  on the four names), `uv run ruff check`, `uv run xarch check --strict`; never the whole suite.
- Tests are written against code that exists, so their first run is expected to pass; no step edits `unlit/`.

## 7. Stop conditions

- Any of the four tests fails: a defect of an earlier card. Stop, report the test and the failing assertion (for a
  wait, the `board_change_refused` text), and do not edit `unlit/`.
- An existing test of the file fails: stop and report it.
- `git diff -M --numstat` shows more than 400 changed lines (plans and specs not counted): stop, and say where it would
  split (tests 1 to 3 on one card, test 4 on another).
- A test seems to need a new fake, stored field, event kind, run status, command, option or exit code: stop and say so.

## 8. Out of scope

- Behaviours 1 to 4 (cards 6.1, 6.2, done).
- A card put before a built card that is not in hand, a built card set back to `todo`, two built cards swapped, a
  built card moved to another story or milestone: other built-work rows, pinned by `built_work` logic tests or later
  cards of S6.
- A `done` story that also holds a forgotten open card (`board_fault_known`, `R-KNOWN`), finished cards a run cannot
  trust (`R-LINK`, card 6.4), the escalation after `BOARD_WAIT_POLLS` refused reads (pinned at engine tier).
- The order of the story on the board while it is open again (`in_progress` before its lane starts): pinned by the
  engine test near l.1842; these tests pin only the end state.
- Any edit of `unlit/`, `tests/fakes/`, `milestone_program.py`, `wired.py`, `architecture/`, `tests/architecture/`,
  `ruff.toml`, `tests/recordings/`, `pyproject.toml`, `uv.lock`.
- The README and ADR (`R-DOCS`).


# 6.3 tests: cards added under a finished story, and before the card in hand — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Four milestone-run tests that prove a card added under a closed story is built by the same run, and a new card put before the card in hand is refused until it is moved after it.

**Architecture:** Tests only. The four tests are appended at the end of `tests/modules/runs/application/services/test_milestone_run_service.py`, after `test_behaviour_4_the_card_in_hand_canceled_keeps_its_work_in_the_stack_and_says_how_to_drop_it`. Each builds a board with `a_board`/`a_story`, changes the board from inside an agent's implement phase with `playing(w, calls=...)`, runs the whole milestone with `run_milestone`, and reads the report, the run rows, the launches, the stored bases, the `warning` notices, the board statuses and the integration branch. No file of `unlit/` changes.

**Tech Stack:** Python 3, pytest (`pytest-xdist`), real `git` in the sandbox, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/6-3-tests-cards-added-05bde8c3.md` (prepended above).

## Global Constraints

- Tests only: no file of `unlit/` changes; no other file than `tests/modules/runs/application/services/test_milestone_run_service.py` changes.
- No `#` comments in `unlit/` or `tests/` (tool directives stay); the `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only.
- Real code wired as `bootstrap/` wires it, only edges faked; nothing added to `tests/fakes/`.
- No sleep, no wall clock; the pause of test 4 never sleeps.
- Never loosen or edit an existing assertion, test, guard or gate.
- Stop above 400 changed lines (`git diff -M --numstat`, plans and specs not counted).
- A failing test is a defect of an earlier card: stop and report it (for a wait, the `board_change_refused` text); do not edit `unlit/`.
- Steps run only this file's tests (`uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py`, or `-k` on the four names), `uv run ruff check`, `uv run xarch check --strict`; never the whole suite. Wrap pytest in `timeout 900`.
- Line length is 140 (`ruff.toml`).

## Review Focus

1. A canceled card that was never launched must leave no branch behind; test 1 pins `git(REPO, "branch", "--list", branch(w, "a2")) == ""`.
2. A card set `done` before the run (`b1`) must never be launched again when its story opens; tests 2 and 3 pin it through the exact `launched(w)` lists, which hold no `b1`.
3. A replan that opens a `done` story must not start the new card before its story's blocker ends; test 2 pins `b2` last in `launched(w)` and stacked on `b1`.
4. While the board is refused no card may start; test 4 pins `launched(w) == ["a1", "a0", "a2"]` with `waited == [60.0]` and exactly one `board_change_refused` notice.
5. The refused read must not count as a replan, and the card in hand must never be rebuilt; test 4 pins one `board_replan` notice and every phase of `a1` once.

Note: `no-duplicates` of `xarch` compares only functions of the app, never the tests' (see `~/Code/xarch/xarch/modules/rules/application/logic/duplicates.py`), so the repeated assertions of tests 1 to 3 need no shared helper. No new helper is added.

---

### Task 1: Four tests of cards added under a finished story and before the card in hand

**Files:**
- Modify: `tests/modules/runs/application/services/test_milestone_run_service.py` (append after the last line, l.1192, the end of `test_behaviour_4_the_card_in_hand_canceled_keeps_its_work_in_the_stack_and_says_how_to_drop_it`)

**Interfaces:**
- Consumes (all exist and are already imported in the file; no import changes):
  - From `tests.modules.runs.application.services.milestone_program`: `a_board(*stories) -> Wired`, `a_story(title, *subtasks, blocked_by=(), done=()) -> list[CardSeed]`, `finished(w, *subtasks) -> None`, `joined(w, *seeds) -> None`, `playing(w, plays=None, calls=None) -> None`, `launched(w) -> list[str]`, `phases(w) -> list[tuple[str, str]]`, `branch(w, title) -> str`, `run_rows(w) -> list[str]`, `INTEGRATED_BRANCH`.
  - From `tests.modules.runs.application.wired`: `TASK_PHASES`, `CardSeed(title, parent=None, blocked_by=(), status=None)`, `git(cwd, *args) -> str`, `marked(w, title, status) -> None`, `rechained(w, title, *blockers) -> None` (with no `blockers` it unblocks the card fully), `Wired.statuses() -> dict[str, str]` (title to status), `Wired.replans(pause) -> ReplanService`.
  - From `tests.fakes.edges`: `REPO`.
  - In the test file itself: `run_milestone(w, supervisors=None, *, replans="wired", **overrides) -> dict[str, Any]`, `driven(w) -> list[tuple[str, str]]`, `noticed(w, code) -> list[dict[str, Any]]`.
- Produces: four test functions; nothing later tasks rely on.

- [ ] **Step 1: Write test 1, a card that replaces the last open card of a story**

Append at the end of `tests/modules/runs/application/services/test_milestone_run_service.py` (two blank lines before it):

```python
def test_a_card_that_replaces_the_last_open_card_of_a_story_is_built():
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1", blocked_by=["A"]))
    playing(w, calls={
        ("a1", "implement"): lambda: marked(w, "a2", "canceled"),
        ("b1", "implement"): lambda: joined(w, CardSeed("a3", parent="A", blocked_by=["a1"])),
    })

    report = run_milestone(w)

    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert (launched(w), w.statuses()["a2"]) == (["a1", "b1", "a3"], "canceled")
    assert git(REPO, "branch", "--list", branch(w, "a2")) == ""
    assert phases(w).count(("a3", "implement")) == 1
    assert driven(w) == [("a1", "main"), ("b1", branch(w, "a1")), ("a3", branch(w, "a1"))]
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == [
        ([], [w.ids["a2"]]), ([w.ids["a3"]], []),
    ]
    assert (w.statuses()["a3"], w.statuses()["A"]) == ("done", "done")
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "a3"), INTEGRATED_BRANCH) == ""
    assert report["integrated"]["merged"] == [w.ids["A"], w.ids["B"]]
```

- [ ] **Step 2: Run test 1**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k test_a_card_that_replaces_the_last_open_card_of_a_story_is_built`
Expected: PASS (1 passed). The code exists already (spec §3: the shape passed at `d37597e2`). If it fails, stop and report the test and the failing assertion (for a wait, the `board_change_refused` text the wired pause names); do not edit `unlit/`.

- [ ] **Step 3: Write test 2, two replans in a row over a reopened story**

Append after test 1:

```python
def test_two_replans_in_a_row_over_a_reopened_story_build_its_card():
    w = a_board(
        a_story("A", "a1"), a_story("C", "c1", blocked_by=["A"]), a_story("B", "b1", blocked_by=["C"], done=["B", "b1"]),
    )
    finished(w, "b1")
    playing(w, calls={
        ("a1", "implement"): lambda: joined(w, CardSeed("b2", parent="B", blocked_by=["b1"])),
        ("c1", "implement"): lambda: joined(w, CardSeed("c2", parent="C", blocked_by=["c1"])),
    })

    report = run_milestone(w)

    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert launched(w) == ["a1", "c1", "c2", "b2"]
    assert phases(w).count(("b2", "implement")) == 1
    assert driven(w) == [("a1", "main"), ("c1", branch(w, "a1")), ("c2", branch(w, "c1")), ("b2", branch(w, "b1"))]
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == [
        ([w.ids["b2"]], []), ([w.ids["c2"]], []),
    ]
    assert (w.statuses()["b2"], w.statuses()["B"]) == ("done", "done")
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "b2"), INTEGRATED_BRANCH) == ""
    assert report["integrated"]["merged"] == [w.ids["A"], w.ids["C"], w.ids["B"]]
```

- [ ] **Step 4: Run test 2**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k test_two_replans_in_a_row_over_a_reopened_story_build_its_card`
Expected: PASS (1 passed). If it fails, stop and report it; do not edit `unlit/`.

- [ ] **Step 5: Write test 3, a card under a story finished before the run**

Append after test 2:

```python
def test_a_card_under_a_story_finished_before_the_run_is_built():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", done=["B", "b1"]))
    finished(w, "b1")
    playing(w, calls={("a1", "implement"): lambda: joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))})

    report = run_milestone(w)

    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert launched(w) == ["a1", "b2"]
    assert phases(w).count(("b2", "implement")) == 1
    assert driven(w) == [("a1", "main"), ("b2", branch(w, "b1"))]
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == [([w.ids["b2"]], [])]
    assert (w.statuses()["b2"], w.statuses()["B"]) == ("done", "done")
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "b2"), INTEGRATED_BRANCH) == ""
    assert report["integrated"]["merged"] == [w.ids["A"], w.ids["B"]]
```

- [ ] **Step 6: Run test 3**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k test_a_card_under_a_story_finished_before_the_run_is_built`
Expected: PASS (1 passed). If it fails, stop and report it; do not edit `unlit/`.

- [ ] **Step 7: Write test 4, a new card before the card in hand**

Append after test 3. The pause is local to the test (do not import `lifting` from the engine test file). On its first call it moves `a0` after `a1`: first `a1` is unblocked fully, then `a0` is blocked by `a1`, then `a2` by `a0`, in that order, so no cycle is ever made.

```python
def test_a_new_card_put_before_the_card_in_hand_is_refused_until_it_is_moved_after_it():
    w = a_board(a_story("A", "a1", "a2"))
    waited: list[float] = []

    def put_before_a1() -> None:
        joined(w, CardSeed("a0", parent="A"))
        rechained(w, "a1", "a0")

    async def pause(seconds: float) -> None:
        waited.append(seconds)
        if len(waited) == 1:
            rechained(w, "a1")
            rechained(w, "a0", "a1")
            rechained(w, "a2", "a0")

    playing(w, calls={("a1", "implement"): put_before_a1})

    report = run_milestone(w, replans=w.replans(pause))

    refusal = (
        f"CardShapeError: built work: card {w.ids['a0']} is open and stands before card {w.ids['a1']}, which this run "
        "already built; set it done again, or move it after the built cards"
    )
    assert (report["done"], run_rows(w), waited) == (True, ["started", "done"], [60.0])
    assert [notice["text"] for notice in noticed(w, "board_change_refused")] == [refusal]
    assert [phases(w).count(("a1", phase)) for phase in TASK_PHASES] == [1] * len(TASK_PHASES)
    assert launched(w) == ["a1", "a0", "a2"]
    assert driven(w) == [("a1", "main"), ("a0", branch(w, "a1")), ("a2", branch(w, "a0"))]
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == [([w.ids["a0"]], [])]
    assert (w.statuses()["a0"], w.statuses()["a1"]) == ("done", "done")
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "a2"), INTEGRATED_BRANCH) == ""
    assert report["integrated"]["merged"] == [w.ids["A"]]
```

- [ ] **Step 8: Run test 4**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k test_a_new_card_put_before_the_card_in_hand_is_refused_until_it_is_moved_after_it`
Expected: PASS (1 passed). If it fails, stop and report the test and the failing assertion; do not edit `unlit/`.

- [ ] **Step 9: Run the whole test file**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py`
Expected: PASS, every test of the file, the four new ones included. If an existing test fails, stop and report it.

- [ ] **Step 10: Lint, architecture and size**

Run: `uv run ruff check` — Expected: `All checks passed!` (fix only line length or formatting in the new tests; never add a `# noqa`).
Run: `uv run xarch check --strict` — Expected: no violations. Never loosen a guard.
Run: `git diff -M --numstat` — Expected: one file, `tests/modules/runs/application/services/test_milestone_run_service.py`, about 90 added lines, 0 deleted; well under 400. If over 400, stop and say it splits as tests 1 to 3 on one card, test 4 on another.
Run: `grep -n "#" tests/modules/runs/application/services/test_milestone_run_service.py | tail -5` — Expected: no `#` comment among the new lines.

- [ ] **Step 11: Commit**

```bash
git add tests/modules/runs/application/services/test_milestone_run_service.py
git commit -m "test(runs): cards added under a finished story are built, and a card put before the card in hand is refused until moved

Plan-Hash: <the Plan-Hash of this card's docs commit>"
```

The commit message carries the `Plan-Hash` trailer of the docs commit that added this spec and plan: read it with `git log -1 --format=%B -- docs/superpowers/plans/6-3-tests-cards-added-05bde8c3.md` and copy its `Plan-Hash:` line.

---

## Self-review against the spec

- §1 four tests with the exact names, appended at the end of the one file, after the behaviour 4 test; no file of `unlit/` changes: Steps 1, 3, 5, 7.
- §3 boards built with `a_board`/`a_story`, `finished` for `b1`, board changes from `playing(w, calls=...)` using only `joined`, `marked`, `rechained`, lanes that change the board in different rounds; tests 1 to 3 on `run_milestone(w)`, test 4 on `run_milestone(w, replans=w.replans(pause))` with a local pause: Steps 1, 3, 5, 7.
- Every test asserts `report["done"] is True` and `run_rows(w) == ["started", "done"]`: first assertion of each test.
- §4.1: `launched`, `a2` canceled, `a3` implemented once, `driven` with `a3` on `a1`, two `board_replan` notices `([], [a2])`, `([a3], [])`, `a3` and `A` done, `a3` in the integration, merged `[A, B]`: Step 1 (plus Review Focus 1, `a2` has no branch).
- §4.2: `launched` `[a1, c1, c2, b2]`, `b2` implemented once, `driven` with `b2` on `b1`, notices `added` `[[b2], [c2]]` each `removed == []`, `b2` and `B` done, in the integration, merged `[A, C, B]`: Step 3.
- §4.3: `launched` `[a1, b2]`, `b2` once, `driven` with `b2` on `b1`, one notice `([b2], [])`, `b2` and `B` done, in the integration, merged `[A, B]`: Step 5.
- §4.4: effect order `joined` then `rechained(a1, a0)`; pause appends, fixes on first call only in the order `a1`, `a0`, `a2`; `waited == [60.0]`; exactly one `board_change_refused` with the exact text; every phase of `a1` once; `launched`, `driven`; one `board_replan` `([a0], [])`; `a0`, `a1` done; `a2` in the integration; merged `[A]`: Step 7.
- §4.5 error path only in test 4; a refusal in tests 1 to 3 fails through the wired pause: Steps 2, 4, 6.
- §6 one task, one file, no new import, no new helper (the `no-duplicates` rule does not compare tests), `lifting` not imported, steps run only this file, ruff and xarch: Steps 2 to 10.
- §7 stop conditions: Steps 2, 4, 6, 8, 9, 10.
- §8 nothing out of scope is touched.
- Placeholder scan: the only `<...>` is the `Plan-Hash` value, which the docs commit creates after this plan; Step 11 says where to read it.
- Names and signatures match the file: `noticed`, `driven`, `run_milestone`, `w.replans`, `rechained`, `marked`, `joined`, `finished`, `CardSeed`.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text bd0aeb6e -->
