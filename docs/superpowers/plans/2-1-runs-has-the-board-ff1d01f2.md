# 2.1 runs: has the board's pending work changed — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One pure rule, `drifted(before, after, settled)`, says whether the work still to do differs between two readings of the board, built on `pending_work(census, settled)`.

**Architecture:** A new pure file `unlit/modules/runs/application/logic/pending_work.py` reduces a `Census` to an immutable tuple of per-story `(id, blocked_by, ((subtask_id, finished), ...))` entries, leaving out settled subtasks. `drifted` widens `settled` with the subtasks finished in both censuses and compares the two reductions with `==`. No exception list for the run's own writes: the reduction never reads titles, branches or story statuses, and settled cards are dropped.

**Tech Stack:** Python 3.13 (`type` statement), dataclasses in `unlit/modules/runs/domain/census.py`, pytest with `@pytest.mark.parametrize`.

**Spec:** `docs/superpowers/specs/2-1-runs-has-the-board-ff1d01f2.md` (prepended below in full; read it before starting).

## Global Constraints

- New file `unlit/modules/runs/application/logic/pending_work.py`: part `application/logic/` of module `runs`, pure, no I/O, no clock; may import only the module's `application/logic/` and `domain/`, and `kernel`. No third-party libraries.
- `type PendingWork = tuple[tuple[str, tuple[str, ...], tuple[tuple[str, bool], ...]], ...]`, written with the `type` statement.
- `pending_work(census: Census, settled: Collection[str]) -> PendingWork` and `drifted(before: Census, after: Census, settled: Collection[str]) -> bool`.
- No `#` comments in `unlit/` or `tests/` (the `xarch` guard `no-comments`). Docstrings state the contract only.
- Tests: one new file `tests/modules/runs/application/logic/test_pending_work.py`, unit tier, plain functions, `pytest.param(..., id=...)` tables, no classes, no comments. Nothing added to `tests/fakes/` or `tests/modules/runs/builders.py`.
- No change to `census.py`, `card_status.py`, `flatten_milestone.py`, the builders or `tests/fakes/`.
- Ruff line length is 140 (`ruff.toml`).
- Temporary files only via `tempfile`/`tmp_path` (none are needed here).
- Never loosen the profile, a guard, a gate or an existing test.
- STEP LIMIT: run only the one new test file and the two checks; the verify step runs the full gates.

## Review Focus

1. A card finished in both boards but never settled (done by hand, then `Merged`) must not count as drift, matched by id across the census — pinned by row `a_card_finished_in_both_is_left_out` (Task 1).
2. `settled` handed as a list, or holding ids no longer on the board: no error, no drift — pinned by row `the_settled_ids_may_be_a_list_with_unknown_ids` (Task 1).
3. Status case: `Merged` and `DONE` count as finished — pinned in `the_order_is_the_censuss` and `a_card_finished_in_both_is_left_out` (Task 1).
4. Direction: swapping `before` and `after` gives the same answer — `test_drifted_is_symmetric` over every row (Task 1).
5. Non-status fields (branch, titles, story status, milestone title) never leak into the comparison — `test_pending_work_ignores_text_and_story_status` (Task 1).

---

## The spec

The full spec follows, verbatim, so the plan travels with it.

## 2.1 runs: has the board's pending work changed — design spec

Card `ff1d01f2`, plan key `live-board-3/pending-work`, plan card 3.1 (this milestone's 2.1). Kind: behavior.
About 230 counted lines in two new files.

### Goal

One pure rule says whether the work still to do differs between two readings of the board, so that a later card can
replan a running milestone when, and only when, a person changed what is left to build.

### Inherited constraints

Parent design: `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on branch `docs/live-board-3-spec`
(read with `git show docs/live-board-3-spec:<path>`). Line numbers are of that file.

- **Pending work** (section 4, lines 312–315): per story in play, in order, its id, its `blocked_by`, and the ids of
  its subtasks that are not settled, each with whether it is finished. A story with no such subtask is still listed.
  Titles, descriptions and the statuses of stories and of the milestone are not part of it.
- **Settled** (section 4, lines 308–311): a settled card is never compared; the cards finished in both boards
  compared are settled.
- **Drift** (section 4, line 316): the pending work of the board differs from that of the board read for the plan in
  force.
- **No exceptions for the run's own writes** (section 4, lines 322–327, and D2, lines 342–345): the run writes only
  statuses on taken cards, rollups on stories, repaired marks and `in_progress` on reopened stories; none of these may
  count as drift, and the rule must reach that without a list of exceptions. A fingerprint of the tree with such a
  list is the rejected design.
- **Text is not compared** (D2, line 344; requirement `R-TEXT`, line 212): a lane reads a card's text when it starts.
- `R-ADD` (line 209): an added card, also one already finished, is new pending work.
- `R-CANCEL` (line 210): a card or story canceled or archived before it starts leaves the pending work.
- `R-ORDER` (line 211): order and stacking (`blocked_by`) of unstarted work are part of pending work.
- Section 6.1 (lines 487–490) places `pending_work` and `drifted` in `L/pending_work.py`, `L` being
  `unlit/modules/runs/application/logic/`.
- Where the card differs from the design, the card is right (card text). The card narrows pending work to what a
  `Census` carries: the design's "open cards below a subtask" (section 4, lines 313–314) is the separate
  `misplaced(root)` of section 6.1 and is not part of this card.

### Inputs (existing, not changed)

- `Census`, `StoryPlan`, `SubtaskPlan` in `unlit/modules/runs/domain/census.py`. `StoryPlan.blocked_by` is a
  `list[str]`; `Census.stories` and `StoryPlan.subtasks` are in execution order.
- `is_finished(status)` in `unlit/modules/runs/application/logic/card_status.py:12`: True for `done` or `merged`, in
  any case.
- `flatten_milestone(root)` in `unlit/modules/runs/application/logic/flatten_milestone.py:9`: drops out-of-play
  (`canceled`, `archived`) cards and stories at any depth and the story edges pointing at them; reads `blocked` as
  `todo`. This is why a canceled card or story simply vanishes from a census.

### Behavior

New file `unlit/modules/runs/application/logic/pending_work.py` (`xarch where`: part `application/logic/` of module
`runs`, pure, no I/O, no clock; may import the module's `application/logic/` and `domain/`, and `kernel`).

#### `PendingWork`

A public module-level alias, written with the `type` statement (Python 3.13, as in
`unlit/modules/planning/application/logic/structure_rule.py:10`):

```
type PendingWork = tuple[tuple[str, tuple[str, ...], tuple[tuple[str, bool], ...]], ...]
```

Each entry is one story: its id, its `blocked_by` ids in the census's order, and its subtasks as `(id, finished)`
pairs, where `finished` is `is_finished(subtask.status)`.

#### `pending_work(census: Census, settled: Collection[str]) -> PendingWork`

- One entry per story of `census.stories`, in that order. **Every story is listed**, also one whose subtasks are all
  in `settled` or that has no subtask; its subtask tuple is then `()`.
- The subtask tuple holds, in the census's order, each subtask whose id is not in `settled`.
- Reads only story ids, story `blocked_by`, subtask ids and subtask statuses. Never reads a title (story or
  milestone), a branch, or a story's status.
- Ids in `settled` that are not on the board are ignored. `settled` may be any collection (set, frozenset, list,
  tuple). Neither argument is changed.
- The result is an immutable tuple, comparable with `==`.

#### `drifted(before: Census, after: Census, settled: Collection[str]) -> bool`

- Let *both-finished* be the ids of the subtasks that are finished (`is_finished`) in `before` **and** in `after`,
  matched by id across the whole census (the story a subtask sits under does not matter).
- Returns `pending_work(before, S) != pending_work(after, S)` with `S` = `settled` ∪ *both-finished*.
- A subtask finished in only one of the two (absent from the other, or unfinished there) is **not** left out.
- Symmetric: `drifted(a, b, s) == drifted(b, a, s)`. Neither census nor `settled` is changed.
- No error path: any two censuses give a bool.

#### What must hold (each pinned by a row below)

| Change between `before` and `after` | Drift |
|---|---|
| Title or description of a subtask, a story or the milestone | no |
| Status of a story or of the milestone | no |
| Any status written on a settled card, `canceled` included | no |
| A card added, also one added already finished | yes |
| A card that was finished and not settled, canceled since | yes |
| A story canceled, also when every card of it is settled | yes |
| A card canceled, set done by hand, moved, reordered; a story edge added; a story added with no card | yes |

These follow from the definition alone: no row needs a special case for what the run writes. If an implementation
finds one does, it stops and says so (card stop condition).

### Tests

One new file, `tests/modules/runs/application/logic/test_pending_work.py`, **unit tier**: both functions are pure
over domain objects, so a unit test reaches every branch without wiring; `xarch where` names this file as the unit
test of `pending_work.py`. Plain functions, `@pytest.mark.parametrize` tables with `pytest.param(..., id=...)`, no
classes, no comments. Nothing is added to `tests/fakes/` or `tests/modules/runs/builders.py`.

**Building censuses.** Rows about a status (cancel, done, rollup) build card trees with `a_card` from
`tests/modules/runs/builders.py:94` and `a_tree(*stories)` = `a_card("m", "in_progress", list(stories))` (as in
`tests/modules/runs/application/logic/test_built_tree.py:13`), then `flatten_milestone`. Rows about order, edges or
membership may build a `Census` directly with `a_story_plan` and `a_subtask_plan`
(`tests/modules/runs/builders.py:56-70`). `CardNode` is a pydantic model: change a title or description with
`node.model_copy(update={...})`, not `dataclasses.replace`. Sibling order in a tree follows `order_siblings`
(created_at, then id), so a swap is easiest as a direct `Census`.

**The base board** used by most `drifted` rows: story `s1` (`in_progress`) with `t1` `done` and `t2` `todo`; story
`s2` (`todo`, `blocked_by` `s1` where the row builds a direct census) with `t3` `todo`. Default `settled` = `{"t1"}`.

#### `test_drifted` — one table, `(before, after, settled, expected)`

| id | after (vs the base) / setup | settled | expected |
|---|---|---|---|
| `the_same_board` | the base, read twice | `{t1}` | False |
| `a_card_added` | `t4` `todo` added under `s2` | `{t1}` | True |
| `a_card_added_already_finished_differs` | `t4` `done` added under `s2` | `{t1}` | True |
| `a_card_canceled` | `t3` `canceled` | `{t1}` | True |
| `a_card_set_done_by_hand` | `t2` `done` | `{t1}` | True |
| `two_cards_swapped` | direct census: `s2` subtasks `[t3, t4]` → `[t4, t3]` | `{t1}` | True |
| `a_card_moved_to_another_story` | `t3` moved under `s1` | `{t1}` | True |
| `a_story_edge_added` | direct census: `s2` `blocked_by` `[]` → `["s1"]` | `{t1}` | True |
| `a_title_changed_is_the_same` | title and description changed on `t2`, `s1` and the milestone | `{t1}` | False |
| `a_settled_card_set_done_is_the_same` | before `t2` `in_progress`, after `t2` `done` | `{t1, t2}` | False |
| `a_settled_card_canceled_is_the_same` | `t2` `canceled` | `{t1, t2}` | False |
| `a_story_rolled_up_to_done_is_the_same` | before `s1` `in_progress`, `t1`/`t2` `done`; after `s1` `done` | `{t1, t2}` | False |
| `a_story_set_in_progress_is_the_same` | `s2` `todo` → `in_progress` | `{t1}` | False |
| `a_done_story_with_a_new_card_differs` | before `s1` `done` with `t1`,`t2` `done`; after adds `t5` `todo` under `s1` | `{t1, t2}` | True |
| `a_finished_card_canceled_since_differs` | before `t2` `done`; after `t2` `canceled` | `{t1}` | True |
| `a_story_canceled_whose_cards_are_all_settled_differs` | `s1` `canceled` | `{t1, t2}` | True |
| `a_story_added_with_no_card_differs` | story `s3` with no children added | `{t1}` | True |

Two more rows in the same table, from the review focus below:

| id | setup | settled | expected |
|---|---|---|---|
| `a_card_finished_in_both_is_left_out` | before `t2` `done`, after `t2` `Merged` (a card done by hand and merged, never settled) | `{t1}` | False |
| `the_settled_ids_may_be_a_list_with_unknown_ids` | `the_same_board` with `settled` = `["t1", "gone"]` | list | False |

A separate test `test_drifted_is_symmetric` runs every row of the table with `before` and `after` swapped and
expects the same answer (parametrize over the same rows).

#### `test_pending_work` — exact values, annotated `PendingWork`

| id | census | settled | expected |
|---|---|---|---|
| `a_story_with_no_card_left_is_still_listed` | `s1` with `t1` `done`, `t2` `todo`; `s2` with no subtask | `{t1, t2}` | `(("s1", (), ()), ("s2", (), ()))` |
| `the_order_is_the_censuss` | direct census, stories `[s2, s1]`, `s2` `blocked_by` `["x", "s1"]`, `s2` subtasks `[b "Merged", a "in_progress"]`, `s1` subtasks `[c "DONE"]` | `()` | `(("s2", ("x", "s1"), (("b", True), ("a", False))), ("s1", (), (("c", True),)))` |

Plus a separate test `test_pending_work_ignores_text_and_story_status` (not a table row): two direct censuses that differ only in story status, story
title, subtask title, subtask branch and milestone title give equal `pending_work` results.

The test names `PendingWork` (as the annotation of the expected values), so every public name is reached
(`dead-code.untested`).

### Review focus

1. A card finished in both boards but never settled (done by hand, then merged): it must not count as drift, and it
   must be left out by id even if it moved story — pinned by `a_card_finished_in_both_is_left_out`.
2. `settled` handed as a list or holding ids no longer on the board: no error, no drift — pinned by
   `the_settled_ids_may_be_a_list_with_unknown_ids`.
3. Status case: `Merged`, `DONE` count as finished — pinned in `the_order_is_the_censuss` and `a_card_finished_in_both_is_left_out`.
4. Direction: swapping `before` and `after` gives the same answer — `test_drifted_is_symmetric`.
5. Non-status fields (branch, titles, story status) never leak into the comparison —
   `test_pending_work_ignores_text_and_story_status`.

### Out of scope

- Naming what changed between two plans (`plan_changes`, card 2.2).
- Reading the board, the services that call `drifted`, lanes, picks and replans (card 2.3 and story 4).
- `misplaced(root)` (open cards below a subtask), and computing `settled` from a run's rows.
- Any change to `census.py`, `card_status.py`, `flatten_milestone.py`, the builders or `tests/fakes/`; any stored
  shape, command, option or exit code.

### Files

- Create: `unlit/modules/runs/application/logic/pending_work.py` (about 40 lines).
- Create: `tests/modules/runs/application/logic/test_pending_work.py` (about 190 lines).

### Checks for the step

- `uv run pytest -q tests/modules/runs/application/logic/test_pending_work.py`
- `uv run ruff check`
- `uv run xarch check --strict`

The verify step runs the full gates.

---

## File Structure

- Create `unlit/modules/runs/application/logic/pending_work.py` — the rule: `PendingWork`, `pending_work`, `drifted`, and one private helper `_finished_ids`.
- Create `tests/modules/runs/application/logic/test_pending_work.py` — the unit test (`xarch where` names it as the test of `pending_work.py`).

One task: the two files are one rule and its test; a reviewer cannot reject one without the other.

### Facts the engineer needs (read, not changed)

- `unlit/modules/runs/domain/census.py`: `SubtaskPlan(id, title, status, branch=None)`, `StoryPlan(id, title, status, blocked_by: list[str], subtasks: list[SubtaskPlan])`, `Census(milestone_title, stories: list[StoryPlan])`, all frozen dataclasses.
- `unlit/modules/runs/application/logic/card_status.py:12`: `is_finished(status) -> bool`, True for `done`/`merged` in any case.
- `unlit/modules/runs/application/logic/flatten_milestone.py:9`: `flatten_milestone(root: CardNode) -> Census` drops `canceled`/`archived` cards at any depth, orders siblings with `order_siblings` (by `blocked_by`, then `created_at or ""`, then id). `a_card` sets no `created_at`, so siblings `t1 < t2 < t3 < t4 < t5` and `s1 < s2 < s3` come out in id order.
- `tests/modules/runs/builders.py`: `a_card(id, status="todo", children=None) -> CardNode` (title `card {id}`, no description); `a_subtask_plan(id, status="todo", title=None, branch=None)`; `a_story_plan(id, blocked_by=None, status="todo", subtasks=None)` (title `story {id}`; `subtasks=None` gives one default subtask, so always pass `subtasks=`).
- `CardNode` (`unlit/modules/runs/domain/published.py:56`) is a pydantic model with `title` and `description`; change them with `node.model_copy(update={...})`.

---

### Task 1: `pending_work` and `drifted`

**Files:**
- Create: `unlit/modules/runs/application/logic/pending_work.py`
- Test: `tests/modules/runs/application/logic/test_pending_work.py`

**Interfaces:**
- Consumes: `Census`, `StoryPlan`, `SubtaskPlan` from `unlit.modules.runs.domain.census`; `is_finished(status: str | None) -> bool` from `unlit.modules.runs.application.logic.card_status`; `flatten_milestone(root: CardNode) -> Census` (tests only).
- Produces (for cards 2.2, 2.3 and story 4):
  - `type PendingWork = tuple[tuple[str, tuple[str, ...], tuple[tuple[str, bool], ...]], ...]`
  - `pending_work(census: Census, settled: Collection[str]) -> PendingWork`
  - `drifted(before: Census, after: Census, settled: Collection[str]) -> bool`

- [ ] **Step 1: Write the failing test**

Create `tests/modules/runs/application/logic/test_pending_work.py` with exactly this content:

```python
from collections.abc import Collection

import pytest

from tests.modules.runs.builders import a_card, a_story_plan, a_subtask_plan
from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.application.logic.pending_work import PendingWork, drifted, pending_work
from unlit.modules.runs.domain.census import Census, StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.published import CardNode


def a_board(*stories: CardNode) -> Census:
    return flatten_milestone(a_card("m", "in_progress", list(stories)))


def the_base(t2: str = "todo", s2: str = "todo", t3: str = "todo") -> Census:
    return a_board(
        a_card("s1", "in_progress", [a_card("t1", "done"), a_card("t2", t2)]),
        a_card("s2", s2, [a_card("t3", t3)]),
    )


def a_direct_board(s2_blocked_by: list[str], s2_subtasks: list[str]) -> Census:
    return Census(
        milestone_title="m",
        stories=[
            a_story_plan("s1", status="in_progress", subtasks=[a_subtask_plan("t1", "done"), a_subtask_plan("t2")]),
            a_story_plan("s2", s2_blocked_by, subtasks=[a_subtask_plan(card_id) for card_id in s2_subtasks]),
        ],
    )


def the_base_retitled() -> Census:
    t2 = a_card("t2", "todo").model_copy(update={"title": "renamed t2", "description": "new text"})
    s1 = a_card("s1", "in_progress", [a_card("t1", "done"), t2]).model_copy(
        update={"title": "renamed s1", "description": "new text"},
    )
    root = a_card("m", "in_progress", [s1, a_card("s2", "todo", [a_card("t3")])]).model_copy(
        update={"title": "renamed milestone", "description": "new text"},
    )
    return flatten_milestone(root)


DRIFT_ROWS = [
    pytest.param(the_base(), the_base(), {"t1"}, False, id="the_same_board"),
    pytest.param(
        the_base(),
        a_board(
            a_card("s1", "in_progress", [a_card("t1", "done"), a_card("t2")]),
            a_card("s2", "todo", [a_card("t3"), a_card("t4")]),
        ),
        {"t1"},
        True,
        id="a_card_added",
    ),
    pytest.param(
        the_base(),
        a_board(
            a_card("s1", "in_progress", [a_card("t1", "done"), a_card("t2")]),
            a_card("s2", "todo", [a_card("t3"), a_card("t4", "done")]),
        ),
        {"t1"},
        True,
        id="a_card_added_already_finished_differs",
    ),
    pytest.param(the_base(), the_base(t3="canceled"), {"t1"}, True, id="a_card_canceled"),
    pytest.param(the_base(), the_base(t2="done"), {"t1"}, True, id="a_card_set_done_by_hand"),
    pytest.param(
        a_direct_board(["s1"], ["t3", "t4"]), a_direct_board(["s1"], ["t4", "t3"]), {"t1"}, True, id="two_cards_swapped",
    ),
    pytest.param(
        the_base(),
        a_board(
            a_card("s1", "in_progress", [a_card("t1", "done"), a_card("t2"), a_card("t3")]),
            a_card("s2", "todo"),
        ),
        {"t1"},
        True,
        id="a_card_moved_to_another_story",
    ),
    pytest.param(a_direct_board([], ["t3"]), a_direct_board(["s1"], ["t3"]), {"t1"}, True, id="a_story_edge_added"),
    pytest.param(the_base(), the_base_retitled(), {"t1"}, False, id="a_title_changed_is_the_same"),
    pytest.param(
        the_base(t2="in_progress"), the_base(t2="done"), {"t1", "t2"}, False, id="a_settled_card_set_done_is_the_same",
    ),
    pytest.param(the_base(), the_base(t2="canceled"), {"t1", "t2"}, False, id="a_settled_card_canceled_is_the_same"),
    pytest.param(
        a_board(
            a_card("s1", "in_progress", [a_card("t1", "done"), a_card("t2", "done")]),
            a_card("s2", "todo", [a_card("t3")]),
        ),
        a_board(
            a_card("s1", "done", [a_card("t1", "done"), a_card("t2", "done")]),
            a_card("s2", "todo", [a_card("t3")]),
        ),
        {"t1", "t2"},
        False,
        id="a_story_rolled_up_to_done_is_the_same",
    ),
    pytest.param(the_base(), the_base(s2="in_progress"), {"t1"}, False, id="a_story_set_in_progress_is_the_same"),
    pytest.param(
        a_board(
            a_card("s1", "done", [a_card("t1", "done"), a_card("t2", "done")]),
            a_card("s2", "todo", [a_card("t3")]),
        ),
        a_board(
            a_card("s1", "done", [a_card("t1", "done"), a_card("t2", "done"), a_card("t5")]),
            a_card("s2", "todo", [a_card("t3")]),
        ),
        {"t1", "t2"},
        True,
        id="a_done_story_with_a_new_card_differs",
    ),
    pytest.param(the_base(t2="done"), the_base(t2="canceled"), {"t1"}, True, id="a_finished_card_canceled_since_differs"),
    pytest.param(
        the_base(),
        a_board(
            a_card("s1", "canceled", [a_card("t1", "done"), a_card("t2")]),
            a_card("s2", "todo", [a_card("t3")]),
        ),
        {"t1", "t2"},
        True,
        id="a_story_canceled_whose_cards_are_all_settled_differs",
    ),
    pytest.param(
        the_base(),
        a_board(
            a_card("s1", "in_progress", [a_card("t1", "done"), a_card("t2")]),
            a_card("s2", "todo", [a_card("t3")]),
            a_card("s3", "todo"),
        ),
        {"t1"},
        True,
        id="a_story_added_with_no_card_differs",
    ),
    pytest.param(the_base(t2="done"), the_base(t2="Merged"), {"t1"}, False, id="a_card_finished_in_both_is_left_out"),
    pytest.param(the_base(), the_base(), ["t1", "gone"], False, id="the_settled_ids_may_be_a_list_with_unknown_ids"),
]


@pytest.mark.parametrize("before, after, settled, expected", DRIFT_ROWS)
def test_drifted(before: Census, after: Census, settled: Collection[str], expected: bool) -> None:
    assert drifted(before, after, settled) is expected


@pytest.mark.parametrize("before, after, settled, expected", DRIFT_ROWS)
def test_drifted_is_symmetric(before: Census, after: Census, settled: Collection[str], expected: bool) -> None:
    assert drifted(after, before, settled) is expected


@pytest.mark.parametrize("census, settled, expected", [
    pytest.param(
        a_board(a_card("s1", "in_progress", [a_card("t1", "done"), a_card("t2")]), a_card("s2", "todo")),
        {"t1", "t2"},
        (("s1", (), ()), ("s2", (), ())),
        id="a_story_with_no_card_left_is_still_listed",
    ),
    pytest.param(
        Census(
            milestone_title="m",
            stories=[
                a_story_plan(
                    "s2", ["x", "s1"], subtasks=[a_subtask_plan("b", "Merged"), a_subtask_plan("a", "in_progress")],
                ),
                a_story_plan("s1", subtasks=[a_subtask_plan("c", "DONE")]),
            ],
        ),
        (),
        (("s2", ("x", "s1"), (("b", True), ("a", False))), ("s1", (), (("c", True),))),
        id="the_order_is_the_censuss",
    ),
])
def test_pending_work(census: Census, settled: Collection[str], expected: PendingWork) -> None:
    assert pending_work(census, settled) == expected


def test_pending_work_ignores_text_and_story_status() -> None:
    one = Census(
        milestone_title="first",
        stories=[
            StoryPlan(
                id="s1", title="story one", status="todo", blocked_by=[],
                subtasks=[SubtaskPlan(id="t1", title="task one", status="todo", branch=None)],
            ),
        ],
    )
    other = Census(
        milestone_title="second",
        stories=[
            StoryPlan(
                id="s1", title="story renamed", status="done", blocked_by=[],
                subtasks=[SubtaskPlan(id="t1", title="task renamed", status="todo", branch="m1/task-t1")],
            ),
        ],
    )

    assert pending_work(one, {"t9"}) == pending_work(other, {"t9"})
```

Notes for the engineer:
- `DRIFT_ROWS` is one list of `pytest.param` reused by both `test_drifted` and `test_drifted_is_symmetric`; pytest accepts the same param objects in two decorators.
- `a_card` with no `created_at` keeps siblings in id order after `flatten_milestone`, so `t3` moved under `s1` lands after `t2`.
- In `the_settled_ids_may_be_a_list_with_unknown_ids`, `settled` is the list `["t1", "gone"]` on purpose.

- [ ] **Step 2: Run the test to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_pending_work.py`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.pending_work'`.

- [ ] **Step 3: Write the implementation**

Create `unlit/modules/runs/application/logic/pending_work.py` with exactly this content:

```python
from collections.abc import Collection

from unlit.modules.runs.application.logic.card_status import is_finished
from unlit.modules.runs.domain.census import Census

type PendingWork = tuple[tuple[str, tuple[str, ...], tuple[tuple[str, bool], ...]], ...]
"""Per story, in order: its id, its `blocked_by` ids, and its unsettled subtasks as `(id, finished)` pairs."""


def pending_work(census: Census, settled: Collection[str]) -> PendingWork:
    """The work still to do on `census`: one entry per story of `census.stories`, in that order.

    Each entry holds the story's id, its `blocked_by` ids in the census's order, and, in the census's order, every
    subtask whose id is not in `settled` as `(id, is_finished(status))`. A story with no such subtask is still listed,
    with `()`. Titles, branches and story statuses are never read. Ids in `settled` not on the board are ignored.
    Neither argument is changed; the result is an immutable tuple comparable with `==`.
    """
    left_out = frozenset(settled)
    return tuple(
        (
            story.id,
            tuple(story.blocked_by),
            tuple((subtask.id, is_finished(subtask.status)) for subtask in story.subtasks if subtask.id not in left_out),
        )
        for story in census.stories
    )


def drifted(before: Census, after: Census, settled: Collection[str]) -> bool:
    """True when the pending work of `before` and of `after` differ.

    Both are read with `settled` widened by every subtask id finished in `before` and in `after` alike, matched by id
    across the whole census. A subtask finished in only one of the two is kept. Symmetric in `before` and `after`;
    no argument is changed; any two censuses give a bool.
    """
    left_out = frozenset(settled) | (_finished_ids(before) & _finished_ids(after))
    return pending_work(before, left_out) != pending_work(after, left_out)


def _finished_ids(census: Census) -> frozenset[str]:
    return frozenset(subtask.id for story in census.stories for subtask in story.subtasks if is_finished(subtask.status))
```

If any row of the table can only be made to pass by a special case for a status the run writes, stop and say so (card stop condition) instead of adding one.

- [ ] **Step 4: Run the test to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_pending_work.py`
Expected: PASS, `41 passed` (19 rows × 2 drift tests + 2 pending-work rows + 1 text test).

- [ ] **Step 5: Run the checks**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no violations and no `strict:` findings. If it reports a `fix:` line, follow it (for example a docstring on the `type` alias is not accepted: then move that sentence into the `pending_work` docstring and remove the string below the alias). Never loosen the profile or a guard.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/logic/pending_work.py tests/modules/runs/application/logic/test_pending_work.py
git commit -m "feat(runs): pending work of a board and whether it drifted"
```

(Card branches need the `Plan-Hash` trailer on hand commits; the workflow adds it, so keep the message as shown unless the run tells you otherwise.)

---

## Self-review against the spec

- `PendingWork` alias with the `type` statement — Step 3. Named in the test as the annotation of `expected` — Step 1.
- `pending_work`: every story listed, order kept, settled left out, only ids/edges/statuses read, list or unknown ids accepted, immutable — Step 3; rows `a_story_with_no_card_left_is_still_listed`, `the_order_is_the_censuss`, `test_pending_work_ignores_text_and_story_status`.
- `drifted`: both-finished by id across the census, symmetric, no error path — Step 3; all 19 rows of the spec's two tables in `DRIFT_ROWS`, plus `test_drifted_is_symmetric`.
- Every row of "What must hold" maps to a `DRIFT_ROWS` id; no row needs a special case.
- Out of scope respected: no change to `census.py`, `card_status.py`, `flatten_milestone.py`, builders or fakes.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 0a0531ce -->
