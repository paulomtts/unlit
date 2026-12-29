STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# The spec

(Copied verbatim from `docs/superpowers/specs/2-4-runs-what-does-not-fd9ed682.md`; the plan follows it.)

## 2.4 runs: what does not stop a pick, and a board that cannot be ordered — design spec

Card `fd9ed682`, plan key `live-board-3/watch-own-writes`, plan card 3.4 (this milestone's 2.4). Kind: behavior.
About 190 counted lines, code and tests together, in four existing files. Blocked by card 2.3 (`a3bcda7c`, the
plan watch).

### Goal

The plan watch never takes a text edit or one of the run's own writes for a change of the work. It stops the pick
(answers `False` and asks for a replan) when the board it reads cannot be ordered, and when an open card now stands
at the wrong depth (below a subtask), which no plan holds and so the comparison of pending work cannot see.

### Inherited constraints

Parent design: `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on branch `docs/live-board-3-spec`
(read with `git show docs/live-board-3-spec:<path>`). Line numbers are of that file. Plan:
`docs/superpowers/plans/2026-12-28-live-board-3.md` on the same branch: card 3.4 (line 290) and "Rules for every
card" (lines 45–86). Where the card text differs from either, the card wins.

- `R-TEXT` (line 212): a text edit alone asks for no replan. Pinned here by `test_a_retitled_card_stops_nothing`.
- `R-SAME` (line 228): a run whose board did not change writes what it writes today. A pick that stopped without a
  cause would replan in a loop; the four "stops nothing" tests guard against it.
- `R-ORDER` (line 211) and D4 (line 368): a `CensusOrderError` is a refused read of the board; the engine, not a
  lane, finds out what is wrong. So at a pick it is drift (`False`), not an exception.
- `R-ADD` (line 209): a card added to a running milestone is run by the same run; an open card added below a
  subtask must reach the replan so the shape check names it.
- Section 4, lines 312–316 (*Pending work*, *Drift*): pending work includes "the ids of the open cards below a
  subtask (cards at the wrong depth, which no plan holds)"; titles, descriptions and the statuses of stories and
  of the milestone are not part of it.
- Section 4, lines 322–327: the run writes statuses on cards it took (settled), on their ancestors by rollup
  (story statuses are not compared), on cards whose marks it repairs (settled, or a move between `todo` and
  `in_progress`, which is not compared), and `in_progress` on a story it opens again. No write of the run is drift.
- Section 6.1, lines 488–489: `misplaced(root) -> tuple[str, ...]` in `L/pending_work.py`, the ids of the open
  cards below a live subtask of a live story.
- Section 6.2, lines 531–536: a pick is `True` only when `drifted` finds no drift **and** `misplaced` of the two
  trees is equal; a `CensusOrderError` of the flatten is `False`; a `BoardError` propagates.
- Plan rules (lines 45–86) and the repository's `CLAUDE.md`: gates green with this card alone; no `#` comments;
  contract-only docstrings; every new public name reached by a test; nothing added to `tests/fakes/`; tests run
  real code wired as `bootstrap/` wires it; no sleeps or wall clock; nothing stored changes shape.

### Behavior

#### `misplaced(root: CardNode) -> tuple[str, ...]` (new, `unlit/modules/runs/application/logic/pending_work.py`)

- `root` is a milestone node. Its children are stories; a story's children are subtasks.
- A story or subtask is *live* when its status is not out of play (`is_out_of_play`: `canceled`/`archived`, any
  case). A finished story (`done`/`merged`) is still live; so is a finished subtask.
- The result holds the ids of every card that is below a live subtask of a live story (at depth 3 or deeper under
  `root`) and is open, in tree order: depth first, a card before the cards below it, `children` lists as given.
- A finished card below a subtask is not named, but the open cards below it are.
- An out-of-play card below a subtask hides itself and every card below it, whatever their status. An out-of-play
  story or subtask hides everything below it in the same way.
- An unknown status is open (as `is_finished` reads it).
- Titles, descriptions and `blocked_by` are never read: two trees that differ only in text give the same ids.
- It never reports a story with no subtask (that problem stays with `misplaced_cards` and the shape check).
- `root` is not changed; the result is a new tuple, `()` when there is no such card.
- The walk matches `misplaced_cards` in `unlit/modules/runs/application/logic/misplaced_cards.py:6-39`, but that
  file's walk is private and returns texts: write a private walk over ids in `pending_work.py`. Do not import from
  or edit `misplaced_cards.py`.

#### `PlanWatchService.pick` (changed, `unlit/modules/runs/application/services/plan_watch_service.py`)

Order of a pick that is not short-circuited by `asked`:

1. Read the held node's tree from the board (`board.tree(milestone.id, repo_dir=root)`). A `BoardError` propagates
   unchanged; `asked` and `taken` stay as they were.
2. Flatten the held node. A `CensusOrderError` here propagates unchanged, as today (the held node is always one a
   plan was made from, so it was flattened once already).
3. Flatten the tree read. A `CensusOrderError` here is drift: the answer is `False`, `asked` becomes true, nothing
   is taken, nothing stops being remaining.
4. Drift is also: `drifted(held census, read census, settled)` is true, **or** `misplaced(held node)` differs from
   `misplaced(tree read)`. Either one gives `False` with the same effects as step 3.
5. Otherwise, as today: a named `subtask_id` is taken and stops being remaining; `True`.

What is **not** drift, and must never stop a pick (the run's own writes and text edits):

- A title (or description) changed on any card: the milestone, a story or a subtask.
- `in_progress`, `done` or `canceled` written on a subtask a pick took and the plan will not build again (it is
  settled).
- A story's status written `done` (rolled up) and then `in_progress` or `todo` (opened again).
- A subtask that was not taken moved from `todo` to `in_progress` (what a mark repair writes).

The docstring of `pick` changes: it must state that a `CensusOrderError` of the tree read gives `False` and sets
`asked`, that a difference of `misplaced` between the held node and the tree read is drift too, and that a
`BoardError` of the read and a `CensusOrderError` of the held node propagate. The class docstring changes only if
it mentions what counts as drift (today it does not need to).

### Error paths

| Condition | Result | `asked` | `taken` |
|---|---|---|---|
| `asked` already true | `False`, board not read | true | unchanged |
| `board.tree` raises `BoardError` (milestone gone, unreadable board) | propagates | unchanged | unchanged |
| Held node cannot be ordered | `CensusOrderError` propagates | unchanged | unchanged |
| Tree read cannot be ordered (sibling cycle among stories or among one story's subtasks) | `False` | true | unchanged |
| `misplaced` differs | `False` | true | unchanged |
| Pending work differs | `False` (as today) | true | unchanged |

Any other exception propagates as today.

### Tests

#### `tests/modules/runs/application/logic/test_pending_work.py` — unit tier

Why unit: `misplaced` is a pure function of one `CardNode`; a table pins every rule without a board. Build trees
with `a_card(id, status, children)` of `tests/modules/runs/builders.py:94` (title `card <id>`). One parametrized
test, `test_misplaced`, with these rows (ids exactly as named):

| id | tree under `m` | expected |
|---|---|---|
| `none` | `s1[t1 done, t2]`, `s2[t3]` | `()` |
| `an_open_card_below_a_subtask` | `s1[t1[x[y]]]`, `s2 done[t3[z in_progress]]` | `("x", "y", "z")` — tree order across stories, depth first, a done story still walked |
| `a_finished_one_is_not_named_but_the_cards_below_it_are` | `s1[t1 done[x done[y]], t2[w merged]]` | `("y",)` |
| `below_a_canceled_card_nothing_is_named` | `s1[t1[x canceled[y]], t2 archived[z]]`, `s2 canceled[t3[w]]` | `()` |
| `a_retitled_card_gives_the_same_ids` | the `an_open_card_below_a_subtask` tree with every node's title and description changed (`model_copy(update=...)`) | `("x", "y", "z")` |

#### `tests/modules/runs/application/services/test_plan_watch_service.py` — service tier

Why service tier: the watch is a service over the real board; each test edits the board through the program's own
commands (`retitled`, `marked`, `added`, `deleted`, `blocked_into_a_cycle` of
`tests/modules/runs/application/wired.py`) on `two_stories()` (`A`: `a1` then `a2`, `a2` blocked by `a1`; `B`:
`b1`), so it proves the watch against what the board really returns after those writes. Use the file's helpers
`watching`, `held`, `ids`.

1. `test_a_retitled_card_stops_nothing`: retitle `M`, `A` and `a2`; `pick(a1)` and `pick(a2)` are `True`;
   `asked` false.
2. `test_a_status_written_on_a_taken_card_stops_nothing`, parametrized over `in_progress`, `done`, `canceled`:
   `pick(a1)` is `True`; `a1` marked with the status; `pick(a2)` is `True`; `asked` false.
3. `test_a_story_rolled_up_or_opened_again_stops_nothing`: `pick(a1)`, `pick(a2)`; both marked `done`; `A` marked
   `done`; `pick(b1)` is `True`; `A` marked `in_progress`; `pick(None)` is `True`; `asked` false.
4. `test_a_card_moved_from_todo_to_in_progress_stops_nothing`: `a2` (not taken) marked `in_progress`; `pick(a1)` is
   `True`; `asked` false.
5. `test_a_sibling_cycle_stops_the_pick`: `pick(a1)` is `True`; `blocked_into_a_cycle(w, "a1", "a2")`; `pick(b1)`
   is `False`, no exception; `asked` true; `taken == {a1}`.
6. `test_a_board_error_propagates`: the watch holds `M`; `deleted(w, "M")` so the board no longer has the milestone
   the watch names; `pick(a1)` raises `BoardError`; `asked` false, `taken` empty. It differs from the existing
   `test_a_board_that_cannot_be_read_raises_and_leaves_the_watch_as_it_was` (a node never on the board) by
   removing a real milestone after the watch was built; keep its statements different enough that `xarch`'s
   `no-duplicates` (four equal statements in two places) does not fire. If `delete` of the milestone cannot be
   done through `deleted`, stop and say so rather than editing the existing test.
7. `test_an_open_card_added_below_a_subtask_stops_the_pick`: `pick(a1)` is `True`; `added(w, [CardSeed("x",
   parent="a1")])`; `pick(a2)` is `False`; `asked` true; `taken == {a1}`.

Tests 1–4 are the guard against a replan without a cause (a loop). They are expected to pass on the code of 2.1
and 2.3 before any change of this card. **Stop, and say so, if one of them stops a pick**: a failure that comes
from `pending_work`/`drifted` reading something it must not (a title, a story status, a `todo`/`in_progress`
difference) is a defect of 2.1 (`unlit/modules/runs/application/logic/pending_work.py`); a failure that comes from
a taken card not being settled is a defect of 2.3 (`plan_watch_service.py`, `settled`). Name which.

No existing test or assertion is edited.

### Review Focus (for the planner)

The five inputs most likely to bite that the card's list does not exercise; each gets its test in the owning task:

1. A done card added below a subtask: not named by `misplaced`, so the pick stays `True`. Add a service test
   `test_a_finished_card_added_below_a_subtask_stops_nothing` (`CardSeed("x", parent="a1", status="done")`).
2. A misplaced card that was already there when the watch was built: equal on both sides, so no drift (only a
   *difference* stops). Add a service test `test_a_misplaced_card_already_held_stops_nothing`: add `x` below `a1`,
   then build the watch, then `pick(a2)` is `True`.
3. A misplaced card that is canceled since the watch was built: `misplaced` differs, so `False` (a replan, which
   then plans cleanly). Covered by the unit row `below_a_canceled_card_nothing_is_named` and the rule of step 4;
   no extra test.
4. A cycle among stories (not subtasks) of the tree read: also a `CensusOrderError`, also `False`. Covered by the
   same code path as test 5; no extra test.
5. A pick after a `False` for a cycle reads nothing until `replanned` (sticky `asked`). Covered by the existing
   `test_once_one_pick_stopped_every_pick_stops_until_replanned`; assert `asked` in test 5 only.

Items 1 and 2 add about 20 lines; drop item 2 first if the card nears 300 changed lines.

### Out of scope

- `settle()` and the after-escalation behavior of the watch (card 2.5, design D10).
- Acting on drift: the replan, the shape check that names the misplaced card, the wait and escalation of D4
  (cards 4.x).
- Any change to `misplaced_cards.py`, `flatten_milestone.py`, `order_siblings.py` or the files the card lists as
  not to edit (`unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`, `recorded_work.py`,
  `built_tree.py`, `built_work.py`, `stack_links.py`, `left_out.py`, the services named in the card).
- No new field, table, event kind, run status, command, option or exit code.

### Hand-off to the planner

- Files: the four the card lists, nothing else. No file is created, so `xarch where` is only a check.
- New imports in `pending_work.py`: `is_out_of_play` (`logic/card_status.py`), `CardNode`
  (`unlit.modules.runs.domain.published`). In `plan_watch_service.py`: `misplaced`, `CensusOrderError`
  (`unlit.modules.runs.domain.errors`). In the service test: `retitled`, `deleted`, `blocked_into_a_cycle`.
- Steps run only: `uv run pytest -q tests/modules/runs/application/logic/test_pending_work.py
  tests/modules/runs/application/services/test_plan_watch_service.py`, `uv run ruff check`,
  `uv run xarch check --strict`. Never the whole suite in a step.
- Stop and report if the change would pass 300 changed lines (`git diff -M --numstat`); it would split between
  the `misplaced` function with its table (one card) and the service changes with their tests (the other).

---

# 2.4 runs: what does not stop a pick, and a board that cannot be ordered — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The plan watch never stops a pick for a text edit or one of the run's own status writes, and it does stop a pick (answers `False`, sets `asked`) when the tree read cannot be ordered or when the open cards below a subtask differ from the held node's.

**Architecture:** A new pure function `misplaced(root: CardNode) -> tuple[str, ...]` in `unlit/modules/runs/application/logic/pending_work.py` walks a milestone node and returns the ids of the open cards below a live subtask of a live story. `PlanWatchService.pick` flattens the held node (errors propagate), then asks a private `_drifted(held, now)`: a `CensusOrderError` while flattening the tree read is drift; otherwise drift is `drifted(...)` or a difference of `misplaced` between the held node and the tree read.

**Tech Stack:** Python 3.13, pydantic `CardNode`, pytest (unit table with `a_card` of `tests/modules/runs/builders.py`; service tests over the program wired as `bootstrap/` wires it, with `two_stories`, `added`, `marked`, `retitled`, `deleted`, `blocked_into_a_cycle`).

**Spec:** `docs/superpowers/specs/2-4-runs-what-does-not-fd9ed682.md` (copied in full above under "The spec"; read it before starting).

## Global Constraints

- Four existing files change, nothing else: `unlit/modules/runs/application/logic/pending_work.py`, `unlit/modules/runs/application/services/plan_watch_service.py`, `tests/modules/runs/application/logic/test_pending_work.py`, `tests/modules/runs/application/services/test_plan_watch_service.py`. No file is created.
- Do not import from or edit `misplaced_cards.py`, `flatten_milestone.py`, `order_siblings.py`, `unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`, `recorded_work.py`, `built_tree.py`, `built_work.py`, `stack_links.py`, `left_out.py`.
- Signature, exactly: `misplaced(root: CardNode) -> tuple[str, ...]`.
- A pick is `True` only when `drifted` finds no drift **and** `misplaced` of the two trees is equal; a `CensusOrderError` of the flatten of the tree read is `False`; a `BoardError` propagates; a `CensusOrderError` of the held node propagates.
- No `#` comments in `unlit/` or `tests/` (the `xarch` guard `no-comments`); docstrings state the contract only.
- Every new public name is reached by a test; nothing added to `tests/fakes/`; tests run real code wired as `bootstrap/` wires it; no sleeps or wall clock; nothing stored changes shape.
- No existing test or assertion is edited.
- No new field, table, event kind, run status, command, option or exit code.
- Ruff line length is 140 (`ruff.toml`).
- At most 300 changed lines (`git diff -M --numstat`); this plan adds about 200. If it passes 300, drop `test_a_misplaced_card_already_held_stops_nothing` first; if still over, stop and say so (split: Task 1 as one card, Task 2 as the other).
- STEP LIMIT: run only `uv run pytest -q tests/modules/runs/application/logic/test_pending_work.py tests/modules/runs/application/services/test_plan_watch_service.py`, `uv run ruff check`, `uv run xarch check --strict`. Never the whole suite in a step.

## Review Focus

1. A done card added below a subtask: `misplaced` does not name it, so the pick stays `True` — `test_a_finished_card_added_below_a_subtask_stops_nothing` in Task 2.
2. A misplaced card already there when the watch was built: equal on both sides, so no drift — `test_a_misplaced_card_already_held_stops_nothing` in Task 2.
3. A misplaced card canceled since the watch was built: `misplaced` differs, so `False` — pinned by the unit row `below_a_canceled_card_nothing_is_named` (Task 1) and the `!=` of `_drifted` (Task 2); no extra test.
4. A cycle among stories (not subtasks) of the tree read: same `CensusOrderError` path as `test_a_sibling_cycle_stops_the_pick`; no extra test.
5. A pick after a `False` for a cycle reads nothing until `replanned`: covered by the existing `test_once_one_pick_stopped_every_pick_stops_until_replanned`; `test_a_sibling_cycle_stops_the_pick` asserts `asked`.

---

### Task 1: `misplaced` — the open cards below a subtask

**Files:**
- Modify: `unlit/modules/runs/application/logic/pending_work.py` (imports at lines 1-5; new function after `plan_changes`, private helpers at the end)
- Test: `tests/modules/runs/application/logic/test_pending_work.py` (import at line 7; new helper and table at the end of the file)

**Interfaces:**
- Consumes: `is_finished`, `is_out_of_play` from `unlit/modules/runs/application/logic/card_status.py`; `CardNode` from `unlit.modules.runs.domain.published`; `a_card(id, status="todo", children=None)` from `tests/modules/runs/builders.py` (title `card <id>`, description `None`).
- Produces: `misplaced(root: CardNode) -> tuple[str, ...]` in `unlit.modules.runs.application.logic.pending_work`, used by Task 2.

- [ ] **Step 1: Write the failing test**

In `tests/modules/runs/application/logic/test_pending_work.py`, change the import on line 7 from

```python
from unlit.modules.runs.application.logic.pending_work import PendingWork, drifted, pending_work, plan_changes
```

to

```python
from unlit.modules.runs.application.logic.pending_work import PendingWork, drifted, misplaced, pending_work, plan_changes
```

Then append at the end of the file:

```python
def an_open_card_below_a_subtask() -> CardNode:
    return a_card("m", "in_progress", [
        a_card("s1", "todo", [a_card("t1", "todo", [a_card("x", "todo", [a_card("y")])])]),
        a_card("s2", "done", [a_card("t3", "todo", [a_card("z", "in_progress")])]),
    ])


def every_text_changed(node: CardNode) -> CardNode:
    return node.model_copy(
        update={
            "title": f"renamed {node.id}",
            "description": "new text",
            "children": [every_text_changed(child) for child in node.children],
        },
    )


@pytest.mark.parametrize("root, expected", [
    pytest.param(
        a_card("m", "in_progress", [
            a_card("s1", "todo", [a_card("t1", "done"), a_card("t2")]),
            a_card("s2", "todo", [a_card("t3")]),
        ]),
        (),
        id="none",
    ),
    pytest.param(an_open_card_below_a_subtask(), ("x", "y", "z"), id="an_open_card_below_a_subtask"),
    pytest.param(
        a_card("m", "in_progress", [
            a_card("s1", "todo", [
                a_card("t1", "done", [a_card("x", "done", [a_card("y")])]),
                a_card("t2", "todo", [a_card("w", "merged")]),
            ]),
        ]),
        ("y",),
        id="a_finished_one_is_not_named_but_the_cards_below_it_are",
    ),
    pytest.param(
        a_card("m", "in_progress", [
            a_card("s1", "todo", [
                a_card("t1", "todo", [a_card("x", "canceled", [a_card("y")])]),
                a_card("t2", "archived", [a_card("z")]),
            ]),
            a_card("s2", "canceled", [a_card("t3", "todo", [a_card("w")])]),
        ]),
        (),
        id="below_a_canceled_card_nothing_is_named",
    ),
    pytest.param(
        every_text_changed(an_open_card_below_a_subtask()), ("x", "y", "z"), id="a_retitled_card_gives_the_same_ids",
    ),
])
def test_misplaced(root: CardNode, expected: tuple[str, ...]) -> None:
    assert misplaced(root) == expected
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_pending_work.py`
Expected: FAIL at collection with `ImportError: cannot import name 'misplaced'`.

- [ ] **Step 3: Write minimal implementation**

In `unlit/modules/runs/application/logic/pending_work.py`, change the imports at the top from

```python
from collections.abc import Collection

from unlit.modules.runs.application.logic.card_status import is_finished
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.domain.census import Census
```

to

```python
from collections.abc import Collection

from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.domain.census import Census
from unlit.modules.runs.domain.published import CardNode
```

Insert this function directly after `plan_changes` (before `def _finished_ids`):

```python
def misplaced(root: CardNode) -> tuple[str, ...]:
    """The ids of the open cards at the wrong depth under the milestone node `root`.

    A story (a child of `root`) or a subtask (a child of a story) is live when it is not out of play (`canceled`,
    `archived`, any case); a finished one is still live. The result holds, in tree order (depth first, a card before
    the cards below it, `children` lists as given), the id of every card below a live subtask of a live story that is
    not finished (`done`, `merged`, any case); an unknown status is open. A finished card is not named but the open
    cards below it are; an out-of-play card hides itself and every card below it, whatever their status. Titles,
    descriptions and `blocked_by` are never read. `root` is not changed; the result is a new tuple, `()` when there is
    no such card.
    """
    return tuple(
        card_id
        for story in _live(root.children)
        for subtask in _live(story.children)
        for card_id in _open_below(subtask)
    )
```

Append these private helpers at the end of the file (after `_remaining_ids`):

```python
def _live(cards: list[CardNode]) -> list[CardNode]:
    return [card for card in cards if not is_out_of_play(card.status)]


def _open_below(parent: CardNode) -> list[str]:
    found: list[str] = []
    for card in _live(parent.children):
        if not is_finished(card.status):
            found.append(card.id)
        found.extend(_open_below(card))
    return found
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_pending_work.py`
Expected: PASS (every row of `test_misplaced` and every existing test).

Run: `uv run ruff check` and `uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/logic/pending_work.py tests/modules/runs/application/logic/test_pending_work.py
git commit -m "feat(runs): the open cards below a subtask of a milestone"
```

(Hand commits on a card branch carry the card's `Plan-Hash:` trailer; copy it from the branch's docs commit, `git log -1 --format=%B -- docs/superpowers/plans/2-4-runs-what-does-not-fd9ed682.md`.)

---

### Task 2: The watch stops a pick for a board that cannot be ordered or a misplaced card, and for nothing the run writes

**Files:**
- Modify: `unlit/modules/runs/application/services/plan_watch_service.py` (imports at lines 1-8; `pick` at lines 46-67; new private method after `pick`)
- Test: `tests/modules/runs/application/services/test_plan_watch_service.py` (import at line 9; new tests appended at the end)

**Interfaces:**
- Consumes: `misplaced(root: CardNode) -> tuple[str, ...]` (Task 1); `drifted(before: Census, after: Census, settled: Collection[str]) -> bool` and `flatten_milestone(root: CardNode) -> Census` (existing); `CensusOrderError` from `unlit.modules.runs.domain.errors`; `Census` from `unlit.modules.runs.domain.census`. Test helpers in `tests/modules/runs/application/wired.py`: `added(w, cards)`, `marked(w, title, status)`, `retitled(w, title, new)`, `deleted(w, title)` (deletes the card and the cards under it with `delete --cascade`), `blocked_into_a_cycle(w, title, blocker)` (adds `blocker` to `title`'s `blocked_by` through export/import). `two_stories()` gives `M` with `A` (`a1`, then `a2`, `a2` blocked by `a1`) and `B` (`b1`). File helpers: `watching(w, built=())`, `held(w)`, `ids(w, *titles)`.
- Produces: the changed behavior of `PlanWatchService.pick(subtask_id: str | None) -> bool`; no new public name.

- [ ] **Step 1: Write the guard tests (expected to pass already)**

In `tests/modules/runs/application/services/test_plan_watch_service.py`, change the import on line 9 from

```python
from tests.modules.runs.application.wired import CardSeed, Wired, added, marked
```

to

```python
from tests.modules.runs.application.wired import CardSeed, Wired, added, blocked_into_a_cycle, deleted, marked, retitled
```

Append at the end of the file:

```python
def test_a_retitled_card_stops_nothing() -> None:
    w = two_stories()
    watch = watching(w)
    for title in ("M", "A", "a2"):
        retitled(w, title, f"renamed {title}")

    assert watch.pick(w.ids["a1"]) is True
    assert watch.pick(w.ids["a2"]) is True
    assert watch.asked is False


@pytest.mark.parametrize("status", ["in_progress", "done", "canceled"])
def test_a_status_written_on_a_taken_card_stops_nothing(status: str) -> None:
    w = two_stories()
    watch = watching(w)
    assert watch.pick(w.ids["a1"]) is True
    marked(w, "a1", status)

    assert watch.pick(w.ids["a2"]) is True
    assert watch.asked is False


def test_a_story_rolled_up_or_opened_again_stops_nothing() -> None:
    w = two_stories()
    watch = watching(w)
    assert watch.pick(w.ids["a1"]) is True
    assert watch.pick(w.ids["a2"]) is True
    marked(w, "a1", "done")
    marked(w, "a2", "done")
    marked(w, "A", "done")

    assert watch.pick(w.ids["b1"]) is True
    marked(w, "A", "in_progress")
    assert watch.pick(None) is True
    assert watch.asked is False


def test_a_card_moved_from_todo_to_in_progress_stops_nothing() -> None:
    w = two_stories()
    watch = watching(w)
    marked(w, "a2", "in_progress")

    assert watch.pick(w.ids["a1"]) is True
    assert watch.asked is False
```

- [ ] **Step 2: Run the guard tests and confirm they pass before any change**

Run: `uv run pytest -q tests/modules/runs/application/services/test_plan_watch_service.py -k "retitled or taken_card or rolled_up or todo_to_in_progress"`
Expected: PASS, 6 tests (the parametrized one counts three).

**If any of them fails, stop and report it; do not change code to make it pass.** Read the failure and name the defect: if the drift comes from `pending_work`/`drifted` reading something it must not (a title, a story status, a `todo`/`in_progress` difference), it is a defect of card 2.1 (`unlit/modules/runs/application/logic/pending_work.py`); if it comes from a taken card not being settled, it is a defect of card 2.3 (`plan_watch_service.py`, `settled`).

- [ ] **Step 3: Write the failing tests**

Append at the end of the same file:

```python
def test_a_sibling_cycle_stops_the_pick() -> None:
    w = two_stories()
    watch = watching(w)
    assert watch.pick(w.ids["a1"]) is True
    blocked_into_a_cycle(w, "a1", "a2")

    assert watch.pick(w.ids["b1"]) is False
    assert watch.asked is True
    assert watch.taken == ids(w, "a1")


def test_a_board_error_propagates() -> None:
    w = two_stories()
    watch = watching(w)
    deleted(w, "M")

    with pytest.raises(BoardError):
        watch.pick(w.ids["b1"])

    assert not watch.asked
    assert watch.taken == ids(w)


def test_an_open_card_added_below_a_subtask_stops_the_pick() -> None:
    w = two_stories()
    watch = watching(w)
    assert watch.pick(w.ids["a1"]) is True
    added(w, [CardSeed("x", parent="a1")])

    assert watch.pick(w.ids["a2"]) is False
    assert watch.asked is True
    assert watch.taken == ids(w, "a1")


def test_a_finished_card_added_below_a_subtask_stops_nothing() -> None:
    w = two_stories()
    watch = watching(w)
    added(w, [CardSeed("x", parent="a1", status="done")])

    assert watch.pick(w.ids["a1"]) is True
    assert watch.asked is False


def test_a_misplaced_card_already_held_stops_nothing() -> None:
    w = two_stories()
    added(w, [CardSeed("x", parent="a1")])
    watch = watching(w)

    assert watch.pick(w.ids["a2"]) is True
    assert watch.asked is False
```

`test_a_board_error_propagates` uses `b1`, `not watch.asked` and `ids(w)` on purpose, so its statements differ from those of the existing `test_a_board_that_cannot_be_read_raises_and_leaves_the_watch_as_it_was` and `xarch`'s `no-duplicates` does not fire. Do not edit the existing test.

- [ ] **Step 4: Run them to verify the right ones fail**

Run: `uv run pytest -q tests/modules/runs/application/services/test_plan_watch_service.py -k "sibling_cycle or board_error_propagates or added_below or already_held"`
Expected:
- `test_a_sibling_cycle_stops_the_pick` FAILS with `CensusOrderError` raised from `pick`.
- `test_an_open_card_added_below_a_subtask_stops_the_pick` FAILS: `assert True is False` (the depth-3 card is invisible to `flatten_milestone`).
- `test_a_board_error_propagates`, `test_a_finished_card_added_below_a_subtask_stops_nothing`, `test_a_misplaced_card_already_held_stops_nothing` PASS already (they pin behavior the change must keep).

If `test_a_board_error_propagates` fails because `deleted(w, "M")` cannot delete the milestone (the `delete --cascade` command refuses), stop and report it; do not edit the existing board-error test.

- [ ] **Step 5: Write the implementation**

In `unlit/modules/runs/application/services/plan_watch_service.py`, change the imports from

```python
import threading
from collections.abc import Collection
from pathlib import Path

from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.application.logic.pending_work import drifted
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.domain.published import CardNode
```

to

```python
import threading
from collections.abc import Collection
from pathlib import Path

from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.application.logic.pending_work import drifted, misplaced
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.domain.census import Census
from unlit.modules.runs.domain.errors import CensusOrderError
from unlit.modules.runs.domain.published import CardNode
```

Replace the whole `pick` method (docstring and body) with:

```python
    def pick(self, subtask_id: str | None) -> bool:
        """Whether `subtask_id` may start: true when the board read now has not drifted from the held node.

        When `asked` is true it answers `False` and reads nothing. Otherwise it reads the held node's tree once from
        the board at the watch's root. It is drift when that tree cannot be ordered (a `CensusOrderError` of its
        flatten), when the pending work of both differs, settled cards left out (`drifted`), or when the open cards
        below a subtask (`misplaced`) of the held node and of the tree read differ. With no drift, a `subtask_id` that
        is not `None` is taken as given, unchecked, and stops being still remaining, so it is settled from then on; the
        answer is `True`. `None` takes and settles nothing. With drift the answer is `False`, `asked` becomes true,
        nothing is taken and nothing stops being remaining. Titles, descriptions, story statuses and a move between
        `todo` and `in_progress` are never drift. The held node is never replaced by the node read, so a change undone
        before the next pick is no drift. A `BoardError` of the read, or a `CensusOrderError` of the held node,
        propagates unchanged, leaving `asked` and `taken` as they were.
        """
        with self._lock:
            if self._asked:
                return False
            now = self._board.tree(self._milestone.id, repo_dir=self._root)
            held = flatten_milestone(self._milestone)
            if self._drifted(held, now):
                self._asked = True
                return False
            if subtask_id is not None:
                self._taken.add(subtask_id)
                self._remaining = self._remaining - {subtask_id}
            return True

    def _drifted(self, held: Census, now: CardNode) -> bool:
        try:
            read = flatten_milestone(now)
        except CensusOrderError:
            return True
        settled = (self._taken - self._remaining) | self._built
        return drifted(held, read, settled) or misplaced(self._milestone) != misplaced(now)
```

The class docstring is unchanged (it does not say what counts as drift).

- [ ] **Step 6: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_pending_work.py tests/modules/runs/application/services/test_plan_watch_service.py`
Expected: PASS, every test in both files (old and new).

Run: `uv run ruff check` and `uv run xarch check --strict`
Expected: both clean. If `no-duplicates` names `test_a_board_error_propagates` against another test, change only the new test's statements (for example pick `None` instead of `b1`); never the existing one.

Run: `git diff -M --numstat HEAD~1 -- unlit tests` (`HEAD` is the Task 1 commit, so this shows Task 1 plus the uncommitted Task 2)
Expected: the sum of added plus deleted lines across the four files is at most 300 (about 200 expected).

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/plan_watch_service.py tests/modules/runs/application/services/test_plan_watch_service.py
git commit -m "feat(runs): the plan watch stops for an unorderable board or a misplaced card, not for the run's own writes"
```

(With the card's `Plan-Hash:` trailer, as in Task 1.)

---

## Self-review against the spec

- `misplaced` behavior (live stories/subtasks, finished still live, depth ≥ 3, open only, tree order, finished not named but below walked, out-of-play hides subtree, unknown status open, text never read, no story-without-subtask report, new tuple, `()`): Task 1 implementation and the five table rows with the exact ids of the spec.
- Private walk in `pending_work.py`, no import from `misplaced_cards.py`: Task 1 Step 3.
- `pick` order 1–5 (read; flatten held, error propagates; flatten read, error is drift; `drifted` or `misplaced` differs; take): Task 2 Step 5 (`held` flattened outside `_drifted`, so its `CensusOrderError` propagates; the read's flatten is inside the `try`).
- `pick` docstring states the three new points: Task 2 Step 5.
- Error-path table: `asked` short-circuit (existing test); `BoardError` (`test_a_board_error_propagates`, existing board-error test); held node cannot be ordered (not reachable through the board: it propagates by construction, unchanged from 2.3); tree read cycle (`test_a_sibling_cycle_stops_the_pick`); `misplaced` differs (`test_an_open_card_added_below_a_subtask_stops_the_pick`); pending work differs (existing tests).
- Service tests 1–7 with the spec's names and steps: Task 2 Steps 1 and 3; the stop-and-report rule for 1–4: Task 2 Step 2; the stop rule for `deleted(w, "M")`: Task 2 Step 4.
- Review Focus 1 and 2 tests: Task 2 Step 3. Items 3–5: covered as the spec says.
- No existing test edited; four files only; no new public name besides `misplaced`, which the unit table reaches.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 398097ce -->
