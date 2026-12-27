# 1.2 runs: what a recorded run already built: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the frozen value `RecordedWork(branches, kept, stories)` and the pure function `recorded_work(run)` that
reads from a run's rows which subtasks it finished, on which branch, which of them stay links of their story's stack,
and which stories it has a row for.

**Architecture:** One frozen dataclass next to `Census` in `unlit/modules/runs/domain/census.py`, and one new rule file
`unlit/modules/runs/application/logic/recorded_work.py` with one public `def` (style model: `story_tips.py`). The
function reads only `run.stories`, leaves out the story `INTEGRATE_STORY_ID`, and judges every `done` row's base within
its own story. Nothing calls it yet; card 1.3 is its first reader.

**Tech Stack:** Python 3.13, frozen `dataclasses`, pydantic models (`Run`, `StoryRun`, `SubtaskRun`), `pytest`
(`pytest.mark.parametrize` tables, names as one comma-separated string), `uv`, `ruff` (line length 140), `xarch`.

**Spec:** `docs/superpowers/specs/1-2-runs-what-a-6527bc42.md`, prepended below in full.

---

## The spec (prepended verbatim)

> # 1.2 runs: what a recorded run already built — design spec
>
> Card `6527bc42` (plan task A2, first half), `Plan-Key: live-board-2/recorded-work`. Requirements `R-KEPT`, `R-ONCE`
> of the parent spec `docs/superpowers/specs/2026-12-27-live-board-2-design.md` (branch `docs/live-board-2-spec`).
>
> ## 1. Goal
>
> One pure function reads from a run's rows what that run built:
>
> - the recorded branch of every subtask the run finished,
> - which of those finished subtasks stay links of their story's stack when their card is canceled since,
> - the stories the run has a row for.
>
> Nothing reads these values yet; the tree a run plans from (card 1.3) is their first reader.
>
> ## 2. Inherited constraints
>
> | Constraint | Source |
> |---|---|
> | A subtask whose row is `done` and whose card is now `canceled`/`archived` is kept as a link (`R-KEPT`) | parent spec D5 rule 1, lines 268-269; requirement table line 96 |
> | Exception: not kept when another `done` row **of its story** records the same base, because an older run already built the next card around it | parent spec D5 rule 1, lines 269-271 |
> | A subtask whose row is `done` is not built again because the board missed its mark (`R-ONCE`); this needs the set of `done` rows | parent spec D5 rule 1, lines 271-273; line 95 |
> | The branch of a `done` row is the row's branch (`R-BRANCH`, read by 1.3/A4) | parent spec D5 rule 2, line 274 |
> | `RecordedWork(branches, kept, stories)` lives in `domain/census.py` | parent spec §6.1, lines 444-447 |
> | `recorded_work(run) -> RecordedWork` in `L/recorded_work.py`; the rows of the story `integrate` are left out, its subtasks are named by story ids | parent spec §6.1, lines 452-453 |
> | No stored field of a run changes (`R-SAME`); `domain/models.py` is not edited | parent spec line 107; plan "Global constraints" |
> | A new `logic/` file has its unit test in the same card (`dead-code.untested`) | plan "Global constraints" |
> | No `#` comments; docstrings state the contract only | plan "Global constraints"; `CLAUDE.md` |
>
> Where this card and the plan or parent spec differ, the card is right (card text).
>
> ## 3. Stop condition, checked
>
> The card says to stop if a run's rows do not hold `status`, `branch` and `base_branch`. They do:
> `SubtaskRun` (`unlit/modules/runs/domain/models.py:108-116`) has `card_id`, `branch`, `base_branch`, `status`;
> `StoryRun` (`:119-127`) has `card_id`, `subtasks`; `Run` (`:208-223`) has `stories`. No field is added.
>
> ## 4. Behavior
>
> ### 4.1 `RecordedWork` (in `unlit/modules/runs/domain/census.py`)
>
> A frozen dataclass, next to `Census`:
>
> ```
> RecordedWork(branches: Mapping[str, str], kept: frozenset[str], stories: frozenset[str])
> ```
>
> - `branches`: every subtask whose row is `done`, by card id, mapped to that row's `branch`.
> - `kept`: a subset of the keys of `branches`: the ids whose row's `base_branch` no other `done` row **of the same
>   story** has.
> - `stories`: the card id of every story the run has a row for, whatever its status and whether or not it has a `done`
>   subtask.
> - Assigning any field raises `AttributeError` (frozen). Its docstring states these three contracts, nothing else.
>   `Mapping` is imported from `collections.abc`.
>
> ### 4.2 `recorded_work(run: Run) -> RecordedWork` (new `unlit/modules/runs/application/logic/recorded_work.py`)
>
> Pure; reads only `run.stories`; does not change `run`.
>
> 1. Every story row whose `card_id` is `INTEGRATE_STORY_ID` (`unlit/modules/runs/domain/integration.py:4`) is ignored:
>    neither the story id nor any of its subtasks appears in `branches`, `kept` or `stories`.
> 2. `stories` = the `card_id` of every other story row.
> 3. For every other story row, its subtask rows with `status == "done"` are its done rows. Each goes into `branches`
>    as `card_id -> branch`.
> 4. Within one story, a done row is in `kept` iff its `base_branch` is the `base_branch` of exactly one done row of that
>    story (itself). Two or more done rows of one story with the same base: none of them is kept; they still are in
>    `branches`. The same base in two different stories does not count: each is judged in its own story.
> 5. Rows whose status is anything but `done` (`pending`, `started`, `failed`, `escalated`, `stopped`, `canceled`) add
>    nothing to `branches` or `kept`, and do not count against another row's base.
> 6. A run with no story rows gives `RecordedWork({}, frozenset(), frozenset())`.
>
> Its docstring states rules 1-6 as the contract (what the three fields hold, integrate left out), not how they are
> computed.
>
> Error paths: none. A `Run` is validated by pydantic on load (`card_id`, `branch`, `base_branch` non-empty), so the
> function has no invalid input to refuse. A card id that appears twice among done rows (not produced by the engine) is
> not refused; the later row's branch wins in `branches`. This is not tested and not relied on.
>
> ## 5. Tests
>
> ### 5.1 Unit, `tests/modules/runs/application/logic/test_recorded_work.py` (new)
>
> Tier: unit, because `recorded_work` is a pure `application/logic` rule with no edge to fake (`xarch where`:
> pure function, no clock or IO). One `pytest.mark.parametrize` table, rows built with `a_run`, `a_story_run`,
> `a_subtask_run` from `tests/modules/runs/builders.py`. `a_subtask_run` fixes `base_branch="main"`; each row gets its
> own base with `a_subtask_run(...).model_copy(update={"base_branch": ...})` through a small local helper in the test
> file. `builders.py` is not edited. Each row states the whole expected `RecordedWork`:
>
> | id | rows | expected |
> |---|---|---|
> | `done_rows_only` | story `s1`: `t1` done on base `main`, `t2` started on base `m1/task-t1`, `t3` failed on base `m1/task-t2` | `branches={"t1": "m1/task-t1"}`, `kept={"t1"}`, `stories={"s1"}` |
> | `the_integrate_story_is_left_out` | story `s1`: `t1` done; story `INTEGRATE_STORY_ID`: subtask `s1` done | `branches={"t1": …}`, `kept={"t1"}`, `stories={"s1"}` |
> | `a_run_with_no_rows` | no stories | all three empty |
> | `two_done_rows_on_one_base_are_not_kept` | story `s1`: `t1` done on `main`, `t2` done on `main`, `t3` done on `m1/task-t2` | `branches` holds all three, `kept={"t3"}` |
> | `the_same_base_in_two_stories_is_kept` | story `s1`: `t1` done on `main`; story `s2`: `t2` done on `main` | `kept={"t1", "t2"}`, `stories={"s1", "s2"}` |
> | `a_story_with_no_done_row_is_in_stories` | story `s1`: `t1` done; story `s2`: `t2` pending; story `s3` with no subtasks | `branches`/`kept` only `t1`, `stories={"s1", "s2", "s3"}` |
>
> `two_done_rows_on_one_base_are_not_kept` also includes a started row on base `main` in the same story whose presence
> must not change the result (rule 5: only done rows count against a base).
>
> ### 5.2 Unit, `tests/modules/runs/domain/test_census.py` (existing, appended)
>
> Tier: unit, the value object's own test file. One new test function (no existing test or assertion edited):
> `RecordedWork` holds the three values it is given, and assigning `kept` raises `AttributeError`.
>
> ## 6. Out of scope
>
> - `built_tree`, `reopened_stories` and their tests: card 1.3 (rest of plan task A2).
> - Any reader of `RecordedWork`: the preflight, replan, D11/D12 checks (plan tasks A3-A6, C-story).
> - `SubtaskPlan.branch` and `flatten_milestone(..., branches)`: card 1.1, already built.
> - Any change to `domain/models.py`, `runstore/domain/`, `tests/modules/runs/builders.py`, event kinds, run statuses,
>   commands or exit codes.
>
> ## 7. Files and size
>
> | File | Change |
> |---|---|
> | `unlit/modules/runs/domain/census.py` | add `RecordedWork` (~15 lines) |
> | `unlit/modules/runs/application/logic/recorded_work.py` | new (~30 lines) |
> | `tests/modules/runs/domain/test_census.py` | one test appended (~10 lines) |
> | `tests/modules/runs/application/logic/test_recorded_work.py` | new table (~90 lines) |
>
> About 150 changed lines, well under 300.
>
> ## 8. Hand-off notes for the planner
>
> - Gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`; lines ≤ 120 chars.
> - Style models: `unlit/modules/runs/application/logic/story_tips.py` (one public `def`, contract docstring) and its
>   test `tests/modules/runs/application/logic/test_story_tips.py`.
> - Plan as one task (the dataclass and the function are reviewed together; neither is reachable alone without tripping
>   `dead-code.untested`).
> - Review focus candidates: a `done` row sharing a base with a non-`done` row of its story (must stay kept); a story that
>   is itself `done` but has subtasks in mixed states; the integrate story holding a subtask whose id equals a real
>   story id (must not leak into `branches`); `stories` independent of row status; no mutation of the given `run`.

---

## Global Constraints

- Gates, all green after the task: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- Lines at most 140 characters (`ruff.toml` `line-length = 140`); the spec asks for at most 120, keep to 120.
- At most about 300 changed lines and 10 files (`unlit plan check`, rule SIZE); this card is about 150 lines, 4 files.
- No `#` comments in `unlit/` or `tests/` (guard `no-comments`); tool directives only.
- Docstrings state the contract only: no history, no implementation, no comparison with `am`.
- No edit to `unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`, `tests/modules/runs/builders.py`,
  `tests/recordings/`, event kinds, run statuses, commands or exit codes (`R-SAME`).
- No existing test or assertion is edited; an existing test that fails stops the task.
- A new `application/logic/` file has its unit test in the same card (`dead-code.untested`).
- `application/logic/` may import its own module's `application/logic/` and `domain/`, `kernel/`, `kernel/logic/`; no
  third-party library; no clock, no I/O (`uv run xarch where unlit/modules/runs/application/logic/recorded_work.py`).
- Temporary files only through `tmp_path` or `tempfile` (this card writes none).
- Step limit of this repository: while executing, run single test files, never the whole suite or whole folders in a
  step; the verify step runs the gates.

## Review Focus

1. A `done` row that shares its base with rows of any other status (`pending`, `started`, `failed`, `escalated`,
   `stopped`, `canceled`) in its story stays kept: only `done` rows count against a base. Pinned by the table row
   `a_done_row_sharing_its_base_with_unfinished_rows_is_kept` in Task 1.
2. A story whose own row status is `done` or `failed` while its subtasks are mixed: only the subtask rows' statuses
   count, never the story's. Pinned by the table row `the_story_status_does_not_count` in Task 1.
3. The integrate story holding subtasks whose ids equal a real story id (`s1`) or are `CHECK_CARD_ID`: none of them leaks
   into `branches`, `kept` or `stories`. Pinned by the table row `the_integrate_story_is_left_out` in Task 1.
4. The given `run` is not changed by the call. Pinned by `test_recorded_work_does_not_change_the_run` in Task 1.
5. `kept` and `stories` are real `frozenset`s (a `set` compares equal to a `frozenset`, so the table alone would not
   catch a mutable set). Pinned by the type assertions in `test_recorded_work_reads_what_the_run_built` in Task 1.

---

## File structure

| File | Responsibility |
|---|---|
| `unlit/modules/runs/domain/census.py` | Modify: add `RecordedWork`, the frozen value, after `Census`; import `Mapping`. |
| `unlit/modules/runs/application/logic/recorded_work.py` | Create: the rule `recorded_work(run) -> RecordedWork`. |
| `tests/modules/runs/domain/test_census.py` | Modify: append one test of `RecordedWork`. |
| `tests/modules/runs/application/logic/test_recorded_work.py` | Create: the table of `recorded_work` and its non-mutation test. |

One task: the value and the function are reviewed together; neither is reachable alone without tripping
`dead-code.untested`.

---

### Task 1: `RecordedWork` and `recorded_work(run)`

**Files:**
- Modify: `unlit/modules/runs/domain/census.py` (imports at line 1; append after `Census`, end of file)
- Create: `unlit/modules/runs/application/logic/recorded_work.py`
- Modify: `tests/modules/runs/domain/test_census.py` (import line 4; append at end of file)
- Create: `tests/modules/runs/application/logic/test_recorded_work.py`

**Interfaces:**
- Consumes (existing, do not change):
  - `Run.stories: list[StoryRun]`, `StoryRun.card_id: str`, `StoryRun.status`, `StoryRun.subtasks: list[SubtaskRun]`,
    `SubtaskRun.card_id: str`, `SubtaskRun.branch: str`, `SubtaskRun.base_branch: str`, `SubtaskRun.status`
    (`unlit/modules/runs/domain/models.py:108-127`, `:208-223`).
  - `INTEGRATE_STORY_ID = "integrate"` and `CHECK_CARD_ID = "check"` (`unlit/modules/runs/domain/integration.py`).
  - Test builders (`tests/modules/runs/builders.py:112-132`): `a_subtask_run(card_id, status="started", phases=None)`
    gives `branch=f"m1/task-{card_id}"`, `base_branch="main"`; `a_story_run(card_id, subtasks)` gives status
    `"pending"`; `a_run(stories=None, config=None)`.
- Produces (card 1.3 relies on these exact names):
  - `unlit.modules.runs.domain.census.RecordedWork(branches: Mapping[str, str], kept: frozenset[str],
    stories: frozenset[str])`, frozen dataclass.
  - `unlit.modules.runs.application.logic.recorded_work.recorded_work(run: Run) -> RecordedWork`.

- [ ] **Step 1: Write the failing value test**

Change the import line 4 of `tests/modules/runs/domain/test_census.py` from

```python
from unlit.modules.runs.domain.census import Census, StoryMatch, StoryPlan, SubtaskPlan
```

to

```python
from unlit.modules.runs.domain.census import Census, RecordedWork, StoryMatch, StoryPlan, SubtaskPlan
```

and append at the end of the file (two blank lines before it):

```python
def test_recorded_work_holds_its_values_and_is_frozen():
    work = RecordedWork(branches={"t1": "m1/task-t1"}, kept=frozenset({"t1"}), stories=frozenset({"s1"}))

    assert work.branches == {"t1": "m1/task-t1"}
    assert work.kept == frozenset({"t1"})
    assert work.stories == frozenset({"s1"})
    with pytest.raises(AttributeError):
        work.kept = frozenset()
```

- [ ] **Step 2: Write the failing rule test**

Create `tests/modules/runs/application/logic/test_recorded_work.py`:

```python
import pytest

from tests.modules.runs.builders import a_run, a_story_run, a_subtask_run
from unlit.modules.runs.application.logic.recorded_work import recorded_work
from unlit.modules.runs.domain.census import RecordedWork
from unlit.modules.runs.domain.integration import CHECK_CARD_ID, INTEGRATE_STORY_ID
from unlit.modules.runs.domain.models import SubtaskRun


def a_row(card_id: str, status: str, base_branch: str = "main") -> SubtaskRun:
    return a_subtask_run(card_id, status).model_copy(update={"base_branch": base_branch})


@pytest.mark.parametrize("stories, expected", [
    pytest.param(
        [a_story_run("s1", [a_row("t1", "done"), a_row("t2", "started", "m1/task-t1"),
                            a_row("t3", "failed", "m1/task-t2")])],
        RecordedWork(branches={"t1": "m1/task-t1"}, kept=frozenset({"t1"}), stories=frozenset({"s1"})),
        id="done_rows_only",
    ),
    pytest.param(
        [a_story_run("s1", [a_row("t1", "done")]),
         a_story_run(INTEGRATE_STORY_ID, [a_row("s1", "done"), a_row(CHECK_CARD_ID, "done")])],
        RecordedWork(branches={"t1": "m1/task-t1"}, kept=frozenset({"t1"}), stories=frozenset({"s1"})),
        id="the_integrate_story_is_left_out",
    ),
    pytest.param(
        [],
        RecordedWork(branches={}, kept=frozenset(), stories=frozenset()),
        id="a_run_with_no_rows",
    ),
    pytest.param(
        [a_story_run("s1", [a_row("t1", "done"), a_row("t2", "done"), a_row("t3", "done", "m1/task-t2"),
                            a_row("t4", "started")])],
        RecordedWork(branches={"t1": "m1/task-t1", "t2": "m1/task-t2", "t3": "m1/task-t3"}, kept=frozenset({"t3"}),
                     stories=frozenset({"s1"})),
        id="two_done_rows_on_one_base_are_not_kept",
    ),
    pytest.param(
        [a_story_run("s1", [a_row("t1", "done")]), a_story_run("s2", [a_row("t2", "done")])],
        RecordedWork(branches={"t1": "m1/task-t1", "t2": "m1/task-t2"}, kept=frozenset({"t1", "t2"}),
                     stories=frozenset({"s1", "s2"})),
        id="the_same_base_in_two_stories_is_kept",
    ),
    pytest.param(
        [a_story_run("s1", [a_row("t1", "done")]), a_story_run("s2", [a_row("t2", "pending")]),
         a_story_run("s3", [])],
        RecordedWork(branches={"t1": "m1/task-t1"}, kept=frozenset({"t1"}), stories=frozenset({"s1", "s2", "s3"})),
        id="a_story_with_no_done_row_is_in_stories",
    ),
    pytest.param(
        [a_story_run("s1", [a_row("t1", "done"), a_row("t2", "pending"), a_row("t3", "started"),
                            a_row("t4", "failed"), a_row("t5", "escalated"), a_row("t6", "stopped"),
                            a_row("t7", "canceled")])],
        RecordedWork(branches={"t1": "m1/task-t1"}, kept=frozenset({"t1"}), stories=frozenset({"s1"})),
        id="a_done_row_sharing_its_base_with_unfinished_rows_is_kept",
    ),
    pytest.param(
        [a_story_run("s1", [a_row("t1", "done"), a_row("t2", "failed", "m1/task-t1")]).model_copy(
            update={"status": "done"}),
         a_story_run("s2", [a_row("t3", "done")]).model_copy(update={"status": "failed"})],
        RecordedWork(branches={"t1": "m1/task-t1", "t3": "m1/task-t3"}, kept=frozenset({"t1", "t3"}),
                     stories=frozenset({"s1", "s2"})),
        id="the_story_status_does_not_count",
    ),
])
def test_recorded_work_reads_what_the_run_built(stories, expected):
    result = recorded_work(a_run(stories))

    assert result == expected
    assert type(result.kept) is frozenset
    assert type(result.stories) is frozenset


def test_recorded_work_does_not_change_the_run():
    run = a_run([a_story_run("s1", [a_row("t1", "done"), a_row("t2", "done")]),
                 a_story_run(INTEGRATE_STORY_ID, [a_row("s1", "done")])])
    before = run.model_copy(deep=True)

    recorded_work(run)

    assert run == before
```

- [ ] **Step 3: Run both tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/domain/test_census.py tests/modules/runs/application/logic/test_recorded_work.py`
Expected: FAIL at collection with `ImportError: cannot import name 'RecordedWork' from 'unlit.modules.runs.domain.census'`
(and `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.recorded_work'`).

- [ ] **Step 4: Add `RecordedWork`**

In `unlit/modules/runs/domain/census.py`, change the first line from

```python
from dataclasses import dataclass
```

to

```python
from collections.abc import Mapping
from dataclasses import dataclass
```

and append at the end of the file (two blank lines after `Census`):

```python
@dataclass(frozen=True)
class RecordedWork:
    """What a run built, read from its rows.

    `branches` maps every subtask whose row is `done` to the branch that row records. `kept` holds the ids among the
    keys of `branches` whose row's base branch no other `done` row of the same story records. `stories` holds the id of
    every story the run has a row for, whatever its status.
    """

    branches: Mapping[str, str]
    kept: frozenset[str]
    stories: frozenset[str]
```

- [ ] **Step 5: Add `recorded_work`**

Create `unlit/modules/runs/application/logic/recorded_work.py`:

```python
from collections import Counter

from unlit.modules.runs.domain.census import RecordedWork
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID
from unlit.modules.runs.domain.models import Run


def recorded_work(run: Run) -> RecordedWork:
    """What `run` built, read from its rows; `run` is not changed.

    The story `integrate` and its subtasks appear in none of the three fields. `stories` holds the id of every other
    story row, whatever its status. `branches` maps every subtask of those stories whose row is `done` to that row's
    branch. `kept` holds the ids of `branches` whose row's base branch no other `done` row of the same story records; a
    base shared with a row of another story, or with a row of any status but `done`, does not count. A run with no story
    rows gives three empty fields."""
    stories = [story for story in run.stories if story.card_id != INTEGRATE_STORY_ID]
    branches: dict[str, str] = {}
    kept: set[str] = set()
    for story in stories:
        done = [subtask for subtask in story.subtasks if subtask.status == "done"]
        bases = Counter(subtask.base_branch for subtask in done)
        branches.update({subtask.card_id: subtask.branch for subtask in done})
        kept.update(subtask.card_id for subtask in done if bases[subtask.base_branch] == 1)
    return RecordedWork(branches=branches, kept=frozenset(kept), stories=frozenset(story.card_id for story in stories))
```

- [ ] **Step 6: Run both tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/domain/test_census.py tests/modules/runs/application/logic/test_recorded_work.py`
Expected: PASS, 16 tests (7 in `test_census.py`: 6 existing, counting the table rows of `test_census_values_are_frozen`
as 3, plus the new one; 9 in `test_recorded_work.py`: 8 table rows and the non-mutation test).

- [ ] **Step 7: Lint and architecture check**

Run: `uv run ruff check unlit/modules/runs/domain/census.py unlit/modules/runs/application/logic/recorded_work.py tests/modules/runs/domain/test_census.py tests/modules/runs/application/logic/test_recorded_work.py`
Expected: `All checks passed!`

Run: `timeout 300 uv run xarch check --strict`
Expected: no violation (in particular no `dead-code.untested`, `no-comments` or import-rule finding for the new file).

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runs/domain/census.py unlit/modules/runs/application/logic/recorded_work.py \
  tests/modules/runs/domain/test_census.py tests/modules/runs/application/logic/test_recorded_work.py
git commit -m "feat(runs): recorded_work reads what a run already built"
```

The commit message ends with the `Plan-Hash` trailer of this plan (hand commits on a card branch need it) and the
attribution line the session gives.

---

## Self-review against the spec

- §4.1 `RecordedWork`, frozen, three fields, `Mapping` from `collections.abc`, contract docstring: Task 1 Step 4,
  pinned by Step 1.
- §4.2 rule 1 (integrate left out): table row `the_integrate_story_is_left_out` (with a subtask named `s1` and one
  named `check`).
- §4.2 rule 2 (`stories` = every other story row): rows `a_story_with_no_done_row_is_in_stories`,
  `the_story_status_does_not_count`.
- §4.2 rule 3 (done rows into `branches`): every row.
- §4.2 rule 4 (kept iff base unique among done rows of its story; across stories does not count): rows
  `two_done_rows_on_one_base_are_not_kept`, `the_same_base_in_two_stories_is_kept`.
- §4.2 rule 5 (other statuses add nothing, do not count against a base): rows `done_rows_only`,
  `two_done_rows_on_one_base_are_not_kept` (started `t4` on `main`), `a_done_row_sharing_its_base_with_unfinished_rows_is_kept`
  (all six other statuses).
- §4.2 rule 6 (no rows gives three empties): row `a_run_with_no_rows`.
- Pure, does not change `run`: `test_recorded_work_does_not_change_the_run`.
- §5.1 table ids: all six spec ids present, unchanged; two Review Focus rows added. Local helper `a_row` uses
  `model_copy(update={"base_branch": ...})`; `builders.py` untouched.
- §5.2 one new test appended to `test_census.py`; no existing test edited (only the import line gains a name).
- §6 out of scope: no `built_tree`, no reader, no change to `models.py`, `runstore/domain/`, `builders.py`.
- §7 size: about 15 + 22 + 10 + 95 lines, 4 files.
- Duplicate card ids among done rows: not tested and not relied on, as the spec says.
- Placeholders: none. Names: `RecordedWork`, `recorded_work`, `a_row` used the same way in every step.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 4fc675e2 -->
