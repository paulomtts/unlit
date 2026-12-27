# 1.2 runs: what a recorded run already built — design spec

Card `6527bc42` (plan task A2, first half), `Plan-Key: live-board-2/recorded-work`. Requirements `R-KEPT`, `R-ONCE`
of the parent spec `docs/superpowers/specs/2026-12-27-live-board-2-design.md` (branch `docs/live-board-2-spec`).

## 1. Goal

One pure function reads from a run's rows what that run built:

- the recorded branch of every subtask the run finished,
- which of those finished subtasks stay links of their story's stack when their card is canceled since,
- the stories the run has a row for.

Nothing reads these values yet; the tree a run plans from (card 1.3) is their first reader.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| A subtask whose row is `done` and whose card is now `canceled`/`archived` is kept as a link (`R-KEPT`) | parent spec D5 rule 1, lines 268-269; requirement table line 96 |
| Exception: not kept when another `done` row **of its story** records the same base, because an older run already built the next card around it | parent spec D5 rule 1, lines 269-271 |
| A subtask whose row is `done` is not built again because the board missed its mark (`R-ONCE`); this needs the set of `done` rows | parent spec D5 rule 1, lines 271-273; line 95 |
| The branch of a `done` row is the row's branch (`R-BRANCH`, read by 1.3/A4) | parent spec D5 rule 2, line 274 |
| `RecordedWork(branches, kept, stories)` lives in `domain/census.py` | parent spec §6.1, lines 444-447 |
| `recorded_work(run) -> RecordedWork` in `L/recorded_work.py`; the rows of the story `integrate` are left out, its subtasks are named by story ids | parent spec §6.1, lines 452-453 |
| No stored field of a run changes (`R-SAME`); `domain/models.py` is not edited | parent spec line 107; plan "Global constraints" |
| A new `logic/` file has its unit test in the same card (`dead-code.untested`) | plan "Global constraints" |
| No `#` comments; docstrings state the contract only | plan "Global constraints"; `CLAUDE.md` |

Where this card and the plan or parent spec differ, the card is right (card text).

## 3. Stop condition, checked

The card says to stop if a run's rows do not hold `status`, `branch` and `base_branch`. They do:
`SubtaskRun` (`unlit/modules/runs/domain/models.py:108-116`) has `card_id`, `branch`, `base_branch`, `status`;
`StoryRun` (`:119-127`) has `card_id`, `subtasks`; `Run` (`:208-223`) has `stories`. No field is added.

## 4. Behavior

### 4.1 `RecordedWork` (in `unlit/modules/runs/domain/census.py`)

A frozen dataclass, next to `Census`:

```
RecordedWork(branches: Mapping[str, str], kept: frozenset[str], stories: frozenset[str])
```

- `branches`: every subtask whose row is `done`, by card id, mapped to that row's `branch`.
- `kept`: a subset of the keys of `branches`: the ids whose row's `base_branch` no other `done` row **of the same
  story** has.
- `stories`: the card id of every story the run has a row for, whatever its status and whether or not it has a `done`
  subtask.
- Assigning any field raises `AttributeError` (frozen). Its docstring states these three contracts, nothing else.
  `Mapping` is imported from `collections.abc`.

### 4.2 `recorded_work(run: Run) -> RecordedWork` (new `unlit/modules/runs/application/logic/recorded_work.py`)

Pure; reads only `run.stories`; does not change `run`.

1. Every story row whose `card_id` is `INTEGRATE_STORY_ID` (`unlit/modules/runs/domain/integration.py:4`) is ignored:
   neither the story id nor any of its subtasks appears in `branches`, `kept` or `stories`.
2. `stories` = the `card_id` of every other story row.
3. For every other story row, its subtask rows with `status == "done"` are its done rows. Each goes into `branches`
   as `card_id -> branch`.
4. Within one story, a done row is in `kept` iff its `base_branch` is the `base_branch` of exactly one done row of that
   story (itself). Two or more done rows of one story with the same base: none of them is kept; they still are in
   `branches`. The same base in two different stories does not count: each is judged in its own story.
5. Rows whose status is anything but `done` (`pending`, `started`, `failed`, `escalated`, `stopped`, `canceled`) add
   nothing to `branches` or `kept`, and do not count against another row's base.
6. A run with no story rows gives `RecordedWork({}, frozenset(), frozenset())`.

Its docstring states rules 1-6 as the contract (what the three fields hold, integrate left out), not how they are
computed.

Error paths: none. A `Run` is validated by pydantic on load (`card_id`, `branch`, `base_branch` non-empty), so the
function has no invalid input to refuse. A card id that appears twice among done rows (not produced by the engine) is
not refused; the later row's branch wins in `branches`. This is not tested and not relied on.

## 5. Tests

### 5.1 Unit, `tests/modules/runs/application/logic/test_recorded_work.py` (new)

Tier: unit, because `recorded_work` is a pure `application/logic` rule with no edge to fake (`xarch where`:
pure function, no clock or IO). One `pytest.mark.parametrize` table, rows built with `a_run`, `a_story_run`,
`a_subtask_run` from `tests/modules/runs/builders.py`. `a_subtask_run` fixes `base_branch="main"`; each row gets its
own base with `a_subtask_run(...).model_copy(update={"base_branch": ...})` through a small local helper in the test
file. `builders.py` is not edited. Each row states the whole expected `RecordedWork`:

| id | rows | expected |
|---|---|---|
| `done_rows_only` | story `s1`: `t1` done on base `main`, `t2` started on base `m1/task-t1`, `t3` failed on base `m1/task-t2` | `branches={"t1": "m1/task-t1"}`, `kept={"t1"}`, `stories={"s1"}` |
| `the_integrate_story_is_left_out` | story `s1`: `t1` done; story `INTEGRATE_STORY_ID`: subtask `s1` done | `branches={"t1": …}`, `kept={"t1"}`, `stories={"s1"}` |
| `a_run_with_no_rows` | no stories | all three empty |
| `two_done_rows_on_one_base_are_not_kept` | story `s1`: `t1` done on `main`, `t2` done on `main`, `t3` done on `m1/task-t2` | `branches` holds all three, `kept={"t3"}` |
| `the_same_base_in_two_stories_is_kept` | story `s1`: `t1` done on `main`; story `s2`: `t2` done on `main` | `kept={"t1", "t2"}`, `stories={"s1", "s2"}` |
| `a_story_with_no_done_row_is_in_stories` | story `s1`: `t1` done; story `s2`: `t2` pending; story `s3` with no subtasks | `branches`/`kept` only `t1`, `stories={"s1", "s2", "s3"}` |

`two_done_rows_on_one_base_are_not_kept` also includes a started row on base `main` in the same story whose presence
must not change the result (rule 5: only done rows count against a base).

### 5.2 Unit, `tests/modules/runs/domain/test_census.py` (existing, appended)

Tier: unit, the value object's own test file. One new test function (no existing test or assertion edited):
`RecordedWork` holds the three values it is given, and assigning `kept` raises `AttributeError`.

## 6. Out of scope

- `built_tree`, `reopened_stories` and their tests: card 1.3 (rest of plan task A2).
- Any reader of `RecordedWork`: the preflight, replan, D11/D12 checks (plan tasks A3-A6, C-story).
- `SubtaskPlan.branch` and `flatten_milestone(..., branches)`: card 1.1, already built.
- Any change to `domain/models.py`, `runstore/domain/`, `tests/modules/runs/builders.py`, event kinds, run statuses,
  commands or exit codes.

## 7. Files and size

| File | Change |
|---|---|
| `unlit/modules/runs/domain/census.py` | add `RecordedWork` (~15 lines) |
| `unlit/modules/runs/application/logic/recorded_work.py` | new (~30 lines) |
| `tests/modules/runs/domain/test_census.py` | one test appended (~10 lines) |
| `tests/modules/runs/application/logic/test_recorded_work.py` | new table (~90 lines) |

About 150 changed lines, well under 300.

## 8. Hand-off notes for the planner

- Gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`; lines ≤ 120 chars.
- Style models: `unlit/modules/runs/application/logic/story_tips.py` (one public `def`, contract docstring) and its
  test `tests/modules/runs/application/logic/test_story_tips.py`.
- Plan as one task (the dataclass and the function are reviewed together; neither is reachable alone without tripping
  `dead-code.untested`).
- Review focus candidates: a `done` row sharing a base with a non-`done` row of its story (must stay kept); a story that
  is itself `done` but has subtasks in mixed states; the integrate story holding a subtask whose id equals a real
  story id (must not leak into `branches`); `stories` independent of row status; no mutation of the given `run`.
