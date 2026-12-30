# 6.6 tests: a run killed around a replan resumes — design spec

Card `22c7eea5` (plan card 6.6 of `docs/superpowers/plans/2026-12-28-live-board-3.md` on the local branch
`docs/live-board-3-spec`). Kind: behavior, tests only. Plan-Key `live-board-3/kill-resume`. Estimate about 170
counted lines; the shapes below need about 120. After card 6.5 (`83d13959`, merged at `6326831a`: its four tests and
their helpers are the last lines of the test file).

## 1. Goal

`unlit resume` goes on from wherever a run that follows its board was killed or escalated around a replan. Over a
whole milestone run, wired as `bootstrap/` wires it, three tests prove that:

1. a run killed while it waits for a board it cannot plan leaves its row `started` and no lease; once the board is
   fixed, the resume plans from the board and ends `done`, each card launched once over both lives;
2. a run killed at the first launch after an accepted replan that added a card under a finished story leaves that
   story open on the board; the resume builds the added card and ends `done`;
3. a run that escalated after waiting for a refused board, resumed while nobody fixed the board, is refused by the
   resume with the very text the run recorded as its `detail`, and the resume changes nothing stored.

The tests are appended at the end of `tests/modules/runs/application/services/test_milestone_run_service.py`, after
`test_a_card_whose_done_mark_was_missed_is_built_once`, in this order:

1. `test_a_run_killed_while_it_waits_for_the_board_resumes_from_the_board`
2. `test_a_run_killed_right_after_a_replan_recorded_its_plan_resumes_and_builds_the_added_card`
3. `test_a_resume_after_a_refused_board_that_nobody_fixed_refuses_with_the_same_text`

with the two helpers of section 6, placed just before the first of them. No file of `unlit/` changes. No other file
changes.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| `R-CONTROL`: the lease, the heartbeat and the control window are never interrupted by a replan; the run row stays `started` from start to end. | design §2 l.224 |
| `R-REOPEN`: a card added under a `done` story is run; the story is opened on the board when the plan is accepted. | design §2 l.218 |
| One plan function: a board the replan refuses is a board `unlit resume` refuses, with the same text. | design D3 l.347-358 (l.350) |
| A refused read waits `BLOCKER_POLL_SECONDS` (60 s); `BOARD_WAIT_POLLS = 30` reads with the same refusal end the run `escalated`, which can be resumed; the refusal text is `<error type name>: <message>`. | design D4 l.360-368, §2 `R-WAIT` |
| A kill at any point: the run row stays `started`, the lease goes stale, `unlit resume` plans from the board by the same rules. During the wait: the resume refuses the same board with the same text until it is fixed. After `_board_caught_up` and before the rows: the story is open on the board, which is what the next plan reads. | design §6.3 l.709-712 |
| The built-work text, rule 4: `card <open id> is open and stands before card <id>, which this run already built; set it done again, or move it after the built cards`. | `unlit/modules/runs/application/logic/built_work.py`, already pinned by `test_a_new_card_put_before_the_card_in_hand_is_refused_until_it_is_moved_after_it` |
| `Killed` of `tests/modules/runs/graph_works.py:9` is a `BaseException` that is neither an `Exception`, a `KeyboardInterrupt` nor a cancellation: it stands for a kill of the process. | test file import l.64 |
| Card rules: tests only; no `#` comments; docstrings state the contract only; real code wired as `bootstrap/` wires it, only edges faked, `git` real in the sandbox repository; nothing added to `tests/fakes/`; no sleep, no wall clock; one card at a time changes the board; never loosen or edit an existing assertion; stop above 400 changed lines; a failing test is a defect of an earlier card: stop and report it, do not edit `unlit/`. | card description, "Rules", "Safety", "Stop" |

Where the card differs from the plan or the design, the card is right.

## 3. How every test steers the run

- The board is `a_board(...)` of `tests/modules/runs/application/services/milestone_program.py`. Tests 1 and 3 have one
  story `A` (`a1`, `a2`). Test 2 has `A` (`a1`) and `B` (`b1`) with `done=["B", "b1"]` and `finished(w, "b1")`: `B`
  is finished before the run, `b1`'s branch exists, as in `test_a_card_under_a_story_finished_before_the_run_is_built`.
- A board change in the middle of a run is made from inside an agent's phase: `playing(w, calls={(title, phase):
  effect})`, on that lane's own thread before the agent answers. Effects use only `joined` (milestone program) and
  `rechained` (`tests/modules/runs/application/wired.py`).
- A kill is `raise Killed()` from a scripted point: the injected pause of `w.replans(pause)` (test 1), or a call of
  the playing agent (test 2). `Killed` passes through every `except Exception` of the run and out of
  `run_milestone`, which the test catches with `pytest.raises(Killed)`.
- A call keyed by a card added during the run (test 2: `b2`) cannot be given to `playing`, whose keys are the titles
  `w.ids` holds when it is called. The effect that adds `b2` puts the call into the playing agent's own `calls`, keyed
  by `(w.ids["b2"], "explore")`, after `joined`: `agent = w.fakes.launcher.agent`, `assert isinstance(agent,
  CallingAgent)`, `agent.calls[...] = ...`, as test 3 of card 6.5 does. `explore` is the first phase of a card, so the
  kill is at the first launch after the replan. Before the resume the test removes that call again
  (`agent.calls.pop(...)`), so the resume's launch of `b2` is not killed.
- `playing` is called once per test. The same agent serves the first life and the resume, so `launched(w)` and
  `phases(w)` (which read that agent's launches) cover both lives: that is how "launched once over both lives" is
  read. No second `playing(w)` before a resume.
- Test 1's first life runs with `w.replans(killing)`; its resume and test 2 (both lives) run with the wired replan
  (the default), whose pause fails the test if the run ever waits. Test 3 runs both lives with `w.replans(pause)`, a
  pause that only appends.
- All three shapes were tried against the code at `6326831a` in lines appended to the test file and removed again;
  each passed with the run rows, statuses, leases, launches, phases, notices and texts below (the trial did not
  re-read `waited` and the refused-notice count after the two resumes; both follow from a resume that did not wait). The first run of each test in the plan is therefore expected to pass.

## 4. Observable behavior the tests pin

`refusal` is `built_work_refusal(w)` of section 6. "Notices of code X" means `noticed(w, "X")` (the existing helper).
"Launched once each" for titles `t` means `[phases(w).count((title, phase)) for title in t for phase in TASK_PHASES]
== [1] * (len(t) * len(TASK_PHASES))`.

### 4.1 Test 1: killed while it waits for the board (`R-CONTROL`, §6.3 l.709-710)

- Board: `a_board(a_story("A", "a1", "a2"))`, then `put_before_a1_while_it_is_built(w)`: at `("a1", "implement")`
  the card `a0` is added under `A` and `a1` is chained after it, so the next replan is refused with `refusal`.
- Pause `killing(seconds)`: appends `seconds` to `waited`, then raises `Killed()`.
- First life: `run_milestone(w, replans=w.replans(killing))` raises `Killed`. Then:
  - `waited == [60.0]`;
  - `(run_rows(w), stored(w).status, lease_rows(w)) == (["started"], "started", [])`: the row stays `started`, no
    lease is left;
  - notices of code `board_change_refused`, as `text`: `[refusal]`; notices of code `board_replan`: `[]`;
  - `launched(w) == ["a1"]`.
- The board is fixed as the existing test of the same refusal fixes it: `rechained(w, "a1")`,
  `rechained(w, "a0", "a1")`, `rechained(w, "a2", "a0")`.
- Resume: `report = resume_milestone(w)` (wired replan). Then:
  - `(report["done"], report["resumed"], run_rows(w)) == (True, True, ["started", "started", "done"])`;
  - `report["completed"] == [w.ids["a0"], w.ids["a2"]]`;
  - `launched(w) == ["a1", "a0", "a2"]`; launched once each for `("a1", "a0", "a2")`: `a1` is not built again;
  - `driven(w) == [("a1", "main"), ("a0", branch(w, "a1")), ("a2", branch(w, "a0"))]`;
  - `lease_rows(w) == []`; `noticed(w, "board_change_refused")` still holds the one notice;
  - `a2` in the integration (`git(REPO, "merge-base", "--is-ancestor", branch(w, "a2"), INTEGRATED_BRANCH) == ""`);
    `report["integrated"]["merged"] == [w.ids["A"]]`.

### 4.2 Test 2: killed right after a replan recorded its plan (`R-REOPEN`, `R-CONTROL`, §6.3 l.710-712)

- Board: `a_board(a_story("A", "a1"), a_story("B", "b1", done=["B", "b1"]))`, `finished(w, "b1")`.
- Effect on `("a1", "implement")`: `joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))`, then the call
  `killed` (a local `def killed() -> None: raise Killed()`) put into the agent's `calls` at `(w.ids["b2"],
  "explore")` (section 3).
- First life: `run_milestone(w)` raises `Killed`. Then:
  - `(run_rows(w), stored(w).status, lease_rows(w)) == (["started"], "started", [])`;
  - notices of code `board_replan`, as `(added, removed)`: `[([w.ids["b2"]], [])]`: the replan was accepted;
  - `launched(w) == ["a1"]`: the kill came before `b2`'s first launch was recorded;
  - `(w.statuses()["B"], w.statuses()["b2"]) == ("in_progress", "todo")`: the story is open on the board.
- `agent.calls.pop((w.ids["b2"], "explore"))`.
- Resume: `report = resume_milestone(w)` (wired replan). Then:
  - `(report["done"], report["resumed"], run_rows(w)) == (True, True, ["started", "started", "done"])`;
  - `report["completed"] == [w.ids["b2"]]`;
  - `launched(w) == ["a1", "b2"]`; launched once each for `("a1", "b2")`;
  - `driven(w) == [("a1", "main"), ("b2", branch(w, "b1"))]`;
  - `(w.statuses()["b2"], w.statuses()["B"]) == ("done", "done")`;
  - notices of code `board_replan` still the one of the first life;
  - `b2` in the integration; `report["integrated"]["merged"] == [w.ids["A"], w.ids["B"]]`.

### 4.3 Test 3: a refused board nobody fixed (D3 l.350, §6.3 l.710)

- Board and effect as test 1 (`put_before_a1_while_it_is_built(w)`).
- Pause `pause(seconds)`: appends `seconds` to `waited` and returns.
- First life: `first = run_milestone(w, replans=w.replans(pause))`. Then:
  - `(first["escalated"], first["phase"], first["detail"]) == (True, "replan", refusal)`;
  - `run_rows(w) == ["started", "escalated"]`; `waited == [60.0] * (BOARD_WAIT_POLLS - 1)`.
- Resume, the board unchanged: `with pytest.raises(CardShapeError) as refused_again:
  resume_milestone(w, replans=w.replans(pause))`. Then:
  - `f"CardShapeError: {refused_again.value}" == first["detail"]`: the same text;
  - `waited` unchanged (the resume refused at its first plan; it did not wait);
  - `(run_rows(w), stored(w).status, lease_rows(w)) == (["started", "escalated"], "escalated", [])`: the resume
    wrote no row and left no lease;
  - notices of code `board_change_refused`, as `text`: `[refusal]`; `launched(w) == ["a1"]`.
- `CardShapeError` is imported from `unlit.modules.runs.domain.errors` (the import line that already brings
  `CheckpointMismatchError` and `WorkflowStepError`); `pytest.raises(CardShapeError)` also fails the test if the
  resume raises another error type.

## 5. Error paths

- A run that waits for its board where the test scripted no wait (test 1's resume, test 2) fails the test through
  `w.replans()`'s `unscripted` pause; it does not hang.
- A resume that builds a built card again fails "launched once each".
- A kill that leaves a lease fails `lease_rows(w) == []`; a kill that writes a run status fails `run_rows`.
- If any expectation fails on the first run, that is a defect of an earlier card: the executor stops and reports the
  test and what it shows, and edits no file of `unlit/`.

## 6. Helpers in the test file

Public names, each reached by tests 1 and 3, so `dead-code.untested` does not bite and the two tests do not repeat
four equal statements (`no-duplicates`).

- `def put_before_a1_while_it_is_built(w: Wired) -> None`: `playing(w, calls={("a1", "implement"): effect})` where
  `effect` runs `joined(w, CardSeed("a0", parent="A"))` then `rechained(w, "a1", "a0")`. Docstring: from now on `w`
  launches an agent that, while `a1`'s `implement` runs, adds `a0` under `A` and chains `a1` after it.
- `def built_work_refusal(w: Wired) -> str`: the text `f"CardShapeError: built work: card {w.ids['a0']} is open and
  stands before card {w.ids['a1']}, which this run already built; set it done again, or move it after the built
  cards"`. Docstring: the refusal text of a plan in which the open `a0` stands before the built `a1`.

The existing `test_a_new_card_put_before_the_card_in_hand_is_refused_until_it_is_moved_after_it` keeps its own
copies: no existing test is edited. Imports: `CardShapeError` added to the `unlit.modules.runs.domain.errors` line.
`lease_rows`, `CallingAgent`, `finished`, `BOARD_WAIT_POLLS`, `Killed` are already imported.

## 7. Tests and their tier

All three are in the service tier, `tests/modules/runs/application/services/test_milestone_run_service.py`: a kill and
a resume span the milestone run service, the engine, the replan and its wait, the resume preflight, the lease and the
store, over the real board and store wired as `bootstrap/` wires them, with only the agent, the command runner, the
clock and the pause faked. That is the file the card names, where `resume_milestone` lives and where the sibling
cards 6.3 to 6.5 put their tests. No unit test: no function of `unlit/` changes. No acceptance test: the CLI's
`unlit resume` adds nothing to what `MilestoneRunService.run(None, resume_run_id=...)` does here.

| Test | Proves |
|---|---|
| 1 | §6.3 l.709-710 and `R-CONTROL`: a kill in the wait leaves `started` and no lease; the resume plans from the fixed board and builds nothing twice. |
| 2 | §6.3 l.710-712 and `R-REOPEN`: a kill after the plan was accepted leaves the story open; the resume builds the added card. |
| 3 | D3 l.350 and §6.3 l.710: the resume refuses an unfixed board with the run's recorded text, and changes nothing stored. |

## 8. Out of scope

- Any change to `unlit/`, `tests/fakes/`, `tests/architecture/`, `architecture/`, `ruff.toml` or `tests/recordings/`.
- A kill between the claim swap and the new rows (§6.3 l.687-689) and claims across two runs: other cards of this
  milestone. Resumed runs that plan again in their own life: card 6.7.
- A pause or a cancel while the run waits for the board: not this card.
- A kill of the resume itself, and a resume of a killed run whose board stays refused (test 3 resumes an escalated
  run, as the card asks; the preflight is the same for both, D3).

## 9. Size

Three tests of about 30, 30 and 22 lines, helpers about 15 lines, one import word: about 100 to 120 counted lines,
under the 300 aim.

---

# 6.6 tests: a run killed around a replan resumes — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Three milestone-run tests that prove `unlit resume` goes on from a run killed while it waits for a refused board, killed right after an accepted replan reopened a finished story, or escalated after a refused board nobody fixed.

**Architecture:** Tests only. Two helpers (`put_before_a1_while_it_is_built`, `built_work_refusal`) and three tests are appended at the end of `tests/modules/runs/application/services/test_milestone_run_service.py`, after `test_a_card_whose_done_mark_was_missed_is_built_once` (the file's last test, ending at l.1527). Each test builds a board with `a_board`/`a_story`, changes the board from inside an agent's phase with `playing(w, calls=...)`, kills the first life with `raise Killed()` (or lets it escalate), then resumes it with `resume_milestone` and reads the report, the run rows, the stored status, the leases, the launches, the stored bases, the `warning` notices, the board statuses and the git branches. The one import change is `CardShapeError` added to the `unlit.modules.runs.domain.errors` line. No file of `unlit/` changes.

**Tech Stack:** Python 3, pytest (`pytest-xdist`), real `git` and the real board and run store (SQLite) in the sandbox, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/6-6-tests-a-run-killed-22c7eea5.md` (prepended above).

## Global Constraints

- Tests only: no file of `unlit/` changes; no other file than `tests/modules/runs/application/services/test_milestone_run_service.py` changes.
- No `#` comments in `unlit/` or `tests/` (tool directives stay); the `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only.
- Real code wired as `bootstrap/` wires it, only edges faked; nothing added to `tests/fakes/`; nothing imported from another `test_` module.
- No sleep, no wall clock; no pause of these tests sleeps.
- One card at a time changes the board: every board change is made from inside one lane's phase, or by the test between the two lives.
- Never loosen or edit an existing assertion, test, guard or gate. `test_a_new_card_put_before_the_card_in_hand_is_refused_until_it_is_moved_after_it` keeps its own copies of the effect and the refusal text.
- Stop above 400 changed lines (`git diff -M --numstat`, plans and specs not counted).
- A failing test is a defect of an earlier card: stop and report the test and the failing assertion (for an unscripted wait, the `board_change_refused` text the wired pause names); do not edit `unlit/`.
- Steps run only this file's tests (`uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py`, or `-k` on one name), `uv run ruff check`, `uv run xarch check --strict`; never the whole suite. Wrap pytest in `timeout 900`.
- Line length is 140 (`ruff.toml`).
- Every helper is public (no leading `_`) and reached by tests 1 and 3, so the guard `dead-code.untested` does not bite.
- `playing` is called once per test (inside `put_before_a1_while_it_is_built` for tests 1 and 3), never again before a resume, so `launched(w)` and `phases(w)` cover both lives.

## Review Focus

1. A resume after a kill in the wait must not build the card in hand a second time: test 1 pins `a1`, `a0` and `a2` launched once for every phase of `TASK_PHASES` over both lives, and `launched(w) == ["a1", "a0", "a2"]`.
2. A kill must leave no lease behind and must not write a run status, or `unlit resume` would refuse or the run would read finished: tests 1 and 2 pin `(run_rows(w), stored(w).status, lease_rows(w)) == (["started"], "started", [])` after the kill, and `lease_rows(w) == []` after the resume (added to test 2 by this plan, from §5 of the spec).
3. A story reopened by an accepted replan must stay open on the board when the run dies before the new rows are built, so the next plan reads the added card: test 2 pins `("in_progress", "todo")` for `B` and `b2` after the kill and `b2` built by the resume.
4. A resume that is refused must change nothing stored: test 3 pins no new run row, the status `escalated`, no lease, `waited` unchanged, still one refusal notice and still one launch.
5. A resume must not repeat the first life's notices or replans: tests 1 and 2 pin that the `board_change_refused` / `board_replan` notices are still the ones of the first life after the resume.

The `lease_rows(w) == []` after test 2's resume is the only assertion here that the spec's trial (§3) did not list; it follows from a run that ended `done` (test 1 has it from the spec). If it fails, it is a defect of an earlier card: stop and report it.

---

### Task 1: Helpers and three tests of a run killed around a replan that resumes

**Files:**
- Modify: `tests/modules/runs/application/services/test_milestone_run_service.py:79` (the import line `from unlit.modules.runs.domain.errors import CheckpointMismatchError, WorkflowStepError`)
- Modify: `tests/modules/runs/application/services/test_milestone_run_service.py` (append after the last line, l.1527, the end of `test_a_card_whose_done_mark_was_missed_is_built_once`)

**Interfaces:**
- Consumes (all exist and are already imported in the file, except `CardShapeError`):
  - From `tests.modules.runs.application.services.milestone_program`: `a_board(*stories) -> Wired`, `a_story(title, *subtasks, blocked_by=(), done=()) -> list[CardSeed]`, `joined(w, *seeds) -> None`, `finished(w, *subtasks) -> None` (cuts each subtask's branch from `main` with one commit), `playing(w, plays=None, calls=None) -> None` (keys `(title, phase)`, turned into `(card id, phase)` when called), `CallingAgent` (its `calls: dict[tuple[str, str], Callable[[], object]]` is keyed by `(card id, phase)`), `launched(w) -> list[str]`, `phases(w) -> list[tuple[str, str]]`, `branch(w, title) -> str`, `run_rows(w) -> list[str]` (status of every run row written, every run, oldest first), `stored(w) -> Run` (the run of `M` as the store holds it; `.status`), `lease_rows(w) -> list[tuple]`, `INTEGRATED_BRANCH`.
  - From `tests.modules.runs.application.wired`: `TASK_PHASES`, `CardSeed(title, parent=None, blocked_by=(), status=None)`, `git(repository, *args) -> str`, `rechained(w, title, *blockers) -> None`, `Wired.statuses() -> dict[str, str]`, `Wired.replans(pause) -> ReplanService` (pause: `async (seconds: float) -> None`), `Wired.ids: dict[str, str]`, `Wired.fakes.launcher.agent`.
  - From `tests.modules.runs.graph_works`: `Killed` (a `BaseException`).
  - From `tests.fakes.edges`: `REPO`.
  - From `unlit.modules.runs.application.services.replan_service`: `BOARD_WAIT_POLLS` (30).
  - From this file: `run_milestone(w, supervisors=None, *, replans="wired", **overrides) -> dict`, `resume_milestone(w, supervisors=None, *, run=None, replans="wired", **overrides) -> dict`, `noticed(w, code) -> list[dict]`, `driven(w) -> list[tuple[str, str]]`.
  - From `unlit.modules.runs.domain.errors`: `CardShapeError` (a `ValueError`), added by Step 1.
- Produces (used only by this card's tests):
  - `put_before_a1_while_it_is_built(w: Wired) -> None`
  - `built_work_refusal(w: Wired) -> str`

- [ ] **Step 1: Import `CardShapeError`**

Replace l.79:

```python
from unlit.modules.runs.domain.errors import CheckpointMismatchError, WorkflowStepError
```

with:

```python
from unlit.modules.runs.domain.errors import CardShapeError, CheckpointMismatchError, WorkflowStepError
```

- [ ] **Step 2: Append the two helpers**

Append after the last line of the file (two blank lines before):

```python
def put_before_a1_while_it_is_built(w: Wired) -> None:
    """From now on `w` launches an agent that, while `a1`'s `implement` runs, adds `a0` under `A` and chains `a1` after
    it."""

    def put_before_a1() -> None:
        joined(w, CardSeed("a0", parent="A"))
        rechained(w, "a1", "a0")

    playing(w, calls={("a1", "implement"): put_before_a1})


def built_work_refusal(w: Wired) -> str:
    """The refusal text of a plan in which the open `a0` stands before the built `a1`."""
    return (
        f"CardShapeError: built work: card {w.ids['a0']} is open and stands before card {w.ids['a1']}, which this run "
        "already built; set it done again, or move it after the built cards"
    )
```

- [ ] **Step 3: Write test 1, killed while it waits for the board**

Append after the helpers:

```python
def test_a_run_killed_while_it_waits_for_the_board_resumes_from_the_board():
    w = a_board(a_story("A", "a1", "a2"))
    waited: list[float] = []

    async def killing(seconds: float) -> None:
        waited.append(seconds)
        raise Killed()

    put_before_a1_while_it_is_built(w)

    with pytest.raises(Killed):
        run_milestone(w, replans=w.replans(killing))

    refusal = built_work_refusal(w)
    assert waited == [60.0]
    assert (run_rows(w), stored(w).status, lease_rows(w)) == (["started"], "started", [])
    assert [notice["text"] for notice in noticed(w, "board_change_refused")] == [refusal]
    assert noticed(w, "board_replan") == []
    assert launched(w) == ["a1"]

    rechained(w, "a1")
    rechained(w, "a0", "a1")
    rechained(w, "a2", "a0")
    report = resume_milestone(w)

    titles = ("a1", "a0", "a2")
    assert (report["done"], report["resumed"], run_rows(w)) == (True, True, ["started", "started", "done"])
    assert report["completed"] == [w.ids["a0"], w.ids["a2"]]
    assert launched(w) == list(titles)
    assert [phases(w).count((title, phase)) for title in titles for phase in TASK_PHASES] == [1] * (len(titles) * len(TASK_PHASES))
    assert driven(w) == [("a1", "main"), ("a0", branch(w, "a1")), ("a2", branch(w, "a0"))]
    assert lease_rows(w) == []
    assert [notice["text"] for notice in noticed(w, "board_change_refused")] == [refusal]
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "a2"), INTEGRATED_BRANCH) == ""
    assert report["integrated"]["merged"] == [w.ids["A"]]
```

If ruff reports the `phases` line over 140 characters, wrap the comparison as:

```python
    assert [phases(w).count((title, phase)) for title in titles for phase in TASK_PHASES] == (
        [1] * (len(titles) * len(TASK_PHASES))
    )
```

- [ ] **Step 4: Run test 1**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k test_a_run_killed_while_it_waits_for_the_board_resumes_from_the_board`
Expected: PASS (1 passed). The spec's trial passed this shape at `6326831a`. If it fails, stop and report the test and the failing assertion (for an unscripted wait, the `board_change_refused` text the wired pause names); do not edit `unlit/`.

- [ ] **Step 5: Write test 2, killed right after a replan recorded its plan**

Append after test 1. The effect at `a1`'s `implement` adds `b2` under the finished `B`, then puts a call that kills the process at `b2`'s first phase into the agent's own `calls` (keyed by card id, since `b2` did not exist when `playing` was called). Before the resume the test takes that call out again, so the resume's launch of `b2` is not killed.

```python
def test_a_run_killed_right_after_a_replan_recorded_its_plan_resumes_and_builds_the_added_card():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", done=["B", "b1"]))
    finished(w, "b1")

    def killed() -> None:
        raise Killed()

    def added_under_b() -> None:
        joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))
        agent = w.fakes.launcher.agent
        assert isinstance(agent, CallingAgent)
        agent.calls[(w.ids["b2"], "explore")] = killed

    playing(w, calls={("a1", "implement"): added_under_b})

    with pytest.raises(Killed):
        run_milestone(w)

    replanned = [([w.ids["b2"]], [])]
    assert (run_rows(w), stored(w).status, lease_rows(w)) == (["started"], "started", [])
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == replanned
    assert launched(w) == ["a1"]
    assert (w.statuses()["B"], w.statuses()["b2"]) == ("in_progress", "todo")

    agent = w.fakes.launcher.agent
    assert isinstance(agent, CallingAgent)
    agent.calls.pop((w.ids["b2"], "explore"))
    report = resume_milestone(w)

    titles = ("a1", "b2")
    assert (report["done"], report["resumed"], run_rows(w)) == (True, True, ["started", "started", "done"])
    assert report["completed"] == [w.ids["b2"]]
    assert launched(w) == list(titles)
    assert [phases(w).count((title, phase)) for title in titles for phase in TASK_PHASES] == [1] * (len(titles) * len(TASK_PHASES))
    assert driven(w) == [("a1", "main"), ("b2", branch(w, "b1"))]
    assert (w.statuses()["b2"], w.statuses()["B"]) == ("done", "done")
    assert lease_rows(w) == []
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == replanned
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "b2"), INTEGRATED_BRANCH) == ""
    assert report["integrated"]["merged"] == [w.ids["A"], w.ids["B"]]
```

(Wrap the `phases` line the same way as in Step 3 if ruff says it is too long.)

- [ ] **Step 6: Run test 2**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k test_a_run_killed_right_after_a_replan_recorded_its_plan_resumes_and_builds_the_added_card`
Expected: PASS (1 passed). If it fails, stop and report the test and the failing assertion; do not edit `unlit/`.

- [ ] **Step 7: Write test 3, a refused board nobody fixed**

Append after test 2. Both lives run with a pause that only records the wait, so the first life waits `BOARD_WAIT_POLLS - 1` times and escalates; the resume reads the same board and is refused at its first plan.

```python
def test_a_resume_after_a_refused_board_that_nobody_fixed_refuses_with_the_same_text():
    w = a_board(a_story("A", "a1", "a2"))
    waited: list[float] = []

    async def pause(seconds: float) -> None:
        waited.append(seconds)

    put_before_a1_while_it_is_built(w)

    first = run_milestone(w, replans=w.replans(pause))

    refusal = built_work_refusal(w)
    assert (first["escalated"], first["phase"], first["detail"]) == (True, "replan", refusal)
    assert run_rows(w) == ["started", "escalated"]
    assert waited == [60.0] * (BOARD_WAIT_POLLS - 1)

    with pytest.raises(CardShapeError) as refused_again:
        resume_milestone(w, replans=w.replans(pause))

    assert f"CardShapeError: {refused_again.value}" == first["detail"]
    assert waited == [60.0] * (BOARD_WAIT_POLLS - 1)
    assert (run_rows(w), stored(w).status, lease_rows(w)) == (["started", "escalated"], "escalated", [])
    assert [notice["text"] for notice in noticed(w, "board_change_refused")] == [refusal]
    assert launched(w) == ["a1"]
```

- [ ] **Step 8: Run test 3**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k test_a_resume_after_a_refused_board_that_nobody_fixed_refuses_with_the_same_text`
Expected: PASS (1 passed). If it fails, stop and report the test and the failing assertion; do not edit `unlit/`.

- [ ] **Step 9: Run the whole test file**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py`
Expected: PASS, every test of the file, the three new ones included. If an existing test fails, stop and report it.

- [ ] **Step 10: Lint, architecture and size**

Run: `uv run ruff check` — Expected: `All checks passed!` (fix only line length, import order or formatting in the new lines; never add a `# noqa`).
Run: `uv run xarch check --strict` — Expected: no violations. Never loosen a guard. If `no-duplicates` names lines of the new tests, factor only the named lines into a public helper of this file reached by both tests, with a contract-only docstring; never edit an existing test and never loosen the guard.
Run: `git diff -M --numstat` — Expected: one file, `tests/modules/runs/application/services/test_milestone_run_service.py`, about 110 to 120 added lines and 1 deleted (the import line); well under 400.
Run: `git diff -U0 tests/modules/runs/application/services/test_milestone_run_service.py | grep -n "^+.*#"` — Expected: no output (no `#` comment among the new lines).

- [ ] **Step 11: Commit**

```bash
git add tests/modules/runs/application/services/test_milestone_run_service.py
git commit -m "test(runs): a run killed in the board wait or after a replan resumes, and an unfixed board refuses the resume

Plan-Hash: <the Plan-Hash of this card's docs commit>"
```

The commit message carries the `Plan-Hash` trailer of the docs commit that added this spec and plan: read it with `git log -1 --format=%B -- docs/superpowers/plans/6-6-tests-a-run-killed-22c7eea5.md` and copy its `Plan-Hash:` line.

---

## Self-review against the spec

- §1: three tests with the exact names, in the given order, appended after `test_a_card_whose_done_mark_was_missed_is_built_once`; the two helpers just before the first; no file of `unlit/` changes: Steps 2, 3, 5, 7.
- §3: boards (tests 1, 3 one story `A` with `a1`, `a2`; test 2 `A` (`a1`) and finished `B` (`b1`) with `finished(w, "b1")`); effects only `joined` and `rechained`; kill by `raise Killed()` from the pause (test 1) or an agent call (test 2), caught with `pytest.raises(Killed)`; `b2`'s call put into the `CallingAgent`'s `calls` at `(w.ids["b2"], "explore")` and popped before the resume; `playing` once per test; test 1 first life `w.replans(killing)`, its resume and test 2 wired; test 3 both lives `w.replans(pause)`: Steps 3, 5, 7.
- §4.1: `waited == [60.0]`; rows, status, leases after the kill; one refusal notice, no replan notice; `launched == ["a1"]`; the fix by three `rechained`; the resume's done, resumed, rows, completed, launches, once each over `("a1", "a0", "a2")`, `driven`, no lease, still one refusal, `a2` integrated, merged `[A]`: Step 3.
- §4.2: rows, status, leases after the kill; one replan `([b2], [])`; `launched == ["a1"]`; `B` `in_progress`, `b2` `todo`; the pop; done, resumed, rows, completed `[b2]`, launches, once each over `("a1", "b2")`, `driven`, statuses, the same replan notice, `b2` integrated, merged `[A, B]`: Step 5.
- §4.3: escalated, phase `replan`, detail the refusal; rows; `waited == [60.0] * (BOARD_WAIT_POLLS - 1)`; the resume raises `CardShapeError` with the same text; `waited` unchanged; rows, status `escalated`, no lease; one refusal notice; `launched == ["a1"]`; `CardShapeError` on the existing errors import line: Steps 1, 7.
- §5 error paths: the wired pause fails an unscripted wait (test 1's resume, test 2); "once each" fails a second build; the lease and row assertions fail a bad kill; stop-and-report in Steps 4, 6, 8, 9.
- §6 helpers: names, signatures, bodies and docstrings as the spec gives them; the existing test keeps its copies: Step 2.
- §7 tier: service tier, the one file: Task 1 Files.
- §8 out of scope untouched.
- §9 size: about 115 lines; Step 10 checks it.
- Review Focus: item 2 adds `lease_rows(w) == []` after test 2's resume (Step 5); items 1, 3, 4, 5 are pinned by the spec's own assertions (Steps 3, 5, 7).
- Placeholder scan: the only `<...>` is the `Plan-Hash` value, which the docs commit creates after this plan; Step 11 says where to read it.
- Names and signatures match the file: `run_milestone`, `resume_milestone`, `noticed`, `driven`, `w.replans`, `rechained`, `joined`, `finished`, `playing`, `CallingAgent`, `launched`, `phases`, `branch`, `run_rows`, `stored`, `lease_rows`, `CardSeed`, `git`, `REPO`, `INTEGRATED_BRANCH`, `TASK_PHASES`, `BOARD_WAIT_POLLS`, `Killed`, `CardShapeError`.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text ee8a1486 -->
