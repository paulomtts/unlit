# 6.7 tests: resumed runs plan again — design spec

Card `e01ba488` (plan card 6.7 of `docs/superpowers/plans/2026-12-28-live-board-3.md` on the local branch
`docs/live-board-3-spec`). Kind: behavior, tests only. Plan-Key `live-board-3/resumed-replans`. Estimate about 160
counted lines; the shapes below need about 90. After card 6.6 (`22c7eea5`, merged at `7b224911`: its three tests and
their two helpers are the last lines of the test file).

## 1. Goal

A resumed run follows its board as a fresh one does, and does not plan again without a cause. Over a whole milestone
run, wired as `bootstrap/` wires it, three tests prove that:

1. two built cards a person swaps on the board make the next replan refuse the board; the run waits, ends
   `escalated`, and loses nothing: once the cards are put back, the resume ends `done` with both in the integration and
   no card built twice;
2. a run recorded as an older build left it (no `milestone_id`, `escalated`, no story rows), resumed, plans again when
   a card is added while it runs, builds the card, and its report still says `resumed`;
3. a resume that repairs a missed `done` mark does not count its own repair as a change of the board: no
   `board_replan` notice, no refusal.

The tests are appended at the end of `tests/modules/runs/application/services/test_milestone_run_service.py`, after
`test_a_resume_after_a_refused_board_that_nobody_fixed_refuses_with_the_same_text`, in this order:

1. `test_swapped_built_cards_end_the_run_escalated_and_lose_nothing`
2. `test_a_resumed_run_plans_again_and_still_reports_resumed`
3. `test_a_resume_that_repaired_a_mark_does_not_plan_again_for_it`

No helper is added; every name they use is already in the file or its imports (section 6). No file of `unlit/`
changes. No other file changes.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| `R-BUILT`: a plan that would lose built or begun work is refused, by a replan and by `unlit resume` alike, with one text. | design §2 l.219 |
| `R-SAME`: no event kind, run status, command, exit code or stored field changes. | design §2 l.228 |
| One plan function for a replan and for `unlit resume`; `resumed` stays the first preflight's, so a resumed run reports `resumed` whatever its later replans. | design D3 l.347-358 (l.357-358) |
| A refused read waits `BLOCKER_POLL_SECONDS` (60 s); `BOARD_WAIT_POLLS = 30` reads with the same refusal end the run `escalated`, which can be resumed; the refusal text is `<error type name>: <message>`. | design D4 l.360 ff., §2 `R-WAIT` |
| Repairs of board marks: `_board_caught_up(new)` in every round, as the recorded stage does; the watch ignores those marks. `resumed` in the report: the first preflight's. | design §6.3 table l.636, l.639 |
| A run started by an older build and resumed by the new build gets the replan at once: the first plan is the resume's, every later one is the same call. | design §6.3 l.724-728 |
| No write of the run is drift; a second round needs a second change by a person. | design §6.3 l.730-733 |
| The built-work text, rule 5: `card <id> was built on <base_branch> and the board now puts it after card <id before>; put the cards before it back as they were`. | `unlit/modules/runs/application/logic/built_work.py`, `built_work_problems` docstring |
| The mark-repair text: `re-applied the mark 'done' on <id>: the board said '<status>'`. | already pinned by `test_a_card_whose_done_mark_was_missed_is_built_once` |
| Card rules: tests only; no `#` comments; docstrings state the contract only; real code wired as `bootstrap/` wires it, only edges faked, `git` real in the sandbox repository; nothing added to `tests/fakes/`; no sleep, no wall clock; one card at a time changes the board; never loosen or edit an existing assertion; stop above 400 changed lines; a failing test is a defect of an earlier card: stop and report it, do not edit `unlit/`. | card description, "Rules", "Safety", "Stop" |

Where the card differs from the plan or the design, the card is right.

## 3. How every test steers the run

- Boards are built with `a_board(...)` / `a_story(...)` of `milestone_program.py`, or the file's `a_then_b()` (`A`:
  `a1` then `a2`; `B`: `b1`, blocked by `A`).
- A change of the board in the middle of a run is made from inside an agent's phase, `playing(w, calls={(title,
  phase): effect})`, on that lane's own thread before the agent answers. Effects use only `joined`
  (milestone program) and `rechained` (`tests/modules/runs/application/wired.py`). Between two lives the test changes
  the board itself with `rechained` and `on_the_board`.
- `rechained` order matters: the board refuses a block that makes a cycle. To swap `a1` and `a2` (`a2` blocked by
  `a1`), first `rechained(w, "a2")`, then `rechained(w, "a1", "a2")`. To put them back, first `rechained(w, "a1")`, then
  `rechained(w, "a2", "a1")`.
- Test 1's first life runs with `w.replans(pause)`, a pause that only appends the seconds to `waited`; its resume, and
  tests 2 and 3, run with the wired replan (the default), whose pause fails the test if the run ever waits.
- A pause is `paused_during(w, title, phase)` (the file's helper over `Steering`); it calls `playing` itself.
- `playing` is called once per test. The same agent serves the first life and the resume, so `launched(w)` and
  `phases(w)` cover both lives. "Launched once each" for titles `t` means `[phases(w).count((title, phase)) for title
  in t for phase in TASK_PHASES] == [1] * (len(t) * len(TASK_PHASES))`.
- Test 2 seeds the run in the store as `wired(recorded=[RunSeed(run)])` would (`a_board` does not forward
  `recorded`): `records = w.app.ports.runs.records`, `with records.hold(run.id, ()): records.record_run(run)`. This is
  the pattern of `test_resuming_a_run_recorded_before_milestone_id_stamps_it`; `wired._recorded` is private and is not
  imported. The seeded run has no story rows, so no `record_story` is needed.
- All three shapes were tried against the code at `7b224911` in lines appended to the test file and removed again;
  each passed with the rows, statuses, launches, phases, notices and texts below. The first run of each test in the
  plan is therefore expected to pass.

## 4. Observable behavior the tests pin

"Notices of code X" means `noticed(w, "X")` (the existing helper).

### 4.1 Test 1: swapped built cards (`R-BUILT`, D4)

- Board: `w = a_then_b()`; `waited: list[float] = []`; `async def pause(seconds: float) -> None:
  waited.append(seconds)`.
- Effect `swapped_and_added` on `("b1", "implement")`: `rechained(w, "a2")`, `rechained(w, "a1", "a2")` (now `a2`
  stands first and `a1` after it, both built), then `joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))` (the
  change that makes the run plan again).
- First life: `first = run_milestone(w, replans=w.replans(pause))`. Then:
  - `refusal = f"CardShapeError: built work: card {w.ids['a1']} was built on main and the board now puts it after card
    {w.ids['a2']}; put the cards before it back as they were"`;
  - `(first["escalated"], first["phase"], first["detail"]) == (True, "replan", refusal)`;
  - `run_rows(w) == ["started", "escalated"]`; `waited == [60.0] * (BOARD_WAIT_POLLS - 1)`;
  - notices of code `board_change_refused`, as `text`: `[refusal]`; notices of code `board_replan`: `[]`;
  - `launched(w) == ["a1", "a2", "b1"]`.
- Put back: `rechained(w, "a1")`, `rechained(w, "a2", "a1")`.
- Resume: `report = resume_milestone(w)` (wired replan). Then:
  - `(report["done"], report["resumed"], run_rows(w)) == (True, True, ["started", "escalated", "started", "done"])`;
  - `report["completed"] == [w.ids["b2"]]`;
  - `launched(w) == ["a1", "a2", "b1", "b2"]`; launched once each for `("a1", "a2", "b1", "b2")`;
  - `driven(w) == [("a1", "main"), ("a2", branch(w, "a1")), ("b1", branch(w, "a2")), ("b2", branch(w, "b1"))]`;
  - both swapped cards in the integration: `[git(REPO, "merge-base", "--is-ancestor", branch(w, title),
    INTEGRATED_BRANCH) for title in ("a1", "a2")] == ["", ""]`;
  - `report["integrated"]["merged"] == [w.ids["A"], w.ids["B"]]`; `lease_rows(w) == []`;
  - `waited` unchanged (the resume did not wait).

### 4.2 Test 2: a run an older build left, resumed, plans again (D3 l.357-358, §6.3 l.724-728)

- Board: `w = a_board(a_story("A", "a1", "a2"))`.
- Seed: `seed = Run(id=run_id(w), workflow="milestone", repo_dir=REPO, base_branch="main", branch_prefix=PREFIX,
  status="escalated")` (no `milestone_id`, no story rows: what an older build left of a run that escalated before any
  lane started), recorded as section 3 says. `Run` is already imported from `unlit.modules.runs.domain.models`.
- Effect on `("a1", "implement")`: `joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))`.
- Resume: `report = resume_milestone(w)` (wired replan). Then:
  - `(report["done"], report["resumed"], report["run_id"]) == (True, True, run_id(w))`;
  - `run_rows(w) == ["escalated", "started", "done"]` (the seed's row, then the resume's);
  - notices of code `board_replan`, as `(added, removed)`: `[([w.ids["a3"]], [])]`; notices of code
    `board_change_refused`: `[]`;
  - `report["completed"] == [w.ids[title] for title in ("a1", "a2", "a3")]`;
  - `launched(w) == ["a1", "a2", "a3"]`; launched once each for `("a1", "a2", "a3")`;
  - `driven(w) == [("a1", "main"), ("a2", branch(w, "a1")), ("a3", branch(w, "a2"))]`;
  - `(stored(w).status, stored(w).milestone_id, lease_rows(w)) == ("done", w.ids["M"], [])`;
  - `a3` in the integration; `report["integrated"]["merged"] == [w.ids["A"]]`.

### 4.3 Test 3: a resume's own mark repair is no change of the board (§6.3 l.636, l.730-733)

- Board: `w = a_board(a_story("A", "a1", "a2"))`; `on_the_board(refusing(w, "a1"))`: every `done` mark of `a1` is
  refused.
- First life: `paused_during(w, "a2", "implement")`. Then:
  - `run_rows(w) == ["started", "stopped"]`; `w.statuses()["a1"] == "in_progress"` (both the walk's mark and the
    lane-end repair were refused); notices of code `mark_repaired`: `[]`.
- `on_the_board("DROP TRIGGER refuse_the_mark")`.
- Resume: `report = resume_milestone(w)` (wired replan). Then:
  - `repaired = f"re-applied the mark 'done' on {w.ids['a1']}: the board said 'in_progress'"`;
  - `(report["done"], report["resumed"], run_rows(w)) == (True, True, ["started", "stopped", "started", "done"])`;
  - notices of code `mark_repaired`, as `text`: `[repaired]`; `report["warnings"] == [repaired]`;
  - notices of code `board_replan`: `[]`; notices of code `board_change_refused`: `[]`;
  - `report["completed"] == [w.ids["a2"]]`; `launched(w) == ["a1", "a2"]`; launched once each for `("a1", "a2")`;
  - `(w.statuses()["a1"], w.statuses()["A"]) == ("done", "done")`;
  - `report["integrated"]["merged"] == [w.ids["A"]]`.

## 5. Error paths

- A run that waits for its board where the test scripted no wait (test 1's resume, tests 2 and 3) fails the test
  through `w.replans()`'s `unscripted` pause; it does not hang. In test 3 that is the very failure a resume that took
  its own repair for drift and was then refused would show.
- A resume that builds a built card again fails "launched once each".
- A swap the replan accepts fails `first["escalated"]` and the empty `board_replan` list.
- If any expectation fails on the first run, that is a defect of an earlier card: the executor stops and reports the
  test and what it shows, and edits no file of `unlit/`.

## 6. Names used, and imports

All already in the file: `a_board`, `a_story`, `a_then_b`, `run_milestone`, `resume_milestone`, `paused_during`,
`playing`, `joined`, `rechained`, `on_the_board`, `refusing`, `noticed`, `run_rows`, `stored`, `lease_rows`, `run_id`,
`launched`, `phases`, `driven`, `branch`, `git`, `REPO`, `PREFIX`, `INTEGRATED_BRANCH`, `TASK_PHASES`,
`BOARD_WAIT_POLLS`, `CardSeed`, `Run`. No import changes. No helper: test 1's refusal text is used by test 1 alone and
the three tests share no run of four equal statements (`no-duplicates`).

## 7. Tests and their tier

All three are in the service tier, `tests/modules/runs/application/services/test_milestone_run_service.py`: a resume
that plans again spans the milestone run service, the engine, the replan and its wait, the resume preflight, the mark
repair, the lease and the store, over the real board and store wired as `bootstrap/` wires them, with only the agent,
the command runner, the clock and the pause faked. That is the file the card names, where `resume_milestone` lives and
where the sibling cards 6.3 to 6.6 put their tests. No unit test: no function of `unlit/` changes. No acceptance
test: the CLI's `unlit resume` adds nothing to what `MilestoneRunService.run(None, resume_run_id=...)` does here.

| Test | Proves |
|---|---|
| 1 | `R-BUILT` and D4: a swap of built cards is refused by the replan, waited for and escalated; the resume of the fixed board loses nothing and builds nothing twice. |
| 2 | D3 l.357-358 and §6.3 l.724-728: a run an older build left gets the replan on resume, and `resumed` stays the first preflight's. |
| 3 | §6.3 l.636 and l.730-733, `R-SAME`: the resume's own mark repair is not drift; no replan round, no new notice kind. |

## 8. Out of scope

- Any change to `unlit/`, `tests/fakes/`, `tests/architecture/`, `architecture/`, `ruff.toml` or `tests/recordings/`.
- What the run checks before Integrate after it planned again (`LeftOutService` after replans): card 6.8.
- Kills around a replan and the resume of an unfixed board: card 6.6. Built cards set back, planned twice or with a
  missed mark in one life: card 6.5.
- Claims across two runs, a pause or a cancel while the run waits for the board, a board run (`--board`).
- A resumed run with story rows an older build wrote (begun cards, checkpoints): the resume preflight's own tests.

## 9. Size

Three tests of about 35, 30 and 25 lines: about 90 counted lines, under the 300 aim and the card's 160.

---

# 6.7 tests: resumed runs plan again — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Three milestone-run tests that prove a resumed run follows its board as a fresh one does: swapped built cards are refused, waited for and escalated, and the resume of the fixed board loses nothing; a run an older build left plans again on resume and still reports `resumed`; a resume's own mark repair is no change of the board.

**Architecture:** Tests only. Three tests are appended at the end of `tests/modules/runs/application/services/test_milestone_run_service.py`, after `test_a_resume_after_a_refused_board_that_nobody_fixed_refuses_with_the_same_text` (the file's last test, ending at l.1655). Each test builds a board with `a_board`/`a_story` or `a_then_b()`, changes the board from inside an agent's phase with `playing(w, calls=...)` (or `paused_during`, which calls `playing`), changes it again between the two lives with `rechained` or `on_the_board`, resumes with `resume_milestone`, and reads the report, the run rows, the stored run, the leases, the launches, the stored bases, the notices, the board statuses and the git branches. No helper is added, no import changes, no file of `unlit/` changes.

**Tech Stack:** Python 3, pytest (`pytest-xdist`), real `git` and the real board and run store (SQLite) in the sandbox, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/6-7-tests-resumed-runs-e01ba488.md` (prepended above).

## Global Constraints

- Tests only: no file of `unlit/` changes; no other file than `tests/modules/runs/application/services/test_milestone_run_service.py` changes.
- No helper is added and no import changes: every name is already in the file or its imports (spec §6).
- No `#` comments in `unlit/` or `tests/` (tool directives stay); the `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only (these tests need none).
- Real code wired as `bootstrap/` wires it, only edges faked; nothing added to `tests/fakes/`; `wired._recorded` is private and is not imported.
- No sleep, no wall clock; no pause of these tests sleeps.
- One card at a time changes the board: every board change is made from inside one lane's phase, or by the test between the two lives.
- `playing` is called once per test (in test 3 through `paused_during`), never again before a resume, so `launched(w)` and `phases(w)` cover both lives.
- `rechained` order matters (the board refuses a cycle): swap with `rechained(w, "a2")` then `rechained(w, "a1", "a2")`; put back with `rechained(w, "a1")` then `rechained(w, "a2", "a1")`.
- Never loosen or edit an existing assertion, test, guard or gate.
- Stop above 400 changed lines (`git diff -M --numstat`, plans and specs not counted).
- A failing test is a defect of an earlier card: stop and report the test and the failing assertion (for an unscripted wait, the `board_change_refused` text the wired pause names); do not edit `unlit/`.
- Steps run only this file's tests (`uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py`, or `-k` on one name), `uv run ruff check`, `uv run xarch check --strict`; never the whole suite. Wrap pytest in `timeout 900`.
- Line length is 140 (`ruff.toml`).

## Review Focus

1. A run that escalated on a refused board must leave no lease, or `unlit resume` refuses it as held: test 1 pins `lease_rows(w) == []` after the first life (added by this plan).
2. A resume of a fixed board must not repeat the first life's refusal: test 1 pins the `board_change_refused` notices still `[refusal]` after the resume (added by this plan).
3. A resumed run must not build the card in hand of the seed or of the first life twice: tests 1, 2 and 3 pin "launched once each" over both lives and the exact `launched(w)` order.
4. A run paused while a mark was refused must leave no lease, so the resume can take it: test 3 pins `lease_rows(w) == []` after the first life and after the resume (added by this plan).
5. A resume that repaired a mark must finish the whole story, not only the repaired card: test 3 pins `w.statuses()["a2"] == "done"` after the resume (added by this plan).

The assertions marked "added by this plan" are the only ones the spec's trial (§3) did not list. Each follows from a run that ended `escalated`, `stopped` or `done` and released its lease (card 6.6 already pins `lease_rows(w) == []` after an escalation and its refused resume), or from a story marked `done`. If one fails, it is a defect of an earlier card: stop and report it.

---

### Task 1: Three tests of resumed runs that plan again

**Files:**
- Modify: `tests/modules/runs/application/services/test_milestone_run_service.py` (append after the last line, l.1655, the end of `test_a_resume_after_a_refused_board_that_nobody_fixed_refuses_with_the_same_text`)

**Interfaces:**
- Consumes (all exist and are already imported or defined in the file):
  - From `tests.modules.runs.application.services.milestone_program`: `a_board(*stories) -> Wired`, `a_story(title, *subtasks, blocked_by=(), done=()) -> list[CardSeed]`, `joined(w, *seeds) -> None`, `playing(w, plays=None, calls=None) -> None` (keys `(title, phase)`), `launched(w) -> list[str]`, `phases(w) -> list[tuple[str, str]]`, `branch(w, title) -> str`, `run_rows(w) -> list[str]` (status of every run row written, every run, oldest first), `stored(w) -> Run` (`.status`, `.milestone_id`), `lease_rows(w) -> list[tuple]`, `run_id(w) -> str` (the id of the run of `M` at `NOW`), `INTEGRATED_BRANCH`, `PREFIX`.
  - From `tests.modules.runs.application.wired`: `TASK_PHASES`, `CardSeed(title, parent=None, blocked_by=(), status=None)`, `git(repository, *args) -> str`, `rechained(w, title, *blockers) -> None`, `Wired.statuses() -> dict[str, str]`, `Wired.replans(pause) -> ReplanService` (pause: `async (seconds: float) -> None`), `Wired.ids: dict[str, str]`, `Wired.app.ports.runs.records` (`.hold(run_id, claims)` context manager, `.record_run(run)`).
  - From `tests.fakes.edges`: `REPO`.
  - From `unlit.modules.runs.application.services.replan_service`: `BOARD_WAIT_POLLS` (30).
  - From `unlit.modules.runs.domain.models`: `Run(id, workflow, repo_dir, base_branch, branch_prefix, status="pending", ..., milestone_id=None, stories=[])`.
  - From this file: `run_milestone(w, supervisors=None, *, replans="wired", **overrides) -> dict`, `resume_milestone(w, supervisors=None, *, run=None, replans="wired", **overrides) -> dict`, `paused_during(w, title, phase) -> None` (asserts the run paused), `noticed(w, code) -> list[dict]`, `driven(w) -> list[tuple[str, str]]`, `on_the_board(statement) -> None`, `refusing(w, title) -> str` (the trigger `refuse_the_mark`), `a_then_b() -> Wired` (`A`: `a1` then `a2`; `B`: `b1`, blocked by `A`).
- Produces: nothing other tasks use.

- [ ] **Step 1: Write test 1, swapped built cards**

Append after the last line of the file (two blank lines before):

```python
def test_swapped_built_cards_end_the_run_escalated_and_lose_nothing():
    w = a_then_b()
    waited: list[float] = []

    def swapped_and_added() -> None:
        rechained(w, "a2")
        rechained(w, "a1", "a2")
        joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))

    async def pause(seconds: float) -> None:
        waited.append(seconds)

    playing(w, calls={("b1", "implement"): swapped_and_added})

    first = run_milestone(w, replans=w.replans(pause))

    refusal = (
        f"CardShapeError: built work: card {w.ids['a1']} was built on main and the board now puts it after card "
        f"{w.ids['a2']}; put the cards before it back as they were"
    )
    assert (first["escalated"], first["phase"], first["detail"]) == (True, "replan", refusal)
    assert (run_rows(w), lease_rows(w)) == (["started", "escalated"], [])
    assert waited == [60.0] * (BOARD_WAIT_POLLS - 1)
    assert [notice["text"] for notice in noticed(w, "board_change_refused")] == [refusal]
    assert noticed(w, "board_replan") == []
    assert launched(w) == ["a1", "a2", "b1"]

    rechained(w, "a1")
    rechained(w, "a2", "a1")
    report = resume_milestone(w)

    titles = ("a1", "a2", "b1", "b2")
    assert (report["done"], report["resumed"], run_rows(w)) == (True, True, ["started", "escalated", "started", "done"])
    assert report["completed"] == [w.ids["b2"]]
    assert launched(w) == list(titles)
    assert [phases(w).count((title, phase)) for title in titles for phase in TASK_PHASES] == (
        [1] * (len(titles) * len(TASK_PHASES))
    )
    assert driven(w) == [("a1", "main"), ("a2", branch(w, "a1")), ("b1", branch(w, "a2")), ("b2", branch(w, "b1"))]
    assert [git(REPO, "merge-base", "--is-ancestor", branch(w, title), INTEGRATED_BRANCH) for title in ("a1", "a2")] == ["", ""]
    assert report["integrated"]["merged"] == [w.ids["A"], w.ids["B"]]
    assert lease_rows(w) == []
    assert waited == [60.0] * (BOARD_WAIT_POLLS - 1)
    assert [notice["text"] for notice in noticed(w, "board_change_refused")] == [refusal]
```

- [ ] **Step 2: Run test 1**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k test_swapped_built_cards_end_the_run_escalated_and_lose_nothing`
Expected: PASS (1 passed). The shape passed in the spec's trial at `7b224911`; the RED of this card is the behavior's absence before cards 6.1 to 6.6, which are merged. If it fails, stop and report the test and the failing assertion; do not edit `unlit/`.

- [ ] **Step 3: Write test 2, a run an older build left**

Append after test 1. The seed is what an older build left of a run that escalated before any lane started: no `milestone_id`, no story rows. It is recorded the way `test_resuming_a_run_recorded_before_milestone_id_stamps_it` records a run.

```python
def test_a_resumed_run_plans_again_and_still_reports_resumed():
    w = a_board(a_story("A", "a1", "a2"))
    seed = Run(id=run_id(w), workflow="milestone", repo_dir=REPO, base_branch="main", branch_prefix=PREFIX, status="escalated")
    records = w.app.ports.runs.records
    with records.hold(seed.id, ()):
        records.record_run(seed)
    playing(w, calls={("a1", "implement"): lambda: joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))})

    report = resume_milestone(w)

    titles = ("a1", "a2", "a3")
    assert (report["done"], report["resumed"], report["run_id"]) == (True, True, run_id(w))
    assert run_rows(w) == ["escalated", "started", "done"]
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == [([w.ids["a3"]], [])]
    assert noticed(w, "board_change_refused") == []
    assert report["completed"] == [w.ids[title] for title in titles]
    assert launched(w) == list(titles)
    assert [phases(w).count((title, phase)) for title in titles for phase in TASK_PHASES] == (
        [1] * (len(titles) * len(TASK_PHASES))
    )
    assert driven(w) == [("a1", "main"), ("a2", branch(w, "a1")), ("a3", branch(w, "a2"))]
    assert (stored(w).status, stored(w).milestone_id, lease_rows(w)) == ("done", w.ids["M"], [])
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "a3"), INTEGRATED_BRANCH) == ""
    assert report["integrated"]["merged"] == [w.ids["A"]]
```

If ruff reports the `seed = Run(...)` line over 140 characters, wrap it as:

```python
    seed = Run(
        id=run_id(w), workflow="milestone", repo_dir=REPO, base_branch="main", branch_prefix=PREFIX, status="escalated",
    )
```

- [ ] **Step 4: Run test 2**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k test_a_resumed_run_plans_again_and_still_reports_resumed`
Expected: PASS (1 passed). If it fails, stop and report the test and the failing assertion; do not edit `unlit/`.

- [ ] **Step 5: Write test 3, a resume's own mark repair**

Append after test 2. The trigger refuses every `done` mark of `a1` in the first life, so both the walk's mark and the lane-end repair fail and `a1` stays `in_progress`; the run is paused during `a2`'s `implement`. Between the lives the trigger is dropped; the resume repairs the mark and must not take its own repair for a change of the board.

```python
def test_a_resume_that_repaired_a_mark_does_not_plan_again_for_it():
    w = a_board(a_story("A", "a1", "a2"))
    on_the_board(refusing(w, "a1"))

    paused_during(w, "a2", "implement")

    assert (run_rows(w), lease_rows(w)) == (["started", "stopped"], [])
    assert w.statuses()["a1"] == "in_progress"
    assert noticed(w, "mark_repaired") == []

    on_the_board("DROP TRIGGER refuse_the_mark")
    report = resume_milestone(w)

    repaired = f"re-applied the mark 'done' on {w.ids['a1']}: the board said 'in_progress'"
    titles = ("a1", "a2")
    assert (report["done"], report["resumed"], run_rows(w)) == (True, True, ["started", "stopped", "started", "done"])
    assert [notice["text"] for notice in noticed(w, "mark_repaired")] == [repaired]
    assert report["warnings"] == [repaired]
    assert noticed(w, "board_replan") == []
    assert noticed(w, "board_change_refused") == []
    assert report["completed"] == [w.ids["a2"]]
    assert launched(w) == list(titles)
    assert [phases(w).count((title, phase)) for title in titles for phase in TASK_PHASES] == (
        [1] * (len(titles) * len(TASK_PHASES))
    )
    assert (w.statuses()["a1"], w.statuses()["a2"], w.statuses()["A"]) == ("done", "done", "done")
    assert lease_rows(w) == []
    assert report["integrated"]["merged"] == [w.ids["A"]]
```

- [ ] **Step 6: Run test 3**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k test_a_resume_that_repaired_a_mark_does_not_plan_again_for_it`
Expected: PASS (1 passed). If it fails, stop and report the test and the failing assertion; do not edit `unlit/`.

- [ ] **Step 7: Run the whole test file**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py`
Expected: PASS, every test of the file, the three new ones included. If an existing test fails, stop and report it.

- [ ] **Step 8: Lint, architecture and size**

Run: `uv run ruff check` — Expected: `All checks passed!` (fix only line length, import order or formatting in the new lines; never add a `# noqa`).
Run: `uv run xarch check --strict` — Expected: no violations. Never loosen a guard. If `no-duplicates` names lines of the new tests, factor only the named lines into a public helper of this file placed just before test 1, reached by every test that had the lines, with a contract-only docstring; never edit an existing test and never loosen the guard.
Run: `git diff -M --numstat` — Expected: one file, `tests/modules/runs/application/services/test_milestone_run_service.py`, about 100 added lines and 0 deleted; well under 400.
Run: `git diff -U0 tests/modules/runs/application/services/test_milestone_run_service.py | grep -n "^+.*#"` — Expected: no output (no `#` comment among the new lines).

- [ ] **Step 9: Commit**

```bash
git add tests/modules/runs/application/services/test_milestone_run_service.py
git commit -m "test(runs): a resumed run plans again, keeps built work and does not take its own mark repair for drift

Plan-Hash: <the Plan-Hash of this card's docs commit>"
```

The commit message carries the `Plan-Hash` trailer of the docs commit that added this spec and plan: read it with `git log -1 --format=%B -- docs/superpowers/plans/6-7-tests-resumed-runs-e01ba488.md` and copy its `Plan-Hash:` line.

---

## Self-review against the spec

- §1: three tests with the exact names, in the given order, appended after `test_a_resume_after_a_refused_board_that_nobody_fixed_refuses_with_the_same_text`; no helper, no file of `unlit/`: Steps 1, 3, 5.
- §3: boards `a_then_b()` (test 1) and `a_board(a_story("A", "a1", "a2"))` (tests 2, 3); effects only `joined` and `rechained`; the swap and the put-back in the stated `rechained` order; test 1's first life `w.replans(pause)`, its resume and tests 2, 3 wired; `paused_during` calls `playing` in test 3; `playing` once per test; test 2's seed recorded through `records.hold` / `records.record_run`, no `record_story`: Steps 1, 3, 5.
- §4.1: refusal text; escalated, phase `replan`, detail; rows; `waited`; one refusal notice, no replan notice; `launched` of the first life; put-back; done, resumed, rows; completed `[b2]`; launches and once each over four titles; `driven`; `a1`, `a2` in the integration; merged `[A, B]`; no lease; `waited` unchanged: Step 1.
- §4.2: the seed; done, resumed, run id; rows; one replan `([a3], [])`, no refusal; completed; launches, once each; `driven`; stored status, `milestone_id`, no lease; `a3` integrated; merged `[A]`: Step 3.
- §4.3: the trigger; paused first life; rows; `a1` `in_progress`; no `mark_repaired`; drop; the repair text; done, resumed, rows; one `mark_repaired`; warnings; no replan, no refusal; completed `[a2]`; launches, once each; `a1` and `A` `done`; merged `[A]`: Step 5.
- §5 error paths: the wired pause fails an unscripted wait; "once each" fails a second build; the escalation and empty replan list fail an accepted swap; stop-and-report in Steps 2, 4, 6, 7.
- §6: only the listed names; no import change.
- §7 tier: service tier, the one file: Task 1 Files.
- §8 out of scope untouched. §9 size: about 100 lines; Step 8 checks it.
- Review Focus: items 1, 2 add a lease and a notice assertion to test 1 (Step 1); item 4 adds leases to test 3, item 5 adds `a2` `done` to test 3 (Step 5); item 3 is the spec's own assertions.
- Placeholder scan: the only `<...>` is the `Plan-Hash` value, which the docs commit creates after this plan; Step 9 says where to read it.
- Names and signatures match the file: `a_then_b`, `a_board`, `a_story`, `run_milestone`, `resume_milestone`, `paused_during`, `playing`, `joined`, `rechained`, `on_the_board`, `refusing`, `noticed`, `run_rows`, `stored`, `lease_rows`, `run_id`, `launched`, `phases`, `driven`, `branch`, `git`, `REPO`, `PREFIX`, `INTEGRATED_BRANCH`, `TASK_PHASES`, `BOARD_WAIT_POLLS`, `CardSeed`, `Run`.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 0b09947d -->
