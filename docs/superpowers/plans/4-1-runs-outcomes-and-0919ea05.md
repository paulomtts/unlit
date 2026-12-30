# 4.1 runs: outcomes and levels carried over the rounds: design

Card `0919ea05` (milestone live-board-3, story S4, plan card 4.1, `Plan-Key: live-board-3/carried-outcomes`).
Parent design: `docs/superpowers/specs/2026-12-28-live-board-3-design.md`, called **LB3** below, and the plan
`docs/superpowers/plans/2026-12-28-live-board-3.md`, called **PLAN**. Neither is in this checkout's tree: read them
with `git show docs/live-board-3-spec:<path>`. Where this spec and LB3 or PLAN differ, the card is right, and this
spec follows the card.

## 1. Goal

A run that supervised its lanes more than once (it planned again between rounds) reports every completed card once
and lists every story any of its plans held. This card adds the two pure rules that fold the rounds together. Nothing
calls them yet.

- `carried_outcomes(earlier, latest, stories) -> list[LaneOutcome]` in
  `unlit/modules/runs/application/logic/carried_outcomes.py` (new).
- `carried_levels(earlier, latest) -> list[list[PlannedStory]]` in
  `unlit/modules/runs/application/logic/carried_levels.py` (new).

## 2. Inherited constraints

- LB3 requirement table, row `R-REPORT` (line 226): "A run that planned again reports every completed card once; its
  total counts them; a refused end reports them; ...". This card covers "reports every completed card once" and
  "lists every story"; the total is card 4.16.
- LB3 6.1, lines 494-497: `carried_outcomes` is a pure rule in `L` with its unit test: each outcome of the last round
  with what its story completed and warned before put first, no card twice; a story only earlier rounds hold is kept
  when `done`, turned `done` when it had yielded and has nothing left or left the plan with completed cards, dropped
  when it was `pending` or left the plan with nothing completed.
- LB3 6.1, lines 498-502: `carried_levels` gives the report's `levels` after several rounds: every story any plan held
  as pending, once, at the level and with the geometry its newest plan gave it; a story the last plan no longer holds
  keeps its last entry; levels rising; within a level the newest plan's stories first, in its order.
- LB3 6.2, lines 598 and 604-605: the engine folds each round with `carried_outcomes` and keeps the levels in force
  with `carried_levels` (engine work is cards 4.9 and 4.12, not this one).
- LB3 6.2, lines 607-609 and D13 (lines 423-430): the report's `levels` are the carried ones, so a story finished in an
  earlier round is still listed; a carried `done` outcome is what lets D13 write a story row `done`.
- PLAN "Card 4.1" and the card description: the signatures, the rules and the test names below, verbatim.
- `CLAUDE.md` / card rules: no `#` comments in `unlit/` or `tests/`; docstrings state the contract only; no `@` before a
  name in a comment, commit message or test text; at most about 300 changed lines; nothing stored changes shape; no
  edit of `unlit/modules/runs/domain/models.py`, `unlit/modules/runs/domain/lane.py` is read only here.
- `xarch where` for both new files: `application/logic/` in module `runs`, pure functions over the module's domain
  objects, one file per rule, may import only `runs`' `application/logic/` and `domain/`, `kernel/`, `kernel/logic/`;
  no clock and no I/O. Tested by the **unit** tier in `tests/modules/runs/application/logic/test_<name>.py`, which may
  not import fakes and touches nothing.

## 3. Domain facts the rules read (no change to any of them)

- `LaneOutcome` (`unlit/modules/runs/domain/lane.py:13`), frozen: `kind` (`done` | `escalated` | `stopped` |
  `pending`), `story: str | None`, `level: int | None`, `subtask`, `failed_phase`, `detail`, `before_phase`,
  `completed: tuple[str, ...]`, `warnings: tuple[str, ...]`, `primary: bool`, `base: RootPlan | None`. Every field the
  card needs exists; the stop condition "an outcome needs a field `LaneOutcome` does not have" is not met.
- `PlannedStory` (`unlit/modules/runs/domain/supervisor_plan.py:11`), frozen: `story: StoryPlan`, `level: int`,
  `bases`, `tip`. A story's id is `planned.story.id`. In every plan the engine makes, `plan_levels` gives each entry
  `level` equal to the index of its wave and no empty wave (`unlit/modules/runs/application/logic/plan_levels.py`).
- `StoryPlan` (`unlit/modules/runs/domain/census.py:30`). "Its story has nothing left to do" means: `stories` holds a
  story with that id, and `remaining_subtasks(story)` of
  `unlit/modules/runs/application/logic/story_doneness.py:18` is empty (closed story, or every subtask finished or out
  of play).

## 4. Behavior

### 4.1 `carried_outcomes`

```python
def carried_outcomes(
    earlier: Sequence[LaneOutcome], latest: Sequence[LaneOutcome], stories: Sequence[StoryPlan]
) -> list[LaneOutcome]
```

`earlier` is what this function answered for the round before (empty for the first round), `latest` what the last
round's `supervise` answered, `stories` the stories of the plan in force. "Its story" of an outcome is matched by the
outcome's `story` id; an outcome whose `story` is `None` matches nothing. `latest` "holds" a story when one of its
outcomes has that story id. When `earlier` holds a story more than once, the first such outcome is the one used.

The answer is, in this order:

1. **Each outcome of `latest`, in `latest`'s order.**
   - With no outcome of `earlier` for its story (including every outcome whose `story` is `None`): the outcome itself,
     unchanged.
   - With one: a copy of the `latest` outcome in which
     - `completed` is the earlier outcome's `completed` followed by the latest one's, each card id once, at its first
       place;
     - `warnings` is the earlier outcome's `warnings` followed by the latest one's (no de-duplication: a warning raised
       in two rounds was raised twice);
     - `base` is the latest outcome's `base`, else (it is `None`) the earlier outcome's `base`;
     - every other field (`kind`, `level`, `subtask`, `failed_phase`, `detail`, `before_phase`, `primary`) is the
       latest outcome's.
2. **Then each outcome of `earlier` whose story `latest` does not hold, in `earlier`'s order**, judged by the first
   rule that applies:
   1. `story` is `None`: kept, unchanged.
   2. `kind` is `pending`: dropped.
   3. `kind` is `done`: kept, unchanged.
   4. Its story is not in `stories` and its `completed` is empty: dropped.
   5. `kind` is `stopped`, and either its story is in `stories` with nothing left to do, or its story is not in
      `stories` (it left the plan; by rule 4 it completed cards): a copy with `kind` `done`, `subtask` `None`,
      `before_phase` `None`, and every other field (`completed`, `warnings`, `base`, `level`, ...) as it was.
   6. Anything else is kept unchanged. That covers a `stopped` outcome whose story is still in `stories` with work
      left, and an `escalated` outcome. Neither occurs in a run: an escalation ends the loop (LB3 6.2 line 599), and a
      story with work left is planned again, so `latest` holds it. Keeping them loses no completed card. These two
      cases get no test (see section 6).

The inputs are not changed: `LaneOutcome` is frozen, copies are made with `dataclasses.replace`, and the sequences are
only read. With `earlier` empty the answer equals `list(latest)`, element for element the same objects.

### 4.2 `carried_levels`

```python
def carried_levels(
    earlier: Sequence[Sequence[PlannedStory]], latest: Sequence[Sequence[PlannedStory]]
) -> list[list[PlannedStory]]
```

- A story is identified by `planned.story.id`. Every story that `earlier` or `latest` holds is in the answer exactly
  once: with `latest`'s entry when `latest` holds it, else with `earlier`'s entry (the first, should `earlier` hold
  it twice). The entry is the `PlannedStory` object itself, not a copy.
- Each entry sits in the level its own `level` field names. The answer lists the levels that hold at least one entry,
  in rising order of `level`; no level is empty. (The answer is a list of lists; the level numbers themselves are read
  from the entries.)
- Within one level: first the entries of `latest`, in `latest`'s order (waves in order, then the order inside each
  wave), then the entries only `earlier` holds, in `earlier`'s order.
- With `earlier` empty, and `latest` as `plan_levels` makes it (each entry's `level` is its wave's index, no empty
  wave), the answer equals `latest` as a list of lists. The rule above is applied as written; no special case for an
  empty `earlier` is needed.
- The inputs are not changed.

### 4.3 Error paths

Both functions are total over their inputs: they raise nothing of their own. No input is validated (a malformed
outcome, for instance a `stopped` outcome with `story` `None`, is folded by the rules above as written).

## 5. Out of scope

- The engine that calls the rules each round and keeps the levels in force: cards 4.9 and 4.12.
- The run's total (`run_total`): card 4.16.
- D13 (writing `started` rows at the end): a later card of story 4.
- Any change to `LaneOutcome`, `PlannedStory`, `collect_outcomes`, `done_payload` or any service; no new builder in
  `tests/modules/runs/builders.py` and nothing in `tests/fakes/`.

## 6. Tests

Both files are in the **unit** tier (`xarch where`: a pure rule from `logic/`, proved by calling it, no port, no fake,
no I/O). They are plain `test_<name>` functions named from the card's table, built with `a_lane_outcome`,
`a_story_plan` / `a_subtask_plan` (or `a_plan_story` / `a_plan_subtask`) of `tests/modules/runs/builders.py`, and
`PlannedStory(...)` built directly as in `tests/modules/runs/application/logic/test_done_payload.py:7` (a small local
helper `planned(story_id, level, tip=...)` in the test file). `RootPlan` of `unlit/modules/runs/domain/stack.py` is
built directly for the base test. Each test asserts on the whole answer with `==` (the dataclasses compare by value).

### 6.1 `tests/modules/runs/application/logic/test_carried_outcomes.py`

| Test | Given | Expected answer |
|---|---|---|
| `test_no_earlier_round` | `earlier` empty; `latest` = a `done` outcome of `a` with completed `a1`, a `pending` outcome of `b`, an outcome with `story` `None` | `latest` as a list, same order and values |
| `test_a_story_that_yielded_then_finished` | `earlier`: `a` `stopped`, completed `a1`, warnings `w1`; `latest`: `a` `done`, completed `a1`, `a2`, warnings `w2` | one `done` outcome of `a`: completed `(a1, a2)` (a1 once), warnings `(w1, w2)` |
| `test_a_story_finished_in_the_first_round` | `earlier`: `a` `done` completed `a1`, `b` `stopped`; `latest`: `b` `done` completed `b1`; `stories` hold `a` (closed) and `b` | `[b done (b1), a done (a1)]`: the latest first, then the earlier `done` unchanged |
| `test_a_story_that_yielded_and_has_nothing_left` | `earlier`: `a` `stopped`, subtask `a2`, `before_phase` `"code"`, completed `a1`; `latest` does not hold `a`; `stories`: `a` with every subtask `done` | `a` `done`, completed `(a1,)`, `subtask` `None`, `before_phase` `None` |
| `test_an_earlier_pending_story_is_dropped` | `earlier`: `a` `pending`; `latest`: `b` `done` | only `b` |
| `test_a_story_that_left_the_plan_and_completed_nothing_is_dropped` | `earlier`: `a` `stopped`, completed `()`; `latest` holds not `a`; `stories` hold not `a` | `a` absent |
| `test_a_story_that_left_the_plan_keeps_what_it_completed` | `earlier`: `a` `stopped`, subtask `a2`, completed `a1`; `stories` hold not `a` | `a` `done`, completed `(a1,)`, `subtask` `None`, `before_phase` `None` |
| `test_a_base_built_in_the_first_round_is_kept` | `earlier`: `a` `stopped` with `base` = a `RootPlan("merged", ...)`; `latest`: `a` `done`, `base` `None`; plus a second story `b` with a base in both rounds | `a`'s base is the earlier one; `b`'s base is the latest one |
| `test_an_escalation_in_the_last_round_keeps_what_was_completed_before` | `earlier`: `a` `stopped`, completed `a1`; `latest`: `a` `escalated`, subtask `a2`, `failed_phase` `"verify"`, `detail` `"red"`, `primary` `True` | `a` `escalated` with completed `(a1,)` and every escalation field of the latest |
| `test_inputs_are_not_changed` | `earlier`, `latest`, `stories` as lists, a snapshot taken by `list(...)`/`copy.deepcopy` before the call | after the call each input equals its snapshot |

### 6.2 `tests/modules/runs/application/logic/test_carried_levels.py`

| Test | Given | Expected answer |
|---|---|---|
| `test_no_earlier_round` | `earlier` empty; `latest` `[[a@0, b@0], [c@1]]` | `[[a, b], [c]]` |
| `test_a_story_finished_in_the_first_round_is_still_listed` | `earlier` `[[a@0, b@0]]`; `latest` `[[b@0]]` (a finished) | `[[b, a]]`: `latest`'s first, then `a`'s earlier entry |
| `test_a_story_that_moved_to_another_level_is_listed_once_at_the_new_one` | `earlier` `[[a@0], [b@1]]`; `latest` `[[b@0]]` (new entry, other tip) | `[[b_new, a]]`; the earlier `b` entry nowhere; no empty level 1 |
| `test_a_story_added_later` | `earlier` `[[a@0]]`; `latest` `[[a@0], [c@1]]` with `c` new | `[[a_latest], [c]]` |
| `test_a_story_that_left_the_plan_keeps_its_last_entry` | `earlier` `[[a@0], [b@1]]`; `latest` `[[a@0]]` (b left) | `[[a_latest], [b_earlier]]`, `b` at level 1 |
| `test_inputs_are_not_changed` | both inputs as lists of lists, snapshots before the call | each input equals its snapshot after |

Where two entries of the same story differ, they differ in `tip` (for example `m3/a` and `m3/a-new`) so the test sees
which entry won.

Not tested, by decision (section 4.1, rule 6): an earlier-only `escalated` outcome and an earlier-only `stopped`
outcome whose story is still in `stories` with work left. Both are unreachable in a run; their behavior (kept
unchanged) is stated in the docstring.

### 6.3 Commands for the steps

- `uv run pytest -q tests/modules/runs/application/logic/test_carried_outcomes.py tests/modules/runs/application/logic/test_carried_levels.py`
- `uv run ruff check`
- `uv run xarch check --strict`

The verify step runs the gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`. Inside a
step never run the whole suite or a whole folder.

## 7. Hand-off to the planner

- Two tasks, each with its own test cycle: Task 1 `carried_outcomes` and its test file; Task 2 `carried_levels` and
  its test file. They share nothing; either can come first.
- Run `uv run xarch where <path>` before creating each file.
- Each docstring states the contract of section 4 in full, rules included, and nothing else.
- Guards that bite: every public name reached by a test (`dead-code.untested`); no four equal statements in two
  places (`no-duplicates`); no `_name` imported from another module; no `#` comments.
- Expected size: about 70 lines of code and 180 of tests, under 300 changed lines (`git diff -M --numstat`). Should it
  pass 300, stop and say so; the split is one card per function.

---

# 4.1 runs: outcomes and levels carried over the rounds Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add two pure rules in `runs`' `application/logic/`, `carried_outcomes` and `carried_levels`, that fold the
outcomes and the levels of several supervision rounds into one, so a run that planned again reports every completed
card once and lists every story any of its plans held. Nothing calls them yet.

**Architecture:** One file per rule in `unlit/modules/runs/application/logic/`, each a pure function over the
module's frozen domain objects (`LaneOutcome`, `PlannedStory`, `StoryPlan`), copies made with `dataclasses.replace`.
Each rule gets a unit-tier test file in `tests/modules/runs/application/logic/` that calls it with values from
`tests/modules/runs/builders.py` and asserts on the whole answer with `==`.

**Tech Stack:** Python 3.13, `dataclasses`, `collections.abc`, pytest, ruff (line length 140), `xarch`.

**Spec:** `docs/superpowers/specs/4-1-runs-outcomes-and-0919ea05.md` (prepended in full above this plan).

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` excepted); the `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- No `@` before a name in a comment, commit message or test text.
- At most about 300 changed lines in total (`git diff -M --numstat`); expected about 95 of code and 200 of tests. Should it pass 300, stop and say so: the split is one card per function.
- Nothing stored changes shape. No edit of `unlit/modules/runs/domain/models.py`; `unlit/modules/runs/domain/lane.py` is read only.
- No change to `LaneOutcome`, `PlannedStory`, `collect_outcomes`, `done_payload` or any service; no new builder in `tests/modules/runs/builders.py`, nothing in `tests/fakes/`.
- `application/logic/` may import only `runs`' own `application/logic/` and `domain/`, `kernel/`, `kernel/logic/`; no outside library; no clock and no I/O.
- Unit-tier tests import no fakes and touch nothing (no disk, no `tmp_path` needed).
- Guards: every public name is reached by a test (`dead-code.untested`); no four equal consecutive statements in two places (`no-duplicates`); no `_name` imported from another module.
- Inside a step never run the whole suite or a whole folder; run only the two test files named below, `uv run ruff check` and `uv run xarch check --strict`. The verify step runs the full gates (`uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`).
- Never loosen the profile, a guard, a gate or an existing test.

## Review Focus

1. `earlier` holds the same story twice (two outcomes for one story id): a reasonable reader expects the first of them to be the one merged into the latest outcome, as the spec states. Test `test_an_earlier_story_held_twice_gives_its_first_outcome` in Task 1.
2. Outcomes tied to no story (`story` is `None`) in both rounds, for example an error no lane raised: they must never be merged with each other; each is kept as it is, the latest first. Test `test_outcomes_tied_to_no_story_are_never_merged` in Task 1.
3. An earlier `stopped` story whose only remaining subtasks are `canceled` or `archived`: it has nothing left to do (`remaining_subtasks` treats them as out of play), so it is turned `done`. Test `test_a_story_whose_remaining_subtasks_are_out_of_play_has_nothing_left` in Task 1.
4. The newest plan moves a story down so that a level of the earlier plan between two kept levels empties: the answer must close the gap (no empty list) and still list levels in rising order. Test `test_an_emptied_level_between_two_others_is_not_listed` in Task 2.
5. `latest` levels hold the same story twice (malformed input): the first entry wins and the story is listed once. Test `test_a_story_the_latest_plan_holds_twice_is_listed_once` in Task 2.

---

## File Structure

| File | Responsibility |
|---|---|
| `unlit/modules/runs/application/logic/carried_outcomes.py` (create) | `carried_outcomes`: fold the last round's outcomes onto the previous fold. |
| `tests/modules/runs/application/logic/test_carried_outcomes.py` (create) | Unit tests of `carried_outcomes`. |
| `unlit/modules/runs/application/logic/carried_levels.py` (create) | `carried_levels`: every story any plan held, once, at its newest level. |
| `tests/modules/runs/application/logic/test_carried_levels.py` (create) | Unit tests of `carried_levels`. |

The two tasks share nothing; either can come first.

Facts the engineer needs (read only, no change):

- `LaneOutcome` (`unlit/modules/runs/domain/lane.py:13`), frozen dataclass: `kind` (`"done"` | `"escalated"` |
  `"stopped"` | `"pending"`), `story: str | None`, `level: int | None`, `subtask: str | None = None`,
  `failed_phase: str | None = None`, `detail: str | None = None`, `before_phase: str | None = None`,
  `completed: tuple[str, ...] = ()`, `warnings: tuple[str, ...] = ()`, `primary: bool = False`,
  `base: RootPlan | None = None`.
- `RootPlan(kind, branch, blockers)` (`unlit/modules/runs/domain/stack.py:5`), frozen; `kind` is `"base"`, `"tip"` or `"merged"`.
- `PlannedStory(story: StoryPlan, level: int, bases: dict[str, str], tip: str)` (`unlit/modules/runs/domain/supervisor_plan.py:11`), frozen.
- `StoryPlan(id, title, status, blocked_by, subtasks)` (`unlit/modules/runs/domain/census.py:30`), `SubtaskPlan(id, title, status, branch=None)`.
- `remaining_subtasks(story: StoryPlan) -> list[SubtaskPlan]` (`unlit/modules/runs/application/logic/story_doneness.py:18`): empty when the story is closed (`done`/`merged`) or every subtask is finished or `canceled`/`archived`.
- Builders (`tests/modules/runs/builders.py`): `a_lane_outcome(kind, story, level=0, **fields) -> LaneOutcome`;
  `a_story_plan(id, blocked_by=None, status="todo", subtasks=None) -> StoryPlan` (default one subtask `f"{id}1"` with
  status `todo`); `a_subtask_plan(id, status="todo", title=None, branch=None) -> SubtaskPlan`.

---

### Task 1: `carried_outcomes`

**Files:**
- Create: `unlit/modules/runs/application/logic/carried_outcomes.py`
- Test: `tests/modules/runs/application/logic/test_carried_outcomes.py`

**Interfaces:**
- Consumes: `LaneOutcome` (`unlit.modules.runs.domain.lane`), `StoryPlan` (`unlit.modules.runs.domain.census`),
  `remaining_subtasks` (`unlit.modules.runs.application.logic.story_doneness`).
- Produces: `carried_outcomes(earlier: Sequence[LaneOutcome], latest: Sequence[LaneOutcome], stories: Sequence[StoryPlan]) -> list[LaneOutcome]`
  (used later by engine cards 4.9 and 4.12; nothing calls it in this card).

- [ ] **Step 1: Confirm the placement**

Run: `uv run xarch where unlit/modules/runs/application/logic/carried_outcomes.py`
Expected: `part: application/logic/ in module 'runs'`, `tested by: unit tier: tests/modules/runs/application/logic/test_carried_outcomes.py`.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/runs/application/logic/test_carried_outcomes.py` with exactly this content:

```python
import copy
from dataclasses import replace

from tests.modules.runs.builders import a_lane_outcome, a_story_plan, a_subtask_plan
from unlit.modules.runs.application.logic.carried_outcomes import carried_outcomes
from unlit.modules.runs.domain.stack import RootPlan


def test_no_earlier_round():
    latest = [a_lane_outcome("done", "a", completed=("a1",)), a_lane_outcome("pending", "b"), a_lane_outcome("escalated", None, None)]

    answer = carried_outcomes([], latest, [a_story_plan("a"), a_story_plan("b")])

    assert (answer, [mine is given for mine, given in zip(answer, latest, strict=True)]) == (latest, [True, True, True])


def test_a_story_that_yielded_then_finished():
    earlier = [a_lane_outcome("stopped", "a", subtask="a2", before_phase="code", completed=("a1",), warnings=("w1",))]
    latest = [a_lane_outcome("done", "a", completed=("a1", "a2"), warnings=("w2",))]
    stories = [a_story_plan("a", subtasks=[a_subtask_plan("a1", "done"), a_subtask_plan("a2", "done")])]

    answer = carried_outcomes(earlier, latest, stories)

    assert answer == [a_lane_outcome("done", "a", completed=("a1", "a2"), warnings=("w1", "w2"))]


def test_a_story_finished_in_the_first_round():
    done_a = a_lane_outcome("done", "a", completed=("a1",))
    earlier = [done_a, a_lane_outcome("stopped", "b", subtask="b1", before_phase="code")]
    latest = [a_lane_outcome("done", "b", completed=("b1",))]

    answer = carried_outcomes(earlier, latest, [a_story_plan("a", status="done"), a_story_plan("b")])

    assert answer == [a_lane_outcome("done", "b", completed=("b1",)), done_a]


def test_a_story_that_yielded_and_has_nothing_left():
    earlier = [a_lane_outcome("stopped", "a", subtask="a2", before_phase="code", completed=("a1",))]
    latest = [a_lane_outcome("done", "b", completed=("b1",))]
    stories = [a_story_plan("a", subtasks=[a_subtask_plan("a1", "done"), a_subtask_plan("a2", "done")]), a_story_plan("b")]

    answer = carried_outcomes(earlier, latest, stories)

    assert answer == [latest[0], a_lane_outcome("done", "a", completed=("a1",))]


def test_a_story_whose_remaining_subtasks_are_out_of_play_has_nothing_left():
    earlier = [a_lane_outcome("stopped", "a", subtask="a2", before_phase="code", completed=("a1",))]
    latest = [a_lane_outcome("done", "b", completed=("b1",))]
    stories = [a_story_plan("a", subtasks=[a_subtask_plan("a1", "done"), a_subtask_plan("a2", "canceled")]), a_story_plan("b")]

    answer = carried_outcomes(earlier, latest, stories)

    assert answer == [latest[0], a_lane_outcome("done", "a", completed=("a1",))]


def test_an_earlier_pending_story_is_dropped():
    earlier = [a_lane_outcome("pending", "a")]
    latest = [a_lane_outcome("done", "b", completed=("b1",))]

    answer = carried_outcomes(earlier, latest, [a_story_plan("a"), a_story_plan("b")])

    assert answer == latest


def test_a_story_that_left_the_plan_and_completed_nothing_is_dropped():
    earlier = [a_lane_outcome("stopped", "a", subtask="a1", before_phase="code")]
    latest = [a_lane_outcome("done", "b", completed=("b1",))]

    answer = carried_outcomes(earlier, latest, [a_story_plan("b")])

    assert answer == latest


def test_a_story_that_left_the_plan_keeps_what_it_completed():
    earlier = [a_lane_outcome("stopped", "a", subtask="a2", before_phase="code", completed=("a1",), warnings=("w1",))]
    latest = [a_lane_outcome("done", "b", completed=("b1",))]

    answer = carried_outcomes(earlier, latest, [a_story_plan("b")])

    assert answer == [latest[0], a_lane_outcome("done", "a", completed=("a1",), warnings=("w1",))]


def test_a_base_built_in_the_first_round_is_kept():
    merged = RootPlan("merged", "m3/a-base", ("x", "y"))
    b_first = RootPlan("tip", "m3/x", ("x",))
    b_last = RootPlan("base", "main", ())
    earlier = [
        a_lane_outcome("stopped", "a", subtask="a2", before_phase="code", completed=("a1",), base=merged),
        a_lane_outcome("stopped", "b", subtask="b2", before_phase="code", completed=("b1",), base=b_first),
    ]
    latest = [a_lane_outcome("done", "a", completed=("a2",)), a_lane_outcome("done", "b", completed=("b2",), base=b_last)]

    answer = carried_outcomes(earlier, latest, [a_story_plan("a"), a_story_plan("b")])

    assert answer == [
        a_lane_outcome("done", "a", completed=("a1", "a2"), base=merged),
        a_lane_outcome("done", "b", completed=("b1", "b2"), base=b_last),
    ]


def test_an_escalation_in_the_last_round_keeps_what_was_completed_before():
    earlier = [a_lane_outcome("stopped", "a", subtask="a2", before_phase="code", completed=("a1",))]
    escalated = a_lane_outcome("escalated", "a", subtask="a2", failed_phase="verify", detail="red", primary=True)

    answer = carried_outcomes(earlier, [escalated], [a_story_plan("a")])

    assert answer == [replace(escalated, completed=("a1",))]


def test_an_earlier_story_held_twice_gives_its_first_outcome():
    earlier = [
        a_lane_outcome("stopped", "a", subtask="a2", before_phase="code", completed=("a1",)),
        a_lane_outcome("stopped", "a", subtask="a3", before_phase="code", completed=("a9",)),
    ]

    answer = carried_outcomes(earlier, [a_lane_outcome("done", "a", completed=("a2",))], [a_story_plan("a")])

    assert answer == [a_lane_outcome("done", "a", completed=("a1", "a2"))]


def test_outcomes_tied_to_no_story_are_never_merged():
    first = a_lane_outcome("escalated", None, None, detail="first", warnings=("w1",))
    last = a_lane_outcome("escalated", None, None, detail="last", warnings=("w2",))

    answer = carried_outcomes([first], [last], [a_story_plan("a")])

    assert answer == [last, first]


def test_inputs_are_not_changed():
    earlier = [
        a_lane_outcome("stopped", "a", subtask="a2", before_phase="code", completed=("a1",), warnings=("w1",)),
        a_lane_outcome("pending", "c"),
        a_lane_outcome("stopped", "d", subtask="d1", before_phase="code"),
    ]
    latest = [a_lane_outcome("done", "a", completed=("a2",), warnings=("w2",))]
    stories = [a_story_plan("a", subtasks=[a_subtask_plan("a1", "done"), a_subtask_plan("a2", "done")]), a_story_plan("c")]
    snapshot = copy.deepcopy((earlier, latest, stories))

    carried_outcomes(earlier, latest, stories)

    assert (earlier, latest, stories) == snapshot
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_carried_outcomes.py`
Expected: collection error `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.carried_outcomes'`.

- [ ] **Step 4: Write the implementation**

Create `unlit/modules/runs/application/logic/carried_outcomes.py` with exactly this content:

```python
from collections.abc import Mapping, Sequence
from dataclasses import replace

from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.lane import LaneOutcome


def carried_outcomes(
    earlier: Sequence[LaneOutcome], latest: Sequence[LaneOutcome], stories: Sequence[StoryPlan]
) -> list[LaneOutcome]:
    """The outcomes of every round so far, each completed card once, as one list.

    `earlier` is what this function answered for the round before (empty for the first round), `latest` what the last
    round answered, `stories` the stories of the plan in force. An outcome's story is matched by its `story` id; an
    outcome whose `story` is `None` matches nothing. When `earlier` holds a story more than once, its first outcome for
    that story is the one merged.

    The answer is, in this order:

    1. Each outcome of `latest`, in `latest`'s order. With no outcome of `earlier` for its story, the outcome itself.
       With one, a copy of the latest outcome whose `completed` is the earlier `completed` followed by the latest one,
       each card id once at its first place; whose `warnings` are the earlier followed by the latest, none removed;
       whose `base` is the latest `base`, or the earlier one when the latest is `None`; every other field the latest's.
    2. Then each outcome of `earlier` whose story `latest` does not hold, in `earlier`'s order, by the first rule that
       applies: `story` `None`: kept; `pending`: dropped; `done`: kept; its story not in `stories` and nothing
       completed: dropped; `stopped` with its story in `stories` and nothing left to do (`remaining_subtasks` empty), or
       with its story not in `stories`: a copy with `kind` `done`, `subtask` and `before_phase` `None`, every other
       field kept; anything else (an `escalated` outcome, a `stopped` one whose story has work left): kept.

    Kept outcomes are the very objects given. The inputs are not changed, and nothing is raised.
    """
    before: dict[str, LaneOutcome] = {}
    for outcome in earlier:
        if outcome.story is not None:
            before.setdefault(outcome.story, outcome)
    held = {outcome.story for outcome in latest if outcome.story is not None}
    planned = {story.id: story for story in stories}
    answer = [_merged(before.get(outcome.story) if outcome.story is not None else None, outcome) for outcome in latest]
    for outcome in earlier:
        if outcome.story is None or outcome.story not in held:
            carried = _carried(outcome, planned)
            if carried is not None:
                answer.append(carried)
    return answer


def _merged(prior: LaneOutcome | None, outcome: LaneOutcome) -> LaneOutcome:
    if prior is None:
        return outcome
    return replace(
        outcome,
        completed=tuple(dict.fromkeys(prior.completed + outcome.completed)),
        warnings=prior.warnings + outcome.warnings,
        base=prior.base if outcome.base is None else outcome.base,
    )


def _carried(outcome: LaneOutcome, planned: Mapping[str, StoryPlan]) -> LaneOutcome | None:
    if outcome.story is None or outcome.kind == "done":
        return outcome
    if outcome.kind == "pending":
        return None
    story = planned.get(outcome.story)
    if story is None and not outcome.completed:
        return None
    if outcome.kind == "stopped" and (story is None or not remaining_subtasks(story)):
        return replace(outcome, kind="done", subtask=None, before_phase=None)
    return outcome
```

Note on rule order: the spec's rules 1 (`story` `None` kept) and 3 (`done` kept) both keep the outcome unchanged and
come before the only rule that drops a non-`pending` outcome, so checking them together first gives the same answer
as the spec's order (a `done` outcome is never `pending`).

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_carried_outcomes.py`
Expected: `13 passed`.

- [ ] **Step 6: Run the lint and the architecture check**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean. Should `xarch` report a finding, follow its `fix:` and `hint:` lines (fix the code, never the check), and rerun Step 5.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/logic/carried_outcomes.py tests/modules/runs/application/logic/test_carried_outcomes.py
git commit -m "feat(runs): carried_outcomes folds a round's outcomes onto the rounds before"
```

---

### Task 2: `carried_levels`

**Files:**
- Create: `unlit/modules/runs/application/logic/carried_levels.py`
- Test: `tests/modules/runs/application/logic/test_carried_levels.py`

**Interfaces:**
- Consumes: `PlannedStory` (`unlit.modules.runs.domain.supervisor_plan`).
- Produces: `carried_levels(earlier: Sequence[Sequence[PlannedStory]], latest: Sequence[Sequence[PlannedStory]]) -> list[list[PlannedStory]]`
  (used later by engine card 4.12; nothing calls it in this card).

- [ ] **Step 1: Confirm the placement**

Run: `uv run xarch where unlit/modules/runs/application/logic/carried_levels.py`
Expected: `part: application/logic/ in module 'runs'`, `tested by: unit tier: tests/modules/runs/application/logic/test_carried_levels.py`.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/runs/application/logic/test_carried_levels.py` with exactly this content:

```python
import copy

from tests.modules.runs.builders import a_story_plan
from unlit.modules.runs.application.logic.carried_levels import carried_levels
from unlit.modules.runs.domain.supervisor_plan import PlannedStory


def planned(story_id: str, level: int, tip: str | None = None) -> PlannedStory:
    return PlannedStory(story=a_story_plan(story_id), level=level, bases={}, tip=f"m3/{story_id}" if tip is None else tip)


def test_no_earlier_round():
    a, b, c = planned("a", 0), planned("b", 0), planned("c", 1)

    assert carried_levels([], [[a, b], [c]]) == [[a, b], [c]]


def test_a_story_finished_in_the_first_round_is_still_listed():
    a, b = planned("a", 0), planned("b", 0)

    assert carried_levels([[a, b]], [[b]]) == [[b, a]]


def test_a_story_that_moved_to_another_level_is_listed_once_at_the_new_one():
    a, b_earlier, b_new = planned("a", 0), planned("b", 1), planned("b", 0, "m3/b-new")

    assert carried_levels([[a], [b_earlier]], [[b_new]]) == [[b_new, a]]


def test_a_story_added_later():
    a_earlier, a_latest, c = planned("a", 0), planned("a", 0, "m3/a-new"), planned("c", 1)

    assert carried_levels([[a_earlier]], [[a_latest], [c]]) == [[a_latest], [c]]


def test_a_story_that_left_the_plan_keeps_its_last_entry():
    a_earlier, a_latest, b = planned("a", 0), planned("a", 0, "m3/a-new"), planned("b", 1)

    assert carried_levels([[a_earlier], [b]], [[a_latest]]) == [[a_latest], [b]]


def test_an_emptied_level_between_two_others_is_not_listed():
    a, b_earlier, b_new, d = planned("a", 0), planned("b", 1), planned("b", 0, "m3/b-new"), planned("d", 2)

    assert carried_levels([[a], [b_earlier], [d]], [[b_new]]) == [[b_new, a], [d]]


def test_a_story_the_latest_plan_holds_twice_is_listed_once():
    first, second = planned("a", 0), planned("a", 1, "m3/a-new")

    assert carried_levels([], [[first], [second]]) == [[first]]


def test_inputs_are_not_changed():
    earlier = [[planned("a", 0)], [planned("b", 1)]]
    latest = [[planned("b", 0, "m3/b-new")], [planned("c", 1)]]
    snapshot = copy.deepcopy((earlier, latest))

    carried_levels(earlier, latest)

    assert (earlier, latest) == snapshot
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_carried_levels.py`
Expected: collection error `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.carried_levels'`.

- [ ] **Step 4: Write the implementation**

Create `unlit/modules/runs/application/logic/carried_levels.py` with exactly this content:

```python
from collections.abc import Sequence

from unlit.modules.runs.domain.supervisor_plan import PlannedStory


def carried_levels(
    earlier: Sequence[Sequence[PlannedStory]], latest: Sequence[Sequence[PlannedStory]]
) -> list[list[PlannedStory]]:
    """Every story any plan held, once, at the level its newest plan gave it.

    A story is identified by `planned.story.id`. Its entry is `latest`'s when `latest` holds it, else `earlier`'s; the
    first, should one of them hold it twice. The entry is the `PlannedStory` object given, not a copy, and sits in the
    level its own `level` field names. The answer lists only the levels that hold an entry, in rising order of `level`.
    Within a level, the entries of `latest` come first in `latest`'s order (waves in order, then the order inside each
    wave), then the entries only `earlier` holds, in `earlier`'s order. With `earlier` empty and `latest` numbered from
    zero by wave with no empty wave, the answer equals `latest`. The inputs are not changed, and nothing is raised.
    """
    chosen: dict[str, PlannedStory] = {}
    for level in (*latest, *earlier):
        for planned in level:
            chosen.setdefault(planned.story.id, planned)
    by_level: dict[int, list[PlannedStory]] = {}
    for planned in chosen.values():
        by_level.setdefault(planned.level, []).append(planned)
    return [by_level[level] for level in sorted(by_level)]
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_carried_levels.py`
Expected: `8 passed`.

- [ ] **Step 6: Run the lint, the architecture check and the size check**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean. Should `xarch` report a finding, follow its `fix:` and `hint:` lines and rerun Step 5.

Run: `git diff -M --numstat HEAD~1 -- unlit tests && git diff -M --numstat -- unlit tests`
Expected: the four files together under 300 added lines (about 95 of code and 200 of tests, 298 measured on a dry run). Should they pass 300,
stop and say so.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/logic/carried_levels.py tests/modules/runs/application/logic/test_carried_levels.py
git commit -m "feat(runs): carried_levels lists every story any plan held at its newest level"
```

---

## Self-review against the spec

- 4.1 step 1 (latest first, merge of `completed` once, `warnings` concatenated, `base` fallback, other fields latest):
  `_merged`; tests `test_a_story_that_yielded_then_finished`, `test_a_base_built_in_the_first_round_is_kept`,
  `test_an_escalation_in_the_last_round_keeps_what_was_completed_before`; same objects with `earlier` empty:
  `test_no_earlier_round` (identity checked).
- 4.1 first-of-duplicates and `story` `None` matching nothing: Review Focus tests 1 and 2.
- 4.1 step 2 rules 1-6: `_carried`; rule 2 `test_an_earlier_pending_story_is_dropped`; rule 3
  `test_a_story_finished_in_the_first_round`; rule 4 `test_a_story_that_left_the_plan_and_completed_nothing_is_dropped`;
  rule 5 `test_a_story_that_yielded_and_has_nothing_left`, `test_a_story_that_left_the_plan_keeps_what_it_completed`,
  Review Focus test 3; rule 1 `test_outcomes_tied_to_no_story_are_never_merged`; rule 6 untested by the spec's
  decision, stated in the docstring.
- 4.1 inputs unchanged: `test_inputs_are_not_changed` (Task 1).
- 4.2 all bullets: `carried_levels`; the spec's six tests plus Review Focus tests 4 and 5.
- 4.3 total, no validation: neither function raises or validates.
- Section 5 out of scope respected: no engine, no builder, no domain change.
- Section 6 test names: all ten of 6.1 and all six of 6.2 present verbatim.
- Type consistency: signatures in Interfaces match the code blocks; `planned` helper signature
  `planned(story_id, level, tip=None)` as the spec suggests.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 4d422757 -->
