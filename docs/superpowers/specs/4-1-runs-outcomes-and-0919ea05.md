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
