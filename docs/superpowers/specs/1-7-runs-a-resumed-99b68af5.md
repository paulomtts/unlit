# 1.7 runs: a resumed milestone refuses built work that moved

Card `99b68af5`, parent milestone `580241cd`, plan key `live-board-2/resume-built-work`. Plan task A4 (its `R-BUILT`
half). Parent design spec: `docs/superpowers/specs/2026-12-27-live-board-2-design.md` on branch
`docs/live-board-2-spec` (cited below as "parent", by section and line).

## 1. Goal

`unlit resume` of a milestone run refuses a board on which a card this run built has moved, and names the card. Today
such a resume plans the board as it is and can end `done` without the moved work; going on would lose finished work
in silence (parent §12, line 900).

## 2. Inherited constraints

- `R-BUILT` (parent §2, line 99): a plan in which a card this run built is under another story or another milestone,
  or (the first card of a story excepted) follows another card than the one its recorded base names, or stands after
  an open card of its story, is refused by `unlit resume`.
- D11 (parent lines 362-391): the refusal is `CardShapeError("built work: ...")`; a built card set back to `todo` with
  no built card after it is planned again, as today; a built card no longer on the board, or canceled and kept, is not
  judged; the first card of a story is left out of the base comparison.
- D3 (parent lines 228-240): the check sits inside `MilestonePreflightService.preflight` for a resumed milestone run,
  so a replan (sibling cards) and `unlit resume` refuse the same board with the same text.
- Plan task A4: the check runs after the census, is given the ids of the cards of `roots` that are not in `tree`,
  and raises before the claim check with nothing written.
- Plan "Global constraints": gates `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict` all
  green; at most about 300 changed lines; no `#` comments; docstrings state the contract only; tests run real code
  wired as `bootstrap/` wires it; no wall-clock wait; no existing assertion edited; no edit of
  `unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`, `live_board_service.py`,
  `board_preflight_service.py`, `board_milestone_service.py`, `board_run_service.py`; no new event kind, run status,
  command or exit code.
- Where the card differs from the plan or the parent spec, the card is right.

## 3. What exists

- `built_work_problems(census, run, elsewhere)` in `unlit/modules/runs/application/logic/built_work.py:18` (card 1.4,
  unit-tested in `tests/modules/runs/application/logic/test_built_work.py`). It answers `[]` or one text per problem
  under rules 1-5 of its docstring. Not changed by this card.
- `MilestonePreflightService._plan` (`unlit/modules/runs/application/services/milestone_preflight_service.py:196`),
  branch `resumed is None or story_id is None`: builds the census from `built_tree` (card 1.6), runs
  `assert_card_shape` and `assert_no_open_outside_blockers`, and returns. `preflight` calls `_plan` before
  `self._records.live_claim(...)`, so anything `_plan` raises comes before the claim check, with no git, no write and
  the clock unread.

## 4. Behaviour

In `MilestonePreflightService.preflight`, for a resume (`resume_run_id` given) whose loaded run has
`config.story_id is None`:

1. After the census is made and after `assert_card_shape` and `assert_no_open_outside_blockers` have passed, and
   before the claim check, the service asks `built_work_problems(plan, resumed, elsewhere)`.
2. `elsewhere` is the set of ids of every card of the `roots` read (the board's root cards and all their descendants,
   at any depth) that is not a node of the milestone tree read by `self._board.tree` (the milestone itself and all its
   descendants, at any depth).
3. When the answer is non-empty, `preflight` raises
   `CardShapeError("built work: " + "; ".join(problems))`, the problems in the order `built_work_problems` gives them.
4. With that refusal: no git command runs, nothing is written to the store or the board, no agent is launched, no
   command runs, and the clock is not read.
5. A fresh run (`resume_run_id is None`) makes no such check. A resumed story run (`config.story_id` set) makes no such
   check; its branch of `_plan` is unchanged.
6. A board nobody edited since the run stopped is planned exactly as before (no refusal).

### Order of refusals

The new refusal sits after `StoryBlockedError` for an open outside blocker and before `ClaimedError`. When both a
built-work problem and another run's live claim on a key of the plan exist, the error is `CardShapeError`. A misshapen
story (`assert_card_shape`) and an open outside blocker still win over it.

### Error texts (from `built_work_problems`, rules 1, 4, 5)

- Moved to another milestone: `card <id>, which this run built under story <story id>, is now under another
  milestone; move it back`.
- Open card before a built one: `card <open id> is open and stands before card <id>, which this run already built; set
  it done again, or move it after the built cards`.
- Built on another card: `card <id> was built on <base_branch> and the board now puts it after card <id before>`.

All ids are full card ids. The full error text is `built work: ` followed by these texts joined by `; `.

### Docstring

The `preflight` docstring's refusal-order sentence gains, between the outside-blocker `StoryBlockedError` clause and
the `ClaimedError` clause: for a resumed milestone run, `CardShapeError` whose text is `built work: ` and the texts of
`built_work_problems` joined by `; `, given the ids of the board's cards outside the milestone, when a card it built
has moved; a fresh run and a resumed story run make no such check. Contract only: no history, no milestone name, no
implementation.

## 5. Shape of the change

- `milestone_preflight_service.py`: import `built_work_problems` and `CardShapeError`; in the resumed-milestone branch
  of `_plan`, after `assert_no_open_outside_blockers` and only when `resumed is not None`, compute `elsewhere` and
  raise as above. `elsewhere` comes from a small module-private recursive id walk over `CardNode.children`; do not
  import the private `_walk` of `outside_blockers.py` (`private-imports`). The service builds no other service.
- About 20 lines of code, about 110 lines of tests. No new file.

## 6. Tests

All in `tests/modules/runs/application/services/test_milestone_preflight_service.py`, appended at the end. Tier:
application service, over the real board and real store wired by `wired` (only edges faked; `git` is real in the
sandbox repository). Why this tier: the behaviour is the order of refusals inside the wired preflight and the fact
that nothing is written; the rule texts themselves are already unit-tested in `test_built_work.py`, so these tests
prove the call site, its `elsewhere`, its position and its silence.

The board is seeded in its edited shape with `a_board` and `CardSeed` (the CLI's `update` cannot change `blocked_by`,
and the file has no reparent helper; seeding the edited board is the real board through the real CLI). The run's rows
are recorded with `with_rows`, `story_row`, `subtask_row`, which record where the work was built. Each test calls
`error = refused(w, CardShapeError, resumed)` (asserts no `git`, no clock read, `trail(w)` unchanged, so nothing
written) and asserts `str(error)` equals the whole expected message.

1. `test_an_open_card_put_before_a_built_one_refuses_the_resume`
   - Board: `Story 1` with `Story 1 new` (todo), `Story 1 subtask 1` (done, blocked by `Story 1 new`),
     `Story 1 subtask 2` (todo, blocked by `Story 1 subtask 1`): one valid chain, so the shape check passes.
   - Rows: `Story 1` started, `Story 1 subtask 1` done on its branch, base `main`.
   - Expected: `built work: card <Story 1 new> is open and stands before card <Story 1 subtask 1>, which this run
     already built; set it done again, or move it after the built cards`.
2. `test_two_built_cards_swapped_refuse_the_resume`
   - Board: `Story 1` with `Story 1 subtask 2` (done), `Story 1 subtask 1` (done, blocked by `Story 1 subtask 2`),
     `Story 1 subtask 3` (todo, blocked by `Story 1 subtask 1`).
   - Rows: subtask 1 done base `main`; subtask 2 done base `branch_of(w, "Story 1 subtask 1")`.
   - Expected: `built work: card <Story 1 subtask 1> was built on main and the board now puts it after card
     <Story 1 subtask 2>` (subtask 2 is now first and so not judged by rule 5).
3. `test_a_built_card_moved_to_another_milestone_refuses_the_resume`
   - Board: `story(1, subtasks=2, first_status="done")`, plus the root seed `CardSeed(ELSEWHERE)` (a second root, as
     `a_board` seeds only the milestone) with `Story 5` under it (`story(5, milestone=ELSEWHERE)`) and `Moved card`
     (done) under `Story 5`; seed the root before its descendants.
   - Rows: `Story 1` started, `Moved card` done base `main`, `Story 1 subtask 1` done base
     `branch_of(w, "Moved card")`.
   - Expected: `built work: card <Moved card>, which this run built under story <Story 1>, is now under another
     milestone; move it back` (subtask 1 is now first, so not judged by rule 5).
   - This is the test that proves `elsewhere` reaches below the root cards: `Moved card` sits two levels under the
     root `ELSEWHERE`.
4. `test_the_refusal_comes_before_the_claim_check`
   - The board and rows of test 1, then `held(w, card_claim(w.ids["Story 1 subtask 2"]))`: another live run
     (`OTHER_RUN`) holds a key of the plan.
   - Expected: `refused(w, CardShapeError, resumed)`, not `ClaimedError`, with the same whole message as test 1, and no
     clock read (the claim check never ran).

Kept green, not edited: `test_a_run_whose_board_nobody_edited_plans_as_before` (the stop condition), the canceled,
renamed, missed-mark, put-back-to-`todo` (no built card after it) and story-run tests from card 1.6. They prove a
fresh run, a resumed story run and an unedited board make no refusal.

## 7. Out of scope

- Finished cards this run did not build, and the git lookup for them (cards 1.5, 1.6 lookups and 1.9, D12).
- The replan's use of this preflight and the held-card text (D3, D4; sibling cards).
- Any change to `built_work_problems`, `built_tree`, the census, the shape check or the outside-blocker check.
- Notices, comments, README text.

## 8. Stop conditions

- A board nobody edited is refused: stop and say so.
- The change passes 300 changed lines (`git diff -M --numstat`): stop and say so.
- An existing test fails: stop and report it.
- A seeded edited board is refused by `assert_card_shape` or `assert_no_open_outside_blockers` before the new check:
  fix the seed so the chain is valid (the test must reach the built-work check); do not reorder the checks.
