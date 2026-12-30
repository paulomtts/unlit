# 3.1 runs: which stories an edit touched, and which gained an open card

Card `62fcefcc` (plan card 9.1, `Plan-Key: live-board-3/judged-stories`). Requirement `R-KNOWN`.

## Sources

- Requirement `R-KNOWN`: `docs/superpowers/specs/2026-12-28-live-board-3-design.md` line 229 (branch
  `docs/live-board-3-spec`).
- Decision D14, lines 432-481 of the same design, in particular lines 439-441 (when a story is touched) and 447-451
  (when a `done` story is opened again, "gained an open card").
- Design section 6.1, lines 507-510: `L/accepted_board.py` holds `judged_stories` and `closed_again`, pure rules
  with a unit test.
- Plan `docs/superpowers/plans/2026-12-28-live-board-3.md`, "Rules for every card" (lines 45-86) and "Card 9.1".
- The card text. Where it differs from the plan or the design, the card is right (it adds the `begun` clause to
  "touched" and the test `a_built_card_planned_again_still_gains_at_the_next_plan`).

## Goal

Two pure functions in a new file `unlit/modules/runs/application/logic/accepted_board.py`:

1. `judged_stories` says which stories of the board an edit touched since the run first planned, and which of them
   gained an open card.
2. `closed_again` gives back the status `done` to a story the plan reopened, when that story was `done` at the
   start, is `done` now, and gained nothing.

Nobody calls them yet. The caller is card 3.2 (`milestone_preflight_service.py`).

## Inherited constraints

- Pure rule in `L` (`unlit/modules/runs/application/logic`), one file, no clock, no I/O, may import only runs
  `application/logic`, `domain` and `kernel` (design 6.1 line 485; `uv run xarch where`).
- Out-of-play cards are in neither census, and each story's subtasks come in the order of their `blocked_by` chain
  (design D14 line 439-440; `flatten_milestone` docstring, `unlit/modules/runs/application/logic/flatten_milestone.py:10-19`).
- Statuses are compared in any case, as `built_tree` does (`unlit/modules/runs/application/logic/built_tree.py:6-15`);
  finished means `done` or `merged` (`is_finished`, `unlit/modules/runs/application/logic/card_status.py:12`).
- Nothing stored changes shape: no new field, table, column, event kind, status, command, option or exit code.
- Stop if the rule needs the run's rows beyond `recorded`, or a stored field. (Explore found it does not.)
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
- Every public name is reached by a test (`dead-code.untested`); no `_name` imported from another module; no four
  equal statements in two places.
- No edit to `built_tree.py`, `recorded_work.py`, `census.py`, `models.py`, `runstore/domain/`, or any file the card
  lists as not to edit. Nothing is added to `tests/fakes/`.
- About 220 changed lines; stop and say where to split at 300.

## Behavior

### `JudgedStories`

A frozen dataclass in `accepted_board.py`, with two fields:

- `touched: frozenset[str]`: ids of the stories of `now` that an edit touched.
- `gained: frozenset[str]`: ids of the stories of `now` that gained an open card.

Both sets hold only ids of stories of `now`. A story `accepted` holds and `now` does not (a story canceled or
deleted) is in neither set. `gained` is not required to be a subset of `touched` (a built card set back to `todo`
gains without touching).

### `judged_stories(accepted: Census, now: Census, recorded: RecordedWork) -> JudgedStories`

`accepted` is `flatten_milestone` of the milestone as the board gave it when the run first planned. `now` is
`flatten_milestone` of the tree as the board gives it now. Both are raw (no `built_tree` applied).

A subtask is **recorded** when its id is a key of `recorded.branches` or of `recorded.begun`. A subtask is
**finished** when `is_finished(status)` is true (`done` or `merged`, any case).

For each story `S` of `now.stories`:

- **`S` is not in `accepted`** (no story of `accepted.stories` has its id): `S` is in `touched`. `S` is also in
  `gained` when at least one of its subtasks is not finished.
- **`S` is in `accepted`** as `A`:
  - `S` is in `touched` when:
    - the list of subtask ids of `S` (in order) is not equal to that of `A`, or
    - the lists are equal, and for some position whose subtask is not recorded, its finished flag in `S` differs from
      its finished flag in `A`.
  - `S` is in `gained` when at least one subtask `t` of `S` is not finished and either:
    - `t`'s id is not the id of an unfinished subtask of `A` (a new card, a card moved in, a card that was finished
      in `A` and is open now), or
    - `t` is recorded (a built card set back to `todo`; a built card planned again, whose row is `pending` with
      phases and which is a key of `begun`; a card this run began and has not finished).

What does not touch a story: a change of a title (story or subtask), of a story's status, of a story's
`blocked_by`, of the order of the stories, of the branch a census subtask carries, of the finished flag of a
recorded subtask, or a change between two unfinished statuses (`todo`, `blocked`, `in_progress`).

No argument is changed: `accepted`, `now` and `recorded` are equal before and after the call.

### `closed_again(planned: CardNode, tree: CardNode, accepted: CardNode, gained: Collection[str]) -> CardNode`

`planned`, `tree` and `accepted` are milestone trees: the root's `children` are the stories, their `children` the
subtasks. `planned` is the tree the run plans from (as `built_tree` gave it), `tree` the board now, `accepted` the
board when the run first planned. `gained` is a `collections.abc.Collection[str]` of story ids.

The answer is a new tree equal to `planned`, except that each story `P` of `planned.children` gets the status
`done` (exactly that lowercase text) when all of these hold:

- `tree` has a story with `P`'s id whose status is `done` in any case;
- `accepted` has a story with `P`'s id whose status is `done` in any case;
- `P`'s id is not in `gained`.

Every other story keeps the status `planned` gives it: a story in `gained`, a story `accepted` shows open (any status
other than `done`, `merged` included) or does not hold, a story `tree` does not show `done` or does not hold. The
root, every subtask and every other field are as in `planned`; nodes keep their order.

`planned`, `tree`, `accepted` and `gained` are not changed, and the answer shares no node or list with `planned`
(a change of the answer does not show in `planned`).

### Error paths

None of its own. Both functions accept any well-formed `Census`, `RecordedWork` and `CardNode`; an empty census, an
empty story, an empty `gained` and a story id missing from one side are ordinary inputs with the answers above. They
raise nothing beyond what the types themselves raise.

## Tests

All tests live in `tests/modules/runs/application/logic/test_accepted_board.py`, **unit tier**: the file mirrors a
pure rule in `L` (`AGENTS.md` line 39; `docs/project/testing.md`), the functions do no I/O, so nothing is wired and
nothing is faked. Plain pytest functions, parametrized tables with `pytest.param(..., id=<name>)`, ids exactly as
below. Trees are built with `a_card` of `tests/modules/runs/builders.py`; a census is `flatten_milestone(tree)`;
chain order is set with `blocked_by` (`a_card(...).model_copy(update={"blocked_by": [...]})`). `recorded` is
`RecordedWork(branches=..., begun=..., kept=frozenset(), stories=frozenset())`.

Base board `B`: milestone `m`, story `s1` with subtasks `t1` then `t2` (`t2` blocked by `t1`), story `s2` with
subtask `t3`; all `todo` unless a row says otherwise. `recorded` is empty unless a row says otherwise.

### `judged_stories` table (`accepted`, `now`, `recorded` → `touched`, `gained`)

| id | accepted | now | recorded | touched | gained |
|---|---|---|---|---|---|
| `the_same_board` | B | B | none | ∅ | ∅ |
| `a_card_added_touches_its_story_and_it_gained` | B | B + `t4` `todo` in `s1` | none | {s1} | {s1} |
| `a_card_canceled_touches_its_story` | B | B, `t2` `canceled` | none | {s1} | ∅ |
| `two_cards_swapped_touch_their_story` | B | B, `t1` blocked by `t2` instead | none | {s1} | ∅ |
| `a_card_moved_touches_both_stories` | B | B, `t2` under `s2` | none | {s1, s2} | {s2} |
| `a_card_set_done_by_hand_touches_its_story` | B | B, `t1` `done` | none | {s1} | ∅ |
| `a_card_an_earlier_run_finished_set_back_touches_and_gains` | B, `t1` `done` | B | none | {s1} | {s1} |
| `a_card_this_run_built_touches_nothing` | B | B, `t1` `done` | `branches` {t1} | ∅ | ∅ |
| `a_card_this_run_built_set_back_to_todo_gains` | B | B | `branches` {t1} | ∅ | {s1} |
| `a_built_card_planned_again_still_gains_at_the_next_plan` | B | B | `begun` {t1} | ∅ | {s1} |
| `a_card_this_run_began_touches_nothing` | B | B, `t1` `in_progress` | `begun` {t1} | ∅ | {s1} |
| `a_retitled_card_touches_nothing` | B | B, `t1` and `s1` retitled | none | ∅ | ∅ |
| `a_story_edge_touches_nothing` | B | B, `s1` blocked by `s2` | none | ∅ | ∅ |
| `a_new_story_with_a_card` | B | B + story `s3` with `t5` `todo` | none | {s3} | {s3} |
| `a_new_story_with_none` | B | B + story `s3` with `t5` `done` | none | {s3} | ∅ |
| `an_open_card_from_the_start_is_not_gained` | B, `t1` `done` | B, `t1` `done`, + `t4` `done` in `s1` | none | {s1} | ∅ |

Notes on rows:

- `a_card_this_run_began_touches_nothing`: `gained` is `{s1}` because a recorded open card gains (D14 line 449,
  "that this run built or began").
- `an_open_card_from_the_start_is_not_gained`: `s1` is touched by the added finished `t4`, yet `t2`, open in both
  and not recorded, does not make it gained.
- `a_card_moved_touches_both_stories`: the moved `t2` loses its `blocked_by` on `t1` (a move takes the card out of
  its old chain), so the census of `now` orders `s2` as `t2`, `t3` or `t3`, `t2` by id; either way both stories'
  id lists differ.
- `two_cards_swapped_touch_their_story`: in `now` `t1` is blocked by `t2` and `t2` has no `blocked_by` (setting both
  edges would make a cycle, which `flatten_milestone` refuses with `CensusOrderError`); the order is `t2`, `t1`.
- `a_card_moved_touches_both_stories`: the test builds the moved `t2` with an empty `blocked_by`.
- `a_story_edge_touches_nothing` also changes the order of the stories in `now`; nothing is touched.

Plus one plain test:

- `inputs_are_not_changed`: deep copies of `accepted`, `now` and `recorded` (a row with a moved card and a recorded
  card) are equal to the originals after the call.

### `closed_again` table (`planned`, `tree`, `accepted`, `gained` → status of each story in the answer)

| id | story in `planned` | in `tree` | in `accepted` | `gained` | answer |
|---|---|---|---|---|---|
| `a_done_story_that_gained_nothing_is_closed_again` | `in_progress` | `done` | `done` | ∅ | `done` |
| `one_that_gained_stays_as_planned` | `in_progress` | `done` | `done` | {s1} | `in_progress` |
| `a_story_that_was_not_done_is_left` | `in_progress` | `in_progress` | `in_progress` | ∅ | `in_progress` |
| `a_story_the_re_roll_closed_whose_canceled_card_is_open_again_stays_open` | `in_progress` | `done`, card `todo` | `in_progress`, card `todo` | ∅ | `in_progress` |
| `a_story_set_done_by_hand_during_the_run_with_an_open_card_stays_open` | `in_progress` | `done`, card `todo` | `todo`, card `todo` | ∅ | `in_progress` |
| `a_story_the_start_did_not_hold_is_left` | `in_progress` | `done` | absent | ∅ | `in_progress` |

Each row also has a second story whose statuses are `todo` in all three trees and checks it stays `todo`, and checks
every subtask status equals `planned`'s.

Plus one plain test:

- `the_given_tree_is_not_changed`: deep copies of `planned`, `tree`, `accepted` are equal to the originals after a
  call that closes a story again, and the answer is not `planned` and its `children` list is not `planned.children`.

## Review focus (inputs the tables above do not pin)

The planner adds a test for each to the task that owns the code:

1. Statuses in another case (`Done`, `MERGED`, `DONE`): a subtask `Done` in `accepted` and `done` in `now` does not
   touch; in `closed_again` a story `Done` in `tree` and `DONE` in `accepted` is closed again as `done`.
2. A `merged` subtask is finished: `done` in `accepted` and `merged` in `now`, not recorded, does not touch.
3. A story `accepted` holds and `now` does not is in neither set.
4. A story `merged` in `tree` or `accepted` is not closed again (only `done` counts).
5. `gained` given as a list (any `Collection[str]`) works the same as a frozenset.

## Out of scope

- Who calls the two functions, `accepted` kept in memory by the run, warnings instead of refusals, the preflight
  judging touched stories in full: card 3.2 (plan 9.2), `milestone_preflight_service.py`.
- Any change of `built_tree`, `flatten_milestone`, `RecordedWork` or the run's rows.
- Any stored field, event, status, command or option.

## Files

- Create: `unlit/modules/runs/application/logic/accepted_board.py`
- Create: `tests/modules/runs/application/logic/test_accepted_board.py`

## Checks a step may run

- `uv run pytest -q tests/modules/runs/application/logic/test_accepted_board.py`
- `uv run ruff check`
- `uv run xarch check --strict`

The verify step runs the full gates (`uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`).

---

# Accepted board rules (`judged_stories`, `closed_again`) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add two pure rules in `unlit/modules/runs/application/logic/accepted_board.py`: `judged_stories` (which stories an edit touched since the run first planned, and which gained an open card) and `closed_again` (give `done` back to a story the plan reopened that was `done` at the start, is `done` now, and gained nothing).

**Architecture:** One new file in the runs module's pure-rule part `L` (`application/logic`), importing only `card_status.is_finished`, `domain/census.py` (`Census`, `RecordedWork`, `StoryPlan`) and `domain/published.py` (`CardNode`). No caller yet (card 3.2 wires it). One new unit-tier test file with parametrized tables.

**Tech Stack:** Python 3, frozen `dataclasses`, pydantic `CardNode.model_copy`, pytest (`pytest.param(..., id=...)`).

**Spec:** `docs/superpowers/specs/3-1-runs-which-stories-62fcefcc.md` (copied in full above this line).

## Global Constraints

- Pure rule in `L` (`unlit/modules/runs/application/logic`), one file, no clock, no I/O, may import only runs `application/logic`, `domain` and `kernel`.
- Out-of-play cards are in neither census, and each story's subtasks come in the order of their `blocked_by` chain (that is `flatten_milestone`'s job; the rule trusts the census).
- Statuses are compared in any case; finished means `done` or `merged` (`is_finished`).
- Nothing stored changes shape: no new field, table, column, event kind, status, command, option or exit code.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
- Every public name is reached by a test; no `_name` imported from another module; no four equal statements in two places.
- No edit to `built_tree.py`, `recorded_work.py`, `census.py`, `models.py`, `runstore/domain/`. Nothing is added to `tests/fakes/`.
- About 220 changed lines; stop and say where to split at 300.
- Ruff line length is 140 (`ruff.toml`).
- STEP LIMIT: never run the whole suite or whole folders; run only the commands named in each step.

## Review Focus

1. Statuses in another case (`Done`, `MERGED`, `DONE`): a subtask `Done` in `accepted` and `done` in `now` does not touch; in `closed_again` a story `Done` in `tree` and `DONE` in `accepted` is closed again as `done`. → Task 1 row `a_status_in_another_case_touches_nothing`; Task 2 row `statuses_in_another_case_close_it_again`.
2. A `merged` subtask is finished: `done` in `accepted` and `merged` in `now`, not recorded, does not touch. → Task 1 rows `a_card_merged_after_done_touches_nothing`, `merged_in_capitals_too`.
3. A story `accepted` holds and `now` does not is in neither set. → Task 1 rows `a_deleted_story_is_in_neither_set`, `a_canceled_story_is_in_neither_set`.
4. A story `merged` in `tree` or `accepted` is not closed again (only `done` counts). → Task 2 rows `a_story_merged_on_the_board_is_left`, `a_story_merged_at_the_start_is_left`.
5. `gained` given as a list (any `Collection[str]`) works the same as a frozenset. → Task 2 rows `gained_as_a_list_keeps_it_open`, `a_list_naming_another_story_closes_it`.

Also covered: an empty census (Task 1 row `an_empty_board`).

---

## File Structure

- Create `unlit/modules/runs/application/logic/accepted_board.py` — the rule file: `JudgedStories`, `judged_stories`, `closed_again`, and private helpers `_touched`, `_gained`, `_done_story_ids`.
- Create `tests/modules/runs/application/logic/test_accepted_board.py` — unit tests for both functions.

Facts the engineer needs (read, do not edit):

- `tests/modules/runs/builders.py:94`: `a_card(id, status="todo", children=None) -> CardNode` builds `CardNode(id=id, title=f"card {id}", status=status, children=[...])`, with `blocked_by=[]` and `created_at=None`.
- `flatten_milestone(root)` (`unlit/modules/runs/application/logic/flatten_milestone.py:9`) gives a `Census(milestone_title, stories=[StoryPlan(id, title, status, blocked_by, subtasks=[SubtaskPlan(id, title, status, branch)])])`, dropping `canceled`/`archived` cards and ordering siblings by `blocked_by`, ties by `created_at or ""` then id. A cycle raises `CensusOrderError`.
- `RecordedWork(branches: Mapping[str, str], kept: frozenset[str], stories: frozenset[str], begun: Mapping[str, str] = {}, unmarked=frozenset(), completed=frozenset())` (`unlit/modules/runs/domain/census.py:49`), frozen dataclass.
- `is_finished(status)` (`unlit/modules/runs/application/logic/card_status.py:12`): true for `done`/`merged` in any case.

---

### Task 1: `judged_stories` — which stories an edit touched, and which gained an open card

**Files:**
- Create: `unlit/modules/runs/application/logic/accepted_board.py`
- Test: `tests/modules/runs/application/logic/test_accepted_board.py`

**Interfaces:**
- Consumes: `is_finished(status: str | None) -> bool`; `Census`, `RecordedWork`, `StoryPlan` from `unlit.modules.runs.domain.census`; `flatten_milestone(root: CardNode) -> Census` (tests only); `a_card` (tests only).
- Produces:
  - `@dataclass(frozen=True) class JudgedStories: touched: frozenset[str]; gained: frozenset[str]`
  - `def judged_stories(accepted: Census, now: Census, recorded: RecordedWork) -> JudgedStories`
  - Test helpers in the test file that Task 2 reuses: `after(card: CardNode, *blockers: str) -> CardNode`, `a_board(*stories: CardNode) -> CardNode`.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/runs/application/logic/test_accepted_board.py` with exactly this content:

```python
from copy import deepcopy

import pytest

from tests.modules.runs.builders import a_card
from unlit.modules.runs.application.logic.accepted_board import JudgedStories, judged_stories
from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.domain.census import RecordedWork
from unlit.modules.runs.domain.published import CardNode


def after(card: CardNode, *blockers: str) -> CardNode:
    return card.model_copy(update={"blocked_by": list(blockers)})


def retitled(card: CardNode) -> CardNode:
    return card.model_copy(update={"title": f"new {card.title}"})


def a_board(*stories: CardNode) -> CardNode:
    return a_card("m", "in_progress", list(stories))


def chain(t1: str = "todo", t2: str = "todo") -> list[CardNode]:
    return [a_card("t1", t1), after(a_card("t2", t2), "t1")]


def board_b(t1: str = "todo", t2: str = "todo") -> CardNode:
    return a_board(a_card("s1", "todo", chain(t1, t2)), a_card("s2", "todo", [a_card("t3")]))


def a_recorded(branches: tuple[str, ...] = (), begun: tuple[str, ...] = ()) -> RecordedWork:
    return RecordedWork(
        branches={card: f"m/task-{card}" for card in branches},
        begun={card: f"m/task-{card}" for card in begun},
        kept=frozenset(),
        stories=frozenset(),
    )


S2 = a_card("s2", "todo", [a_card("t3")])


@pytest.mark.parametrize("accepted, now, recorded, touched, gained", [
    pytest.param(board_b(), board_b(), a_recorded(), set(), set(), id="the_same_board"),
    pytest.param(
        board_b(), a_board(a_card("s1", "todo", [*chain(), a_card("t4")]), S2), a_recorded(), {"s1"}, {"s1"},
        id="a_card_added_touches_its_story_and_it_gained",
    ),
    pytest.param(board_b(), board_b(t2="canceled"), a_recorded(), {"s1"}, set(), id="a_card_canceled_touches_its_story"),
    pytest.param(
        board_b(), a_board(a_card("s1", "todo", [after(a_card("t1"), "t2"), a_card("t2")]), S2), a_recorded(), {"s1"}, set(),
        id="two_cards_swapped_touch_their_story",
    ),
    pytest.param(
        board_b(), a_board(a_card("s1", "todo", [a_card("t1")]), a_card("s2", "todo", [a_card("t3"), a_card("t2")])),
        a_recorded(), {"s1", "s2"}, {"s2"},
        id="a_card_moved_touches_both_stories",
    ),
    pytest.param(board_b(), board_b(t1="done"), a_recorded(), {"s1"}, set(), id="a_card_set_done_by_hand_touches_its_story"),
    pytest.param(
        board_b(t1="done"), board_b(), a_recorded(), {"s1"}, {"s1"},
        id="a_card_an_earlier_run_finished_set_back_touches_and_gains",
    ),
    pytest.param(
        board_b(), board_b(t1="done"), a_recorded(branches=("t1",)), set(), set(), id="a_card_this_run_built_touches_nothing",
    ),
    pytest.param(
        board_b(), board_b(), a_recorded(branches=("t1",)), set(), {"s1"}, id="a_card_this_run_built_set_back_to_todo_gains",
    ),
    pytest.param(
        board_b(), board_b(), a_recorded(begun=("t1",)), set(), {"s1"},
        id="a_built_card_planned_again_still_gains_at_the_next_plan",
    ),
    pytest.param(
        board_b(), board_b(t1="in_progress"), a_recorded(begun=("t1",)), set(), {"s1"}, id="a_card_this_run_began_touches_nothing",
    ),
    pytest.param(
        board_b(), a_board(retitled(a_card("s1", "todo", [retitled(a_card("t1")), after(a_card("t2"), "t1")])), S2),
        a_recorded(), set(), set(),
        id="a_retitled_card_touches_nothing",
    ),
    pytest.param(
        board_b(), a_board(S2, after(a_card("s1", "todo", chain()), "s2")), a_recorded(), set(), set(),
        id="a_story_edge_touches_nothing",
    ),
    pytest.param(
        board_b(), a_board(*board_b().children, a_card("s3", "todo", [a_card("t5")])), a_recorded(), {"s3"}, {"s3"},
        id="a_new_story_with_a_card",
    ),
    pytest.param(
        board_b(), a_board(*board_b().children, a_card("s3", "todo", [a_card("t5", "done")])), a_recorded(), {"s3"}, set(),
        id="a_new_story_with_none",
    ),
    pytest.param(
        board_b(t1="done"), a_board(a_card("s1", "todo", [*chain(t1="done"), a_card("t4", "done")]), S2),
        a_recorded(), {"s1"}, set(),
        id="an_open_card_from_the_start_is_not_gained",
    ),
    pytest.param(
        board_b(t1="Done"), board_b(t1="done"), a_recorded(), set(), set(), id="a_status_in_another_case_touches_nothing",
    ),
    pytest.param(
        board_b(t1="done"), board_b(t1="merged"), a_recorded(), set(), set(), id="a_card_merged_after_done_touches_nothing",
    ),
    pytest.param(board_b(t1="DONE"), board_b(t1="MERGED"), a_recorded(), set(), set(), id="merged_in_capitals_too"),
    pytest.param(
        board_b(), a_board(a_card("s1", "todo", chain())), a_recorded(), set(), set(), id="a_deleted_story_is_in_neither_set",
    ),
    pytest.param(
        board_b(), a_board(a_card("s1", "todo", chain()), a_card("s2", "canceled", [a_card("t3")])), a_recorded(), set(), set(),
        id="a_canceled_story_is_in_neither_set",
    ),
    pytest.param(a_board(), a_board(), a_recorded(), set(), set(), id="an_empty_board"),
])
def test_judged_stories_names_the_touched_and_gained_stories(accepted, now, recorded, touched, gained):
    result = judged_stories(flatten_milestone(accepted), flatten_milestone(now), recorded)

    assert result == JudgedStories(touched=frozenset(touched), gained=frozenset(gained))


def test_inputs_are_not_changed():
    accepted = flatten_milestone(board_b())
    now = flatten_milestone(a_board(a_card("s1", "todo", [a_card("t1")]), a_card("s2", "todo", [a_card("t3"), a_card("t2")])))
    recorded = a_recorded(branches=("t1",), begun=("t3",))
    accepted_before, now_before, recorded_before = deepcopy(accepted), deepcopy(now), deepcopy(recorded)

    judged_stories(accepted, now, recorded)

    assert accepted == accepted_before
    assert now == now_before
    assert recorded == recorded_before
```

Notes on rows (why the expected values hold):
- `a_card_moved_touches_both_stories`: the moved `t2` has an empty `blocked_by`; `s2` in `now` is ordered `t2`, `t3` (ties by id). Both id lists differ; only `s2` gains (`t2` was not an open card of `s2` at the start).
- `two_cards_swapped_touch_their_story`: only `t1` is blocked (by `t2`), so there is no cycle; order `t2`, `t1`.
- `a_card_this_run_began_touches_nothing`: `t1` is recorded (in `begun`) and open, so `s1` gains.
- `an_open_card_from_the_start_is_not_gained`: `t2` is open in both and not recorded, so `s1` does not gain although the finished `t4` touches it.

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_accepted_board.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.accepted_board'`.

- [ ] **Step 3: Write minimal implementation**

Create `unlit/modules/runs/application/logic/accepted_board.py` with exactly this content:

```python
from collections.abc import Set
from dataclasses import dataclass

from unlit.modules.runs.application.logic.card_status import is_finished
from unlit.modules.runs.domain.census import Census, RecordedWork, StoryPlan


@dataclass(frozen=True)
class JudgedStories:
    """The stories of the board now that an edit touched, and those that gained an open card.

    Both sets hold only ids of stories of the board now; `gained` need not be a subset of `touched`.
    """

    touched: frozenset[str]
    gained: frozenset[str]


def judged_stories(accepted: Census, now: Census, recorded: RecordedWork) -> JudgedStories:
    """Which stories of `now` an edit touched since `accepted`, and which of them gained an open card.

    `accepted` and `now` are raw censuses of the milestone when the run first planned and now. A subtask is recorded when
    its id is a key of `recorded.branches` or `recorded.begun`; finished means `done` or `merged`, in any case.

    A story absent from `accepted` is touched, and gained when one of its subtasks is not finished. A story present in
    both is touched when its subtask ids, in order, differ from those of `accepted`, or when they are equal and some
    subtask that is not recorded is finished on one side and not on the other. It gained when one of its subtasks is not
    finished and either was not an unfinished subtask of that story in `accepted`, or is recorded. Titles, story
    statuses, story `blocked_by`, the order of the stories, subtask branches and changes between unfinished statuses
    touch nothing. A story only `accepted` holds is in neither set. No argument is changed.
    """
    marked = {*recorded.branches, *recorded.begun}
    before = {story.id: story for story in accepted.stories}
    return JudgedStories(
        touched=frozenset(story.id for story in now.stories if _touched(story, before.get(story.id), marked)),
        gained=frozenset(story.id for story in now.stories if _gained(story, before.get(story.id), marked)),
    )


def _touched(story: StoryPlan, start: StoryPlan | None, marked: Set[str]) -> bool:
    if start is None or [each.id for each in story.subtasks] != [each.id for each in start.subtasks]:
        return True
    return any(
        each.id not in marked and is_finished(each.status) != is_finished(then.status)
        for each, then in zip(story.subtasks, start.subtasks, strict=True)
    )


def _gained(story: StoryPlan, start: StoryPlan | None, marked: Set[str]) -> bool:
    open_before = set() if start is None else {each.id for each in start.subtasks if not is_finished(each.status)}
    return any(
        not is_finished(each.status) and (each.id not in open_before or each.id in marked) for each in story.subtasks
    )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_accepted_board.py`
Expected: PASS (23 tests).

Then run: `uv run ruff check` and `uv run xarch check --strict`
Expected: both clean. If `xarch` reports a finding, follow its `fix:` line; do not loosen any rule.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/logic/accepted_board.py tests/modules/runs/application/logic/test_accepted_board.py
git commit -m "feat(runs): judged_stories names the stories an edit touched and those that gained an open card"
```

---

### Task 2: `closed_again` — give `done` back to a reopened story that gained nothing

**Files:**
- Modify: `unlit/modules/runs/application/logic/accepted_board.py` (add import of `Collection`, `CardNode`; add `closed_again` and `_done_story_ids`)
- Modify: `tests/modules/runs/application/logic/test_accepted_board.py` (import line; append tests)

**Interfaces:**
- Consumes: from Task 1's test file, `a_board(*stories: CardNode) -> CardNode`; `a_card` from builders; `CardNode` from `unlit.modules.runs.domain.published`.
- Produces: `def closed_again(planned: CardNode, tree: CardNode, accepted: CardNode, gained: Collection[str]) -> CardNode` (caller: card 3.2).

- [ ] **Step 1: Write the failing test**

In `tests/modules/runs/application/logic/test_accepted_board.py`, replace the import line

```python
from unlit.modules.runs.application.logic.accepted_board import JudgedStories, judged_stories
```

with

```python
from unlit.modules.runs.application.logic.accepted_board import JudgedStories, closed_again, judged_stories
```

and append at the end of the file:

```python


def a_closing_tree(s1: str, t1: str = "done") -> CardNode:
    return a_board(a_card("s1", s1, [a_card("t1", t1)]), a_card("s2", "todo", [a_card("t3")]))


@pytest.mark.parametrize("planned, tree, accepted, gained, expected", [
    pytest.param(
        a_closing_tree("in_progress"), a_closing_tree("done"), a_closing_tree("done"), frozenset(), "done",
        id="a_done_story_that_gained_nothing_is_closed_again",
    ),
    pytest.param(
        a_closing_tree("in_progress"), a_closing_tree("done"), a_closing_tree("done"), frozenset({"s1"}), "in_progress",
        id="one_that_gained_stays_as_planned",
    ),
    pytest.param(
        a_closing_tree("in_progress"), a_closing_tree("in_progress"), a_closing_tree("in_progress"), frozenset(), "in_progress",
        id="a_story_that_was_not_done_is_left",
    ),
    pytest.param(
        a_closing_tree("in_progress", "todo"), a_closing_tree("done", "todo"), a_closing_tree("in_progress", "todo"), frozenset(),
        "in_progress",
        id="a_story_the_re_roll_closed_whose_canceled_card_is_open_again_stays_open",
    ),
    pytest.param(
        a_closing_tree("in_progress", "todo"), a_closing_tree("done", "todo"), a_closing_tree("todo", "todo"), frozenset(),
        "in_progress",
        id="a_story_set_done_by_hand_during_the_run_with_an_open_card_stays_open",
    ),
    pytest.param(
        a_closing_tree("in_progress"), a_closing_tree("done"), a_board(a_card("s2", "todo", [a_card("t3")])), frozenset(),
        "in_progress",
        id="a_story_the_start_did_not_hold_is_left",
    ),
    pytest.param(
        a_closing_tree("in_progress"), a_closing_tree("Done"), a_closing_tree("DONE"), frozenset(), "done",
        id="statuses_in_another_case_close_it_again",
    ),
    pytest.param(
        a_closing_tree("in_progress"), a_closing_tree("merged"), a_closing_tree("done"), frozenset(), "in_progress",
        id="a_story_merged_on_the_board_is_left",
    ),
    pytest.param(
        a_closing_tree("in_progress"), a_closing_tree("done"), a_closing_tree("merged"), frozenset(), "in_progress",
        id="a_story_merged_at_the_start_is_left",
    ),
    pytest.param(
        a_closing_tree("in_progress"), a_closing_tree("done"), a_closing_tree("done"), ["s1"], "in_progress",
        id="gained_as_a_list_keeps_it_open",
    ),
    pytest.param(
        a_closing_tree("in_progress"), a_closing_tree("done"), a_closing_tree("done"), ["s2"], "done",
        id="a_list_naming_another_story_closes_it",
    ),
])
def test_closed_again_gives_done_back_to_a_story_that_gained_nothing(planned, tree, accepted, gained, expected):
    result = closed_again(planned, tree, accepted, gained)

    first, *rest = planned.children
    assert result == planned.model_copy(update={"children": [first.model_copy(update={"status": expected}), *rest]})


def nodes(root: CardNode) -> list[CardNode]:
    return [root, *(node for child in root.children for node in nodes(child))]


def test_the_given_tree_is_not_changed():
    planned = a_closing_tree("in_progress").model_copy(update={"blocked_by": ["m0"]})
    tree, accepted, gained = a_closing_tree("done"), a_closing_tree("done"), frozenset({"s9"})
    planned_before, tree_before, accepted_before = deepcopy(planned), deepcopy(tree), deepcopy(accepted)

    result = closed_again(planned, tree, accepted, gained)

    assert result.children[0].status == "done"
    assert planned == planned_before
    assert tree == tree_before
    assert accepted == accepted_before
    assert gained == frozenset({"s9"})
    assert all(
        mine is not theirs and mine.children is not theirs.children and mine.blocked_by is not theirs.blocked_by
        for mine, theirs in zip(nodes(result), nodes(planned), strict=True)
    )
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_accepted_board.py`
Expected: FAIL at collection with `ImportError: cannot import name 'closed_again' from 'unlit.modules.runs.application.logic.accepted_board'`.

- [ ] **Step 3: Write minimal implementation**

In `unlit/modules/runs/application/logic/accepted_board.py`, replace the import block

```python
from collections.abc import Set
from dataclasses import dataclass

from unlit.modules.runs.application.logic.card_status import is_finished
from unlit.modules.runs.domain.census import Census, RecordedWork, StoryPlan
```

with

```python
from collections.abc import Collection, Set
from dataclasses import dataclass

from unlit.modules.runs.application.logic.card_status import is_finished
from unlit.modules.runs.domain.census import Census, RecordedWork, StoryPlan
from unlit.modules.runs.domain.published import CardNode
```

and insert this function right after `judged_stories` (before `_touched`):

```python
def closed_again(planned: CardNode, tree: CardNode, accepted: CardNode, gained: Collection[str]) -> CardNode:
    """A new copy of `planned` in which each story `tree` and `accepted` both show `done` and not in `gained` reads `done`.

    The three are milestone trees: the root's `children` are the stories, theirs the subtasks. `done` is compared in any
    case and set as exactly `done`; `merged` does not count. Every other story keeps its status in `planned`, as do the
    root, every subtask and every other field; nodes keep their order. No argument is changed, and the answer shares no
    node or list with `planned`.
    """
    closed = _done_story_ids(tree) & _done_story_ids(accepted)
    stories = [
        story.model_copy(deep=True, update={"status": "done"} if story.id in closed and story.id not in gained else None)
        for story in planned.children
    ]
    return planned.model_copy(update={"children": stories, "blocked_by": list(planned.blocked_by)})
```

and append at the end of the file:

```python


def _done_story_ids(root: CardNode) -> set[str]:
    return {story.id for story in root.children if story.status.lower() == "done"}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_accepted_board.py`
Expected: PASS (35 tests).

Then run: `uv run ruff check` and `uv run xarch check --strict`
Expected: both clean. Check the changed-line count with `git diff --stat HEAD~1` plus this task's diff: the two files together must stay under 300 lines; if over, stop and report (split point: Task 1 / Task 2).

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/logic/accepted_board.py tests/modules/runs/application/logic/test_accepted_board.py
git commit -m "feat(runs): closed_again gives done back to a reopened story that gained nothing"
```

---

## Self-review

- Spec coverage: `JudgedStories` and `judged_stories` (Task 1), every row of the `judged_stories` table with its exact id plus `inputs_are_not_changed` (Task 1, as `test_inputs_are_not_changed`); `closed_again` (Task 2), every row of its table with its exact id, the second story `s2` staying `todo` and subtasks equal to `planned` (whole-tree equality assertion), plus `the_given_tree_is_not_changed`; Review Focus 1-5 each a row in the owning task; error paths: empty census row, missing-story rows, empty `gained`.
- Placeholders: none.
- Types: `judged_stories(accepted: Census, now: Census, recorded: RecordedWork) -> JudgedStories`, `closed_again(planned, tree, accepted, gained: Collection[str]) -> CardNode`, used identically in both tasks.
- Size: about 75 lines of code and about 200 of tests, under the 300-line limit.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text ace4b6db -->
