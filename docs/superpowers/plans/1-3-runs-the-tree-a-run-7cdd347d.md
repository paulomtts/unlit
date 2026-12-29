# 1.3 runs: the tree a run with rows plans from: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add two pure functions, `built_tree(root, recorded)` (the board's milestone tree as a run with rows plans
from it) and `reopened_stories(root, plan)` (the `done` stories whose card must be opened again), in a new
`unlit/modules/runs/application/logic/built_tree.py`, with their unit test.

**Architecture:** One new rule file under `application/logic/` with two public `def`s and three private helpers. The
answer of `built_tree` is built with `CardNode.model_copy(update={...})` over new `children` and `blocked_by` lists;
subtasks are copied with `model_copy(deep=True, ...)` so nothing below them is shared. Status words reuse
`is_finished` and `is_out_of_play` from `card_status.py`. Nothing calls the two functions yet (cards 1.6 and 1.11 do).

**Tech Stack:** Python 3.13, pydantic v2 (`CardNode`), frozen `dataclasses` (`RecordedWork`, `Census`), `pytest`
(`pytest.mark.parametrize` tables with `pytest.param(..., id=...)`), `uv`, `ruff` (line length 140), `xarch`.

**Spec:** `docs/superpowers/specs/1-3-runs-the-tree-a-run-7cdd347d.md`, prepended below in full.

## Global Constraints

- A card this run built is not built again because the board missed its `done` mark (`R-ONCE`).
- A card canceled or archived while it was built stays a link of its story's stack in every later plan (`R-KEPT`).
- A card added under a `done` story is run, whoever closed the story (`R-REOPEN`).
- A person who wants a built card built again sets it to `todo`.
- `built_tree` gives a new tree; the board's tree is not changed.
- The "not kept when another `done` row of its story records the same base" exception is already folded into
  `RecordedWork.kept`; do not re-check bases.
- Gates `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`; ≤300 changed lines; no `#`
  comments in `unlit/` or `tests/`; contract-only docstrings; a new `logic/` file has its unit test in the same card.
- Import only from `unlit/modules/runs/domain/` and `unlit/modules/runs/application/logic/` (and the test's
  `tests/modules/runs/builders.py`). No clock, no I/O.
- Files: create `unlit/modules/runs/application/logic/built_tree.py` and
  `tests/modules/runs/application/logic/test_built_tree.py`; touch nothing else. Nothing is added to `tests/fakes/`.
- A status this card writes is the lower-case word `done` or `in_progress`; every status it reads is compared in any
  case.

## Review Focus

1. Mixed-case `Done`/`IN_PROGRESS` on a story or subtask: rules match in any case; pinned by the `built_tree` row
   `a_done_story_in_mixed_case_reads_in_progress` and the `reopened_stories` row `a_done_story_in_mixed_case_is_answered`.
2. A `done` story with a `blocked` subtask: `blocked` is open, so the story reads `in_progress`; pinned by the row
   `a_done_story_with_a_blocked_card_reads_in_progress`.
3. A subtask in `kept` whose status is `done` already: stays `done` (no-op); pinned by the row
   `a_kept_card_already_done_stays_done`.
4. A story or root id placed in `recorded.kept` / `recorded.branches`: the story or root status is unchanged; pinned by
   the row `a_story_or_root_id_in_recorded_changes_nothing` (root `archived`, a `canceled` story in `kept`, an
   `in_progress` story in `branches`) and the generic `result.status == root.status` assertion.
5. A `done` story in `root` missing from `plan` (`reopened_stories`): not answered; pinned by the own test
   `test_a_done_story_missing_from_the_plan_is_not_answered`.

---

## The spec (prepended verbatim)

> # 1.3 runs: the tree a run with rows plans from
>
> Card `7cdd347d`, plan key `live-board-2/built-tree`, plan task A2 (its `built_tree` and `reopened_stories` half; the
> `RecordedWork` and `recorded_work` half is already on `HEAD`, commit `86bd8bd2`).
>
> ## Goal
>
> Two pure functions in a new `unlit/modules/runs/application/logic/built_tree.py`:
>
> - `built_tree(root: CardNode, recorded: RecordedWork) -> CardNode` turns the board's milestone tree into the tree a run
>   that has rows plans from.
> - `reopened_stories(root: CardNode, plan: Census) -> list[str]` names the stories whose `done` card must be opened
>   again.
>
> Neither reads or writes the board, the run store, git or the clock.
>
> ## Inherited constraints
>
> Parent spec: `docs/superpowers/specs/2026-12-27-live-board-2-design.md` on the local branch `docs/live-board-2-spec`
> (read with `git show docs/live-board-2-spec:<path>`). Parent plan: `docs/superpowers/plans/2026-12-27-live-board-2.md`
> on the same branch.
>
> | Constraint | Source |
> | --- | --- |
> | A card this run built is not built again because the board missed its `done` mark (`R-ONCE`). | spec requirements table, line 95; D5 rule 1, lines 271-273 |
> | A card canceled or archived while it was built stays a link of its story's stack in every later plan (`R-KEPT`). | spec line 96; D5 rule 1, lines 268-271 |
> | A card added under a `done` story is run, whoever closed the story (`R-REOPEN`). | spec line 98; D5 rule 3, lines 275-278 |
> | A person who wants a built card built again sets it to `todo`. | D5 rule 1, line 273 |
> | `built_tree` gives a new tree; the board's tree is not changed. | spec §6.1, line 454; plan Task A2, lines 146-150 |
> | The "not kept when another `done` row of its story records the same base" exception is already folded into `RecordedWork.kept`. | D5 rule 1, lines 269-271; `unlit/modules/runs/domain/census.py` `RecordedWork` docstring |
> | Gates `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`; ≤300 changed lines; no `#` comments; contract-only docstrings; a new `logic/` file has its unit test in the same card. | plan "Global constraints", lines 32-60; repository `CLAUDE.md` |
>
> Where this card differs from the parent spec or plan, this card is right (the card says so). Two such differences:
>
> 1. `reopened_stories` takes a second argument, `plan: Census`, the census of the built tree. The parent spec (line 456)
>    and plan (line 151) give it the tree alone. Reason: a `done` story whose only open-looking subtask is a built card
>    with a missed mark (rule 2 below) has nothing to build; it must not be opened, because no lane would close it again.
> 2. The parent spec §6.1 line 454 names "rules 1 and 3 of D5"; the card's rule 2 (the missed `done` mark) is the second
>    sentence of D5 rule 1 (lines 271-273). Both are in scope.
>
> ## Status words
>
> From `unlit/modules/runs/application/logic/card_status.py`, all compared in any case:
>
> - **out of play**: `canceled` or `archived` (`is_out_of_play`);
> - **finished**: `done` or `merged` (`is_finished`);
> - **open**: neither finished nor out of play.
>
> The words `done` and `in_progress` in the rules below are also compared in any case. A status this card writes is the
> lower-case word `done` or `in_progress`.
>
> ## Behaviour
>
> ### Shape walked
>
> `root` is the milestone card. Its `children` are the stories; each story's `children` are its subtasks. Only these two
> levels are read by the rules. The root's own status, and any node below a subtask, is copied unchanged.
>
> ### `built_tree(root, recorded) -> CardNode`
>
> Answers a new tree with the same nodes, in the same order, with the same fields, except the statuses the rules below
> set. Rules 1 and 2 are applied to every subtask first; rule 3 reads the subtasks as rules 1 and 2 left them.
>
> 1. **Kept.** A subtask whose id is in `recorded.kept` and whose status is out of play reads `done`. Its work is in the
>    stack, so it stays a link.
> 2. **Missed mark.** A subtask whose id is a key of `recorded.branches` and whose status is `in_progress` reads `done`.
>    The board missed its mark; without this the card is built a second time.
> 3. **Reopened.** A story whose status is `done` (not `merged`) and that has at least one open subtask reads
>    `in_progress`. It does so whatever any row says (the story's id may or may not be in `recorded.stories`) and
>    whoever closed it. No rule reads a story's own row.
>
> Everything else is unchanged, in particular:
>
> - a built subtask (key of `recorded.branches`, in `kept` or not) set back to `todo` stays `todo`: a person wants it
>   built again;
> - a subtask in `in_progress` whose id is not a key of `recorded.branches` stays `in_progress`;
> - an out-of-play subtask whose id is not in `recorded.kept` stays out of play (whether or not it is a key of
>   `recorded.branches`);
> - a `merged` story stays `merged`, whatever its subtasks;
> - a `done` story whose subtasks are all finished or out of play (after rules 1 and 2) stays `done`;
> - a story with no subtasks keeps its status;
> - an id of `recorded` that matches no subtask (a story, the root, a card not on the tree) changes nothing.
>
> **Purity.** `root`, every node under it, every `children` and `blocked_by` list, and `recorded` are unchanged after
> the call, and the answer shares no node or list with `root`: changing the answer later does not change `root`.
>
> ### `reopened_stories(root, plan) -> list[str]`
>
> `root` is the board's own tree (not the built one); `plan` is the census of the built tree, as
> `flatten_milestone(built_tree(root, recorded), ...)` makes it.
>
> Answers the ids of the stories in `root.children` whose status in `root` is `done` (not `merged`) and whose
> `StoryPlan` in `plan` (matched by id) has status `in_progress`, in the order of `root.children`. A story with no
> `StoryPlan` in `plan` is not answered. No story: an empty list. Neither argument is changed.
>
> ### Error paths
>
> None of its own: both functions are total over a well-formed `CardNode` and `RecordedWork`/`Census`. They raise
> nothing; invalid nodes cannot be built (pydantic refuses an empty `id` or `status`).
>
> ## Tests
>
> One new file, `tests/modules/runs/application/logic/test_built_tree.py`, **unit tier**: both functions are pure logic
> under `application/logic/`, so `xarch where` puts their test beside the other `logic/` unit tests; no wiring, store,
> git or clock is involved. Tables are `pytest.mark.parametrize` with `pytest.param(..., id=<name>)`, as in
> `tests/modules/runs/application/logic/test_recorded_work.py`. Trees are built with `a_card(id, status, children)` from
> `tests/modules/runs/builders.py`; `RecordedWork(...)` is built directly. Nothing is added to `tests/fakes/`.
>
> ### `built_tree` table (one test, ids exactly as below)
>
> Each row gives a milestone tree, a `RecordedWork`, and the expected `{card id: status}` of the answer for every story
> and subtask.
>
> | id | given | expected |
> | --- | --- | --- |
> | `a_kept_card_canceled_since_reads_done` | subtask `canceled`, id in `kept` and `branches`; story `in_progress` | subtask `done` |
> | `archived_too` | subtask `archived` (mixed case, e.g. `Archived`), id in `kept` | subtask `done` |
> | `a_built_card_set_back_to_todo_stays_todo` | subtask `todo`, id in `kept` and `branches` | subtask `todo` |
> | `a_built_card_whose_done_mark_was_missed_reads_done` | subtask `in_progress`, id a key of `branches`, not in `kept` | subtask `done` |
> | `a_card_in_progress_with_no_done_row_stays_so` | subtask `in_progress`, `recorded` empty | subtask `in_progress` |
> | `a_canceled_card_that_is_not_kept_stays_out` | subtask `canceled`, id a key of `branches` but not in `kept` | subtask `canceled` |
> | `a_done_story_with_a_new_card_reads_in_progress` | story `done`, one `done` subtask and one `todo` subtask, story id in `stories` | story `in_progress` |
> | `whatever_closed_it` | story `done`, a `todo` subtask, `recorded` empty (no row for the story) | story `in_progress` |
> | `a_merged_story_stays_merged` | story `merged`, a `todo` subtask | story `merged` |
> | `a_done_story_with_only_canceled_cards_open_stays_done` | story `done`, one `done` subtask, one `canceled` subtask not in `kept` | story `done`, subtask `canceled` |
>
> ### `the_given_tree_is_not_changed` (own test)
>
> A tree where every rule fires (a kept canceled subtask, a missed-mark subtask, a `done` story with a `todo` subtask).
> After `built_tree`, `root` equals a deep copy taken before the call; and setting a status on a node of the answer
> leaves `root` equal to that copy.
>
> ### `reopened_stories` table (one test, ids exactly as below)
>
> Each row gives a board tree and a `RecordedWork`; the census is `flatten_milestone(built_tree(root, recorded),
> recorded.branches)`, real code, so the census is the one a run would plan from.
>
> | id | given | expected |
> | --- | --- | --- |
> | `none` | every story `todo` or `in_progress`, or `done` with all subtasks finished | `[]` |
> | `two_in_board_order` | three stories, the first and third `done` with a `todo` subtask, the second `done` and finished | `[first, third]`, in `root.children` order |
> | `a_done_story_whose_one_card_missed_its_mark_is_not_opened` | story `done`, its only open-looking subtask `in_progress` with id a key of `branches` | `[]` |
>
> ### Review focus (inputs the tables do not pin; the planner adds a row for each to the owning table)
>
> 1. Mixed-case `Done`/`IN_PROGRESS` on a story or subtask: rules match in any case; a row `a_done_story_in_mixed_case_reads_in_progress`.
> 2. A `done` story with a `blocked` subtask: `blocked` is open, so the story reads `in_progress`.
> 3. A subtask in `kept` whose status is `done` already: stays `done` (no-op).
> 4. A story or root id placed in `recorded.kept`: the story or root status is unchanged.
> 5. A `done` story in `root` missing from `plan` (`reopened_stories`): not answered.
>
> ## Out of scope
>
> - Writing any status on the board, including the `in_progress` write on a reopened story (card 1.11).
> - The preflight and the shape check that read the built tree (card 1.6).
> - `RecordedWork` and `recorded_work` (already on `HEAD`, card 1.2); `flatten_milestone` and `SubtaskPlan.branch`
>   (already on `HEAD`, an earlier card).
> - D11 built-work problems and D12 stack links (`built_work.py`, `stack_links.py`): sibling cards.
> - Any edit to `unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`, `live_board_service.py`,
>   `board_preflight_service.py`, `board_milestone_service.py`, `board_run_service.py`; any new event kind, run status,
>   command or exit code.
>
> ## Stop conditions
>
> - A rule here needs the story's own row: none does, so the card proceeds.
> - The change passes 300 changed lines (`git diff -M --numstat`), or an existing test fails: stop and report.
>
> ## For the planner
>
> - Files: create `unlit/modules/runs/application/logic/built_tree.py` and
>   `tests/modules/runs/application/logic/test_built_tree.py`; nothing else. Estimate about 180 lines.
> - One task: both functions and the test file together (a new `logic/` file without its test fails
>   `guards.dead-code.untested`).
> - Build the answer with `CardNode.model_copy(update={...})` over copied children lists, never by assigning to `root`'s
>   nodes. Reuse `is_finished` and `is_out_of_play` from `card_status.py`; do not copy their sets.
> - Import only from `unlit/modules/runs/domain/` and `unlit/modules/runs/application/logic/` (run
>   `uv run xarch where unlit/modules/runs/application/logic/built_tree.py` first).
> - Follow the plan format of the writing-plans methodology (header, Global Constraints copied from the table above,
>   Review Focus with the five lines above, TDD steps).

---

## File Structure

| File | Responsibility |
| --- | --- |
| `unlit/modules/runs/application/logic/built_tree.py` (create) | `built_tree` and `reopened_stories`, pure; private helpers `_built_story`, `_built_subtask`, `_is_open` |
| `tests/modules/runs/application/logic/test_built_tree.py` (create) | unit tier: the `built_tree` table, the purity test, the `reopened_stories` table, the missing-story test |

`uv run xarch where unlit/modules/runs/application/logic/built_tree.py` answers: part `application/logic/` in module
`runs`; may import its own module's `application/logic/` and `domain/`, `kernel/`, `kernel/logic/`; tested by the unit
tier at `tests/modules/runs/application/logic/test_built_tree.py`.

Facts the engineer needs, read from the code on `HEAD`:

- `CardNode` (`unlit/modules/runs/domain/published.py:56-71`) is a mutable pydantic model with `id`, `title`,
  `status`, `description`, `blocked_by: list[str]`, `created_at`, `children: list[CardNode]`.
- `RecordedWork` (`unlit/modules/runs/domain/census.py`) is a frozen dataclass `RecordedWork(branches: Mapping[str,
  str], kept: frozenset[str], stories: frozenset[str])`.
- `Census(milestone_title: str, stories: list[StoryPlan])`; `StoryPlan(id, title, status, blocked_by, subtasks)`.
- `flatten_milestone(root, branches=None) -> Census` (`unlit/modules/runs/application/logic/flatten_milestone.py:9`)
  drops out-of-play cards, orders stories by `order_siblings` (by `blocked_by`, then `created_at or ""`, then id), and
  passes every status through unchanged except exactly `blocked`, which reads `todo`.
- `is_finished(status)` and `is_out_of_play(status)` (`unlit/modules/runs/application/logic/card_status.py`) compare in
  any case.
- Test builders (`tests/modules/runs/builders.py`): `a_card(id, status="todo", children=None) -> CardNode` (no
  `created_at`, no `blocked_by`) and `a_story_plan(id, blocked_by=None, status="todo", subtasks=None) -> StoryPlan`.

---

### Task 1: `built_tree` and `reopened_stories`

**Files:**
- Create: `unlit/modules/runs/application/logic/built_tree.py`
- Test: `tests/modules/runs/application/logic/test_built_tree.py`

**Interfaces:**
- Consumes: `CardNode` from `unlit.modules.runs.domain.published`; `Census`, `RecordedWork` from
  `unlit.modules.runs.domain.census`; `is_finished(status: str | None) -> bool`, `is_out_of_play(status: str | None)
  -> bool` from `unlit.modules.runs.application.logic.card_status`; in the test only,
  `flatten_milestone(root: CardNode, branches: Mapping[str, str] | None = None) -> Census`.
- Produces: `built_tree(root: CardNode, recorded: RecordedWork) -> CardNode` and
  `reopened_stories(root: CardNode, plan: Census) -> list[str]` in
  `unlit.modules.runs.application.logic.built_tree` (read by cards 1.6 and 1.11).

- [ ] **Step 1: Write the failing test file**

Create `tests/modules/runs/application/logic/test_built_tree.py` with exactly this content:

```python
from copy import deepcopy

import pytest

from tests.modules.runs.builders import a_card, a_story_plan
from unlit.modules.runs.application.logic.built_tree import built_tree, reopened_stories
from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.domain.census import Census, RecordedWork
from unlit.modules.runs.domain.published import CardNode


def a_tree(*stories: CardNode, status: str = "in_progress") -> CardNode:
    return a_card("m", status, list(stories))


def a_recorded(branches: tuple[str, ...] = (), kept: tuple[str, ...] = (), stories: tuple[str, ...] = ()) -> RecordedWork:
    return RecordedWork(
        branches={card_id: f"m1/task-{card_id}" for card_id in branches}, kept=frozenset(kept), stories=frozenset(stories),
    )


def statuses(root: CardNode) -> dict[str, str]:
    found: dict[str, str] = {}
    for story in root.children:
        found[story.id] = story.status
        found.update({subtask.id: subtask.status for subtask in story.children})
    return found


@pytest.mark.parametrize("root, recorded, expected", [
    pytest.param(
        a_tree(a_card("s1", "in_progress", [a_card("t1", "canceled")])),
        a_recorded(branches=("t1",), kept=("t1",)),
        {"s1": "in_progress", "t1": "done"},
        id="a_kept_card_canceled_since_reads_done",
    ),
    pytest.param(
        a_tree(a_card("s1", "in_progress", [a_card("t1", "Archived")])),
        a_recorded(branches=("t1",), kept=("t1",)),
        {"s1": "in_progress", "t1": "done"},
        id="archived_too",
    ),
    pytest.param(
        a_tree(a_card("s1", "in_progress", [a_card("t1", "todo")])),
        a_recorded(branches=("t1",), kept=("t1",)),
        {"s1": "in_progress", "t1": "todo"},
        id="a_built_card_set_back_to_todo_stays_todo",
    ),
    pytest.param(
        a_tree(a_card("s1", "in_progress", [a_card("t1", "in_progress")])),
        a_recorded(branches=("t1",)),
        {"s1": "in_progress", "t1": "done"},
        id="a_built_card_whose_done_mark_was_missed_reads_done",
    ),
    pytest.param(
        a_tree(a_card("s1", "in_progress", [a_card("t1", "in_progress")])),
        a_recorded(),
        {"s1": "in_progress", "t1": "in_progress"},
        id="a_card_in_progress_with_no_done_row_stays_so",
    ),
    pytest.param(
        a_tree(a_card("s1", "in_progress", [a_card("t1", "canceled")])),
        a_recorded(branches=("t1",)),
        {"s1": "in_progress", "t1": "canceled"},
        id="a_canceled_card_that_is_not_kept_stays_out",
    ),
    pytest.param(
        a_tree(a_card("s1", "done", [a_card("t1", "done"), a_card("t2", "todo")])),
        a_recorded(branches=("t1",), kept=("t1",), stories=("s1",)),
        {"s1": "in_progress", "t1": "done", "t2": "todo"},
        id="a_done_story_with_a_new_card_reads_in_progress",
    ),
    pytest.param(
        a_tree(a_card("s1", "done", [a_card("t1", "todo")])),
        a_recorded(),
        {"s1": "in_progress", "t1": "todo"},
        id="whatever_closed_it",
    ),
    pytest.param(
        a_tree(a_card("s1", "merged", [a_card("t1", "todo")])),
        a_recorded(),
        {"s1": "merged", "t1": "todo"},
        id="a_merged_story_stays_merged",
    ),
    pytest.param(
        a_tree(a_card("s1", "done", [a_card("t1", "done"), a_card("t2", "canceled")])),
        a_recorded(),
        {"s1": "done", "t1": "done", "t2": "canceled"},
        id="a_done_story_with_only_canceled_cards_open_stays_done",
    ),
    pytest.param(
        a_tree(a_card("s1", "Done", [a_card("t1", "todo"), a_card("t2", "IN_PROGRESS")])),
        a_recorded(branches=("t2",)),
        {"s1": "in_progress", "t1": "todo", "t2": "done"},
        id="a_done_story_in_mixed_case_reads_in_progress",
    ),
    pytest.param(
        a_tree(a_card("s1", "done", [a_card("t1", "done"), a_card("t2", "blocked")])),
        a_recorded(),
        {"s1": "in_progress", "t1": "done", "t2": "blocked"},
        id="a_done_story_with_a_blocked_card_reads_in_progress",
    ),
    pytest.param(
        a_tree(a_card("s1", "in_progress", [a_card("t1", "done")])),
        a_recorded(branches=("t1",), kept=("t1",)),
        {"s1": "in_progress", "t1": "done"},
        id="a_kept_card_already_done_stays_done",
    ),
    pytest.param(
        a_tree(a_card("s1", "canceled", [a_card("t1", "done")]), a_card("s2", "in_progress", [a_card("t2", "todo")]),
               status="archived"),
        a_recorded(branches=("m", "s1", "s2"), kept=("m", "s1"), stories=("s1", "s2")),
        {"s1": "canceled", "t1": "done", "s2": "in_progress", "t2": "todo"},
        id="a_story_or_root_id_in_recorded_changes_nothing",
    ),
    pytest.param(
        a_tree(a_card("s1", "done")),
        a_recorded(branches=("x",), kept=("x",)),
        {"s1": "done"},
        id="a_story_with_no_subtasks_keeps_its_status",
    ),
])
def test_built_tree_sets_the_statuses_a_run_plans_from(root, recorded, expected):
    result = built_tree(root, recorded)

    assert statuses(result) == expected
    assert list(statuses(result)) == list(statuses(root))
    assert result.status == root.status


def test_the_given_tree_is_not_changed():
    s1 = a_card("s1", "in_progress", [a_card("t1", "canceled", [a_card("g1")]), a_card("t2", "in_progress")])
    s2 = a_card("s2", "done", [a_card("t3", "done"), a_card("t4", "todo")]).model_copy(update={"blocked_by": ["s1"]})
    root = a_tree(s1, s2)
    recorded = a_recorded(branches=("t1", "t2", "t3"), kept=("t1", "t3"), stories=("s1", "s2"))
    before = root.model_copy(deep=True)
    recorded_before = deepcopy(recorded)

    result = built_tree(root, recorded)

    assert statuses(result) == {"s1": "in_progress", "t1": "done", "t2": "done", "s2": "in_progress", "t3": "done",
                                "t4": "todo"}
    assert result.children[0].children[0].children == root.children[0].children[0].children
    assert result.children[1].blocked_by == ["s1"]
    assert root == before
    assert recorded == recorded_before

    result.status = "done"
    result.children[0].status = "merged"
    result.children[0].children[0].children[0].status = "done"
    result.children[0].children[0].children.append(a_card("g2"))
    result.children[1].blocked_by.append("s9")
    result.children[1].children.append(a_card("t5"))
    result.children.append(a_card("s3"))

    assert root == before


@pytest.mark.parametrize("root, recorded, expected", [
    pytest.param(
        a_tree(a_card("s1", "todo", [a_card("t1", "todo")]), a_card("s2", "in_progress", [a_card("t2", "in_progress")]),
               a_card("s3", "done", [a_card("t3", "done"), a_card("t4", "merged"), a_card("t5", "canceled")])),
        a_recorded(),
        [],
        id="none",
    ),
    pytest.param(
        a_tree(a_card("s1", "done", [a_card("t1", "done"), a_card("t2", "todo")]).model_copy(update={"blocked_by": ["s3"]}),
               a_card("s2", "done", [a_card("t3", "done")]),
               a_card("s3", "done", [a_card("t4", "todo")])),
        a_recorded(),
        ["s1", "s3"],
        id="two_in_board_order",
    ),
    pytest.param(
        a_tree(a_card("s1", "done", [a_card("t1", "done"), a_card("t2", "in_progress")])),
        a_recorded(branches=("t1", "t2"), kept=("t1",), stories=("s1",)),
        [],
        id="a_done_story_whose_one_card_missed_its_mark_is_not_opened",
    ),
    pytest.param(
        a_tree(a_card("s1", "DONE", [a_card("t1", "todo")])),
        a_recorded(),
        ["s1"],
        id="a_done_story_in_mixed_case_is_answered",
    ),
    pytest.param(
        a_tree(a_card("s1", "merged", [a_card("t1", "todo")])),
        a_recorded(),
        [],
        id="a_merged_story_is_not_answered",
    ),
])
def test_reopened_stories_names_the_done_stories_a_run_opens(root, recorded, expected):
    plan = flatten_milestone(built_tree(root, recorded), recorded.branches)
    root_before = root.model_copy(deep=True)
    plan_before = deepcopy(plan)

    result = reopened_stories(root, plan)

    assert result == expected
    assert root == root_before
    assert plan == plan_before


def test_a_done_story_missing_from_the_plan_is_not_answered():
    root = a_tree(a_card("s1", "done", [a_card("t1", "todo")]), a_card("s2", "done", [a_card("t2", "todo")]))
    plan = Census(milestone_title="card m", stories=[a_story_plan("s2", status="in_progress")])

    assert reopened_stories(root, plan) == ["s2"]
```

Notes for the engineer on the rows:

- `two_in_board_order`: `s1` is blocked by `s3`, so the census lists `s2, s3, s1`; the answer must still be
  `["s1", "s3"]`, the order of `root.children`. Do not sort by the census.
- `a_done_story_whose_one_card_missed_its_mark_is_not_opened`: `t2` reads `done` by rule 2, so `s1` stays `done` in the
  built tree and its `StoryPlan` status is `done`, not `in_progress`.
- `a_story_or_root_id_in_recorded_changes_nothing`: the root `m` is `archived` and in `kept`, the story `s1` is
  `canceled` and in `kept`, the story `s2` is `in_progress` and a key of `branches`; none of them changes.

- [ ] **Step 2: Run the test file to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_built_tree.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.built_tree'`.

- [ ] **Step 3: Write the implementation**

Create `unlit/modules/runs/application/logic/built_tree.py` with exactly this content:

```python
from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.domain.census import Census, RecordedWork
from unlit.modules.runs.domain.published import CardNode


def built_tree(root: CardNode, recorded: RecordedWork) -> CardNode:
    """The tree a run with `recorded` rows plans from: a new copy of `root` in which only these statuses differ.

    `root.children` are the stories and their `children` the subtasks. A subtask in `recorded.kept` whose status is
    `canceled` or `archived` reads `done`; a subtask that is a key of `recorded.branches` and whose status is
    `in_progress` reads `done`. Then a story whose status is `done` and that has a subtask neither finished nor out of
    play reads `in_progress`. Statuses are compared in any case. The root, a `merged` story and every node below a
    subtask keep their status; nodes keep their order and every other field. `root` and `recorded` are not changed,
    and the answer shares no node or list with `root`.
    """
    stories = [_built_story(story, recorded) for story in root.children]
    return root.model_copy(update={"children": stories, "blocked_by": list(root.blocked_by)})


def reopened_stories(root: CardNode, plan: Census) -> list[str]:
    """Ids of the stories of `root` whose status is `done` and whose story in `plan` has status `in_progress`.

    Both statuses are compared in any case; the ids come in the order of `root.children`. A story absent from `plan` is
    not named. Neither argument is changed.
    """
    planned = {story.id: story.status.lower() for story in plan.stories}
    return [
        story.id
        for story in root.children
        if story.status.lower() == "done" and planned.get(story.id) == "in_progress"
    ]


def _built_story(story: CardNode, recorded: RecordedWork) -> CardNode:
    subtasks = [_built_subtask(subtask, recorded) for subtask in story.children]
    reopened = story.status.lower() == "done" and any(_is_open(subtask.status) for subtask in subtasks)
    return story.model_copy(
        update={
            "status": "in_progress" if reopened else story.status,
            "children": subtasks,
            "blocked_by": list(story.blocked_by),
        },
    )


def _built_subtask(subtask: CardNode, recorded: RecordedWork) -> CardNode:
    kept = subtask.id in recorded.kept and is_out_of_play(subtask.status)
    missed = subtask.id in recorded.branches and subtask.status.lower() == "in_progress"
    return subtask.model_copy(deep=True, update={"status": "done"} if kept or missed else None)


def _is_open(status: str) -> bool:
    return not is_finished(status) and not is_out_of_play(status)
```

Why it is shaped so:

- `model_copy(update=...)` is shallow, so the root and each story get new `children` and `blocked_by` lists; a subtask
  is copied with `deep=True`, so its `blocked_by` and everything below it are new objects too.
- Rule 3 reads the subtasks *after* rules 1 and 2 (`subtasks`, not `story.children`), so a story whose only open-looking
  subtask had a missed mark stays `done`.
- Do not copy the status sets of `card_status.py`; call `is_finished` and `is_out_of_play`.

- [ ] **Step 4: Run the test file to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_built_tree.py`
Expected: PASS, `22 passed` (15 `built_tree` rows, 1 purity test, 5 `reopened_stories` rows, 1 missing-story test).

- [ ] **Step 5: Run the lint and architecture gates on the change**

Run: `timeout 300 uv run ruff check unlit/modules/runs/application/logic/built_tree.py tests/modules/runs/application/logic/test_built_tree.py`
Expected: `All checks passed!`

Run: `timeout 300 uv run xarch check --strict`
Expected: exits 0 with no finding (in particular no `no-comments`, `dead-code.untested` or import finding for
`built_tree.py`).

Run: `git diff -M --numstat HEAD; git status --short`
Expected: only the two new files (plus the spec and plan under `docs/`), together under 300 lines. If over 300, stop
and report.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/logic/built_tree.py tests/modules/runs/application/logic/test_built_tree.py
git commit -m "feat(runs): built_tree gives the tree a run with rows plans from"
```

(The workflow adds the `Plan-Hash` trailer and the attribution lines; the full suite `uv run pytest -q -n 4` runs in
the verify step.)

---

## Self-review against the spec

- Rule 1 (kept, out of play → `done`): rows `a_kept_card_canceled_since_reads_done`, `archived_too`; negative rows
  `a_canceled_card_that_is_not_kept_stays_out`, `a_kept_card_already_done_stays_done`.
- Rule 2 (key of `branches` and `in_progress` → `done`): rows `a_built_card_whose_done_mark_was_missed_reads_done`,
  `a_done_story_in_mixed_case_reads_in_progress` (`IN_PROGRESS`); negative row
  `a_card_in_progress_with_no_done_row_stays_so`.
- Rule 3 (`done` story with an open subtask → `in_progress`, whatever any row says): rows
  `a_done_story_with_a_new_card_reads_in_progress` (story in `stories`), `whatever_closed_it` (no row),
  `a_done_story_with_a_blocked_card_reads_in_progress`, `a_done_story_in_mixed_case_reads_in_progress`; negative rows
  `a_merged_story_stays_merged`, `a_done_story_with_only_canceled_cards_open_stays_done`,
  `a_story_with_no_subtasks_keeps_its_status`.
- Rule 3 reads subtasks after rules 1 and 2: `a_done_story_whose_one_card_missed_its_mark_is_not_opened` and
  `test_the_given_tree_is_not_changed` (`s1` in_progress with `t2` missed mark).
- Built card set back to `todo` stays `todo`: `a_built_card_set_back_to_todo_stays_todo`.
- Ids of `recorded` that match no subtask change nothing: `a_story_or_root_id_in_recorded_changes_nothing`,
  `a_story_with_no_subtasks_keeps_its_status` (`x` not on the tree); root status asserted in every row.
- Order and fields kept, purity, no sharing: key-order assertion in every row; `test_the_given_tree_is_not_changed`
  (deep copy compared before and after mutating the answer at every level, grandchild copied unchanged, `blocked_by`
  kept, `recorded` unchanged).
- `reopened_stories`: rows `none`, `two_in_board_order`, `a_done_story_whose_one_card_missed_its_mark_is_not_opened`,
  `a_done_story_in_mixed_case_is_answered`, `a_merged_story_is_not_answered`; missing from `plan`:
  `test_a_done_story_missing_from_the_plan_is_not_answered`; arguments unchanged asserted in the table test.
- Error paths: none; no `raise` in the implementation.
- Out of scope respected: two new files only; no board write, no edit to `domain/models.py` or any service.
- Placeholder scan: none. Names: `built_tree`, `reopened_stories`, `a_tree`, `a_recorded`, `statuses` used
  consistently.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 34bf0eb2 -->
