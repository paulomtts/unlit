# 3.1 runs: a plan that would build a built card again on a base that does not hold its branch's is refused — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** a resume (and a replan of a live run, which plans through the same preflight) refuses a plan that would
build a built card again on a base that does not hold the base its branch was cut from, with one text per such card,
reading names only, no git.

**Architecture:** a new frozen value `ForeignCut` in `unlit/modules/runs/domain/census.py`; a new pure rule file
`unlit/modules/runs/application/logic/foreign_cuts.py` with `foreign_cuts(census, run, elsewhere)` (which cards, by a
downward walk over branch names compared by their last 8 characters) and `foreign_cut_text(cut)`; one more refusal in
`MilestonePreflightService._plan`, right after `built_work_problems` and before the `stack:` checks.

**Tech Stack:** Python 3.13, pytest (+ xdist), `uv`, `ruff`, `xarch`; real `git` and SQLite in the test sandbox of
`tests/fakes/edges.py` for the integration tier.

**Spec:** `docs/superpowers/specs/3-1-runs-a-plan-that-92f59208.md`, copied in full under "The spec" at the end.
Parent plan `docs/superpowers/plans/2026-12-30-small-faults.md` (card 1.1, lines 238 onwards), parent design
`docs/superpowers/specs/2026-12-30-small-faults-design.md` section 3. Where they differ, the spec (which follows the
card) is right.

**How this plan was checked.** Every code block below was written into this worktree and run before the plan was
saved, then taken out again: with the stub of Task 1 Step 1, the 14 `[]` rows pass and the 9 cut rows and the text test
fail; with the code, all 24 tests of `test_foreign_cuts.py` pass; three mutants each turn exactly their guards red
(`bases` rows read by step 1 → `second-blocker-gives-a-merged-base` and `a-merged-base-in-the-middle-of-the-walk`;
"judged" as `has_begun` → `a-started-card`, `a-stopped-card`, `an-escalated-card`; no step 3 → those two merged rows
and `a-blocker-with-no-cards-under-a-merged-base`). Without the preflight change the first new preflight test fails
and the other two pass; with it all three pass. The four files of spec 3 (304 tests) pass with `-n 4`; `uv run ruff
check` and `uv run xarch check --strict` are green. `git diff -M --numstat` (README not counted) is 292 lines.

---

## Global Constraints

- Gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`, all green with this card alone.
  In this card's steps run only the four files of spec 3: `uv run pytest -q -n 4
  tests/modules/runs/application/logic/test_foreign_cuts.py tests/modules/runs/application/logic/test_built_work.py
  tests/modules/runs/application/services/test_milestone_preflight_service.py
  tests/modules/runs/application/services/test_milestone_run_service.py` (about 2 minutes), never the whole suite; the
  verify step runs the full gate.
- `uv run xarch where` for both new files and `uv run xarch check --strict` before anything is written (Task 1 Step 0).
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; update the docstring of everything
  whose contract changes (`preflight`).
- No at sign before a name in a comment, a commit message or a test text.
- Tests: no sleep, no wall clock, files only under `tmp_path` or the sandbox of `tests/fakes/edges.py`; never the real
  `unlit` store; never start, pause, resume, cancel or reset a run.
- Line length is 140 (`ruff.toml`).
- Do not change by one line: `built_work.py`, `test_built_work.py`, `tests/recordings/`, the slot line's files,
  `architecture/`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `uv.lock`, `tests/fakes/`. No existing test
  is edited; new preflight tests are appended at the end of the file.
- About 300 counted lines by `git diff -M --numstat` (README, plans and specs not counted): this plan comes to 292.
  If you pass about 300, stop and report (spec 5); the split is Task 1 (ForeignCut, the walk, the logic table), then
  Task 2 (the preflight, its tests, the README).
- Commits carry the `Plan-Hash` trailer of this plan (the shepherd gives its value) and end with
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

1. Several judged cards across stories: the order is `run.stories`, then each story row's subtask rows. Pinned by the
   row `two-cuts-in-the-order-of-the-rows` (Task 1).
2. A merged base reached in the middle of the walk, not only as the plan's base: step 3 answers there too and the
   `bases` resolver rows stay out of step 1. Pinned by `second-blocker-gives-a-merged-base` and the added row
   `a-merged-base-in-the-middle-of-the-walk` (31 on the merged base, the judged card 32 on 21's branch; Task 1).
3. A branch shorter than 8 characters (`main`): `"main"[-8:]` equals no short id, and `main` as the plan's base reads
   nothing in the walk. Pinned by `first-card-after-a-deleted-built-card` and `first-card-of-a-story-unblocked-since`
   (Task 1).
4. A census story whose root is `merged` and one of whose blockers has no subtasks: `story_tip` falls back to that
   blocker's root and the walk does not raise. Pinned by the added row `a-blocker-with-no-cards-under-a-merged-base`
   (Task 1).
5. The refusal comes before the claim check and asks no git: the first preflight test of Task 2 holds a live claim of
   another run on the judged card and still gets `CardShapeError`, with `refused` checking no git, no clock read and an
   unchanged trail.

---

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/runs/domain/census.py` | Modify: append `ForeignCut` after `StackLink` | the value one refusal names |
| `unlit/modules/runs/application/logic/foreign_cuts.py` | Create | the rule `foreign_cuts` and its text `foreign_cut_text` |
| `tests/modules/runs/application/logic/test_foreign_cuts.py` | Create | unit tier: the Given / When / Then table and the text |
| `unlit/modules/runs/application/services/milestone_preflight_service.py` | Modify: imports, `preflight` docstring, `_plan` | the refusal, in its order |
| `tests/modules/runs/application/services/test_milestone_preflight_service.py` | Modify: append at the end | integration tier: refusal, precedence, no check elsewhere |
| `README.md` | Modify: four table rows, two new rows | what a person reads |

---

### Task 1: `ForeignCut`, `foreign_cuts`, `foreign_cut_text` and the logic table

**Files:**
- Modify: `unlit/modules/runs/domain/census.py` (append after `StackLink`, the last class, line 75)
- Create: `unlit/modules/runs/application/logic/foreign_cuts.py`
- Test: `tests/modules/runs/application/logic/test_foreign_cuts.py`

**Interfaces:**
- Consumes (existing): `stack_bases(story, stories_by_id, prefix, base_branch) -> dict[str, str]`,
  `story_root(...) -> RootPlan` (`.kind`, `.branch`, `.blockers`), `story_tip(...) -> str`,
  `subtask_branch(prefix, subtask) -> str`, `base_branch_name(prefix, story) -> str` (all `stack_geometry.py`);
  `has_begun(row) -> bool` (`recorded_work.py`); `is_finished`, `is_out_of_play` (`card_status.py`);
  `INTEGRATE_STORY_ID` (`domain/integration.py`), `BASES_STORY_ID` (`domain/bases.py`),
  `resolver_card_id(story_id) -> str` (`merged_base.py`, tests only).
- Produces: `ForeignCut(card_id: str, branch: str, recorded: str, planned: str)` (frozen dataclass, fields in that
  order) in `unlit.modules.runs.domain.census`; `foreign_cuts(census: Census, run: Run, elsewhere: Collection[str]) ->
  list[ForeignCut]` and `foreign_cut_text(cut: ForeignCut) -> str` in
  `unlit.modules.runs.application.logic.foreign_cuts`.

- [ ] **Step 0: Ask the architecture where the files go**

Run: `uv run xarch where unlit/modules/runs/application/logic/foreign_cuts.py` and
`uv run xarch where tests/modules/runs/application/logic/test_foreign_cuts.py`, then `uv run xarch check --strict`.
Expected: `application/logic/` in module `runs` (may import its own module's `application/logic/` and `domain/`,
`kernel/`, `kernel/logic/`), tested by the unit tier file named; the check is green before you start.

- [ ] **Step 1: Add `ForeignCut` and a stub of the rule**

Append to `unlit/modules/runs/domain/census.py` (the file already imports `dataclass`):

```python

@dataclass(frozen=True)
class ForeignCut:
    """A card a run built that a new plan would build again on a base that does not hold the one its branch was cut from.

    `card_id` is the card's full id, `branch` its row's branch, `recorded` its row's base branch and `planned` the base
    the plan gives it.
    """

    card_id: str
    branch: str
    recorded: str
    planned: str
```

Create `unlit/modules/runs/application/logic/foreign_cuts.py` with this stub (it is replaced whole in Step 4):

```python
from collections.abc import Collection

from unlit.modules.runs.domain.census import Census, ForeignCut
from unlit.modules.runs.domain.models import Run


def foreign_cuts(census: Census, run: Run, elsewhere: Collection[str]) -> list[ForeignCut]:
    """One `ForeignCut` per card the plan `census` would build again on a base that does not hold the one its branch was
    cut from."""
    return []


def foreign_cut_text(cut: ForeignCut) -> str:
    """The text that names `cut`."""
    return ""
```

- [ ] **Step 2: Write the test file**

Create `tests/modules/runs/application/logic/test_foreign_cuts.py` with exactly this content. Each expectation was
checked by hand against the rule of spec 2.2 (the walk is worked out for every row under "Why each row answers what it
does" below); a row whose expectation turns out wrong by the rule is a finding to report, not to adapt silently.

```python
from copy import deepcopy

import pytest

from tests.modules.runs.builders import a_phase_run, a_plan_id, a_plan_story, a_plan_subtask, a_run, a_story_run, a_subtask_run
from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.foreign_cuts import foreign_cut_text, foreign_cuts
from unlit.modules.runs.application.logic.merged_base import resolver_card_id
from unlit.modules.runs.application.logic.stack_geometry import base_branch_name, subtask_branch
from unlit.modules.runs.domain.bases import BASES_STORY_ID
from unlit.modules.runs.domain.census import Census, ForeignCut, StoryPlan
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun


def on(n: int) -> str:
    return f"m1/task-{short_id(a_plan_id(n))}"


def a_row(n: int, base: str = "main", status: str = "done") -> SubtaskRun:
    return a_subtask_run(a_plan_id(n), status).model_copy(update={"base_branch": base, "branch": on(n)})


def rows(story: int, *subtasks: SubtaskRun) -> StoryRun:
    return a_story_run(a_plan_id(story), list(subtasks))


def story(n: int, *subtasks: tuple[int, str], blocked_by: tuple[int, ...] = ()) -> StoryPlan:
    return a_plan_story(n, [a_plan_subtask(m, status) for m, status in subtasks], "in_progress", [a_plan_id(k) for k in blocked_by])


def a_census(*stories: StoryPlan) -> Census:
    return Census(milestone_title="milestone 1", stories=list(stories))


def built_again(n: int, base: str) -> SubtaskRun:
    return a_row(n, base, "pending").model_copy(update={"phases": [a_phase_run("explore")]})


def planned(n: int) -> str:
    return subtask_branch("m1", a_plan_subtask(n))


def merged(n: int) -> str:
    return base_branch_name("m1", story(n))


def cut(n: int, recorded: str, plan_base: str) -> ForeignCut:
    return ForeignCut(a_plan_id(n), on(n), recorded, plan_base)


def resolver(n: int, base: str) -> StoryRun:
    row = SubtaskRun(card_id=resolver_card_id(a_plan_id(n)), branch=merged(n), base_branch=base, status="done")
    return a_story_run(BASES_STORY_ID, [row])


def board_a(twelve: SubtaskRun | None = None) -> list[StoryRun]:
    return [rows(1, a_row(11), a_row(12, on(11)) if twelve is None else twelve)]


A_12 = a_census(story(1, (12, "todo")))


@pytest.mark.parametrize("census, stories, elsewhere, expected", [
    pytest.param(A_12, board_a(), (), [cut(12, on(11), "main")], id="first-card-after-a-deleted-built-card"),
    pytest.param(a_census(story(1, (11, "done")), story(2, (21, "todo"))), [rows(1, a_row(11)), rows(2, a_row(21, on(11)))], (),
                 [cut(21, on(11), "main")], id="first-card-of-a-story-unblocked-since"),
    pytest.param(a_census(story(1, (11, "done"), (13, "todo"))), [rows(1, a_row(11), a_row(12, on(11)), a_row(13, on(12)))], (),
                 [cut(13, on(12), planned(11))], id="later-card-after-a-deleted-built-card"),
    pytest.param(a_census(story(1, (11, "done")), story(2, (21, "done"), blocked_by=(1,)), story(3, (31, "todo"), blocked_by=(2,))),
                 [rows(1, a_row(11)), rows(2, a_row(21)), rows(3, a_row(31, on(11)))], (),
                 [cut(31, on(11), planned(21))], id="the-card-now-before-it-was-built-elsewhere"),
    pytest.param(A_12, board_a(built_again(12, on(11))), (), [cut(12, on(11), "main")], id="a-built-card-taken-up-again-and-not-started"),
    pytest.param(a_census(story(1, (11, "done")), story(2, (21, "done")), story(3, (31, "todo"), blocked_by=(1,))),
                 [rows(1, a_row(11)), rows(2, a_row(21)), rows(3, a_row(31, merged(3)))], (),
                 [cut(31, merged(3), planned(11))], id="merged-base-given-up-for-one-blocker"),
    pytest.param(a_census(story(2, (21, "todo"), blocked_by=(1,))), [rows(1, a_row(11)), rows(2, a_row(21, on(11)))], (),
                 [cut(21, on(11), "main")], id="blocker-merged-into-the-base-and-archived"),
    pytest.param(a_census(story(1, (11, "done"), (12, "done"), (13, "todo")), story(2, (21, "todo"), blocked_by=(1,))),
                 [rows(1, a_row(11), a_row(12, on(11))), rows(2, a_row(21, on(12)))], (), [], id="blocker-story-gained-a-card"),
    pytest.param(a_census(story(1, (11, "done")), story(2, (21, "todo"), blocked_by=(1,))), [rows(1, a_row(11)), rows(2, a_row(21))],
                 (), [], id="new-edge-onto-a-story"),
    pytest.param(a_census(story(1, (11, "done")), story(2, (21, "done")), story(3, (31, "todo"), blocked_by=(1, 2))),
                 [rows(1, a_row(11)), rows(2, a_row(21)), rows(3, a_row(31, on(21))), resolver(3, on(11))], (), [],
                 id="second-blocker-gives-a-merged-base"),
    pytest.param(a_census(story(1, (11, "done")), story(2, (21, "done")), story(3, (31, "done"), (32, "todo"), blocked_by=(1, 2))),
                 [rows(1, a_row(11)), rows(2, a_row(21)), rows(3, a_row(31, merged(3)), a_row(32, on(21))), resolver(3, on(11))], (),
                 [], id="a-merged-base-in-the-middle-of-the-walk"),
    pytest.param(a_census(story(1), story(2, (21, "done")), story(3, (31, "todo"), blocked_by=(1, 2))),
                 [rows(2, a_row(21)), rows(3, a_row(31, on(21)))], (), [], id="a-blocker-with-no-cards-under-a-merged-base"),
    pytest.param(a_census(story(1, (11, "done"), (12, "todo"))), [rows(1, a_row(11), a_row(12, planned(11)))], (), [], id="same-base"),
    pytest.param(a_census(story(1, (11, "done"), (12, "todo"))), [rows(1, a_row(11), a_row(12, on(11)))], (), [],
                 id="a-branch-under-an-older-title-is-the-same-card"),
    pytest.param(A_12, board_a(a_row(12, on(11), "started")), (), [], id="a-started-card"),
    pytest.param(A_12, board_a(a_row(12, on(11), "stopped")), (), [], id="a-stopped-card"),
    pytest.param(A_12, board_a(a_row(12, on(11), "escalated")), (), [], id="an-escalated-card"),
    pytest.param(a_census(story(1, (12, "done"))), board_a(), (), [], id="finished-card"),
    pytest.param(A_12, board_a(a_row(12, on(11), "pending")), (), [], id="card-not-begun"),
    pytest.param(A_12, board_a(), (a_plan_id(12),), [], id="card-in-play-elsewhere"),
    pytest.param(A_12, [rows(1, a_row(11)), a_story_run(INTEGRATE_STORY_ID, [a_row(12, on(11))])], (), [], id="rows-of-integrate"),
    pytest.param(a_census(story(1, (11, "done"), (12, "done"), (13, "todo"))),
                 [rows(1, a_row(11, on(12)), a_row(12, on(11)), a_row(13, on(99)))], (),
                 [cut(13, on(99), planned(12))], id="rows-that-name-each-other"),
    pytest.param(a_census(story(1, (12, "todo")), story(2, (21, "todo"))), [*board_a(), rows(2, a_row(21, on(12)))], (),
                 [cut(12, on(11), "main"), cut(21, on(12), "main")], id="two-cuts-in-the-order-of-the-rows"),
])
def test_the_built_cards_a_plan_would_build_again_on_a_base_that_does_not_hold_their_branch_s(census, stories, elsewhere, expected):
    run = a_run(stories)
    before = deepcopy((census, run, elsewhere))

    result = foreign_cuts(census, run, elsewhere)

    assert (result, (census, run, elsewhere)) == (expected, before)


def test_the_text_names_the_card_its_branch_and_both_bases():
    text = foreign_cut_text(ForeignCut(a_plan_id(12), on(12), on(11), "main"))

    assert text == (
        "card 0000000c-0000-4000-8000-000000000000, which this run already built on branch m1/task-0000000c, is open again;"
        " its branch was cut from m1/task-0000000b and the board now puts it on main, which does not hold m1/task-0000000b;"
        " set it done again to keep its work and add a new card after it for the change, or put the cards and blockers"
        " before it back as they were"
    )
```

Why each row answers what it does (stories 1 = A, 2 = B, 3 = C; `s(n)` is the short id of card `n`; the run's base
is `main`, its prefix `m1`; "held" means the recorded base was reached):

- `first-card-after-a-deleted-built-card`: 12 open, row `done`; recorded `on(11)`, planned `main`; `main` is no row,
  card or merged base → not held → cut.
- `first-card-of-a-story-unblocked-since`: same for 21, whose story B lost its blocker → cut.
- `later-card-after-a-deleted-built-card`: 13 planned on `planned(11)`; walk `s(11)` (row 11) → `main`; `s(12)` never
  reached → cut with `planned(11)`.
- `the-card-now-before-it-was-built-elsewhere`: 31 planned on B's tip `planned(21)`; `s(21)` → `main` → cut.
- `a-built-card-taken-up-again-and-not-started`: a `pending` row with a phase is judged → cut, as the first row.
- `merged-base-given-up-for-one-blocker`: C now has one blocker, planned on `planned(11)` → `main`; `merged(3)` is
  not reached → cut.
- `blocker-merged-into-the-base-and-archived`: A is not in the census, so B roots on `main` → cut.
- `blocker-story-gained-a-card`: 21 planned on A's tip `planned(13)`; 13 has no row → step 2: `planned(12)` →
  `s(12)` = recorded → held.
- `new-edge-onto-a-story`: recorded `main` = the run's base → held.
- `second-blocker-gives-a-merged-base`: 31 planned on `merged(3)`; step 1 ignores the `bases` row; step 3 →
  `main`, `planned(11)`, `planned(21)` → `s(21)` = recorded → held.
- `a-merged-base-in-the-middle-of-the-walk`: 32 planned on `planned(31)`; row 31 → `merged(3)`; step 3 → `planned(21)`
  → held. Read by step 1 the `bases` row would give `on(11)` alone and refuse.
- `a-blocker-with-no-cards-under-a-merged-base`: A has no subtasks, its tip is its root `main`; step 3 → `main`,
  `main`, `planned(21)` → held, nothing raises.
- `same-base`, `a-branch-under-an-older-title-is-the-same-card`: recorded and planned end in `s(11)` → held.
- `a-started-card`, `a-stopped-card`, `an-escalated-card`, `card-not-begun`: the row is not judged.
- `finished-card`: 12 is `done` on the board → not judged. `card-in-play-elsewhere`: in `elsewhere` → not judged.
- `rows-of-integrate`: 12's only row is under `integrate` → not judged.
- `rows-that-name-each-other`: 13 planned on `planned(12)`; `s(12)` → `on(11)`; `s(11)` → `on(12)`; `s(12)` seen →
  end, `s(99)` never reached → cut.
- `two-cuts-in-the-order-of-the-rows`: 12 (story row A) then 21 (story row B), both planned on `main`.

- [ ] **Step 3: Run the tests: the guards pass, the rest fail**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_foreign_cuts.py`
Expected: `10 failed, 14 passed`. The 14 passing are the `[]` rows (`blocker-story-gained-a-card`,
`new-edge-onto-a-story`, `second-blocker-gives-a-merged-base`, `a-merged-base-in-the-middle-of-the-walk`,
`a-blocker-with-no-cards-under-a-merged-base`, `same-base`, `a-branch-under-an-older-title-is-the-same-card`,
`a-started-card`, `a-stopped-card`, `an-escalated-card`, `finished-card`, `card-not-begun`, `card-in-play-elsewhere`,
`rows-of-integrate`); the 10 failing are the 9 rows that expect a cut and
`test_the_text_names_the_card_its_branch_and_both_bases`.

- [ ] **Step 4: Write the rule**

Replace the whole of `unlit/modules/runs/application/logic/foreign_cuts.py` with:

```python
from collections.abc import Collection

from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.application.logic.recorded_work import has_begun
from unlit.modules.runs.application.logic.stack_geometry import stack_bases, story_root, story_tip, subtask_branch
from unlit.modules.runs.domain.bases import BASES_STORY_ID
from unlit.modules.runs.domain.census import Census, ForeignCut, SubtaskPlan
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID
from unlit.modules.runs.domain.models import Run, SubtaskRun


def foreign_cuts(census: Census, run: Run, elsewhere: Collection[str]) -> list[ForeignCut]:
    """One `ForeignCut` per card the plan `census` would build again on a base that does not hold the one its branch was
    cut from, in the order of `run.stories` and of their subtask rows; `[]` when there is none.

    A card is judged when it is a subtask of a story of `census`, neither finished nor out of play, not in `elsewhere`,
    and its row stands under a story row other than `integrate` and is `done`, or `pending` with a phase. Its recorded
    base is its row's `base_branch`, its plan's base the base `stack_bases` gives it. Two branches are the same when
    their last 8 characters are equal. The plan's base holds the recorded one when that is the same as `run.base_branch`,
    as the plan's base, or as a branch the plan's base stands on, read downwards: a branch the same as the branch of a
    begun row under a story row other than `integrate` and `bases` stands on that row's `base_branch`; else one the same
    as the branch of a card of `census` with no such row on the base `stack_bases` gives that card; else one the same as
    the merged base of a story of `census` on `run.base_branch` and the `story_tip` of each of that story's blockers;
    else on nothing. A branch already read is not read again. No argument is changed and nothing else is read.
    """
    cards, bases, under = _places(census, run)
    cuts: list[ForeignCut] = []
    for story_row in run.stories:
        for row in story_row.subtasks if story_row.card_id != INTEGRATE_STORY_ID else ():
            card = cards.get(row.card_id)
            if card is not None and _judged(row, card, elsewhere) and not _holds(bases[card.id], row.base_branch, run.base_branch, under):
                cuts.append(ForeignCut(card.id, row.branch, row.base_branch, bases[card.id]))
    return cuts


def foreign_cut_text(cut: ForeignCut) -> str:
    """The text that names `cut`, its ids and branches in full, and the two ways out."""
    return (
        f"card {cut.card_id}, which this run already built on branch {cut.branch}, is open again; its branch was cut from "
        f"{cut.recorded} and the board now puts it on {cut.planned}, which does not hold {cut.recorded}; set it done again "
        "to keep its work and add a new card after it for the change, or put the cards and blockers before it back as they "
        "were"
    )


def _judged(row: SubtaskRun, card: SubtaskPlan, elsewhere: Collection[str]) -> bool:
    is_open = not is_finished(card.status) and not is_out_of_play(card.status)
    return is_open and card.id not in elsewhere and (row.status == "done" or (row.status == "pending" and bool(row.phases)))


def _places(census: Census, run: Run) -> tuple[dict[str, SubtaskPlan], dict[str, str], dict[str, tuple[str, ...]]]:
    prefix, base = run.branch_prefix, run.base_branch
    by_id = {story.id: story for story in census.stories}
    begun = [
        row for story in run.stories if story.card_id not in (INTEGRATE_STORY_ID, BASES_STORY_ID)
        for row in story.subtasks if has_begun(row)
    ]
    rowed = {row.card_id for row in begun}
    under = {row.branch[-8:]: (row.base_branch,) for row in begun}
    cards = {subtask.id: subtask for story in census.stories for subtask in story.subtasks}
    bases = {card: branch for story in census.stories for card, branch in stack_bases(story, by_id, prefix, base).items()}
    for card in cards.values():
        if card.id not in rowed:
            under.setdefault(subtask_branch(prefix, card)[-8:], (bases[card.id],))
    for story in census.stories:
        root = story_root(story, by_id, prefix, base)
        if root.kind == "merged":
            under.setdefault(root.branch[-8:], (base, *(story_tip(by_id[each], by_id, prefix, base) for each in root.blockers)))
    return cards, bases, under


def _holds(planned: str, recorded: str, base: str, under: dict[str, tuple[str, ...]]) -> bool:
    target, seen, todo = recorded[-8:], set[str](), [planned]
    if target == base[-8:]:
        return True
    while todo:
        key = todo.pop()[-8:]
        if key == target:
            return True
        if key not in seen:
            seen.add(key)
            todo.extend(under.get(key, ()))
    return False
```

Notes for the reader of this code: `under` maps the last 8 characters of a branch to what it stands on, filled in the
order of the spec's steps with `setdefault`, so step 1 (a begun row outside `integrate` and `bases`) wins over step 2
(a census card with no such row, at the base `stack_bases` gives it), which wins over step 3 (a merged base: the run's
base and the `story_tip` of each blocker). `_holds` walks from the plan's base and stops on a key already seen.
Nothing is imported from `built_work.py`.

- [ ] **Step 5: Run the tests: all pass**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_foreign_cuts.py tests/modules/runs/application/logic/test_built_work.py`
Expected: all pass (24 in the new file; `test_built_work.py` unchanged and green).

Run: `uv run ruff check` and `uv run xarch check --strict`
Expected: `All checks passed!` and a green check (exit 0).

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/domain/census.py unlit/modules/runs/application/logic/foreign_cuts.py \
  tests/modules/runs/application/logic/test_foreign_cuts.py
git commit -m "feat(runs): foreign_cuts names the built cards a plan would build again on a base that does not hold their branch's" \
  -m "Plan-Hash: <the plan hash>" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: the preflight refuses a foreign cut, its tests and the README

**Files:**
- Modify: `unlit/modules/runs/application/services/milestone_preflight_service.py` (imports near line 13; `preflight`
  docstring lines 98-100; `_plan` lines 246-250)
- Test: `tests/modules/runs/application/services/test_milestone_preflight_service.py` (append at the end, after
  `test_a_built_card_set_back_to_todo_opens_its_done_story_again`)
- Modify: `README.md` (rows under "### A running milestone follows its board" and "### Changing the board of a paused
  run", and the table "The text says | It means | Way out")

**Interfaces:**
- Consumes: `foreign_cuts(census: Census, run: Run, elsewhere: Collection[str]) -> list[ForeignCut]` and
  `foreign_cut_text(cut: ForeignCut) -> str` from Task 1; in the test file the existing helpers `a_board`, `story`,
  `with_rows`, `story_row`, `subtask_row`, `branch_of`, `marked`, `held`, `card_claim`, `refused`, `resumed`,
  `refreshed`, `accepted`, `named`, `census_of`, `fresh_sandbox` (all already imported or defined in that file).
- Produces: `MilestonePreflightService.preflight` raises `CardShapeError("built work: " + "; ".join(foreign_cut_text(cut)
  for cut in cuts))` for a resumed milestone run when `built_work_problems` names nothing and `foreign_cuts` names
  something.

- [ ] **Step 1: Append the preflight tests**

Append exactly this at the end of `tests/modules/runs/application/services/test_milestone_preflight_service.py` (two
blank lines before the first `def`). No import is added: every name used is already in the file.

```python


def foreign_cut(card: str, branch: str, recorded: str, planned: str) -> str:
    return (
        f"card {card}, which this run already built on branch {branch}, is open again; its branch was cut from {recorded}"
        f" and the board now puts it on {planned}, which does not hold {recorded}; set it done again to keep its work and"
        " add a new card after it for the change, or put the cards and blockers before it back as they were"
    )


def built_on_story_1(*, story_run: bool = False) -> Wired:
    """`Story 1` with `Story 1 subtask 1` done, `Story 2` unblocked with `Story 2 subtask 1` open, and a run, of `Story 2`
    when `story_run`, whose rows record both done, `Story 2 subtask 1` on the branch of `Story 1 subtask 1`."""
    w = a_board(story(1, first_status="done"), story(2))
    with_rows(
        w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main")),
        story_row(w, "Story 2", subtask_row(w, "Story 2 subtask 1", branch_of(w, "Story 1 subtask 1"))),
        **({"story_id": w.ids["Story 2"]} if story_run else {}),
    )
    return w


def test_a_built_card_built_again_on_a_base_that_does_not_hold_its_branch_s_refuses_the_resume():
    w = built_on_story_1()
    held(w, card_claim(w.ids["Story 2 subtask 1"]))

    error = refused(w, CardShapeError, resumed)

    assert str(error) == "built work: " + foreign_cut(
        w.ids["Story 2 subtask 1"], branch_of(w, "Story 2 subtask 1"), branch_of(w, "Story 1 subtask 1"), "main",
    )


def test_built_work_texts_come_alone():
    w = a_board(story(1, subtasks=2, first_status="done"), story(2))
    marked(w, "Story 1 subtask 2", "done")
    with_rows(
        w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main"), subtask_row(w, "Story 1 subtask 2", "main")),
        story_row(w, "Story 2", subtask_row(w, "Story 2 subtask 1", branch_of(w, "Story 1 subtask 2"))),
    )

    error = refused(w, CardShapeError, resumed)

    assert str(error) == named(
        "built work: card <Story 1 subtask 2> and card <Story 1 subtask 1>, which the board now puts before it, were built"
        " side by side: neither holds the other's work; cancel card <Story 1 subtask 1>, which leaves its work out, and"
        " add it again after card <Story 1 subtask 2>",
        w.ids,
    )


def test_a_fresh_run_and_a_resumed_story_run_make_no_such_check():
    started = refreshed(built_on_story_1())
    fresh_sandbox()
    w = built_on_story_1(story_run=True)

    pre = accepted(w)

    assert [census_of(each)[w.ids["Story 2 subtask 1"]][0] for each in (started, pre)] == ["todo", "todo"]
```

What each test pins:

- `test_a_built_card_built_again_on_a_base_that_does_not_hold_its_branch_s_refuses_the_resume`: `Story 2 subtask 1`
  is `todo` on the board and `done` in the rows, on `Story 1 subtask 1`'s branch; `Story 2` has no blocker, so the
  plan puts it on `main`. The whole text is compared. Another run's live claim on `Story 2 subtask 1` would refuse with
  `ClaimedError` if the claim check came first; `refused` also checks no git ran, no clock was read and the trail did
  not change (Review Focus 5).
- `test_built_work_texts_come_alone`: both of `Story 1`'s cards were built side by side on `main`, which
  `built_work_problems` names by its rule 5, and `Story 2 subtask 1` is also a foreign cut. The text is the side-by-side
  text alone: no `; `, no foreign-cut text.
- `test_a_fresh_run_and_a_resumed_story_run_make_no_such_check`: the same board and rows; a fresh preflight and a
  resumed story run of `Story 2` are both accepted, and both plan `Story 2 subtask 1` as `todo`.

- [ ] **Step 2: Run them: the first fails, the guards pass**

Run: `uv run pytest -q tests/modules/runs/application/services/test_milestone_preflight_service.py -k "built_again_on_a_base or come_alone or make_no_such_check"`
Expected: `1 failed, 2 passed`; the failure is
`test_a_built_card_built_again_on_a_base_that_does_not_hold_its_branch_s_refuses_the_resume` with `DID NOT RAISE
<class '...CardShapeError'>`. If `test_built_work_texts_come_alone` fails on today's code, its expected text is wrong:
read the actual text from the failure, check it against rule 5 of `built_work_problems`' docstring, and report it.

- [ ] **Step 3: Refuse in the preflight**

In `unlit/modules/runs/application/services/milestone_preflight_service.py`:

a) Add the import after the `flatten_milestone` import (keep the sorted order):

```python
from unlit.modules.runs.application.logic.foreign_cuts import foreign_cut_text, foreign_cuts
```

b) In `MilestonePreflightService._plan`, replace

```python
                problems = built_work_problems(plan, resumed, _outside(roots, tree))
                if problems:
                    raise CardShapeError("built work: " + "; ".join(problems))
```

with

```python
                outside = _outside(roots, tree)
                problems = built_work_problems(plan, resumed, outside)
                if problems:
                    raise CardShapeError("built work: " + "; ".join(problems))
                cuts = foreign_cuts(plan, resumed, outside)
                if cuts:
                    raise CardShapeError("built work: " + "; ".join(foreign_cut_text(cut) for cut in cuts))
```

The `self._stack_warnings(...)` line after it stays as it is.

c) In the docstring of `preflight`, replace the line

```text
        built, or began, has moved, a fresh run and a resumed story run making no such check; for a resumed milestone run,
```

with

```text
        built, or began, has moved, then, when that names nothing, `CardShapeError` whose text is `built work: ` and the
        `foreign_cut_text` of each of `foreign_cuts` joined by `; `, given the same ids, for a card the run built that the
        plan would build again on a base that does not hold the one its branch was cut from, a fresh run and a resumed
        story run making no such check; for a resumed milestone run,
```

- [ ] **Step 4: Run the four files of the spec**

Run: `uv run pytest -q -n 4 tests/modules/runs/application/logic/test_foreign_cuts.py tests/modules/runs/application/logic/test_built_work.py tests/modules/runs/application/services/test_milestone_preflight_service.py tests/modules/runs/application/services/test_milestone_run_service.py`
Expected: `304 passed` (about 2 minutes). If an existing test of the preflight or of a whole run changes its answer,
stop and report the board (spec 5): it is a finding about the rule.

- [ ] **Step 5: The README**

Make these four edits in `README.md`; each table row stays one line.

a) Under "### A running milestone follows its board", row `| Delete a built card |`: at the end of its middle cell,
after "block that card by the one before, or the plan is refused.", add
" A built card after it that you also set back to `todo` is **refused**: its branch holds the deleted card's work."
(The row `| Cancel or archive a card an earlier run finished |` ends with the same words; do not touch it.)

b) Same table, row `| Set a built card back to `todo` |`: replace
"the card is built again when no built or started card stands after it, else the plan is **refused**." with
"the card is built again when no built or started card stands after it and what it now stands on holds what its branch
was cut from, else the plan is **refused**." (one line in the file).

c) Under "### Changing the board of a paused run", replace the row
`| Set a built card back to `todo` | Built again when no built or started card stands after it; else refused. |` with
`| Set a built card back to `todo` | Built again when no built or started card stands after it and what it now stands on holds what its branch was cut from; else refused. |`

d) In the table "| The text says | It means | Way out |", right after the row that starts
"| `card X is open and stands before card Y, which this run already started on branch B` |", insert these two rows:

```markdown
| `card X, which this run already built on branch B, is open again; its branch was cut from C and the board now puts it on D, which does not hold C` | X was built on work the board no longer puts under it. | Set X `done` again and add a new card after it for the change, or put the cards and blockers before X back. |
| `only N of M commits on B carry their Plan-Hash trailer` on a card that was built before | An older `unlit` built the card again on a branch that holds another card's work. | Cancel the card and add it again, then resume. Its work is left out, except what another story was already built on: that story keeps the older commits. |
```

The whole README diff, for checking (`git diff README.md` must show exactly this):

```diff
diff --git a/README.md b/README.md
index e725317f..9e17fc09 100644
--- a/README.md
+++ b/README.md
@@ -773,11 +773,11 @@ flags a card that was edited or canceled while it was built, as a milestone run
 | Cancel a story whose cards are all built, before Integrate starts | The run plans again without it. Its tip is not merged, and the report warns for each built card. |
 | Set an unstarted card `done` by hand | **Refused** unless its branch exists and holds the card before it. To skip a card, cancel it. |
 | Set a story `done` by hand while it has open cards | Its cards are built all the same, and the story is opened again. To skip the story, cancel it. |
-| Delete a built card | The run plans again without it. Its work is left out and the report warns `the work of card X is left out: ...`; when a built card stands on it, its work stays. When an unstarted card stands after it, block that card by the one before, or the plan is refused. |
+| Delete a built card | The run plans again without it. Its work is left out and the report warns `the work of card X is left out: ...`; when a built card stands on it, its work stays. When an unstarted card stands after it, block that card by the one before, or the plan is refused. A built card after it that you also set back to `todo` is **refused**: its branch holds the deleted card's work. |
 | Move a built card to another milestone | **Refused**: `card X, which this run built under story S, is now under another milestone`. The run waits. Move the card back, or cancel it to leave its work out. |
 | Swap two built cards, or move a built card to another story | **Refused** at the next replan, by the built rules of [Changing the board of a paused run](#changing-the-board-of-a-paused-run), and by `unlit resume` with the same text. When nothing else changes, the run does not plan again and integrates the card where it was built. |
 | Chain cards not started yet into another shape that reads in the same order, or move one before the card being built | When nothing else changes, the run does not plan again and finishes in the order it had. An `unlit resume` can refuse such a board, and says why. |
-| Set a built card back to `todo` | While its story's lane runs, the run writes `done` again when the lane ends (warning `mark_repaired`). After that lane ended, nothing happens by itself; at the next replan the card is built again when no built or started card stands after it, else the plan is **refused**. To be sure: `unlit pause`, set it, `unlit resume`. |
+| Set a built card back to `todo` | While its story's lane runs, the run writes `done` again when the lane ends (warning `mark_repaired`). After that lane ended, nothing happens by itself; at the next replan the card is built again when no built or started card stands after it and what it now stands on holds what its branch was cut from, else the plan is **refused**. To be sure: `unlit pause`, set it, `unlit resume`. |
 | Block a started story by another story | The run plans again. The story's unstarted cards wait for the new blocker: after it ended when it is open, not at all when it escalates. The story's stack does not move. |
 | Edit one story while another story has an old fault (a finished card of an earlier run whose branch is gone, a `done` story with a forgotten open card) | The run plans again for your edit. The old fault is a warning `board_fault_known`, and the `done` story stays closed. A resume after a kill judges everything in full and can refuse it. |
 | Add a card to a `done` story that also holds a forgotten open card | The story is opened again and both cards are built: the story gained an open card. |
@@ -869,7 +869,7 @@ board.
 | Set an unstarted card `done` by hand | Refused when an open card comes after it or it is the last of its story, unless its branch exists and holds the branch of the card before it. To skip a card, cancel it. |
 | Move an unstarted card to another story or milestone | Built where it now is; another milestone's run builds it, not this one. |
 | Move a built card to another story or milestone | Refused. |
-| Set a built card back to `todo` | Built again when no built or started card stands after it; else refused. |
+| Set a built card back to `todo` | Built again when no built or started card stands after it and what it now stands on holds what its branch was cut from; else refused. |
 
 When the board missed the `done` mark of a built card, the resume writes it and warns `re-applied the mark`. A run
 that ends `done` writes the mark itself before Integrate, for each card it built that the board still shows
@@ -887,6 +887,8 @@ cards it did not build, `card shape:` about the chain.
 | `card X, which this run built under story S, is now under story T` (or `under another milestone`) | X's work would leave S's stack | Move X back, or cancel it. Canceled away from S its work is left out, unless the text names a card that stands on it: then the work stays, and only a revert in a later card drops it |
 | `card X, which this run already started on branch B, was cut from C and the board now puts it after card Y` | X would not hold Y's work | Do what the text offers: move Y after X, or put the cards back, or cancel X and add it again as a new card in the same place, which is then built on Y |
 | `card X is open and stands before card Y, which this run already started on branch B` | X was built and is open again under a started card | Set X `done` to keep its work; or cancel Y and add it again, and X is built again first. When X's text changed too, X can then escalate with `SharedStaleBranchError`: set its old branch aside, as that text says |
+| `card X, which this run already built on branch B, is open again; its branch was cut from C and the board now puts it on D, which does not hold C` | X was built on work the board no longer puts under it. | Set X `done` again and add a new card after it for the change, or put the cards and blockers before X back. |
+| `only N of M commits on B carry their Plan-Hash trailer` on a card that was built before | An older `unlit` built the card again on a branch that holds another card's work. | Cancel the card and add it again, then resume. Its work is left out, except what another story was already built on: that story keeps the older commits. |
 | `card X is done, this run did not build it, and its branch B does not exist` | Nothing to stack on or integrate | Cancel X, and block the next card by the one before it |
 | `branch B of done card X, which this run did not build, does not hold C` | X was finished somewhere else in the tree | Merge C into B, or cancel X |
 | `card X is open and stands before card Y, which is already finished` | X would be built and not integrated | Move X after the finished cards |
```

- [ ] **Step 6: Lint, architecture, size**

Run: `uv run ruff check`, `uv run xarch check --strict`, and `git diff -M --numstat HEAD~1 -- . ':!README.md' ':!docs'`
(Task 1's commit and Task 2's uncommitted change against the commit before Task 1).
Expected: ruff `All checks passed!`; xarch exit 0; counted lines of both tasks about 292 (Task 1: 14 + 83 + 124;
Task 2: 12 + 59). Over about 300: stop and report (spec 5).

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/milestone_preflight_service.py \
  tests/modules/runs/application/services/test_milestone_preflight_service.py README.md
git commit -m "feat(runs): a resume refuses a plan that would build a built card again on a base that does not hold its branch's" \
  -m "Plan-Hash: <the plan hash>" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

## Self-review

- **Spec coverage.** 2.1 → Task 1 Step 1 (`ForeignCut`, four `str` fields in order, docstring, after `StackLink`).
  2.2 → Task 1 Step 4 (judged: census subtask, open by `card_status.py`, not in `elsewhere`, row not under
  `integrate`, `done` or `pending` with a phase; recorded and plan's base; the three steps in order, `bases` rows out
  of step 1, merged bases always by step 3; seen set; order of `run.stories`; nothing imported from `built_work.py`).
  2.3 → `foreign_cut_text`, and the text test written out in full. 2.4 → Task 2 Step 3 (`outside` once; built work
  first and alone; then foreign cuts; then `stack:`; docstring clause in its place). 2.5 → Task 2 Step 5. 3.1 → Task 1
  Step 2: every row of the spec's table with its id and expectation, plus two rows for Review Focus 2 and 4. 3.2 →
  Task 2 Step 1: the three tests, whole texts, appended. 3.3 → Task 1 Step 3 and Task 2 Step 2 (guards seen passing
  first). 4 → Global Constraints. 5 → Task 2 Steps 4 and 6, Global Constraints. 6 → Global Constraints and Review Focus.
- **Placeholders.** None but `<the plan hash>` in the commit commands, the value the workflow's `docs_commit` step
  records for this plan, which the shepherd supplies.
- **Type consistency.** `ForeignCut(card_id, branch, recorded, planned)`, `foreign_cuts(census, run, elsewhere)` and
  `foreign_cut_text(cut)` are the same in Task 1, Task 2 and the tests.
- **Review Focus.** Items 1-4 are rows of the Task 1 table (two added), item 5 the held claim and `refused` trail of
  Task 2's first test.
- **Helpers added beyond the spec's names:** `board_a`, `resolver` and `A_12` in the unit file (board a, a `bases`
  resolver row, board a's census), and `foreign_cut` and `built_on_story_1` in the preflight file (the 2.3 text, and the
  board and rows of spec 3.2's first test, with `story_run=True` recording the run as a story run of `Story 2`).

---

## The spec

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
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 28a8f1bd -->
