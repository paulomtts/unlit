# 4.10 tests: cards added, canceled and reordered under the engine

Card `c194640f`, the first part of plan card 4.10 (the second part, 4.10b, holds a card added at the last moment, two
lanes, and the runs that plan once). Goal: **tests pin what a milestone run that plans again does with each ordinary
edit of cards that have not started.**

Sources, and which one wins:

- the card text (wins wherever it differs from the documents below);
- plan card 4.10: `git show docs/live-board-3-spec:docs/superpowers/plans/2026-12-28-live-board-3.md | sed -n
  '/^### Card 4.10:/,/^##/p'`;
- the plan's rules for every card, same file, section `## Rules for every card` (from line 45);
- design `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on the branch `docs/live-board-3-spec`:
  section 9, the rows at lines 795 (add a subtask chained after the last one), 798 (add a story with subtasks), 800
  (cancel a card that has not started, last of its chain) and 802 (reorder cards that have not started); section 6.2,
  the lane's `watch.pick` before each subtask (lines 548-551) and the engine's loop (lines 593-606);
- `CLAUDE.md` and `AGENTS.md` of this repository.

Where the plan and the card differ, this spec follows the card: of the plan's seven tests only the first three are
here (section 4).

## 1. What changes

One file: `tests/modules/runs/application/services/test_milestone_engine_service.py`. Three tests are appended at
its end, after `test_a_round_that_escalates_or_is_stopped_is_not_planned_again`. The import list of
`tests.modules.runs.application.wired` gains `rechained`; nothing else is imported that the file does not import
today. No file of `unlit/` changes; nothing is added to `tests/fakes/`, `milestone_program.py` or `wired.py`.

Size: about 60 to 120 changed lines (card: about 190; stop above 400, report the count between 300 and 400).

## 2. Behavior the tests pin

Every test runs a fresh milestone run of `M` through the file's `drive(w, of_m(w), ..., replans=w.replans())`, so the
engine is `w.engine(..., replans)` with the real `ReplanService`, `PlanWatchService` and lanes as `bootstrap/` wires
them (design 6.2, lines 563-566 and 593). The board is built with `a_board(a_story(...))` of
`tests/modules/runs/application/services/milestone_program.py`. The board is changed from inside an agent's phase
with `playing(w, calls={("a1", "implement"): effect})`: the effect runs on the lane's own thread before the agent
answers, so the change lands while `a1` is in hand and before the lane picks its next subtask. Only one lane runs
in each test, so only one card at a time changes the board, as `joined`, `marked` and `rechained` require. None of
the three runs waits for the board (each replan reads a sound board), so `w.replans()` is given no pause; a run that
waited would fail the test, which is the intended guard.

### 2.1 A card canceled before it starts is never driven (design line 800)

Board: story `A` with `a1`, `a2`, `a3`, chained. While `a1` is implemented, `a3` is set `canceled` with
`marked(w, "a3", "canceled")`.

The run must:

- launch no agent for `a3`: `"a3" not in launched(w)`, and `launched(w) == ["a1", "a2"]`;
- record no `started` row for `a3`: no pair `(w.ids["a3"], "started")` in `recorded_rows(w)` (a `pending` row of
  the first plan may be there; it is not asserted either way);
- not list `a3` as completed: `report["completed"] == [w.ids["a1"], w.ids["a2"]]`;
- not integrate it: `merged_into_the_integration(w) == [branch(w, "a2")]` (the story's tip is its last live
  subtask; a canceled card is out of the census) and `report["integrated"]["merged"] == [w.ids["A"]]`;
- end `done`: `run_rows(w) == ["started", "done"]`.

### 2.2 A card inserted before a card not started runs in the new order (design lines 795 and 802)

Board: story `A` with `a1`, `a2`. While `a1` is implemented, the effect first adds `a2b` with
`joined(w, CardSeed("a2b", parent="A", blocked_by=["a1"]))`, then rechains `a2` behind it with
`rechained(w, "a2", "a2b")`. Both calls are made in that order inside the one effect, on the lane's thread; the
board is read by the lane only after the effect returns, so the half-made shape between the two calls is never seen.

The run must:

- launch in the new order, each card once: `launched(w) == ["a1", "a2b", "a2"]`, and
  `phases(w).count(("a2", "implement")) == 1` and `phases(w).count(("a2b", "implement")) == 1`;
- record each subtask on the base the new order gives, read from the stored run
  (`stored(w).stories` → each `SubtaskRun`'s `card_id` and `base_branch`): `a1` on `"main"`, `a2b` on
  `branch(w, "a1")`, `a2` on `branch(w, "a2b")`;
- complete all three, in that order: `report["completed"] == [w.ids["a1"], w.ids["a2b"], w.ids["a2"]]`;
- integrate the story's tip, now `a2`: `merged_into_the_integration(w) == [branch(w, "a2")]`;
- end `done`: `run_rows(w) == ["started", "done"]`.

### 2.3 A story added meanwhile is run and integrated (design line 798)

Board: story `A` with `a1`, `a2`. While `a1` is implemented, the effect adds story `B` with its subtask `b1` through
`joined(w, *a_story("B", "b1"))` (no blocker: `B` roots on `main`).

The run must:

- launch `b1` once: `"b1" in launched(w)` and `phases(w).count(("b1", "implement")) == 1`;
- complete it: `w.ids["b1"] in report["completed"]`, with `a1` and `a2` also there;
- merge both stories: `report["integrated"]["merged"] == [w.ids["A"], w.ids["B"]]` and
  `merged_into_the_integration(w) == [branch(w, "a2"), branch(w, "b1")]` (`B`'s tip is `b1`);
- end `done`: `run_rows(w) == ["started", "done"]`.

## 3. Tests

All three are **integration** tier (`docs/project/testing.md` section 3.2): they drive one use case, a milestone
run, through the real engine and the services behind it, wired as `bootstrap/` wires them, with fakes only at the
edges (the scripted agent, the command runner, the clock); `git` is real in the sandbox repository. They live in the
existing `test_milestone_engine_service.py` because that file owns the engine's behavior and already holds the
helpers they need (`drive`, `of_m`, `recorded_rows`).

| Test | Proves |
|---|---|
| `test_a_card_canceled_before_it_starts_is_never_driven` | 2.1 |
| `test_a_card_inserted_before_a_card_not_started_runs_in_the_new_order` | 2.2 |
| `test_a_story_added_meanwhile_is_run_and_integrated` | 2.3 |

Conventions of the file hold: no docstrings on tests, no `#` comments, no sleeps, no wall-clock assertions, one
board change at a time, `w.ids` keys as titles. Run them with
`uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k "canceled_before or
inserted_before or story_added"`, then the whole file, `uv run ruff check` and `uv run xarch check --strict`.

## 4. Out of scope

- The plan's other 4.10 tests: `test_a_card_added_after_the_last_lane_ended_is_run_before_integrate`,
  `test_with_two_lanes_every_card_is_driven_once_and_the_report_carries_all_of_them`, `test_a_story_run_never_plans_again`,
  `test_an_engine_with_no_replans_plans_once`: card 4.10b.
- Any change to `unlit/`. If a test of this card fails, that is a defect of an earlier card (4.1 to 4.9b): **stop**,
  report the test and what it shows, and do not edit `unlit/` or loosen the assertion.
- Cards canceled or edited while being built, stories canceled, refused shapes, waits for an unsound board, pauses and
  cancels during a wait: other cards of story 4 and the design's other section 9 rows.
- New helpers in `milestone_program.py`, `wired.py` or `tests/fakes/`; any stored shape, event kind, status, command,
  option or exit code; `pyproject.toml` and `uv.lock`.

## 5. Risks for the planner

- `rechained` changes the working directory; it must run inside the effect, after `joined` returns, never in parallel
  with another board change.
- `a2b` must be a lowercase title so `launched(w)` counts it as a subtask.
- The order of `report["integrated"]["merged"]` for 2.3 is the engine's level-then-board order; `A` was on the board
  first. If the run lists them otherwise, that is a finding to report, not an assertion to change.
- `report["completed"]` for 2.3 is asserted by membership and for 2.1 and 2.2 by equality, because the place of `b1`
  among `a2` is a matter of lane order this card does not pin.

---

# 4.10 tests: cards added, canceled and reordered under the engine — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Three integration tests pin what a milestone run that plans again does when a card that has not started is
canceled, when a card is inserted before one that has not started, and when a story is added while the run is going.

**Architecture:** Tests only. Three tests are appended at the end of
`tests/modules/runs/application/services/test_milestone_engine_service.py`, after
`test_a_round_that_escalates_or_is_stopped_is_not_planned_again` (the file's last test, ending at line 1649). Each one
builds a board with `a_board(a_story(...))`, changes the board from inside the agent's `implement` phase of `a1` with
`playing(w, calls={("a1", "implement"): effect})`, and drives a fresh run of `M` with
`drive(w, of_m(w), replans=w.replans())`. No file of `unlit/` changes.

**Tech Stack:** Python 3, pytest, the repository's own fakes (`tests/fakes/`), real `git` in the sandbox repository.

**Spec:** `docs/superpowers/specs/4-10-tests-cards-added-c194640f.md` (copied above this plan).

## Global Constraints

- One file changes: `tests/modules/runs/application/services/test_milestone_engine_service.py`. No file of `unlit/`,
  `tests/fakes/`, `milestone_program.py`, `wired.py`, `pyproject.toml` or `uv.lock` changes.
- The import list of `tests.modules.runs.application.wired` gains `rechained`; nothing else is imported that the file
  does not import today.
- Size: about 60 to 120 changed lines; stop above 400, report the count between 300 and 400.
- No docstrings on tests, no `#` comments, no sleeps, no wall-clock assertions, one board change at a time, `w.ids`
  keys as titles.
- `w.replans()` is given no pause: a run that waits for the board fails the test, which is the intended guard.
- If a test fails, that is a defect of an earlier card (4.1 to 4.9b): **stop**, report the test and what it shows,
  and do not edit `unlit/` or loosen the assertion.
- Never run the whole suite or whole folders by hand; run the named tests and the one file. The verify step runs the
  gates (`uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`).

## Review Focus

1. A canceled card that never runs still gets a comment or has its board status overwritten by the run (for example
   set back to `todo` or `done`) — a person expects `a3` to stay `canceled` with no comment from the run. Pinned in
   Task 1: `w.statuses()["a3"] == "canceled"` and `w.posts()["a3"] == []`.
2. After a rechain the stored run keeps a stale or duplicate subtask row for `a2` (its old base `branch(w, "a1")`
   next to the new one) — a person expects one row per subtask, in the new order. Pinned in Task 2 by comparing the
   full sorted list of `(card_id, base_branch)` pairs of `stored(w)` by equality, not a dict.
3. The moved card `a2` is launched twice (once in the first round on its old base, once after the replan) — pinned in
   Task 2 by `phases(w).count(("a2", "implement")) == 1` and `launched(w)` equality.
4. A story added during the run roots on a branch of the running story instead of the run's base — a person expects
   `b1`, with no blocker, to be built on `"main"`. Pinned in Task 3 by `b1`'s stored `base_branch == "main"`.
5. The added story is driven but left on the board `todo` while `A` is closed — a person expects both subtasks of
   the run to end `done` on the board. Pinned in Task 3: `w.statuses()["b1"] == "done"`.

---

### Task 1: A card canceled before it starts is never driven

**Files:**
- Modify: `tests/modules/runs/application/services/test_milestone_engine_service.py` (append at the end, after line
  1649)

**Interfaces:**
- Consumes (all already imported by the file): `a_board`, `a_story`, `playing`, `launched`, `branch`,
  `merged_into_the_integration`, `run_rows` from `tests.modules.runs.application.services.milestone_program`;
  `marked(w: Wired, title: str, status: str) -> None` from `tests.modules.runs.application.wired`; the file's own
  `drive(w, pre, supervisors=None, integrations=None, workflow_digests=None, replans=None, **given) -> dict`,
  `of_m(w, **overrides) -> MilestonePreflight` and `recorded_rows(w) -> list[tuple[str | None, str]]`;
  `w.replans(pause=None) -> ReplanService`, `w.statuses() -> dict[str, str]`, `w.posts() -> dict[str, list[str]]`.
- Produces: nothing other tasks use.

- [ ] **Step 1: Append the test**

Append at the very end of the file (keep two blank lines before the `def`):

```python


def test_a_card_canceled_before_it_starts_is_never_driven():
    w = a_board(a_story("A", "a1", "a2", "a3"))
    playing(w, calls={("a1", "implement"): lambda: marked(w, "a3", "canceled")})

    report = drive(w, of_m(w), replans=w.replans())

    assert (launched(w), (w.ids["a3"], "started") in recorded_rows(w)) == (["a1", "a2"], False)
    assert report["completed"] == [w.ids["a1"], w.ids["a2"]]
    assert (merged_into_the_integration(w), report["integrated"]["merged"]) == ([branch(w, "a2")], [w.ids["A"]])
    assert (w.statuses()["a3"], w.posts()["a3"]) == ("canceled", [])
    assert run_rows(w) == ["started", "done"]
```

- [ ] **Step 2: Run the test**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k canceled_before -p no:randomly`
Expected: `1 passed`. This card pins behavior that cards 4.1 to 4.9b built, so the test passes on first run; there
is no RED phase in the usual sense. To prove the test can fail, do Step 3.

- [ ] **Step 3: Prove the test bites, then restore it**

Temporarily change the first assertion's expected list from `["a1", "a2"]` to `["a1", "a2", "a3"]` and run the same
command. Expected: FAIL with an `AssertionError` showing `(['a1', 'a2'], False) == (['a1', 'a2', 'a3'], False)`.
Then change it back to `["a1", "a2"]` and run once more. Expected: `1 passed`.

If Step 2 fails instead (for example `a3` is launched, or the run row ends `escalated`, or the run hangs until
`timeout`): **stop**. Do not edit `unlit/` and do not change an assertion. Report the test name and the failure
output; it is a defect of an earlier card.

- [ ] **Step 4: Lint**

Run: `uv run ruff check tests/modules/runs/application/services/test_milestone_engine_service.py`
Expected: `All checks passed!`

- [ ] **Step 5: Commit**

```bash
git add tests/modules/runs/application/services/test_milestone_engine_service.py
git commit -m "test(runs): a card canceled before it starts is never driven"
```

(Card branches need the `Plan-Hash` trailer on hand commits; when the run's workflow makes the commit, follow it.)

---

### Task 2: A card inserted before a card not started runs in the new order

**Files:**
- Modify: `tests/modules/runs/application/services/test_milestone_engine_service.py` — the import block from
  `tests.modules.runs.application.wired` (lines 68-81) and the end of the file.

**Interfaces:**
- Consumes: `joined(w: Wired, *seeds: CardSeed, prefix: str = PREFIX) -> None` and `stored(w, run=None) -> Run` from
  `milestone_program` (already imported); `CardSeed` (already imported) and
  `rechained(w: Wired, title: str, *blockers: str) -> None` from `tests.modules.runs.application.wired` (new import);
  `Run.stories: list[StoryRun]`, `StoryRun.subtasks: list[SubtaskRun]`, `SubtaskRun.card_id: str`,
  `SubtaskRun.base_branch: str`; plus everything Task 1 consumes.
- Produces: the `rechained` import, used by nothing else in this card.

- [ ] **Step 1: Add `rechained` to the import**

In the block

```python
from tests.modules.runs.application.wired import (
    TASK_PHASES,
    CardSeed,
    Wired,
    WorkflowDigests,
    a_lease_row,
    deleted,
    events,
    git,
    marked,
    saved,
    unscripted,
)
```

insert `rechained,` between `marked,` and `saved,` so it reads:

```python
from tests.modules.runs.application.wired import (
    TASK_PHASES,
    CardSeed,
    Wired,
    WorkflowDigests,
    a_lease_row,
    deleted,
    events,
    git,
    marked,
    rechained,
    saved,
    unscripted,
)
```

- [ ] **Step 2: Append the test**

Append at the end of the file, after the Task 1 test:

```python


def test_a_card_inserted_before_a_card_not_started_runs_in_the_new_order():
    w = a_board(a_story("A", "a1", "a2"))

    def insert() -> None:
        joined(w, CardSeed("a2b", parent="A", blocked_by=["a1"]))
        rechained(w, "a2", "a2b")

    playing(w, calls={("a1", "implement"): insert})

    report = drive(w, of_m(w), replans=w.replans())

    assert launched(w) == ["a1", "a2b", "a2"]
    assert (phases(w).count(("a2", "implement")), phases(w).count(("a2b", "implement"))) == (1, 1)
    bases = [(row.card_id, row.base_branch) for story in stored(w).stories for row in story.subtasks]
    assert sorted(bases) == sorted([
        (w.ids["a1"], "main"), (w.ids["a2b"], branch(w, "a1")), (w.ids["a2"], branch(w, "a2b")),
    ])
    assert report["completed"] == [w.ids["a1"], w.ids["a2b"], w.ids["a2"]]
    assert (merged_into_the_integration(w), run_rows(w)) == ([branch(w, "a2")], ["started", "done"])
```

Notes for the engineer:
- `joined` must return before `rechained` runs: both change the working directory, so they are called one after the
  other inside the one effect, never in parallel.
- The title `a2b` is lowercase on purpose: `launched(w)` and `phases(w)` count only lowercase titles as subtasks.
- `w.ids["a2b"]` exists only after `joined` ran, so every `w.ids["a2b"]` and `branch(w, "a2b")` is evaluated after
  `drive` returns (as written above).
- The stored-rows assertion compares the sorted list of `(card_id, base_branch)` pairs by equality, not a dict and
  not the stored order (Review Focus 2): it fails on a duplicate or stale row for `a2`. The store keeps the rows in
  the order they were first recorded (`a1`, `a2`, `a2b`; verified by running the test), so the launch order is
  pinned by `launched(w)` and `report["completed"]`, not by the stored row order.

- [ ] **Step 3: Run the test**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k inserted_before -p no:randomly`
Expected: `1 passed`. If it fails or hangs: **stop**, do not edit `unlit/` or the assertions, report the output.

- [ ] **Step 4: Prove the test bites, then restore it**

Temporarily change the first assertion to `assert launched(w) == ["a1", "a2", "a2b"]` and run the same command.
Expected: FAIL with `AssertionError` showing `['a1', 'a2b', 'a2'] == ['a1', 'a2', 'a2b']`. Change it back to
`["a1", "a2b", "a2"]` and run again. Expected: `1 passed`.

- [ ] **Step 5: Lint**

Run: `uv run ruff check tests/modules/runs/application/services/test_milestone_engine_service.py`
Expected: `All checks passed!` (ruff's import sorting accepts `rechained` between `marked` and `saved`).

- [ ] **Step 6: Commit**

```bash
git add tests/modules/runs/application/services/test_milestone_engine_service.py
git commit -m "test(runs): a card inserted before a card not started runs in the new order"
```

---

### Task 3: A story added meanwhile is run and integrated

**Files:**
- Modify: `tests/modules/runs/application/services/test_milestone_engine_service.py` (append at the end)

**Interfaces:**
- Consumes: `a_story(title, *subtasks, blocked_by=(), done=()) -> list[CardSeed]` and `joined` from
  `milestone_program` (already imported); `stored`, `launched`, `phases`, `branch`, `merged_into_the_integration`,
  `run_rows`; the file's `drive` and `of_m`; `w.replans()`, `w.statuses()`.
- Produces: nothing.

- [ ] **Step 1: Append the test**

Append at the end of the file, after the Task 2 test:

```python


def test_a_story_added_meanwhile_is_run_and_integrated():
    w = a_board(a_story("A", "a1", "a2"))
    playing(w, calls={("a1", "implement"): lambda: joined(w, *a_story("B", "b1"))})

    report = drive(w, of_m(w), replans=w.replans())

    bases = [(row.card_id, row.base_branch) for story in stored(w).stories for row in story.subtasks]
    assert ("b1" in launched(w), phases(w).count(("b1", "implement"))) == (True, 1)
    assert {w.ids["a1"], w.ids["a2"], w.ids["b1"]} <= set(report["completed"])
    assert (w.ids["b1"], "main") in bases
    assert report["integrated"]["merged"] == [w.ids["A"], w.ids["B"]]
    assert merged_into_the_integration(w) == [branch(w, "a2"), branch(w, "b1")]
    assert (w.statuses()["b1"], run_rows(w)) == ("done", ["started", "done"])
```

Notes for the engineer:
- `a_story("B", "b1")` gives `CardSeed("B", parent="M")` and `CardSeed("b1", parent="B")`: `B` has no blocker, so
  it roots on `main`.
- `report["completed"]` is checked by membership, not order: where `b1` falls among `a2` is lane order this card does
  not pin.
- The order of `report["integrated"]["merged"]` is the engine's level-then-board order; `A` was on the board first.
  If the run lists `B` first, that is a finding to report, **not** an assertion to change.

- [ ] **Step 2: Run the test**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k story_added -p no:randomly`
Expected: `1 passed`. If it fails or hangs: **stop**, do not edit `unlit/` or the assertions, report the output.

- [ ] **Step 3: Prove the test bites, then restore it**

Temporarily change the merged assertion to `[w.ids["B"], w.ids["A"]]` and run the same command. Expected: FAIL with
`AssertionError` comparing the two id lists. Change it back to `[w.ids["A"], w.ids["B"]]` and run again. Expected:
`1 passed`.

- [ ] **Step 4: Run all three, then the whole file**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k "canceled_before or inserted_before or story_added"`
Expected: `3 passed`.

Run: `timeout 600 uv run pytest -q -n 4 tests/modules/runs/application/services/test_milestone_engine_service.py`
Expected: every test passes, none skipped that passed before.

- [ ] **Step 5: Lint and architecture**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: exits 0 with no findings (the `no-comments` guard sees no `#` comments in the new code).

- [ ] **Step 6: Check the size**

Run: `git diff --stat $(git merge-base HEAD dev 2>/dev/null || git rev-parse HEAD~3) -- tests/`
Expected: one file, about 60 to 120 lines added. Above 300: report the count; above 400: stop and report.

- [ ] **Step 7: Commit**

```bash
git add tests/modules/runs/application/services/test_milestone_engine_service.py
git commit -m "test(runs): a story added meanwhile is run and integrated"
```

---

## Self-review against the spec

- 2.1 (no launch of `a3`, no `started` row, `completed`, merge of `a2` only, `merged == [A]`, `done`): Task 1, every
  bullet asserted.
- 2.2 (launch order, each once, stored bases from `stored(w).stories`, `completed` order, tip `a2` merged, `done`):
  Task 2, every bullet asserted; `joined` then `rechained` in one effect.
- 2.3 (`b1` launched once, completed with `a1` and `a2` by membership, `merged == [A, B]`, merges `a2` then `b1`,
  `done`): Task 3, every bullet asserted.
- Section 1: only the named file; only `rechained` added to imports — Task 2 Step 1.
- Section 3: test names match the table exactly; the run commands of section 3 appear in Task 3 Step 4 and Step 5.
- Section 4: no `unlit/` edit, stop-and-report on failure stated in Global Constraints and each run step.
- Section 5 risks: `rechained` after `joined` (Task 2 notes), lowercase `a2b` (Task 2 notes), merged order is a
  finding (Task 3 notes), membership vs equality for `completed` (Task 3 notes).
- Placeholders: none. Names used (`marked`, `joined`, `rechained`, `stored`, `launched`, `phases`, `branch`,
  `merged_into_the_integration`, `run_rows`, `recorded_rows`, `w.statuses`, `w.posts`) all exist with the
  signatures given in the Interfaces blocks.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text d66f84f4 -->
