# 1.4 runs: built work that moved is a problem: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add one pure function, `built_work_problems(census, run, elsewhere) -> list[str]`, in a new
`unlit/modules/runs/application/logic/built_work.py`, that names every way a new plan would put a card the run already
built somewhere its work would be lost, with its unit test.

**Architecture:** One new rule file under `application/logic/` with one public `def`, one private frozen dataclass
`_Places` (card id → census story, card before, open cards before) and three private helpers. Rule 4's "an open card is
named once, with the first built card after it in census order" is computed per story row by `_claims` before the row
walk, so texts are emitted in row order while the assignment follows census order. Nothing calls the function yet
(card 1.7 does).

**Tech Stack:** Python 3.13, pydantic v2 (`Run`, `StoryRun`, `SubtaskRun`), frozen `dataclasses` (`Census`,
`StoryPlan`, `SubtaskPlan`), `pytest` (`pytest.mark.parametrize` tables with `pytest.param(..., id=...)`), `uv`, `ruff`
(line length 140), `xarch`.

**Spec:** `docs/superpowers/specs/1-4-runs-built-work-a7b44652.md`, prepended below in full.

## Global Constraints

- A plan in which a built card is under another story or milestone, follows another card than its recorded base names
  (first card excepted), or stands after an open card of its story, is refused (`R-BUILT`).
- A built card set back to `todo` is judged: an open card before built work is refused, the card set back included.
- A built card set back to `todo` with no built card after it is built again, not refused.
- Compare by short id, not by branch name: a card before it renamed since does not refuse.
- A built card no longer on the board, or canceled and not kept (so absent from the census), is not judged.
- The first card of a story may change its base (its root moves with blocker stories).
- `built_work_problems(census, run, elsewhere) -> list[str]`, `elsewhere` = board ids outside the milestone.
- The four problem texts, verbatim:
  - `card <id>, which this run built under story <story id>, is now under another milestone; move it back`
  - `card <id>, which this run built under story <story id>, is now under story <other id>`
  - `card <open id> is open and stands before card <id>, which this run already built; set it done again, or move it after the built cards`
  - `card <id> was built on <row base_branch> and the board now puts it after card <id before>`
- Gates `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`; ≤300 changed lines; no `#`
  comments in `unlit/` or `tests/`; contract-only docstrings; a new `logic/` file has its unit test in the same card.
- No edit of `unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`, `live_board_service.py`,
  `board_preflight_service.py`, `board_milestone_service.py`, `board_run_service.py`, `architecture/`,
  `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/`; no new event kind, run status, command or
  exit code.
- Import only from `unlit/kernel/logic/short_id.py`, `unlit/modules/runs/domain/` (`census`, `models`, `integration`)
  and `unlit/modules/runs/application/logic/card_status.py`. `_is_open` of `built_tree.py` is private and is not
  imported. No clock, no I/O, no board, no run store, no git.
- Files: create `unlit/modules/runs/application/logic/built_work.py` and
  `tests/modules/runs/application/logic/test_built_work.py`; touch nothing else. Nothing is added to `tests/fakes/`.
- The function raises nothing of its own (a non-UUID census id lets `short_id`'s `ValueError` propagate) and changes
  none of its arguments.

## Review Focus

1. Two open cards before one built card: two rule-4 texts, in census order, both naming that built card; pinned by row
   `two_open_cards_before_a_built_one`.
2. One open card before two built cards: one rule-4 text naming the first built card **in census order**, even when
   the rows list the other built card first; the second built card answers nothing and gets no rule-5 text though its
   base moved; pinned by row `one_open_card_before_two_built_ones` (its rows are in the order 11, 13, 12 so a
   row-order implementation fails it).
3. Problems in two stories: the answer follows `run.stories` order, not census order; pinned by row
   `problems_follow_the_row_order` (story 2's rows come first, census lists story 1 first).
4. The `integrate` story row with `done` rows whose card ids are a census story id and `check`: never judged; pinned by
   row `the_integrate_story_is_not_judged`.
5. A card in both `elsewhere` and the census: rule 1 wins, one text; mixed-case `Done`/`Merged` census statuses count
   as finished, not open (otherwise card 13 would get a rule-4 text); pinned by row `elsewhere_wins_over_the_plan`.

Every row also asserts that `census`, `run` and `elsewhere` are equal to deep copies taken before the call.

## The spec (prepended verbatim)

## 1.4 runs: built work that moved is a problem

Card `a7b44652`, plan key `live-board-2/built-work`, plan task A3 (its `built_work_problems` half; `StackLink` and
`links_to_check` are a sibling card). Blocked by card `7cdd347d` (1.3, `built_tree`, on `HEAD` as commits `1b6bf95d`
and `316b2795`).

### Goal

One pure function in a new `unlit/modules/runs/application/logic/built_work.py`:

```
built_work_problems(census: Census, run: Run, elsewhere: Collection[str]) -> list[str]
```

It names, as one text each, every way the new plan `census` would put a card that `run` built somewhere its work
would be lost. `elsewhere` holds the ids of the board's cards outside the milestone. It reads no board, run store, git
or clock, raises nothing of its own, and changes none of its arguments.

### Inherited constraints

Parent spec: `docs/superpowers/specs/2026-12-27-live-board-2-design.md` on the local branch `docs/live-board-2-spec`
(read with `git show docs/live-board-2-spec:<path>`). Parent plan: `docs/superpowers/plans/2026-12-27-live-board-2.md`
on the same branch. Line numbers are of those files on that branch.

| Constraint | Source |
| --- | --- |
| A plan in which a built card is under another story or milestone, follows another card than its recorded base names (first card excepted), or stands after an open card of its story, is refused (`R-BUILT`). | spec requirements table, line 99; D11, lines 362-371 |
| A built card set back to `todo` is judged: an open card before built work is refused, the card set back included. | D11, lines 368 and 374-375 |
| A built card set back to `todo` with no built card after it is built again, not refused. | D11, lines 377-378 |
| Compare by short id, not by branch name: a card before it renamed since does not refuse. | D11, lines 380-382; spec line 816 (N4) |
| A built card no longer on the board, or canceled and not kept (so absent from the census), is not judged. | D11, lines 381-382; spec line 817 (N4) |
| The first card of a story may change its base (its root moves with blocker stories). | D11, lines 384-388 |
| `built_work_problems(census, run, elsewhere) -> list[str]`, `elsewhere` = board ids outside the milestone. | spec §6.1, lines 457-458; plan Task A3, lines 161-178 |
| The four problem texts, verbatim. | plan Task A3, lines 166-176; the card |
| Gates `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`; ≤300 changed lines; no `#` comments; contract-only docstrings; a new `logic/` file has its unit test in the same card; no edit of `domain/models.py`, `runstore/domain/` or the four named board services; no event kind, status, command or exit code. | plan "Global constraints", lines 32-57; repository `CLAUDE.md` lines 9-44 |

Where this card differs from the parent spec or plan, this card is right. It adds one precision the parent leaves
open: a card with several open cards before it, and the order of the answer (both under "Behaviour").

### Words

- **Open** (a census subtask): status neither finished (`done`, `merged`) nor out of play (`canceled`, `archived`),
  in any case: `not is_finished(s) and not is_out_of_play(s)` from
  `unlit/modules/runs/application/logic/card_status.py`. `_is_open` in `built_tree.py` is private and is not imported.
- **Built card**: a `SubtaskRun` whose `status` is exactly `"done"` (the run's `Status` literal), in a `StoryRun` of
  `run.stories` whose `card_id` is not `INTEGRATE_STORY_ID` (`unlit/modules/runs/domain/integration.py:4`).
- **Its row story**: the `card_id` of the `StoryRun` that holds the row.
- **Its census story**: the `StoryPlan` of `census` whose `subtasks` hold a `SubtaskPlan` with the card's id.
- **The card before it**: the `SubtaskPlan` immediately before it in its census story's `subtasks`.

### Behaviour

Walk `run.stories` in order, skip the `integrate` story and every story row whose `card_id` is not the id of a
`StoryPlan` of `census` (a story the plan leaves out is not judged). In each kept story row, walk its subtask rows in
order and judge each built card. For a built card, the **first** of these that is true decides; the rules after it are
not evaluated:

1. **Elsewhere.** Its id is in `elsewhere`. Answer:
   `card <id>, which this run built under story <story id>, is now under another milestone; move it back`
2. **Not in the plan.** Its id is under no story of `census` (it left the board, or was canceled and not kept). No
   answer; the card is not judged.
3. **Another story.** Its census story's id differs from its row story. Answer:
   `card <id>, which this run built under story <story id>, is now under story <other id>`
4. **After an open card.** At least one open subtask stands before it in its census story (in the row story, by 3).
   For each such open card, in census order, that no earlier answer has named yet, answer:
   `card <open id> is open and stands before card <id>, which this run already built; set it done again, or move it after the built cards`
   An open card is named once, with the first built card after it **in census order** that this rule reaches. A built
   card whose open cards before it were all named already answers nothing, and rule 5 is still not evaluated for it.
5. **Moved base.** It is not the first subtask of its census story, and its row's `base_branch` does not end with
   `short_id(<the card before it>.id)` (`unlit/kernel/logic/short_id.py`). Answer:
   `card <id> was built on <row base_branch> and the board now puts it after card <id before>`

(Rules 1, 3, 4, 5 are the card's rules 1-4; rule 2 is the card's "not judged" sentence placed where it must sit: after
`elsewhere`, before the others.)

In the texts, `<id>` is the built card's id, `<story id>` its row story, `<other id>` its census story, `<open id>`
the open card's id, `<id before>` the card before it's id, `<row base_branch>` the row's `base_branch` as stored. Ids
are the full card ids as they appear in `census`/`run`/`elsewhere`, not short ids.

**Order of the answer.** Answers are emitted while walking: story rows in `run.stories` order, subtask rows in row
order; the rule-4 answers of one built card in census order of their open cards. Since rule 4 names "the first built
card after it in census order", an implementation that emits rule-4 texts at the named built card's row gives this
order. `[]` when nothing is answered.

**Consequences the tests pin:**

- A built card set back to `todo` is a built card (its row is `done`) and is judged like any other; it is also an
  open card for the built cards after it.
- A built card set back to `todo` with no built card after it answers nothing (by rules 4 and 5 it is judged like a
  card in place).
- The first card of a story never gets rule 5, whatever its base.
- A card the census keeps as `done` because `built_tree` kept it (a canceled card another card was built on) is not
  open, so the card built on it passes rule 5 by its short id.
- A built card whose card before it was renamed since passes rule 5: only the short id is compared, never the title or
  the whole branch name.
- One built card gets texts from at most one of rules 1, 3, 4, 5 (rule 4 may give it several texts, one per open card,
  all of the same rule). The card's stop condition ("two of the four rules give two texts for one card") is therefore
  not met. A built card set back to `todo` can still appear in two texts: as the judged card of its own rule-5 text,
  and as the open card of a later built card's rule-4 text; these are two judgements, of two different cards.

#### Error paths

None of its own. `short_id` raises `ValueError("not a card id: ...")` for a census id that is not a card UUID; the
function lets it propagate (census ids are card ids on every real path). Nothing else can fail on well-formed
`Census`/`Run` values.

### Tests

One new file, `tests/modules/runs/application/logic/test_built_work.py`, **unit tier**: the function is pure logic under
`application/logic/` (`xarch where` places its test beside the other `logic/` unit tests); no wiring, store, git or
clock is involved, so a higher tier would add nothing. One table, `pytest.mark.parametrize` with
`pytest.param(..., id=<name>)`, in the style of `test_recorded_work.py` and `test_built_tree.py`. Each row gives a
census, a run and `elsewhere`, and the exact expected list.

Builders from `tests/modules/runs/builders.py`: `a_plan_id(n)` (real UUIDs whose first eight hex digits differ),
`a_plan_subtask(n, status)`, `a_plan_story(n, subtasks, status)`, `a_subtask_run`, `a_story_run`, `a_run`; `Census(...)`
directly. A row's `base_branch` is set with `model_copy(update={"base_branch": ...})` (as `a_row` in
`test_recorded_work.py`) and always ends with the short id of the card it was built on, e.g.
`f"m1/task-{short_id(a_plan_id(11))}"`; a story's first row is based on `"main"` or a story root. Nothing is added to
`tests/fakes/`. Story `1` has subtasks `11, 12, ...`, story `2` subtasks `21, ...`.

| id | given | expected |
| --- | --- | --- |
| `nothing_built` | rows `started`/`pending` only (or none) | `[]` |
| `built_cards_in_place` | census `11 done, 12 done, 13 todo`; rows 11 on main, 12 on 11, both `done` | `[]` |
| `an_open_card_put_before_a_built_one` | census `11 done, 14 todo, 12 done`; rows 11, 12 on 11 `done` | one rule-4 text: open `14`, built `12` |
| `a_built_card_set_back_to_todo_before_a_built_one` | census `11 todo, 12 done`; rows 11, 12 on 11 `done` | one rule-4 text: open `11`, built `12` |
| `a_built_card_set_back_to_todo_with_none_after_it` | census `11 done, 12 todo`; rows 11, 12 on 11 `done` | `[]` |
| `two_built_cards_swapped` | census `12 done, 11 done`; rows 11 on main, 12 on 11 `done` | one rule-5 text for `11` (exact text below) |
| `a_built_card_moved_to_another_story` | census story 1 `11`, story 2 `21, 12`; rows story 1: 11, 12 `done` | one rule-3 text: `12`, story 1, other story 2 |
| `a_built_card_moved_to_another_milestone` | census story 1 `11`; `elsewhere` holds 12; rows 11, 12 `done` | one rule-1 text: `12`, story 1 |
| `a_built_card_that_left_the_board_is_not_judged` | census `11`; rows 11, 12 `done`; 12 nowhere | `[]` |
| `a_story_that_left_the_plan_is_not_judged` | census story 1 `11 done, 21 todo` only (story 2 left the plan, its card 21 moved under story 1 and set to `todo`); rows story 2: 21 `done` | `[]` (story 2's rows are skipped) |
| `the_first_card_may_change_its_base` | census `11 done, 12 done`; row 11 `done` on `m1/task-<short of another story's tip>` | `[]` |
| `a_kept_canceled_card_keeps_the_next_ones_place` | census `11 done, 12 done, 13 done` where 12 is a kept canceled card (`built_tree` reads it `done`); rows 11, 12 on 11, 13 on 12 | `[]` |
| `the_card_before_was_renamed_since` | census `10 done` (finished by an earlier run, no row, title changed), `11 done`; row 11 on `m0/task-old-title-<short 10>` | `[]` |
| `a_row_built_around_a_canceled_card` | rows 11, 12 on 11, 13 on 11, all `done`; census `11, 13 done, 14 todo` (12 canceled, not kept, so absent) | `[]` |

For `two_built_cards_swapped`, the exact text is `card <11> was built on main and the board now puts it after card
<12>` (ids in full); card 12 is now first in its census story, so rule 5 does not judge it.

#### Review focus (inputs the table does not pin; the planner adds a row for each to the table)

1. Two open cards before one built card: two rule-4 texts, in census order, both naming that built card
   (`two_open_cards_before_a_built_one`).
2. One open card before two built cards: one rule-4 text naming the first built card in census order; the second built
   card answers nothing and gets no rule-5 text even if its base moved (`one_open_card_before_two_built_ones`).
3. Problems in two stories: the answer follows `run.stories` order (`problems_follow_the_row_order`).
4. The `integrate` story row with `done` rows whose card ids are story ids of the census: never judged
   (`the_integrate_story_is_not_judged`).
5. A card in both `elsewhere` and the census (board inconsistency): rule 1 wins, one text
   (`elsewhere_wins_over_the_plan`). Mixed-case `Done`/`Merged` census statuses count as finished, not open.

### Out of scope

- Raising the refusal (`CardShapeError("built work: ...")`), joining the texts, and calling the function from the
  preflight or `unlit resume` (card 1.7).
- `StackLink` and `links_to_check` (D12): sibling card of plan task A3.
- Computing `elsewhere` from the board, and building the census with `built_tree`/`flatten_milestone` (other cards).
- Any edit to `unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`, `live_board_service.py`,
  `board_preflight_service.py`, `board_milestone_service.py`, `board_run_service.py`, `architecture/`,
  `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/`; any new event kind, run status, command
  or exit code.

### Stop conditions

- Two of the rules give two texts for one judged card: cannot happen with first-true evaluation (see above); if an
  implementation finds it can, stop and report.
- The change passes 300 changed lines (`git diff -M --numstat`), or an existing test fails: stop and report.

### For the planner

- Files: create `unlit/modules/runs/application/logic/built_work.py` and
  `tests/modules/runs/application/logic/test_built_work.py`; nothing else. Estimate about 40 lines of code and 180 of
  tests.
- One task: the function and its test file together (a new `logic/` file without its test fails
  `guards.dead-code.untested`).
- Run `uv run xarch where unlit/modules/runs/application/logic/built_work.py` first. Import only from
  `unlit/kernel/logic/short_id.py`, `unlit/modules/runs/domain/` (`census`, `models`, `integration`) and
  `unlit/modules/runs/application/logic/card_status.py`.
- Precompute from `census`: card id → census story id, card id → the card before it (or `None`), card id → the open
  cards before it. Keep a set of open ids already named for rule 4.
- The public function gets a contract-only docstring stating the rules, the texts, the order and "not judged"; helpers
  are private (`_name`) and stay in this file.
- Follow the plan format of the writing-plans methodology (header, Global Constraints from the table above, Review
  Focus with the five lines above, TDD steps). The table ids are exactly the card's fourteen plus the five above.

## File Structure

| File | Action | Responsibility |
| --- | --- | --- |
| `unlit/modules/runs/application/logic/built_work.py` | Create (~95 lines) | `built_work_problems` and its private `_Places`, `_places`, `_claims`, `_judged`. |
| `tests/modules/runs/application/logic/test_built_work.py` | Create (~190 lines) | Unit tier: one parametrized table of nineteen rows, each asserting the exact answer and that no argument changed. |

`uv run xarch where unlit/modules/runs/application/logic/built_work.py` answers: part `application/logic/` in module
`runs`, may import its own module's `application/logic/` and `domain/`, `kernel/`, `kernel/logic/`, no libraries, no
clock or I/O; tested by the unit tier at `tests/modules/runs/application/logic/test_built_work.py`.

Facts the engineer needs, read from the code:

- `Census(milestone_title: str, stories: list[StoryPlan])`, `StoryPlan(id, title, status, blocked_by, subtasks:
  list[SubtaskPlan])`, `SubtaskPlan(id, title, status, branch=None)` in `unlit/modules/runs/domain/census.py`, all
  frozen dataclasses.
- `Run.stories: list[StoryRun]`; `StoryRun.card_id`, `StoryRun.subtasks: list[SubtaskRun]`; `SubtaskRun.card_id`,
  `SubtaskRun.base_branch: str`, `SubtaskRun.status: Status` (`"done"` is the built status) in
  `unlit/modules/runs/domain/models.py`.
- `INTEGRATE_STORY_ID = "integrate"` and `CHECK_CARD_ID = "check"` in `unlit/modules/runs/domain/integration.py`.
- `is_finished(status)` (`done`/`merged`, any case) and `is_out_of_play(status)` (`canceled`/`archived`, any case) in
  `unlit/modules/runs/application/logic/card_status.py`.
- `short_id(card_id)` in `unlit/kernel/logic/short_id.py`: first eight hex digits, lower case; raises `ValueError` for
  a non-UUID.
- Builders in `tests/modules/runs/builders.py`: `a_plan_id(n)` = `f"{n:08x}-0000-4000-8000-000000000000"` (so
  `short_id(a_plan_id(11)) == "0000000b"`), `a_plan_subtask(n, status)`, `a_plan_story(n, subtasks, status)`,
  `a_subtask_run(card_id, status)` (branch `m1/task-<card_id>`, base `main`), `a_story_run(card_id, subtasks)`,
  `a_run(stories)`.
- A private frozen dataclass in a `logic/` file has precedent (`Mark` in `missing_marks.py`, `LinkToken` in
  `board/application/logic/links.py`).

---

### Task 1: `built_work_problems`

**Files:**
- Create: `unlit/modules/runs/application/logic/built_work.py`
- Test: `tests/modules/runs/application/logic/test_built_work.py`

**Interfaces:**
- Consumes: `Census`, `StoryPlan` (`unlit.modules.runs.domain.census`); `Run`, `SubtaskRun`
  (`unlit.modules.runs.domain.models`); `INTEGRATE_STORY_ID` (`unlit.modules.runs.domain.integration`);
  `is_finished`, `is_out_of_play` (`unlit.modules.runs.application.logic.card_status`); `short_id`
  (`unlit.kernel.logic.short_id`).
- Produces: `built_work_problems(census: Census, run: Run, elsewhere: Collection[str]) -> list[str]` in
  `unlit.modules.runs.application.logic.built_work` (card 1.7 calls it). Everything else in the file is private.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/runs/application/logic/test_built_work.py` with exactly this content:

```python
from copy import deepcopy

import pytest

from tests.modules.runs.builders import a_plan_id, a_plan_story, a_plan_subtask, a_run, a_story_run, a_subtask_run
from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.built_work import built_work_problems
from unlit.modules.runs.domain.census import Census, StoryPlan
from unlit.modules.runs.domain.integration import CHECK_CARD_ID, INTEGRATE_STORY_ID
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun


def on(n: int) -> str:
    return f"m1/task-{short_id(a_plan_id(n))}"


def a_row(n: int, base: str = "main", status: str = "done") -> SubtaskRun:
    return a_subtask_run(a_plan_id(n), status).model_copy(update={"base_branch": base})


def rows(story: int, *subtasks: SubtaskRun) -> StoryRun:
    return a_story_run(a_plan_id(story), list(subtasks))


def story(n: int, *subtasks: tuple[int, str]) -> StoryPlan:
    return a_plan_story(n, [a_plan_subtask(m, status) for m, status in subtasks], "in_progress")


def a_census(*stories: StoryPlan) -> Census:
    return Census(milestone_title="milestone 1", stories=list(stories))


def moved_away(card: int, story: int) -> str:
    return (f"card {a_plan_id(card)}, which this run built under story {a_plan_id(story)}, is now under another milestone; "
            "move it back")


def moved_story(card: int, story: int, other: int) -> str:
    return f"card {a_plan_id(card)}, which this run built under story {a_plan_id(story)}, is now under story {a_plan_id(other)}"


def open_before(open_card: int, card: int) -> str:
    return (f"card {a_plan_id(open_card)} is open and stands before card {a_plan_id(card)}, which this run already built; "
            "set it done again, or move it after the built cards")


def moved_base(card: int, base: str, before: int) -> str:
    return f"card {a_plan_id(card)} was built on {base} and the board now puts it after card {a_plan_id(before)}"


@pytest.mark.parametrize("census, stories, elsewhere, expected", [
    pytest.param(
        a_census(story(1, (11, "todo"), (12, "todo")), story(2, (21, "todo"))),
        [rows(1, a_row(11, "main", "started"), a_row(12, on(11), "pending")), rows(2)],
        (),
        [],
        id="nothing_built",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (12, "done"), (13, "todo"))),
        [rows(1, a_row(11), a_row(12, on(11)))],
        (),
        [],
        id="built_cards_in_place",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (14, "todo"), (12, "done"))),
        [rows(1, a_row(11), a_row(12, on(11)))],
        (),
        [open_before(14, 12)],
        id="an_open_card_put_before_a_built_one",
    ),
    pytest.param(
        a_census(story(1, (11, "todo"), (12, "done"))),
        [rows(1, a_row(11), a_row(12, on(11)))],
        (),
        [open_before(11, 12)],
        id="a_built_card_set_back_to_todo_before_a_built_one",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (12, "todo"))),
        [rows(1, a_row(11), a_row(12, on(11)))],
        (),
        [],
        id="a_built_card_set_back_to_todo_with_none_after_it",
    ),
    pytest.param(
        a_census(story(1, (12, "done"), (11, "done"))),
        [rows(1, a_row(11), a_row(12, on(11)))],
        (),
        [moved_base(11, "main", 12)],
        id="two_built_cards_swapped",
    ),
    pytest.param(
        a_census(story(1, (11, "done")), story(2, (21, "todo"), (12, "done"))),
        [rows(1, a_row(11), a_row(12, on(11)))],
        (),
        [moved_story(12, 1, 2)],
        id="a_built_card_moved_to_another_story",
    ),
    pytest.param(
        a_census(story(1, (11, "done"))),
        [rows(1, a_row(11), a_row(12, on(11)))],
        (a_plan_id(12),),
        [moved_away(12, 1)],
        id="a_built_card_moved_to_another_milestone",
    ),
    pytest.param(
        a_census(story(1, (11, "done"))),
        [rows(1, a_row(11), a_row(12, on(11)))],
        (),
        [],
        id="a_built_card_that_left_the_board_is_not_judged",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (21, "todo"))),
        [rows(2, a_row(21))],
        (),
        [],
        id="a_story_that_left_the_plan_is_not_judged",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (12, "done"))),
        [rows(1, a_row(11, on(29)))],
        (),
        [],
        id="the_first_card_may_change_its_base",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (12, "done"), (13, "done"))),
        [rows(1, a_row(11), a_row(12, on(11)), a_row(13, on(12)))],
        (),
        [],
        id="a_kept_canceled_card_keeps_the_next_ones_place",
    ),
    pytest.param(
        a_census(story(1, (10, "done"), (11, "done"))),
        [rows(1, a_row(11, f"m0/task-old-title-{short_id(a_plan_id(10))}"))],
        (),
        [],
        id="the_card_before_was_renamed_since",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (13, "done"), (14, "todo"))),
        [rows(1, a_row(11), a_row(12, on(11)), a_row(13, on(11)))],
        (),
        [],
        id="a_row_built_around_a_canceled_card",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (13, "todo"), (14, "todo"), (12, "done"))),
        [rows(1, a_row(11), a_row(12, on(11)))],
        (),
        [open_before(13, 12), open_before(14, 12)],
        id="two_open_cards_before_a_built_one",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (14, "todo"), (12, "done"), (13, "done"))),
        [rows(1, a_row(11), a_row(13, on(11)), a_row(12, on(11)))],
        (),
        [open_before(14, 12)],
        id="one_open_card_before_two_built_ones",
    ),
    pytest.param(
        a_census(story(1, (11, "done"), (14, "todo"), (12, "done")), story(2, (22, "done"), (21, "done"))),
        [rows(2, a_row(21), a_row(22, on(21))), rows(1, a_row(11), a_row(12, on(11)))],
        (),
        [moved_base(21, "main", 22), open_before(14, 12)],
        id="problems_follow_the_row_order",
    ),
    pytest.param(
        a_census(story(1, (11, "done"))),
        [rows(1, a_row(11)),
         a_story_run(INTEGRATE_STORY_ID, [a_subtask_run(a_plan_id(1), "done"), a_subtask_run(CHECK_CARD_ID, "done")])],
        (),
        [],
        id="the_integrate_story_is_not_judged",
    ),
    pytest.param(
        a_census(story(1, (11, "Done"), (12, "Merged"), (13, "done"))),
        [rows(1, a_row(11), a_row(12, on(11)), a_row(13, on(12)))],
        (a_plan_id(12),),
        [moved_away(12, 1)],
        id="elsewhere_wins_over_the_plan",
    ),
])
def test_built_work_problems_names_built_cards_the_plan_would_lose(census, stories, elsewhere, expected):
    run = a_run(stories)
    before = deepcopy((census, run, elsewhere))

    result = built_work_problems(census, run, elsewhere)

    assert result == expected
    assert (census, run, elsewhere) == before
```

Notes on the rows (do not put these in the file; it carries no `#` comments):

- `a_story_that_left_the_plan_is_not_judged` would answer a rule-3 text (card 21 is under story 1 in the census) if
  story rows absent from the census were judged.
- `one_open_card_before_two_built_ones` lists row 13 before row 12; card 12 is first in census order, so it alone is
  named. Card 13 has an open card before it (14, already named), so it answers nothing and rule 5 (its base ends with
  card 11's short id, the census puts it after 12) is not evaluated.
- `elsewhere_wins_over_the_plan`: card 12 is in both `elsewhere` and the census, so one rule-1 text; card 13 stands
  after `Done` 11 and `Merged` 12, which are finished in any case, so no rule-4 text, and its base ends with card 12's
  short id, so no rule-5 text.

- [ ] **Step 2: Run test to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_built_work.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.built_work'`.

- [ ] **Step 3: Write the implementation**

Create `unlit/modules/runs/application/logic/built_work.py` with exactly this content:

```python
from collections.abc import Collection
from dataclasses import dataclass

from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.domain.census import Census, StoryPlan
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID
from unlit.modules.runs.domain.models import Run, SubtaskRun


@dataclass(frozen=True)
class _Places:
    story_of: dict[str, str]
    before: dict[str, str | None]
    opens: dict[str, tuple[str, ...]]


def built_work_problems(census: Census, run: Run, elsewhere: Collection[str]) -> list[str]:
    """One text for each way the plan `census` would put a card that `run` built where its work would be lost.

    `elsewhere` holds the ids of the board's cards outside the milestone. A built card is a `done` subtask row of a story
    row other than `integrate` whose story is in `census`; other story rows are not judged. An open card is a census
    subtask neither `done`/`merged` nor `canceled`/`archived`, in any case. The first rule that holds decides:

    1. In `elsewhere`: `card <id>, which this run built under story <story id>, is now under another milestone; move it
       back`.
    2. Under no story of `census`: not judged, no text.
    3. Under another census story: `card <id>, which this run built under story <story id>, is now under story <other id>`.
    4. After open cards of its census story: per open card not yet named, in census order, `card <open id> is open and
       stands before card <id>, which this run already built; set it done again, or move it after the built cards`; an
       open card is named with the first built card after it in census order, so a later one may answer nothing.
    5. Not first, and its row's `base_branch` does not end with the short id of the card before it: `card <id> was built
       on <base_branch> and the board now puts it after card <id before>`.

    Ids are full card ids, `<story id>` the row's story. Texts follow `run.stories`, then the subtask rows; `[]` when
    there is none. A census id that is not a card id raises `short_id`'s `ValueError`. No argument is changed.
    """
    stories = {story.id: story for story in census.stories}
    places = _places(census)
    problems: list[str] = []
    for story_row in run.stories:
        story = stories.get(story_row.card_id)
        if story_row.card_id == INTEGRATE_STORY_ID or story is None:
            continue
        built = [row for row in story_row.subtasks if row.status == "done"]
        in_place = {row.card_id for row in built if row.card_id not in elsewhere and places.story_of.get(row.card_id) == story.id}
        claims = _claims(story, in_place, places)
        for row in built:
            problems.extend(_judged(row, story.id, elsewhere, places, claims))
    return problems


def _places(census: Census) -> _Places:
    story_of: dict[str, str] = {}
    before: dict[str, str | None] = {}
    opens: dict[str, tuple[str, ...]] = {}
    for story in census.stories:
        previous: str | None = None
        opened: list[str] = []
        for subtask in story.subtasks:
            story_of[subtask.id] = story.id
            before[subtask.id] = previous
            opens[subtask.id] = tuple(opened)
            if not is_finished(subtask.status) and not is_out_of_play(subtask.status):
                opened.append(subtask.id)
            previous = subtask.id
    return _Places(story_of, before, opens)


def _claims(story: StoryPlan, in_place: set[str], places: _Places) -> dict[str, list[str]]:
    named: set[str] = set()
    claims: dict[str, list[str]] = {}
    for subtask in story.subtasks:
        if subtask.id in in_place:
            claims[subtask.id] = [open_id for open_id in places.opens[subtask.id] if open_id not in named]
            named.update(claims[subtask.id])
    return claims


def _judged(row: SubtaskRun, story_id: str, elsewhere: Collection[str], places: _Places, claims: dict[str, list[str]]) -> list[str]:
    card = row.card_id
    if card in elsewhere:
        return [f"card {card}, which this run built under story {story_id}, is now under another milestone; move it back"]
    other = places.story_of.get(card)
    if other is None:
        return []
    if other != story_id:
        return [f"card {card}, which this run built under story {story_id}, is now under story {other}"]
    if places.opens[card]:
        return [
            f"card {open_id} is open and stands before card {card}, which this run already built; "
            "set it done again, or move it after the built cards"
            for open_id in claims[card]
        ]
    previous = places.before[card]
    if previous is None or row.base_branch.endswith(short_id(previous)):
        return []
    return [f"card {card} was built on {row.base_branch} and the board now puts it after card {previous}"]
```

Why `claims[card]` cannot miss: a card reaching rule 4 is not in `elsewhere` and its census story is the row's story,
which is exactly the `in_place` test, and `_claims` gives every `in_place` id an entry.

- [ ] **Step 4: Run the test to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_built_work.py`
Expected: `19 passed`.

- [ ] **Step 5: Run the gates the card touches**

Run: `uv run ruff check unlit/modules/runs/application/logic/built_work.py tests/modules/runs/application/logic/test_built_work.py`
Expected: `All checks passed!` (if a line is reported over 140 characters, wrap it; do not add a `noqa`).

Run: `uv run xarch check --strict`
Expected: no finding (the file's imports are within `application/logic/`, `domain/` and `kernel/logic/`; its test sits
at the place `xarch where` names; no `#` comment).

Run: `git diff -M --numstat HEAD` after `git add -N` of the two files.
Expected: the two new files, about 95 + 194 lines, under 300 in total. Over 300: stop and report.

The verify step runs the whole suite; do not run it here.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/logic/built_work.py tests/modules/runs/application/logic/test_built_work.py
git commit -m "feat(runs): built_work_problems names built work a new plan would lose

Plan-Hash: <the Plan-Hash of the docs commit of this plan>"
```

(Take the `Plan-Hash` value from the trailer of the commit that added this plan: `git log -1 --format=%B -- docs/superpowers/plans/1-4-runs-built-work-a7b44652.md`.)

---

## Self-review against the spec

1. **Spec coverage.**
   - Signature, pure, raises nothing of its own, changes no argument: Task 1 Step 3; the "no argument changed" assert
     runs on every row.
   - Words (open via `is_finished`/`is_out_of_play`, built = row `done`, `integrate` skipped, row story, census story,
     card before): `_places`, `built_work_problems`.
   - Rules 1-5 first-true: `_judged` returns at the first rule that holds; rule 4 returns before rule 5 even with an
     empty claim list (`one_open_card_before_two_built_ones`).
   - Rule 4 once per open card, first built card in census order: `_claims` walks the census story; pinned by
     `one_open_card_before_two_built_ones` with rows out of census order.
   - Order of the answer: row walk; pinned by `problems_follow_the_row_order` and `two_open_cards_before_a_built_one`.
   - Story left out of the plan not judged: `a_story_that_left_the_plan_is_not_judged`.
   - Every "Consequence the tests pin": set back to `todo` before built (`a_built_card_set_back_to_todo_before_a_built_one`),
     set back with none after (`..._with_none_after_it`), first card's base (`the_first_card_may_change_its_base`),
     kept canceled card (`a_kept_canceled_card_keeps_the_next_ones_place`), renamed card before
     (`the_card_before_was_renamed_since`).
   - The fourteen table rows of the spec and the five review-focus rows: all nineteen ids present, spelled as the spec
     spells them.
   - Files: only the two named; docstring contract-only; helpers private.
2. **Placeholder scan.** No TBD/TODO; every code step carries the full file. The only angle-bracket text is the
   `Plan-Hash` value, which the engineer reads with the command given.
3. **Type consistency.** `built_work_problems(census: Census, run: Run, elsewhere: Collection[str]) -> list[str]`
   everywhere; `_Places` fields `story_of`, `before`, `opens` are used with the same names in `_places`, `_claims`,
   `_judged`.
4. **Review Focus.** Each of its five lines names the row that pins it, and each row is in the Task 1 table.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text d5631e13 -->
