# Spec

# 3.2 tests: whole runs with a built card set back (plan card 1.2)

Card `e9388053-dac9-467c-9f70-8edf2d53432c`, plan card 1.2 of `docs/superpowers/plans/2026-12-30-small-faults.md`
(section `### Card 1.2:`), parent design `docs/superpowers/specs/2026-12-30-small-faults-design.md` section 3
(lines 56-197: 3.1 at 58-90, 3.2 at 91-124, 3.4 at 143-153, 3.6 at 161-175). Blocked by card 3.1
(`92f59208`, spec `docs/superpowers/specs/3-1-runs-a-plan-that-92f59208.md`), whose code is on this branch. Where this
spec and the plan or the design differ, the card decides; this spec follows the card.

## 1. Goal

Whole milestone runs, wired as `bootstrap/` wires them, show that:

- a plan that would build a **built** card again on a base that does not hold the base its branch was cut from is
  refused, by the replan of a live run and by the resume (design 3.2 F1.1, F1.4, lines 93-97, 112-114);
- a refused plan records nothing (F1.6, line 117);
- the boards that work today go on working: board d and a started card (row s) (F1.2, F1.7, lines 98-99, 118;
  table at 3.1 lines 76-82).

Tests only. No file of `unlit/` changes.

## 2. What the tests observe (the contract of card 3.1)

### 2.1 The text (design 3.4, lines 145-151)

For each refused card, one line:

```
card <id>, which this run already built on branch <branch>, is open again; its branch was cut from <recorded base> and the board now puts it on <plan's base>, which does not hold <recorded base>; set it done again to keep its work and add a new card after it for the change, or put the cards and blockers before it back as they were
```

`<id>` is the card's full id (`w.ids[title]`), `<branch>` is `branch(w, title)`, `<recorded base>` is the base the
card's row held when it was built, `<plan's base>` is the base the new plan gives it. The refusal is
`CardShapeError("built work: " + "; ".join(texts))`.

### 2.2 Where it shows

- **Live run (replan).** One `warning` event with `code == "board_change_refused"` for each distinct refusal text,
  whose `text` is `"CardShapeError: built work: " + <text>`; and one comment on the milestone card `M` (read with
  `posted(w)`, card `w.ids["M"]`) holding the same words. A refused replan reads the board again after each pause;
  a pause that does nothing lets the run end `escalated` after 30 reads; a pause that raises `Killed()` ends the run
  there.
- **Resume.** `w.milestone_runs().run(None, root=REPO, commands=["true"], resume_run_id=run_id(w))` raises
  `CardShapeError` whose `str` is `"built work: " + <text>`.
- **Nothing recorded.** After a refusal the run's row of the card (`stored(w)`, the subtask row with that
  `card_id`) still has the `base_branch` it was built on.

### 2.3 When the run plans again

The run plans again only when the work left to do changed: an added open card or a deleted built one does it;
setting a card back to `todo` or changing an edge alone may not. Every edit below that has neither adds a card
(card text).

## 3. The boards

Each edit is made, through `marked`, `deleted`, `rechained` (`tests/modules/runs/application/wired.py`) and `joined`
(`tests/modules/runs/application/services/milestone_program.py`), inside the agent call of the `implement` phase of
the last named card, by `playing(w, calls={(<card>, "implement"): edit})`. Ways a and b end `escalated` at the review
on the code before 3.1 (card).

| Way | Board (`a_board(...)`) | Edit, during | Refused card | Recorded base | Plan's base |
|---|---|---|---|---|---|
| a | A (`a1`, `a2`); B (`b1`) blocked by A | `b1`: `a2` set `todo`, `a1` deleted, `a3` added after `a2` | `a2` | `branch(a1)` | `main` |
| b | A (`a1`); B (`b1`) blocked by A; C (`c1`) blocked by B | `c1`: `b1` set `todo`, B unblocked from A, `b2` added after `b1` | `b1` | A's tip, `branch(a1)` | `main` |
| c | A (`a1`, `a2`, `a3`); B (`b1`) blocked by A | `b1`: `a2` deleted, `a3` set `todo` and blocked by `a1` | `a3` | `branch(a2)` | `branch(a1)` |
| g | A (`a1`); B (`b1`), no blocker; C (`c1`) blocked by A; D (`d1`) blocked by C | `d1`: B blocked by A, C blocked by B only, `c1` set `todo`, `d2` added after `d1` | `c1` | A's tip, `branch(a1)` | `branch(b1)` |
| d | A (`a1`, `a2`); B (`b1`) blocked by A; C (`c1`) blocked by B | `c1`: `b1` set `todo`, `a3` added after `a2` | none | `branch(a2)` | `branch(a3)` |

"Added after `x`" is `joined(w, CardSeed(<new>, parent=<story>, blocked_by=[x]))`. "Story unblocked from A" /
"blocked by" is `rechained(w, <story>, *<blockers>)`. The recorded base of each refused card is read from the run's
row before the edit takes effect, or, equivalently, is the value in the table: the test asserts the full text built
from the table's values, so a wrong base fails it.

## 4. Behaviour proven, per test

All eight are in the new file `tests/modules/runs/application/services/test_milestone_rebuilt_card.py`, integration
tier (`xarch where`: "test, integration tier", mirrors `application/services/` of module `runs`): they drive the
milestone run use case through the real program as `bootstrap/` wires it, only the edges faked, real `git` in the
sandbox repository `REPO`. That is the tier because the behaviour is a whole run, its replan, its resume and its
records together; no unit of `logic/` shows the warning, the comment or the store rows. The rule itself
(`foreign_cuts`) has its unit tests from card 3.1 and is not tested again here.

The names are the card's. Each test is one Given / When / Then: Given the board and its edit, When the run (and, where
named, the resume) is asked, Then the observations below.

### 4.1 The five refusals (first part of the split)

1. `test_a_built_first_card_set_back_after_the_card_before_it_was_deleted_is_refused_until_it_is_done_again` (way a).
   The replan's pause, on its first call, sets `a2` `done` again (`marked(w, "a2", "done")`).
   Then: exactly one `board_change_refused` warning, its `text` the text of `a2` (2.2); the run ends `done`
   (`report["status"]` or the stored run's status, as the existing milestone tests read it); `a2` was implemented
   exactly once (`phases(w).count(("a2", "implement")) == 1`).
2. `test_a_built_first_card_of_a_story_unblocked_since_is_refused` (way b). The pause raises `Killed()`. Then: one
   `board_change_refused` warning with the text of `b1` (recorded `branch(a1)`, planned `main`), and the comment on `M`
   with the same words.
3. `test_a_built_later_card_set_back_after_the_card_before_it_was_deleted_is_refused` (way c). As 2, card `a3`,
   recorded `branch(a2)`, planned `branch(a1)`.
4. `test_a_built_card_put_after_a_card_that_was_built_elsewhere_is_refused` (way g). As 2, card `c1`, recorded
   `branch(a1)`, planned `branch(b1)`.
5. `test_a_built_card_set_back_while_its_blocker_was_merged_into_the_base_and_archived_is_refused` (design 3.6, first
   bullet, lines 163-165). Board A (`a1`); B (`b1`) blocked by A. The run is paused after `b1` is built and before the
   run ends (a `Steering(w)` whose `supervisors` are given to `w.milestone_runs`, and `steer.stop.request("pause")` in
   a call made after `b1`'s implement, for example in its `review`), so the report says `paused`. Then, as a person:
   A's tip (`branch(w, "a1")`) is merged into `main` in `REPO` (`git(REPO, "merge", ...)` on `main`, `main` checked
   out again afterwards as `finished` leaves it), A is set `archived` (`marked(w, "A", "archived")`), `b1` is set
   `todo`. When: the resume. Then: it raises `CardShapeError` whose text is `built work: ` and the text of `b1`
   (recorded `branch(a1)`, planned `main`). By names the base stands on nothing, so the board is refused although
   the work is in the base.

### 4.2 The resume and the two guards (second part of the split)

6. `test_a_resume_of_the_refused_board_answers_the_same_text_and_records_nothing` (F1.6). Way a, the pause raising
   `Killed()`, so the live run ends at the refusal. When: the resume. Then: it raises `CardShapeError` whose text,
   prefixed with `CardShapeError: `, equals the `text` of the live `board_change_refused` warning; and the stored
   row of `a2` still has `base_branch == branch(w, "a1")`.
7. `test_a_built_card_set_back_while_its_blocker_story_gained_a_card_is_built_again` (way d, guard). Then: the run
   ends `done`; every commit of `git log <branch(a3)>..<branch(b1)>` carries a `Plan-Hash` trailer, and they all carry
   the same one (the run's commits of `b1` only; no commit of another card is between its new base and its branch).
   The range is not empty.
8. `test_a_card_paused_in_hand_goes_on_after_the_card_before_it_was_deleted` (row s, guard). Board A (`a1`, `a2`).
   The run is paused while `a2` is implemented (`Steering(w)`, `steer.stop.request("pause")` in the `("a2",
   "implement")` call), the report says `paused`; then `a1` is deleted. When: the resume (its supervisors need no
   steering). Then: the resume ends `done`.

### 4.3 What proves each test proves something

Tests 7 and 8 pass on the code before 3.1 and after; they are written first and seen to pass. Tests 1-6 pass on this
branch, because 3.1 is in place. To see them prove something, the implementer, once and only locally, removes the
call of `foreign_cuts` in `MilestonePreflightService._plan`
(`unlit/modules/runs/application/services/milestone_preflight_service.py`, the `cuts = foreign_cuts(...)` and the
`raise` after it), runs the new file: tests 1-6 fail (the plan is accepted) and 7 and 8 pass; then puts the call back
exactly as it was (`git diff -- unlit/` empty). This change is never committed.

## 5. How a whole run is made in the file

- From `milestone_program.py`: `PREFIX`, `a_story`, `a_board`, `branch`, `playing`, `joined`, `run_id`, `stored`,
  `written`, `posted`, `phases`, `Steering`. From `tests/modules/runs/application/wired.py` (not in `services/`, as
  the card says; exploration found it one folder up): `CardSeed`, `marked`, `deleted`, `rechained`, `git`. From
  `tests/fakes/edges.py`: `REPO`. From `tests/modules/runs/graph_works.py`: `Killed`. From `unlit/`:
  `CardShapeError` (where 3.1's preflight imports it from).
- No import of `test_milestone_run_service.py` or of any other test file: `xarch check` refuses it. Its
  `run_milestone`, `resume_milestone` and `noticed` are re-made as two or three small helpers of the new file:
  a fresh run of `M` (`w.milestone_runs(supervisors, replans).run(w.ids["M"], root=REPO, base_branch="main",
  branch_prefix=PREFIX, commands=["true"])`), its resume (`.run(None, root=REPO, commands=["true"],
  resume_run_id=run_id(w))`), and the refusal notices (`[each["text"] for each in written(w, "warning") if
  each.get("code") == "board_change_refused"]`). A helper that builds the expected text from (card, branch,
  recorded, planned) is allowed; it builds the text of 2.1 literally, not by calling `foreign_cut_text`, so a change
  of the code's words fails the tests.
- A refused live run is given `replans=w.replans(pause)`, `pause` an `async def` of the seconds. A pause that repairs
  (test 1) calls `marked`; a pause that ends the run raises `Killed()`, and the test catches it with
  `pytest.raises(Killed)` around the run. No pause sleeps.
- Nothing is added to `tests/fakes/` or to `milestone_program.py` or `wired.py`; no existing test is edited.

## 6. Error paths

- A run that hits the refusal and is given a pause that does nothing would end `escalated` after 30 reads; no test
  relies on that, and no test may be left with `unscripted`'s pause on a refused board (it fails the test rather
  than hanging).
- The `Killed()` raised from the pause escapes the run; the test that raised it catches it, so no thread or worktree
  of the run outlives the test beyond what the sandbox cleans.

## 7. Out of scope

- A started card whose text was edited too: it escalates with `SharedStaleBranchError`, as today (design 3.6, line
  166; card).
- A move that was accepted and then moved back (design 3.6, lines 168-169; card).
- Boards e and f (design 3.1 table, lines 79-80): not named by this card.
- The card's own branch deleted by hand, a resumed story run, a card finished on the board, a merged base whose
  blocker was removed (design 3.6): not named by this card.
- The rule, its text and the preflight (card 3.1, done); the README rows and other cards of the milestone
  `small faults` (faults 2-5).
- Any file of `unlit/`, `tests/fakes/`, `tests/recordings/`, `architecture/`, `tests/architecture/`, `ruff.toml`,
  `pyproject.toml`, `uv.lock`.

## 8. Global constraints for the plan

- One new file: `tests/modules/runs/application/services/test_milestone_rebuilt_card.py`. About 230 changed lines;
  stop and say so above 300 (`git diff -M --numstat`), do not work around it. Split, if needed: the five refusals;
  then the resume and the two guards.
- No `#` comments in `tests/`; tool directives stay. Helper docstrings state the contract only.
- No sleep, no wall clock; temporary files only through `tmp_path` and the sandbox of `tests/fakes/edges.py`; never
  touch the real `unlit` data folder, board or `runs.db`; never start, pause, resume, cancel or reset a real run.
- No at sign before a name in a test text or commit message.
- In a step run only: `uv run pytest -q tests/modules/runs/application/services/test_milestone_rebuilt_card.py`,
  `uv run ruff check`, `uv run xarch check --strict`. The verify step runs the gate `uv run pytest -q -n 4`.
- Guards (tests 7, 8) written first and seen to pass.

## 9. Stop and report, do not adapt

- Test 6 finds the row of `a2` changed: a refused plan then records something, and F1.6 of card 3.1 does not hold.
- Any other defect of card 3.1 a test shows: for example a refusal that is not raised, a text that differs from 2.1,
  more than one warning for one text, no comment on `M`, or a guard board refused.
- The card contradicts the code (for example a helper the card names behaves otherwise, or a way does not reach the
  replan because the run does not plan again): stop and say so; do not choose silently.
- A guard of `xarch check --strict` refuses the file and its `fix:` asks for a change outside this card.

---

# 3.2 tests: whole runs with a built card set back, Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One new integration test file whose eight whole milestone runs show that a plan which would build a built
card again on a base that does not hold its recorded base is refused (replan and resume), records nothing, and that
boards d and s still go on.

**Architecture:** Tests only. Each test builds a board with `a_board`, edits it from inside an agent phase with
`playing(w, calls=...)`, and drives `w.milestone_runs(...)` (the program as `bootstrap/` wires it, real `git` in
`REPO`). It reads the store (`written`, `stored`), the board's comments on `M`, and `git log`. No file of `unlit/`
changes.

**Tech Stack:** Python 3, pytest, real `git`, the rigs `tests/modules/runs/application/wired.py` and
`tests/modules/runs/application/services/milestone_program.py`.

**Spec:** `docs/superpowers/specs/3-2-tests-whole-runs-e9388053.md` (copied above).

## Global Constraints

- One new file: `tests/modules/runs/application/services/test_milestone_rebuilt_card.py`. About 230 changed lines;
  stop and say so above 300 (`git diff -M --numstat`). The file in this plan is 218 lines.
- No `#` comments in `tests/`; tool directives stay. Helper docstrings state the contract only.
- No sleep, no wall clock; temporary files only through `tmp_path` and the sandbox of `tests/fakes/edges.py`; never
  touch the real `unlit` data folder, board or `runs.db`; never start, pause, resume, cancel or reset a real run.
- No at sign before a name in a test text or commit message.
- In a step run only: `uv run pytest -q tests/modules/runs/application/services/test_milestone_rebuilt_card.py`,
  `uv run ruff check`, `uv run xarch check --strict`. The verify step runs the gate `uv run pytest -q -n 4`.
- Guards (tests 7, 8) written first and seen to pass.
- Nothing added to `tests/fakes/`, `milestone_program.py` or `wired.py`; no existing test edited; no import of any
  other test file (`test_milestone_run_service.py` included).
- The local removal of the `foreign_cuts` call (spec 4.3) is never committed: `git diff -- unlit/` is empty before
  each commit.

## Two points where the code differs from the spec's wording (found while planning, checked by a trial run)

The planner wrote the whole file once, ran it (8 passed, ruff clean, `xarch check --strict` no violations), ran it
with the `foreign_cuts` call removed (tests 1-6 failed, 7 and 8 passed), and removed the file again. Two things came
out of that, and the plan follows the code on both:

1. **`posted(w)` cannot be used on a board with a deleted card.** `posted` lists the comments of every card in
   `w.ids`; after `deleted(w, "a2")` the board answers `BoardError: no entity with id ...` for that id. So the comment
   on `M` is read with `w.app.ports.runs.board.comment_list(w.ids["M"], repo_dir=REPO)` (helper `told_on_m`), the
   same read `posted` makes, for `M` alone. The comment's body quotes the text on one line `detail: "<text>"`
   (`compose_board_refused` through `render` in `unlit/modules/runs/application/logic/comments.py`), so the test
   compares that line.
2. **Test 5: a pause asked in `b1`'s `review` does not leave `b1` built.** The stop is honoured before `verify`, so
   `b1`'s row is `stopped`, not `done`; `foreign_cuts` judges only rows `done` or `pending` with a phase, and the
   resume then accepts the board (and moves the row to `main`). The spec gives the review only as an example ("for
   example in its `review`"); the plan pauses once `b1` is `done` on the board instead, with
   `DoneClock(w, "b1", lambda: steer.stop.request("pause"))` from `milestone_program.py`, the way
   `run_asked_after_the_last_drive` in `test_milestone_run_service.py` does. The report then says `paused` and `b1`'s
   row is `done` with `base_branch == branch(w, "a1")`.

## Review Focus

- A board with a deleted card: every read of the board's comments must name only cards still on the board
  (`told_on_m` reads `M` alone); a read over `w.ids` raises `BoardError`. Pinned by tests 3 (way c), which reads `M`'s
  comments after `a2` was deleted.
- A paused card whose row is `stopped` is not "built": a test that wants a built card paused must pause after the card
  is `done` (test 5 uses `DoneClock`). Pinned by test 5's refusal: with a pause in `review` it would not raise.
- `Killed` raised from the replan's pause escapes `run`: every test that uses `killing(w)` wraps the run in
  `pytest.raises(Killed)`, so no refused board is left waiting on `unscripted`'s pause. Pinned by tests 2, 3, 4, 6.
- The expected texts are built literally by `rebuilt` (not by `foreign_cut_text`), so a change of the code's words or
  of a recorded or planned base fails the tests. Pinned by tests 1-6 asserting the whole text.
- A refused plan records nothing: the row of `a2` keeps `base_branch == branch(w, "a1")` after the live refusal and the
  refused resume. Pinned by test 6.

---

## File Structure

- Create: `tests/modules/runs/application/services/test_milestone_rebuilt_card.py` — the eight whole-run tests and
  their small helpers (`run_of_m`, `resumed`, `refusals`, `rebuilt`, `told_on_m`, `killing`, `base_of`,
  `deleted_before_a2`, `board_a`). Tier: integration (`xarch where` of the path: "test, integration tier", mirrors
  `application/services/` of module `runs`).

Names it uses, all existing (read them before starting):

- `tests/modules/runs/application/services/milestone_program.py`: `PREFIX` (`"m3"`), `DoneClock(w, title, call)`,
  `Steering(w)` (`.supervisors`, `.stop`), `a_board(*stories) -> Wired`, `a_story(title, *subtasks, blocked_by=())`,
  `branch(w, title) -> str`, `joined(w, *seeds)`, `phases(w) -> list[tuple[str, str]]`,
  `playing(w, plays=None, calls=None)`, `run_id(w) -> str`, `stored(w) -> Run`, `written(w, *kinds) -> list[dict]`.
- `tests/modules/runs/application/wired.py`: `CardSeed(title, parent=None, blocked_by=(), status=None)`, `Wired`
  (`.milestone_runs(supervisors=None, replans="wired")`, `.replans(pause=None)`, `.app`, `.fakes`, `.ids`),
  `deleted(w, title)`, `git(repository, *args) -> str`, `marked(w, title, status)`, `rechained(w, title, *blockers)`.
- `tests/modules/runs/graph_works.py`: `Killed` (a `BaseException`).
- `tests/fakes/edges.py`: `REPO`.
- `unlit/modules/runs/application/services/milestone_engine_service.py`: `SuperviseFactory`.
- `unlit/modules/runs/application/services/replan_service.py`: `ReplanService`.
- `unlit/modules/runs/domain/errors.py`: `CardShapeError` (the class 3.1's preflight raises).

---

### Task 1: The file, its run helpers and the two guards (tests 7 and 8)

**Files:**
- Create: `tests/modules/runs/application/services/test_milestone_rebuilt_card.py`

**Interfaces:**
- Consumes: the names listed under File Structure.
- Produces (used by Tasks 2 and 3, in the same file):
  - `run_of_m(w: Wired, supervisors: SuperviseFactory | None = None, replans: ReplanService | None = None) -> dict[str, Any]`
  - `resumed(w: Wired) -> dict[str, Any]`

Tests 7 and 8 are guards: they pass on the code before 3.1 and after. There is no RED step for them; they are written
first and seen to pass (spec 4.3, 8).

- [ ] **Step 1: Write the file with the helpers and the two guards**

Create `tests/modules/runs/application/services/test_milestone_rebuilt_card.py` with exactly:

```python
"""Integration: a whole milestone run, wired as `bootstrap/` wires it, refuses a plan that would build a card it built
again on a base that does not hold the base its branch was cut from, by the replan of the live run and by the resume,
records nothing for it, and goes on with the boards whose base still holds that base."""
from typing import Any

from tests.fakes.edges import REPO
from tests.modules.runs.application.services.milestone_program import (
    PREFIX,
    Steering,
    a_board,
    a_story,
    branch,
    joined,
    playing,
    run_id,
)
from tests.modules.runs.application.wired import CardSeed, Wired, deleted, git, marked
from unlit.modules.runs.application.services.milestone_engine_service import SuperviseFactory
from unlit.modules.runs.application.services.replan_service import ReplanService


def run_of_m(w: Wired, supervisors: SuperviseFactory | None = None, replans: ReplanService | None = None) -> dict[str, Any]:
    """The report of a fresh run of `M` on `main` under `PREFIX` with the suite `true`, its lanes supervised by
    `supervisors` and its board read again by `replans`, each as `bootstrap/` builds it when not given."""
    runs = w.milestone_runs(supervisors, "wired" if replans is None else replans)
    return runs.run(w.ids["M"], root=REPO, base_branch="main", branch_prefix=PREFIX, commands=["true"])


def resumed(w: Wired) -> dict[str, Any]:
    """The report of the resume of the run of `M` with the suite `true`, as `bootstrap/` builds it."""
    return w.milestone_runs().run(None, root=REPO, commands=["true"], resume_run_id=run_id(w))


def test_a_built_card_set_back_while_its_blocker_story_gained_a_card_is_built_again():
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1", blocked_by=["A"]), a_story("C", "c1", blocked_by=["B"]))

    def edit() -> None:
        marked(w, "b1", "todo")
        joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))

    playing(w, calls={("c1", "implement"): edit})

    report = run_of_m(w)

    hashes = git(
        REPO, "log", "--format=[%(trailers:key=Plan-Hash,valueonly,separator=%x2C)]", f"{branch(w, 'a3')}..{branch(w, 'b1')}",
    ).splitlines()
    assert report.get("done") is True
    assert (bool(hashes), len(set(hashes)), "[]" in hashes) == (True, 1, False)


def test_a_card_paused_in_hand_goes_on_after_the_card_before_it_was_deleted():
    w = a_board(a_story("A", "a1", "a2"))
    steer = Steering(w)
    playing(w, calls={("a2", "implement"): lambda: steer.stop.request("pause")})
    assert run_of_m(w, steer.supervisors).get("paused") is True
    deleted(w, "a1")

    report = resumed(w)

    assert report.get("done") is True
```

Notes for the engineer:
- Test 7 (way d): `b1` is set back while `A` gains `a3` after `a2`; the plan's base of `b1` is `A`'s new tip
  `branch(a3)`, which holds `branch(a2)`, so `b1` is built again. `git log` prints one line `[<hash>]` per commit of
  `branch(a3)..branch(b1)`; a commit with no `Plan-Hash` trailer prints `[]`. The trial run showed three commits, all
  with one hash. The tuple asserts: the range is not empty, every commit has the same hash, and none lacks it.
- Test 8 (row s): `a2` is paused in its `implement`, so its row is `stopped`; after `a1` is deleted the resume
  plans `a2` on `main` and finishes.

- [ ] **Step 2: Run the guards and see them pass**

Run: `uv run pytest -q tests/modules/runs/application/services/test_milestone_rebuilt_card.py`
Expected: `2 passed`.
If either fails, stop and report it (spec 9: a guard board refused is a defect of card 3.1); do not adapt the test.

- [ ] **Step 3: Lint and architecture**

Run: `uv run ruff check` and `uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 4: Commit**

```bash
git add tests/modules/runs/application/services/test_milestone_rebuilt_card.py
git commit -m "test(runs): a built card set back on a base that still holds its branch's is built again, and a paused card goes on"
```

---

### Task 2: The five refusals (tests 1 to 5)

**Files:**
- Modify: `tests/modules/runs/application/services/test_milestone_rebuilt_card.py` (the import block; helpers after
  `resumed`; tests after the last test of Task 1)

**Interfaces:**
- Consumes: `run_of_m`, `resumed` (Task 1).
- Produces (used by Task 3):
  - `refusals(w: Wired) -> list[str]`
  - `rebuilt(w: Wired, title: str, recorded: str, planned: str) -> str`
  - `killing(w: Wired) -> ReplanService`
  - `board_a() -> Wired` (way a, its edit made in `b1`'s `implement`)
  - also `told_on_m(w: Wired) -> list[str]`, `deleted_before_a2(w: Wired) -> None`

These tests pass on this branch because card 3.1 is in place. Their RED is shown by removing the `foreign_cuts` call
locally (Step 3), then putting it back (Step 5).

- [ ] **Step 1: Replace the import block**

Replace everything from `from typing import Any` down to and including
`from unlit.modules.runs.application.services.replan_service import ReplanService` with:

```python
from typing import Any

import pytest

from tests.fakes.edges import REPO
from tests.modules.runs.application.services.milestone_program import (
    PREFIX,
    DoneClock,
    Steering,
    a_board,
    a_story,
    branch,
    joined,
    phases,
    playing,
    run_id,
    written,
)
from tests.modules.runs.application.wired import CardSeed, Wired, deleted, git, marked, rechained
from tests.modules.runs.graph_works import Killed
from unlit.modules.runs.application.services.milestone_engine_service import SuperviseFactory
from unlit.modules.runs.application.services.replan_service import ReplanService
from unlit.modules.runs.domain.errors import CardShapeError
```

- [ ] **Step 2: Add the helpers and the five tests**

Insert, right after the function `resumed` (before `test_a_built_card_set_back_while_its_blocker_story_gained_a_card_is_built_again`):

```python
def refusals(w: Wired) -> list[str]:
    """The `text` of each `board_change_refused` warning the store took, oldest first."""
    return [each["text"] for each in written(w, "warning") if each.get("code") == "board_change_refused"]


def rebuilt(w: Wired, title: str, recorded: str, planned: str) -> str:
    """The refusal of the built card `title`, its branch cut from `recorded`, that the plan puts on `planned`."""
    return (
        f"card {w.ids[title]}, which this run already built on branch {branch(w, title)}, is open again; its branch was"
        f" cut from {recorded} and the board now puts it on {planned}, which does not hold {recorded}; set it done again"
        " to keep its work and add a new card after it for the change, or put the cards and blockers before it back as"
        " they were"
    )


def told_on_m(w: Wired) -> list[str]:
    """The `detail: ` line of each comment `unlit` put on `M`, in the order the board gives them."""
    comments = w.app.ports.runs.board.comment_list(w.ids["M"], repo_dir=REPO)
    return [
        line for each in comments if each.author == "unlit" for line in each.body.splitlines() if line.startswith("detail: ")
    ]


def killing(w: Wired) -> ReplanService:
    """The replan `bootstrap/` builds, whose pause raises `Killed`."""

    async def pause(_seconds: float) -> None:
        raise Killed()

    return w.replans(pause)


def deleted_before_a2(w: Wired) -> None:
    """`a2` set `todo`, `a1` deleted and `a3` added after `a2`, on the board of `w`."""
    marked(w, "a2", "todo")
    deleted(w, "a1")
    joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))


def board_a() -> Wired:
    """`A` (`a1`, `a2`) and `B` (`b1`) blocked by `A`, the board edited by `deleted_before_a2` while `b1` is
    implemented."""
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1", blocked_by=["A"]))
    playing(w, calls={("b1", "implement"): lambda: deleted_before_a2(w)})
    return w
```

Append at the end of the file (after `test_a_card_paused_in_hand_goes_on_after_the_card_before_it_was_deleted`):

```python
def test_a_built_first_card_set_back_after_the_card_before_it_was_deleted_is_refused_until_it_is_done_again():
    w = board_a()
    waited: list[float] = []

    async def pause(seconds: float) -> None:
        waited.append(seconds)
        if len(waited) == 1:
            marked(w, "a2", "done")

    report = run_of_m(w, replans=w.replans(pause))

    assert refusals(w) == ["CardShapeError: built work: " + rebuilt(w, "a2", branch(w, "a1"), "main")]
    assert (report.get("done"), phases(w).count(("a2", "implement"))) == (True, 1)


def test_a_built_first_card_of_a_story_unblocked_since_is_refused():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]), a_story("C", "c1", blocked_by=["B"]))

    def edit() -> None:
        marked(w, "b1", "todo")
        rechained(w, "B")
        joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))

    playing(w, calls={("c1", "implement"): edit})

    with pytest.raises(Killed):
        run_of_m(w, replans=killing(w))

    notice = "CardShapeError: built work: " + rebuilt(w, "b1", branch(w, "a1"), "main")
    assert (refusals(w), told_on_m(w)) == ([notice], [f'detail: "{notice}"'])


def test_a_built_later_card_set_back_after_the_card_before_it_was_deleted_is_refused():
    w = a_board(a_story("A", "a1", "a2", "a3"), a_story("B", "b1", blocked_by=["A"]))

    def edit() -> None:
        deleted(w, "a2")
        marked(w, "a3", "todo")
        rechained(w, "a3", "a1")

    playing(w, calls={("b1", "implement"): edit})

    with pytest.raises(Killed):
        run_of_m(w, replans=killing(w))

    notice = "CardShapeError: built work: " + rebuilt(w, "a3", branch(w, "a2"), branch(w, "a1"))
    assert (refusals(w), told_on_m(w)) == ([notice], [f'detail: "{notice}"'])


def test_a_built_card_put_after_a_card_that_was_built_elsewhere_is_refused():
    w = a_board(
        a_story("A", "a1"), a_story("B", "b1"), a_story("C", "c1", blocked_by=["A"]), a_story("D", "d1", blocked_by=["C"]),
    )

    def edit() -> None:
        rechained(w, "B", "A")
        rechained(w, "C", "B")
        marked(w, "c1", "todo")
        joined(w, CardSeed("d2", parent="D", blocked_by=["d1"]))

    playing(w, calls={("d1", "implement"): edit})

    with pytest.raises(Killed):
        run_of_m(w, replans=killing(w))

    notice = "CardShapeError: built work: " + rebuilt(w, "c1", branch(w, "a1"), branch(w, "b1"))
    assert (refusals(w), told_on_m(w)) == ([notice], [f'detail: "{notice}"'])


def test_a_built_card_set_back_while_its_blocker_was_merged_into_the_base_and_archived_is_refused():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    steer = Steering(w)
    w.fakes.clock = DoneClock(w, "b1", lambda: steer.stop.request("pause"))
    assert run_of_m(w, steer.supervisors).get("paused") is True
    git(REPO, "checkout", "-q", "main")
    git(REPO, "merge", "-q", "--no-edit", branch(w, "a1"))
    git(REPO, "checkout", "-q", "main")
    marked(w, "A", "archived")
    marked(w, "b1", "todo")

    with pytest.raises(CardShapeError) as refused:
        resumed(w)

    assert str(refused.value) == "built work: " + rebuilt(w, "b1", branch(w, "a1"), "main")
```

Notes for the engineer:
- `w.fakes.clock = DoneClock(...)` must be set before `run_of_m`: the engine reads `w.fakes.clock` when
  `w.milestone_runs` builds it. `DoneClock` calls the pause once, at the first clock reading after `b1` is `done` on
  the board, so `b1`'s row is `done` (built). A pause in `b1`'s `review` is not enough: it stops `b1` before `verify`
  with a `stopped` row, which `foreign_cuts` does not judge, and the resume would then accept the board.
- `told_on_m` reads `M` alone; do not use `posted(w)` here: it reads every card of `w.ids`, and a deleted card makes
  the board raise `BoardError`.
- Test 1's pause repairs the board on its first call, so the next read accepts it: exactly one warning, the run ends
  `done`, `a2` is implemented once.

- [ ] **Step 3: See the refusals prove something (local only, never committed)**

In `unlit/modules/runs/application/services/milestone_preflight_service.py`, in `MilestonePreflightService._plan`,
delete these three lines:

```python
                cuts = foreign_cuts(plan, resumed, outside)
                if cuts:
                    raise CardShapeError("built work: " + "; ".join(foreign_cut_text(cut) for cut in cuts))
```

Run: `uv run pytest -q tests/modules/runs/application/services/test_milestone_rebuilt_card.py`
Expected: `5 failed, 2 passed` — the five tests of this task fail (the plan is accepted), the two guards pass.

- [ ] **Step 4: Put the call back exactly**

Run: `git checkout -- unlit/modules/runs/application/services/milestone_preflight_service.py` then `git diff -- unlit/`
Expected: no output from `git diff -- unlit/`.

- [ ] **Step 5: Run the file and see all pass**

Run: `uv run pytest -q tests/modules/runs/application/services/test_milestone_rebuilt_card.py`
Expected: `7 passed`.
A failure here (a refusal not raised, a different text, more than one warning, no comment on `M`) is a defect of card
3.1: stop and report it (spec 9); do not adapt the test.

- [ ] **Step 6: Lint and architecture**

Run: `uv run ruff check` and `uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 7: Commit**

```bash
git add tests/modules/runs/application/services/test_milestone_rebuilt_card.py
git commit -m "test(runs): a whole run refuses a plan that would build a built card again on a base that does not hold its branch's"
```

---

### Task 3: The resume answers the same text and records nothing (test 6)

**Files:**
- Modify: `tests/modules/runs/application/services/test_milestone_rebuilt_card.py` (the `milestone_program` import;
  a helper after `killing`; a test at the end)

**Interfaces:**
- Consumes: `run_of_m`, `resumed` (Task 1); `refusals`, `killing`, `board_a`, `branch` (Task 2).
- Produces: `base_of(w: Wired, title: str) -> str`.

- [ ] **Step 1: Import `stored`**

In the `from tests.modules.runs.application.services.milestone_program import (...)` block, add the line
`    stored,` between `    run_id,` and `    written,`, so the block reads:

```python
from tests.modules.runs.application.services.milestone_program import (
    PREFIX,
    DoneClock,
    Steering,
    a_board,
    a_story,
    branch,
    joined,
    phases,
    playing,
    run_id,
    stored,
    written,
)
```

- [ ] **Step 2: Add the helper and the test**

Insert right after the function `killing` (before `deleted_before_a2`):

```python
def base_of(w: Wired, title: str) -> str:
    """The `base_branch` of the row of the subtask `title` in the run of `M`."""
    return next(row.base_branch for story in stored(w).stories for row in story.subtasks if row.card_id == w.ids[title])
```

Append at the end of the file:

```python
def test_a_resume_of_the_refused_board_answers_the_same_text_and_records_nothing():
    w = board_a()
    with pytest.raises(Killed):
        run_of_m(w, replans=killing(w))

    with pytest.raises(CardShapeError) as refused:
        resumed(w)

    assert ([f"CardShapeError: {refused.value}"], base_of(w, "a2")) == (refusals(w), branch(w, "a1"))
```

The assertion holds three things at once: the live run told exactly one refusal, the resume's `str` prefixed with
`CardShapeError: ` is that text, and the row of `a2` still has the base it was built on. If the row of `a2` changed,
stop and report it (spec 9: F1.6 of card 3.1 does not hold).

- [ ] **Step 3: See it prove something (local only, never committed)**

Delete, as in Task 2 Step 3, the three lines in `MilestonePreflightService._plan` of
`unlit/modules/runs/application/services/milestone_preflight_service.py`:

```python
                cuts = foreign_cuts(plan, resumed, outside)
                if cuts:
                    raise CardShapeError("built work: " + "; ".join(foreign_cut_text(cut) for cut in cuts))
```

Run: `uv run pytest -q tests/modules/runs/application/services/test_milestone_rebuilt_card.py`
Expected: `6 failed, 2 passed` — tests 1-6 fail, tests 7 and 8 pass (the planner saw exactly this).

- [ ] **Step 4: Put the call back exactly**

Run: `git checkout -- unlit/modules/runs/application/services/milestone_preflight_service.py` then `git diff -- unlit/`
Expected: no output from `git diff -- unlit/`.

- [ ] **Step 5: Run the file and see all pass**

Run: `uv run pytest -q tests/modules/runs/application/services/test_milestone_rebuilt_card.py`
Expected: `8 passed`.

- [ ] **Step 6: Lint, architecture, size**

Run: `uv run ruff check`, `uv run xarch check --strict`, and `git diff -M --numstat HEAD~2 -- tests/` (the file's
total across the three commits; the planner's copy is 218 lines).
Expected: `All checks passed!`, `OK: no violations`, and at most 300 added lines; above 300, stop and say so.

- [ ] **Step 7: Commit**

```bash
git add tests/modules/runs/application/services/test_milestone_rebuilt_card.py
git commit -m "test(runs): a resume of a refused board answers the live refusal's text and leaves the built card's row as it was"
```

---

## Self-review against the spec

- Spec 2.1 text: `rebuilt` builds it literally, never calls `foreign_cut_text` (Task 2).
- Spec 2.2 live run: one `board_change_refused` warning per text and the comment on `M` (tests 2-4 compare both lists
  in full; test 1 the warning list). Resume: test 5 (`str` is `built work: ` + text), test 6 (prefixed equals the live
  notice). Nothing recorded: test 6 (`base_of(w, "a2") == branch(w, "a1")`).
- Spec 3 table: way a → tests 1 and 6 (`board_a`, `deleted_before_a2`); way b → test 2; way c → test 3; way g → test
  4; way d → test 7. Each edit adds a card or deletes a built one, so the run plans again (spec 2.3); way c deletes
  `a2`.
- Spec 4.1 test 5 and 4.2 test 8: Steering pauses; test 5 uses `DoneClock` (see "Two points" 2), test 8 a pause in
  `("a2", "implement")`.
- Spec 4.3: Tasks 2 and 3 Step 3-4 remove and restore the call; the planner's trial gave `6 failed, 2 passed`.
- Spec 5: helpers re-made in the file (`run_of_m`, `resumed`, `refusals`); `pytest.raises(Killed)` around every run
  with `killing`; no pause sleeps; nothing added to the rigs; `posted` replaced by `told_on_m` (see "Two points" 1).
- Spec 8: one file, 218 lines, the split is the five refusals, then the resume, the guards first.
- Placeholders: none; every step carries its code or command.
- Names: `run_of_m`, `resumed`, `refusals`, `rebuilt`, `told_on_m`, `killing`, `base_of`, `deleted_before_a2`,
  `board_a` are used with the same signatures in every task.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text bdca5b7e -->
