# 6.8 tests: what the run checks before it ends, after it planned again — design spec

> Decision of the manager (2026-12-29), wins over every other text here: test 4's arrangement and expectations change, because a card that is only chained elsewhere is not pending work that changed, and starts no replan. The new test 4: lane A is held by a `Held` on `board.comment_add` for a2's done comment (not by recording a thread: lanes run on pool threads); while it is held, `marked(w, 'a3', 'canceled')` and then `deleted(w, 'a2')`. Expected: exactly one `board_replan` notice, the run ends done, merged is [A, B], a3 is never built, and exactly one left-out warning, naming a2 (`it is no longer on the milestone`). Drop the old assertions on a3's branch, on re-chaining and on a3's implement count. The unrelated `board comment ... not posted` warning of the deleted card is allowed. The checker of the first plan ran this arrangement and it works. Tests 1 to 3 stay. No product code changes in this card.

Card `bc3cf53f` (plan card 6.8 of `docs/superpowers/plans/2026-12-28-live-board-3.md` on the local branch
`docs/live-board-3-spec`, l.1006 ff.). Kind: behavior, tests only. Plan-Key `live-board-3/left-out`. Estimate about
220 counted lines. After card 6.7 (`e01ba488`, merged at `35ef2447`: its three tests are the last lines of the test
file, the last one `test_a_resume_that_repaired_a_mark_does_not_plan_again_for_it`).

## 1. Goal

After replans, the check before Integrate still names every finished card that the integration does not hold, and
only those. Over a whole milestone run, wired as `bootstrap/` wires it, with real git and two stories, four tests
prove it:

1. a story canceled while its card is built: the card ends `done`, no other card of the story starts, the story is
   not merged, the other story is, and the report warns once, naming the card, the story and the card's branch;
2. a story canceled after all its cards were built, while the other story's card is built: the run plans again once,
   the story is not merged, and the report warns once per built card;
3. a card canceled while it is built, as the last card of its story: it is integrated (it is its story's tip) and the
   report does not name it;
4. a built card deleted from the board while the other story's card is built, the card after it canceled before it
   starts: the deleted card's work is named as left out; every other built card is integrated.

The tests are appended at the end of `tests/modules/runs/application/services/test_milestone_run_service.py`, after
`test_a_resume_that_repaired_a_mark_does_not_plan_again_for_it`, in this order:

1. `test_a_story_canceled_while_its_card_is_built_is_not_merged_and_its_work_is_named_as_left_out`
2. `test_a_story_canceled_after_its_cards_were_built_is_left_out_with_a_warning`
3. `test_a_card_canceled_in_hand_as_the_last_of_its_story_is_integrated_and_not_named`
4. `test_a_built_card_deleted_while_the_milestone_runs_is_named_as_left_out`

No file of `unlit/` changes. No other file changes. The import line of `tests/modules/runs/application/wired.py`
gains `deleted` (section 5, test 4); the import of `milestone_program` does not change (`Held` is already imported). At most three small helpers are
added to the test file (section 6); each is used by at least two of the new tests.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| `R-LEFT`: a run never ends `done` while a card it finished and that is in play is in no merged tip. | design §2 l.221 |
| `R-KEPT`: a card canceled or archived while it was built stays `canceled`, stays a link of its story's stack in every later plan, and gets one comment naming its branch and how to drop the work. | design §2 l.216 |
| `R-CANCEL`: a subtask or story that is `canceled` or `archived` before it starts is never driven. | design §2 l.210 |
| With every tip merged, `LeftOutService.judge` lists the local branches the integration branch does not hold; a finished row (`has_finished`) whose branch is listed is `missing` (run `escalated`) when its card is in play, a `warning` when the card or its story is out of play or gone. | design §3.1 l.264-267 |
| A card canceled while in hand, last of its story: integrated, not named; it reads `done`, so it is the story's tip. | design §6.3 l.670 |
| A story canceled, with cards this run built: replan; the story is not planned; its tip is not merged; one warning per built card, "its story S is canceled". When another story stands on it, nothing is named. | design §6.3 l.672 |
| A built card deleted from the board: left out with a warning when no built card stands on it, "it is no longer on the milestone". | design §6.3 l.673 |
| Several replans: the check reads the rows and git once, at the end; it does not depend on the number of plans. | design §6.3 l.676 |
| Cancel the story of the card being built: that card ends as planned; no other card of the story starts; the story's tip is not merged; the report warns `the work of card X is left out`. Cancel a story whose cards are all built, before Integrate starts: the run plans again without it; its tip is not merged; the report warns for each built card. | design §9 l.806-807 |
| Cancel the card being built: it goes on, its work stays in the stack and is integrated, the card stays `canceled`, a comment names the branch and how to drop the work. | design §9 l.805 |
| Warning text, exactly: `the work of card <card id> is left out: <reason>, and <integration branch> does not hold its branch <card branch>`; reasons `it is no longer on the milestone`, `it is <status>`, `its story <story id> is <status>` (status lower case). | `unlit/modules/runs/application/logic/left_out.py`, `left_out` and `_out_of_play` |
| A status that only a person sets (`canceled`, `archived`, `merged`) is never overwritten by the roll-up of a child's mark; a child's `done` mark rolls its story up to `done` in the same board call. | `unlit/modules/workflow/application/services/rollup.py`, `RollupService.set_status` docstring |
| Card rules: tests only; no `#` comments; docstrings state the contract only; real code wired as `bootstrap/` wires it, only edges faked, `git` real in the sandbox repository; nothing added to `tests/fakes/`; no sleep, no wall clock; one card at a time changes the board; never loosen or edit an existing assertion; aim at 300 changed lines, stop above 400; a failing test is a defect of an earlier card: stop and report it, do not edit `unlit/`. | card description, "Rules", "Safety", "Stop" |

Where the card differs from the plan or the design, the card is right.

## 3. Tier

All four tests are service-tier tests of `MilestoneRunService` in `test_milestone_run_service.py`, over
`w.milestone_runs()` (through the file's `run_milestone`) and the scripted agent. Why this tier: the behavior lives in
the seam between four parts that only a whole run joins — the lanes (a card in hand finishes), the replan (a canceled
or deleted card drops out of the plan), the integration (which tips are merged) and `LeftOutService` (what git does not
hold, judged against the board as it is now). The pure rule `left_out` already has its unit tests; a lower tier would
fake the very rows and branches these tests must prove are right. Real git is needed because the check is one
`git for-each-ref --no-merged` over real branches.

## 4. How every test steers the run

- Boards are built with `a_board(a_story(...), ...)` of `tests/modules/runs/application/services/milestone_program.py`.
  Story `B` is never blocked by `A` here: a story that stands on `A` makes git hold `A`'s work and nothing is named
  (design §6.3 l.672), which would hide what the tests must see.
- A change of the board in the middle of a run is made from inside an agent's phase,
  `playing(w, calls={(title, phase): effect})`; the effect runs on that lane's own thread before the agent answers.
  `calls` is keyed by the titles `w.ids` holds when `playing` is called. Effects use only `marked` and `deleted` of
  `tests/modules/runs/application/wired.py`; only one effect at a time changes the board.
- Tests 2 and 4 run two lanes side by side (`max_concurrent=2`) and order them with `threading.Event`s waited for at
  most `HANG_GUARD`; each wait's result is asserted (`assert event.wait(HANG_GUARD)` or collected into a list that is
  asserted to be all `True`).
- To act once a card is `done` on the board, test 2 sets `w.fakes.clock` to a `DoneClock(w, title, call)`, as
  `test_every_drives_warnings_reach_the_report_in_census_order` does. Test 4 must also stop lane `A` there; it holds
  the lane's first `board.comment_add` on the card with a `Held` of `milestone_program.py` (monkeypatched on
  `w.app.ports.runs.board`, as `held_in_a_replan` does). A lane posts a card's comment only after it recorded the
  card `done`, on whatever pool thread it runs, so the hold does not depend on the thread.
- Every test runs with the wired replan (the `run_milestone` default), whose pause fails the test if the run ever
  waits for the board: no board in these tests is ever refused.
- "Left-out warnings" below means `[text for text in report["warnings"] if text.startswith("the work of card ")]`.
  Each test asserts that list exactly (order of the run's rows), which proves "only those".
- "Held by the integration" means the branch is listed by
  `git(REPO, "branch", "--merged", INTEGRATED_BRANCH, "--format=%(refname:short)").split()`; "not held" means it is
  not listed.

## 5. The tests

Each test's expected outcome is observable behavior of the run; every assertion below is one the test makes.

### Test 1 — `test_a_story_canceled_while_its_card_is_built_is_not_merged_and_its_work_is_named_as_left_out`

Arrange: `w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1"))`;
`playing(w, calls={("a1", "implement"): lambda: marked(w, "A", "canceled")})`. Act: `report = run_milestone(w)`.

Expected:
- `(report["done"], run_rows(w))` is `(True, ["started", "done"])`.
- `a1` was built once: `phases(w).count(("a1", "implement")) == 1`; `w.statuses()["a1"] == "done"`;
  `w.statuses()["A"] == "canceled"` (the roll-up of `a1`'s mark does not overwrite it).
- No other card of `A` starts: `"a2" not in launched(w)`; `sorted(launched(w)) == ["a1", "b1"]`.
- Exactly one `board_replan` notice: `len(noticed(w, "board_replan")) == 1`.
- The other story is integrated: `report["integrated"]["merged"] == [w.ids["B"]]`; `branch(w, "b1")` is held by the
  integration; `branch(w, "a1")` is not.
- Left-out warnings are exactly
  `[f"the work of card {w.ids['a1']} is left out: its story {w.ids['A']} is canceled, and {INTEGRATED_BRANCH} does not hold its branch {branch(w, 'a1')}"]`.

### Test 2 — `test_a_story_canceled_after_its_cards_were_built_is_left_out_with_a_warning`

Arrange: `w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1"))`; an event `built`;
`w.fakes.clock = DoneClock(w, "A", built.set)` (the story reads `done` once `a2`'s mark rolled it up, so both cards
are finished); `b1`'s implement effect: `assert built.wait(HANG_GUARD)`, then `marked(w, "A", "canceled")`.
Act: `report = run_milestone(w, max_concurrent=2)`.

Expected:
- `(report["done"], run_rows(w))` is `(True, ["started", "done"])`.
- Each of `a1`, `a2`, `b1` built once: `[phases(w).count((t, "implement")) for t in ("a1", "a2", "b1")] == [1, 1, 1]`;
  `driven(w)` holds `("a2", branch(w, "a1"))`.
- Exactly one `board_replan` notice.
- `w.statuses()["A"] == "canceled"`; `report["integrated"]["merged"] == [w.ids["B"]]`; `branch(w, "b1")` is held by
  the integration; neither `branch(w, "a1")` nor `branch(w, "a2")` is.
- Left-out warnings are exactly, in this order, the text of test 1 for `a1`, then the same text for `a2`
  (`its story {w.ids['A']} is canceled`, branch `branch(w, 'a2')`).

### Test 3 — `test_a_card_canceled_in_hand_as_the_last_of_its_story_is_integrated_and_not_named`

Arrange: `w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1"))`;
`playing(w, calls={("a2", "implement"): lambda: marked(w, "a2", "canceled")})`. Act: `report = run_milestone(w)`.

Expected:
- `(report["done"], run_rows(w))` is `(True, ["started", "done"])`.
- `a2` goes on: `phases(w).count(("a2", "implement")) == 1`; it stays `canceled`: `w.statuses()["a2"] == "canceled"`.
- Its R-KEPT comment, once:
  `comments_on(w, "a2", "unlit: this card is canceled, but it was already being built, so it was finished")` equals
  `[compose_canceled_while_running(run_id=report["run_id"], card_id=w.ids["a2"], status="canceled", branch=branch(w, "a2")).body]`.
- Both stories are integrated: `sorted(report["integrated"]["merged"]) == sorted([w.ids["A"], w.ids["B"]])`;
  `branch(w, "a2")` and `branch(w, "b1")` are held by the integration.
- Left-out warnings are `[]`.
- No replan count is asserted: the plan in force already has `a2` as `A`'s tip, with or without a replan (design §6.3
  l.670).

### Test 4 — `test_a_built_card_deleted_while_the_milestone_runs_is_named_as_left_out`

Arrange: `w = a_board(a_story("A", "a1", "a2", "a3"), a_story("B", "b1"))`. Lane `A` must stop after `a2` is
finished and before it picks `a3`, so that `a3` is not yet built (and not built on `a2`) when the board changes:

- `held = Held(lambda card, *_: card == w.ids["a2"])` on `board.comment_add` of `w.app.ports.runs.board`
  (pytest's `monkeypatch`): lane `A` is held at `a2`'s done comment, the first comment on `a2`.
- `("b1", "implement")` effect: `assert held.entered.wait(HANG_GUARD)`; `marked(w, "a3", "canceled")`;
  `deleted(w, "a2")`; `held.go.set()`.

Why `a3` is canceled and not re-chained onto `a1`: the run plans again only when its pending work changes. The watch of
the board leaves out the cards the run already took and compares only pending work, not `blocked_by`; a re-chain of
`a3` plus the delete of `a2` is no change of pending work, so the run does not plan again, `a3` is built on `a2`'s
branch and `a2`'s work reaches the integration through `a3`'s tip, and nothing is named. Canceling `a3` changes the
pending work, so the run plans again without `a2` and `a3`, and `A`'s tip is `a1`.

The held `a2` done comment, posted after the delete, fails and its retry adds a `board comment ... not posted`
warning; it does not start with `the work of card ` and is not asserted.

Act: `report = run_milestone(w, max_concurrent=2)`.

Expected:
- `held.released == [True]`; `(report["done"], run_rows(w)) == (True, ["started", "done"])`.
- Each of `a1`, `a2`, `b1` built once (implement count 1 each); `a3` is never started (R-CANCEL):
  `sorted(launched(w)) == ["a1", "a2", "b1"]`.
- Exactly one `board_replan` notice.
- Both stories are integrated: `sorted(report["integrated"]["merged"]) == sorted([w.ids["A"], w.ids["B"]])`;
  `branch(w, "a1")` and `branch(w, "b1")` are held by the integration; `branch(w, "a2")` is not.
- Left-out warnings are exactly
  `[f"the work of card {w.ids['a2']} is left out: it is no longer on the milestone, and {INTEGRATED_BRANCH} does not hold its branch {branch(w, 'a2')}"]`
  (`w.ids` keeps `a2`'s id after the delete).
- `w.statuses()` is not called after the delete: it reads every title of `w.ids`, `a2` included.

## 6. Helpers

Up to three helpers may be added to the test file, each with a contract-only docstring and used by at least two tests, so the
`no-duplicates` guard does not bite:

- `left_out_warnings(report: dict[str, Any]) -> list[str]`: the warnings of `report` that start with
  `the work of card `, in order.
- `held_by_the_integration(branches: Sequence[str]) -> list[bool]`: for each branch, whether `INTEGRATED_BRANCH`
  holds it (`git branch --merged`), in order.
- Optionally `left_out_text(w: Wired, title: str, reason: str) -> str`: the exact warning text for the card `title`
  with `reason`, built as section 2 gives it. Used by tests 1, 2 and 4.

No helper goes to `milestone_program.py`, `wired.py` or `tests/fakes/`.

## 7. Error paths and stops

- A test that fails as written is a defect of an earlier card (`LeftOutService`, the replan, the lanes): stop, report
  the test and what it shows (the actual warnings, the merged stories, the replan count), and do not edit `unlit/`.
  In particular: a run that ends `escalated` at `integrate` (the card was judged `missing`, i.e. in play), a warning
  naming a card the integration holds, or a missing warning.
- A test whose own steering misfires is not a defect of `unlit/`: an `Event` wait that times out, `held.released`
  not `[True]`, or in test 4 `a3` launched (lane `A` picked `a3` before the board changed). Fix the steering
  only; never weaken an expected outcome of section 5 to make it pass.
- If the diff exceeds 400 changed lines, stop and say where it would split: tests 1 and 2 (story canceled) in one
  card, tests 3 and 4 in another.

## 8. Out of scope

- Any change to `unlit/`, `tests/fakes/`, `milestone_program.py`, `wired.py`, `architecture/`, `tests/architecture/`,
  `ruff.toml`, `tests/recordings/`, `pyproject.toml`, `uv.lock`.
- The comment that tells the card in hand its story was canceled ("the card says so", design §9 l.806): not on this
  card's list.
- A story canceled while another story stands on it (nothing named), a card canceled in hand with cards after it, a
  card canceled in hand that escalated, a built card moved to another story or milestone, a built card set back to
  `todo` and built again (design §6.3 l.669-675): other cards or already covered.
- Resumes after a kill (cards 6.6, 6.7), a fresh run and what was on its board at the start (card 6.9).
- `missing` (a finished card in play that no tip holds, the run `escalated`): not exercised here.

## 9. Checks this card runs in a step

Only these, never the whole suite or a folder:

- `uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k "<new test name>"`
- `uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py`
- `uv run ruff check`
- `uv run xarch check --strict`

The verify step runs the gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.

# 6.8 tests: what the run checks before it ends, after it planned again — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Four milestone-run tests that prove the check before Integrate, after replans, names every finished card the integration does not hold, and only those: a story canceled while its card is built, a story canceled after its cards were built, a card canceled in hand as its story's last, and a built card deleted from the board.

**Architecture:** Tests only. Three helpers and four tests are appended at the end of `tests/modules/runs/application/services/test_milestone_run_service.py`, after `test_a_resume_that_repaired_a_mark_does_not_plan_again_for_it` (the file's last test, ending at l.1757). Each test builds a board with `a_board`/`a_story`, changes it from inside an agent's phase with `playing(w, calls=...)`, orders two lanes with a `threading.Event` and a `DoneClock` (test 2) or a `Held` on `board.comment_add` (test 4), runs the wired milestone run with `run_milestone`, and reads the report's warnings, the merged stories, the replan notices, the launches, the stored bases, the board statuses, the comments and the branches `git branch --merged` lists. One import line gains one name; no file of `unlit/` changes.

**Tech Stack:** Python 3, pytest (`pytest-xdist`), real `git` and the real board and run store (SQLite) in the sandbox, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/6-8-tests-what-the-run-bc3cf53f.md` (prepended above).

## Global Constraints

- Tests only: no file of `unlit/` changes; no other file than `tests/modules/runs/application/services/test_milestone_run_service.py` changes.
- The import of `tests.modules.runs.application.wired` gains `deleted`. Nothing else in the imports changes (`Held` is already imported from `milestone_program`).
- At most three helpers (`left_out_warnings`, `held_by_the_integration`, `left_out_text`), in the test file only, each with a contract-only docstring and each used by at least two new tests. No helper goes to `milestone_program.py`, `wired.py` or `tests/fakes/`.
- No `#` comments in `unlit/` or `tests/` (tool directives stay); the `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only.
- Real code wired as `bootstrap/` wires it, only edges faked, `git` real in the sandbox repository; nothing added to `tests/fakes/`.
- No sleep, no wall clock; every wait is an `Event.wait(HANG_GUARD)` whose result is asserted.
- One card at a time changes the board: every board change is made from inside one lane's phase; effects use only `marked` and `deleted`.
- Story `B` is never blocked by `A` in these tests.
- Every test runs with the wired replan (the `run_milestone` default); no board is ever refused.
- Never loosen or edit an existing assertion, test, guard or gate.
- Aim at 300 changed lines, stop above 400 (`git diff -M --numstat`, plans and specs not counted); the split would be tests 1 and 2 in one card, tests 3 and 4 in another.
- A failing expected outcome is a defect of an earlier card: stop and report the test and what it shows (the actual warnings, the merged stories, the replan count); do not edit `unlit/`. A misfire of the test's own steering (an `Event` wait that times out, `held.released != [True]`, `a3` launched) is fixed in the steering only, never by weakening an expected outcome.
- Steps run only this file's tests (`uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py`, or `-k` on one name), `uv run ruff check`, `uv run xarch check --strict`; never the whole suite. Wrap pytest in `timeout 900`.
- Line length is 140 (`ruff.toml`).

## Review Focus

1. A run that names a card as left out must still end `done`, not `escalated` at `integrate` (an out-of-play card is a `warning`, never `missing`): every test pins `(report["done"], run_rows(w)) == (True, ["started", "done"])`.
2. A warning must never name a card whose branch the integration holds ("only those"): every test pins the exact list of left-out warnings and the held branches; test 3 pins `[]`; test 4's list ignores the unrelated `board comment ... not posted` warning of the deleted card's held comment, which does not start with `the work of card `.
3. A child's `done` mark must not roll a story a person canceled back up to `done`, or the canceled story would be merged: tests 1 and 2 pin `w.statuses()["A"] == "canceled"` after the run (test 2's assertion added by this plan).
4. A card canceled in hand must not be built twice and must get its R-KEPT comment once, even though the run may plan again: test 3 pins the implement count 1 and the comment list of one body.
5. A deleted built card's work must not reach the integration through a later card of its story: test 4 cancels `a3` with the delete (a re-chain alone is no change of pending work and starts no replan, spec §5 test 4), pins that `a3` is never launched, that one replan happened and that `a2`'s branch is not held while `a1`'s is; if `a3` was launched the steering misfired (lane `A` picked `a3` before the board changed), which is fixed in the steering only.

The assertion marked "added by this plan" is the only one the spec's §5 does not list for its test; it follows from the roll-up rule of §2. If it fails, it is a defect of an earlier card: stop and report it.

---

### Task 1: Four tests of what the run names as left out after it planned again

**Files:**
- Modify: `tests/modules/runs/application/services/test_milestone_run_service.py`
  - l.63, the import from `tests.modules.runs.application.wired`: add `deleted` after `Wired`.
  - Append after the last line, l.1757 (end of `test_a_resume_that_repaired_a_mark_does_not_plan_again_for_it`).

**Interfaces:**
- Consumes (all exist; already imported or defined in the file unless marked "new import"):
  - From `tests.modules.runs.application.services.milestone_program`: `a_board(*stories) -> Wired`, `a_story(title, *subtasks, blocked_by=(), done=()) -> list[CardSeed]`, `playing(w, plays=None, calls=None) -> None` (keys `(title, phase)`, effects run on the lane's own thread before the agent answers), `launched(w) -> list[str]`, `phases(w) -> list[tuple[str, str]]`, `branch(w, title) -> str`, `run_rows(w) -> list[str]`, `DoneClock(w, title, call)` (calls `call` once, at the first clock reading after `title` is `done`), `Held(when: Callable[..., bool])` (`.before(real)` wraps a callable: the first call for which `when(*args)` is true sets `.entered`, waits for `.go` at most `HANG_GUARD` and appends whether it came to `.released`, then calls `real`), `HANG_GUARD` (30.0), `INTEGRATED_BRANCH`.
  - From `tests.modules.runs.application.wired`: `Wired` (`.ids: dict[str, str]`, `.statuses() -> dict[str, str]`, `.fakes.clock`, `.app.ports.runs.board` whose `comment_add(card_id, body, *, author, repo_dir)` the lanes' comment outbox calls), `git(repository, *args) -> str` (stdout), `marked(w, title, status) -> None`, `deleted(w, title) -> None` (new import; `unlit delete <id> --cascade`; `w.ids` keeps the title).
  - From `tests.fakes.edges`: `REPO`.
  - From `unlit.modules.runs.application.logic.in_hand_comments`: `compose_canceled_while_running(*, run_id, card_id, status, branch) -> Comment` (`.body`).
  - From this file: `run_milestone(w, supervisors=None, *, replans="wired", **overrides) -> dict` (`max_concurrent` defaults to 1), `noticed(w, code) -> list[dict]`, `driven(w) -> list[tuple[str, str]]`, `comments_on(w, title, first_line) -> list[str]`.
  - Already imported: `threading`, `Any`, `Sequence`, `pytest` (the `monkeypatch` fixture).
- Produces (new, in this file, used only by the four new tests):
  - `left_out_warnings(report: dict[str, Any]) -> list[str]`
  - `held_by_the_integration(branches: Sequence[str]) -> list[bool]`
  - `left_out_text(w: Wired, title: str, reason: str) -> str`

- [ ] **Step 1: Add the import of `deleted`**

Change l.63 from

```python
from tests.modules.runs.application.wired import TASK_PHASES, TEMPLATE, CardSeed, Wired, git, marked, rechained, retitled, wired
```

to (137 characters, under the 140 limit)

```python
from tests.modules.runs.application.wired import TASK_PHASES, TEMPLATE, CardSeed, Wired, deleted, git, marked, rechained, retitled, wired
```

- [ ] **Step 2: Write the three helpers and test 1, a story canceled while its card is built**

Append after the last line of the file (two blank lines before):

```python
def left_out_warnings(report: dict[str, Any]) -> list[str]:
    """The warnings of `report` that start with `the work of card `, in the order of the report."""
    return [text for text in report["warnings"] if text.startswith("the work of card ")]


def held_by_the_integration(branches: Sequence[str]) -> list[bool]:
    """For each of `branches`, in order, whether `INTEGRATED_BRANCH` holds it, as `git branch --merged` lists it."""
    held = git(REPO, "branch", "--merged", INTEGRATED_BRANCH, "--format=%(refname:short)").split()
    return [name in held for name in branches]


def left_out_text(w: Wired, title: str, reason: str) -> str:
    """The warning that the work of the card `title` is left out for `reason` and that `INTEGRATED_BRANCH` does not hold
    the card's branch."""
    return (
        f"the work of card {w.ids[title]} is left out: {reason}, and {INTEGRATED_BRANCH} does not hold its branch "
        f"{branch(w, title)}"
    )


def test_a_story_canceled_while_its_card_is_built_is_not_merged_and_its_work_is_named_as_left_out():
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1"))
    playing(w, calls={("a1", "implement"): lambda: marked(w, "A", "canceled")})

    report = run_milestone(w)

    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert phases(w).count(("a1", "implement")) == 1
    assert (w.statuses()["a1"], w.statuses()["A"]) == ("done", "canceled")
    assert "a2" not in launched(w)
    assert sorted(launched(w)) == ["a1", "b1"]
    assert len(noticed(w, "board_replan")) == 1
    assert report["integrated"]["merged"] == [w.ids["B"]]
    assert held_by_the_integration([branch(w, "b1"), branch(w, "a1")]) == [True, False]
    assert left_out_warnings(report) == [left_out_text(w, "a1", f"its story {w.ids['A']} is canceled")]
```

- [ ] **Step 3: Run test 1**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k test_a_story_canceled_while_its_card_is_built_is_not_merged_and_its_work_is_named_as_left_out`
Expected: PASS (1 passed). The behavior is already built by earlier cards, so the test passes at once; this card has no RED step in `unlit/`. If it fails, stop and report the test and the failing assertion (the actual left-out warnings, `report["integrated"]["merged"]`, the replan count, or `report["phase"]`/`report["detail"]` if the run escalated); do not edit `unlit/`.

- [ ] **Step 4: Write test 2, a story canceled after its cards were built**

Append after test 1 (two blank lines before):

```python
def test_a_story_canceled_after_its_cards_were_built_is_left_out_with_a_warning():
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1"))
    built = threading.Event()

    def canceled_once_built() -> None:
        assert built.wait(HANG_GUARD)
        marked(w, "A", "canceled")

    playing(w, calls={("b1", "implement"): canceled_once_built})
    w.fakes.clock = DoneClock(w, "A", built.set)

    report = run_milestone(w, max_concurrent=2)

    reason = f"its story {w.ids['A']} is canceled"
    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert [phases(w).count((title, "implement")) for title in ("a1", "a2", "b1")] == [1, 1, 1]
    assert ("a2", branch(w, "a1")) in driven(w)
    assert len(noticed(w, "board_replan")) == 1
    assert w.statuses()["A"] == "canceled"
    assert report["integrated"]["merged"] == [w.ids["B"]]
    assert held_by_the_integration([branch(w, "b1"), branch(w, "a1"), branch(w, "a2")]) == [True, False, False]
    assert left_out_warnings(report) == [left_out_text(w, "a1", reason), left_out_text(w, "a2", reason)]
```

- [ ] **Step 5: Run test 2**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k test_a_story_canceled_after_its_cards_were_built_is_left_out_with_a_warning`
Expected: PASS (1 passed). If `built.wait` times out (an `AssertionError` raised from inside `b1`'s implement), the steering misfired: the clock was not read after `A` became `done`; fix the steering only. Any other failure: stop and report it; do not edit `unlit/`.

- [ ] **Step 6: Write test 3, a card canceled in hand as the last of its story**

Append after test 2 (two blank lines before):

```python
def test_a_card_canceled_in_hand_as_the_last_of_its_story_is_integrated_and_not_named():
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1"))
    playing(w, calls={("a2", "implement"): lambda: marked(w, "a2", "canceled")})

    report = run_milestone(w)

    expected = compose_canceled_while_running(
        run_id=report["run_id"], card_id=w.ids["a2"], status="canceled", branch=branch(w, "a2"),
    )
    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert phases(w).count(("a2", "implement")) == 1
    assert w.statuses()["a2"] == "canceled"
    assert comments_on(
        w, "a2", "unlit: this card is canceled, but it was already being built, so it was finished",
    ) == [expected.body]
    assert sorted(report["integrated"]["merged"]) == sorted([w.ids["A"], w.ids["B"]])
    assert held_by_the_integration([branch(w, "a2"), branch(w, "b1")]) == [True, True]
    assert left_out_warnings(report) == []
```

No replan count is asserted here (spec §5, test 3).

- [ ] **Step 7: Run test 3**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k test_a_card_canceled_in_hand_as_the_last_of_its_story_is_integrated_and_not_named`
Expected: PASS (1 passed). If it fails, stop and report the test and the failing assertion; do not edit `unlit/`.

- [ ] **Step 8: Write test 4, a built card deleted while the milestone runs**

Append after test 3 (two blank lines before). The `Held` stops lane `A` at `a2`'s done comment (a lane posts it only after it recorded `a2` `done`, and before it picks the next card), until `b1`'s implement has canceled `a3` and deleted `a2`. The cancel of `a3` is what makes the run plan again: a re-chain of `a3` onto `a1` would not change pending work, start no replan, and let `a2`'s work reach the integration through `a3` (spec §5, test 4). After the delete, `w.statuses()` is never called (it reads every title of `w.ids`, `a2` included).

```python
def test_a_built_card_deleted_while_the_milestone_runs_is_named_as_left_out(monkeypatch):
    w = a_board(a_story("A", "a1", "a2", "a3"), a_story("B", "b1"))
    board = w.app.ports.runs.board
    held = Held(lambda card, *_: card == w.ids["a2"])
    monkeypatch.setattr(board, "comment_add", held.before(board.comment_add))

    def deleted_once_built() -> None:
        assert held.entered.wait(HANG_GUARD)
        marked(w, "a3", "canceled")
        deleted(w, "a2")
        held.go.set()

    playing(w, calls={("b1", "implement"): deleted_once_built})

    report = run_milestone(w, max_concurrent=2)

    assert held.released == [True]
    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert [phases(w).count((title, "implement")) for title in ("a1", "a2", "b1")] == [1, 1, 1]
    assert sorted(launched(w)) == ["a1", "a2", "b1"]
    assert len(noticed(w, "board_replan")) == 1
    assert sorted(report["integrated"]["merged"]) == sorted([w.ids["A"], w.ids["B"]])
    assert held_by_the_integration([branch(w, title) for title in ("a1", "b1", "a2")]) == [True, True, False]
    assert left_out_warnings(report) == [left_out_text(w, "a2", "it is no longer on the milestone")]
```

- [ ] **Step 9: Run test 4**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k test_a_built_card_deleted_while_the_milestone_runs_is_named_as_left_out`
Expected: PASS (1 passed). Steering misfires, fixed in the steering only: `held.entered.wait` times out (an `AssertionError` raised inside `b1`'s implement: lane `A` posted no comment on `a2` within `HANG_GUARD`); `held.released != [True]` (`b1`'s implement could not change the board while lane `A` was held); `"a3"` in `launched(w)` (lane `A` picked `a3` before the board changed). A fix of the steering may move where lane `A` is held, never what the test expects. Any other failure (the run escalated, no replan, a warning naming a held card, a missing warning): stop and report it; do not edit `unlit/`.

- [ ] **Step 10: Run the whole test file**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py`
Expected: PASS, every test of the file, the four new ones included. If an existing test fails, stop and report it.

- [ ] **Step 11: Lint, architecture and size**

Run: `uv run ruff check` — Expected: `All checks passed!` (fix only line length, import order or formatting in the new lines; never add a `# noqa`).
Run: `uv run xarch check --strict` — Expected: no violations. Never loosen a guard. If `no-duplicates` names lines of the new tests, factor only the named lines into a public helper of this file placed just before `left_out_warnings`, reached by every test that had them, with a contract-only docstring, staying within three helpers in all if it can; never edit an existing test and never loosen the guard.
Run: `git diff -M --numstat` — Expected: one file, `tests/modules/runs/application/services/test_milestone_run_service.py`, about 120 added and 1 deleted line; well under 400.
Run: `git diff -U0 tests/modules/runs/application/services/test_milestone_run_service.py | grep -n "^+.*#"` — Expected: no output (no `#` comment among the new lines).

- [ ] **Step 12: Commit**

```bash
git add tests/modules/runs/application/services/test_milestone_run_service.py
git commit -m "test(runs): after replans the run names every finished card the integration leaves out, and only those

Plan-Hash: <the Plan-Hash of this card's docs commit>"
```

The commit message carries the `Plan-Hash` trailer of the docs commit that added this spec and plan: read it with `git log -1 --format=%B -- docs/superpowers/plans/6-8-tests-what-the-run-bc3cf53f.md` and copy its `Plan-Hash:` line.

---

## Self-review against the spec

- §1: four tests with the exact names, in the given order, appended after `test_a_resume_that_repaired_a_mark_does_not_plan_again_for_it`; `deleted` imported, the `milestone_program` import unchanged; no file of `unlit/`: Steps 1, 2, 4, 6, 8.
- §2: R-LEFT (`done` with warnings, never `escalated`), R-KEPT (test 3's comment, `canceled` kept), R-CANCEL (`a2` never launched in test 1), the warning texts and their three reasons (`left_out_text`), the roll-up rule (`A` stays `canceled`): Steps 2, 4, 6, 8.
- §3 tier: service tier, the one file, real git: Task 1 Files.
- §4: boards from `a_board(a_story(...))`, `B` never blocked by `A`; effects only `marked`, `deleted`; tests 2 and 4 at `max_concurrent=2`, every wait asserted; `DoneClock` in test 2, a `Held` on `board.comment_add` for `a2` in test 4; the wired replan in all; "left-out warnings" and "held by the integration" as the helpers: Steps 2, 4, 8.
- §5 test 1: done and rows; `a1` implement once; `a1` `done`, `A` `canceled`; `a2` not launched, launched `[a1, b1]` sorted; one replan; merged `[B]`; `b1` held, `a1` not; the one warning: Step 2.
- §5 test 2: done and rows; implement once each; `("a2", branch a1)` driven; one replan; `A` canceled; merged `[B]`; `b1` held, `a1`, `a2` not; two warnings in order: Step 4.
- §5 test 3: done and rows; `a2` implement once; `a2` canceled; the comment once; both merged; `a2`, `b1` held; no warning; no replan count: Step 6.
- §5 test 4 (and the manager's decision at the top of the spec): `held.released == [True]`; done and rows; implement once each of `a1`, `a2`, `b1`; `a3` never launched; one replan; both merged; `a1`, `b1` held, `a2` not; exactly the one warning for `a2`, the unrelated comment warning ignored; no `w.statuses()` after the delete; no assertion on `a3`'s branch or re-chain: Step 8.
- §6: three helpers, each used by at least two tests (`left_out_warnings` by 4, `held_by_the_integration` by 4, `left_out_text` by tests 1, 2, 4), contract-only docstrings, none outside the test file: Step 2.
- §7 error paths: stop-and-report for defects, steering-only fixes for misfires, the 400-line split: Steps 3, 5, 7, 9, 11 and Global Constraints.
- §8 out of scope untouched. §9 checks: only the listed commands: Steps 3, 5, 7, 9, 10, 11.
- Review Focus: item 3 adds `w.statuses()["A"] == "canceled"` to test 2 (Step 4); items 1, 2, 4, 5 are the spec's own assertions.
- Feedback of the first validation: lane `A` is no longer steered by its thread (lanes run on pool threads) but by a `Held` on `a2`'s done comment; `a3` is canceled, not re-chained, so the run plans again.
- Placeholder scan: the only `<...>` is the `Plan-Hash` value, which the docs commit creates after this plan; Step 12 says where to read it.
- Names and signatures match the files read: `a_board`, `a_story`, `playing`, `launched`, `phases`, `branch`, `run_rows`, `DoneClock`, `Held`, `HANG_GUARD`, `INTEGRATED_BRANCH`, `marked`, `deleted`, `git`, `REPO`, `Wired.ids`, `Wired.statuses`, `Wired.fakes.clock`, `Wired.app.ports.runs.board.comment_add`, `compose_canceled_while_running`, `run_milestone`, `noticed`, `driven`, `comments_on`, `left_out_warnings`, `held_by_the_integration`, `left_out_text`.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text bd76343c -->
