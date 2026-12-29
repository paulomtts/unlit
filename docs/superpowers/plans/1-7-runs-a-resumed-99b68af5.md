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

---

# 1.7 runs: a resumed milestone refuses built work that moved — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `unlit resume` of a milestone run raises `CardShapeError("built work: ...")` when a card the run built has moved on the board, before the claim check and with nothing written.

**Architecture:** One call site in `MilestonePreflightService._plan` (resumed-milestone branch, after `assert_no_open_outside_blockers`): it computes `elsewhere` (ids of every card of `roots`, at any depth, that is not in the milestone tree) with a module-private recursive walk, asks the existing pure function `built_work_problems(plan, resumed, elsewhere)`, and raises when the answer is non-empty. Tests are application-service tests over the real board and store wired by `wired`.

**Tech Stack:** Python 3.13, pytest (+xdist), pydantic `CardNode`, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/1-7-runs-a-resumed-99b68af5.md` (prepended above).

## Global Constraints

- Gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict` all green.
- At most about 300 changed lines (`git diff -M --numstat`); this plan changes about 25 lines of code and about 120 of tests.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` excepted).
- Docstrings state the contract only: no history, no milestone name, no implementation.
- Tests run real code wired as `bootstrap/` wires it; only edges are faked; no wall-clock wait.
- No existing assertion edited; no existing test edited.
- Do not edit `unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`, `live_board_service.py`, `board_preflight_service.py`, `board_milestone_service.py`, `board_run_service.py`, `built_work.py`, `built_tree.py`, `outside_blockers.py`, `assert_card_shape.py`.
- No new event kind, run status, command or exit code. No new file.
- Do not import the private `_walk` of `outside_blockers.py` (`xarch` rule `private-imports`).
- Ruff line length is 140.
- STEP LIMIT during execution steps: run only the named tests (`-k` / node ids), not the whole suite; the verify step runs the gates.

## Review Focus

1. A built card moved to another story *of the same milestone*: the call site must not put milestone cards in `elsewhere`, or rule 1 ("another milestone") fires instead of rule 3 ("under story ..."). Pinned by `test_a_built_card_moved_to_another_story_refuses_the_resume` in Task 1.
2. A card moved two levels below another root (under a story of another milestone): `elsewhere` must reach every depth, not only root cards. Pinned by `test_a_built_card_moved_to_another_milestone_refuses_the_resume` in Task 1.
3. A board nobody edited since the run stopped must not be refused. Pinned by the existing `test_a_run_whose_board_nobody_edited_plans_as_before` (kept green, not edited).
4. A resumed story run and a fresh run must make no built-work check. Pinned by the existing `test_a_resumed_story_run_reads_the_board_as_it_is` and every fresh-run test (kept green, not edited); the implementation guards with `resumed is not None` inside the branch that a story run never enters.
5. Another run's live claim on a key of the plan together with a built-work problem: the built-work refusal must win and the clock must stay unread. Pinned by `test_the_refusal_comes_before_the_claim_check` in Task 1.

---

### Task 1: The resumed milestone preflight refuses built work that moved

**Files:**
- Modify: `unlit/modules/runs/application/services/milestone_preflight_service.py` (imports at lines 1-29, docstring line 90, `_plan` lines 205-207, new private helpers after `_built` at line 223)
- Test: `tests/modules/runs/application/services/test_milestone_preflight_service.py` (append at the end, after line 1071)

**Interfaces:**
- Consumes (exists, unchanged):
  - `built_work_problems(census: Census, run: Run, elsewhere: Collection[str]) -> list[str]` from `unlit.modules.runs.application.logic.built_work`.
  - `CardShapeError(ValueError)` from `unlit.modules.runs.domain.errors`; `str(error)` is exactly the message passed.
  - `CardNode` (`id: str`, `children: list[CardNode]`) from `unlit.modules.runs.domain.published`.
  - Test helpers already in the test file: `a_board(*stories)`, `story(n, *, subtasks, first_status, milestone, ...)`, `CardSeed(title, parent=None, blocked_by=(), status=None)` (parent and blocked_by name titles of *earlier* seeds), `with_rows(w, *story_rows)`, `story_row(w, title, *subtask_rows)`, `subtask_row(w, title, base)`, `branch_of(w, title)`, `refused(w, error, act, *, ran=(), reads=0)`, `resumed`, `held(w, *claims)`, `named(text, ids)`, `ELSEWHERE`, `MILESTONE_TITLE`; and `card_claim` (imported).
- Produces: no public name. Private module functions `_outside(roots: Sequence[CardNode], tree: CardNode) -> set[str]` and `_ids(cards: Sequence[CardNode]) -> Iterator[str]` in `milestone_preflight_service.py`.

- [ ] **Step 1: Write the failing tests**

Append exactly this to the end of `tests/modules/runs/application/services/test_milestone_preflight_service.py` (one blank-line pair before the first `def`, as the file uses two blank lines between top-level definitions):

```python


OPEN_BEFORE_BUILT = (
    "built work: card <Story 1 new> is open and stands before card <Story 1 subtask 1>, which this run already built;"
    " set it done again, or move it after the built cards"
)


def an_open_card_before_a_built_one() -> Wired:
    """`Story 1` with the chain `Story 1 new` (todo), `Story 1 subtask 1` (done), `Story 1 subtask 2` (todo); a run
    whose rows record `Story 1 subtask 1` `done` on its branch, stacked on `main`."""
    w = a_board([
        CardSeed("Story 1", parent=MILESTONE_TITLE),
        CardSeed("Story 1 new", parent="Story 1"),
        CardSeed("Story 1 subtask 1", parent="Story 1", blocked_by=["Story 1 new"], status="done"),
        CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"]),
    ])
    with_rows(w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main")))
    return w


def test_an_open_card_put_before_a_built_one_refuses_the_resume():
    w = an_open_card_before_a_built_one()

    error = refused(w, CardShapeError, resumed)

    assert str(error) == named(OPEN_BEFORE_BUILT, w.ids)


def test_two_built_cards_swapped_refuse_the_resume():
    w = a_board([
        CardSeed("Story 1", parent=MILESTONE_TITLE),
        CardSeed("Story 1 subtask 2", parent="Story 1", status="done"),
        CardSeed("Story 1 subtask 1", parent="Story 1", blocked_by=["Story 1 subtask 2"], status="done"),
        CardSeed("Story 1 subtask 3", parent="Story 1", blocked_by=["Story 1 subtask 1"]),
    ])
    with_rows(w, story_row(
        w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main"),
        subtask_row(w, "Story 1 subtask 2", branch_of(w, "Story 1 subtask 1")),
    ))

    error = refused(w, CardShapeError, resumed)

    assert str(error) == named(
        "built work: card <Story 1 subtask 1> was built on main and the board now puts it after card <Story 1 subtask 2>",
        w.ids,
    )


def test_a_built_card_moved_to_another_milestone_refuses_the_resume():
    w = a_board(
        story(1, subtasks=2, first_status="done"),
        [CardSeed(ELSEWHERE), *story(5, milestone=ELSEWHERE), CardSeed("Moved card", parent="Story 5", status="done")],
    )
    with_rows(w, story_row(
        w, "Story 1", subtask_row(w, "Moved card", "main"),
        subtask_row(w, "Story 1 subtask 1", branch_of(w, "Moved card")),
    ))

    error = refused(w, CardShapeError, resumed)

    assert str(error) == named(
        "built work: card <Moved card>, which this run built under story <Story 1>, is now under another milestone;"
        " move it back",
        w.ids,
    )


def test_a_built_card_moved_to_another_story_refuses_the_resume():
    w = a_board(
        story(1, subtasks=2, first_status="done"),
        [
            *story(2, first_status="done"),
            CardSeed("Moved card", parent="Story 2", blocked_by=["Story 2 subtask 1"], status="done"),
        ],
    )
    with_rows(w, story_row(
        w, "Story 1", subtask_row(w, "Moved card", "main"),
        subtask_row(w, "Story 1 subtask 1", branch_of(w, "Moved card")),
    ))

    error = refused(w, CardShapeError, resumed)

    assert str(error) == named(
        "built work: card <Moved card>, which this run built under story <Story 1>, is now under story <Story 2>",
        w.ids,
    )


def test_the_refusal_comes_before_the_claim_check():
    w = an_open_card_before_a_built_one()
    held(w, card_claim(w.ids["Story 1 subtask 2"]))

    error = refused(w, CardShapeError, resumed)

    assert str(error) == named(OPEN_BEFORE_BUILT, w.ids)
```

Notes for the engineer:
- `refused(w, CardShapeError, resumed)` already asserts: no `git` ran, the clock was not read (`reads=0`), and the trail (store events, run row, card statuses and comments, refs, agent launches, commands) is unchanged. In the last test, `reads=0` is the proof that the claim check (which reads the clock) never ran.
- `a_board` seeds `MILESTONE_TITLE` first; every `parent`/`blocked_by` must name an earlier seed, which is why the seeds above are ordered as they are.
- Why each expected text holds (rules of `built_work_problems`' docstring, judged in row order): test 1, `Story 1 subtask 1` has the open `Story 1 new` before it (rule 4). Test 2, census order is subtask 2, subtask 1, subtask 3; subtask 1's base `main` does not end with subtask 2's short id (rule 5); subtask 2 is first and not judged. Test 3, `Moved card` is in `elsewhere` (rule 1); `Story 1 subtask 1` is now first. Test 4, `Moved card` is under `Story 2`, a census story other than its row's (rule 3); `Story 2` has no row and is not judged. Each seeded story is one valid chain, so `assert_card_shape` and `assert_no_open_outside_blockers` pass and the check is reached.

- [ ] **Step 2: Run the new tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_preflight_service.py -k "refuses_the_resume or comes_before_the_claim_check"`
Expected: 5 FAILED. The first four fail with `Failed: DID NOT RAISE <class '...CardShapeError'>` (the preflight accepts the board today); the last fails with `ClaimedError` raised instead of `CardShapeError`.

If any of them instead fails with `CardShapeError` or `StoryBlockedError` raised by the shape or outside-blocker check (a message that does not start with `built work: `), the seed is wrong: fix the seed so each story is one chain (spec §8); do not reorder the checks.

- [ ] **Step 3: Write the implementation**

In `unlit/modules/runs/application/services/milestone_preflight_service.py`:

3a. Change line 1 from

```python
from collections.abc import Mapping, Sequence
```

to

```python
from collections.abc import Iterator, Mapping, Sequence
```

3b. After line 6 (`from unlit.modules.runs.application.logic.built_tree import built_tree`) insert

```python
from unlit.modules.runs.application.logic.built_work import built_work_problems
```

so the block reads:

```python
from unlit.modules.runs.application.logic.assert_card_shape import assert_card_shape
from unlit.modules.runs.application.logic.built_tree import built_tree
from unlit.modules.runs.application.logic.built_work import built_work_problems
from unlit.modules.runs.application.logic.claim_keys import milestone_claims
```

3c. Change line 24 from

```python
from unlit.modules.runs.domain.errors import ClaimedError, NotResumableError
```

to

```python
from unlit.modules.runs.domain.errors import CardShapeError, ClaimedError, NotResumableError
```

3d. In `_plan`, replace

```python
            assert_card_shape(planned)
            assert_no_open_outside_blockers(roots, planned, plan.stories)
            tips = story_tips(plan.stories, branch_prefix=branch_prefix, base_branch=base_branch)
```

with

```python
            assert_card_shape(planned)
            assert_no_open_outside_blockers(roots, planned, plan.stories)
            if resumed is not None:
                problems = built_work_problems(plan, resumed, _outside(roots, tree))
                if problems:
                    raise CardShapeError("built work: " + "; ".join(problems))
            tips = story_tips(plan.stories, branch_prefix=branch_prefix, base_branch=base_branch)
```

3e. Append at the end of the file, after `_built`:

```python


def _outside(roots: Sequence[CardNode], tree: CardNode) -> set[str]:
    inside = set(_ids([tree]))
    return {card_id for card_id in _ids(roots) if card_id not in inside}


def _ids(cards: Sequence[CardNode]) -> Iterator[str]:
    for card in cards:
        yield card.id
        yield from _ids(card.children)
```

3f. In the `preflight` docstring, replace the line

```
        blocker reopened since; for a resumed story run, the read-only git of `StoryCensusService.story_plan` (each done
```

with

```
        blocker reopened since; for a resumed milestone run, `CardShapeError` whose text is `built work: ` and the texts
        of `built_work_problems` joined by `; `, given the ids of the board's cards outside the milestone, when a card it
        built has moved, a fresh run and a resumed story run making no such check; for a resumed story run, the
        read-only git of `StoryCensusService.story_plan` (each done
```

(The next docstring line, `or stale blocker's tip lookup, ...`, stays as it is.)

- [ ] **Step 4: Run the new tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_preflight_service.py -k "refuses_the_resume or comes_before_the_claim_check"`
Expected: 5 passed.

- [ ] **Step 5: Run the whole test file to prove nothing it holds broke**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_preflight_service.py`
Expected: all passed, including `test_a_run_whose_board_nobody_edited_plans_as_before`, `test_a_resumed_story_run_reads_the_board_as_it_is`, the canceled / renamed / missed-mark / put-back-to-`todo` tests and `test_a_story_blocked_by_an_open_story_of_another_milestone_is_refused_before_git`. If the unedited-board test fails, stop and say so (spec §8).

- [ ] **Step 6: Lint, architecture check and size**

Run: `uv run ruff check unlit/modules/runs/application/services/milestone_preflight_service.py tests/modules/runs/application/services/test_milestone_preflight_service.py`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no violation and no `strict:` finding.

Run: `git diff -M --numstat`
Expected: the two files, together well under 300 changed lines (about 25 + about 120).

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/milestone_preflight_service.py tests/modules/runs/application/services/test_milestone_preflight_service.py
git commit -m "feat(runs): a resumed milestone run refuses built work that moved"
```

(The workflow adds the `Plan-Hash` trailer where it needs one; keep the commit to these two files.)

---

## Self-review against the spec

- §4.1 check after census, shape and outside-blocker checks, before claim check: Step 3d places it after `assert_no_open_outside_blockers` in `_plan`, which `preflight` calls before `live_claim`; Task 1 test 5 pins the order.
- §4.2 `elsewhere` = every card of `roots` at any depth not in the tree: `_outside`/`_ids` in 3e; test 3 (two levels deep) and test 4 (milestone sibling not in `elsewhere`) pin it.
- §4.3 text `built work: ` + `"; ".join(problems)` in the given order: 3d; every test compares the whole message.
- §4.4 nothing written, no git, clock unread: `refused` asserts all of it.
- §4.5 fresh run and resumed story run skip the check: guard `resumed is not None` inside the branch a story run never enters; existing tests kept green (Step 5).
- §4.6 unedited board planned as before: existing test, Step 5.
- Order of refusals: shape and outside-blocker checks run first (unchanged code above the new lines); claim check after (test 5).
- Docstring: 3f, contract only, between the outside-blocker clause and the `ClaimedError` clause.
- §5 shape: imports, private walk, no `_walk` import, no new service, no new file.
- §6 tests 1-4: present with the spec's boards, rows and expected texts; one extra test (moved to another story) from the Review Focus.
- Placeholders: none. Names: `built_work_problems`, `CardShapeError`, `_outside`, `_ids`, `OPEN_BEFORE_BUILT`, `an_open_card_before_a_built_one` are used consistently.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 150906dc -->
