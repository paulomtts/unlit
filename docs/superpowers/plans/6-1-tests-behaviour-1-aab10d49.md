# 6.1 tests: behaviour 1, cards added, canceled and reordered — design spec

Card `aab10d49` (plan card 6.1 of `docs/superpowers/plans/2026-12-28-live-board-3.md` on the local branch
`docs/live-board-3-spec`, l.929). Kind: behavior, tests only. Plan-Key `live-board-3/four-added`. Estimate about 170
counted lines. First card of story S6.

## 1. Goal

The owner's first behaviour (design §1, l.152-153: "You add, cancel or reorder cards that have not started: the run
finishes the cards in hand, then plans the rest again from the board. It is the same run: one run id, one lease, no
stop and no restart") is proved over a whole milestone run, wired as `bootstrap/` wires it, by three tests whose
names say so:

1. `test_behaviour_1_a_card_added_while_the_milestone_runs_is_built_by_the_same_run`
2. `test_behaviour_1_a_card_canceled_before_it_starts_is_never_built`
3. `test_behaviour_1_cards_reordered_before_they_start_are_built_in_the_new_order`

No file of `unlit/` changes. The only file is
`tests/modules/runs/application/services/test_milestone_run_service.py`; the three tests go at its end.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| Behaviour 1: the run finishes the cards in hand, then plans the rest again; one run id, one lease, no stop and no restart. | design `2026-12-28-live-board-3-design.md` §1 l.152-153 |
| `R-ADD`: a subtask added to a running milestone is run by the same run once the cards in hand have ended. | design l.209 |
| `R-CANCEL`: a subtask `canceled` before it starts is never driven. | design l.210 |
| `R-ORDER`: cards that have not started run in the order and on the stack the board gives at the replan. | design l.211 |
| `R-INHAND`: a card in hand is never stopped, paused or restarted because the board changed. | design l.213 |
| `R-CONTROL`: the lease is never interrupted by a replan; the run row stays `started` from start to end. | design l.224 |
| `R-SAME`: no event kind, run status, command, exit code or stored field changes. | design l.228 |
| The notice `board_replan` is a `warning` event with `code`, `text`, `added`, `removed`; it is written once per replan. | design §7 l.747; §6.2 step 6 l.584 |
| §9 "Add a subtask, chained after the last one": cards in hand finish, the run plans again and builds the new card; `unlit watch` shows one `board_replan` warning. | design l.795 |
| §9 "Cancel a card in the middle of a chain": the board is unsound until the next card is blocked by the one before; then the next card is built on the card before. | design l.801 |
| §9 "Reorder cards that have not started": built in the new order, each stacked on the one before. | design l.802 |
| Card rules: tests only; no `#` comments; docstrings state the contract only; real code wired as `bootstrap/` wires it, only edges faked; nothing added to `tests/fakes/`; no sleep, no wall clock; never loosen or edit an existing assertion; stop above 400 changed lines; a failing test is a defect of an earlier card: stop and report it, do not edit `unlit/`. | card description, "Rules", "Safety", "Stop" |

Where the card differs from the plan or the design, the card is right.

## 3. How every test steers the run

- The board is one story, `a_board(a_story("A", ...))` of
  `tests/modules/runs/application/services/milestone_program.py`, so the run has one lane and the story's tip is the
  only branch Integrate merges.
- The edit of the board is made from inside the implement phase of `a1`, the card in hand:
  `playing(w, calls={("a1", "implement"): effect})`. The effect runs on the lane's thread before the agent answers,
  so the edit lands while `a1` is in hand and before any later card starts. The whole edit is made inside that one
  effect, so the board is sound again before the agent answers (design l.801: the intermediate shape of a cancel is
  unsound).
- The effect uses only the program's own commands: `joined` (milestone_program) and `marked`, `rechained` of
  `tests/modules/runs/application/wired.py`. One card at a time changes the board (they change the working directory).
- The run is `run_milestone(w)` of the test file, which carries the wired `ReplanService` with the unscripted pause.
  None of the three edits leaves the board unsound at a read, so no test injects a pause; a run that waited would
  fail the test with the text of the refusal, which is the defect this test exists to catch.

## 4. Observable behavior the tests pin

Common to all three, after `report = run_milestone(w)`:

| # | Observable | How it is read |
|---|---|---|
| C1 | The run ends `done`. | `report["done"] is True` |
| C2 | The card in hand, `a1`, is launched once and ends `done` on the board (`R-INHAND`). | `phases(w).count(("a1", "implement")) == 1`; `w.app.ports.runs.board.show(w.ids["a1"], repo_dir=w.repository).status == "done"` |
| C3 | Every card built is launched once: no card is built twice. | `phases(w).count((t, "implement")) == 1` for each `t` of `launched(w)` |
| C4 | One run: one run id, one lease token, the run rows `started` then `done` (`R-CONTROL`). | `report["run_id"] == run_id(w)`; `len(tokens(w)) == 1`; `run_rows(w) == ["started", "done"]` |
| C5 | One `board_replan` notice, whose `added` and `removed` name the cards the edit added and took out of the plan (design l.747). | the `warning` payloads of `written(w, "warning")` with `code == "board_replan"`: exactly one, with the expected `added` and `removed` lists of card ids |
| C6 | The launches come in the expected order, each on the recorded base the expected stack gives (`R-ORDER`). | `driven(w)` (test file) equals the expected list of `(title, base_branch)` |
| C7 | The integration holds the story's tip, and only story `A` is merged. | `report["integrated"]["merged"] == [w.ids["A"]]`; `git(REPO, "merge-base", "--is-ancestor", branch(w, <last card driven>), INTEGRATED_BRANCH) == ""` |

C3 to C7 are the same statements in the three tests; they live in one helper of the test file (section 6), so the
`xarch` guard `no-duplicates` does not bite.

### 4.1 A card added (`R-ADD`, design l.795)

- Board: `a_board(a_story("A", "a1", "a2"))` (`a2` blocked by `a1`).
- Effect on `("a1", "implement")`: `joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))`.
- Expected: `report["completed"] == [ids of a1, a2, a3]`; `launched(w) == ["a1", "a2", "a3"]`;
  `driven(w) == [("a1", "main"), ("a2", branch(w, "a1")), ("a3", branch(w, "a2"))]`; the notice has
  `added == [w.ids["a3"]]`, `removed == []`; the tip is `branch(w, "a3")`.

### 4.2 A card canceled before it starts (`R-CANCEL`, design l.801)

- Board: `a_board(a_story("A", "a1", "a2", "a3"))` (chain `a1 <- a2 <- a3`).
- Effect on `("a1", "implement")`, in this order: `marked(w, "a2", "canceled")`, then `rechained(w, "a3", "a1")`: the
  middle card canceled and the last card blocked by the first in the same edit.
- Expected: `a2` is never driven: `"a2" not in launched(w)` and no phase of `a2` in `phases(w)`;
  `report["completed"] == [ids of a1, a3]`; `launched(w) == ["a1", "a3"]`;
  `driven(w) == [("a1", "main"), ("a3", branch(w, "a1"))]` (a3 stacked on the first); the notice has `added == []`,
  `removed == [w.ids["a2"]]`; `a2` stays `canceled` on the board; the tip is `branch(w, "a3")`, and
  `branch(w, "a2")` does not exist (`git(REPO, "branch", "--list", branch(w, "a2")) == ""`).

### 4.3 Cards reordered before they start (`R-ORDER`, design l.802)

- Board: `a_board(a_story("A", "a1", "a2", "a3"))` (chain `a1 <- a2 <- a3`).
- Effect on `("a1", "implement")`, in this order so no step makes a cycle: `rechained(w, "a3", "a1")`, then
  `rechained(w, "a2", "a3")`. The new chain is `a1 <- a3 <- a2`.
- Expected: `report["completed"] == [ids of a1, a3, a2]`; `launched(w) == ["a1", "a3", "a2"]`;
  `driven(w) == [("a1", "main"), ("a3", branch(w, "a1")), ("a2", branch(w, "a3"))]`; the notice has `added == []`,
  `removed == []` (the same cards, another order); the tip is `branch(w, "a2")`.

### 4.4 Error paths

No error path is exercised by these tests: each edit leaves a sound board. If the replan refuses any of the three
edits, the run waits, the unscripted pause raises `AssertionError` naming the `board_change_refused` notice, and the
test fails. That is a defect of an earlier card: stop and report it (section 7).

## 5. Tests and their tier

All three tests are in the tier `tests/modules/runs/application/services/` (the application services of `runs`,
wired as `bootstrap/` wires them, over the sandbox repository and the scripted agent): the behaviour is about a whole
milestone run, so it needs `MilestoneRunService` with the real engine, lanes, replan, board and store; only the agent
process, clock, sleep and random ids are faked. A lower tier (a replan or a lane alone) cannot show one run id, one
lease and the integration together; those parts are already pinned there (`test_replan_service.py`,
`test_milestone_engine_service.py`).

| Test | Tier | Why |
|---|---|---|
| `test_behaviour_1_a_card_added_while_the_milestone_runs_is_built_by_the_same_run` | services (`test_milestone_run_service.py`) | `R-ADD` over a whole run: the same run builds the added card after the replan and integrates it |
| `test_behaviour_1_a_card_canceled_before_it_starts_is_never_built` | services | `R-CANCEL` over a whole run: the canceled middle card is never driven and the last card stacks on the first |
| `test_behaviour_1_cards_reordered_before_they_start_are_built_in_the_new_order` | services | `R-ORDER` over a whole run: the new order and stack are the ones built and integrated |

## 6. Handed to the planner

- One task, one file: `tests/modules/runs/application/services/test_milestone_run_service.py`.
- Add to the imports: `marked` and `rechained` from `tests.modules.runs.application.wired` (in the existing
  `from tests.modules.runs.application.wired import ...` line, sorted). `written`, `joined`, `launched`, `phases`,
  `tokens`, `run_rows`, `run_id`, `branch`, `INTEGRATED_BRANCH`, `a_board`, `a_story`, `playing`, `CardSeed`, `git`,
  `REPO` are already imported.
- One helper in the test file, with a contract-only docstring, holds C3 to C7, for example
  `one_run_with_one_replan(w, report, built, added, removed) -> None` where `built` is the expected `driven(w)` list:
  it asserts C3 to C7 for `w` and `report`. It is public in the test file and reached by the three tests, so
  `dead-code.untested` does not bite. It does not go into `milestone_program.py` (card 6.2 may move it there when it
  needs it).
- The model to copy is `test_a_card_renamed_while_it_is_built_keeps_its_branch_for_the_next_card_after_a_replan` of
  the same file (about l.755).
- Steps run only `uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k
  behaviour_1`, `uv run ruff check`, `uv run xarch check --strict`; never the whole suite.
- The tests are written against code that already exists, so their first run is expected to pass; there is no
  red-then-green step that edits `unlit/`.

## 7. Stop conditions

- Any of the three tests fails: a defect of an earlier card. Stop, report the test and what it shows (the failing
  assertion, and for a wait the `board_change_refused` text), and do not edit `unlit/`.
- An existing test of the file fails: stop and report it.
- `git diff -M --numstat` shows more than 400 changed lines (plans and specs not counted): stop, and say where it
  would split (one test per card).
- A test seems to need a new fake, a new stored field, event kind, run status, command, option or exit code: stop
  and say so.

## 8. Out of scope

- Behaviours 2, 3 and 4 (a card edited before it starts, the card in hand edited, the card in hand canceled): card
  6.2.
- A story added or canceled, two lanes, an unsound board that waits and goes on, escalation after 30 reads, claims of
  another run, pause and cancel during a replan: covered by stories 4 and 5 and by later cards of S6, not here.
- Any edit of `unlit/`, `tests/fakes/`, `milestone_program.py`, `wired.py`, `architecture/`, `tests/architecture/`,
  `ruff.toml`, `tests/recordings/`, `pyproject.toml`, `uv.lock`.
- The README and ADR (`R-DOCS`).

---

# 6.1 tests: behaviour 1, cards added, canceled and reordered Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Prove the owner's behaviour 1 (cards added, canceled or reordered before they start are planned again by the same run) over a whole milestone run, with three tests and one shared helper at the end of `tests/modules/runs/application/services/test_milestone_run_service.py`.

**Architecture:** Tests only, no file of `unlit/` changes. Each test builds a one-story board with `a_board(a_story("A", ...))`, edits the board from inside the implement phase of `a1` (the card in hand) through the program's own commands (`joined`, `marked`, `rechained`), runs `run_milestone(w)` with the wired `ReplanService`, and hands the report to one helper `one_run_with_one_replan` that asserts the common observables C1 to C7 of the spec. Test-specific assertions follow the helper call.

**Tech Stack:** Python 3, pytest (`pytest-xdist`), ruff, xarch; the wired program of `tests/modules/runs/application/wired.py` and the milestone fixtures of `tests/modules/runs/application/services/milestone_program.py`.

**Spec:** `docs/superpowers/specs/6-1-tests-behaviour-1-aab10d49.md` (prepended above).

## Global Constraints

- Tests only: no edit of `unlit/`, `tests/fakes/`, `milestone_program.py`, `wired.py`, `architecture/`, `tests/architecture/`, `ruff.toml`, `tests/recordings/`, `pyproject.toml`, `uv.lock`.
- No `#` comments in `tests/`; docstrings state the contract only.
- Real code wired as `bootstrap/` wires it; only edges faked; nothing added to `tests/fakes/`.
- No sleep, no wall clock.
- Never loosen or edit an existing assertion.
- Stop above 400 changed lines (`git diff -M --numstat`, plans and specs not counted).
- A failing test is a defect of an earlier card: stop and report it, do not edit `unlit/`.
- Steps run only `uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k behaviour_1`, `uv run ruff check`, `uv run xarch check --strict`; never the whole suite or a whole folder.
- Line length is 140 (`ruff.toml`).

## Review Focus

1. A board edit whose intermediate shape is unsound (the cancel's `marked` before `rechained`) is read by the run between the two commands: the run would wait and the unscripted pause raises `AssertionError` naming `board_change_refused`. Expected: no read lands mid-edit; pinned by the cancel test passing with exactly one `board_replan` notice (helper asserts the notice list has one entry).
2. A pure reorder (same cards, other `blocked_by`) is not seen as a board change, so no replan runs and the old order is built. Expected: one `board_replan` notice with `added == []` and `removed == []`, and the new order built; pinned by the reorder test's `built` list and the helper's notice check.
3. The card in hand is driven again (restarted) after the replan. Expected: each built card, `a1` included, has exactly one `implement` launch; pinned by the helper's `phases(w).count(...)` check.
4. A canceled card leaves a branch behind or is integrated. Expected: no branch of `a2` in `REPO`, `a2` stays `canceled`, integration holds only `A` with the tip of `a3`; pinned by the cancel test's `git branch --list` check and the helper's integration checks.
5. The replan takes a second lease or a second run row (a stop and restart in disguise). Expected: one run id, one lease token, run rows `["started", "done"]`; pinned by the helper's first assertion.

---

### Task 1: Behaviour 1 over a whole milestone run

**Files:**
- Modify: `tests/modules/runs/application/services/test_milestone_run_service.py:6` (the `collections.abc` import)
- Modify: `tests/modules/runs/application/services/test_milestone_run_service.py:61` (the `tests.modules.runs.application.wired` import)
- Modify: `tests/modules/runs/application/services/test_milestone_run_service.py` (append after the last line, 1031, the end of `test_a_cancel_during_a_write_of_a_replan_waits_for_it_before_the_hold_is_released`)
- Test: the same file.

**Interfaces:**
- Consumes (all existing, none changed):
  - `tests/modules/runs/application/services/milestone_program.py`: `a_board(*stories: Sequence[CardSeed]) -> Wired`; `a_story(title: str, *subtasks: str, blocked_by=(), done=()) -> list[CardSeed]` (each subtask blocked by the one before); `playing(w, plays=None, calls: Mapping[tuple[str, str], Call] | None = None) -> None`; `joined(w, *seeds: CardSeed, prefix=PREFIX) -> None` (puts each new title's id into `w.ids`); `branch(w, title) -> str`; `launched(w) -> list[str]`; `phases(w) -> list[tuple[str, str]]`; `written(w, *kinds) -> list[dict]`; `tokens(w) -> list[str]`; `run_rows(w) -> list[str]`; `run_id(w) -> str`; `INTEGRATED_BRANCH`.
  - `tests/modules/runs/application/wired.py`: `CardSeed(title, parent=..., blocked_by=...)`; `marked(w, title: str, status: str) -> None`; `rechained(w, title: str, *blockers: str) -> None` (makes `blockers` the only blockers of `title`); `git(repository: Path, *args: str) -> str`; `Wired.statuses() -> dict[str, str]` (title to board status).
  - The test file itself: `run_milestone(w) -> dict[str, Any]` (wired replan), `driven(w) -> list[tuple[str, str]]` (each launched title with its stored base branch).
  - `tests/fakes/edges.py`: `REPO`.
  - `unlit/modules/runs/application/services/replan_service.py:265-271`: the `board_replan` warning payload is exactly `{"code": "board_replan", "text": ..., "added": [...], "removed": [...]}`, each list of card ids sorted ascending (`plan_changes` in `unlit/modules/runs/application/logic/pending_work.py:42`). A canceled subtask is not remaining (`remaining_subtasks`), so it is `removed`; a reorder changes neither list.
- Produces: `one_run_with_one_replan(w: Wired, report: dict[str, Any], built: list[tuple[str, str]], *, added: Sequence[str] = (), removed: Sequence[str] = ()) -> None` in the test file (card 6.2 may move it to `milestone_program.py`).

These tests are written against code that already exists, so their first run is expected to PASS. There is no red-then-green step that edits `unlit/`. If a test fails, that is a defect of an earlier card: stop (see Step 7).

- [ ] **Step 1: Extend the imports**

In `tests/modules/runs/application/services/test_milestone_run_service.py`, replace line 6

```python
from collections.abc import Callable
```

with

```python
from collections.abc import Callable, Sequence
```

and replace line 61

```python
from tests.modules.runs.application.wired import TASK_PHASES, TEMPLATE, CardSeed, Wired, git, retitled, wired
```

with (128 characters, under the 140 limit; names sorted as ruff's isort sorts them)

```python
from tests.modules.runs.application.wired import TASK_PHASES, TEMPLATE, CardSeed, Wired, git, marked, rechained, retitled, wired
```

- [ ] **Step 2: Append the shared helper and the three tests**

Append at the end of the file (after the last line of `test_a_cancel_during_a_write_of_a_replan_waits_for_it_before_the_hold_is_released`), with two blank lines before each top-level `def`:

```python


def one_run_with_one_replan(
    w: Wired, report: dict[str, Any], built: list[tuple[str, str]], *, added: Sequence[str] = (),
    removed: Sequence[str] = (),
) -> None:
    """Assert that `report` is of one run of `M` that ended `done` under one run id and one lease, its run rows
    `started` then `done`; that the run completed and launched the subtasks `built` names, in its order, each launched
    for `implement` once and on the base `built` gives it; that `a1` is `done` on the board; that the run recorded
    exactly one `board_replan` notice, whose `added` and `removed` are the ids of the titles `added` and `removed`; and
    that the integration merged only the story `A` and holds the branch of the last subtask of `built`."""
    titles = [title for title, _ in built]
    notices = [payload for payload in written(w, "warning") if payload.get("code") == "board_replan"]
    assert (report["done"], report["run_id"], len(tokens(w)), run_rows(w)) == (True, run_id(w), 1, ["started", "done"])
    assert (report["completed"], launched(w), driven(w)) == ([w.ids[title] for title in titles], titles, built)
    assert [phases(w).count((title, "implement")) for title in titles] == [1] * len(titles)
    assert w.statuses()["a1"] == "done"
    assert [(notice["added"], notice["removed"]) for notice in notices] == [
        ([w.ids[title] for title in added], [w.ids[title] for title in removed]),
    ]
    assert report["integrated"]["merged"] == [w.ids["A"]]
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, titles[-1]), INTEGRATED_BRANCH) == ""


def test_behaviour_1_a_card_added_while_the_milestone_runs_is_built_by_the_same_run():
    w = a_board(a_story("A", "a1", "a2"))
    playing(w, calls={("a1", "implement"): lambda: joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))})

    report = run_milestone(w)

    one_run_with_one_replan(w, report, [("a1", "main"), ("a2", branch(w, "a1")), ("a3", branch(w, "a2"))], added=["a3"])


def test_behaviour_1_a_card_canceled_before_it_starts_is_never_built():
    w = a_board(a_story("A", "a1", "a2", "a3"))

    def canceled_and_rechained() -> None:
        marked(w, "a2", "canceled")
        rechained(w, "a3", "a1")

    playing(w, calls={("a1", "implement"): canceled_and_rechained})

    report = run_milestone(w)

    one_run_with_one_replan(w, report, [("a1", "main"), ("a3", branch(w, "a1"))], removed=["a2"])
    assert ([title for title, _ in phases(w) if title == "a2"], w.statuses()["a2"]) == ([], "canceled")
    assert git(REPO, "branch", "--list", branch(w, "a2")) == ""


def test_behaviour_1_cards_reordered_before_they_start_are_built_in_the_new_order():
    w = a_board(a_story("A", "a1", "a2", "a3"))

    def reordered() -> None:
        rechained(w, "a3", "a1")
        rechained(w, "a2", "a3")

    playing(w, calls={("a1", "implement"): reordered})

    report = run_milestone(w)

    one_run_with_one_replan(w, report, [("a1", "main"), ("a3", branch(w, "a1")), ("a2", branch(w, "a3"))])
```

Notes for the engineer:
- In the added-card test, `branch(w, "a3")` is evaluated after `run_milestone` returns, when `joined` has already put `a3` into `w.ids`; do not hoist the `built` list above the run.
- In the cancel test, the order of the two commands matters: `a2` is canceled first, then `a3` is blocked by `a1` only. In the reorder test, `a3` is rechained first so no step makes a cycle (`a1 <- a3 <- a2` at the end).
- `"a2" not in launched(w)` is already pinned by the helper's `launched(w) == ["a1", "a3"]`; the extra `phases` check pins that no phase at all (not only `implement`) was launched for `a2`.

- [ ] **Step 3: Run the three new tests**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k behaviour_1`
Expected: `3 passed` (the rest deselected). The code exists, so no red run is expected.

- [ ] **Step 4: Run the whole test file once, to see the existing tests are untouched**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py`
Expected: all pass. (This is one file, not a folder; the verify step runs the full gate.)

- [ ] **Step 5: Run the linters**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no violation and no `strict:` finding. If `no-duplicates` reports two of the new tests, move the duplicated statements into `one_run_with_one_replan`; never switch the guard off.

- [ ] **Step 6: Check the size**

Run: `git diff -M --numstat`
Expected: about 75 added lines and 2 changed lines in `tests/modules/runs/application/services/test_milestone_run_service.py`, far under 400.

- [ ] **Step 7: Stop conditions (only if a step above failed)**

- One of the three tests fails: stop. Report the test name, the failing assertion as pytest prints it, and, if the run waited, the `board_change_refused` text the unscripted pause raised. Do not edit `unlit/`, and do not edit or loosen the assertion.
- An existing test of the file fails in Step 4: stop and report it.
- The diff exceeds 400 lines: stop and say it would split one test per card.
- A test seems to need a new fake, stored field, event kind, run status, command, option or exit code: stop and say so.

- [ ] **Step 8: Commit**

```bash
git add tests/modules/runs/application/services/test_milestone_run_service.py
git commit -m "test(runs): behaviour 1, a card added, canceled or reordered before it starts is planned again by the same run"
```

The commit message ends with the attribution and the `Plan-Hash` trailer the run supplies for card branches.

---

## Self-review

- Spec coverage: §1 three tests by name, Task 1 Step 2. §3 board shape, effect on `("a1", "implement")`, `run_milestone(w)` with the wired replan, Step 2. §4 C1 to C7: helper (C1 `report["done"]`; C2 `a1` implement count via the `phases` check and `statuses()["a1"] == "done"`; C3 per-title implement count; C4 run id, one token, rows; C5 one notice with `added`/`removed`; C6 `driven(w) == built`; C7 merged `[A]` and the tip ancestor of the integration). §4.1 `completed`, `launched`, `driven`, `added == [a3]`, tip `a3`: the helper with `built` and `added=["a3"]`. §4.2 `a2` never driven (`launched`, no phase), `completed`, `driven`, `removed == [a2]`, `a2` `canceled`, tip `a3`, no branch of `a2`: helper plus the two extra asserts. §4.3 order, stack, empty lists, tip `a2`: helper. §6 imports, one helper in the test file, steps' commands. §7 Step 7. §8 nothing out of scope is touched.
- Placeholder scan: none.
- Type consistency: `one_run_with_one_replan(w, report, built, *, added, removed)` is called with the same keywords in all three tests; `marked(w, title, status)` and `rechained(w, title, *blockers)` match `wired.py:465` and `wired.py:489`.
- Review Focus: each of the five lines is pinned by an assertion in Step 2.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text e4c3d978 -->
