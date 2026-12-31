# 3.1 runs: a plan that would build a built card again on a base that does not hold its branch's is refused

Card `92f59208-9194-4c5d-98c9-f852ccb078a1`, plan card 1.1 of `docs/superpowers/plans/2026-12-30-small-faults.md`
(lines 238 onwards), parent design `docs/superpowers/specs/2026-12-30-small-faults-design.md` section 3 (lines
58-197). Where this spec and the plan or the design differ, the card decides; this spec follows the card.

## 1. Goal

A plan that would build a built card again on a base that does not hold the base its branch was cut from is refused
with one text per such card: by a replan of a live run (as `board_change_refused` and the comment on the milestone
card) and by `unlit resume` (as its refusal), with the same words. The rule reads names only: no git.

Why (design 3.1, lines 58-89): such a card's branch is checked out as it is, its commits are counted from the new
base, the other card's commits it holds carry no Plan-Hash, the review blocks and the run ends `escalated`; a resume
does the same.

## 2. Behaviour

### 2.1 The value `ForeignCut` (`unlit/modules/runs/domain/census.py`, after `StackLink`)

A frozen dataclass with four `str` fields, in this order:

| Field | Holds |
|---|---|
| `card_id` | the full id of the judged card |
| `branch` | the card's row's `branch` |
| `recorded` | the card's row's `base_branch` |
| `planned` | the base the plan gives the card |

Its docstring states this contract. It lives in `domain/` because in the review's sketch a `ForeignCut` in `logic/`
failed `xarch check` (card; plan card 1.1).

### 2.2 The rule `foreign_cuts(census: Census, run: Run, elsewhere: Collection[str]) -> list[ForeignCut]`

New file `unlit/modules/runs/application/logic/foreign_cuts.py` (`xarch where`: `application/logic/`, pure, may
import only the module's `logic/` and `domain/`, `kernel/`, `kernel/logic/`).

One `ForeignCut` per **judged** card whose plan's base does not **hold** its recorded base, in the order of
`run.stories` and, within a story row, of its subtask rows. No argument is changed. Nothing is read but the
arguments.

**Judged** (design F1.1, line 93; F1.2, line 98): a card is judged when all hold:

- it is a subtask of a story of `census`;
- it is open: neither finished (`is_finished`) nor out of play (`is_out_of_play`), by `card_status.py`;
- its id is not in `elsewhere`;
- its row stands under a story row of `run` whose `card_id` is not `INTEGRATE_STORY_ID`;
- that row is `done`, or is `pending` and holds at least one phase.

Never judged: a row `started`, `stopped` or `escalated` (the card goes on from its checkpoint, design 3.1 row s), a
`pending` row without a phase, a card with no row, a row under `integrate`, a row whose card is in no census story.

**Recorded base**: the row's `base_branch`. **Plan's base**: the value for the card in `stack_bases(story,
stories_by_id, run.branch_prefix, run.base_branch)` of the census story that holds it (`stack_geometry.py`).

**Holds** (design F1.3, lines 100-111). Two branches are *the same* when their last 8 characters are equal (the short
id of a card, or of a story for a merged base), as `built_work.py` matches them. The plan's base holds the recorded
base when the recorded base is the same as `run.base_branch`, or as the plan's base, or as a branch the plan's base
stands on. What a branch stands on is read downwards, one step at a time, each branch answering by the first that
fits:

1. it is the same as the branch of a row that `has_begun` (`recorded_work.py`), under any story row but
   `integrate` and `bases` (`BASES_STORY_ID`): that row's **recorded** `base_branch`, never the plan's;
2. it is the same as the branch of a card of `census` with no such row: the base `stack_bases` gives that card;
3. it is the same as the merged base (`base_branch_name`) of a story of `census` whose `story_root` is `merged`:
   `run.base_branch` and the `story_tip` of each of that root's blockers;
4. else: nothing.

The walk visits every branch reached (one step can give several), and a branch already seen is not read again, so
rows that name each other end the walk. A merged base is always read by step 3, also when the run holds a resolver
row for it: that row stands under `bases`, its branch is the merged base and its `base_branch` the first blocker's
tip only (`bases_service.py` `_resolve`, `merged_base.py` `resolver_subtask`); read by step 1 it would make a merged
base seem to hold its first blocker alone and refuse board f.

`built_work.py` and `test_built_work.py` are not changed by one line (card; design 3.3, line 141). The new file may
copy the shape of `built_work.py` (a private places value, `_is_open`) but not import its private names.

### 2.3 The text `foreign_cut_text(cut: ForeignCut) -> str` (same file)

Exactly this, on one line, ids and branches in full, as recorded and as planned (design 3.4, lines 143-152):

```
card <card_id>, which this run already built on branch <branch>, is open again; its branch was cut from <recorded> and the board now puts it on <planned>, which does not hold <recorded>; set it done again to keep its work and add a new card after it for the change, or put the cards and blockers before it back as they were
```

It offers no cancel: a canceled built card keeps its work in the stack.

### 2.4 The preflight (`unlit/modules/runs/application/services/milestone_preflight_service.py`)

In `MilestonePreflightService._plan`, branch `resumed is not None and recorded is not None` (today lines 246-250):

1. `outside = _outside(roots, tree)`, computed once and given to both rules.
2. `built_work_problems(plan, resumed, outside)`; when it names anything, `CardShapeError("built work: " + "; ".join(problems))`
   as today: its texts come first and **alone** (design F1.5, line 115).
3. Else `foreign_cuts(plan, resumed, outside)`; when it names anything, `CardShapeError("built work: " + "; ".join(foreign_cut_text(cut) for cut in cuts))`.
4. Else the `stack:` checks (`self._stack_warnings`) as today.

No git is read for the rule, nothing is written, the clock is not read: the refusal leaves the trail as it was (design
F1.6, line 117). A fresh run and a resumed story run make no such check. A replan of a live run plans through the
same preflight, so it answers the refusal as `board_change_refused` and in the comment on the milestone card with no
more code (design F1.4, line 112).

The docstring of `preflight` gains the refusal in its order: after the `built_work_problems` clause, "then, when
that names nothing, `CardShapeError` whose text is `built work: ` and the `foreign_cut_text` of each of
`foreign_cuts` joined by `; `, given the same ids, for a card the run built that the plan would build again on a base
that does not hold the one its branch was cut from", before the `stack:` clause.

### 2.5 README

Find each place by heading or bold first words; a paragraph line is at most 120 characters, a table row one line
(design 3.7, lines 176-197).

- "### A running milestone follows its board", row *Delete a built card*: append "A built card after it that you also
  set back to `todo` is **refused**: its branch holds the deleted card's work."
- Same table, row *Set a built card back to `todo`*: "the card is built again when no built or started card stands
  after it" goes on with " and what it now stands on holds what its branch was cut from", then ", else the plan is
  **refused**" as today.
- "### Changing the board of a paused run", row *Set a built card back to `todo`*: "Built again when no built or
  started card stands after it and what it now stands on holds what its branch was cut from; else refused."
- The table "The text says | It means | Way out", after the two `which this run already started` rows:
  - `` `card X, which this run already built on branch B, is open again; its branch was cut from C and the board now puts it on D, which does not hold C` `` | X was built on work the board no longer puts under it. | Set X `done` again and add a new card after it for the change, or put the cards and blockers before X back.
  - `` `only N of M commits on B carry their Plan-Hash trailer` on a card that was built before `` | An older `unlit` built the card again on a branch that holds another card's work. | Cancel the card and add it again, then resume. Its work is left out, except what another story was already built on: that story keeps the older commits.

## 3. Tests

Run only (step rule): `uv run pytest -q tests/modules/runs/application/logic/test_foreign_cuts.py
tests/modules/runs/application/logic/test_built_work.py
tests/modules/runs/application/services/test_milestone_preflight_service.py
tests/modules/runs/application/services/test_milestone_run_service.py`, `uv run ruff check`, `uv run xarch check
--strict`. The verify step runs the full gate.

### 3.1 Unit tier: `tests/modules/runs/application/logic/test_foreign_cuts.py` (new)

Tier: unit, because `foreign_cuts` and `foreign_cut_text` are pure functions of `logic/` over domain values; no port
is in sight (`xarch where`: unit tier, test code from `tests/modules/runs/` only).

Local helpers, re-declared as in `test_built_work.py` (a test file cannot be imported), from
`tests/modules/runs/builders.py` (`a_phase_run`, `a_plan_id`, `a_plan_story`, `a_plan_subtask`, `a_story_run`,
`a_subtask_run`, `a_run`; the run has base `main`, prefix `m1`):

- `on(n)`: `m1/task-<short_id(a_plan_id(n))>`, a row's branch;
- `a_row(n, base="main", status="done")`, `rows(story, *subtasks)`, `a_census(*stories)`,
  `built_again(n, base)` (`pending` with the phase `explore`), as there;
- `story(n, *subtasks, blocked_by=())`: as there, with `blocked_by` the ids `a_plan_id(k)` of the stories `k` given;
- `planned(n)`: `subtask_branch("m1", a_plan_subtask(n))`, the branch the plan derives for card `n`;
- `merged(n)`: `base_branch_name("m1", <story n>)`;
- `cut(n, recorded, planned)`: `ForeignCut(a_plan_id(n), on(n), recorded, planned)`.

Stories: 1 = A, 2 = B, 3 = C; card `k1`, `k2`... is under story `k`.

`test_the_built_cards_a_plan_would_build_again_on_a_base_that_does_not_hold_their_branch_s`: one Given / When / Then
table, params `census, stories, elsewhere, expected`, every row a `pytest.param` with its id, `expected` the whole
list. "Board a" below means census `A: 12 todo` (card 11 deleted), rows `A: a_row(11), a_row(12, on(11))`.

| id | census | rows | elsewhere | expected |
|---|---|---|---|---|
| `first-card-after-a-deleted-built-card` | board a | board a | — | `[cut(12, on(11), "main")]` |
| `first-card-of-a-story-unblocked-since` | A: 11 done; B: 21 todo | A: 11 on main; B: 21 on `on(11)` | — | `[cut(21, on(11), "main")]` |
| `later-card-after-a-deleted-built-card` | A: 11 done, 13 todo | A: 11 on main, 12 on `on(11)`, 13 on `on(12)` | — | `[cut(13, on(12), planned(11))]` |
| `the-card-now-before-it-was-built-elsewhere` | A: 11 done; B by A: 21 done; C by B: 31 todo | A: 11 on main; B: 21 on main; C: 31 on `on(11)` | — | `[cut(31, on(11), planned(21))]` |
| `a-built-card-taken-up-again-and-not-started` | board a | board a with `built_again(12, on(11))` | — | `[cut(12, on(11), "main")]` |
| `merged-base-given-up-for-one-blocker` | A: 11 done; B: 21 done; C by A: 31 todo | A: 11 on main; B: 21 on main; C: 31 on `merged(3)` | — | `[cut(31, merged(3), planned(11))]` |
| `blocker-merged-into-the-base-and-archived` | B by A: 21 todo, A not in the census | A: 11 on main; B: 21 on `on(11)` | — | `[cut(21, on(11), "main")]` |
| `blocker-story-gained-a-card` | A: 11 done, 12 done, 13 todo; B by A: 21 todo | A: 11 on main, 12 on `on(11)`; B: 21 on `on(12)` | — | `[]` |
| `new-edge-onto-a-story` | A: 11 done; B by A: 21 todo | A: 11 on main; B: 21 on main | — | `[]` |
| `second-blocker-gives-a-merged-base` | A: 11 done; B: 21 done; C by A and B: 31 todo | A: 11 on main; B: 21 on main; C: 31 on `on(21)`; `bases`: `SubtaskRun(card_id=resolver_card_id(a_plan_id(3)), branch=merged(3), base_branch=on(11), status="done")` | — | `[]` |
| `same-base` | A: 11 done, 12 todo | A: 11 on main, 12 on `planned(11)` | — | `[]` |
| `a-branch-under-an-older-title-is-the-same-card` | A: 11 done, 12 todo | A: 11 on main, 12 on `on(11)` (not `planned(11)`, same last 8) | — | `[]` |
| `a-started-card` | board a | board a, 12 `started` | — | `[]` |
| `a-stopped-card` | board a | board a, 12 `stopped` | — | `[]` |
| `an-escalated-card` | board a | board a, 12 `escalated` | — | `[]` |
| `finished-card` | board a with 12 `done` | board a | — | `[]` |
| `card-not-begun` | board a | board a, 12 `pending` with no phase | — | `[]` |
| `card-in-play-elsewhere` | board a | board a | `{a_plan_id(12)}` | `[]` |
| `rows-of-integrate` | board a | A: 11 on main; `integrate` (`a_story_run(INTEGRATE_STORY_ID, ...)`): 12 on `on(11)` | — | `[]` |
| `rows-that-name-each-other` | A: 11 done, 12 done, 13 todo | A: 11 on `on(12)`, 12 on `on(11)`, 13 on `on(99)` | — | `[cut(13, on(99), planned(12))]` |
| `two-cuts-in-the-order-of-the-rows` | A: 12 todo; B: 21 todo | A: 11 on main, 12 on `on(11)`; B: 21 on `on(12)` | — | `[cut(12, on(11), "main"), cut(21, on(12), "main")]` |

The last row is not named by the card; it pins the order of the contract (Review Focus 1). The engineer checks each
expectation by hand against the rule of 2.2 before trusting it; a row whose expectation turns out wrong by the rule is
a finding to report, not to adapt silently.

`test_the_text_names_the_card_its_branch_and_both_bases`: `foreign_cut_text(ForeignCut(a_plan_id(12), on(12),
on(11), "main"))` equals the text of 2.3 with those values, written out in full in the test.

### 3.2 Integration tier: added to `tests/modules/runs/application/services/test_milestone_preflight_service.py`

Tier: integration, because the refusal is the preflight's, read through the real wired program (`a_board`,
`with_rows`, `resumed`) with only the edges faked; `refused` also proves no git, no clock and no trace. Written as
`test_an_open_card_put_before_a_built_one_refuses_the_resume` (line 1140) is, with `with_rows`, `story_row`,
`subtask_row`, `refused`, `named`, `branch_of`, comparing the **whole** text. Appended at the end; no existing test is
edited. The table `test_a_refusal_leaves_nothing_behind` matches only a part of a text, so it cannot show that a text
comes alone: these are tests of their own.

- `test_a_built_card_built_again_on_a_base_that_does_not_hold_its_branch_s_refuses_the_resume` (fails today: the
  plan is accepted). `a_board(story(1, first_status="done"), story(2))`; rows: `Story 1`: `Story 1 subtask 1` done on
  `main`; `Story 2`: `Story 2 subtask 1` done on `branch_of(w, "Story 1 subtask 1")`. `refused(w, CardShapeError,
  resumed)` is `built work: ` + the 2.3 text with card `<Story 2 subtask 1>`, branch `branch_of(w, "Story 2 subtask
  1")`, recorded `branch_of(w, "Story 1 subtask 1")`, planned `main`.
- `test_built_work_texts_come_alone` (passes today: guard). `a_board(story(1, subtasks=2, first_status="done"),
  story(2))` with `Story 1 subtask 2` marked `done`; rows: `Story 1`: both subtasks done on `main` (side by side);
  `Story 2`: `Story 2 subtask 1` done on `branch_of(w, "Story 1 subtask 2")`. The refusal is `built work: ` and the
  side-by-side text of `built_work_problems` alone (by its rule 5: `card <Story 1 subtask 2> and card <Story 1
  subtask 1>, which the board now puts before it, were built side by side: neither holds the other's work; cancel
  card <Story 1 subtask 1>, which leaves its work out, and add it again after card <Story 1 subtask 2>`), with no
  `; ` and no foreign-cut text. The engineer confirms the exact text by running the test on today's code first.
- `test_a_fresh_run_and_a_resumed_story_run_make_no_such_check` (passes today: guard). The board and rows of the
  first test: a fresh preflight (`refreshed(w)`) and a resumed story run of `Story 2` (`with_rows(...,
  story_id=w.ids["Story 2"])`, `accepted(w)`) are both accepted.

### 3.3 Guards and the order of writing

Write the guards first and see them pass before the code: every `[]` row of 3.1 (they pass against an empty
function; they stand against a rule that refuses too much, and the rows for a started, a stopped and an escalated
card are the ones a wrong fix breaks), and the last two tests of 3.2. Every other named test fails before the code.
`test_built_work.py`, `test_milestone_run_service.py` and every existing test of `test_milestone_preflight_service.py`
keep their answers (design F1.7, line 118; 3.7, line 178).

## 4. Out of scope

- Whole runs with a built card set back (card 3.2, plan card 1.2).
- A run that already escalated by this fault: its row is `escalated` and not judged; the README row names the way out
  (design 3.5, lines 154-159).
- A git read for a blocker merged into the base and archived: that board is refused and the text's first way out
  works (design 3.3, line 135; 3.6, line 163).
- Any change to `built_work.py`, `test_built_work.py`, `tests/recordings/`, the slot line's files, `architecture/`,
  `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `uv.lock`, `tests/fakes/`.
- Nothing stored changes shape; no new command, option, event kind or exit code.

## 5. Stop and report

- An existing test of the preflight or of a whole run changes its answer: a board that worked is now refused. Report
  the board; it is a finding about the rule.
- The change passes about 300 lines by `git diff -M --numstat` (README, plans and specs not counted): stop there. The
  split is `ForeignCut`, the walk and the logic table; then the preflight, its tests and the README.
- A guard refuses and its `fix:` line asks for a change outside the card's files.
- The card contradicts the code.

## 6. For the planner

### Global constraints

- Gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`, all green with this card alone.
- `uv run xarch where` for both new files and `uv run xarch check --strict` before anything is written.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; update the docstring of everything whose
  contract changes (`preflight`).
- No at sign before a name in a comment, a commit message or a test text.
- Tests: no sleep, no wall clock, files only under `tmp_path` or the sandbox of `tests/fakes/edges.py`; never the real
  `unlit` store; never start, pause, resume, cancel or reset a run.
- About 205 counted lines: about 70 of code, 135 of tests.

### Review focus

1. Several judged cards across stories: the order is `run.stories` then their rows (row
   `two-cuts-in-the-order-of-the-rows`).
2. A merged base reached in the middle of the walk, not only as the plan's base: step 3 must answer there too and the
   `bases` rows must stay out of step 1 (row `second-blocker-gives-a-merged-base`; a planner may add a row where the
   merged base is the base of `31` and the judged card is `32`).
3. A row whose branch or base is shorter than 8 characters (`main`): matched by `[-8:]` it must not equal a card's
   short id, and `main` as the plan's base answers nothing in the walk (rows a, b).
4. A census story whose root is `merged` but which has no subtasks: `story_tip` of a blocker falls back to its root;
   the walk must not raise.
5. The refusal comes before the claim check and asks no git (the trail `refused` checks), as
   `test_a_built_work_refusal_wins_and_asks_no_git` shows for the existing texts.
