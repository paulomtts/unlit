# 6.4 tests: finished cards a run cannot trust — design spec

Card `c4a955c7` (plan card 6.4 of `docs/superpowers/plans/2026-12-28-live-board-3.md` on the local branch
`docs/live-board-3-spec`). Kind: behavior, tests only. Plan-Key `live-board-3/done-cards`. Estimate about 170 counted
lines; the shapes below need about 90. After card 6.3 (`05bde8c3`, merged at `58f24401`: its four tests are at the end
of the test file).

## 1. Goal

No run stacks a card on a finished card whose branch does not hold the work before it. Over a whole milestone run,
wired as `bootstrap/` wires it, three tests prove that:

1. a card set `done` while the milestone ran, whose branch was cut from `main` and so does not hold the card before it,
   makes every read of the board refused; the run starts nothing on it and ends `escalated` in phase `replan`, and the
   detail names the branch to merge;
2. a card set `done` while the milestone ran, whose branch was cut from the branch of the card before it, is taken as a
   link: one replan, no refusal, the card is never launched, and its branch is in the integration;
3. a card set `done` by hand, with no branch, is refused until it is canceled and the next card is blocked by the one
   before it; then the run goes on and ends `done`.

The tests, appended at the end of `tests/modules/runs/application/services/test_milestone_run_service.py`, after
`test_a_new_card_put_before_the_card_in_hand_is_refused_until_it_is_moved_after_it`:

1. `test_a_card_built_on_main_by_another_run_while_the_milestone_ran_ends_it_escalated_and_starts_nothing_on_it`
2. `test_a_card_added_and_built_by_another_run_between_two_picks_is_integrated`
3. `test_a_card_set_done_by_hand_is_refused_until_it_is_canceled_and_the_next_one_re_chained`

and one helper in the same file (section 6). No file of `unlit/` changes. No other file changes.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| `R-ADD`: a subtask added to a running milestone is run by the same run once the cards in hand have ended. A card added and already finished is planned too, as a link. | design §2 l.209 |
| `R-LINK`: a finished card this run did not build must be a real link, or the plan is refused. | design §2 l.220 |
| The replan calls the safe resume's plan; step 6: `StoryCensusService.unlinked(root, links_to_check(plan, recorded), ...)`, then `before_finished(plan)`: `CardShapeError("stack: ...")`; read-only git. | design §3.1 l.251-252 |
| D11, D12: built work stays where it was built; a finished card must be a real link; nothing to build (section 3.1, steps 5 and 6). | design D11, D12 l.419-421 |
| §9 rows "Set a card that has not started `done` by hand" (**refused** unless its branch exists and holds the card before it; cancel it to skip it), "Cancel a card in the middle of a chain" (the run waits until the next card is blocked by the one before, then builds it on the card before), "Add a subtask and forget to chain it" (after 30 minutes it ends `escalated`). | design §9 l.808, l.801, l.796 |
| The refusal texts, `StoryCensusService._unlinked_text`: a link whose branch exists and does not hold the branch of the nearest earlier card that has one: `branch <b> of done card <id>, which this run did not build, does not hold <before>, the branch of the card before it; merge <before> into <b>, or cancel card <id>`; a `needed` link whose branch does not exist: `card <id> is done, this run did not build it, and its branch <b> does not exist; cancel the card to leave it out of the stack`. | `unlit/modules/runs/application/services/story_census_service.py:115-139` |
| A link is `needed` when its next subtask in the story is not finished, or when it is the last subtask of its story and the run recorded that story. | `unlit/modules/runs/application/logic/stack_links.py:5-20` |
| A refused read waits 60 s and reads again; after `BOARD_WAIT_POLLS` (30) refused reads with the same text the run ends `escalated`, so the pause is awaited `BOARD_WAIT_POLLS - 1` times. | `unlit/modules/runs/application/services/replan_service.py:47`, design D4 |
| `board_replan` carries `added` and `removed` of `plan_changes`: `added` holds only *remaining* subtasks of the new plan, so a card added already `done` is not in it. | `unlit/modules/runs/application/logic/pending_work.py:42-57` |
| Card rules: tests only; no `#` comments; docstrings state the contract only; real code wired as `bootstrap/` wires it, only edges faked, `git` real in the sandbox repository; nothing added to `tests/fakes/`; no sleep, no wall clock; never loosen or edit an existing assertion; stop above 400 changed lines; a failing test is a defect of an earlier card: stop and report it, do not edit `unlit/`. | card description, "Rules", "Safety", "Stop" |

Where the card differs from the plan or the design, the card is right.

## 3. How every test steers the run

- The board is `a_board(a_story(...))` of `tests/modules/runs/application/services/milestone_program.py`; one story
  `A`, its subtasks chained in order.
- A board change in the middle of a run is made from inside an agent's phase: `playing(w, calls={(title, phase):
  effect})`. The effect runs on that lane's thread before the agent answers. Every key names a title `w.ids` holds when
  `playing` is called. Effects use only `joined` (milestone program), `marked`, `rechained`
  (`tests/modules/runs/application/wired.py`) and the new helper `cut` (section 6). Every test has one lane at a time
  (one story), so one card at a time changes the board; no `Held` or event is needed.
- Tests 1 and 2 change the board in `("a2", "review")`, not `"implement"`: the scripted agent commits the implement
  work after the call of the implement phase, so only at review does `branch(w, "a2")` hold its final tip. A branch cut
  from it at implement time would not hold that tip.
- A finished card's branch is made with `cut(w, title, start)`: a commit on top of `start`, made with git plumbing
  (`commit-tree`, `branch`), with no checkout, so the working directory of `REPO` is not touched while the run uses its
  worktrees.
- Test 1 and test 3 run `run_milestone(w, replans=w.replans(pause))` with a local pause. Test 2 runs `run_milestone(w)`:
  the wired replan, whose pause fails the test if the run ever waits.
- All three shapes were tried against the code at `58f24401` in a throw-away file that was deleted again; each passed
  with the expectations below. The first run of each test in the plan is therefore expected to pass.

## 4. Observable behavior the tests pin

Read after `report = run_milestone(...)`. "Notices of code X" means `noticed(w, "X")` (payloads of `warning` events
whose `code` is X, oldest first). "In the integration" means
`git(REPO, "merge-base", "--is-ancestor", branch(w, title), INTEGRATED_BRANCH) == ""`.

### 4.1 Test 1: a card cut from `main` while the milestone ran (`R-LINK`, `R-ADD`)

- Board: `a_board(a_story("A", "a1", "a2"))`.
- Effect on `("a2", "review")`, in this order: `joined(w, CardSeed("a3", parent="A", blocked_by=["a2"],
  status="done"), CardSeed("a4", parent="A", blocked_by=["a3"]))`, then `cut(w, "a3", "main")`. `a3` is `done`, its
  branch exists and does not hold `branch(w, "a2")`; `a4` is open after it, so `a3` is a needed link.
- Pause: a local `async def pause(seconds: float) -> None` that only appends `seconds` to `waited`.
- Expected:
  - The refusal text is `refusal = f"CardShapeError: stack: branch {branch(w, 'a3')} of done card {w.ids['a3']}, which
    this run did not build, does not hold {branch(w, 'a2')}, the branch of the card before it; merge {branch(w, 'a2')}
    into {branch(w, 'a3')}, or cancel card {w.ids['a3']}"`.
  - `(report["escalated"], report["phase"], report["story"], report["files"], report["detail"]) == (True, "replan",
    None, [], refusal)`; `"done" not in report`.
  - `report["completed"] == [w.ids["a1"], w.ids["a2"]]`.
  - `run_rows(w) == ["started", "escalated"]`.
  - `waited == [60.0] * (BOARD_WAIT_POLLS - 1)`; `BOARD_WAIT_POLLS` imported from
    `unlit.modules.runs.application.services.replan_service`.
  - Notices of code `board_change_refused`, as `text`: `[refusal]` (told once). Notices of code `board_replan`: `[]`.
  - Nothing started on `a3` or `a4`: `launched(w) == ["a1", "a2"]`, `phases(w).count(("a4", "implement")) == 0`,
    `git(REPO, "branch", "--list", branch(w, "a4")) == ""`.
  - No integration: `merged_into_the_integration(w) == []` and `git(REPO, "branch", "--list", INTEGRATED_BRANCH) == ""`.
  - `(w.statuses()["a3"], w.statuses()["a4"]) == ("done", "todo")`.

### 4.2 Test 2: a card cut from the branch before it, between two picks (`R-ADD`, `R-LINK`)

- Board: `a_board(a_story("A", "a1", "a2"))`.
- Effect on `("a2", "review")`, in this order: `joined(w, CardSeed("a3", parent="A", blocked_by=["a2"],
  status="done"))`, then `cut(w, "a3", branch(w, "a2"))`. No other edit.
- Expected:
  - `(report["done"], run_rows(w)) == (True, ["started", "done"])`.
  - Notices of code `board_replan`, as `(added, removed)`: `[([], [])]`: one replan, and a card added already `done`
    is no remaining card (section 2, `plan_changes`). Notices of code `board_change_refused`: `[]`.
  - `a3` is never launched: `launched(w) == ["a1", "a2"]` and `phases(w).count(("a3", "implement")) == 0`;
    `driven(w) == [("a1", "main"), ("a2", branch(w, "a1"))]`.
  - `w.statuses()["a3"] == "done"`, `w.statuses()["A"] == "done"`.
  - `a3` in the integration; `report["integrated"]["merged"] == [w.ids["A"]]`.

### 4.3 Test 3: a card set `done` by hand, canceled and re-chained (`R-LINK`)

- Board: `a_board(a_story("A", "a1", "a2", "a3"))`.
- Effect on `("a1", "implement")`: `marked(w, "a2", "done")`. `a2` has no branch and `a3` is open after it, so `a2` is
  a needed link with no branch.
- Pause: a local `async def pause(seconds: float) -> None` that appends `seconds` to `waited`; on its first call only,
  `marked(w, "a2", "canceled")`, then `rechained(w, "a3", "a1")`, in that order. Passed as `replans=w.replans(pause)`.
- Expected:
  - `(report["done"], run_rows(w), waited) == (True, ["started", "done"], [60.0])`: the run waited exactly once.
  - Notices of code `board_change_refused`, as `text`: `[f"CardShapeError: stack: card {w.ids['a2']} is done, this run
    did not build it, and its branch {branch(w, 'a2')} does not exist; cancel the card to leave it out of the
    stack"]`.
  - The card in hand is built once: `[phases(w).count(("a1", phase)) for phase in TASK_PHASES] == [1] *
    len(TASK_PHASES)`.
  - `launched(w) == ["a1", "a3"]` and `driven(w) == [("a1", "main"), ("a3", branch(w, "a1"))]`: nothing started while
    the board was refused, and the re-chained card is stacked on the card before.
  - Notices of code `board_replan`, as `(added, removed)`: `[([], [w.ids["a2"]])]` (the refused read is no replan).
  - `w.statuses()["a2"] == "canceled"`, `git(REPO, "branch", "--list", branch(w, "a2")) == ""`.
  - `a3` in the integration; `report["integrated"]["merged"] == [w.ids["A"]]`.

### 4.4 Error paths

- Test 1: the `stack:` refusal of a branch that does not hold the card before it, every read refused with one text,
  told once, `BOARD_WAIT_POLLS - 1` waits, then the escalation in phase `replan` with no integration.
- Test 3: the `stack:` refusal of a needed link with no branch, one wait, the board read again after the fix.
- Test 2 has none: a refusal fails it through the wired pause, naming the last `board_change_refused` text, which is a
  defect of an earlier card (section 7).

## 5. Tests and their tier

All three are in the tier `tests/modules/runs/application/services/`: the behaviour spans a whole milestone run (lanes,
read-again after a lane ended, replan through the safe resume's plan, link check in real git, wait for a refused board,
escalation, integration), so it needs `MilestoneRunService` with the real engine and the real replan wired as
`bootstrap/` wires them; only the agent process, clock, sleep and random ids are faked, and `git` is real in the
sandbox. The rules are pinned lower already (`stack_links` logic tests, `StoryCensusService.unlinked` tests, the
engine's escalation after `BOARD_WAIT_POLLS` refused reads in `test_milestone_engine_service.py`); only this tier shows
them end to end through the run's report, the run rows and the integration branch.

| Test | Tier | Why |
|---|---|---|
| `test_a_card_built_on_main_by_another_run_while_the_milestone_ran_ends_it_escalated_and_starts_nothing_on_it` | services (`test_milestone_run_service.py`) | `R-LINK` over a whole run: a finished card added mid-run with an untrusted branch is never stacked on; the run escalates in `replan`, integrates nothing and its detail says what to merge |
| `test_a_card_added_and_built_by_another_run_between_two_picks_is_integrated` | services | `R-ADD` for a card added already finished: it is a link, never built, and its real branch lands in the integration |
| `test_a_card_set_done_by_hand_is_refused_until_it_is_canceled_and_the_next_one_re_chained` | services | `R-LINK` for a card set `done` with no branch: refused with the cancel text, waited for, and after the cancel and re-chain the next card is built on the card before |

## 6. Handed to the planner

- One task, one file: `tests/modules/runs/application/services/test_milestone_run_service.py`, the helper and the
  three tests at its end.
- One new public helper in that file, used by tests 1 and 2, with a contract-only docstring:

  ```python
  def cut(w: Wired, title: str, start: str) -> None:
      """The branch of the subtask `title` made, pointing at one new commit whose parent is `start` and whose tree is
      `start`'s; the working directory of `REPO` is not touched."""
      tree = git(REPO, "rev-parse", f"{start}^{{tree}}").strip()
      commit = git(REPO, "commit-tree", tree, "-p", start, "-m", f"finish {title}").strip()
      git(REPO, "branch", branch(w, title), commit)
  ```

  `git` of `wired.py` returns stdout unstripped; the `.strip()` calls are needed (the try without them failed).
- New imports: `merged_into_the_integration` is already imported from the milestone program; add
  `BOARD_WAIT_POLLS` to the import from `unlit.modules.runs.application.services.replan_service` (the file already
  imports `ReplanService` from it). Everything else is already imported: `a_board`, `a_story`, `joined`, `playing`,
  `launched`, `phases`, `branch`, `run_rows`, `INTEGRATED_BRANCH`, `REPO`, `TASK_PHASES`, `CardSeed`, `git`, `marked`,
  `rechained`, `Wired`; in the file itself `run_milestone`, `driven`, `noticed`.
- The pauses are local closures over `waited`; nothing is imported from another test module.
- Model to copy: `test_a_new_card_put_before_the_card_in_hand_is_refused_until_it_is_moved_after_it` (end of the file)
  for the pause and style.
- Steps run only `uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py` (or with `-k`
  on the three names), `uv run ruff check`, `uv run xarch check --strict`; never the whole suite.
- Tests are written against code that exists, so their first run is expected to pass; no step edits `unlit/`.

## 7. Stop conditions

- Any of the three tests fails: a defect of an earlier card. Stop, report the test and the failing assertion (for a
  wait, the `board_change_refused` text), and do not edit `unlit/`.
- An existing test of the file fails: stop and report it.
- `git diff -M --numstat` shows more than 400 changed lines (plans and specs not counted): stop, and say where it would
  split (tests 1 and 2 with `cut` on one card, test 3 on another).
- A test seems to need a new fake, stored field, event kind, run status, command, option or exit code: stop and say so.

## 8. Out of scope

- Cards added under a finished story, a card put before the card in hand (card 6.3, done); behaviours 1 to 4 (cards
  6.1, 6.2, done).
- Built cards set back to `todo`, planned twice, and marks the board missed (card 6.5).
- A finished card whose branch exists only on `origin`, a finished card that is the last of a story the run did not
  record (not needed), a `--card` run that builds a card while the milestone runs (`ClaimedError`, §9 l.817-818), a
  fault outside the touched stories (`board_fault_known`, `R-KNOWN`): pinned at lower tiers or by other cards.
- The wording of the `board_replan` sentence for a card added already `done` ("0 cards joined"): pinned as it is by
  `plan_changes`' contract; not changed here.
- The comment the escalation puts on the milestone card: pinned by the engine tests; test 1 pins only the report, rows,
  notices and git.
- Any edit of `unlit/`, `tests/fakes/`, `milestone_program.py`, `wired.py`, `architecture/`, `tests/architecture/`,
  `ruff.toml`, `tests/recordings/`, `pyproject.toml`, `uv.lock`.
- The README and ADR (`R-DOCS`).


# 6.4 tests: finished cards a run cannot trust — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Three milestone-run tests that prove no run stacks a card on a finished card whose branch does not hold the work before it: a finished card cut from `main` escalates the run, one cut from the branch before it is integrated as a link, and one set `done` by hand with no branch is refused until canceled and re-chained.

**Architecture:** Tests only. One helper `cut` and three tests are appended at the end of `tests/modules/runs/application/services/test_milestone_run_service.py`, after `test_a_new_card_put_before_the_card_in_hand_is_refused_until_it_is_moved_after_it` (the file's last line, l.1289). Each test builds a board with `a_board`/`a_story`, changes the board from inside an agent's phase with `playing(w, calls=...)`, runs the whole milestone with `run_milestone`, and reads the report, the run rows, the launches, the stored bases, the `warning` notices, the board statuses and the git branches. The only import change adds `BOARD_WAIT_POLLS` to the existing `replan_service` import. No file of `unlit/` changes.

**Tech Stack:** Python 3, pytest (`pytest-xdist`), real `git` in the sandbox, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/6-4-tests-finished-c4a955c7.md` (prepended above).

## Global Constraints

- Tests only: no file of `unlit/` changes; no other file than `tests/modules/runs/application/services/test_milestone_run_service.py` changes.
- No `#` comments in `unlit/` or `tests/` (tool directives stay); the `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only.
- Real code wired as `bootstrap/` wires it, only edges faked; nothing added to `tests/fakes/`; nothing imported from another test module.
- No sleep, no wall clock; the pauses of tests 1 and 3 never sleep.
- Never loosen or edit an existing assertion, test, guard or gate.
- Stop above 400 changed lines (`git diff -M --numstat`, plans and specs not counted).
- A failing test is a defect of an earlier card: stop and report it (for a wait, the `board_change_refused` text); do not edit `unlit/`.
- Steps run only this file's tests (`uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py`, or `-k` on the three names), `uv run ruff check`, `uv run xarch check --strict`; never the whole suite. Wrap pytest in `timeout 900`.
- Line length is 140 (`ruff.toml`).

## Review Focus

1. A finished card whose branch does not hold the card before it must never be built on, not even after the escalation: test 1 pins `launched(w) == ["a1", "a2"]`, no `a4` implement phase and no `a4` branch.
2. An escalated run must not leave a half-made integration behind: test 1 pins `merged_into_the_integration(w) == []` and no `INTEGRATED_BRANCH`.
3. The refusal must be told once, not on each of the 30 reads, and the run must wait exactly `BOARD_WAIT_POLLS - 1` times before it gives up: test 1 pins one `board_change_refused` notice and `waited == [60.0] * (BOARD_WAIT_POLLS - 1)`.
4. A card finished by another run must not be launched again by this run, yet its work must land: test 2 pins no `a3` launch and `a3`'s branch in the integration; `cut` makes that branch without touching the working directory of `REPO`.
5. A canceled card set `done` by hand must leave no branch, and the card in hand must not be rebuilt while the board was refused: test 3 pins no `a2` branch and every phase of `a1` once.

---

### Task 1: The helper `cut` and three tests of finished cards a run cannot trust

**Files:**
- Modify: `tests/modules/runs/application/services/test_milestone_run_service.py:70` (the import `from unlit.modules.runs.application.services.replan_service import ReplanService`)
- Modify: `tests/modules/runs/application/services/test_milestone_run_service.py` (append after the last line, l.1289, the end of `test_a_new_card_put_before_the_card_in_hand_is_refused_until_it_is_moved_after_it`)

**Interfaces:**
- Consumes (all exist and are already imported in the file, except `BOARD_WAIT_POLLS`):
  - From `tests.modules.runs.application.services.milestone_program`: `a_board(*stories) -> Wired`, `a_story(title, *subtasks, blocked_by=(), done=()) -> list[CardSeed]`, `joined(w, *seeds) -> None`, `playing(w, plays=None, calls=None) -> None`, `launched(w) -> list[str]`, `phases(w) -> list[tuple[str, str]]`, `branch(w, title) -> str`, `run_rows(w) -> list[str]`, `merged_into_the_integration(w) -> list[str]`, `INTEGRATED_BRANCH`.
  - From `tests.modules.runs.application.wired`: `TASK_PHASES`, `CardSeed(title, parent=None, blocked_by=(), status=None)`, `git(repository, *args) -> str` (stdout, not stripped), `marked(w, title, status) -> None`, `rechained(w, title, *blockers) -> None`, `Wired.statuses() -> dict[str, str]` (title to status), `Wired.replans(pause) -> ReplanService`, `Wired.ids: dict[str, str]`.
  - From `tests.fakes.edges`: `REPO`.
  - From `unlit.modules.runs.application.services.replan_service`: `BOARD_WAIT_POLLS: int` (30), added to the existing import.
  - In the test file itself: `run_milestone(w, supervisors=None, *, replans="wired", **overrides) -> dict[str, Any]`, `driven(w) -> list[tuple[str, str]]`, `noticed(w, code) -> list[dict[str, Any]]`.
- Produces: `cut(w: Wired, title: str, start: str) -> None` and three test functions; nothing later tasks rely on.

- [ ] **Step 1: Add `BOARD_WAIT_POLLS` to the import**

In `tests/modules/runs/application/services/test_milestone_run_service.py`, replace the line

```python
from unlit.modules.runs.application.services.replan_service import ReplanService
```

with

```python
from unlit.modules.runs.application.services.replan_service import BOARD_WAIT_POLLS, ReplanService
```

- [ ] **Step 2: Append the helper `cut`**

Append at the end of the file (two blank lines before it). `.strip()` is needed: `git` returns stdout with its newline.

```python
def cut(w: Wired, title: str, start: str) -> None:
    """The branch of the subtask `title` made, pointing at one new commit whose parent is `start` and whose tree is
    `start`'s; the working directory of `REPO` is not touched."""
    tree = git(REPO, "rev-parse", f"{start}^{{tree}}").strip()
    commit = git(REPO, "commit-tree", tree, "-p", start, "-m", f"finish {title}").strip()
    git(REPO, "branch", branch(w, title), commit)
```

- [ ] **Step 3: Write test 1, a card cut from `main` while the milestone ran**

Append after `cut` (two blank lines before it). The board change is made at `("a2", "review")`, not at implement, so `branch(w, "a2")` already holds its final tip. The order is `joined` first, then `cut`.

```python
def test_a_card_built_on_main_by_another_run_while_the_milestone_ran_ends_it_escalated_and_starts_nothing_on_it():
    w = a_board(a_story("A", "a1", "a2"))
    waited: list[float] = []

    def built_on_main() -> None:
        joined(
            w, CardSeed("a3", parent="A", blocked_by=["a2"], status="done"), CardSeed("a4", parent="A", blocked_by=["a3"]),
        )
        cut(w, "a3", "main")

    async def pause(seconds: float) -> None:
        waited.append(seconds)

    playing(w, calls={("a2", "review"): built_on_main})

    report = run_milestone(w, replans=w.replans(pause))

    refusal = (
        f"CardShapeError: stack: branch {branch(w, 'a3')} of done card {w.ids['a3']}, which this run did not build, "
        f"does not hold {branch(w, 'a2')}, the branch of the card before it; merge {branch(w, 'a2')} into "
        f"{branch(w, 'a3')}, or cancel card {w.ids['a3']}"
    )
    assert (report["escalated"], report["phase"], report["story"], report["files"], report["detail"]) == (
        True, "replan", None, [], refusal,
    )
    assert "done" not in report
    assert report["completed"] == [w.ids["a1"], w.ids["a2"]]
    assert run_rows(w) == ["started", "escalated"]
    assert waited == [60.0] * (BOARD_WAIT_POLLS - 1)
    assert [notice["text"] for notice in noticed(w, "board_change_refused")] == [refusal]
    assert noticed(w, "board_replan") == []
    assert launched(w) == ["a1", "a2"]
    assert phases(w).count(("a4", "implement")) == 0
    assert git(REPO, "branch", "--list", branch(w, "a4")) == ""
    assert merged_into_the_integration(w) == []
    assert git(REPO, "branch", "--list", INTEGRATED_BRANCH) == ""
    assert (w.statuses()["a3"], w.statuses()["a4"]) == ("done", "todo")
```

- [ ] **Step 4: Run test 1**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k test_a_card_built_on_main_by_another_run_while_the_milestone_ran_ends_it_escalated_and_starts_nothing_on_it`
Expected: PASS (1 passed). The code exists already (spec §3: the shape passed at `58f24401`). If it fails, stop and report the test and the failing assertion; do not edit `unlit/`.

- [ ] **Step 5: Write test 2, a card cut from the branch before it**

Append after test 1. It runs on the wired replan, whose pause fails the test if the run ever waits.

```python
def test_a_card_added_and_built_by_another_run_between_two_picks_is_integrated():
    w = a_board(a_story("A", "a1", "a2"))

    def built_on_a2() -> None:
        joined(w, CardSeed("a3", parent="A", blocked_by=["a2"], status="done"))
        cut(w, "a3", branch(w, "a2"))

    playing(w, calls={("a2", "review"): built_on_a2})

    report = run_milestone(w)

    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == [([], [])]
    assert noticed(w, "board_change_refused") == []
    assert launched(w) == ["a1", "a2"]
    assert phases(w).count(("a3", "implement")) == 0
    assert driven(w) == [("a1", "main"), ("a2", branch(w, "a1"))]
    assert (w.statuses()["a3"], w.statuses()["A"]) == ("done", "done")
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "a3"), INTEGRATED_BRANCH) == ""
    assert report["integrated"]["merged"] == [w.ids["A"]]
```

- [ ] **Step 6: Run test 2**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k test_a_card_added_and_built_by_another_run_between_two_picks_is_integrated`
Expected: PASS (1 passed). If it fails, stop and report the test and the failing assertion (for a wait, the `board_change_refused` text the wired pause names); do not edit `unlit/`.

- [ ] **Step 7: Write test 3, a card set `done` by hand, canceled and re-chained**

Append after test 2. The pause fixes the board on its first call only: first `a2` canceled, then `a3` blocked by `a1` alone, in that order.

```python
def test_a_card_set_done_by_hand_is_refused_until_it_is_canceled_and_the_next_one_re_chained():
    w = a_board(a_story("A", "a1", "a2", "a3"))
    waited: list[float] = []

    async def pause(seconds: float) -> None:
        waited.append(seconds)
        if len(waited) == 1:
            marked(w, "a2", "canceled")
            rechained(w, "a3", "a1")

    playing(w, calls={("a1", "implement"): lambda: marked(w, "a2", "done")})

    report = run_milestone(w, replans=w.replans(pause))

    refusal = (
        f"CardShapeError: stack: card {w.ids['a2']} is done, this run did not build it, and its branch "
        f"{branch(w, 'a2')} does not exist; cancel the card to leave it out of the stack"
    )
    assert (report["done"], run_rows(w), waited) == (True, ["started", "done"], [60.0])
    assert [notice["text"] for notice in noticed(w, "board_change_refused")] == [refusal]
    assert [phases(w).count(("a1", phase)) for phase in TASK_PHASES] == [1] * len(TASK_PHASES)
    assert launched(w) == ["a1", "a3"]
    assert driven(w) == [("a1", "main"), ("a3", branch(w, "a1"))]
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == [([], [w.ids["a2"]])]
    assert w.statuses()["a2"] == "canceled"
    assert git(REPO, "branch", "--list", branch(w, "a2")) == ""
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "a3"), INTEGRATED_BRANCH) == ""
    assert report["integrated"]["merged"] == [w.ids["A"]]
```

- [ ] **Step 8: Run test 3**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k test_a_card_set_done_by_hand_is_refused_until_it_is_canceled_and_the_next_one_re_chained`
Expected: PASS (1 passed). If it fails, stop and report the test and the failing assertion; do not edit `unlit/`.

- [ ] **Step 9: Run the whole test file**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py`
Expected: PASS, every test of the file, the three new ones included. If an existing test fails, stop and report it.

- [ ] **Step 10: Lint, architecture and size**

Run: `uv run ruff check` — Expected: `All checks passed!` (fix only line length, import order or formatting in the new lines; never add a `# noqa`).
Run: `uv run xarch check --strict` — Expected: no violations. Never loosen a guard.
Run: `git diff -M --numstat` — Expected: one file, `tests/modules/runs/application/services/test_milestone_run_service.py`, about 90 added lines and 1 deleted (the import line); well under 400. If over 400, stop and say it splits as tests 1 and 2 with `cut` on one card, test 3 on another.
Run: `git diff -U0 tests/modules/runs/application/services/test_milestone_run_service.py | grep -n "^+.*#"` — Expected: no output (no `#` comment among the new lines).

- [ ] **Step 11: Commit**

```bash
git add tests/modules/runs/application/services/test_milestone_run_service.py
git commit -m "test(runs): a finished card a run cannot trust is refused, a real link is integrated

Plan-Hash: <the Plan-Hash of this card's docs commit>"
```

The commit message carries the `Plan-Hash` trailer of the docs commit that added this spec and plan: read it with `git log -1 --format=%B -- docs/superpowers/plans/6-4-tests-finished-c4a955c7.md` and copy its `Plan-Hash:` line.

---

## Self-review against the spec

- §1 three tests with the exact names and one helper, appended at the end of the one file, after the 6.3 test; no file of `unlit/` changes: Steps 2, 3, 5, 7.
- §3 boards with `a_board`/`a_story`, one story `A`; board changes from `playing(w, calls=...)` using only `joined`, `marked`, `rechained`, `cut`; tests 1 and 2 change the board at `("a2", "review")`; tests 1 and 3 on `w.replans(pause)` with a local pause, test 2 on the wired replan: Steps 3, 5, 7.
- §4.1: board, effect order (`joined` of `a3` done and `a4`, then `cut(w, "a3", "main")`), recording pause, exact refusal text, escalated report tuple, `"done" not in report`, `completed`, run rows, `waited == [60.0] * (BOARD_WAIT_POLLS - 1)`, one refusal notice, no replan notice, nothing on `a3`/`a4`, no integration, statuses: Step 3.
- §4.2: effect order (`joined` of `a3` done, then `cut` from `branch(w, "a2")`), `done` and run rows, one `board_replan` `([], [])`, no refusal, `a3` not launched, `driven`, statuses, `a3` in the integration, merged `[A]`: Step 5.
- §4.3: effect `marked(a2, done)` at `("a1", "implement")`; pause cancels `a2` then re-chains `a3` on `a1` on its first call only; `waited == [60.0]`; exact refusal text; `a1` phases once; `launched`, `driven`; one replan `([], [a2])`; `a2` canceled with no branch; `a3` in the integration; merged `[A]`: Step 7.
- §4.4 error paths in tests 1 and 3; test 2 fails through the wired pause on any refusal: Steps 4, 6, 8.
- §6 one task, one file, `cut` with the given docstring and `.strip()` calls, `BOARD_WAIT_POLLS` added to the existing import, pauses local, steps run only this file, ruff and xarch: Steps 1 to 10.
- §7 stop conditions: Steps 4, 6, 8, 9, 10 (the split named in Step 10).
- §8 nothing out of scope is touched.
- Placeholder scan: the only `<...>` is the `Plan-Hash` value, which the docs commit creates after this plan; Step 11 says where to read it.
- Names and signatures match the file: `noticed`, `driven`, `run_milestone`, `w.replans`, `rechained`, `marked`, `joined`, `merged_into_the_integration`, `CardSeed`, `git`, `branch`, `BOARD_WAIT_POLLS`.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text d8a52327 -->
