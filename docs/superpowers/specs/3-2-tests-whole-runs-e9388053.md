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
