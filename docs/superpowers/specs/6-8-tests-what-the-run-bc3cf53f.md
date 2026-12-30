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
