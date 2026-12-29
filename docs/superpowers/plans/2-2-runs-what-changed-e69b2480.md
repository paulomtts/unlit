# 2.2 runs: what changed between two plans — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One pure function, `plan_changes(before, after, taken)`, names the cards a new plan adds and the cards it drops, as the JSON-ready payload `{"added": [...], "removed": [...]}` of the `board_replan` notice.

**Architecture:** Added to the existing pure file `unlit/modules/runs/application/logic/pending_work.py` (card 2.1). It reduces each `Census` to sets of subtask ids — *held* (every subtask, any status) and *remaining* (via the existing `remaining_subtasks(story)`) — matched by id across the whole census, and returns sorted set differences. `pending_work`, `drifted` and `_finished_ids` stay as they are.

**Tech Stack:** Python 3.13, dataclasses in `unlit/modules/runs/domain/census.py`, pytest with `@pytest.mark.parametrize` and `pytest.param(..., id=...)`.

**Spec:** `docs/superpowers/specs/2-2-runs-what-changed-e69b2480.md` (prepended below in full; read it before starting).

## Global Constraints

- `plan_changes(before: Census, after: Census, taken: Collection[str]) -> dict[str, list[str]]` lives in `unlit/modules/runs/application/logic/pending_work.py`: part `application/logic/` of module `runs`, pure, no I/O, no clock; may import only the module's `application/logic/` and `domain/`, and `kernel`.
- `added` = sorted ids in *remaining(after)* and not in *held(before)*; `removed` = sorted ids in *remaining(before)*, not in `taken`, and not in *remaining(after)*. Exactly two keys, in the order `added`, `removed`; values are new `list`s of `str`, sorted ascending, no duplicates.
- `PendingWork`, `pending_work`, `drifted` and `_finished_ids` are not changed. `census.py`, `story_doneness.py`, `card_status.py`, `flatten_milestone.py`, `tests/modules/runs/builders.py` and `tests/fakes/` are not edited.
- No `#` comments in `unlit/` or `tests/` (the `xarch` guard `no-comments`). Docstrings state the contract only.
- No `_name` imported across modules; the new public name is reached by a test (`dead-code.untested`).
- Tests: only in `tests/modules/runs/application/logic/test_pending_work.py`, unit tier: one table `PLAN_CHANGE_ROWS` and one function `test_plan_changes`. Existing tests and assertions are not edited (the import line on line 7 only gains `plan_changes`).
- Ruff line length is 140 (`ruff.toml`).
- At most 300 changed lines (`git diff -M --numstat`); this plan adds about 130.
- Temporary files only via `tempfile`/`tmp_path` (none are needed here).
- Never loosen the profile, a guard, a gate or an existing test.
- STEP LIMIT: run only the one test file and the two checks; the verify step runs the full gates.

## Review Focus

1. A card held finished in `before` and set back to `todo` in `after` (a person reopens it) must not be named `added`: "does not hold at all" means absent from `before` — row `a_finished_card_set_back_to_todo_is_not_added` (Task 1). Also held out of play (row `a_card_held_out_of_play_is_not_added`, built directly since `flatten_milestone` drops canceled cards) and held under a closed story (row `a_card_held_under_a_closed_story_is_not_added`).
2. A remaining card whose story `after` closes (story set `done` while the card is still `todo`) must be named `removed` — row `a_remaining_card_whose_story_closes_is_removed` (Task 1).
3. Statuses in another case (`DONE`, `Merged`) read as finished, so such cards are `removed` — row `statuses_in_another_case_read_as_finished` (Task 1).
4. `taken` narrows only `removed`: a new card whose id is in `taken` is still `added` — row `taken_never_narrows_added` (Task 1). `taken` as a list with an unknown id is covered by `a_taken_card_is_not_removed`.
5. A card that `after` lists under two stories is named once (no duplicates); titles and order never matter — rows `a_card_listed_twice_is_named_once` and `titles_are_never_read` (Task 1).

---

### Task 1: `plan_changes` and its table

**Files:**
- Modify: `unlit/modules/runs/application/logic/pending_work.py` (imports at lines 1–4; append after `drifted`, before `_finished_ids` at line 40)
- Test: `tests/modules/runs/application/logic/test_pending_work.py` (import at line 7; append at the end of the file, after line 223)

**Interfaces:**
- Consumes: `remaining_subtasks(story: StoryPlan) -> list[SubtaskPlan]` from `unlit/modules/runs/application/logic/story_doneness.py`; `Census` from `unlit/modules/runs/domain/census.py`. Test helpers already in the test file: `a_board(*stories: CardNode) -> Census`, `the_base(t2="todo", s2="todo", t3="todo") -> Census` (stories `s1` in_progress [`t1` done, `t2`], `s2` [`t3`]), `the_base_retitled() -> Census`; from `tests/modules/runs/builders.py`: `a_card(id, status="todo", children=None)`, `a_story_plan(id, blocked_by=None, status="todo", subtasks=None)`, `a_subtask_plan(id, status="todo")`.
- Produces: `plan_changes(before: Census, after: Census, taken: Collection[str]) -> dict[str, list[str]]`, imported by card 4.4 from `unlit.modules.runs.application.logic.pending_work`.

- [ ] **Step 1: Write the failing test**

In `tests/modules/runs/application/logic/test_pending_work.py`, change line 7 from

```python
from unlit.modules.runs.application.logic.pending_work import PendingWork, drifted, pending_work
```

to

```python
from unlit.modules.runs.application.logic.pending_work import PendingWork, drifted, pending_work, plan_changes
```

Then append at the end of the file (after `test_pending_work_ignores_text_and_story_status`), keeping two blank lines before the table:

```python


PLAN_CHANGE_ROWS = [
    pytest.param(the_base(), the_base(), set(), {"added": [], "removed": []}, id="none"),
    pytest.param(
        the_base(),
        a_board(
            a_card("s1", "in_progress", [a_card("t1", "done"), a_card("t2")]),
            a_card("s2", "todo", [a_card("t3")]),
            a_card("s3", "todo", [a_card("t5"), a_card("t4")]),
        ),
        set(),
        {"added": ["t4", "t5"], "removed": []},
        id="added",
    ),
    pytest.param(the_base(), the_base(t3="canceled"), set(), {"added": [], "removed": ["t3"]}, id="removed"),
    pytest.param(
        the_base(),
        a_board(
            a_card("s1", "in_progress", [a_card("t1", "done"), a_card("t2"), a_card("t3")]),
            a_card("s2", "todo"),
        ),
        set(),
        {"added": [], "removed": []},
        id="moved_is_neither",
    ),
    pytest.param(
        the_base(),
        a_board(
            a_card("s1", "in_progress", [a_card("t1", "done"), a_card("t2")]),
            a_card("s2", "todo", [a_card("t3")]),
            a_card("s3", "done", [a_card("t5")]),
        ),
        set(),
        {"added": [], "removed": []},
        id="a_card_under_a_story_the_plan_keeps_closed_is_not_added",
    ),
    pytest.param(
        the_base(), the_base(t3="canceled"), ["t3", "gone"], {"added": [], "removed": []}, id="a_taken_card_is_not_removed",
    ),
    pytest.param(
        the_base(t2="done"), the_base(), set(), {"added": [], "removed": []}, id="a_finished_card_set_back_to_todo_is_not_added",
    ),
    pytest.param(
        Census(
            milestone_title="m",
            stories=[
                a_story_plan("s1", status="in_progress", subtasks=[a_subtask_plan("t1", "done"), a_subtask_plan("t2", "canceled")]),
            ],
        ),
        Census(
            milestone_title="m",
            stories=[
                a_story_plan("s1", status="in_progress", subtasks=[a_subtask_plan("t1", "done"), a_subtask_plan("t2")]),
            ],
        ),
        set(),
        {"added": [], "removed": []},
        id="a_card_held_out_of_play_is_not_added",
    ),
    pytest.param(
        the_base(s2="done"), the_base(), set(), {"added": [], "removed": []}, id="a_card_held_under_a_closed_story_is_not_added",
    ),
    pytest.param(
        the_base(), the_base(s2="done"), set(), {"added": [], "removed": ["t3"]}, id="a_remaining_card_whose_story_closes_is_removed",
    ),
    pytest.param(
        the_base(),
        the_base(t2="DONE", t3="Merged"),
        set(),
        {"added": [], "removed": ["t2", "t3"]},
        id="statuses_in_another_case_read_as_finished",
    ),
    pytest.param(
        the_base(),
        a_board(
            a_card("s1", "in_progress", [a_card("t1", "done"), a_card("t2")]),
            a_card("s2", "todo", [a_card("t3"), a_card("t4")]),
        ),
        frozenset({"t4"}),
        {"added": ["t4"], "removed": []},
        id="taken_never_narrows_added",
    ),
    pytest.param(
        the_base(),
        Census(
            milestone_title="m",
            stories=[
                a_story_plan(
                    "s1", status="in_progress", subtasks=[a_subtask_plan("t1", "done"), a_subtask_plan("t2"), a_subtask_plan("t4")],
                ),
                a_story_plan("s2", subtasks=[a_subtask_plan("t3"), a_subtask_plan("t4")]),
            ],
        ),
        set(),
        {"added": ["t4"], "removed": []},
        id="a_card_listed_twice_is_named_once",
    ),
    pytest.param(the_base(), the_base_retitled(), set(), {"added": [], "removed": []}, id="titles_are_never_read"),
]


@pytest.mark.parametrize("before, after, taken, expected", PLAN_CHANGE_ROWS)
def test_plan_changes(before: Census, after: Census, taken: Collection[str], expected: dict[str, list[str]]) -> None:
    assert plan_changes(before, after, taken) == expected
    assert list(plan_changes(before, after, taken)) == ["added", "removed"]
```

Check every line is at most 140 characters (ruff will say so in Step 4 if not; wrap a long `a_story_plan(...)` call across lines with the subtasks list on its own line if needed). No `#` comments.

Why each row holds (base: `s1` in_progress [`t1` done, `t2` todo], `s2` todo [`t3` todo]; remaining(base) = {`t2`, `t3`}, held(base) = {`t1`, `t2`, `t3`}):
- `removed`: `flatten_milestone` drops the canceled `t3`, so it is absent from `after`, hence not remaining there.
- `a_card_under_a_story_the_plan_keeps_closed_is_not_added`: `remaining_subtasks` gives `[]` for the `done` story `s3`, so `t5` is not remaining in `after`.
- `a_finished_card_set_back_to_todo_is_not_added`: `t2` is held (finished) in `before`, so it is not added; remaining(before) = {`t3`} ⊆ remaining(after).
- `a_card_held_under_a_closed_story_is_not_added`: `t3` is held under the closed `s2` in `before`.
- `a_remaining_card_whose_story_closes_is_removed`: `s2` closed in `after` makes `t3` not remaining.
- `a_card_listed_twice_is_named_once`: the result comes from a set, so `t4` appears once.

- [ ] **Step 2: Run test to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_pending_work.py`
Expected: FAIL at collection with `ImportError: cannot import name 'plan_changes' from 'unlit.modules.runs.application.logic.pending_work'`.

- [ ] **Step 3: Write minimal implementation**

In `unlit/modules/runs/application/logic/pending_work.py`, change the imports (lines 1–4) to:

```python
from collections.abc import Collection

from unlit.modules.runs.application.logic.card_status import is_finished
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.domain.census import Census
```

Then insert, after the body of `drifted` (after line 37, `return pending_work(before, left_out) != pending_work(after, left_out)`) and before `def _finished_ids`, with two blank lines on each side:

```python
def plan_changes(before: Census, after: Census, taken: Collection[str]) -> dict[str, list[str]]:
    """The cards a move from the plan of `before` to the plan of `after` adds and drops, matched by subtask id.

    `added` holds the ids of the remaining subtasks of `after` (`remaining_subtasks`) that `before` does not hold in any
    status or story. `removed` holds the ids of the remaining subtasks of `before` that are not in `taken` and are not
    remaining in `after`. The result is a new dict with exactly the keys `added` then `removed`, each a new list of ids
    sorted ascending without duplicates. `taken` narrows only `removed`; ids in it on neither census are ignored. Titles,
    branches, `blocked_by` and order are never read; no argument is changed; any two censuses give a result.
    """
    held_before = frozenset(subtask.id for story in before.stories for subtask in story.subtasks)
    remaining_before = _remaining_ids(before)
    remaining_after = _remaining_ids(after)
    return {
        "added": sorted(remaining_after - held_before),
        "removed": sorted(remaining_before - frozenset(taken) - remaining_after),
    }
```

And append at the end of the file, after `_finished_ids` (two blank lines before it):

```python


def _remaining_ids(census: Census) -> frozenset[str]:
    return frozenset(subtask.id for story in census.stories for subtask in remaining_subtasks(story))
```

- [ ] **Step 4: Run tests and checks to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_pending_work.py`
Expected: PASS — every existing test plus 14 `test_plan_changes` rows.

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no findings (in particular no `no-comments`, `dead-code.untested` or import-boundary finding for `pending_work.py`).

Run: `git diff -M --numstat`
Expected: the two files, about 130 lines added in total (under 300).

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/logic/pending_work.py tests/modules/runs/application/logic/test_pending_work.py
git commit -m "feat(runs): the cards a new plan adds and drops"
```

---

## Self-review against the spec

- `plan_changes` signature, place, purity, imports: Task 1 Step 3.
- *held* / *remaining* across the whole census, by id: `held_before` and `_remaining_ids`, row `moved_is_neither`.
- `added`/`removed` definitions, sorting, no duplicates, key order, new dict/lists: Step 3; rows `added` (unsorted input `t5`, `t4`), `a_card_listed_twice_is_named_once`; the key-order assertion.
- Consequences: closed story never added (row 5), held in any status not added (Review Focus 1 rows), removed when finished/out of play/closed story/absent (rows `removed`, `statuses_in_another_case_read_as_finished`, `a_remaining_card_whose_story_closes_is_removed`), `taken` narrows only `removed` and may be any collection with unknown ids (rows `a_taken_card_is_not_removed` with a list, `taken_never_narrows_added` with a frozenset, `set()` elsewhere), text never read (row `titles_are_never_read`).
- The six named rows have exactly the spec's ids; the extra rows are the spec's permitted review-focus rows, same function and tier.
- No existing test or assertion edited; nothing in `tests/fakes/`; `census.py` and `story_doneness.py` untouched.

---

## The spec

The full spec follows, verbatim except that its headings are one level deeper, so the plan travels with it.

## 2.2 runs: what changed between two plans — design spec

Card `e69b2480`, plan key `live-board-3/plan-changes`, plan card 3.2 (this milestone's 2.2). Kind: behavior.
About 110 counted lines, added to two files that card 2.1 created.

### Goal

One pure function names the cards a new plan adds and the cards it drops, so that the notice of a replan
(`board_replan`, with the keys `added` and `removed`) can tell what changed.

### Inherited constraints

Parent design: `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on branch `docs/live-board-3-spec`
(read with `git show docs/live-board-3-spec:<path>`). Line numbers are of that file. Plan:
`docs/superpowers/plans/2026-12-28-live-board-3.md` on the same branch, card 3.2 and "Rules for every card" (lines
45–75).

- Section 6.1 (lines 489–492): `plan_changes(before, after, taken) -> {"added": [ids], "removed": [ids]}` lives in
  `L/pending_work.py` (`L` = `unlit/modules/runs/application/logic`), over two censuses of **plans**: `added` are
  the remaining subtasks of `after` that `before` does not hold at all; `removed` the remaining subtasks of
  `before`, not taken, that are not remaining in `after`.
- Section 7 (line 747): the notice `board_replan` carries the extra keys `added` and `removed`; no new event kind
  (line 743). This card gives only the values; who records the notice is card 4.4.
- Section 6.2 (line 584): the replan writes `board_replan` "with `plan_changes`", so the result is the notice's
  payload as is: a plain `dict` whose values are plain `list`s of ids (JSON-ready).
- `R-ADD` (line 209): a card added to a running milestone is run by the same run. `added` names the added cards the
  new plan will build. An added card that is already finished is planned as a link (R-ADD) but is not remaining,
  so it is not in `added` (the card's definition wins, card text: "where it differs ... this card is right").
- `R-CANCEL` (line 210): a card or story canceled or archived before it starts is never driven. Such a card stops
  being remaining, so it is `removed` unless taken.
- Section 4 (lines 308–310): a taken card is one the run has started or built; it is never named `removed` here,
  since its leaving is not a change the notice reports.
- Plan rules (lines 47–75): gates green with the card alone; no `#` comments; contract-only docstrings; the new
  public name is reached by a test (`dead-code.untested`); no `_name` imported across modules; tests run real code,
  nothing added to `tests/fakes/`.

### Inputs (existing, not changed)

- `Census`, `StoryPlan`, `SubtaskPlan` in `unlit/modules/runs/domain/census.py` (lines 16–45).
- `remaining_subtasks(story)` in `unlit/modules/runs/application/logic/story_doneness.py:18`: the story's subtasks
  that are neither finished (`done`/`merged`, any case) nor out of play (`canceled`/`archived`, any case), in census
  order; `[]` when the story itself is finished (closed).
- `unlit/modules/runs/application/logic/pending_work.py` already holds `PendingWork`, `pending_work`, `drifted` and
  the private `_finished_ids` (card 2.1). They are not changed.

### Behavior

Add to `unlit/modules/runs/application/logic/pending_work.py` (part `application/logic/` of module `runs`: pure, no
I/O, no clock; may import the module's `application/logic/` and `domain/`, and `kernel`):

#### `plan_changes(before: Census, after: Census, taken: Collection[str]) -> dict[str, list[str]]`

Definitions, all matched by subtask id across the whole census (the story a subtask sits under does not matter):

- *held(c)*: the ids of every subtask of every story of `c`, whatever the subtask's or the story's status.
- *remaining(c)*: the ids of `remaining_subtasks(story)` for every story of `c`.

Result:

- `added` = sorted ids in *remaining(after)* and not in *held(before)*.
- `removed` = sorted ids in *remaining(before)*, not in `taken`, and not in *remaining(after)*.
- The result is a new `dict` with exactly two keys, in the order `added`, `removed`; each value is a new `list` of
  `str`, sorted ascending, without duplicates. Two equal censuses give `{"added": [], "removed": []}`.

Consequences a caller can rely on:

- A card that moves to another story and stays remaining is in neither list.
- A card under a story that `after` holds closed (finished) is never `added`, even when the card itself is open.
- A card `before` held in any status (finished, out of play, or under a closed story) and that `after` holds as
  remaining is not `added`: "does not hold at all" means absent from `before`.
- A remaining card of `before` that `after` holds finished, out of play, under a closed story, or not at all is
  `removed`, unless its id is in `taken`.
- `taken` only narrows `removed`; it never changes `added`. It may be any collection (set, frozenset, list, tuple)
  and may hold ids on neither census; those are ignored.
- Titles, branches, `blocked_by`, order of stories and subtasks, and the milestone title are never read; changing
  them changes nothing in the result.
- No argument is changed. Any two censuses give a result; there is no error path.

Docstring (contract only, in the style of the file): what `added` and `removed` hold, sorted, key order, that
`taken` narrows only `removed`, that no argument is changed.

### Tests

All in `tests/modules/runs/application/logic/test_pending_work.py`, tier **unit** (the function is pure logic in
`application/logic/`; the tier of that file and of `xarch where` for it). Built with the existing helpers `a_board`
/ `the_base` / `a_card` of that file and `tests/modules/runs/builders.py`, so the censuses come from the real
`flatten_milestone`; a row that needs a status `flatten_milestone` drops may build the `Census` directly with
`a_story_plan` / `a_subtask_plan`. Nothing is added to `tests/fakes/`.

One table `PLAN_CHANGE_ROWS`, parametrized `before, after, taken, expected`, and one test function
`test_plan_changes` that asserts `plan_changes(before, after, taken) == expected` and
`list(plan_changes(before, after, taken)) == ["added", "removed"]` (key order). Rows (ids exactly these):

| id | before | after | taken | expected |
|---|---|---|---|---|
| `none` | the base | the base | `set()` | `{"added": [], "removed": []}` |
| `added` | the base | the base with new open cards `t5`, `t4` in an open story | `set()` | `added == ["t4", "t5"]` (sorted), `removed == []` |
| `removed` | the base | the base with an open card dropped (absent, or `canceled`) | `set()` | `added == []`, `removed == [<that id>]` |
| `moved_is_neither` | the base | an open card moved to another open story | `set()` | both empty |
| `a_card_under_a_story_the_plan_keeps_closed_is_not_added` | the base | a new open card under a story whose status is `done` | `set()` | both empty |
| `a_taken_card_is_not_removed` | the base | an open card dropped | `{<that id>}` (or a list with an unknown id too) | both empty |

The table and test are the whole test change; existing tests and assertions are not edited.

Review-focus rows the planner may add to the same table (same function, same tier), because they pin
consequences above that the six named rows do not: a card held finished in `before` and set back to `todo` in
`after` is not `added`; a remaining card whose story `after` closes is `removed`; statuses in another case
(`DONE`, `Merged`) read as finished.

### Out of scope

- Who records the `board_replan` notice and when (card 4.4); the replan service (section 6.2).
- `misplaced(root)` of section 6.1 (another card); `drifted` and `pending_work` (card 2.1, not changed).
- Any stored shape: no new field, event kind, status, command, option or exit code. `census.py`,
  `story_doneness.py` and every file the card lists as forbidden are not edited.

### Stop conditions

- The function needs the board's tree (`CardNode`) rather than two `Census` values: stop and say so. It does not;
  everything it reads is on `Census`.
- The change would pass 300 changed lines (`git diff -M --numstat`): stop and say where it would split.
- An existing test fails: stop and report it.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 2895f84c -->
