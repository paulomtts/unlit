# 1.5 runs: which finished cards must be looked up in git: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the frozen value `StackLink(card, before, needed)` to `unlit/modules/runs/domain/census.py` and one pure
function, `links_to_check(census, recorded) -> list[StackLink]`, in a new
`unlit/modules/runs/application/logic/stack_links.py`, each with its unit test.

**Architecture:** `StackLink` sits next to `SubtaskPlan` and `RecordedWork` in `census.py`. `links_to_check` walks
`census.stories` in order and, per story, its `subtasks` by index: a subtask that `is_finished` (from
`application/logic/card_status.py`) and is not a key of `recorded.branches` yields one `StackLink` whose `before` is
the slice before it reversed, and whose `needed` is "the next subtask is not finished" or, for the last subtask, "the
story id is in `recorded.stories`". Nothing calls the function yet (card 1.9 does).

**Tech Stack:** Python 3.13, frozen `dataclasses` (`Census`, `StoryPlan`, `SubtaskPlan`, `RecordedWork`), `pytest`
(`pytest.mark.parametrize` tables with `pytest.param(..., id=...)`), `uv`, `ruff` (line length 140), `xarch`.

**Spec:** `docs/superpowers/specs/1-5-runs-which-finished-3177906a.md`, prepended below in full.

## Global Constraints

- Every finished card this run did not build is looked up; a missing branch is refused when an unbuilt card would
  stack on it, or when it is the last card of a story this run has a row for; else it is left to Integrate (`R-LINK`).
- Every such card is looked up, not only the last one.
- `StackLink(card, before, needed)`, frozen, in `unlit/modules/runs/domain/census.py`; `before` nearest first.
- `links_to_check(census: Census, recorded: RecordedWork) -> list[StackLink]` in
  `unlit/modules/runs/application/logic/stack_links.py`.
- "Finished" is `is_finished` of `unlit/modules/runs/application/logic/card_status.py` (`done` or `merged`, any case);
  no set of statuses of its own.
- The seven test ids, verbatim: `every_finished_card_was_built_by_this_run`,
  `a_finished_card_before_an_open_one_is_needed`, `the_last_card_of_a_story_the_run_has_a_row_for_is_needed`,
  `the_last_card_of_a_story_the_run_has_no_row_for_is_not_needed`, `a_first_card_has_none_before_it`,
  `a_finished_card_between_two_finished_ones_is_looked_up_and_not_needed`, `the_cards_before_are_nearest_first`.
- Gates `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`; ≤300 changed lines (estimate
  about 200); no `#` comments in `unlit/` or `tests/`; contract-only docstrings; a new `logic/` file has its unit test
  in the same card.
- No edit of `SubtaskPlan`, `RecordedWork`, `card_status.py`, `unlit/modules/runs/domain/models.py`,
  `unlit/modules/runstore/domain/`, `live_board_service.py`, `board_preflight_service.py`,
  `board_milestone_service.py`, `board_run_service.py`, `tests/recordings/`, `tests/architecture/`, `ruff.toml`,
  `pyproject.toml`; no new event kind, run status, command or exit code.
- The function reads no board, run store, git or clock, raises nothing of its own and changes none of its arguments.
  It does not filter the census again (no `is_out_of_play` call). `recorded.kept` is not read.
- Files: modify `unlit/modules/runs/domain/census.py` and `tests/modules/runs/domain/test_census.py`; create
  `unlit/modules/runs/application/logic/stack_links.py` and `tests/modules/runs/application/logic/test_stack_links.py`.
  Touch nothing else; nothing is added to `tests/modules/runs/builders.py` or `tests/fakes/`.
- Stop and say so if the rule turns out to need a git answer, or if `git diff -M --numstat` passes 300 changed lines.

## Review Focus

1. Stories in two census stories, listed in an order that is not their id order: the answer follows `census.stories`,
   not ids or `recorded.stories`; pinned by row `two_stories_keep_their_order` (story 2 is listed before story 1).
2. `recorded` holding ids the census does not have, and a non-empty `kept`: ignored, the answer is what it would be
   without them; pinned by row `ids_the_census_does_not_hold_are_ignored` (`kept` names card 11, which is still looked
   up).
3. The next subtask in a status that is neither finished nor `todo` (`blocked`): it is "not finished", so the card is
   needed; pinned by row `a_next_card_in_another_status_is_not_finished`.
4. A finished card that carries a recorded `branch` from an earlier run: the link's `card` is the census's own
   `SubtaskPlan`, branch kept; pinned in row `the_cards_before_are_nearest_first` (card 13 carries a branch).
5. Arguments are left unchanged and empty inputs give `[]`: every row asserts `(census, recorded)` equals a deep copy
   taken before the call; rows `a_census_with_no_stories` and `a_story_with_no_subtasks` pin rule 6.

## The spec (prepended verbatim)

## 1.5 runs: which finished cards must be looked up in git

Card `3177906a`, plan key `live-board-2/stack-links`, plan task A3 (its `StackLink` and `links_to_check` half;
`built_work_problems` is the sibling card 1.4, `a7b44652`, on `HEAD`). Blocked by card `a7b44652`.

### Goal

One frozen value and one pure function:

```
@dataclass(frozen=True)
class StackLink:                      # unlit/modules/runs/domain/census.py
    card: SubtaskPlan
    before: tuple[SubtaskPlan, ...]
    needed: bool

links_to_check(census: Census, recorded: RecordedWork) -> list[StackLink]
                                      # unlit/modules/runs/application/logic/stack_links.py (new)
```

`links_to_check` names every finished card of the plan `census` that the run whose rows gave `recorded` did not build,
with the cards before it in its story and whether a missing branch for it must refuse the plan. It reads no board, run
store, git or clock, raises nothing of its own, and changes none of its arguments.

### Inherited constraints

Parent spec: `docs/superpowers/specs/2026-12-27-live-board-2-design.md` on the local branch `docs/live-board-2-spec`
(read with `git show docs/live-board-2-spec:<path>`). Parent plan: `docs/superpowers/plans/2026-12-27-live-board-2.md`
on the same branch. Line numbers are of those files on that branch.

| Constraint | Source |
| --- | --- |
| Every finished card this run did not build is looked up; a missing branch is refused when an unbuilt card would stack on it, or when it is the last card of a story this run has a row for; else it is left to Integrate (`R-LINK`). | spec requirements table, line 100 |
| Every such card is looked up, not only the last one (two cards built elsewhere, one on `main`, the next on it: a look at the last alone loses work). | D12, lines 406-408 |
| The branch-missing rule: refused when the next subtask of its story is not finished, or when it is the last subtask of a story this run has a row for. | D12, lines 399-401 |
| `StackLink(card, before, needed)`: a card D12 looks up, the cards before it, nearest first, and whether its missing branch is refused. Lives in `domain/census.py`. | spec §6.1, lines 446-447; plan Task A3, line 179 |
| `links_to_check(census, recorded) -> list[StackLink]` in `L/stack_links.py`. | spec §6.1, lines 459-460; plan Task A3, lines 180-182 |
| The seven test names, verbatim. | plan Task A3, lines 189-191; the card |
| Gates `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`; ≤300 changed lines; no `#` comments; contract-only docstrings; a new `logic/` file has its unit test in the same card; no edit of `domain/models.py`, `runstore/domain/` or the four named board services; no event kind, status, command or exit code. | plan "Global constraints", lines 32-57; repository `CLAUDE.md` |

Where this card differs from the parent spec or plan, this card is right.

### Words

- **Finished**: status `done` or `merged`, in any case: `is_finished` of
  `unlit/modules/runs/application/logic/card_status.py`. This card reuses it; it does not define its own set.
- **Built by this run**: the subtask's id is a key of `recorded.branches` (its row in this run is `done`).
- **Next subtask**: the subtask right after it in its story's `subtasks` list. The census is flattened from
  `built_tree`, so canceled and archived cards are already gone, and a canceled card this run keeps reads `done`
  (spec §6.1, lines 454-455; `flatten_milestone` drops out-of-play cards). The function takes the census as it is; it does not filter it again.

### Behaviour

1. Stories are walked in the order of `census.stories`; inside each story, subtasks in the order of `subtasks`. The
   answer keeps that order.
2. A subtask yields exactly one `StackLink` when it is finished and its id is not a key of `recorded.branches`. No
   other subtask yields one: not an open one, not one this run built. Every qualifying subtask yields its link, the
   last of a run of finished cards and every one before it alike.
3. `card` is the census's own `SubtaskPlan` for that subtask (equal to it, `branch` included).
4. `before` holds every subtask before it in the same story, nearest first: the one right before it, then the one
   before that, down to the first. It includes subtasks this run built and subtasks that are not finished (the git
   look-up of card 1.8 picks the nearest one whose branch exists). It is `()` for the first subtask of a story. It
   never holds a subtask of another story.
5. `needed` is `True` when either holds:
   - it has a next subtask and that subtask is not finished (an unbuilt card would stack on it);
   - it is the last subtask of its story and the story's id is in `recorded.stories`.

   Otherwise `needed` is `False`: its next subtask is finished, or it is last in a story the run has no row for. A
   missing branch is then left to Integrate.
6. A census with no stories, a story with no subtasks, or a census whose finished subtasks were all built by this run
   gives `[]`.
7. Keys of `recorded.branches` or ids in `recorded.stories` that the census does not hold are ignored. `recorded.kept`
   is not read.
8. The function raises nothing of its own and changes neither argument.

`StackLink` is a frozen dataclass: assigning a field raises `AttributeError`; two links with equal fields are equal.
Its docstring states what each field means, in the style of the other classes in `census.py`. The docstring of
`links_to_check` states rules 1 to 5.

### Error paths

There are none of its own. The function takes well-formed `Census` and `RecordedWork` values; a status that is neither
finished nor known is simply "not finished". No refusal text is built here.

### Tests

| Test | Tier | Why this tier |
| --- | --- | --- |
| `tests/modules/runs/application/logic/test_stack_links.py`: one `pytest.mark.parametrize` table over `(census, recorded, expected)`, ids below | unit (`TL`) | `links_to_check` is a pure rule over values; nothing to wire, no edge to fake. The plan puts every `L/` rule under a unit table. |
| `tests/modules/runs/domain/test_census.py`: a `StackLink` is frozen and holds its values | unit (`TD`) | A domain value class; the file already checks every other census value this way, and it makes `StackLink` reached by a test of its own module. |

Table ids (each `expected` is the full list, compared by equality, so order and every field are checked). Builders
`a_plan_id`, `a_plan_subtask`, `a_plan_story` from `tests/modules/runs/builders.py`; `RecordedWork` built directly,
`kept=frozenset()`:

- `every_finished_card_was_built_by_this_run`: a story of two `done` cards, both keys of `branches`, then a `todo`
  card; story in `stories` → `[]`.
- `a_finished_card_before_an_open_one_is_needed`: story `[done 11, todo 12]`, nothing built, story not in `stories` →
  one link for 11, `before=()`, `needed=True`.
- `the_last_card_of_a_story_the_run_has_a_row_for_is_needed`: story `[done 11 (built), done 12]`, story in `stories` →
  one link for 12, `before=(11,)`, `needed=True`.
- `the_last_card_of_a_story_the_run_has_no_row_for_is_not_needed`: the same story, not in `stories`, 11 not built →
  links for 11 (`needed=False`, its next is finished) and 12 (`needed=False`).
- `a_first_card_has_none_before_it`: story `[merged 11, todo 12]` (also proves `merged` counts as finished) → link for
  11 with `before=()`.
- `a_finished_card_between_two_finished_ones_is_looked_up_and_not_needed`: story `[done 11 (built), done 12, done 13 (built), todo 14]`
  → one link for 12, `before=(11,)`, `needed=False`; 11 and 13 yield nothing.
- `the_cards_before_are_nearest_first`: story `[done 11 (built), todo 12, DONE 13, todo 14]` plus a second story whose
  cards must not appear in `before` → link for 13 with `before=(12, 11)`, `needed=True`; the upper-case status proves
  the comparison is in any case.

The card's case that every finished card is listed, not only the last, is held by
`the_last_card_of_a_story_the_run_has_no_row_for_is_not_needed` (two links from one run of finished cards); the
planner may add one more id, `two_stories_keep_their_order`, if a row in the table does not already span two stories
with links in both.

### Out of scope

- Any git: whether a branch exists or holds another (card 1.8, `StoryCensusService.unlinked`, plan line 225).
- Any refusal or its text, and wiring `links_to_check` into the preflight or replan (card 1.9, plan lines 248-250).
- `built_work_problems` (card 1.4, done), `recorded_work`, `built_tree` (earlier cards).
- No edit of `SubtaskPlan`, `RecordedWork`, `card_status.py`, `domain/models.py` or the board services.

### Stop condition

Stop and say so if the rule turns out to need a git answer: it must stay pure. Stop if the change would pass 300
changed lines (`git diff -M --numstat`); the estimate is about 160.

---

## File Structure

| File | Change | Responsibility |
| --- | --- | --- |
| `unlit/modules/runs/domain/census.py` | modify: append class `StackLink` after `RecordedWork` | the frozen value a look-up rule returns |
| `tests/modules/runs/domain/test_census.py` | modify: one import name, one test | `StackLink` is frozen, holds its values, compares by value |
| `unlit/modules/runs/application/logic/stack_links.py` | create | `links_to_check` and one private helper `_story_links` |
| `tests/modules/runs/application/logic/test_stack_links.py` | create | one `parametrize` table over `(census, recorded, expected)` |

Context the engineer needs:

- `Census(milestone_title: str, stories: list[StoryPlan])`, `StoryPlan(id, title, status, blocked_by: list[str],
  subtasks: list[SubtaskPlan])`, `SubtaskPlan(id, title, status, branch: str | None = None)` and
  `RecordedWork(branches: Mapping[str, str], kept: frozenset[str], stories: frozenset[str])` are frozen dataclasses in
  `unlit/modules/runs/domain/census.py`. Do not change any of them.
- `is_finished(status: str | None) -> bool` in `unlit/modules/runs/application/logic/card_status.py` is true for
  `done`/`merged` in any case. Reuse it; do not write your own set.
- Builders in `tests/modules/runs/builders.py`: `a_plan_id(n: int) -> str` (a card UUID built from `n`),
  `a_plan_subtask(n: int, status: str = "todo") -> SubtaskPlan` (id `a_plan_id(n)`, title `f"subtask {n}"`, no branch),
  `a_plan_story(n: int, subtasks: list[SubtaskPlan], status: str = "todo", blocked_by: list[str] | None = None) ->
  StoryPlan` (id `a_plan_id(n)`). `a_plan_story(n, [])` gives a story with no subtasks.
- No `#` comments anywhere in `unlit/` or `tests/` (the `xarch` guard `no-comments` fails the gate). Lines ≤ 140.

---

### Task 1: `StackLink`, the frozen value

**Files:**
- Modify: `unlit/modules/runs/domain/census.py` (append after `RecordedWork`, the end of the file, line 63)
- Test: `tests/modules/runs/domain/test_census.py` (import on line 4; new test appended at the end)

**Interfaces:**
- Consumes: `SubtaskPlan` from the same file.
- Produces: `StackLink(card: SubtaskPlan, before: tuple[SubtaskPlan, ...], needed: bool)`, a frozen dataclass in
  `unlit.modules.runs.domain.census`. Task 2 builds and returns it.

- [ ] **Step 1: Write the failing test**

In `tests/modules/runs/domain/test_census.py`, replace the import line

```python
from unlit.modules.runs.domain.census import Census, RecordedWork, StoryMatch, StoryPlan, SubtaskPlan
```

with

```python
from unlit.modules.runs.domain.census import Census, RecordedWork, StackLink, StoryMatch, StoryPlan, SubtaskPlan
```

and append at the end of the file:

```python


def test_a_stack_link_holds_its_values_compares_by_value_and_is_frozen():
    card = SubtaskPlan(id="t2", title="T2", status="done")
    first = SubtaskPlan(id="t1", title="T1", status="todo")
    link = StackLink(card=card, before=(first,), needed=True)

    assert link.card == card
    assert link.before == (first,)
    assert link.needed is True
    assert link == StackLink(card=card, before=(first,), needed=True)
    assert link != StackLink(card=card, before=(first,), needed=False)
    with pytest.raises(AttributeError):
        link.needed = False
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest -q tests/modules/runs/domain/test_census.py`
Expected: FAIL at collection with `ImportError: cannot import name 'StackLink' from 'unlit.modules.runs.domain.census'`.

- [ ] **Step 3: Write minimal implementation**

Append to the end of `unlit/modules/runs/domain/census.py` (two blank lines before the class):

```python


@dataclass(frozen=True)
class StackLink:
    """A finished subtask a run did not build, whose branch a new plan must look up.

    `card` is the census's subtask. `before` holds the subtasks before it in its story, nearest first, `()` for the first
    subtask of a story. `needed` is True when a missing branch for `card` refuses the plan, False when it is left to
    Integrate.
    """

    card: SubtaskPlan
    before: tuple[SubtaskPlan, ...]
    needed: bool
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest -q tests/modules/runs/domain/test_census.py`
Expected: PASS (all tests of the file, the new one included).

Run: `uv run ruff check unlit/modules/runs/domain/census.py tests/modules/runs/domain/test_census.py`
Expected: `All checks passed!`

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/domain/census.py tests/modules/runs/domain/test_census.py
git commit -m "feat(runs): StackLink names a finished card whose branch must be looked up"
```

---

### Task 2: `links_to_check`

**Files:**
- Create: `unlit/modules/runs/application/logic/stack_links.py`
- Test: `tests/modules/runs/application/logic/test_stack_links.py` (create)

**Interfaces:**
- Consumes: `StackLink(card: SubtaskPlan, before: tuple[SubtaskPlan, ...], needed: bool)` from Task 1;
  `Census`, `RecordedWork`, `StoryPlan`, `SubtaskPlan` from `unlit.modules.runs.domain.census`;
  `is_finished(status: str | None) -> bool` from `unlit.modules.runs.application.logic.card_status`.
- Produces: `links_to_check(census: Census, recorded: RecordedWork) -> list[StackLink]` in
  `unlit.modules.runs.application.logic.stack_links`. Card 1.9 calls it; nothing calls it in this card.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/runs/application/logic/test_stack_links.py`:

```python
from collections.abc import Iterable
from copy import deepcopy
from dataclasses import replace

import pytest

from tests.modules.runs.builders import a_plan_id, a_plan_story, a_plan_subtask
from unlit.modules.runs.application.logic.stack_links import links_to_check
from unlit.modules.runs.domain.census import Census, RecordedWork, StackLink, StoryPlan, SubtaskPlan


def done(n: int) -> SubtaskPlan:
    return a_plan_subtask(n, "done")


def todo(n: int) -> SubtaskPlan:
    return a_plan_subtask(n, "todo")


def story(n: int, *subtasks: SubtaskPlan) -> StoryPlan:
    return a_plan_story(n, list(subtasks), "in_progress")


def a_census(*stories: StoryPlan) -> Census:
    return Census(milestone_title="milestone 1", stories=list(stories))


def recorded(built: Iterable[int] = (), stories: Iterable[int] = (), kept: Iterable[int] = ()) -> RecordedWork:
    return RecordedWork(
        branches={a_plan_id(n): f"m1/task-{n}" for n in built},
        kept=frozenset(a_plan_id(n) for n in kept),
        stories=frozenset(a_plan_id(n) for n in stories),
    )


def link(card: SubtaskPlan, before: Iterable[SubtaskPlan], needed: bool) -> StackLink:
    return StackLink(card=card, before=tuple(before), needed=needed)


def upper_done_with_branch(n: int) -> SubtaskPlan:
    return replace(a_plan_subtask(n, "DONE"), branch=f"m0/task-old-{n}")


@pytest.mark.parametrize("census, work, expected", [
    pytest.param(
        a_census(story(1, done(11), done(12), todo(13))),
        recorded(built=(11, 12), stories=(1,)),
        [],
        id="every_finished_card_was_built_by_this_run",
    ),
    pytest.param(
        a_census(story(1, done(11), todo(12))),
        recorded(),
        [link(done(11), (), True)],
        id="a_finished_card_before_an_open_one_is_needed",
    ),
    pytest.param(
        a_census(story(1, done(11), done(12))),
        recorded(built=(11,), stories=(1,)),
        [link(done(12), (done(11),), True)],
        id="the_last_card_of_a_story_the_run_has_a_row_for_is_needed",
    ),
    pytest.param(
        a_census(story(1, done(11), done(12))),
        recorded(),
        [link(done(11), (), False), link(done(12), (done(11),), False)],
        id="the_last_card_of_a_story_the_run_has_no_row_for_is_not_needed",
    ),
    pytest.param(
        a_census(story(1, a_plan_subtask(11, "merged"), todo(12))),
        recorded(),
        [link(a_plan_subtask(11, "merged"), (), True)],
        id="a_first_card_has_none_before_it",
    ),
    pytest.param(
        a_census(story(1, done(11), done(12), done(13), todo(14))),
        recorded(built=(11, 13), stories=(1,)),
        [link(done(12), (done(11),), False)],
        id="a_finished_card_between_two_finished_ones_is_looked_up_and_not_needed",
    ),
    pytest.param(
        a_census(story(1, done(11), todo(12), upper_done_with_branch(13), todo(14)), story(2, done(21), todo(22))),
        recorded(built=(11, 21)),
        [link(upper_done_with_branch(13), (todo(12), done(11)), True)],
        id="the_cards_before_are_nearest_first",
    ),
    pytest.param(
        a_census(story(2, done(21)), story(1, done(11), todo(12))),
        recorded(stories=(2,)),
        [link(done(21), (), True), link(done(11), (), True)],
        id="two_stories_keep_their_order",
    ),
    pytest.param(
        a_census(story(1, done(11), done(12))),
        recorded(built=(99,), stories=(9,), kept=(11,)),
        [link(done(11), (), False), link(done(12), (done(11),), False)],
        id="ids_the_census_does_not_hold_are_ignored",
    ),
    pytest.param(
        a_census(story(1, done(11), a_plan_subtask(12, "blocked"))),
        recorded(),
        [link(done(11), (), True)],
        id="a_next_card_in_another_status_is_not_finished",
    ),
    pytest.param(
        a_census(),
        recorded(built=(11,), stories=(1,)),
        [],
        id="a_census_with_no_stories",
    ),
    pytest.param(
        a_census(story(1)),
        recorded(stories=(1,)),
        [],
        id="a_story_with_no_subtasks",
    ),
])
def test_links_to_check(census, work, expected):
    before = deepcopy((census, work))

    result = links_to_check(census, work)

    assert result == expected
    assert (census, work) == before
```

Why each row holds what it holds:

- `the_last_card_of_a_story_the_run_has_no_row_for_is_not_needed` gives two links from one run of finished cards: every
  finished card is looked up, not only the last.
- `the_cards_before_are_nearest_first`: card 13 is `DONE` (upper case: the comparison is in any case) and carries a
  recorded branch (the link's `card` equals the census's own `SubtaskPlan`, branch included); `before` holds the open
  card 12 and the built card 11, nearest first, and none of story 2's cards; story 2 yields nothing (21 built, 22 open).
- `two_stories_keep_their_order`: story 2 is listed first in the census, so an answer sorted by id fails it.
- `ids_the_census_does_not_hold_are_ignored`: card 99 and story 9 are unknown; `kept` naming card 11 does not stop it
  being looked up, because `kept` is not read.
- `a_next_card_in_another_status_is_not_finished`: `blocked` is neither finished nor `todo`; it counts as not finished.

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_stack_links.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.stack_links'`.

- [ ] **Step 3: Write minimal implementation**

Create `unlit/modules/runs/application/logic/stack_links.py`:

```python
from unlit.modules.runs.application.logic.card_status import is_finished
from unlit.modules.runs.domain.census import Census, RecordedWork, StackLink, StoryPlan


def links_to_check(census: Census, recorded: RecordedWork) -> list[StackLink]:
    """One `StackLink` for every finished subtask of `census` that the run whose rows gave `recorded` did not build.

    1. Stories follow `census.stories`, subtasks their story's `subtasks`; the answer keeps that order.
    2. A subtask yields one link when it is `done` or `merged`, in any case, and its id is not a key of
       `recorded.branches`; no other subtask yields one.
    3. `card` is the census's own subtask.
    4. `before` holds every subtask before it in its story, nearest first, finished or not, built or not; `()` for the
       first subtask of a story.
    5. `needed` is True when its next subtask in the story is not finished, or when it is the last subtask of its story
       and the story's id is in `recorded.stories`; otherwise False.

    Ids of `recorded` that the census does not hold are ignored and `recorded.kept` is not read; `[]` when no subtask
    yields a link. Nothing is raised of its own and no argument is changed.
    """
    return [link for story in census.stories for link in _story_links(story, recorded)]


def _story_links(story: StoryPlan, recorded: RecordedWork) -> list[StackLink]:
    subtasks = story.subtasks
    links: list[StackLink] = []
    for index, card in enumerate(subtasks):
        if not is_finished(card.status) or card.id in recorded.branches:
            continue
        if index + 1 < len(subtasks):
            needed = not is_finished(subtasks[index + 1].status)
        else:
            needed = story.id in recorded.stories
        links.append(StackLink(card=card, before=tuple(reversed(subtasks[:index])), needed=needed))
    return links
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_stack_links.py tests/modules/runs/domain/test_census.py`
Expected: PASS, 12 rows of `test_links_to_check` plus the census tests.

Run: `uv run ruff check unlit/modules/runs/application/logic/stack_links.py tests/modules/runs/application/logic/test_stack_links.py`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no findings (exit 0). If it names `stack_links.py` or its test, read the finding with `xarch where <path>`
and fix the file it names; never loosen the profile.

Run: `git add unlit/modules/runs/application/logic/stack_links.py tests/modules/runs/application/logic/test_stack_links.py && git diff -M --numstat --cached HEAD~1`
Expected: the four files of this card only (Task 1's commit is `HEAD`); the added and removed lines together well under
300 (about 200).

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/logic/stack_links.py tests/modules/runs/application/logic/test_stack_links.py
git commit -m "feat(runs): links_to_check names every finished card a run did not build"
```

---

## Self-review against the spec

1. **Spec coverage.** Goal: `StackLink` (Task 1), `links_to_check` (Task 2). Behaviour 1 (order): `_story_links` per
   story in census order; rows `two_stories_keep_their_order`, `the_last_card_..._no_row_for_...`. Behaviour 2 (who
   yields): the `continue` in `_story_links`; rows `every_finished_card_was_built_by_this_run`,
   `a_finished_card_between_two_finished_ones_...`. Behaviour 3 (`card` is the census's own, branch included): row
   `the_cards_before_are_nearest_first`. Behaviour 4 (`before`, nearest first, same story only, `()` for the first):
   rows `the_cards_before_are_nearest_first`, `a_first_card_has_none_before_it`. Behaviour 5 (`needed`): rows
   `a_finished_card_before_an_open_one_is_needed`, `the_last_card_..._has_a_row_for_is_needed`,
   `the_last_card_..._no_row_for_is_not_needed`, `a_finished_card_between_two_finished_ones_...`,
   `a_next_card_in_another_status_is_not_finished`. Behaviour 6 (empty answers): rows `a_census_with_no_stories`,
   `a_story_with_no_subtasks`, `every_finished_card_was_built_by_this_run`. Behaviour 7 (unknown ids, `kept`): row
   `ids_the_census_does_not_hold_are_ignored`. Behaviour 8 (no raise, no change): deep-copy check in every row.
   `StackLink` frozen and equal by fields: Task 1's test. Docstrings: `StackLink` states each field; `links_to_check`
   states rules 1 to 5. Tests table: the seven ids verbatim, plus `two_stories_keep_their_order` the spec allows and
   four Review Focus rows. Out of scope respected: no git, no refusal text, no wiring, no edit of `SubtaskPlan`,
   `RecordedWork` or `card_status.py`.
2. **Placeholder scan.** Every code step carries the full code; no TBD, no "similar to".
3. **Type consistency.** `StackLink(card: SubtaskPlan, before: tuple[SubtaskPlan, ...], needed: bool)` is the same in
   Task 1, Task 2's interface, implementation and test helper `link`. `links_to_check(census: Census, recorded:
   RecordedWork) -> list[StackLink]` matches the spec. The test's parameter is named `work` so it does not shadow the
   helper `recorded`.
4. **Review Focus.** Each of the five lines has its row in Task 2's table (or the deep-copy check every row runs).
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text ccef8355 -->
